"""D1: 作者团队 (20 pts)."""

from server.engine.base import ScoringRule, BaseScorer, ScoringContext, text_contains_any
from server.models.scoring import RuleResult, RuleMode


class TitleRule(ScoringRule):
    rule_id = "author_title"
    description = "作者职称"
    max_points = 5.0
    mode = RuleMode.AUTO

    TITLE_SCORES = [
        (["正高", "教授", "研究员", "正高三级", "正高级", "三级教授"], 5),
        (["副高", "副教授", "副研究员", "高工", "高级工程师", "高级讲师"], 3),
        (["秘书长", "副秘书长", "会长", "副会长", "理事长", "副理事长", "教研员"], 3),
        (["讲师", "中级", "工程师"], 2),
        (["助教", "初级", "助理"], 1),
    ]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        title = ctx.submission.form.职务职称
        for keywords, score in self.TITLE_SCORES:
            if text_contains_any(title, keywords):
                return self._result(score, f"职务职称: {title}")
        return self._result(1, f"职务职称: {title or '(未填写)'}", confidence=0.5)


class SchoolLevelRule(ScoringRule):
    rule_id = "school_level"
    description = "所属学校级别"
    max_points = 3.0
    mode = RuleMode.SEMI

    # Known 双高院校 (abbreviated list for matching)
    SHUANG_GAO_KEYWORDS = [
        "深圳职业技术大学", "深圳信息职业技术学院", "金华职业技术大学",
        "无锡职业技术学院", "北京电子科技职业学院", "天津职业大学",
        "陕西工业职业技术学院", "重庆电子科技职业大学", "山东商业职业技术学院",
        "浙江机电职业技术大学", "黄河水利职业技术学院", "武汉船舶职业技术学院",
        "常州信息职业技术学院", "成都航空职业技术学院", "昆明冶金高等专科学校",
        "北京工业职业技术学院", "河北工业职业技术大学", "山西工程科技职业大学",
        "辽宁省交通高等专科学校", "长春汽车职业技术大学", "哈尔滨职业技术学院",
        "芜湖职业技术学院", "福建船政交通职业学院", "九江职业技术学院",
        "湖南铁道职业技术学院", "广西建设职业技术学院", "贵州交通职业技术学院",
        "宁夏职业技术学院", "新疆农业职业技术大学",
    ]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        unit = ctx.submission.form.作者单位
        if not unit:
            return self._result(1, "作者单位未填写", confidence=0.3, needs_review=True, review_reason="缺少学校信息")

        # Check 双高
        for kw in self.SHUANG_GAO_KEYWORDS:
            if kw in unit:
                return self._result(3, f"双高院校: {unit}", confidence=0.85)

        # Check key universities
        is_key = any(kw in unit for kw in [
            "大学", "师范大学", "科技大学", "医科大学", "交通大学",
            "理工", "工程大学", "学院",
        ])
        if "大学" in unit:
            return self._result(2, f"本科院校: {unit}")
        if "职业技术学院" in unit or "职业学院" in unit or "高等专科" in unit:
            return self._result(2, f"高职院校: {unit}")
        if "学校" in unit and ("中等" in unit or "中职" in unit or "中专" in unit):
            return self._result(1, f"中职学校: {unit}")

        return self._result(1.5, f"学校: {unit}", confidence=0.5, needs_review=True, review_reason="学校级别无法自动判定")


class GuiguiExperienceRule(ScoringRule):
    rule_id = "guigui_experience"
    description = "主编是否出版过国规、省规教材"
    max_points = 5.0
    mode = RuleMode.SEMI

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        author = ctx.submission.form.作者
        if not author:
            return self._result(0, "作者信息缺失", confidence=0.3, needs_review=True, review_reason="无法检索：缺少作者姓名")

        # Search catalog
        guigui_books = [e for e in ctx.catalog_entries if author in e.author and e.is_guigui]

        if not guigui_books:
            # Try with just last name + first name
            for e in ctx.catalog_entries:
                if author in e.author:
                    guigui_books.append(e)

        guigui_count = len(guigui_books)

        if guigui_count >= 3:
            return self._result(5, f"该作者有 {guigui_count} 本国规教材", confidence=0.9)
        elif guigui_count >= 1:
            books_str = "、".join([b.book_name[:20] for b in guigui_books[:3]])
            return self._result(3, f"该作者有 {guigui_count} 本国规教材: {books_str}", confidence=0.8)
        else:
            return self._result(0, f"未在国规目录中找到作者'{author}'的教材",
                                confidence=0.6, needs_review=True,
                                review_reason=f"需确认作者'{author}'是否有遗漏的省规/国规教材")


