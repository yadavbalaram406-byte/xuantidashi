"""GET /api/score/{id} — score a parsed submission."""

import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException

from server.config import SUBMISSION_STORE, SCORE_STORE
from server.models.submission import ParsedSubmission
from server.indexer.catalog_index import catalog_index
from server.indexer.policy_index import policy_index
from server.engine.aggregator import score_submission

logger = logging.getLogger(__name__)
router = APIRouter()


def _load_submission(submission_id: str) -> Optional[ParsedSubmission]:
    """Load a parsed submission by ID. Returns None if not found."""
    sub_path = SUBMISSION_STORE / f"{submission_id}.json"
    if not sub_path.exists():
        return None
    try:
        raw = json.loads(sub_path.read_text(encoding="utf-8"))
        return ParsedSubmission(**raw)
    except Exception:
        return None


def _do_score(submission: ParsedSubmission, overrides: dict = None):
    """Run scoring on a submission. Used by both score and adjust endpoints."""
    author = submission.form.作者
    author_entries = catalog_index.search_author_guigui(author) if author else []
    major_count = _estimate_major_count(submission)
    policy_chunks = policy_index.search_by_keywords(submission.full_text)
    policy_hits = policy_index.get_keyword_hits(submission.full_text)

    result = score_submission(
        submission=submission,
        catalog_entries=author_entries,
        policy_chunks=policy_chunks,
        policy_keyword_hits=policy_hits,
        catalog_major_count=major_count,
        overrides=overrides,
    )
    return result


@router.get("/api/score/{submission_id}")
async def score_submission_endpoint(submission_id: str):
    """Score a previously parsed submission and return the full report."""
    sub = _load_submission(submission_id)
    if sub is None:
        raise HTTPException(404, f"未找到选题单: {submission_id}。请先上传解析。")

    try:
        result = _do_score(sub)
    except Exception as e:
        logger.exception(f"Scoring error for {submission_id}")
        raise HTTPException(500, f"评分计算失败: {str(e)}")

    # Save scoring result
    score_path = SCORE_STORE / f"{submission_id}.json"
    score_path.write_text(
        result.model_dump_json(indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info(f"Score saved: {score_path} -> {result.total_score}分")

    return result.model_dump()


def _estimate_major_count(submission: ParsedSubmission) -> int:
    """Estimate how many catalog entries are in this submission's field."""
    all_text = submission.full_text + " " + submission.form.读者对象

    keywords = []
    for text_part in [submission.form.读者对象, submission.form.作者专业, submission.form.书名 or ""]:
        for kw in text_part.replace("；", ";").replace("、", ",").split(";"):
            kw = kw.strip()
            if len(kw) >= 2:
                keywords.append(kw)

    best = 0
    for kw in keywords:
        cnt = catalog_index.count_by_major(kw)
        if cnt > best:
            best = cnt

    if best == 0:
        for kw in keywords[:3]:
            cnt = sum(1 for e in catalog_index.entries if kw in e.book_name)
            if cnt > best:
                best = cnt

    return best
