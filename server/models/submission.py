"""Pydantic models for parsed submission data."""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime


class TocTask(BaseModel):
    name: str = ""
    cases: int = 0


class TocProject(BaseModel):
    name: str = ""
    reviewer: str = ""
    task_count: int = 0
    case_count: int = 0
    tasks: List[TocTask] = Field(default_factory=list)


class TocStructure(BaseModel):
    project_count: int = 0
    task_count: int = 0
    case_count: int = 0
    credit_hours_practice: Optional[int] = None
    credit_hours_theory: Optional[int] = None
    has_three_level: bool = False   # project → task → case
    projects: List[TocProject] = Field(default_factory=list)


class FormFields(BaseModel):
    """Extracted fields from the submission form."""
    报送日期: str = ""
    编辑部: str = ""
    编室选题编号: str = ""
    丛书名: str = ""
    书名: str = ""
    开本: str = ""
    估价: str = ""
    作者: str = ""
    著作方式: str = ""
    作者单位: str = ""
    职务职称: str = ""
    作者专业: str = ""
    联系电话: str = ""
    读者对象: str = ""
    稿酬方式: str = ""
    出版方式: str = ""
    书稿来源: str = ""
    预估字数: str = ""
    预计销量: str = ""
    装帧形式: str = ""
    成品尺寸: str = ""
    颜色: str = ""
    封面用纸: str = ""
    内文用纸: str = ""
    印数: str = ""
    预计交稿时间: str = ""
    预计出版时间: str = ""
    是否引进版权: str = ""
    责任编辑: str = ""
    作者简介: str = ""
    内容提要: str = ""
    作者身份类型: str = ""
    曾出规划教材: str = ""
    资助费用: str = ""

    class Config:
        extra = "allow"


class ParsedSubmission(BaseModel):
    """Complete parsed submission document."""
    id: str
    file_name: str
    parsed_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    form: FormFields = Field(default_factory=FormFields)
    选题背景: str = ""
    选题价值: List[str] = Field(default_factory=list)
    选题特色: List[str] = Field(default_factory=list)
    选题分析: List[str] = Field(default_factory=list)
    目录结构: Optional[TocStructure] = None

    # All raw text for full-text search & keyword matching
    full_text: str = ""

    def build_full_text(self) -> str:
        """Concatenate all text fields for keyword matching."""
        parts = [
            self.form.书名, self.form.作者, self.form.作者单位,
            self.form.职务职称, self.form.作者专业, self.form.读者对象,
            self.form.作者简介, self.form.内容提要,
            self.选题背景,
            " ".join(self.选题价值),
            " ".join(self.选题特色),
            " ".join(self.选题分析),
        ]
        self.full_text = " ".join(p for p in parts if p)
        return self.full_text


class ParseResponse(BaseModel):
    """API response for parse endpoint."""
    id: str
    file_name: str
    parsed_at: str
    form: FormFields
    选题背景: str = ""
    选题价值: List[str] = Field(default_factory=list)
    选题特色: List[str] = Field(default_factory=list)
    选题分析: List[str] = Field(default_factory=list)
    目录结构: Optional[TocStructure] = None
