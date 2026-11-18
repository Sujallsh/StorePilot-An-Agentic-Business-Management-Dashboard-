from typing import Literal

from pydantic import BaseModel, Field


class KPI(BaseModel):
    label: str
    value: float
    formatted: str
    change_percent: float | None = None
    trend: Literal["up", "down", "flat"] = "flat"


class Insight(BaseModel):
    id: str
    title: str
    explanation: str
    impact: float
    severity: Literal["high", "medium", "low"]
    category: Literal["profit", "marketing", "returns", "inventory", "sales"]
    recommendation: str


class ProductPerformance(BaseModel):
    product: str
    revenue: float
    profit: float
    margin_percent: float
    units_sold: int
    stock: int


class DashboardResponse(BaseModel):
    period: str
    kpis: list[KPI]
    revenue_series: list[dict]
    expense_breakdown: list[dict]
    products: list[ProductPerformance]
    insights: list[Insight]


class ManagerQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Evidence(BaseModel):
    label: str
    value: str


class ManagerAnswer(BaseModel):
    answer: str
    evidence: list[Evidence]
    suggested_questions: list[str]
    mode: Literal["huggingface", "deterministic"] = "deterministic"
    model: str | None = None
    warning: str | None = None


class AgentStatus(BaseModel):
    configured: bool
    model: str
    provider: str = "Hugging Face"

