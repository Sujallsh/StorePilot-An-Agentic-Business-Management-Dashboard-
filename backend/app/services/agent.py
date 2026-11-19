from __future__ import annotations

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv

from app.models import Evidence, ManagerAnswer
from app.services.analytics import BusinessAnalytics


load_dotenv()


DEFAULT_MODEL = "google/gemma-4-26b-a4b-it:free"
DEFAULT_FALLBACK_MODEL = "openrouter/free"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class StorePilotAgent:
    """OpenRouter response layer grounded in deterministic business analytics."""

    def __init__(self, analytics: BusinessAnalytics | None = None) -> None:
        self.analytics = analytics or BusinessAnalytics()
        self.model = os.getenv("STOREPILOT_MODEL", DEFAULT_MODEL).strip()
        self.fallback_model = os.getenv("STOREPILOT_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    @property
    def configured(self) -> bool:
        return bool(self.api_key and not self.api_key.startswith("replace_"))

    def _business_context(self) -> dict[str, Any]:
        dashboard = self.analytics.dashboard()
        return {
            "period": dashboard.period,
            "kpis": [
                {
                    "name": metric.label,
                    "value": metric.formatted,
                    "change_percent": metric.change_percent,
                }
                for metric in dashboard.kpis
            ],
            "detected_issues": [
                {
                    "title": insight.title,
                    "evidence": insight.explanation,
                    "estimated_impact": insight.impact,
                    "recommendation": insight.recommendation,
                }
                for insight in dashboard.insights
            ],
            "products": [
                {
                    "name": product.product,
                    "revenue": product.revenue,
                    "profit": product.profit,
                    "margin_percent": product.margin_percent,
                    "units_sold": product.units_sold,
                    "stock": product.stock,
                }
                for product in dashboard.products
            ],
            "expense_breakdown": dashboard.expense_breakdown,
        }

    def _evidence(self) -> list[Evidence]:
        dashboard = self.analytics.dashboard()
        return [
            Evidence(label=insight.title, value=f"${insight.impact:,.0f} estimated impact")
            for insight in dashboard.insights[:3]
        ]

    def answer(self, question: str) -> ManagerAnswer:
        if not self.configured:
            fallback = self.analytics.answer_question(question)
            fallback.warning = "OpenRouter is not configured. Add OPENROUTER_API_KEY to backend/.env and restart the API."
            return fallback

        context = self._business_context()
        messages = [
            {
                "role": "system",
                "content": (
                    "You are StorePilot, a careful business performance analyst for a small online clothing store. "
                    "Answer the owner's exact question using only the supplied business data. Do not invent numbers. "
                    "State the main conclusion first, cite the relevant figures, explain the likely cause, and give at most "
                    "three practical actions. If the data cannot answer the question, say which information is missing. "
                    "Keep the answer under 180 words. Use clean plain text with short paragraphs; do not use Markdown headings, "
                    "bold markers, tables, or bullet symbols. This is operational decision support, not accounting or investment advice."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"BUSINESS DATA\n{json.dumps(context, separators=(',', ':'))}\n\n"
                    f"OWNER QUESTION\n{question}"
                ),
            },
        ]

        request_body = {
            "models": [self.model, self.fallback_model],
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "StorePilot",
        }

        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(OPENROUTER_URL, headers=headers, json=request_body)
                response.raise_for_status()
                payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            if not content or not content.strip():
                raise RuntimeError("The model returned an empty response")
            content = content.replace("**", "").replace("### ", "").strip()
            return ManagerAnswer(
                answer=content,
                evidence=self._evidence(),
                suggested_questions=[
                    "Why did profit fall while revenue increased?",
                    "Which product should I investigate first?",
                    "How can I reduce costs without hurting sales?",
                ],
                mode="openrouter",
                model=payload.get("model", self.model),
            )
        except Exception as error:
            fallback = self.analytics.answer_question(question)
            fallback.model = self.model
            status_code = error.response.status_code if isinstance(error, httpx.HTTPStatusError) else None
            if status_code == 401:
                fallback.warning = "OpenRouter rejected the API key. Check OPENROUTER_API_KEY and restart the API."
            elif status_code == 402:
                fallback.warning = "OpenRouter requires credits or a valid free-model route, so StorePilot used local analysis."
            elif status_code == 429:
                fallback.warning = "The free OpenRouter model is currently rate limited. StorePilot used local analysis; try again shortly."
            elif status_code == 404:
                fallback.warning = "The selected OpenRouter model is unavailable. StorePilot used local analysis."
            else:
                fallback.warning = f"OpenRouter could not answer, so StorePilot used local analysis: {type(error).__name__}."
            return fallback

