"""Deterministic pool scoring — pure functions, no LLM, no network.

Every input is read from the CoinGecko pool `attributes` object. Missing
or null numbers score 0 for that component instead of crashing.
"""
from __future__ import annotations

from datetime import datetime, timezone

PASS_SCORE = 60
MIN_LIQUIDITY_USD = 5_000


def _num(value) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _age_minutes(pool_created_at: str | None, now: datetime | None = None) -> float | None:
    if not pool_created_at:
        return None
    try:
        created = datetime.fromisoformat(pool_created_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    now = now or datetime.now(timezone.utc)
    return (now - created).total_seconds() / 60


def score_pool(attributes: dict, now: datetime | None = None) -> dict:
    """Score one pool. Returns score, breakdown, pass/fail and red flags."""
    liquidity = _num(attributes.get("reserve_in_usd"))
    volume = attributes.get("volume_usd") or {}
    volume_24h = _num(volume.get("h24"))
    txns = attributes.get("transactions") or {}
    tx_24h = txns.get("h24") or {}
    buys = _num(tx_24h.get("buys")) or 0
    sells = _num(tx_24h.get("sells")) or 0
    total_txns = buys + sells
    price_change = attributes.get("price_change_percentage") or {}
    change_24h = _num(price_change.get("h24"))
    age_min = _age_minutes(attributes.get("pool_created_at"), now)

    breakdown = {
        "liquidity": 30 if liquidity is not None and liquidity >= 50_000
        else 20 if liquidity is not None and liquidity >= 10_000
        else 10 if liquidity is not None and liquidity >= 5_000 else 0,
        "volume_24h": 25 if volume_24h is not None and volume_24h >= 100_000
        else 18 if volume_24h is not None and volume_24h >= 25_000
        else 10 if volume_24h is not None and volume_24h >= 5_000 else 0,
        "transactions": 20 if total_txns >= 500
        else 14 if total_txns >= 100
        else 7 if total_txns >= 20 else 0,
        "age": 5 if age_min is not None and age_min < 15
        else 15 if age_min is not None and age_min < 48 * 60 else 0,
        "price_change": 10 if change_24h is not None and 0 <= change_24h <= 50
        else 5 if change_24h is not None and 50 < change_24h <= 200 else 0,
    }
    score = sum(breakdown.values())

    red_flags = []
    if liquidity is not None and liquidity < MIN_LIQUIDITY_USD:
        red_flags.append(f"liquidity ${liquidity:,.0f} below ${MIN_LIQUIDITY_USD:,} floor")
    if liquidity is None:
        red_flags.append("liquidity missing from API response")
    if (volume_24h or 0) < 5_000 and total_txns < 20:
        red_flags.append("dead pool: volume 24h < $5,000 and fewer than 20 transactions")
    if not (attributes.get("name") or "").strip():
        red_flags.append("missing pool name / base token")

    return {
        "score": score,
        "breakdown": breakdown,
        "pass": score >= PASS_SCORE and not red_flags,
        "red_flags": red_flags,
        "inputs": {
            "liquidity_usd": liquidity,
            "volume_24h_usd": volume_24h,
            "transactions_24h": int(total_txns),
            "buys_24h": int(buys),
            "sells_24h": int(sells),
            "price_change_24h_pct": change_24h,
            "pool_age_minutes": age_min,
        },
    }
