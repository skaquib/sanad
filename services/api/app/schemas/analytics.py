from datetime import date, datetime

from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_open: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
    breached_open: int
    at_risk_open: int
    avg_resolution_hours: float | None
    generated_at: datetime


class TrendPoint(BaseModel):
    date: date
    created: int
    resolved: int
    breached: int


class AnalyticsTrend(BaseModel):
    days: int
    points: list[TrendPoint]
