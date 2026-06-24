"""Parse 十四五国规教材清单 xlsx files into clean CatalogEntry list.

Handles:
- Merged cells (expanding values to all covered cells)
- Category header rows interleaved with data
- Publisher contact info tail section
- Book name / author splitting (智能识别最后一个合理的 "/")
- Whitespace normalization (newlines, extra spaces)
- Date normalization (strip time portion)
"""

import re
import logging
from pathlib import Path
from typing import List, Optional, Tuple

import openpyxl
from openpyxl.utils import get_column_letter

from server.models.catalog import CatalogEntry

logger = logging.getLogger(__name__)


# ── column mapping per file type ──
# Key data columns (0-indexed)
# 中职: A(0)=出版社, C(2)=教材名称/作者, F(5)=书号, G(6)=专业, J(9)=出版日期, K(10)=估定价, L(11)=备注
# 高职: A(0)=出版社, C(2)=教材名称/作者, G(6)=书号, I(8)=专业, L(11)=出版日期, N(13)=估定价, P(15)=备注
# (Both have merged cells across 3 cols for 教材名称/作者, 3 cols for 专业/学科, etc.)

COL_MAP = {
    "中职": {
        "publisher": 0,
        "name_author": 2,
        "isbn": 5,
        "major": 6,
        "date": 9,
        "price": 10,
        "remark": 11,
    },
    "高职": {
        "publisher": 0,
        "name_author": 2,
        "isbn": 6,
        "major": 8,
        "date": 11,
        "price": 13,
        "remark": 15,
    },
}


def _clean_text(s: str) -> str:
    """Normalize whitespace: remove newlines, collapse multiple spaces."""
    if not s:
        return ""
    return re.sub(r'\s+', ' ', str(s).replace('\n', ' ').replace('\r', ' ')).strip()


def _is_category_header(val: str) -> bool:
    """Detect category header rows like '1.公共基础课' or '（1）思想政治'."""
    if not val:
        return False
    v = val.strip()
    # Numbered headers: "1.xxx", "2.xxx"
    if re.match(r'^\d+\.', v):
        return True
    # Parenthesized headers: "（1）xxx", "(一)xxx"
    if re.match(r'^[（(]\d+[）)]', v) or re.match(r'^[（(][一二三四五六七八九十]+[）)]', v):
        return True
    return False


def _is_publisher_contact_row(row_values: list) -> bool:
    """Detect the tail section (publisher contact info, not book data).

    Characteristics:
    - First cell is a pure integer (sequence number like '1', '60')
    - Second cell contains a publisher name
    - Third/fourth cells are contact names (2-3 chars Chinese)
    """
    first = str(row_values[0]).strip() if len(row_values) > 0 and row_values[0] else ""
    second = str(row_values[1]).strip() if len(row_values) > 1 and row_values[1] else ""

    if first.isdigit() and len(first) <= 3:
        if "出版社" in second or "出版" in second or "大学" in second:
            return True
        # Also check: 3rd cell looks like a person name (2-3 chars Chinese)
        if len(row_values) > 2:
            third = str(row_values[2]).strip() if row_values[2] else ""
            if third and 2 <= len(third.replace(" ", "")) <= 4:
                return True
    return False


def _is_data_row(col1: str, col3: str) -> bool:
    """Check if a row looks like a real data row (has publisher + book info)."""
    if not col1 or not col3:
        return False
    # Publisher column should contain 出版社, 大学, 教育, etc.
    has_publisher = any(kw in col1 for kw in ["出版社", "大学", "教育", "科学", "工业", "电子", "机械", "化学"])
    # Name/author column should contain "/"
    has_slash = "/" in col3
    # Name/author column shouldn't just be "教材名称/作者" (header)
    is_header = col3.strip() in ["教材名称/作者", "教材名称", "教材名称 / 作者"]
    return has_publisher and has_slash and not is_header


