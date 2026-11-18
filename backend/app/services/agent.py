from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from huggingface_hub import InferenceClient

from app.models import Evidence, ManagerAnswer
from app.services.analytics import BusinessAnalytics


load_dotenv()


DEFAULT_MODEL = "LiquidAI/LFM3-1.7B"


class StorePilotAgent:
    """Hugging Face response layer grounded in deterministic business analytics."""

    def __init__(self, analytics: BusinessAnalytics | None = None) -> None:
        self.analytics = analytics or BusinessAnalytics()
        self.model = os.getenv("STOREPILOT_MODEL", DEFAULT_MODEL).strip()
        self.token = os.getenv("HF_TOKEN", "").strip()

    @property
    def configured(self) -> bool:
        return bool(self.token and not self.token.startswith("replace_"))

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
            fallback.warning = "Hugging Face is not configured. Add HF_TOKEN to backend/.env and restart the API."
            return fallback

        context = self._business_context()
        client = InferenceClient(model=self.model, token=self.token)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are StorePilot, a careful business performance analyst for a small online clothing store. "
                    "Answer the owner's exact question using only the supplied business data. Do not invent numbers. "
                    "State the main conclusion first, cite the relevant figures, explain the likely cause, and give at most "
                    "three practical actions. If the data cannot answer the question, say which information is missing. "
                    "Keep the answer under 180 words. This is operational decision support, not accounting or investment advice."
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

        try:
            response = client.chat_completion(
                messages=messages,
                max_tokens=350,
                temperature=0.2,
            )
            content = response.choices[0].message.content
            if not content or not content.strip():
                raise RuntimeError("The model returned an empty response")
            return ManagerAnswer(
                answer=content.strip(),
                evidence=self._evidence(),
                suggested_questions=[
                    "Why did profit fall while revenue increased?",
                    "Which product should I investigate first?",
                    "How can I reduce costs without hurting sales?",
                ],
                mode="huggingface",
                model=self.model,
            )
        except Exception as error:
            fallback = self.analytics.answer_question(question)
            fallback.model = self.model
            error_text = str(error).lower()
            if "402" in error_text or "payment required" in error_text or "pre-paid credits" in error_text:
                fallback.warning = "Hugging Face requires inference credits for this account, so StorePilot used local analysis."
            elif "model_not_supported" in error_text or "not supported by any provider" in error_text:
                fallback.warning = "The selected model is not available through your enabled Hugging Face providers, so StorePilot used local analysis."
            else:
                fallback.warning = f"Hugging Face could not answer, so StorePilot used local analysis: {type(error).__name__}."
            return fallback

