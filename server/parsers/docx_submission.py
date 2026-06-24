"""Parse submission .docx files into ParsedSubmission.

Handles two docx formats:
1. Table-based (e.g., 图形图像处理): form fields in Table 0, ToC in Table 1
2. Paragraph-based (e.g., 婴幼儿两本): form fields as label→value paragraph pairs
"""

import re
import uuid
import logging
from pathlib import Path
from typing import List, Optional, Tuple, Dict

from docx import Document as DocxDocument

from server.models.submission import (
    ParsedSubmission, FormFields, TocStructure, TocProject, TocTask
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
#  Label normalization
# ─────────────────────────────────────────────────────────

LABEL_MAP: Dict[str, Optional[str]] = {
    "报送日期": "报送日期", "编辑部": "编辑部", "编室选题编号": "编室选题编号",
    "丛书名": "丛书名", "丛 书 名": "丛书名",
    "书名": "书名", "书    名": "书名",
    "开本": "开本", "开   本": "开本",
    "估价": "估价", "估   价": "估价",
    "作者": "作者",
    "著作方式": "著作方式",
    "作者单位": "作者单位", "作者\n单位": "作者单位", "单位": "作者单位",
    "职务职称": "职务职称", "职务\n职称": "职务职称",
    "作者专业": "作者专业", "作者\n专业": "作者专业", "专业": "作者专业",
    "联系电话": "联系电话", "联系\n电话": "联系电话",
    "读者对象": "读者对象",
    "稿酬方式": "稿酬方式", "稿酬标准": "稿酬标准",
    "出版方式": "出版方式", "出版\n方式": "出版方式",
    "书稿来源": "书稿来源", "书稿\n来源": "书稿来源",
    "预估字数": "预估字数", "预估字数（千字）": "预估字数",
    "预计销量": "预计销量", "预计销量（万册）": "预计销量", "预计销量（册）": "预计销量",
    "装帧形式": "装帧形式", "装帧\n形式": "装帧形式",
    "成品尺寸": "成品尺寸",
    "颜色": "颜色",
    "封面用纸": "封面用纸",
    "内文用纸": "内文用纸",
    "印数": "印数",
    "交稿时间": "预计交稿时间", "预计交稿时间": "预计交稿时间",
    "预计发稿时间": "预计交稿时间",
    "预计出版时间": "预计出版时间",
    "是否引进版权": "是否引进版权",
    "责任编辑": "责任编辑", "责任\n编辑": "责任编辑",
    "作者简介": "作者简介",
    "内容提要": "内容提要",
    "前期投入": None,
    # Additional fields found in newer form versions
    "作者身份类型": "作者身份类型",
    "曾出规划教材": "曾出规划教材",
    "资助费用": "资助费用",
}


def _canonical(text: str) -> Optional[str]:
    """Map raw label text to canonical field name."""
    cleaned = text.strip().rstrip("：:")
    cleaned_ns = cleaned.replace(" ", "").replace("\n", "")
    if cleaned in LABEL_MAP:
        return LABEL_MAP[cleaned]
    if cleaned_ns in LABEL_MAP:
        return LABEL_MAP[cleaned_ns]
    for key, val in LABEL_MAP.items():
        if key.replace(" ", "").replace("\n", "") == cleaned_ns:
            return val
    return None


def _is_field_label(text: str) -> bool:
    """Check if text looks like a field label."""
    return len(text.strip()) <= 15 and _canonical(text) is not None


def _is_section_header(text: str) -> Optional[str]:
    """Detect section headers. Returns canonical section name or None."""
    t = text.strip().rstrip("：:：")
    patterns = [
        (r'^选题分析$', '选题分析'),
        (r'^选题背景$', '选题背景'),
        (r'^选题价值$', '选题价值'),
        (r'^(教材特色|选题特色|本书特色如下[：:]?)$', '选题特色'),
        (r'^内容提要$', '内容提要'),
        (r'^(?:[一二三四五六七八九十\d]+[、.．]\s*)?目录(?:体例|框架)?(?:如下)?$', '目录'),
        (r'^附[：:]?\s*教材编写结构', '教材结构'),
        (r'^前言$', '前言'),
    ]
    for pat, name in patterns:
        if re.match(pat, t):
            return name
    return None


# ─────────────────────────────────────────────────────────
#  Format 1: Paragraph-based  (婴幼儿两本)
# ─────────────────────────────────────────────────────────

def _parse_paragraph_format(doc: DocxDocument, form: FormFields):
    """Parse paragraph-based format with label→value pairs."""
    lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    parsed: Dict[str, str] = {}

    i = 0
    while i < len(lines):
        line = lines[i]

        # Merged format line?
        if _is_merged_format_line(line):
            _parse_merged(line, parsed)
            i += 1
            continue

        canonical = _canonical(line)
        if not canonical:
            i += 1
            continue

        # Look ahead for value
        if i + 1 < len(lines):
            nxt = lines[i + 1]
            # Handle "作者" → "著作方式" → "主编" pattern
            if _is_field_label(nxt) and i + 2 < len(lines):
                canon2 = _canonical(nxt)
                val = lines[i + 2]
                if canon2 and not _is_field_label(val) and not _is_section_header(val):
                    # Extract author from "王秋红  主编"
                    if canon2 == "著作方式" and "主编" in val:
                        parts = val.split()
                        if parts and not parsed.get("作者"):
                            _set_best(parsed, "作者", parts[0])
                    _set_best(parsed, canon2, val)
                    i += 3
                    continue
            if not _is_section_header(nxt) and not _is_field_label(nxt):
                val = nxt
                # For long-text fields, accumulate following paragraphs
                LONG_TEXT_FIELDS = {"内容提要", "作者简介"}
                if canonical in LONG_TEXT_FIELDS:
                    j = i + 2
                    while j < len(lines):
                        next_line = lines[j]
                        if _is_field_label(next_line) or _is_section_header(next_line):
                            break
                        val += "\n" + next_line
                        j += 1
                # Handle "王秋红  主编" → extract author and 著作方式
                if canonical == "著作方式" and "主编" in val:
                    parts = val.split()
                    if parts and not parsed.get("作者"):
                        _set_best(parsed, "作者", parts[0])
                _set_best(parsed, canonical, val)
                i += 2
                continue
        i += 1

    _apply_parsed(parsed, form)


def _is_merged_format_line(text: str) -> bool:
    """Detect merged line with many format fields packed together."""
    indicators = ["稿酬方式", "出版方式", "装帧形式", "成品尺寸", "封面用纸", "内文用纸"]
    return sum(1 for ind in indicators if ind in text) >= 3


def _parse_merged(text: str, parsed: Dict[str, str]):
    """Extract fields from merged format line."""
    rules = [
        (r'稿酬方式', '稿酬方式'), (r'稿酬标准', '稿酬标准'),
        (r'出版方式\s*(\S+)', '出版方式'), (r'书稿来源\s*(\S*)', '书稿来源'),
        (r'预估字数[（(]千字[）)]\s*(\d+)', '预估字数'),
        (r'预计销量[（(]万册[）)]\s*([\d.]+)', '预计销量'),
        (r'装帧形式\s*(\S+)', '装帧形式'),
        (r'成品尺寸\s*([\d*×x\s]+)m', '成品尺寸'),
        (r'颜色\s*(\S+)', '颜色'),
        (r'封面用纸\s*(\S+)', '封面用纸'),
        (r'内文用纸\s*(\S+)', '内文用纸'),
        (r'印数\s*(\d+)', '印数'),
        (r'预计交稿时间\s*([\d.]+)', '预计交稿时间'),
        (r'预计出版时间\s*([\d.]+)', '预计出版时间'),
        (r'是否引进版权\s*(\S*)', '是否引进版权'),
        (r'责任编辑\s*(\S*)', '责任编辑'),
    ]
    for pat, field in rules:
        m = re.search(pat, text)
        if m and field:
            val = m.group(1).strip() if m.lastindex and m.group(1) else m.group(0).strip()
            if val:
                _set_best(parsed, field, val)


# ─────────────────────────────────────────────────────────
#  Format 2: Table-based  (图形图像处理, 传统文化)
# ─────────────────────────────────────────────────────────

# 单元格内可能打包多个"小标题：内容"段落（如作者简介＋内容提要＋选题价值合并在一格）
_INLINE_SECTION_HEADINGS = [
    ('作者简介', '作者简介'),
    ('内容提要', '内容提要'),
    ('内容简介', '内容提要'),
    ('选题价值', '_选题价值'),
    ('选题背景', '_选题背景'),
    ('选题特色', '_选题特色'),
    ('教材特色', '_选题特色'),
    ('本书特色', '_选题特色'),
    ('选题分析', '_选题分析'),
]


def _split_inline_sections(text: str) -> Optional[Dict[str, str]]:
    """拆分打包了多个"小标题：内容"段落的合并单元格。

    当文本中出现 ≥2 个不同的内联小标题（每个后跟冒号）时，按标题位置切分，
    每段内容归到对应字段；否则返回 None（交给原有单标题逻辑）。
    """
    matches = []  # (heading_start, content_start, field)
    for label, field in _INLINE_SECTION_HEADINGS:
        for m in re.finditer(r'(?:^|\n)\s*' + label + r'\s*[：:]', text):
            matches.append((m.start(), m.end(), field))
    if len({f for _, _, f in matches}) < 2:
        return None
    matches.sort()
    result: Dict[str, str] = {}
    for idx, (start, content_start, field) in enumerate(matches):
        end = matches[idx + 1][0] if idx + 1 < len(matches) else len(text)
        content = text[content_start:end].strip()
        if content and field not in result:  # 同字段取首次出现
            result[field] = content
    return result


def _parse_table_format(doc: DocxDocument, form: FormFields) -> Dict[str, str]:
    """Parse table-based format with variable column layouts.

    Instead of fixed column groups, scans each cell independently:
    - If a cell looks like a field label (via _canonical), the NEXT non-label cell is its value.
    - Handles merged cells (duplicate labels/values across adjacent cells are deduplicated).
    - Detects fully-merged section rows (内容提要, 选题价值, 作者简介, etc.).

    Returns the raw parsed dict for downstream section extraction.
    """
    parsed: Dict[str, str] = {}
    SECTION_ROW_MARKERS = [
        (r'^内容提要[：:]', '内容提要'),
        (r'^选题价值[：:]', '_选题价值'),
        (r'^选题背景[：:]', '_选题背景'),
        (r'^选题特色[：:]', '_选题特色'),
        (r'^(教材特色|本书特色)[：:]', '_选题特色'),
        (r'^选题分析[：:]', '_选题分析'),
        (r'^作者[情况简介]*介绍\s*$', '作者简介'),
        (r'^前言[：:]?', '_前言'),
    ]

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if not cells or all(not c for c in cells):
                continue
            n = len(cells)

            # ── Fully-merged section rows (all cells identical, long text) ──
            unique_texts = list(dict.fromkeys(cells))
            if len(unique_texts) == 1 and len(unique_texts[0]) > 50:
                text = unique_texts[0]
                # 合并单元格内打包了多个"小标题：内容" → 按内联标题拆分各归各位
                multi = _split_inline_sections(text)
                if multi:
                    for field, content in multi.items():
                        _set_best(parsed, field, content)
                    continue
                matched = False
                for pat, key in SECTION_ROW_MARKERS:
                    m = re.match(pat, text)
                    if m:
                        if key == '作者简介':
                            clean = re.sub(r'^作者[情况简介]*介绍\s*', '', text)
                            _set_best(parsed, '作者简介', clean)
                        else:
                            _set_best(parsed, key, text)
                        matched = True
                        break
                if not matched:
                    if len(text) > 80 and ('主编' in text or '教授' in text or '编写' in text):
                        _set_best(parsed, '作者简介', text)
                continue

            # ── Cell-level label→value scanning ──
            i = 0
            while i < n:
                cell_text = cells[i]
                if not cell_text:
                    i += 1
                    continue

                # Try inline "标签：值" pattern first
                inline_m = re.match(r'^(\S{2,8})[：:]\s*(.+)', cell_text, re.DOTALL)
                if inline_m:
                    inline_label = inline_m.group(1).strip().rstrip("：:")
                    inline_canon = _canonical(inline_label)
                    if inline_canon and inline_m.group(2).strip():
                        _set_best(parsed, inline_canon, inline_m.group(2).strip())
                        i += 1
                        continue

                # Check if this cell is a field label
                canon = _canonical(cell_text)
                if canon:
                    j = i + 1
                    while j < n:
                        next_text = cells[j]
                        if not next_text:
                            j += 1
                            continue
                        next_canon = _canonical(next_text)
                        if next_canon == canon:
                            j += 1  # skip duplicate label (merged cells)
                            continue
                        # Different label → value for current label is between i+1 and j-1
                        if next_canon is not None:
                            for k in range(i + 1, j):
                                if cells[k] and _canonical(cells[k]) is None:
                                    _set_best(parsed, canon, cells[k])
                            break
                        # Not a label → it's the value
                        if len(next_text) < 600:
                            _set_best(parsed, canon, next_text)
                        i = j
                        break
                    else:
                        for k in range(i + 1, n):
                            if cells[k] and _canonical(cells[k]) is None:
                                _set_best(parsed, canon, cells[k])
                                break
                i += 1

    _apply_parsed(parsed, form)
    return parsed


# ─────────────────────────────────────────────────────────
#  Shared helpers
# ─────────────────────────────────────────────────────────

def _set_best(parsed: Dict[str, str], key: str, value: str):
    """Set a parsed value, preferring longer one."""
    if not key or not value:
        return
    existing = parsed.get(key, "")
    if len(value) >= len(existing):
        parsed[key] = value.strip()


def _apply_parsed(parsed: Dict[str, str], form: FormFields):
    """Map parsed dict to FormFields model."""
    for key, value in parsed.items():
        if hasattr(form, key):
            existing = getattr(form, key)
            if not existing or len(value) > len(str(existing)):
                setattr(form, key, value)


# ─────────────────────────────────────────────────────────
#  Section text extraction (from paragraphs AND tables)
# ─────────────────────────────────────────────────────────

def _extract_sections(doc: DocxDocument, table_parsed: Optional[Dict[str, str]] = None) -> Dict[str, any]:
    """Extract named sections from document paragraphs and table cells.

    Returns dict with keys: 选题背景(str), 选题价值(list), 选题特色(list),
    选题分析(list), 作者简介(str), 书名(str), 作者(str), 副主编(list), 参编(list)
    """
    result: Dict[str, any] = {
        "选题背景": "", "选题价值": [], "选题特色": [],
        "选题分析": [], "作者简介": "", "书名": "", "作者": "",
        "副主编": [], "参编": [], "内容提要": "",
    }

    # ── First, extract from table-merged rows (优先级最高) ──
    if table_parsed:
        # _选题价值 → 选题价值
        tv = table_parsed.get('_选题价值', '')
        if tv:
            # Strip the "选题价值：" prefix
            tv_clean = re.sub(r'^选题价值[：:]\s*', '', tv)
            # Split by common paragraph markers
            items = re.split(r'(?:\d+[\.\、\．])|(?:[；;]\s*(?=[A-Z一-鿿]{3}))', tv_clean)
            items = [x.strip() for x in items if x.strip() and len(x.strip()) > 5]
            if items:
                result["选题价值"] = items

        tb = table_parsed.get('_选题背景', '')
        if tb and len(tb) > len(result["选题背景"]):
            result["选题背景"] = re.sub(r'^选题背景[：:]\s*', '', tb)

        ts = table_parsed.get('_选题特色', '')
        if ts:
            ts_clean = re.sub(r'^(教材特色|选题特色|本书特色)[：:]\s*', '', ts)
            items = re.split(r'(?:\d+[\.\、\．])|(?:[；;]\s*(?=[A-Z一-鿿]{3}))', ts_clean)
            items = [x.strip() for x in items if x.strip() and len(x.strip()) > 5]
            if items:
                for item in items:
                    if item not in result["选题特色"]:
                        result["选题特色"].append(item)

        ta = table_parsed.get('_选题分析', '')
        if ta:
            ta_clean = re.sub(r'^选题分析[：:]\s*', '', ta)
            items = re.split(r'(?:\d+[\.\、\．])|(?:[；;]\s*(?=[A-Z一-鿿]{3}))', ta_clean)
            items = [x.strip() for x in items if x.strip() and len(x.strip()) > 5]
            if items:
                for item in items:
                    if item not in result["选题分析"]:
                        result["选题分析"].append(item)

    # ── Also scan document paragraphs ──
    current_section: Optional[str] = None
    buf: List[str] = []

    def _flush():
        nonlocal current_section, buf
        if not current_section or not buf:
            return
        text = "\n".join(buf)
        if current_section == "选题背景":
            if len(text) > len(result["选题背景"]):
                result["选题背景"] = text
        elif current_section == "选题价值":
            for t in buf:
                t = re.sub(r'^\d+\s*[\.\、\．]+\s*', '', t).strip()
                if t and t not in result["选题价值"]:
                    result["选题价值"].append(t)
        elif current_section == "选题特色":
            for t in buf:
                if re.match(r'^(《[^》]+》|本教材|教材).*(?:特色|方面)', t):
                    continue
                t = re.sub(r'^\d+\s*[\.\、\．]+\s*', '', t).strip()
                if t and t not in result["选题特色"]:
                    result["选题特色"].append(t)
        elif current_section == "选题分析":
            for t in buf:
                if re.match(r'^(本书特色|教材特色)', t):
                    continue
                t_cleaned = re.sub(r'^\d+\s*[\.\、\．]+\s*', '', t).strip()
                if t_cleaned and t_cleaned not in result["选题分析"]:
                    result["选题分析"].append(t_cleaned)
        elif current_section == "内容提要":
            if len(text) > len(result["内容提要"]):
                result["内容提要"] = text[:2000]
        buf = []

    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue

        section = _is_section_header(t)
        if section:
            _flush()
            current_section = section
            buf = []
            continue

        if re.match(r'^主编[：:]\s*(.+)', t):
            result["作者"] = re.match(r'^主编[：:]\s*(.+)', t).group(1).split()[0]
            continue
        m = re.match(r'^副主编[：:]\s*(.+)', t)
        if m:
            result["副主编"] = [x.strip() for x in re.split(r'[\s,，]+', m.group(1)) if x.strip()]
            continue
        m = re.match(r'^参编[：:]\s*(.+)', t)
        if m:
            result["参编"] = [x.strip() for x in re.split(r'[\s,，]+', m.group(1)) if x.strip()]
            continue

        m = re.match(r'^《(.+)》$', t)
        if m and not result["书名"]:
            result["书名"] = m.group(1)
            continue

        if current_section is None and len(t) > 80:
            if any(kw in t for kw in ["教授", "高级", "主编", "主持", "课题", "发表"]):
                if len(t) > len(result.get("作者简介", "")):
                    result["作者简介"] = t

        if current_section:
            buf.append(t)

    _flush()
    return result


# ─────────────────────────────────────────────────────────
#  ToC extraction
# ─────────────────────────────────────────────────────────

def _extract_toc(table) -> Optional[TocStructure]:
    """Extract table of contents from Table 1."""
    projects: List[TocProject] = []
    current: Optional[TocProject] = None
    total_tasks, total_cases = 0, 0

    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells]
        unique = list(dict.fromkeys(cells))  # remove consecutive dupes
        if not unique or not unique[0]:
            continue

        first = unique[0]
        if re.match(r'^项目\d+', first) or (first.startswith("项目") and len(first) < 15):
            if current:
                projects.append(current)
            desc = unique[1] if len(unique) > 1 else ""
            tc, cc = _count_tasks_cases(desc)
            reviewer = _extract_reviewer(desc)
            current = TocProject(name=first, reviewer=reviewer, task_count=tc, case_count=cc)
            total_tasks += tc
            total_cases += cc
        elif current and first:
            desc = unique[1] if len(unique) > 1 else ""
            cc = len(re.findall(r'\d+\.\d+\.\d+', desc)) or desc.count("案例")
            current.tasks.append(TocTask(name=first, cases=cc))

    if current:
        projects.append(current)
    if not projects:
        return None

    return TocStructure(
        project_count=len(projects),
        task_count=total_tasks,
        case_count=total_cases,
        has_three_level=any(len(p.tasks) > 0 for p in projects),
        projects=projects,
    )


