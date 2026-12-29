"""Rightsizing / idle-resource recommendation rules.

Each rule takes plain dicts (shaped like trimmed boto3 responses) and
returns recommendations with an estimated monthly saving, so a human can
review before acting. Nothing here deletes or modifies resources.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass
class Recommendation:
    resource_id: str
    action: str
    reason: str
    estimated_monthly_saving_usd: float
    def to_dict(self): return asdict(self)

def idle_ec2(instances: list[dict], cpu_threshold: float = 5.0) -> list[Recommendation]:
    """Instances averaging below cpu_threshold % CPU over the window."""
    recs = []
    for i in instances:
        if i.get("state") == "running" and i.get("avg_cpu_percent", 100) < cpu_threshold:
            recs.append(Recommendation(
                i["instance_id"], "stop-or-downsize",
                f"Avg CPU {i['avg_cpu_percent']}% over {i.get('window_days', 14)} days",
                round(i.get("monthly_cost_usd", 0) * 0.8, 2)))
    return recs

def unattached_ebs(volumes: list[dict]) -> list[Recommendation]:
    return [Recommendation(v["volume_id"], "snapshot-then-delete",
            f"Unattached {v.get('size_gb', '?')} GB volume",
            round(v.get("monthly_cost_usd", 0), 2))
            for v in volumes if v.get("state") == "available"]

def old_snapshots(snapshots: list[dict], max_age_days: int = 90) -> list[Recommendation]:
    return [Recommendation(s["snapshot_id"], "review-and-delete",
            f"Snapshot is {s['age_days']} days old",
            round(s.get("monthly_cost_usd", 0), 2))
            for s in snapshots if s.get("age_days", 0) > max_age_days]

def s3_without_lifecycle(buckets: list[dict]) -> list[Recommendation]:
    return [Recommendation(b["name"], "add-lifecycle-policy",
            "No lifecycle rule: old objects stay in S3 Standard",
            round(b.get("monthly_cost_usd", 0) * 0.3, 2))
            for b in buckets if not b.get("has_lifecycle_policy")]

def total_saving(recs: list[Recommendation]) -> float:
    return round(sum(r.estimated_monthly_saving_usd for r in recs), 2)
