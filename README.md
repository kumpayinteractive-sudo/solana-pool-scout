# Solana Pool Scout

An AI agent that screens new Solana pools and sends Telegram alerts — with every number traceable to CoinGecko API data.

Built for the **Long Tail hackathon** (CoinGecko API × Superteam, 1–15 Dec 2026), track **AI Agents**.

> "The agent doesn't guess: every alert carries a score, a reason, and the raw API evidence behind it."

**Data by CoinGecko API**

## What it does

1. Polls `GET /onchain/networks/solana/new_pools` every 5 minutes.
2. Scores each new pool 0–100 with deterministic, transparent rules (see `scout/scorer.py`).
3. Pools scoring ≥ 60 with no red flag get a human-readable reason (Gemini Flash, grounded strictly on the API numbers — it may not invent numbers) and a Telegram alert.
4. Every alert saves its raw API response as evidence: `data/evidence/<pool_address>_<timestamp>.json`.

This is **not** a trading bot. It never swaps, never holds a wallet, never gives investment advice. It only says "this pool passed an initial screen, based on this data".

## Scoring (0–100, pass ≥ 60)

| Component | Weight | Rule |
|---|---|---|
| Liquidity (`reserve_in_usd`) | 30 | ≥ $20k = 30, $10k–20k = 22, $5k–10k = 14, $2k–5k = 7, < $2k = 0 |
| Volume 24h (`volume_usd.h24`) | 25 | ≥ $10k = 25, $5k–10k = 18, $2k–5k = 12, $500–2k = 6, < $500 = 0 |
| Transactions 24h (buys + sells) | 20 | ≥ 300 = 20, 100–300 = 14, 50–100 = 8, 20–50 = 4, < 20 = 0 |
| Pool age (`pool_created_at`) | 15 | < 48h = 15, but < 15 min = 5 (too new, higher rug risk) |
| Price change 24h | 10 | 0–50% = 10, 50–200% = 5, > 200% or deeply negative = 0 |

Red flags (instant fail, any score): liquidity < $2,000, or volume 24h < $500 **and** transactions < 20, or missing base token.

Bands calibrated 2 Dec 2026 on 55 unique new Solana pools: medians were liquidity $1,639, volume 24h $260, transactions 37. The first bands (liquidity ≥ $50k, volume ≥ $100k) were reached by 2/55 and 0/55 pools. After tuning, 5/55 unique pools (9%) pass at ≥ 60, median score 29 (was 15).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and fill in your own keys. Never commit `.env`.

```bash
COINGECKO_API_KEY=your-coingecko-analyst-key
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
TELEGRAM_CHAT_ID=your-telegram-chat-id
GEMINI_API_KEY=your-gemini-api-key  # optional: without it, reasons use a template
GEMINI_MODEL=gemini-3.5-flash-lite
```

Get the CoinGecko key from the Long Tail hackathon API access form. Create the Telegram bot via `@BotFather` (`/newbot`), add it to a channel/group as admin, and use that chat's ID.

## Run

One poll cycle (safe first test, no loop):

```bash
python main.py --once
```

Live loop (polls every 5 minutes):

```bash
python main.py
```

Without `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`, alerts are printed to stdout instead of sent — useful for testing.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Reading the evidence

Each alert names its evidence file, e.g. `data/evidence/9x...AbC_20261208T100500Z.json`. That file is the raw CoinGecko API response for the pool, plus `fetched_at_utc` and the endpoint used. Any number in the alert can be checked against it.

## Project structure

```
solana-pool-scout/
├── README.md
├── .env.example
├── requirements.txt
├── main.py            # poll loop
├── scout/
│   ├── coingecko.py   # API client, one function per endpoint
│   ├── scorer.py      # deterministic scoring, pure functions
│   ├── reasoner.py    # Gemini narration, strictly grounded
│   ├── telegram.py    # Telegram alerts
│   └── store.py       # SQLite dedup + evidence JSON
├── tests/
│   └── test_scorer.py
└── data/evidence/     # raw API evidence (gitignored except .gitkeep)
```

## Limits, stated honestly

- A passing score is an initial screen, not a safety verdict. It does not detect scams.
- New-pool data is noisy: many pools have tiny or missing liquidity.
- No price predictions. Ever.
