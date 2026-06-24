"""Score aggregator: weighted sum + report data generation."""

import re
import logging
from datetime import datetime
from typing import List, Optional

from server.config import WEIGHTS, GRADE_THRESHOLDS
from server.models.scoring import (
    ScoringResponse, DimensionResult, RuleResult,
    CompetitorInfo, ReaderPersonaData, TrendData, RiskData, BenefitData,
)
from server.models.submission import ParsedSubmission
from server.engine.base import ScoringContext
from server.engine.dimensions.author import AuthorScorer
from server.engine.dimensions.content import ContentScorer
from server.engine.dimensions.feature import FeatureScorer
from server.engine.dimensions.market import MarketScorer
from server.engine.dimensions.policy_fit import PolicyFitScorer

logger = logging.getLogger(__name__)

SCORERS = [
    AuthorScorer(),
    ContentScorer(),
    FeatureScorer(),
    MarketScorer(),
    PolicyFitScorer(),
]


def score_submission(
    submission: ParsedSubmission,
    catalog_entries: list,
    policy_chunks: list,
    policy_keyword_hits: dict,
    catalog_major_count: int,
    overrides: Optional[dict] = None,
) -> ScoringResponse:
    """Run all 5 dimension scorers and compute final result.

    Args:
        submission: Parsed submission data
        catalog_entries: Matching catalog entries for context
        policy_chunks: Matching policy chunks
        policy_keyword_hits: Keyword -> count mapping
        catalog_major_count: Number of catalog entries in the same major
        overrides: Optional {rule_id: adjusted_score} for manual review

    Returns:
        Complete ScoringResponse with report data
    """
    ctx = ScoringContext(
        submission=submission,
        catalog_entries=catalog_entries,
        policy_chunks=policy_chunks,
        policy_keyword_hits=policy_keyword_hits,
        catalog_major_count=catalog_major_count,
    )

    # Run all scorers
    dimensions: List[DimensionResult] = []
    for scorer in SCORERS:
        dim = scorer.score(ctx)
        dim.weight = WEIGHTS[dim.key]
        dimensions.append(dim)
        logger.info(f"  [{dim.name}] {dim.score}/{dim.max_score} ({dim.level})")

    # Apply manual overrides to individual rules
    if overrides:
        for dim in dimensions:
            dim_score = 0.0
            for rule in dim.rules:
                if rule.rule_id in overrides:
                    rule.original_score = rule.score
                    rule.score = float(overrides[rule.rule_id])
                    rule.adjusted = True
                dim_score += rule.score
            dim.score = round(dim_score, 1)

    # Weighted total
    total = 0.0
    for dim in dimensions:
        total += (dim.score / dim.max_score) * dim.weight * 100

    total = round(total, 1)

    # Grade
    grade = "D"
    recommendation = "建议否决"
    recommendation_key = "reject"
    for threshold, g, rec, rk in GRADE_THRESHOLDS:
        if total >= threshold:
            grade = g
            recommendation = rec
            recommendation_key = rk
            break

    # Collect needsReview items
    needs_review = []
    for dim in dimensions:
        for rule in dim.rules:
            if rule.needs_review:
                needs_review.append(rule)

    # Generate report data
    score_breakdown = [
        {"dim": d.name, "score": d.score, "max": int(d.max_score)}
        for d in dimensions
    ]

    # Competitors from catalog
    competitors = _generate_competitors(submission, catalog_entries)

    # Market summary
    market_summary = _generate_market_summary(submission, dimensions, catalog_major_count)

    # Reader persona
    reader_persona = _generate_reader_persona(submission)

    # Trends
    trends = _generate_trends(submission, policy_keyword_hits)

    # Risks
    risks = _generate_risks(dimensions, submission)

    # Benefit
    benefit = _generate_benefit(submission)

    # Suggestions
    suggestions = _generate_suggestions(dimensions, submission)

    # One-line verdict
    one_line = _generate_verdict(total, grade, submission)

    return ScoringResponse(
        id=submission.id,
        scored_at=datetime.now().isoformat(),
        total_score=total,
        grade=grade,
        recommendation=recommendation,
        recommendation_key=recommendation_key,
        one_line_verdict=one_line,
        dimensions=dimensions,
        needs_review=needs_review,
        score_breakdown=score_breakdown,
        competitors=competitors,
        market_summary=market_summary,
        reader_persona=reader_persona,
        trends=trends,
        risks=risks,
        benefit=benefit,
        suggestions=suggestions,
    )


def _generate_competitors(submission, catalog_entries) -> List[CompetitorInfo]:
    """Generate competitor list from catalog search results."""
    comps = []
    seen = set()
    for e in catalog_entries[:8]:
        if e.book_name in seen:
            continue
        seen.add(e.book_name)
        comps.append(CompetitorInfo(
            书名=e.book_name[:40],
            出版社=e.publisher,
            出版年=e.publish_date[:4] if e.publish_date else "",
            定价=e.price,
            估算年销="",
            评分="",
            特点=e.remark,
        ))
    return comps


def _generate_market_summary(submission, dimensions, major_count) -> str:
    """Generate market analysis summary text."""
    book = submission.form.书名 or "本选题"
    audience = submission.form.读者对象 or "相关专业"

    parts = [f"《{book}》面向{audience}。"]
    if major_count > 0:
        parts.append(f"当前十四五国规目录中该专业领域约有 {major_count} 本同类教材。")
    else:
        parts.append("该选题方向在国规目录中定位较为独特。")

    for d in dimensions:
        if d.key == "market":
            if d.level == "强":
                parts.append("市场匹配度较高，赛道空间良好。")
            elif d.level == "中":
                parts.append("市场匹配度适中，需关注差异化策略。")
            else:
                parts.append("市场匹配度偏低，建议进一步分析市场定位。")

    return "".join(parts)


