from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.models import DashboardResponse, Insight, KPI, ManagerAnswer, Evidence, ProductPerformance


DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_csv(filename: str) -> list[dict[str, str]]:
    with (DATA_DIR / filename).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.0f}"


def _percent_change(current: float, previous: float) -> float | None:
    if previous == 0:
        return None
    return round((current - previous) / abs(previous) * 100, 1)


def _trend(change: float | None) -> str:
    if change is None or abs(change) < 0.05:
        return "flat"
    return "up" if change > 0 else "down"


@dataclass
class PeriodMetrics:
    revenue: float = 0
    cogs: float = 0
    shipping: float = 0
    refunds: float = 0
    operating_expenses: float = 0
    marketing_spend: float = 0
    orders: int = 0
    units: int = 0

    @property
    def gross_profit(self) -> float:
        return self.revenue - self.cogs - self.shipping - self.refunds

    @property
    def net_profit(self) -> float:
        return self.gross_profit - self.operating_expenses - self.marketing_spend

    @property
    def margin(self) -> float:
        return self.net_profit / self.revenue * 100 if self.revenue else 0


class BusinessAnalytics:
    def __init__(self) -> None:
        self.products = {row["product_id"]: row for row in _read_csv("products.csv")}
        self.orders = _read_csv("orders.csv")
        self.expenses = _read_csv("expenses.csv")
        self.returns = _read_csv("returns.csv")
        self.marketing = _read_csv("marketing.csv")

    @staticmethod
    def _month(date_value: str) -> str:
        return date_value[:7]

    def available_months(self) -> list[str]:
        months = {self._month(row["date"]) for row in self.orders}
        return sorted(months)

    def period_metrics(self, month: str) -> PeriodMetrics:
        metrics = PeriodMetrics()
        order_ids: set[str] = set()

        for row in self.orders:
            if self._month(row["date"]) != month:
                continue
            quantity = int(row["quantity"])
            unit_price = float(row["unit_price"])
            discount = float(row["discount_pct"]) / 100
            product = self.products[row["product_id"]]
            metrics.revenue += quantity * unit_price * (1 - discount)
            metrics.cogs += quantity * float(product["cost_price"])
            metrics.shipping += float(row["shipping_cost"])
            metrics.units += quantity
            order_ids.add(row["order_id"])

        metrics.orders = len(order_ids)
        metrics.refunds = sum(
            float(row["refund_amount"])
            for row in self.returns
            if self._month(row["date"]) == month
        )
        metrics.operating_expenses = sum(
            float(row["amount"])
            for row in self.expenses
            if self._month(row["date"]) == month
        )
        metrics.marketing_spend = sum(
            float(row["spend"])
            for row in self.marketing
            if self._month(row["date"]) == month
        )
        return metrics

    def product_performance(self, month: str) -> list[ProductPerformance]:
        totals: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0, "profit": 0, "units": 0})
        refunds: dict[str, float] = defaultdict(float)

        for row in self.returns:
            if self._month(row["date"]) == month:
                refunds[row["product_id"]] += float(row["refund_amount"])

        for row in self.orders:
            if self._month(row["date"]) != month:
                continue
            product_id = row["product_id"]
            quantity = int(row["quantity"])
            revenue = quantity * float(row["unit_price"]) * (1 - float(row["discount_pct"]) / 100)
            cost = quantity * float(self.products[product_id]["cost_price"])
            profit = revenue - cost - float(row["shipping_cost"])
            totals[product_id]["revenue"] += revenue
            totals[product_id]["profit"] += profit
            totals[product_id]["units"] += quantity

        result: list[ProductPerformance] = []
        for product_id, product in self.products.items():
            revenue = totals[product_id]["revenue"]
            profit = totals[product_id]["profit"] - refunds[product_id]
            margin = profit / revenue * 100 if revenue else 0
            result.append(
                ProductPerformance(
                    product=product["name"],
                    revenue=round(revenue, 2),
                    profit=round(profit, 2),
                    margin_percent=round(margin, 1),
                    units_sold=int(totals[product_id]["units"]),
                    stock=int(product["current_stock"]),
                )
            )
        return sorted(result, key=lambda item: item.revenue, reverse=True)

    def revenue_series(self) -> list[dict]:
        by_day: dict[str, float] = defaultdict(float)
        for row in self.orders:
            revenue = int(row["quantity"]) * float(row["unit_price"]) * (1 - float(row["discount_pct"]) / 100)
            by_day[row["date"]] += revenue
        return [{"date": date, "revenue": round(value, 2)} for date, value in sorted(by_day.items())]

    def insights(self, month: str, previous_month: str) -> list[Insight]:
        current = self.period_metrics(month)
        previous = self.period_metrics(previous_month)
        products = self.product_performance(month)
        insights: list[Insight] = []

        ad_change = current.marketing_spend - previous.marketing_spend
        if ad_change > 0:
            insights.append(
                Insight(
                    id="marketing-spend",
                    title="Marketing spend rose faster than revenue",
                    explanation=f"Marketing cost increased by {_money(ad_change)} compared with the previous month.",
                    impact=round(ad_change, 2),
                    severity="high" if ad_change > 400 else "medium",
                    category="marketing",
                    recommendation="Review campaign-level return and pause campaigns that fail to cover product margin.",
                )
            )

        refund_change = current.refunds - previous.refunds
        if refund_change > 0:
            insights.append(
                Insight(
                    id="returns",
                    title="Refunds are reducing monthly profit",
                    explanation=f"Refunds increased by {_money(refund_change)}. Product-specific return reasons need investigation.",
                    impact=round(refund_change, 2),
                    severity="high" if refund_change > 250 else "medium",
                    category="returns",
                    recommendation="Review sizing information and product quality for the highest-return item.",
                )
            )

        low_margin = [product for product in products if product.revenue > 0 and product.margin_percent < 15]
        if low_margin:
            product = low_margin[0]
            insights.append(
                Insight(
                    id="low-margin",
                    title=f"{product.product} has a weak contribution margin",
                    explanation=f"Its margin is {product.margin_percent:.1f}% after product cost, shipping and refunds.",
                    impact=round(max(product.revenue - product.profit, 0), 2),
                    severity="medium",
                    category="profit",
                    recommendation="Test a smaller discount or minimum order value before increasing sales volume.",
                )
            )

        dead_stock = [product for product in products if product.units_sold <= 2 and product.stock >= 40]
        if dead_stock:
            product = max(dead_stock, key=lambda item: item.stock)
            insights.append(
                Insight(
                    id="dead-stock",
                    title=f"{product.product} is tying up inventory",
                    explanation=f"Only {product.units_sold} units sold while {product.stock} units remain in stock.",
                    impact=round(product.stock * 10, 2),
                    severity="medium",
                    category="inventory",
                    recommendation="Bundle this item with a strong seller instead of applying a store-wide discount.",
                )
            )

        return sorted(insights, key=lambda item: item.impact, reverse=True)

    def dashboard(self) -> DashboardResponse:
        months = self.available_months()
        month = months[-1]
        previous_month = months[-2]
        current = self.period_metrics(month)
        previous = self.period_metrics(previous_month)

        def kpi(label: str, value: float, previous_value: float, formatted: str) -> KPI:
            change = _percent_change(value, previous_value)
            return KPI(label=label, value=round(value, 2), formatted=formatted, change_percent=change, trend=_trend(change))

        expense_total = current.operating_expenses + current.marketing_spend + current.shipping + current.refunds
        expense_breakdown = [
            {"name": "Operations", "value": round(current.operating_expenses, 2)},
            {"name": "Marketing", "value": round(current.marketing_spend, 2)},
            {"name": "Shipping", "value": round(current.shipping, 2)},
            {"name": "Refunds", "value": round(current.refunds, 2)},
        ]

        return DashboardResponse(
            period=datetime.strptime(month, "%Y-%m").strftime("%B %Y"),
            kpis=[
                kpi("Revenue", current.revenue, previous.revenue, _money(current.revenue)),
                kpi("Net profit", current.net_profit, previous.net_profit, _money(current.net_profit)),
                kpi("Profit margin", current.margin, previous.margin, f"{current.margin:.1f}%"),
                kpi("Total expenses", expense_total, previous.operating_expenses + previous.marketing_spend + previous.shipping + previous.refunds, _money(expense_total)),
            ],
            revenue_series=self.revenue_series(),
            expense_breakdown=expense_breakdown,
            products=self.product_performance(month),
            insights=self.insights(month, previous_month),
        )

    def answer_question(self, question: str) -> ManagerAnswer:
        dashboard = self.dashboard()
        lowered = question.lower()
        kpis = {item.label: item for item in dashboard.kpis}
        top_insights = dashboard.insights[:3]

        def response(answer: str, evidence: list[Evidence], suggestions: list[str]) -> ManagerAnswer:
            return ManagerAnswer(answer=answer, evidence=evidence, suggested_questions=suggestions)

        matched_product = next(
            (product for product in dashboard.products if product.product.lower() in lowered),
            None,
        )

        if matched_product:
            return response(
                (
                    f"{matched_product.product} generated {_money(matched_product.revenue)} in revenue and "
                    f"{_money(matched_product.profit)} in contribution profit during {dashboard.period}. "
                    f"Its margin is {matched_product.margin_percent:.1f}%, {matched_product.units_sold} units sold, "
                    f"and {matched_product.stock} units remain in stock."
                ),
                [
                    Evidence(label="Revenue", value=_money(matched_product.revenue)),
                    Evidence(label="Contribution profit", value=_money(matched_product.profit)),
                    Evidence(label="Remaining stock", value=str(matched_product.stock)),
                ],
                ["Why is this product's margin low?", "Which product performs better?"],
            )

        if any(word in lowered for word in ("marketing", "advert", "campaign", "instagram", "google", "tiktok")):
            current_month = self.available_months()[-1]
            campaigns = [row for row in self.marketing if self._month(row["date"]) == current_month]
            campaign_rows = []
            for campaign in campaigns:
                spend = float(campaign["spend"])
                revenue = float(campaign["revenue"])
                campaign_rows.append((campaign["platform"], spend, revenue, revenue / spend if spend else 0))
            weakest = min(campaign_rows, key=lambda item: item[3])
            total_spend = sum(item[1] for item in campaign_rows)
            total_revenue = sum(item[2] for item in campaign_rows)
            return response(
                (
                    f"Marketing spent {_money(total_spend)} and attributed {_money(total_revenue)} in revenue during "
                    f"{dashboard.period}. {weakest[0]} is the weakest campaign at {weakest[3]:.2f} revenue per advertising dollar. "
                    "Review or pause it before increasing the overall budget."
                ),
                [
                    Evidence(label="Marketing spend", value=_money(total_spend)),
                    Evidence(label="Attributed revenue", value=_money(total_revenue)),
                    Evidence(label="Weakest campaign", value=f"{weakest[0]} · {weakest[3]:.2f}x"),
                ],
                ["Which campaign should I pause?", "How much did marketing cost increase?"],
            )

        if any(word in lowered for word in ("return", "refund", "returned")):
            current_month = self.available_months()[-1]
            current_returns = [row for row in self.returns if self._month(row["date"]) == current_month]
            reason_totals: dict[str, float] = defaultdict(float)
            for item in current_returns:
                reason_totals[item["reason"]] += float(item["refund_amount"])
            top_reason, top_value = max(reason_totals.items(), key=lambda item: item[1])
            total_refunds = sum(reason_totals.values())
            return response(
                (
                    f"Refunds total {_money(total_refunds)} across {len(current_returns)} returns in {dashboard.period}. "
                    f"The largest reason is '{top_reason}', responsible for {_money(top_value)}. "
                    "Correct the related product information first, then monitor the return rate next month."
                ),
                [
                    Evidence(label="Total refunds", value=_money(total_refunds)),
                    Evidence(label="Returned orders", value=str(len(current_returns))),
                    Evidence(label="Largest reason", value=f"{top_reason} · {_money(top_value)}"),
                ],
                ["Which products were returned?", "How much did refunds increase?"],
            )

        if any(word in lowered for word in ("inventory", "stock", "overstock", "unsold")):
            inventory_risk = sorted(
                dashboard.products,
                key=lambda item: (item.stock / max(item.units_sold, 1)),
                reverse=True,
            )
            riskiest = inventory_risk[0]
            return response(
                (
                    f"{riskiest.product} has the highest inventory risk: {riskiest.stock} units remain while only "
                    f"{riskiest.units_sold} sold in {dashboard.period}. Consider a targeted bundle or supplier-order reduction "
                    "instead of a store-wide discount."
                ),
                [
                    Evidence(label="Highest-risk product", value=riskiest.product),
                    Evidence(label="Units remaining", value=str(riskiest.stock)),
                    Evidence(label="Units sold", value=str(riskiest.units_sold)),
                ],
                ["Which items are close to running out?", "Should I discount the unsold stock?"],
            )

        if any(word in lowered for word in ("expense", "cost", "spending", "spend")):
            expenses = sorted(dashboard.expense_breakdown, key=lambda item: item["value"], reverse=True)
            total = sum(item["value"] for item in expenses)
            largest = expenses[0]
            return response(
                (
                    f"Tracked operating outflows total {_money(total)} in {dashboard.period}. {largest['name']} is the "
                    f"largest category at {_money(largest['value'])}. Review that category first because it represents "
                    f"{largest['value'] / total * 100:.1f}% of these outflows."
                ),
                [Evidence(label=item["name"], value=_money(item["value"])) for item in expenses],
                ["Why did expenses increase?", "Which cost should I reduce first?"],
            )

        if any(word in lowered for word in ("recommend", "improve", "action", "fix", "better")):
            actions = " ".join(
                f"{index}) {insight.recommendation}"
                for index, insight in enumerate(top_insights, start=1)
            )
            return response(
                f"StorePilot recommends these actions for {dashboard.period}: {actions}",
                [Evidence(label=insight.title, value=_money(insight.impact)) for insight in top_insights],
                ["Which action should I do first?", "How can I improve profit?"],
            )

        if "profit" in lowered or "loss" in lowered or "money" in lowered:
            causes = " ".join(
                f"{index}) {insight.explanation}"
                for index, insight in enumerate(top_insights, start=1)
            )
            answer = (
                f"Net profit for {dashboard.period} is {kpis['Net profit'].formatted}. "
                f"The largest detected pressure points are: {causes}"
            )
            return response(
                answer,
                [Evidence(label=insight.title, value=_money(insight.impact)) for insight in top_insights],
                ["Which loss should I address first?", "How can I improve profit?"],
            )
        elif "product" in lowered or "sell" in lowered:
            best = dashboard.products[0]
            weakest = min((item for item in dashboard.products if item.revenue > 0), key=lambda item: item.margin_percent)
            answer = (
                f"{best.product} generated the most revenue at {_money(best.revenue)}. "
                f"{weakest.product} has the weakest active margin at {weakest.margin_percent:.1f}%."
            )
            return response(
                answer,
                [
                    Evidence(label="Top revenue product", value=best.product),
                    Evidence(label="Weakest margin", value=f"{weakest.product} · {weakest.margin_percent:.1f}%"),
                ],
                ["Tell me about Winter Jacket", "Which product has the most stock?"],
            )
        elif "revenue" in lowered or "sales" in lowered:
            best = dashboard.products[0]
            return response(
                (
                    f"Revenue for {dashboard.period} is {kpis['Revenue'].formatted}, a "
                    f"{abs(kpis['Revenue'].change_percent or 0):.1f}% increase from the previous month. "
                    f"{best.product} contributed the most product revenue at {_money(best.revenue)}."
                ),
                [
                    Evidence(label="Revenue", value=kpis["Revenue"].formatted),
                    Evidence(label="Monthly change", value=f"{kpis['Revenue'].change_percent}%"),
                    Evidence(label="Top product", value=best.product),
                ],
                ["Why didn't profit grow with sales?", "Which products drove revenue?"],
            )
        else:
            answer = (
                f"For {dashboard.period}, revenue is {kpis['Revenue'].formatted} and net profit is "
                f"{kpis['Net profit'].formatted}. Ask about profit, products, returns, marketing or inventory for a deeper investigation."
            )
            return response(
                answer,
                [
                    Evidence(label="Revenue", value=kpis["Revenue"].formatted),
                    Evidence(label="Net profit", value=kpis["Net profit"].formatted),
                ],
                [
                    "Why did profit change this month?",
                    "Which product has the weakest margin?",
                    "Where are we losing the most money?",
                ],
            )

