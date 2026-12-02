"""Dedup (SQLite) + raw evidence JSON — the traceability layer.

One pool address is alerted once. Every alert saves the exact API
response it was scored from, so any number in the alert can be checked.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "data" / "evidence"


def seen_db_path(db_path: Path | str = "seen_pools.db") -> Path:
    return Path(db_path)


def already_alerted(db_path: Path | str, pool_address: str) -> bool:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS seen_pools (pool_address TEXT PRIMARY KEY, alerted_at TEXT)"
        )
        row = conn.execute(
            "SELECT 1 FROM seen_pools WHERE pool_address = ?", (pool_address,)
        ).fetchone()
        return row is not None


def mark_alerted(db_path: Path | str, pool_address: str, alerted_at: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS seen_pools (pool_address TEXT PRIMARY KEY, alerted_at TEXT)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO seen_pools VALUES (?, ?)", (pool_address, alerted_at)
        )


def save_evidence(pool_address: str, fetched_at_utc: str, payload: dict) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    stamp = fetched_at_utc.replace(":", "").replace("-", "")
    path = EVIDENCE_DIR / f"{pool_address}_{stamp}.json"
    record = {
        "pool_address": pool_address,
        "fetched_at_utc": fetched_at_utc,
        "endpoint": "/onchain/networks/solana/new_pools",
        "source": "CoinGecko API",
        "payload": payload,
    }
    path.write_text(json.dumps(record, indent=2))
    return path