def _is_toc_table(table) -> bool:
    """Check if a table looks like a ToC (has 项目/任务 + 学时 columns)."""
    if len(table.rows) < 3:
        return False
    for row in list(table.rows)[:3]:
        text = ' '.join(c.text.strip() for c in row.cells)
        if '项目' in text and ('任务' in text or '案例' in text or '学时' in text):
            return True
    return False


def _extract_toc_from_paragraphs(doc: DocxDocument) -> Optional[TocStructure]:
    """Extract ToC from paragraphs when there's no dedicated ToC table."""
    lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    toc_start = None
    for i, line in enumerate(lines):
        # Accept bare "目录" as well as headings like "三、目录体例" / "目录框架如下"
        if re.match(r'^(?:[一二三四五六七八九十\d]+[、.．]\s*)?目录(?:体例|框架)?(?:如下)?[：:]*\s*$', line):
            toc_start = i + 1
            break

    if toc_start is None:
        return None

    projects: List[TocProject] = []
    current: Optional[TocProject] = None
    total_tasks, total_cases = 0, 0

    for i in range(toc_start, len(lines)):
        line = lines[i]

        proj_m = re.match(r'^项目\s*([一二三四五六七八九十\d]+)\s*[.\、\s　]+\s*(.+?)(?:\s*/\s*\d+)?\s*$', line)
        if proj_m:
            if current:
                projects.append(current)
            proj_name = f"项目{proj_m.group(1)} {proj_m.group(2).strip()}"
            current = TocProject(name=proj_name.strip(), reviewer="", task_count=0, case_count=0)
            continue

        if current is not None:
            task_parts = re.split(r'(?=任务[一二三四五六七八九十\d]+[\s　]+)', line)
            for part in task_parts:
                task_m = re.match(r'^任务\s*([一二三四五六七八九十\d]+)\s*[.\、\s　]+\s*(.+?)(?:\s*/\s*\d+)?\s*$', part.strip())
                if task_m:
                    task_name = f"任务{task_m.group(1)} {task_m.group(2).strip()}"
                    cases = max(1, len(re.findall(r'\d+\.\d+', task_m.group(2))))
                    current.tasks.append(TocTask(name=task_name.strip(), cases=cases))
                    total_tasks += 1
                    total_cases += cases

        if current is None and i > toc_start + 3:
            break
        if current is not None and len(projects) > 0 and not re.match(r'^(项目|任务|模块|单元)', line) and len(line) > 60:
            break

    if current:
        projects.append(current)
    if not projects:
        return None

    return TocStructure(
        project_count=len(projects),
        task_count=total_tasks,
        case_count=total_cases,
        has_three_level=any(len(p.tasks) > 0 for p in projects),
        projects=projects,
    )


