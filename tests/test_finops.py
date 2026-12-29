import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from finops_agent.analyzer import parse_cost_by_service, detect_anomalies, budget_status
from finops_agent.recommendations import idle_ec2, unattached_ebs, total_saving
from finops_agent.bedrock_summary import build_prompt, summarise
from finops_agent.cli import build_report

with open(os.path.join(os.path.dirname(__file__), "..", "sample_data.json")) as fh:
    SAMPLE = json.load(fh)

class TestAnalyzer(unittest.TestCase):
    def test_top_service_is_ec2(self):
        services = parse_cost_by_service(SAMPLE["cost_explorer"])
        self.assertEqual(services[0].service, "Amazon EC2")
        self.assertGreater(services[0].amount_usd, services[1].amount_usd)
    def test_anomaly_day_flagged(self):
        daily = [(f"2026-12-0{i}", a) for i, a in enumerate([42,44,41,43,45,42,98], 1)]
        anomalies = detect_anomalies(daily)
        self.assertEqual([a["date"] for a in anomalies], ["2026-12-07"])
    def test_budget_warning(self):
        status = budget_status(SAMPLE["budgets"][0])
        self.assertEqual(status["used_percent"], 88.0)
        self.assertEqual(status["status"], "warning")

class TestRecommendations(unittest.TestCase):
    def test_only_idle_instance_flagged(self):
        recs = idle_ec2(SAMPLE["ec2"])
        self.assertEqual([r.resource_id for r in recs], ["i-0sample1"])
    def test_savings_add_up(self):
        report = build_report(SAMPLE)
        self.assertGreater(report["total_estimated_monthly_saving_usd"], 0)
        self.assertIn("Potential monthly saving", summarise(report))
    def test_prompt_is_grounded(self):
        self.assertIn("Do not invent numbers", build_prompt({"top_services": []}))

if __name__ == "__main__":
    unittest.main()
