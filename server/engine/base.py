"""Base classes for the scoring engine."""

from dataclasses import dataclass, field
from typing import List, Optional, Protocol

from server.models.scoring import RuleResult, DimensionResult, RuleMode
from server.models.submission import ParsedSubmission
from server.models.catalog import CatalogEntry


@dataclass
class ScoringContext:
    """Context passed to all scoring rules."""
    submission: ParsedSubmission
    catalog_entries: List[CatalogEntry]  # from catalog_index.search()
    policy_chunks: List[dict]  # from policy_index.search_by_keywords()
    policy_keyword_hits: dict  # from policy_index.get_keyword_hits()
    catalog_major_count: int = 0  # count of entries in same major


class ScoringRule:
    """Base class for a single scoring rule within a dimension."""

    rule_id: str = ""
    description: str = ""
    max_points: float = 5.0
    mode: RuleMode = RuleMode.AUTO

    def evaluate(self, ctx: ScoringContext) -> RuleResult:
        """Evaluate this rule. Override in subclasses."""
        raise NotImplementedError

    def _result(self, score: float, evidence: str = "", confidence: float = 1.0,
                needs_review: bool = False, review_reason: str = "") -> RuleResult:
        """Helper to build a RuleResult."""
        return RuleResult(
            rule_id=self.rule_id,
            description=self.description,
            score=min(score, self.max_points),
            max_score=self.max_points,
            mode=self.mode,
            evidence=evidence[:300],
            confidence=confidence,
            needs_review=needs_review,
            review_reason=review_reason,
        )


class BaseScorer:
    """Base class for a dimension scorer."""

    dimension_name: str = ""
    dimension_key: str = ""
    max_score: float = 20.0
    rules: List[ScoringRule] = []

    def score(self, ctx: ScoringContext) -> DimensionResult:
        """Run all rules and aggregate into a DimensionResult."""
        results = [rule.evaluate(ctx) for rule in self.rules]
        total = round(sum(r.score for r in results), 1)
        return DimensionResult(
            name=self.dimension_name,
            key=self.dimension_key,
            score=min(total, self.max_score),
            max_score=self.max_score,
            weight=0.0,  # set by aggregator
            rules=results,
            level=self._level(total),
        )

    def _level(self, score: float) -> str:
        pct = score / self.max_score if self.max_score > 0 else 0
        if pct >= 0.70:
            return "强"
        if pct >= 0.40:
            return "中"
        return "弱"


# ── Helper functions for rules ──

def text_contains_any(text: str, keywords: List[str]) -> bool:
    """Check if text contains any of the given keywords."""
    return any(kw in text for kw in keywords)


def text_contains_count(text: str, keywords: List[str]) -> int:
    """Count how many keywords appear in text."""
    return sum(1 for kw in keywords if kw in text)


def count_team_members(author_bio: str, toc_reviewers: List[str] = None) -> int:
    """Count distinct team members from bio and ToC reviewers."""
    import re
    names = set()
    # Chinese names: 2-4 chars, possibly with spaces
    # Look for patterns like "主编：xxx yyy" or "编审：xxx"
    patterns = [
        r'主编[：:]\s*(.+?)(?:副主编|参编|$)',
        r'副主编[：:]\s*(.+?)(?:参编|$)',
        r'参编[：:]\s*(.+?)$',
    ]
    # Simpler: count unique names from reviewer fields
    if toc_reviewers:
        for r in toc_reviewers:
            if r and len(r) >= 2:
                names.add(r.strip())
    return max(len(names), 1)  # at least 1 (the main author)
