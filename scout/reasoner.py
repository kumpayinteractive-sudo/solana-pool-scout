"""Human-readable reasons for a passing pool.

The score is computed by scorer.py, never by the LLM. The LLM only
narrates the numbers it is given, in English or Indonesian, and is told
explicitly not to invent numbers. Without a Gemini key, a template reason
is used instead — the agent still works end to end.
"""
from __future__ import annotations

import os

import requests

DEFAULT_MODEL = "gemini-3.5-flash-lite"  # proven working 3 Dec 2026; gemini-3.6-flash and gemini-4-hydrogen both returned 503 that day

_SYSTEM = (
    "You write a short reason why a Solana liquidity pool passed an initial "
    "screen. Use ONLY the numbers given in the user message. Never invent, "
    "estimate, or round up a number. If a value is missing, write "
    "'not available'. Never claim the token is safe, is not a scam, or will "
    "rise in price. Keep it to 3 short bullet points, in Indonesian."
)


def template_reason(name: str, result: dict) -> str:
    inputs = result["inputs"]
    lines = [
        f"Likuiditas ${inputs['liquidity_usd']:,.0f} — di atas ambang $50.000"
        if inputs["liquidity_usd"] and inputs["liquidity_usd"] >= 50_000
        else f"Likuiditas ${inputs['liquidity_usd']:,.0f}"
        if inputs["liquidity_usd"] is not None
        else "Likuiditas tidak tersedia",
        f"Volume 24 jam ${inputs['volume_24h_usd']:,.0f} dengan "
        f"{inputs['transactions_24h']} transaksi "
        f"({inputs['buys_24h']} beli / {inputs['sells_24h']} jual)",
    ]
    return "\n".join(f"• {line}" for line in lines)


def gemini_reason(name: str, result: dict, api_key: str | None = None,
                  model: str | None = None) -> str:
    """Return a grounded reason, via Gemini if a key is set, else the template."""
    api_key = api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return template_reason(name, result)
    model = model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    inputs = result["inputs"]
    prompt = (
        f"Pool: {name}\nScore: {result['score']}/100\n"
        f"Breakdown: {result['breakdown']}\n"
        f"Liquidity USD: {inputs['liquidity_usd']}\n"
        f"Volume 24h USD: {inputs['volume_24h_usd']}\n"
        f"Transactions 24h: {inputs['transactions_24h']} "
        f"(buys {inputs['buys_24h']}, sells {inputs['sells_24h']})\n"
        f"Price change 24h %: {inputs['price_change_24h_pct']}\n"
        f"Pool age minutes: {inputs['pool_age_minutes']}\n"
    )
    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": api_key},
            json={"system_instruction": {"parts": [{"text": _SYSTEM}]},
                    "contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        resp.raise_for_status()
        parts = resp.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except Exception:
        # A failed LLM call must never block an alert: fall back to template.
        return template_reason(name, result)
