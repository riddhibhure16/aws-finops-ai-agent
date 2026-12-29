"""Amazon Bedrock summary layer.

Builds a grounded prompt from the numbers the analyzer produced (the model
only explains figures, it never invents them). Without AWS access a local
template summary is returned instead, so the demo runs anywhere.
"""
from __future__ import annotations
import json

def build_prompt(report: dict) -> str:
    return (
        "You are a FinOps assistant. Using ONLY the JSON below, write a short "
        "summary for an engineering manager: top cost drivers, any anomaly or "
        "budget risk, and the top 3 savings actions with amounts. "
        "Do not invent numbers.\n\n" + json.dumps(report, indent=2))

def local_summary(report: dict) -> str:
    top = report.get("top_services", [])[:3]
    lines = ["FinOps summary (local template — connect Bedrock for AI narrative):"]
    lines += [f"- {s['service']}: ${s['amount_usd']}" for s in top]
    for a in report.get("anomalies", []):
        lines.append(f"- Anomaly {a['date']}: ${a['amount_usd']} "
                     f"({a['deviation_sigma']} sigma above mean ${a['mean_usd']})")
    for b in report.get("budgets", []):
        lines.append(f"- Budget {b['name']}: {b['used_percent']}% used ({b['status']})")
    lines.append(f"- Potential monthly saving identified: "
                 f"${report.get('total_estimated_monthly_saving_usd', 0)}")
    return "\n".join(lines)

def summarise(report: dict, bedrock_client=None,
              model_id: str = "anthropic.claude-3-haiku-20240307-v1:0") -> str:
    """Use Bedrock if a client is supplied, else the local template."""
    if bedrock_client is None:
        return local_summary(report)
    body = json.dumps({"anthropic_version": "bedrock-2023-05-31",
                       "max_tokens": 600,
                       "messages": [{"role": "user", "content": build_prompt(report)}]})
    resp = bedrock_client.invoke_model(modelId=model_id, body=body)
    payload = json.loads(resp["body"].read())
    return payload["content"][0]["text"]
