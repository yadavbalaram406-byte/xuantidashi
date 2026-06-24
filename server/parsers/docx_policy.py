"""Parse policy .docx files into text chunks for keyword matching."""

import re
import logging
from pathlib import Path
from typing import List, Dict

from docx import Document as DocxDocument

logger = logging.getLogger(__name__)


def _extract_keywords(text: str, keyword_list: List[str]) -> List[str]:
    """Find which policy keywords appear in the text."""
    found = []
    for kw in keyword_list:
        if kw in text:
            found.append(kw)
    return found


def parse_policy_file(file_path: Path, keyword_list: List[str]) -> List[dict]:
    """Parse a single policy .docx into chunks.

    Each chunk is a section/paragraph group with extracted keywords.

    Args:
        file_path: Path to the policy .docx file
        keyword_list: List of keywords to detect

    Returns:
        List of chunk dicts with keys: doc_name, doc_code, section, text, keywords
    """
    doc = DocxDocument(str(file_path))
    chunks = []

    # Try to extract document title and code from first paragraphs
    doc_name = file_path.stem
    doc_code = ""

    first_texts = [p.text.strip() for p in doc.paragraphs[:5] if p.text.strip()]
    if first_texts:
        doc_name = first_texts[0]
        # Look for document code pattern: XXX〔20XX〕XX号
        for t in first_texts[:3]:
            m = re.search(r'[一-鿿]+〔\d{4}〕\d+号', t)
            if m:
                doc_code = m.group(0)
                if not doc_name or len(doc_name) < 5:
                    doc_name = t
                break

    current_section = "总则"
    current_texts: List[str] = []

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            # Empty line = section break
            if current_texts:
                full_text = "\n".join(current_texts)
                keywords = _extract_keywords(full_text, keyword_list)
                if full_text and len(full_text) > 20:
                    chunks.append({
                        "doc_name": doc_name,
                        "doc_code": doc_code,
                        "section": current_section,
                        "text": full_text,
                        "keywords": keywords,
                    })
                current_texts = []
            continue

        # Detect section headers
        # Patterns: "一、xxx", "（一）xxx", "1. xxx"
        if re.match(r'^[一二三四五六七八九十]+[、．]', text):
            # Save previous section
            if current_texts:
                full_text = "\n".join(current_texts)
                keywords = _extract_keywords(full_text, keyword_list)
                if full_text and len(full_text) > 20:
                    chunks.append({
                        "doc_name": doc_name,
                        "doc_code": doc_code,
                        "section": current_section,
                        "text": full_text,
                        "keywords": keywords,
                    })
            current_section = text[:40]
            current_texts = [text]
        else:
            current_texts.append(text)

    # Don't forget the last section
    if current_texts:
        full_text = "\n".join(current_texts)
        keywords = _extract_keywords(full_text, keyword_list)
        if full_text and len(full_text) > 20:
            chunks.append({
                "doc_name": doc_name,
                "doc_code": doc_code,
                "section": current_section,
                "text": full_text,
                "keywords": keywords,
            })

    return chunks


def parse_all_policies(policy_dir: Path, keyword_list: List[str]) -> List[dict]:
    """Parse all .docx/.wps files in the policy directory.

    Args:
        policy_dir: Directory containing .docx/.wps policy files
        keyword_list: Keywords to detect

    Returns:
        Combined list of chunks from all policy documents
    """
    all_chunks = []
    files = sorted(list(policy_dir.glob("*.docx")) + list(policy_dir.glob("*.wps")) + list(policy_dir.glob("*.doc")))
    for path in files:
        logger.info(f"Parsing policy: {path.name}")
        try:
            chunks = parse_policy_file(path, keyword_list)
            logger.info(f"  → {len(chunks)} chunks extracted")
        except Exception as e:
            logger.warning(f"  → Failed with python-docx: {e}")
            # Fallback: try extracting raw text from .doc/.wps (OLE2 format)
            try:
                chunks = _parse_legacy_doc(path, keyword_list)
                logger.info(f"  → {len(chunks)} chunks extracted (legacy fallback)")
            except Exception as e2:
                logger.warning(f"  → Legacy fallback also failed: {e2}, skipping")
                continue
        all_chunks.extend(chunks)
    return all_chunks


def _parse_legacy_doc(file_path: Path, keyword_list: List[str]) -> List[dict]:
    """Extract text from legacy .doc/.wps (OLE2) files using antiword or catdoc."""
    import subprocess
    import tempfile

    doc_name = file_path.stem
    text = ""

    # Try antiword first
    for cmd in [
        ["antiword", str(file_path)],
        ["catdoc", str(file_path)],
        ["textutil", "-convert", "txt", "-stdout", str(file_path)],  # macOS built-in
    ]:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0 and result.stdout.strip():
                text = result.stdout.strip()
                break
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue

    if not text:
        raise RuntimeError(f"No text extractor available for {file_path.name}")

    # Split into chunks by double newlines, mimicking the docx parser
    chunks = []
    paragraphs = text.split("\n")
    current_section = "总则"
    current_texts = []

    for line in paragraphs:
        stripped = line.strip()
        if not stripped:
            if current_texts:
                full = "\n".join(current_texts)
                kw = _extract_keywords(full, keyword_list)
                if len(full) > 20:
                    chunks.append({
                        "doc_name": doc_name,
                        "doc_code": "",
                        "section": current_section,
                        "text": full,
                        "keywords": kw,
                    })
                current_texts = []
            continue

        if re.match(r'^[一二三四五六七八九十]+[、．]', stripped):
            if current_texts:
                full = "\n".join(current_texts)
                kw = _extract_keywords(full, keyword_list)
                if len(full) > 20:
                    chunks.append({
                        "doc_name": doc_name,
                        "doc_code": "",
                        "section": current_section,
                        "text": full,
                        "keywords": kw,
                    })
            current_section = stripped[:40]
            current_texts = [stripped]
        else:
            current_texts.append(stripped)

    if current_texts:
        full = "\n".join(current_texts)
        kw = _extract_keywords(full, keyword_list)
        if len(full) > 20:
            chunks.append({
                "doc_name": doc_name,
                "doc_code": "",
                "section": current_section,
                "text": full,
                "keywords": kw,
            })

    return chunks
