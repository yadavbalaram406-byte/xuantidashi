"""D4: 市场匹配 (25 pts) — catalog + audience based market analysis.

注：政策关键词信号已统一归口到 D5「政策与国规契合」维度，本维度只衡量
纯市场因素（供给量、读者覆盖、院校规模、竞品差异），避免与 D5 重复计分。
"""

import re
from server.engine.base import ScoringRule, BaseScorer, ScoringContext
from server.models.scoring import RuleResult, RuleMode


class CatalogSupplyRule(ScoringRule):
    rule_id = "catalog_supply"
    description = "同类教材市场供给量（越少越利好，niche策略）"
    max_points = 7.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        count = ctx.catalog_major_count
        if count == 0:
            return self._result(4, "无法确定同类教材数量", confidence=0.3, needs_review=True, review_reason="缺少专业领域数据")

        # Niche premium: fewer competitors = higher score
        if count <= 20:
            return self._result(7, f"同类国规教材仅 {count} 本，市场供给较少（niche优势）")
        elif count <= 100:
            return self._result(5, f"同类国规教材约 {count} 本，市场有一定空间")
        elif count <= 300:
            return self._result(4, f"同类国规教材约 {count} 本，竞争较激烈")
        elif count <= 600:
            return self._result(2, f"同类国规教材 {count} 本，市场较为饱和")
        else:
            return self._result(1, f"同类国规教材 {count} 本，市场高度饱和")


class AudienceCoverageRule(ScoringRule):
    rule_id = "audience_coverage"
    description = "读者覆盖面广度"
    max_points = 6.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        audience = ctx.submission.form.读者对象
        if not audience:
            return self._result(2, "未填写读者对象", confidence=0.3, needs_review=True, review_reason="缺少读者信息")

        # Count distinct audience segments
        segments = re.split(r'[、，,;；、]', audience)
        segments = [s.strip() for s in segments if s.strip() and len(s.strip()) > 2]
        count = len(segments)

        # Check breadth indicators
        has_multi_level = any(kw in audience for kw in ["中职", "高职", "本科", "专科", "中高职", "本专科"])
        has_multi_major = any(kw in audience for kw in ["等专业", "等相关专业", "等", "多个专业"])

        if count >= 5 or (has_multi_level and has_multi_major):
            return self._result(6, f"覆盖{count}个读者群体: {audience[:80]}")
        elif count >= 3:
            return self._result(5, f"覆盖{count}个读者群体")
        elif count >= 2:
            return self._result(3, f"覆盖{count}个读者群体: {audience[:80]}")
        return self._result(2, f"读者对象: {audience[:80]}")


class SchoolCountRule(ScoringRule):
    rule_id = "school_count"
    description = "开设院校数量评估"
    max_points = 7.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        # Use catalog as proxy: matching majors' distribution
        text = ctx.submission.full_text
        audience = ctx.submission.form.读者对象

        # Infer from text mentions of target institutions
        numbers = re.findall(r'(\d+)\s*所', text)
        if numbers:
            school_count = max(int(n) for n in numbers)
            if school_count >= 500:
                return self._result(7, f"预计覆盖 {school_count}+ 所院校（来自申报单）")
            elif school_count >= 100:
                return self._result(5, f"预计覆盖 {school_count}+ 所院校")
            elif school_count >= 50:
                return self._result(4, f"预计覆盖 {school_count}+ 所院校")

        # Default estimation based on audience
        if "中职" in audience and "高职" in audience:
            return self._result(5, "面向中高职，院校基数较大", confidence=0.6)
        elif "高职" in audience or "本科" in audience:
            return self._result(4, "面向高职/本科层次", confidence=0.5)
        elif "中职" in audience:
            return self._result(4, "面向中职层次", confidence=0.5)
        return self._result(2, "院校覆盖面无法确定", confidence=0.3, needs_review=True, review_reason="需人工评估院校覆盖范围")


class CompetitionLevelRule(ScoringRule):
    rule_id = "competition_level"
    description = "竞品差异化空间"
    max_points = 5.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        # Check if submission claims differentiation
        diff_keywords = ["差异化", "创新", "独特", "首创", "唯一", "填补", "空白",
                          "缺乏", "少见", "稀缺", "突破", "护城河", "优势"]
        found = [kw for kw in diff_keywords if kw in text]

        major_count = ctx.catalog_major_count
        if major_count > 0 and major_count <= 50:
            return self._result(5, f"赛道竞品少（{major_count}本），差异化空间大")
        elif len(found) >= 3:
            return self._result(3, f"有差异化意识: {', '.join(found[:3])}")
        elif found:
            return self._result(2, f"提及差异化: {found[0]}")
        return self._result(1, "未明确差异化策略")


class MarketScorer(BaseScorer):
    dimension_name = "市场匹配"
    dimension_key = "market"
    max_score = 25.0
    rules = [
        CatalogSupplyRule(),
        AudienceCoverageRule(),
        SchoolCountRule(),
        CompetitionLevelRule(),
    ]
