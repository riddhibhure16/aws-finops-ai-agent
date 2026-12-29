"""Parse AWS Cost Explorer responses and detect spend anomalies.

The functions here are pure (no AWS calls) so they can be unit-tested
with sample data. Live fetching lives in ``cli.py`` behind boto3.
"""
from __future__ import annotations
import statistics
from dataclasses import dataclass

@dataclass
class ServiceCost:
    service: str
    amount_usd: float

def parse_cost_by_service(response: dict) -> list[ServiceCost]:
    """Extract per-service totals from a Cost Explorer get_cost_and_usage reply."""
    totals: dict[str, float] = {}
    for period in response.get("ResultsByTime", []):
        for group in period.get("Groups", []):
            service = group["Keys"][0]
            amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
            totals[service] = totals.get(service, 0.0) + amount
    return sorted(
        (ServiceCost(s, round(a, 2)) for s, a in totals.items()),
        key=lambda x: x.amount_usd, reverse=True)

def daily_totals(response: dict) -> list[tuple[str, float]]:
    out = []
    for period in response.get("ResultsByTime", []):
        total = float(period.get("Total", {}).get("UnblendedCost", {}).get("Amount", 0))
        out.append((period["TimePeriod"]["Start"], round(total, 2)))
    return out

def detect_anomalies(daily: list[tuple[str, float]], threshold: float = 2.0) -> list[dict]:
    """Flag days whose spend is > mean + threshold * stdev (simple, explainable)."""
    if len(daily) < 4:
        return []
    amounts = [a for _, a in daily]
    mean, stdev = statistics.mean(amounts), statistics.pstdev(amounts)
    if stdev == 0:
        return []
    return [{"date": d, "amount_usd": a, "mean_usd": round(mean, 2),
             "deviation_sigma": round((a - mean) / stdev, 2)}
            for d, a in daily if a > mean + threshold * stdev]

def budget_status(budget: dict) -> dict:
    """Summarise one AWS Budgets budget dict (describe_budgets shape)."""
    limit = float(budget["BudgetLimit"]["Amount"])
    actual = float(budget.get("CalculatedSpend", {}).get("ActualSpend", {}).get("Amount", 0))
    forecast = float(budget.get("CalculatedSpend", {}).get("ForecastedSpend", {}).get("Amount", 0))
    pct = round(actual / limit * 100, 1) if limit else 0.0
    return {"name": budget.get("BudgetName", "unnamed"), "limit_usd": limit,
            "actual_usd": actual, "forecast_usd": forecast, "used_percent": pct,
            "status": "over" if pct >= 100 else "warning" if pct >= 80 else "ok"}
