"""API for manual score adjustment (人工复核)."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, HTTPException

from server.config import DATA_DIR
from server.api.score import _load_submission, _do_score

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/adjust", tags=["adjust"])

ADJUSTMENTS_DIR = DATA_DIR / "adjustments"


def _load_adjustments(submission_id: str) -> dict:
    """Load saved adjustments for a submission."""
    path = ADJUSTMENTS_DIR / f"{submission_id}.json"
    if path.exists():
        with open(path) as fp:
            return json.load(fp)
    return {}


def _save_adjustments(submission_id: str, adjustments: dict):
    """Save adjustments for a submission."""
    ADJUSTMENTS_DIR.mkdir(parents=True, exist_ok=True)
    path = ADJUSTMENTS_DIR / f"{submission_id}.json"
    adjustments["saved_at"] = datetime.now().isoformat()
    with open(path, "w") as fp:
        json.dump(adjustments, fp, ensure_ascii=False, indent=2)


@router.get("/{submission_id}")
async def get_adjustments(submission_id: str):
    """Get saved adjustments (if any) for a submission."""
    adjustments = _load_adjustments(submission_id)
    return {
        "submission_id": submission_id,
        "adjustments": adjustments.get("overrides", {}),
        "saved_at": adjustments.get("saved_at"),
        "notes": adjustments.get("notes", ""),
    }


@router.post("/{submission_id}")
async def save_adjustments(submission_id: str, body: dict):
    """Save manual score overrides.

    Body: {
        "overrides": {"author_title": 4.0, "gang_ke_sai_zheng": 2.0, ...},
        "notes": "人工复核说明"
    }

    Returns the recalculated scoring result with both AI and adjusted scores.
    """
    # Load the submission
    sub = _load_submission(submission_id)
    if sub is None:
        raise HTTPException(status_code=404, detail="Submission not found")

    overrides = body.get("overrides", {})
    notes = body.get("notes", "")

    # Save adjustments
    _save_adjustments(submission_id, {
        "overrides": overrides,
        "notes": notes,
    })

    # Re-score with overrides applied.
    # score_submission() already records each overridden rule's AI original
    # into rule.original_score and sets rule.adjusted=True, so we must NOT
    # re-apply here (doing so would clobber original_score with the override).
    result = _do_score(sub, overrides=overrides)

    # Save the adjusted score alongside the submission
    score_path = DATA_DIR / "submissions" / "scores" / f"{submission_id}.json"
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_data = result.model_dump()
    score_data["adjustments"] = {
        "overrides": overrides,
        "notes": notes,
        "saved_at": datetime.now().isoformat(),
    }
    with open(score_path, "w") as fp:
        json.dump(score_data, fp, ensure_ascii=False, indent=2)

    return score_data
