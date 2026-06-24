"""Pydantic models for scoring engine."""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class RuleMode(str, Enum):
    AUTO = "auto"
    SEMI = "semi"
    MANUAL = "manual"


class RuleResult(BaseModel):
    rule_id: str
    description: str
    score: float
    max_score: float
    mode: RuleMode
    evidence: str = ""
    confidence: float = 1.0
    needs_review: bool = False
    review_reason: str = ""
    original_score: Optional[float] = None  # AI original when overridden
    adjusted: bool = False  # True if score was manually overridden


class DimensionResult(BaseModel):
    name: str
    key: str
    score: float
    max_score: float
    weight: float
    rules: List[RuleResult] = Field(default_factory=list)
    level: str = ""  # "强" | "中" | "弱"


class CompetitorInfo(BaseModel):
    """Simplified competitor from catalog search."""
    书名: str = ""
    出版社: str = ""
    出版年: str = ""
    定价: float = 0.0
    估算年销: str = ""
    评分: str = ""
    特点: str = ""


class ReaderPersonaData(BaseModel):
    primary: str = ""
    radar: dict = Field(default_factory=lambda: {"dims": [], "values": []})
    segments: list = Field(default_factory=list)


class TrendData(BaseModel):
    keywords: list = Field(default_factory=list)
    trendline: dict = Field(default_factory=lambda: {"years": [], "values": []})
    summary: str = ""


class RiskData(BaseModel):
    level: str = ""
    title: str = ""
    desc: str = ""
    mitigation: str = ""
    basis: str = ""


class BenefitData(BaseModel):
    定价: float = 0
    印数: int = 0
    动销率: float = 0
    预计销量: int = 0
    码洋: float = 0
    单册成本: float = 0
    总成本: float = 0
    毛利: float = 0
    毛利率: float = 0
    回本周期: str = ""


class MarketMatch(BaseModel):
    competitor_count: int = 0
    catalog_overlap: List[str] = Field(default_factory=list)
    policy_matches: List[str] = Field(default_factory=list)
    majors_covered: List[str] = Field(default_factory=list)


class ScoringResponse(BaseModel):
    id: str
    scored_at: str
    total_score: float
    grade: str
    recommendation: str
    recommendation_key: str = "follow"
    one_line_verdict: str = ""
    dimensions: List[DimensionResult] = Field(default_factory=list)
    needs_review: List[RuleResult] = Field(default_factory=list)

    # Report data (compatible with existing frontend)
    score_breakdown: List[dict] = Field(default_factory=list)
    competitors: List[CompetitorInfo] = Field(default_factory=list)
    market_summary: str = ""
    reader_persona: ReaderPersonaData = Field(default_factory=ReaderPersonaData)
    trends: TrendData = Field(default_factory=TrendData)
    risks: List[RiskData] = Field(default_factory=list)
    benefit: BenefitData = Field(default_factory=BenefitData)
    suggestions: List[str] = Field(default_factory=list)
