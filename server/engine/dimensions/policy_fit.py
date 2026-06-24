"""D5: 政策与国规契合 (15 pts)."""

from server.engine.base import ScoringRule, BaseScorer, ScoringContext
from server.models.scoring import RuleResult, RuleMode


class PolicyKeywordOverlapRule(ScoringRule):
    rule_id = "policy_keyword_overlap"
    description = "政策关键词重合度"
    max_points = 5.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        hits = ctx.policy_keyword_hits
        if not hits:
            return self._result(1, "无政策关键词匹配", confidence=0.3, needs_review=True, review_reason="需人工对照政策判断")

        unique = len(hits)
        if unique >= 8:
            return self._result(5, f"与{unique}个政策关键词高度重合")
        elif unique >= 5:
            return self._result(4, f"与{unique}个政策关键词重合")
        elif unique >= 3:
            return self._result(3, f"与{unique}个政策关键词相关")
        return self._result(2, f"仅{unique}个政策关键词匹配")


class GuiguiDirectionRule(ScoringRule):
    rule_id = "guigui_direction"
    description = "与国规教材方向对齐度"
    max_points = 5.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        count = ctx.catalog_major_count
        if count == 0:
            return self._result(2, "无法确定国规方向对齐度", confidence=0.3, needs_review=True, review_reason="缺少专业领域数据")

        # More entries = more established direction, easier to fit in
        if count >= 300:
            return self._result(5, f"该领域国规教材丰富（{count}本），方向成熟度高")
        elif count >= 100:
            return self._result(4, f"该领域国规教材较多（{count}本），方向明确")
        elif count >= 50:
            return self._result(3, f"该领域有一定国规教材（{count}本）")
        elif count >= 10:
            return self._result(2, f"该领域国规教材较少（{count}本），方向待培育")
        return self._result(1, f"该领域国规教材极少（{count}本）")


class TeachingReformRule(ScoringRule):
    rule_id = "teaching_reform"
    description = "教改热点对齐度（数字化、产教融合、活页式等）"
    max_points = 5.0
    mode = RuleMode.AUTO

    REFORM_HOTSPOTS = {
        "数字化转型": ["数字化", "数字教材", "虚拟仿真", "智慧教学", "AI", "智能", "在线课程"],
        "产教融合": ["产教融合", "校企合作", "工学结合", "现代学徒制", "产业学院"],
        "教材改革": ["活页式", "工作手册式", "新型教材", "融媒体", "模块化"],
        "教学模式": ["混合式教学", "翻转课堂", "项目化教学", "任务驱动", "做中教"],
        "评价改革": ["过程性评价", "多元评价", "技能评价", "综合评价"],
    }

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        aligned_areas = []
        for area, kws in self.REFORM_HOTSPOTS.items():
            if any(kw in text for kw in kws):
                aligned_areas.append(area)

        count = len(aligned_areas)
        if count >= 4:
            return self._result(5, f"全面对齐教改热点: {', '.join(aligned_areas)}")
        elif count >= 3:
            return self._result(4, f"涉及多项教改热点: {', '.join(aligned_areas)}")
        elif count >= 2:
            return self._result(3, f"涉及教改热点: {', '.join(aligned_areas)}")
        elif count >= 1:
            return self._result(2, f"涉及: {aligned_areas[0]}")
        return self._result(1, "未明确涉及教改热点")


class PolicyFitScorer(BaseScorer):
    dimension_name = "政策与国规契合"
    dimension_key = "policy_fit"
    max_score = 15.0
    rules = [
        PolicyKeywordOverlapRule(),
        GuiguiDirectionRule(),
        TeachingReformRule(),
    ]