def _count_tasks_cases(desc: str) -> Tuple[int, int]:
    tasks = int(m.group(1)) if (m := re.search(r'(\d+)\s*个?\s*任务', desc)) else 0
    cases = int(m.group(1)) if (m := re.search(r'(\d+)\s*个?\s*案例', desc)) else 0
    return tasks, cases


def _extract_reviewer(desc: str) -> str:
    m = re.search(r'编审[：:]\s*(\S+?)[）\)]', desc)
    return m.group(1) if m else ""


def _extract_pseudo_toc(form: FormFields) -> Optional[TocStructure]:
    """Try to extract module/project names from 内容提要."""
    text = ' '.join(filter(None, [
        form.内容提要 or '',
    ]))

    # Pattern 1: "教材章节设置如下"
    toc = _extract_chapter_toc(text)
    if toc:
        return toc

    CN_NUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
    num_pat = r'(\d+|[一二三四五六七八九十]+)'
    patterns = [
        (rf'涵盖\s*{num_pat}\s*大?\s*模块\s*[—\-—：:\s]+\s*(.+?)(?:[。；;]|每一模块|每一\s*模块|，[A-Za-z])',
         lambda m: (m.group(1), m.group(2))),
        (rf'分为\s*{num_pat}\s*个?\s*(?:模块|项目)\s*[—\-—:,：\s]+\s*(.+?)(?:[。；;]|每一模块|每一\s*模块|，[A-Za-z])',
         lambda m: (m.group(1), m.group(2))),
        (rf'包括\s*{num_pat}\s*个?\s*(?:模块|项目)\s*[—\-—:,：\s]+\s*(.+?)(?:[。；;]|每一模块|每一\s*模块|，[A-Za-z])',
         lambda m: (m.group(1), m.group(2))),
        (rf'全书\s*{num_pat}\s*(?:个|大)\s*(?:模块|项目|章)\s*[—\-—:,：\s]+\s*(.+?)(?:[。；;]|每一模块|每一\s*模块)',
         lambda m: (m.group(1), m.group(2))),
    ]

    for pat, getter in patterns:
        m = re.search(pat, text)
        if m:
            raw_count, modules_str = getter(m)
            count = CN_NUM.get(raw_count, None)
            if count is None:
                try:
                    count = int(raw_count)
                except ValueError:
                    continue
            modules_str = modules_str.strip().rstrip('。；;，,')
            modules = re.split(r'[、，；]', modules_str)
            modules = [mod.strip().rstrip('。)）') for mod in modules if mod.strip() and len(mod.strip()) > 2]

            if modules and len(modules) >= 2:
                projects = []
                for mod_name in modules:
                    projects.append(TocProject(
                        name=mod_name,
                        reviewer="",
                        task_count=1,
                        case_count=1,
                        tasks=[TocTask(name=f"{mod_name}实践", cases=1)],
                    ))
                return TocStructure(
                    project_count=len(projects),
                    task_count=len(projects),
                    case_count=len(projects),
                    has_three_level=False,
                    projects=projects,
                )

    return None


