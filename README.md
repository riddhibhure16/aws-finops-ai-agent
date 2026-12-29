# AWS FinOps AI Agent

A Python agent that analyses AWS spend with **Cost Explorer** and **AWS Budgets**,
flags idle / oversized resources, and uses **Amazon Bedrock** to turn the numbers
into a short, manager-readable summary.

> Honest scope: this is a clean reference implementation of the FinOps AI agent
> concept I built and deployed to AWS in my cloud role, where FinOps work
> (rightsizing, idle-resource cleanup, budget alerts) contributed to a **55%
> reduction in cloud expenditure**. Sample data in this repo is synthetic.

## Architecture

```mermaid
flowchart LR
    CE[AWS Cost Explorer] --> A[Analyzer\nper-service cost, anomalies]
    B[AWS Budgets] --> A
    EC2[EC2 / EBS / Snapshots / S3\nutilisation data] --> R[Recommendation rules\nidle, unattached, old, no lifecycle]
    A --> REP[JSON report]
    R --> REP
    REP --> BR[Amazon Bedrock\ngrounded summary prompt]
    BR --> OUT[Summary for humans]
    REP -. no AWS access .-> LOCAL[Local template summary]
```

## How it works

1. **Analyzer** (`src/finops_agent/analyzer.py`) — parses Cost Explorer
   `get_cost_and_usage` responses into per-service totals, daily trend and
   spend anomalies (days > mean + 2σ), and summarises Budgets status.
2. **Recommendations** (`recommendations.py`) — explainable rules: idle EC2
   (avg CPU < 5%), unattached EBS volumes, snapshots older than 90 days,
   S3 buckets without a lifecycle policy. Each carries an estimated monthly
   saving. Nothing is auto-deleted; a human reviews first.
3. **Bedrock layer** (`bedrock_summary.py`) — builds a prompt containing only
   the computed JSON and instructs the model not to invent numbers. Without
   AWS access it falls back to a local template summary, so the demo runs
   anywhere.

## Run it

```bash
# No AWS account needed — bundled synthetic sample data
PYTHONPATH=src python3 -m finops_agent.cli --sample
PYTHONPATH=src python3 -m finops_agent.cli --sample --json

# Live mode (read-only Cost Explorer call via your AWS profile)
pip install -r requirements.txt
PYTHONPATH=src python3 -m finops_agent.cli --live

# Tests (stdlib unittest, no dependencies)
python3 -m unittest discover -s tests -v
```

## Sample output

```
FinOps summary (local template — connect Bedrock for AI narrative):
- Amazon EC2: $213.0
- Amazon RDS: $88.75
- Amazon S3: $53.25
- Anomaly 2026-12-07: $98.0 (2.44 sigma above mean $50.71)
- Budget monthly-cloud: 88.0% used (warning)
- Potential monthly saving identified: $82.4
```

## Tech

Python 3.12 · AWS Cost Explorer · AWS Budgets · Amazon Bedrock · boto3 (live mode only)

## What I learned

- FinOps is mostly visibility + follow-through: the savings came from acting on
  idle resources and rightsizing every week, not from one big change.
- Grounding an LLM prompt in pre-computed numbers keeps summaries trustworthy.
- Keeping analysis logic pure and AWS calls at the edges makes cloud code testable.

## Author

Riddhi Sunil Bhure — AWS Cloud Engineer (Solutions Architect – Associate,
AI Practitioner, Cloud Practitioner) · [LinkedIn](https://linkedin.com/in/riddhibhure)
