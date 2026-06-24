"""POST /api/parse — upload and parse a submission .docx file."""

import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, UploadFile, File, HTTPException

from server.config import SUBMISSION_STORE
from server.parsers.docx_submission import parse_docx, submission_to_response

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/api/parse")
async def parse_submission(file: UploadFile = File(...)):
    """Upload a .docx submission form and return parsed structured data."""
    # Validate file type
    if not file.filename:
        raise HTTPException(400, "未提供文件名")

    if not file.filename.lower().endswith((".docx", ".doc", ".wps")):
        raise HTTPException(400, f"不支持的文件格式: {file.filename}。请上传 .docx、.doc 或 .wps 文件。")

    # Save uploaded file temporarily
    content = await file.read()
    if not content:
        raise HTTPException(400, "上传的文件为空")

    if len(content) > 50 * 1024 * 1024:  # 50MB limit
        raise HTTPException(400, "文件大小超过 50MB 限制")

    # Write temp file
    with NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        # Parse
        submission = parse_docx(tmp_path)
    except Exception as e:
        logger.exception(f"Parse error for {file.filename}")
        raise HTTPException(422, f"解析失败: {str(e)}")
    finally:
        tmp_path.unlink(missing_ok=True)

    # Save parsed result
    store_path = SUBMISSION_STORE / f"{submission.id}.json"
    store_path.write_text(
        submission.model_dump_json(indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info(f"Parsed submission saved: {store_path}")

    # Return response
    return submission_to_response(submission)
