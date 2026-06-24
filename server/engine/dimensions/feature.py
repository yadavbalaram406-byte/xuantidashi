"""D3: 特色与创新 (20 pts) — 关键词多标签分类."""

from server.engine.base import ScoringRule, BaseScorer, ScoringContext
from server.models.scoring import RuleResult, RuleMode


class GangKeSaiZhengRule(ScoringRule):
    rule_id = "gang_ke_sai_zheng"
    description = "岗课赛证融合"
    max_points = 3.0
    mode = RuleMode.AUTO

    STRONG = ["岗课赛证", "课证融合", "赛教融合", "课赛融合", "书证融通"]
    WEAK = ["1\\+X", "技能大赛", "技能高考", "职业资格", "技能等级", "职业认证", "岗位技能"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        import re
        text = ctx.submission.full_text
        strong = [kw for kw in self.STRONG if kw in text]
        weak = [kw for kw in self.WEAK if re.search(kw, text)]
        if strong:
            return self._result(3, f"明确岗课赛证融合: {', '.join(strong)}")
        if len(weak) >= 3:
            return self._result(2, f"多项技能/赛事对接: {', '.join(weak[:4])}")
        if weak:
            return self._result(1, f"提及: {weak[0]}")
        return self._result(0, "未涉及岗课赛证")


class SchoolEnterpriseRule(ScoringRule):
    rule_id = "school_enterprise"
    description = "校企联合/产教融合"
    max_points = 3.0
    mode = RuleMode.AUTO

    STRONG = ["校企合作", "产教联合", "产教融合共同体", "产业学院", "市域产教联合体"]
    WEAK = ["校企", "产教融合", "企业参与", "行业企业", "医教协同", "园校合作",
             "企业技师", "企业专家", "企业技术人员", "一线工作者"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        strong = [kw for kw in self.STRONG if kw in text]
        weak = [kw for kw in self.WEAK if kw in text]
        if strong:
            return self._result(3, f"明确校企合作机制: {', '.join(strong)}")
        if len(weak) >= 3:
            return self._result(2, f"多项企业参与: {', '.join(weak[:4])}")
        if weak:
            return self._result(1, f"提及: {weak[0]}")
        return self._result(0, "未涉及校企合作")


class QualityCourseRule(ScoringRule):
    rule_id = "quality_course"
    description = "精品课程配套（国家/省/校级）"
    max_points = 4.0
    mode = RuleMode.AUTO

    NATIONAL = ["国家在线精品课程", "国家级精品课", "国家精品课程", "国家级一流课程"]
    PROVINCIAL = ["省级精品课", "省级一流课程", "省级在线精品课程"]
    SCHOOL = ["校级精品课", "在线课程", "精品课程", "MOOC", "在线开放课程"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        national = [kw for kw in self.NATIONAL if kw in text]
        provincial = [kw for kw in self.PROVINCIAL if kw in text]
        school = [kw for kw in self.SCHOOL if kw in text]

        if national:
            return self._result(4, f"国家精品课: {national[0]}")
        if provincial:
            return self._result(3, f"省级精品课: {provincial[0]}")
        if school:
            return self._result(2, f"有在线课程配套: {school[0]}")
        return self._result(0, "未提及精品课程")


class DigitalResourceRule(ScoringRule):
    rule_id = "digital_resource"
    description = "数字资源配套（视频/音频/文字/智能体）"
    max_points = 4.0
    mode = RuleMode.AUTO

    CATEGORIES = {
        "视频": ["微课", "视频", "动画", "录屏", "教学录像", "演示视频"],
        "音频": ["音频", "配音", "听力", "录音"],
        "智能体": ["智能体", "AI助手", "AI问答", "问答智能体", "智能问答"],
        "课件": ["课件", "PPT", "教案", "教学设计"],
        "习题": ["习题", "题库", "试题", "测验", "试卷"],
        "平台": ["在线课程", "MOOC", "SPOC", "学习平台", "智慧教学"],
    }

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        found_cats = []
        for cat, kws in self.CATEGORIES.items():
            if any(kw in text for kw in kws):
                found_cats.append(cat)

        if len(found_cats) >= 5:
            return self._result(4, f"丰富的数字资源: {', '.join(found_cats)}")
        elif len(found_cats) >= 3:
            return self._result(3, f"多项数字资源: {', '.join(found_cats)}")
        elif len(found_cats) >= 1:
            return self._result(2, f"数字资源: {', '.join(found_cats)}")
        return self._result(0, "未提及数字资源")


class FormatInnovationRule(ScoringRule):
    rule_id = "format_innovation"
    description = "教材呈现形式创新（活页式/工单式/手册式/项目任务式）"
    max_points = 3.0
    mode = RuleMode.AUTO

    INNOVATIVE = ["活页式", "工单式", "手册式", "工作手册式", "融媒体"]
    GOOD = ["项目任务式", "模块化", "任务驱动", "案例引导式", "项目式", "情境式"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        innovative = [kw for kw in self.INNOVATIVE if kw in text]
        good = [kw for kw in self.GOOD if kw in text]
        if innovative:
            return self._result(3, f"新型教材形式: {', '.join(innovative)}")
        if len(good) >= 2:
            return self._result(2, f"较好的呈现形式: {', '.join(good)}")
        if good:
            return self._result(1, f"呈现形式: {good[0]}")
        return self._result(0.5, "传统教材形式")


class CurriculumIdeologyRule(ScoringRule):
    rule_id = "curriculum_ideology"
    description = "课程思政融合"
    max_points = 3.0
    mode = RuleMode.AUTO

    STRONG = ["课程思政", "立德树人", "德技并修", "三全育人"]
    WEAK = ["思政", "德育", "价值观", "核心素养", "职业素养", "工匠精神",
             "仁爱", "文化育人", "中华优秀传统文化", "劳动教育"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        strong = [kw for kw in self.STRONG if kw in text]
        weak = [kw for kw in self.WEAK if kw in text]
        if strong:
            return self._result(3, f"明确课程思政: {', '.join(strong)}")
        if len(weak) >= 2:
            return self._result(2, f"涉及思政/素养: {', '.join(weak[:3])}")
        if weak:
            return self._result(1, f"提及: {weak[0]}")
        return self._result(0, "未涉及课程思政")


class FeatureScorer(BaseScorer):
    dimension_name = "特色与创新"
    dimension_key = "feature"
    max_score = 20.0
    rules = [
        GangKeSaiZhengRule(),
        SchoolEnterpriseRule(),
        QualityCourseRule(),
        DigitalResourceRule(),
        FormatInnovationRule(),
        CurriculumIdeologyRule(),
    ]