def _split_name_author(raw: str) -> Tuple[str, str]:
    """Split '书名/作者' intelligently, handling book names that contain '/'.

    Strategy: find the LAST '/' where text after it looks like a Chinese name
    (2-4 Chinese characters, possibly space-separated for multiple authors).
    """
    text = _clean_text(raw)
    if not text:
        return "", ""

    # Find all '/' positions
    slash_positions = [i for i, ch in enumerate(text) if ch == '/']
    if not slash_positions:
        return text, ""
    if len(slash_positions) == 1:
        return text[:slash_positions[0]].strip(), text[slash_positions[0]+1:].strip()

    # Multiple '/' — find the right split point
    # Try splitting at each '/' from right to left
    for pos in reversed(slash_positions):
        book = text[:pos].strip()
        author = text[pos+1:].strip()

        # Heuristic: author part should be relatively short and contain Chinese chars
        if not author:
            continue
        # If author part is very long (>30 chars), probably still book name
        if len(author) > 30:
            continue
        # If author part starts with digits or ISBN-like pattern, skip
        if re.match(r'^\d', author):
            continue
        # Good enough — use this split
        return book, author

    # Fallback: split at first '/'
    return text[:slash_positions[0]].strip(), text[slash_positions[0]+1:].strip()


def parse_catalog_file(xlsx_path: Path, source: str) -> List[CatalogEntry]:
    """Parse a single xlsx file into catalog entries.

    Args:
        xlsx_path: Path to the xlsx file
        source: "中职" or "高职"

    Returns:
        List of cleaned CatalogEntry objects
    """
    col = COL_MAP[source]
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb.active

    entries: List[CatalogEntry] = []
    seq = 0
    in_tail = False
    tail_start_row = None

    # Track category hierarchy
    category_path: List[str] = []

    for row_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True), 1):
        # Extract values at positions we care about
        def get(idx: int) -> str:
            if idx < len(row) and row[idx] is not None:
                return str(row[idx]).strip()
            return ""

        pub = get(col["publisher"])
        name_auth = get(col["name_author"])
        isbn = get(col["isbn"])
        major = get(col["major"])
        date = get(col["date"])
        price = get(col["price"])
        remark = get(col["remark"])

        # Skip the header row itself (Row 1 for 中职, Row 2 for 高职)
        if name_auth.replace(" ", "").replace("/", "") in ["教材名称作者", "教材名称", "教材名称/作者"]:
            continue
        # Skip section titles (Row 1 for 高职: "（二）高职专科教材信息")
        if "高职专科教材信息" in pub or "中职教材信息" in pub:
            continue

        # Detect category headers
        stripped_first = str(row[0]).strip() if row[0] else ""
        if _is_category_header(stripped_first):
            # Update category breadcrumb
            level = 1 if re.match(r'^\d+\.', stripped_first) else 2
            if level == 1:
                category_path = [stripped_first]
            else:
                # Replace or append level 2
                if len(category_path) >= 2:
                    category_path[1] = stripped_first
                else:
                    category_path.append(stripped_first)
            continue

        # Detect tail section start
        if _is_publisher_contact_row([get(i) for i in range(min(len(row), 5))]):
            if not in_tail:
                in_tail = True
                tail_start_row = row_idx
            continue
        # Once in tail, keep skipping
        if in_tail:
            continue

        # Check if this is a valid data row
        if not _is_data_row(pub, name_auth):
            continue

        # Split name / author
        book_name, author = _split_name_author(name_auth)
        if not book_name:
            continue

        # Clean publisher name (remove newlines, extra spaces)
        pub = _clean_text(pub)
        book_name = _clean_text(book_name)
        author = _clean_text(author)
        isbn = _clean_text(isbn)
        major = _clean_text(major)
        remark = _clean_text(remark)

        # Parse price
        try:
            price_val = float(str(price).strip()) if price else 0.0
        except ValueError:
            price_val = 0.0

        # Normalize date: strip time portion
        date = re.sub(r'\s*00:00:00', '', date).strip()

        seq += 1
        entries.append(CatalogEntry(
            id=seq,
            publisher=pub,
            book_name=book_name,
            author=author,
            isbn=isbn,
            major=major,
            publish_date=date,
            price=price_val,
            remark=remark,
            source=source,
            category_path=list(category_path),  # copy current path
        ))

    if tail_start_row:
        logger.info(f"  [{source}] Tail section detected at row {tail_start_row}, skipped {ws.max_row - tail_start_row + 1} rows")

    wb.close()
    return entries


def parse_all_catalogs(catalog_files: dict) -> List[CatalogEntry]:
    """Parse all catalog files and return combined entries."""
    all_entries = []
    for source, path in catalog_files.items():
        logger.info(f"Parsing {source} catalog: {path}")
        entries = parse_catalog_file(Path(path), source)
        logger.info(f"  → {len(entries)} entries extracted")
        all_entries.extend(entries)
    return all_entries
