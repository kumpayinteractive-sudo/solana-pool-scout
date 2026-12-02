"""Telegram alerts via the Bot API — plain requests, no extra library."""
from __future__ import annotations

import requests


def format_alert(name: str, pool_address: str, attributes: dict,
                 result: dict, reason: str, evidence_file: str,
                 fetched_at_utc: str) -> str:
    inputs = result["inputs"]
    liq = inputs["liquidity_usd"]
    vol = inputs["volume_24h_usd"]
    change = inputs["price_change_24h_pct"]
    price = attributes.get("base_token_price_usd")
    fdv = attributes.get("fdv_usd")
    lines = [
        f"🟢 POOL BARU SOLANA — Skor {result['score']}/100",
        "",
        name,
        f"Pool: {pool_address}",
        f"Harga: ${price} ({change:+.1f}% / 24j)" if price and change is not None
        else f"Harga: ${price}" if price else "Harga: tidak tersedia",
        "",
        f"Likuiditas: ${liq:,.0f}" if liq is not None else "Likuiditas: tidak tersedia",
        f"FDV: ${fdv:,.0f}" if fdv else "FDV: tidak tersedia",
        f"Volume 24j: ${vol:,.0f}" if vol is not None else "Volume 24j: tidak tersedia",
        f"Tx 24j: {inputs['transactions_24h']} "
        f"({inputs['buys_24h']} beli / {inputs['sells_24h']} jual)",
        "",
        "Kenapa lolos:",
        reason,
        "",
        f"Bukti: {evidence_file}",
        f"Diambil: {fetched_at_utc} via /onchain/networks/solana/new_pools",
        "Data by CoinGecko API",
    ]
    return "\n".join(lines)


def send_alert(bot_token: str, chat_id: str, text: str) -> dict:
    resp = requests.post(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()
