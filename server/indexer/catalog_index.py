"""Catalog index: loads 国规教材清单 and provides search."""

import json
import logging
from pathlib import Path
from typing import List, Optional

from server.config import CATALOG_FILES, CATALOG_INDEX_PATH
from server.models.catalog import CatalogEntry
from server.parsers.xlsx_catalog import parse_all_catalogs

logger = logging.getLogger(__name__)


class CatalogIndex:
    """In-memory searchable index of the 十四五国规教材 catalog."""

    def __init__(self):
        self.entries: List[CatalogEntry] = []

    def build(self, force: bool = False) -> int:
        """Build or load the catalog index.

        Args:
            force: If True, re-parse xlsx files even if cache exists.

        Returns:
            Number of entries loaded.
        """
        if not force and CATALOG_INDEX_PATH.exists():
            logger.info(f"Loading cached catalog index from {CATALOG_INDEX_PATH}")
            raw = json.loads(CATALOG_INDEX_PATH.read_text(encoding="utf-8"))
            self.entries = [CatalogEntry(**e) for e in raw]
            logger.info(f"  → {len(self.entries)} entries loaded")
            return len(self.entries)

        logger.info("Building catalog index from xlsx files...")
        self.entries = parse_all_catalogs(CATALOG_FILES)
        logger.info(f"  → {len(self.entries)} total entries")

        # Save cache
        data = [e.model_dump() for e in self.entries]
        CATALOG_INDEX_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.info(f"  → Cached to {CATALOG_INDEX_PATH}")
        return len(self.entries)

    def search(
        self,
        query: str = "",
        author: str = "",
        major: str = "",
        source: str = "",
        guigui_only: bool = False,
        limit: int = 50,
    ) -> List[CatalogEntry]:
        """Search the catalog.

        Args:
            query: Keyword search in book name
            author: Author name to search
            major: Major/专业 filter
            source: "中职" or "高职" filter
            guigui_only: Only return 国规 entries
            limit: Max results

        Returns:
            Matching CatalogEntry list
        """
        results = []
        for e in self.entries:
            if guigui_only and not e.is_guigui:
                continue
            if source and e.source != source:
                continue
            if author and author not in e.author:
                continue
            if major and major not in e.major:
                continue
            if query and query not in e.book_name:
                continue
            results.append(e)
            if len(results) >= limit:
                break
        return results

    def search_author_guigui(self, author_name: str) -> List[CatalogEntry]:
        """Find 国规教材 by a specific author."""
        return self.search(author=author_name, guigui_only=True, limit=100)

    def search_major(self, major_keyword: str, limit: int = 100) -> List[CatalogEntry]:
        """Find entries in a given major/专业 area."""
        return self.search(major=major_keyword, limit=limit)

    def count_by_major(self, major_keyword: str) -> int:
        """Count how many entries match a major keyword."""
        return sum(1 for e in self.entries if major_keyword in e.major)

    def get_majors_for_query(self, query: str) -> List[str]:
        """Get all unique majors that match a query."""
        majors = set()
        for e in self.entries:
            if query in e.book_name or query in e.major:
                majors.add(e.major)
        return sorted(majors)


# Singleton
catalog_index = CatalogIndex()
