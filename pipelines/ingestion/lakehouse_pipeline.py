# language: Python 3.12, file: pipelines/ingestion/lakehouse_pipeline.py
"""Local executable Bronze -> Silver -> Gold lakehouse pipeline with quarantine and OpenLineage metadata."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def run_local_lakehouse(input_records: list[dict[str, Any]], output_root: Path) -> dict[str, Any]:
    bronze_dir = output_root / "bronze"
    silver_dir = output_root / "silver"
    gold_dir = output_root / "gold"
    quarantine_dir = output_root / "quarantine"
    for d in (bronze_dir, silver_dir, gold_dir, quarantine_dir):
        d.mkdir(parents=True, exist_ok=True)

    (bronze_dir / "transactions.json").write_text(json.dumps(input_records, indent=2), encoding="utf-8")

    silver: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    for rec in input_records:
        if rec.get("amount_usd", -1) <= 0 or not rec.get("transaction_id"):
            quarantine.append({"record": rec, "reason": "data_quality_contract_violation"})
        else:
            silver.append(rec)

    (silver_dir / "transactions_clean.json").write_text(json.dumps(silver, indent=2), encoding="utf-8")
    (quarantine_dir / "transactions_quarantine.json").write_text(
        json.dumps(quarantine, indent=2), encoding="utf-8"
    )

    by_channel: dict[str, dict[str, float]] = {}
    for rec in silver:
        ch = str(rec.get("channel", "unknown"))
        bucket = by_channel.setdefault(ch, {"count": 0, "total_amount_usd": 0.0})
        bucket["count"] += 1
        bucket["total_amount_usd"] = round(bucket["total_amount_usd"] + float(rec["amount_usd"]), 2)

    (gold_dir / "channel_aggregates.json").write_text(json.dumps(by_channel, indent=2), encoding="utf-8")

    lineage = {
        "eventTime": datetime.now(UTC).isoformat(),
        "job": "banking_lakehouse_medallion_pipeline",
        "bronze_count": len(input_records),
        "silver_count": len(silver),
        "quarantine_count": len(quarantine),
        "gold_channels": len(by_channel),
    }
    (output_root / "openlineage_event.json").write_text(json.dumps(lineage, indent=2), encoding="utf-8")
    return lineage
