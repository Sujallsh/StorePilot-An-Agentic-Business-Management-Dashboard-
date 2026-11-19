import unittest

from app.services.analytics import BusinessAnalytics


class BusinessAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.analytics = BusinessAnalytics()

    def test_dashboard_uses_latest_month(self) -> None:
        dashboard = self.analytics.dashboard()
        self.assertEqual(dashboard.period, "November 2026")

    def test_revenue_is_calculated_from_orders(self) -> None:
        metrics = self.analytics.period_metrics("2026-11")
        self.assertAlmostEqual(metrics.revenue, 8187.75)

    def test_detects_known_operational_risks(self) -> None:
        insight_ids = {item.id for item in self.analytics.insights("2026-11", "2026-10")}
        self.assertTrue({"marketing-spend", "returns", "dead-stock"}.issubset(insight_ids))

    def test_manager_answer_contains_evidence(self) -> None:
        response = self.analytics.answer_question("Where are we losing money?")
        self.assertGreaterEqual(len(response.evidence), 1)
        self.assertIn("Net profit", response.answer)

    def test_manager_routes_questions_to_distinct_analyses(self) -> None:
        questions = [
            "How is marketing performing?",
            "Why are customers returning products?",
            "Do we have too much inventory?",
            "Tell me about the Winter Jacket",
        ]
        answers = [self.analytics.answer_question(question).answer for question in questions]
        self.assertEqual(len(set(answers)), len(questions))
        self.assertIn("Marketing spent", answers[0])
        self.assertIn("Refunds total", answers[1])
        self.assertIn("inventory risk", answers[2])
        self.assertIn("Winter Jacket generated", answers[3])


if __name__ == "__main__":
    unittest.main()

