"""DeepSeek V4 Pro API client for deep analysis."""

import hashlib
import json
import logging
import os
import ssl
import threading
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEEPSEEK_BASE = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")  # V4 Pro

# Cache directory for LLM analysis results
_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "llm_cache"
_CACHE_DIR.mkdir(parents=True, exist_ok=True)
_CACHE_LOCK = threading.Lock()

# Knowledge-base fingerprint — set by main.py at startup after indexes are loaded.
# Changing KB files → fingerprint changes → all cache keys change → fresh LLM calls.
_kb_fingerprint: str = ""

def set_kb_fingerprint(fp: str) -> None:
    """Set the knowledge-base fingerprint (called at startup after indexes load)."""
    global _kb_fingerprint
    _kb_fingerprint = fp
    logger.info(f"LLM cache KB fingerprint: {fp[:12]}…")

# Create SSL context that works with macOS Python installations
_SSL_CONTEXT = ssl.create_default_context()
try:
    import certifi
    _SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    pass


def _cache_key(submission_text: str, score_summary: dict) -> str:
    """Build a deterministic cache key from submission + scores + KB fingerprint.

    The score_summary is a deterministic function of (submission, scoring rules,
    knowledge base), so if any of the three inputs change, the key changes.
    Including _kb_fingerprint directly guards against coincidental score collisions.
    """
    payload = json.dumps({
        "submission": submission_text,
        "scores": score_summary,
        "kb": _kb_fingerprint,
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _cache_get(key: str) -> Optional[str]:
    """Return cached analysis text, or None if not found."""
    cache_path = _CACHE_DIR / f"{key}.json"
    if cache_path.exists():
        try:
            data = json.loads(cache_path.read_text(encoding="utf-8"))
            logger.info(f"LLM cache hit: {key[:12]}…")
            return data["analysis"]
        except Exception as e:
            logger.warning(f"LLM cache read error: {e}")
    return None


def _cache_set(key: str, analysis: str) -> None:
    """Store analysis text in cache."""
    cache_path = _CACHE_DIR / f"{key}.json"
    with _CACHE_LOCK:
        try:
            cache_path.write_text(
                json.dumps({"analysis": analysis}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            logger.info(f"LLM cache stored: {key[:12]}…")
        except Exception as e:
            logger.warning(f"LLM cache write error: {e}")


def _call_deepseek(messages: list, temperature: float = 0.0, max_tokens: int = 4096) -> Optional[str]:
    """Call DeepSeek chat API. Returns response text or None on failure."""
    if not DEEPSEEK_API_KEY:
        logger.warning("DEEPSEEK_API_KEY not set — deep analysis unavailable")
        return None

    body = json.dumps({
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{DEEPSEEK_BASE}/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=120, context=_SSL_CONTEXT) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        logger.error(f"DeepSeek HTTP {e.code}: {e.read().decode()[:300]}")
        return None
    except Exception as e:
        logger.error(f"DeepSeek call failed: {e}")
        return None


def analyze_submission(submission_text: str, score_summary: dict) -> Optional[str]:
    """Generate deep analysis of a submission using LLM.

    Results are cached by a composite key of (submission text, score summary,
    knowledge-base fingerprint). If the submission file, scoring rules, or
    knowledge base haven't changed, the cached result is returned — ensuring
    deterministic output for identical inputs.

    Args:
        submission_text: Full text extracted from the submission form
        score_summary: Dict with total_score, grade, dimensions with sub-items, etc.

    Returns:
        Markdown-formatted analysis text, or None if unavailable.
    """
    # --- cache lookup ---
    key = _cache_key(submission_text, score_summary)
    cached = _cache_get(key)
    if cached is not None:
        return cached

    # Build rich dimension detail for the prompt
    dim_lines = []
    for dim in score_summary.get("dimensions", []):
        dim_lines.append(
            f"\n### {dim['dimension']}（权重 {int(dim['weight'] * 100)}%）— 得分：{dim['score']}"
        )
        for item in dim.get("items", []):
            evidence = item.get("evidence", "")
            if evidence:
                dim_lines.append(f"  - {item['rule']}：{item['score']}（证据：{evidence}）")
            else:
                dim_lines.append(f"  - {item['rule']}：{item['score']}")

    prompt = f"""你是一位教育出版选题论证专家。请基于以下评分数据，撰写一份简洁有力的深度论证报告。

---

## 评分数据

综合得分：{score_summary.get('total_score', 'N/A')}/100
等级：{score_summary.get('grade', 'N/A')}
推荐意见：{score_summary.get('recommendation', 'N/A')}

{chr(10).join(dim_lines)}

---

## 选题申报单

{submission_text[:6000]}

---

## 输出要求

用 ### 标题分 4 个板块。直接说结论，不要铺垫。控制在 1200-1600 字。

### 1. 核心优势
挑得分最高的 2-3 个子项，说清好在哪、与现有国规教材的差异在哪。

### 2. 关键短板
挑得分最低的 3-5 个子项，每项用 2-3 句话讲清楚：低分说明什么、会带来什么影响。

### 3. 论证会竞争力判断
基于得分数据推演通过概率。哪些维度加分、哪些减分、综合判断。对比同类选题的竞争格局。

### 4. 改进建议
3-5 条具体措施，每条说清做什么、怎么做。按优先级排序，区分硬伤（必须解决）和锦上添花（有了更好）。硬伤 2-4 条，锦上添花最多 1 条。

直接输出报告，不要开场白。"""

    messages = [
        {
            "role": "system",
            "content": (
                "你是一位资深教育出版选题论证专家，擅长从评分数据中快速定位关键问题。"
                "分析风格：简洁、具体、一针见血。每个判断有数据支撑，不堆砌修辞。"
            ),
        },
        {"role": "user", "content": prompt},
    ]

    result = _call_deepseek(messages, temperature=0.0, max_tokens=4096)

    # --- cache store ---
    if result is not None:
        _cache_set(key, result)

    return result