def _extract_chapter_toc(text: str) -> Optional[TocStructure]:
    """Extract chapter→section structure from text."""
    m = re.search(r'教材章节设置如下[：:]\s*(.+)', text, re.DOTALL)
    if not m:
        if not re.search(r'第[一二三四五六七八九十\d]+章', text):
            return None

    toc_text = m.group(1) if m else text

    projects: List[TocProject] = []
    total_tasks = 0
    total_cases = 0

    chapter_parts = re.split(r'(?=第[一二三四五六七八九十\d]+章)', toc_text)

    for part in chapter_parts:
        part = part.strip()
        if not part:
            continue

        ch_m = re.match(r'第([一二三四五六七八九十\d]+)章\s*(.+)', part, re.DOTALL)
        if not ch_m:
            continue

        ch_num = ch_m.group(1)
        ch_rest = ch_m.group(2).strip()

        section_parts = re.split(r'(?=第[一二三四五六七八九十\d]+节)', ch_rest)
        ch_title = section_parts[0].strip() if section_parts else ch_rest

        tasks: List[TocTask] = []
        for sec in section_parts[1:]:
            sec = sec.strip()
            sec_m = re.match(r'第([一二三四五六七八九十\d]+)节\s*(.+)', sec)
            if sec_m:
                sec_title = sec_m.group(2).strip().rstrip('；;，,。').strip()
                sec_title = re.sub(r'[\s　]+$', '', sec_title)
                if sec_title:
                    tasks.append(TocTask(name=f"第{sec_m.group(1)}节 {sec_title}", cases=1))
                    total_tasks += 1
                    total_cases += 1

        proj = TocProject(
            name=f"第{ch_num}章 {ch_title[:50]}",
            reviewer="",
            task_count=len(tasks),
            case_count=len(tasks),
            tasks=tasks,
        )
        projects.append(proj)

    if not projects:
        return None

    return TocStructure(
        project_count=len(projects),
        task_count=total_tasks,
        case_count=total_cases,
        has_three_level=any(len(p.tasks) > 0 for p in projects),
        projects=projects,
    )


