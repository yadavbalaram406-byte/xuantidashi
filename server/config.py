"""Server configuration — paths, constants."""

from pathlib import Path

# Repository root (parent of server/)
ROOT = Path(__file__).resolve().parent.parent

# Source data directories
CATALOG_DIR = ROOT / "十四五规划教材清单"
POLICY_DIR = ROOT / "职业教育政策文件"
SUBMISSION_DIR = ROOT / "选题单"

# Server runtime data (gitignored)
DATA_DIR = ROOT / "server" / "data"
SUBMISSION_STORE = DATA_DIR / "submissions"
SCORE_STORE = DATA_DIR / "scores"
CATALOG_INDEX_PATH = DATA_DIR / "catalog_index.json"
POLICY_INDEX_PATH = DATA_DIR / "policy_index.json"

# Ensure runtime dirs exist
for d in [SUBMISSION_STORE, SCORE_STORE]:
    d.mkdir(parents=True, exist_ok=True)

# Catalog files
CATALOG_FILES = {
    "中职": CATALOG_DIR / "中职分册.xlsx",
    "高职": CATALOG_DIR / "高职分册.xlsx",
}

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "author": 0.20,
    "content": 0.20,
    "feature": 0.20,
    "market": 0.25,
    "policy_fit": 0.15,
}

# Grade thresholds: (min_score, grade, recommendation_label, recommendation_key)
GRADE_THRESHOLDS = [
    (90, "A", "重点跟进", "strong"),
    (80, "B+", "建议跟进", "follow"),
    (65, "B", "可跟进", "hold"),
    (50, "C", "暂缓观望", "hold"),
    (0, "D", "建议否决", "reject"),
]

# Known 双高院校 keywords (partial match)
SHUANG_GAO_SCHOOLS = [
    "北京电子科技职业学院", "北京工业职业技术学院", "天津职业大学",
    "天津医学高等专科学校", "河北工业职业技术大学", "山西工程科技职业大学",
    "内蒙古机电职业技术学院", "辽宁省交通高等专科学校", "长春汽车职业技术大学",
    "哈尔滨职业技术学院", "上海工艺美术职业学院", "无锡职业技术学院",
    "常州信息职业技术学院", "浙江机电职业技术大学", "金华职业技术大学",
    "芜湖职业技术学院", "福建船政交通职业学院", "九江职业技术学院",
    "山东商业职业技术学院", "黄河水利职业技术学院", "武汉船舶职业技术学院",
    "湖南铁道职业技术学院", "深圳职业技术大学", "深圳信息职业技术学院",
    "广西建设职业技术学院", "重庆电子科技职业大学", "成都航空职业技术学院",
    "贵州交通职业技术学院", "昆明冶金高等专科学校", "陕西工业职业技术学院",
    "兰州资源环境职业技术大学", "宁夏职业技术学院", "新疆农业职业技术大学",
    "北京市商业学校", "天津市第一商业学校", "上海市工业技术学校",
]

# Policy hot keywords for matching
POLICY_KEYWORDS = [
    "产教融合", "校企合作", "数字化转型", "数字资源", "活页式教材",
    "工作手册式教材", "课程思政", "立德树人", "三教改革", "岗课赛证",
    "1+X证书", "现代学徒制", "双师型教师", "国家规划教材", "教学标准",
    "人才培养方案", "职业能力", "实践教学", "德技并修", "教育强国",
    "托育", "婴幼儿照护", "普惠托育", "回应性照护", "保教并重",
    "三孩政策", "健康中国", "职业技能", "高技能人才", "大国工匠",
    "在线精品课程", "混合式教学", "虚拟仿真", "模块化教学",
]
