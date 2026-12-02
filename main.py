"""Solana Pool Scout — poll new Solana pools, score, alert via Telegram.

Usage:
    python main.py --once   # one poll cycle (safe first test)
    python main.py          # loop every POLL_SECONDS (default 300)

Env (see .env.example): COINGECKO_API_KEY (required),
TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID (optional — without them, alerts
print to stdout), GEMINI_API_KEY (optional — without it, reasons use a
template built from the score breakdown).
"""
from __future__ import annotations

import argparse
import os
import time
from datetime import datetime, timezone

from dotenv import load_dotenv

from scout.coingecko import CoinGeckoClient
from scout.reasoner import gemini_reason
from scout.scorer import score_pool
from scout.store import already_alerted, mark_alerted, save_evidence
from scout.telegram import format_alert, send_alert

load_dotenv()


def run_once(client: CoinGeckoClient, db_path: str = "seen_pools.db") -> dict:
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = client.new_pools(page=1)
    stats = {"fetched": 0, "passed": 0, "failed": 0, "alerted": 0, "skipped_seen": 0}
    for pool in payload.get("data", []):
        stats["fetched"] += 1
        attrs = pool.get("attributes", {})
        address = attrs.get("address")
        if not address:
            stats["failed"] += 1
            continue
        result = score_pool(attrs)
        if not result["pass"]:
            stats["failed"] += 1
            continue
        stats["passed"] += 1
        if already_alerted(db_path, address):
            stats["skipped_seen"] += 1
            continue
        evidence_path = save_evidence(address, fetched_at, pool)
        reason = gemini_reason(attrs.get("name", address), result)
        text = format_alert(
            attrs.get("name", address), address, attrs, result, reason,
            str(evidence_path), fetched_at,
        )
        bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID")
        if bot_token and chat_id:
            send_alert(bot_token, chat_id, text)
        else:
            print(text)
            print("--- (no Telegram configured, printed only) ---")
        mark_alerted(db_path, address, fetched_at)
        stats["alerted"] += 1
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Solana Pool Scout")
    parser.add_argument("--once", action="store_true", help="run one poll cycle and exit")
    args = parser.parse_args()

    client = CoinGeckoClient(os.environ.get("COINGECKO_API_KEY", ""))
    poll_seconds = int(os.environ.get("POLL_SECONDS", "300"))
    print("ping:", client.ping())
    while True:
        stats = run_once(client)
        print(f"[{datetime.now(timezone.utc).isoformat()}] cycle done: {stats}")
        if args.once:
            break
        time.sleep(poll_seconds)


if __name__ == "__main__":
    main()