# ─────────────────────────────────────────────────────────
#  Main entry point
# ─────────────────────────────────────────────────────────

def parse_docx(file_path: Path) -> ParsedSubmission:
    """Parse a submission .docx file. Returns ParsedSubmission."""
    doc = DocxDocument(str(file_path))
    sid = str(uuid.uuid4())[:8]

    form = FormFields()

    # Step 1: Parse form fields (table-based or paragraph-based)
    table_parsed = None
    if doc.tables:
        table_parsed = _parse_table_format(doc, form)
    else:
        _parse_paragraph_format(doc, form)

    # Step 2: Extract named sections from paragraphs AND table data
    sections = _extract_sections(doc, table_parsed)

    # Merge section data into form (prefer table/paragraph-parsed values)
    if sections["书名"] and not form.书名:
        form.书名 = sections["书名"]
    if sections["作者"] and not form.作者:
        form.作者 = sections["作者"]
    if sections["作者简介"] and (not form.作者简介 or len(sections["作者简介"]) > len(form.作者简介)):
        form.作者简介 = sections["作者简介"]
    if sections["内容提要"] and (not form.内容提要 or len(sections["内容提要"]) > len(form.内容提要)):
        form.内容提要 = sections["内容提要"]

    # Step 3: ToC extraction
    目录结构 = None
    if len(doc.tables) >= 2 and _is_toc_table(doc.tables[1]):
        目录结构 = _extract_toc(doc.tables[1])
    if 目录结构 is None:
        目录结构 = _extract_toc_from_paragraphs(doc)
    if 目录结构 is None and len(doc.tables) >= 2 and _is_toc_table(doc.tables[0]):
        目录结构 = _extract_toc(doc.tables[0])
    if 目录结构 is None:
        目录结构 = _extract_pseudo_toc(form)

    # Post-processing
    _post_process(form)

    sub = ParsedSubmission(
        id=sid,
        file_name=file_path.name,
        form=form,
        选题背景=sections["选题背景"],
        选题价值=sections["选题价值"],
        选题特色=sections["选题特色"],
        选题分析=sections["选题分析"],
        目录结构=目录结构,
    )
    sub.build_full_text()
    return sub