def _generate_reader_persona(submission) -> ReaderPersonaData:
    """Generate reader persona from submission form data only."""
    audience = submission.form.读者对象 or "未指定"
    return ReaderPersonaData(
        primary=audience,
        radar={"dims": [], "values": []},
        segments=[],
    )


def _generate_trends(submission, policy_hits) -> TrendData:
    """Generate keyword list from real policy document matches only."""
    keywords = [
        {"word": kw, "heat": count}
        for kw, count in sorted(policy_hits.items(), key=lambda x: -x[1])[:10]
    ]
    return TrendData(
        keywords=keywords,
        trendline={"years": [], "values": []},
        summary="以下为选题内容与职业教育政策文件的关键词匹配结果。",
    )


def _generate_risks(dimensions, submission) -> List[RiskData]:
    """Generate risk assessment from scoring results."""
    def _low_rules(dim, count=3):
        """Get names of lowest-scoring rules (by score/max ratio) for basis notes."""
        rules = getattr(dim, 'rules', []) or []
        if not rules:
            return []
        # Sort by score/max ratio ascending
        scored = []
        for r in rules:
            pct = r.score / r.max_score if r.max_score > 0 else 1
            scored.append((pct, r.description))
        scored.sort()
        # Only include rules scoring below 60%
        return [desc for pct, desc in scored[:count] if pct < 0.6]

    risks = []
    for d in dimensions:
        if d.level == "弱":
            low = _low_rules(d)
            basis = f"主要失分项：{'、'.join(low)}" if low else f"{d.score}/{d.max_score}分，得分率偏低"
            risks.append(RiskData(
                level="中",
                title=f"{d.name}维度偏弱",
                desc=f"{d.name}得分 {d.score}/{d.max_score}，可能影响选题整体竞争力。",
                mitigation=f"建议重点加强{d.name}相关内容。",
                basis=basis,
            ))
        elif d.level == "中" and d.key in ("market", "content"):
            low = _low_rules(d)
            basis = f"主要失分项：{'、'.join(low)}" if low else f"{d.score}/{d.max_score}分，仍有优化空间"
            risks.append(RiskData(
                level="低",
                title=f"{d.name}有待提升",
                desc=f"{d.name}得分 {d.score}/{d.max_score}，存在优化空间。",
                mitigation=f"可在申报单中补充{d.name}相关素材。",
                basis=basis,
            ))

    if not risks:
        risks.append(RiskData(
            level="低", title="整体风险可控",
            desc="各维度评分较为均衡，未发现显著短板。",
            mitigation="定期关注市场变化和政策调整。",
            basis="各维度得分率均在60%以上",
        ))
    return risks[:3]


def _generate_benefit(submission) -> BenefitData:
    """Generate benefit estimation."""
    try:
        定价 = float(re.sub(r'[^\d.]', '', str(submission.form.估价))) if submission.form.估价 else 45.0
    except ValueError:
        定价 = 45.0
    try:
        印数 = int(re.sub(r'[^\d]', '', str(submission.form.印数))) if submission.form.印数 else 3000
    except ValueError:
        印数 = 3000

    动销率 = 0.85
    预计销量 = int(印数 * 动销率)
    单册成本 = round(定价 * 0.30, 1)
    总成本 = round(预计销量 * 单册成本 / 10000, 2)
    码洋 = round(预计销量 * 定价 / 10000, 2)
    毛利 = round(码洋 - 总成本, 2)
    毛利率 = round(毛利 / 码洋, 2) if 码洋 > 0 else 0

    return BenefitData(
        定价=定价, 印数=印数, 动销率=动销率, 预计销量=预计销量,
        码洋=码洋, 单册成本=单册成本, 总成本=总成本,
        毛利=毛利, 毛利率=毛利率, 回本周期="约 6-12 个月",
    )


def _generate_suggestions(dimensions, submission) -> List[str]:
    """Generate improvement suggestions based on weak areas."""
    suggestions = []
    for d in dimensions:
        if d.level == "弱":
            suggestions.append(f"加强{d.name}维度：补充相关素材和论证依据，提升该维度竞争力。")
        elif d.level == "中" and d.score / d.max_score < 0.60:
            suggestions.append(f"优化{d.name}维度：当前得分 {d.score}/{d.max_score}，仍有提升空间。")

    if not suggestions:
        suggestions = ["各维度评分均衡，可重点关注市场推广和院校对接。"]

    suggestions.append("建议在选题论证会上重点讨论标注'需人工确认'的评分项。")
    return suggestions[:5]


def _generate_verdict(total, grade, submission) -> str:
    """Generate one-line verdict."""
    book = submission.form.书名 or "本选题"
    author = submission.form.作者 or "作者"
    if total >= 90:
        return f"选题质量优秀，作者团队实力突出，赛道前景广阔，建议重点跟进、优先立项。"
    elif total >= 80:
        return f"选题整体质量良好，{author}的学术背景为选题提供了坚实基础，建议跟进并关注差异化策略。"
    elif total >= 65:
        return f"选题具备一定可行性，但部分维度有待加强，建议补充论证材料后重新评估。"
    elif total >= 50:
        return f"选题存在较多不确定因素，建议暂缓推进，等待时机成熟或选题方案优化后再议。"
    else:
        return f"选题在多个核心维度上表现不足，建议否决当前方案，重新考虑选题方向。"
