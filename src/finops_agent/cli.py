"""CLI: python -m finops_agent.cli --sample  (no AWS needed)
        python -m finops_agent.cli --live    (uses boto3 + your AWS profile)
"""
from __future__ import annotations
import argparse, json, os, sys
from .analyzer import parse_cost_by_service, daily_totals, detect_anomalies, budget_status
from .recommendations import idle_ec2, unattached_ebs, old_snapshots, s3_without_lifecycle, total_saving
from .bedrock_summary import summarise

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "..", "sample_data.json")

def build_report(data: dict) -> dict:
    services = parse_cost_by_service(data["cost_explorer"])
    recs = (idle_ec2(data.get("ec2", [])) + unattached_ebs(data.get("ebs", []))
            + old_snapshots(data.get("snapshots", []))
            + s3_without_lifecycle(data.get("s3", [])))
    return {
        "top_services": [{"service": s.service, "amount_usd": s.amount_usd} for s in services],
        "anomalies": detect_anomalies(daily_totals(data["cost_explorer"])),
        "budgets": [budget_status(b) for b in data.get("budgets", [])],
        "recommendations": [r.to_dict() for r in recs],
        "total_estimated_monthly_saving_usd": total_saving(recs),
    }

def fetch_live(days: int = 30) -> dict:
    """Fetch real data with boto3 (imported lazily; not needed for --sample)."""
    import boto3, datetime
    ce = boto3.client("ce", region_name="us-east-1")
    end = datetime.date.today(); start = end - datetime.timedelta(days=days)
    cost = ce.get_cost_and_usage(
        TimePeriod={"Start": str(start), "End": str(end)}, Granularity="DAILY",
        Metrics=["UnblendedCost"], GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}])
    return {"cost_explorer": cost, "ec2": [], "ebs": [], "snapshots": [], "s3": [], "budgets": []}

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AWS FinOps AI Agent")
    ap.add_argument("--sample", action="store_true", help="run on bundled sample data")
    ap.add_argument("--live", action="store_true", help="fetch from AWS via boto3")
    ap.add_argument("--json", action="store_true", help="print JSON report only")
    args = ap.parse_args(argv)
    if args.live:
        data = fetch_live()
    else:
        with open(os.path.normpath(SAMPLE)) as fh:
            data = json.load(fh)
    report = build_report(data)
    print(json.dumps(report, indent=2) if args.json else summarise(report))
    return 0

if __name__ == "__main__":
    sys.exit(main())