def _post_process(form: FormFields):
    """Clean up extracted form fields."""
    if form.书名:
        form.书名 = form.书名.strip("《》").strip()
    if form.著作方式:
        form.著作方式 = form.著作方式.strip()
        if form.作者 and form.著作方式 == form.作者:
            form.著作方式 = "主编"
        elif "主编" in form.著作方式:
            form.著作方式 = "主编"
        elif "编著" in form.著作方式:
            form.著作方式 = "编著"
    if not form.著作方式 and form.作者:
        form.著作方式 = "主编"
    if form.出版方式 and len(form.出版方式) > 10:
        m = re.match(r'(\S+?)(?:书稿来源|$)', form.出版方式)
        if m:
            form.出版方式 = m.group(1)
    if form.估价 and not re.search(r'[\d.]', form.估价):
        form.估价 = ""
    if form.印数:
        form.印数 = re.sub(r'[^\d]', '', form.印数)


def submission_to_response(sub: ParsedSubmission) -> dict:
    """Convert to API-friendly dict."""
    return {
        "id": sub.id,
        "file_name": sub.file_name,
        "parsed_at": sub.parsed_at,
        "form": sub.form.model_dump(),
        "选题背景": sub.选题背景,
        "选题价值": sub.选题价值,
        "选题特色": sub.选题特色,
        "选题分析": sub.选题分析,
        "目录结构": sub.目录结构.model_dump() if sub.目录结构 else None,
    }
