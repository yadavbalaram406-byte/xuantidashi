"""Pydantic models for catalog entries."""

from pydantic import BaseModel
from typing import List, Optional


class CatalogEntry(BaseModel):
    """A single entry from the 十四五国规教材清单."""
    id: int
    publisher: str = ""
    book_name: str = ""
    author: str = ""
    isbn: str = ""
    major: str = ""
    publish_date: str = ""
    price: float = 0.0
    remark: str = ""
    source: str = ""  # "中职" or "高职"
    category_path: List[str] = []  # e.g. ["公共基础课", "思想政治"]

    @property
    def is_guigui(self) -> bool:
        """Check if this entry is labeled as 国规."""
        return "国规" in self.remark

    @property
    def is_revised(self) -> bool:
        """Check if this is a revised edition of a 国规."""
        return "修订" in self.remark or "国规" in self.remark


class CatalogSearchResult(BaseModel):
    """Result of searching the catalog."""
    query: str
    total: int
    entries: List[CatalogEntry]