class TeamSizeRule(ScoringRule):
    rule_id = "team_size"
    description = "编写团队规模（主编+副主编+参编≥3人）"
    max_points = 2.0
    mode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        bio = ctx.submission.form.作者简介 + " " + ctx.submission.full_text
        import re

        # Count from explicit editor lists
        editor_count = 0
        for pat in [r'主编[：:]\s*(.+?)(?:副主编|参编|$)', r'副主编[：:]\s*(.+?)(?:参编|$)', r'参编[：:]\s*(.+?)$']:
            m = re.search(pat, bio)
            if m:
                names = re.split(r'[、，,\s]+', m.group(1).strip())
                editor_count += len([n for n in names if len(n) >= 2])

        # Also check ToC reviewers
        if ctx.submission.目录结构 and ctx.submission.目录结构.projects:
            reviewers = set()
            for p in ctx.submission.目录结构.projects:
                if p.reviewer and len(p.reviewer) >= 2:
                    reviewers.add(p.reviewer)
            editor_count = max(editor_count, len(reviewers) + 1)

        if editor_count >= 5:
            return self._result(2, f"编写团队约 {editor_count} 人（含主编/副主编/参编/审稿）")
        elif editor_count >= 3:
            return self._result(1.5, f"编写团队约 {editor_count} 人")
        elif editor_count >= 1:
            return self._result(1, f"编写团队约 {editor_count} 人", confidence=0.6, needs_review=True, review_reason="需确认完整参编名单")
        return self._result(1, "未检测到明确的多编者信息", confidence=0.4)


class ExpertTitleRule(ScoringRule):
    rule_id = "expert_title"
    description = "名师/特级/带头人/工匠等称号"
    max_points = 3.0
    mode = RuleMode.AUTO

    KEYWORDS = ["名师", "特级教师", "专业带头人", "学科带头人", "大国工匠", "能工巧匠",
                 "技能大师", "首席技师", "全国优秀教师", "教学名师", "双师型",
                 "政府津贴", "突出贡献", "五一劳动", "技术能手",
                 "副秘书长", "秘书长", "会长", "教研会", "教学研究会",
                 "全国.*评委", "技能大赛.*奖"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.form.作者简介 + " " + ctx.submission.form.职务职称 + " " + getattr(ctx.submission.form, '作者身份类型', '')
        if not text.strip():
            return self._result(0, "缺少作者简介和职务职称信息")

        found = [kw for kw in self.KEYWORDS if kw in text]
        if len(found) >= 3:
            return self._result(3, f"多项专家称号: {', '.join(found[:5])}")
        elif len(found) >= 1:
            return self._result(2, f"专家称号: {', '.join(found)}")
        return self._result(0, "未检测到名师/特级/带头人称号")


class EnterpriseParticipationRule(ScoringRule):
    rule_id = "enterprise_participation"
    description = "企业专家/行业权威参与编写"
    max_points = 2.0
    mode = RuleMode.AUTO

    KEYWORDS = ["企业", "公司", "医院", "行业", "产业", "一线", "临床",
                 "校企合作", "产教融合", "医教协同", "园校合作"]

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        text = ctx.submission.full_text
        found = [kw for kw in self.KEYWORDS if kw in text]
        if len(found) >= 3:
            return self._result(2, f"检测到企业/行业参与: {', '.join(found[:4])}")
        elif len(found) >= 1:
            return self._result(1, f"提及企业/行业参与: {found[0]}")
        return self._result(0, "未检测到明确的企业/行业参与信息")


class AuthorScorer(BaseScorer):
    dimension_name = "作者团队"
    dimension_key = "author"
    max_score = 20.0
    rules = [
        TitleRule(),
        SchoolLevelRule(),
        GuiguiExperienceRule(),
        TeamSizeRule(),
        ExpertTitleRule(),
        EnterpriseParticipationRule(),
    ]
