"""Policy index: loads 职业教育政策文件 and provides keyword search."""

import json
import logging
from pathlib import Path
from typing import List, Dict, Set

from server.config import POLICY_DIR, POLICY_INDEX_PATH, POLICY_KEYWORDS
from server.parsers.docx_policy import parse_all_policies

logger = logging.getLogger(__name__)


class PolicyIndex:
    """In-memory index of policy document chunks."""

    def __init__(self):
        self.chunks: List[dict] = []
        self._keyword_to_chunks: Dict[str, List[int]] = {}

    def build(self, force: bool = False) -> int:
        """Build or load the policy index.

        Args:
            force: If True, re-parse docx files even if cache exists.

        Returns:
            Number of chunks loaded.
        """
        if not force and POLICY_INDEX_PATH.exists():
            logger.info(f"Loading cached policy index from {POLICY_INDEX_PATH}")
            self.chunks = json.loads(POLICY_INDEX_PATH.read_text(encoding="utf-8"))
            self._rebuild_keyword_map()
            logger.info(f"  → {len(self.chunks)} chunks loaded")
            return len(self.chunks)

        logger.info("Building policy index from docx files...")
        self.chunks = parse_all_policies(POLICY_DIR, POLICY_KEYWORDS)

        # Also extract all keywords inline (in case the parser missed some)
        for chunk in self.chunks:
            text = chunk.get("text", "")
            found = [kw for kw in POLICY_KEYWORDS if kw in text]
            chunk["keywords"] = list(set(chunk.get("keywords", []) + found))

        # Save cache
        POLICY_INDEX_PATH.write_text(
            json.dumps(self.chunks, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.info(f"  → Cached to {POLICY_INDEX_PATH}")
        self._rebuild_keyword_map()
        return len(self.chunks)

    def _rebuild_keyword_map(self):
        """Build keyword → chunk indices map."""
        self._keyword_to_chunks = {}
        for i, chunk in enumerate(self.chunks):
            for kw in chunk.get("keywords", []):
                if kw not in self._keyword_to_chunks:
                    self._keyword_to_chunks[kw] = []
                self._keyword_to_chunks[kw].append(i)

    def search_by_keywords(self, text: str) -> List[dict]:
        """Find policy chunks that have keyword overlap with the given text.

        Args:
            text: Text to match against policy keywords.

        Returns:
            List of matching chunks with match_count annotation.
        """
        matched_keywords = [kw for kw in POLICY_KEYWORDS if kw in text]
        if not matched_keywords:
            return []

        # Score each chunk by keyword overlap
        chunk_scores: Dict[int, int] = {}
        for kw in matched_keywords:
            for idx in self._keyword_to_chunks.get(kw, []):
                chunk_scores[idx] = chunk_scores.get(idx, 0) + 1

        # Sort by score descending
        results = []
        for idx, score in sorted(chunk_scores.items(), key=lambda x: -x[1]):
            chunk = dict(self.chunks[idx])
            chunk["match_count"] = score
            chunk["matched_keywords"] = [
                kw for kw in matched_keywords
                if kw in self._keyword_to_chunks and idx in self._keyword_to_chunks[kw]
            ]
            results.append(chunk)

        return results

    def get_keyword_hits(self, text: str) -> Dict[str, int]:
        """Count how many policy chunks each keyword appears in.

        Args:
            text: The text to extract keywords from.

        Returns:
            Dict mapping keyword → chunk count.
        """
        matched = [kw for kw in POLICY_KEYWORDS if kw in text]
        return {
            kw: len(self._keyword_to_chunks.get(kw, []))
            for kw in matched
        }

    def count_matching_chunks(self, text: str) -> int:
        """Count how many policy chunks match the given text."""
        matches = self.search_by_keywords(text)
        return len(matches)


# Singleton
policy_index = PolicyIndex()
