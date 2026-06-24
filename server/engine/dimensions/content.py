"""D2: 内容质量 (20 pts) — 方案A: 基于选题单自身目录的内容完整度评估."""

import re
from server.engine.base import ScoringRule, BaseScorer, ScoringContext, text_contains_any
from server.models.scoring import RuleResult, RuleMode


class TocCompletenessRule(ScoringRule):
    rule_id = "toc_completeness"
    description = "目录结构完整性（项目数量）"
    max_points = 5.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        toc = ctx.submission.目录结构
        if not toc or toc.project_count == 0:
            # Check if there's any mention of projects/chapters in the text
            text = ctx.submission.full_text
            proj_matches = len(re.findall(r'项目\d+', text))
            chapter_matches = len(re.findall(r'第[一二三四五六七八九十\d]+章', text))
            if proj_matches >= 5:
                return self._result(3, f"正文中提及约 {proj_matches} 个项目", confidence=0.6)
            elif chapter_matches >= 5:
                return self._result(3, f"正文中提及约 {chapter_matches} 章", confidence=0.6)
            elif proj_matches >= 3 or chapter_matches >= 3:
                return self._result(2, f"正文中提及 {max(proj_matches, chapter_matches)} 个项目/章", confidence=0.5)
            return self._result(1, "未检测到目录结构，正文中也未找到足够的章节信息",
                                confidence=0.4, needs_review=True, review_reason="请补充选题目录或详细章节列表")

        pc = toc.project_count
        if pc >= 10:
            return self._result(5, f"共 {pc} 个项目，内容体系完整")
        elif pc >= 8:
            return self._result(4, f"共 {pc} 个项目")
        elif pc >= 5:
            return self._result(3, f"共 {pc} 个项目")
        else:
            return self._result(2, f"共 {pc} 个项目，建议扩充")


class TocHierarchyRule(ScoringRule):
    rule_id = "toc_hierarchy"
    description = "目录层级深度（项目-任务-案例三级结构）"
    max_points = 5.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        toc = ctx.submission.目录结构
        if not toc or toc.project_count == 0:
            # Check from text
            text = ctx.submission.full_text
            has_three = bool(re.search(r'(任务\d+|案例\d+)', text))
            if has_three:
                return self._result(3, "正文显示有任务和案例层级", confidence=0.5)
            return self._result(1, "无法确定目录层级")

        if toc.has_three_level:
            return self._result(5, "具有项目→任务→案例三级目录结构")
        elif toc.task_count > 0:
            return self._result(3, f"具有二级结构（{toc.project_count}项目/{toc.task_count}任务）")
        return self._result(2, f"仅有一级项目结构（{toc.project_count}个项目）")


class CaseRichnessRule(ScoringRule):
    rule_id = "case_richness"
    description = "案例丰富程度"
    max_points = 3.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        toc = ctx.submission.目录结构
        cc = toc.case_count if toc else 0

        if cc == 0:
            # Try from text
            text = ctx.submission.full_text
            cc = len(re.findall(r'案例\d+', text)) or len(re.findall(r'案例', text))

        if cc >= 50:
            return self._result(3, f"共 {cc} 个案例，实践素材丰富")
        elif cc >= 20:
            return self._result(2, f"共 {cc} 个案例")
        elif cc > 0:
            return self._result(1, f"共 {cc} 个案例，建议增加实操案例")
        return self._result(0.5, "未检测到案例", confidence=0.3)


class CreditHoursRule(ScoringRule):
    rule_id = "credit_hours"
    description = "明确标注学时安排"
    max_points = 2.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        patterns = [
            (r'学时', 2), (r'课时', 2), (r'教学时间', 1.5),
            (r'每周.*课时', 2), (r'上机.*学时', 2),
        ]
        for pat, score in patterns:
            if re.search(pat, text):
                m = re.search(r'.{0,30}' + pat + r'.{0,50}', text)
                evidence = m.group(0)[:120] if m else f"包含'{pat}'相关描述"
                return self._result(score, evidence)
        return self._result(0, "未标注学时安排")


class AssessmentRule(ScoringRule):
    rule_id = "assessment"
    description = "包含考核/评价/测评内容"
    max_points = 3.0
    mode = RuleMode.AUTO

    KEYWORDS = ["考核", "检测", "评价", "测评", "评估", "习题", "试题",
                 "技能认证", "举一反三", "项目检测", "学习评估"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        found = [kw for kw in self.KEYWORDS if kw in text]
        if len(found) >= 5:
            return self._result(3, f"包含多种考核形式: {', '.join(found[:5])}")
        elif len(found) >= 2:
            return self._result(2, f"包含考核内容: {', '.join(found)}")
        elif found:
            return self._result(1, f"提及考核: {found[0]}")
        return self._result(0, "未提及考核/评价机制")


class StandardAlignmentRule(ScoringRule):
    rule_id = "standard_alignment"
    description = "对接教学标准/考纲/技能标准"
    max_points = 2.0
    mode = RuleMode.AUTO

    KEYWORDS = ["教学标准", "课程标准", "考试大纲", "技能高考", "1\\+X",
                 "职业标准", "专业标准", "技能标准", "国家专业教学标准",
                 "职业技能", "认证大纲", "技能考试", "等级标准"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        found = [kw for kw in self.KEYWORDS if re.search(kw, text)]
        if len(found) >= 2:
            return self._result(2, f"提及多个标准对接: {', '.join(found[:3])}")
        elif found:
            return self._result(1, f"提及标准: {found[0]}")
        return self._result(0, "未提及教学标准/考纲对接")


class ContentScorer(BaseScorer):
    dimension_name = "内容质量"
    dimension_key = "content"
    max_score = 15.0
    rules = [
        TocCompletenessRule(),
        TocHierarchyRule(),
        CaseRichnessRule(),
        StandardAlignmentRule(),
    ]
