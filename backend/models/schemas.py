from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class TrendItem(BaseModel):
    id: str
    title: str
    source: str
    url: str
    summary: str
    fetched_at: datetime


class EthicsResult(BaseModel):
    trend_id: str
    risk_score: float           # 0.0 (safe) to 1.0 (high risk)
    flags: list[str]            # e.g. ["sexism", "ragebait", "stereotype"]
    explanation: str
    needs_rewrite: bool


class ContentResult(BaseModel):
    trend_id: str
    original_title: str
    rewritten_title: str
    caption: str
    hashtags: list[str]
    script_hook: str


class MemoryEntry(BaseModel):
    id: int
    trend_id: str
    title: str
    risk_score: float
    flags: list[str]
    rewritten_title: str
    created_at: datetime

    class Config:
        from_attributes = True


class PipelineResult(BaseModel):
    trend: TrendItem
    ethics: EthicsResult
    content: ContentResult


class ReportSummary(BaseModel):
    total_analyzed: int
    high_risk_count: int
    top_flags: list[str]
    avg_risk_score: float
    recent_rewrites: list[ContentResult]
    generated_at: datetime


class RunPipelineRequest(BaseModel):
    sources: list[str] = ["reddit", "news", "jobs"]
    max_items: int = 10
