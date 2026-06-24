"""POST /api/deep-analysis/{submission_id} — LLM-powered deep analysis."""

import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException

from server.config import SUBMISSION_STORE, SCORE_STORE
from server.llm.deepseek import analyze_submission

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["deep-analysis"])


@router.post("/deep-analysis/{submission_id}")
async def deep_analysis(submission_id: str):
    """Run LLM deep analysis on a scored submission.

    Requires DEEPSEEK_API_KEY environment variable to be set.
    """
    # Load submission
    sub_path = SUBMISSION_STORE / f"{submission_id}.json"
    if not sub_path.exists():
        raise HTTPException(404, "Submission not found — parse it first")

    with open(sub_path) as f:
        submission = json.load(f)

    # Load score
    score_path = SCORE_STORE / f"{submission_id}.json"
    score_data = {}
    if score_path.exists():
        with open(score_path) as f:
            score_data = json.load(f)

    # Gather context
    form = submission.get("form", {})
    full_text = submission.get("full_text", "") or ""

    # Build rich score summary with sub-item details for LLM reasoning
    dims = score_data.get("dimensions", [])
    dim_details = []
    for d in dims:
        detail = {
            "dimension": d.get("label", d.get("name", "?")),
            "score": f"{d['score']}/{d['max_score']}",
            "weight": d.get("weight", 0),
            "items": [],
        }
        for item in d.get("items", []):
            detail["items"].append({
                "rule": item.get("label", ""),
                "score": f"{item.get('score', 0)}/{item.get('max_score', item.get('max', 0))}",
                "evidence": item.get("evidence", item.get("note", "")),
            })
        dim_details.append(detail)

    score_summary = {
        "total_score": score_data.get("total_score", 0),
        "grade": score_data.get("grade", "N/A"),
        "recommendation": score_data.get("recommendation", "N/A"),
        "dimensions": dim_details,
    }

    # Call LLM
    analysis_text = analyze_submission(full_text, score_summary)

    if analysis_text is None:
        raise HTTPException(
            503,
            "Deep analysis unavailable. Set DEEPSEEK_API_KEY environment variable "
            "and restart the server. Get a key at https://platform.deepseek.com/",
        )

    return {
        "submission_id": submission_id,
        "book_name": form.get("书名", ""),
        "analysis": analysis_text,
    }
