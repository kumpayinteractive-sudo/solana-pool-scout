"""CoinGecko Pro API client — one function per endpoint, no hidden logic.

Base URL and header are the hackathon Analyst ones from the Builder Kit:
https://pro-api.coingecko.com/api/v3 with header x-cg-pro-api-key.
"""
from __future__ import annotations

import requests

BASE_URL = "https://pro-api.coingecko.com/api/v3"
NETWORK = "solana"


class CoinGeckoClient:
    def __init__(self, api_key: str, timeout: int = 20):
        if not api_key:
            raise ValueError("COINGECKO_API_KEY is empty — copy .env.example to .env and fill it in")
        self._headers = {"x-cg-pro-api-key": api_key}
        self._timeout = timeout

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = requests.get(
            f"{BASE_URL}{path}", headers=self._headers, params=params, timeout=self._timeout
        )
        resp.raise_for_status()
        return resp.json()

    def ping(self) -> dict:
        """Health check: GET /ping."""
        return self._get("/ping")

    def new_pools(self, page: int = 1) -> dict:
        """Latest Solana pools (past 48h): GET /onchain/networks/solana/new_pools."""
        return self._get(
            f"/onchain/networks/{NETWORK}/new_pools",
            params={"include": "base_token,quote_token,dex", "page": page},
        )

    def pool(self, pool_address: str) -> dict:
        """Detail for one pool: GET /onchain/networks/solana/pools/{address}."""
        return self._get(
            f"/onchain/networks/{NETWORK}/pools/{pool_address}",
            params={"include": "base_token,quote_token,dex"},
        )

    def token_price(self, token_address: str) -> dict:
        """Price + 24h change: GET /onchain/simple/networks/solana/token_price/{address}."""
        return self._get(
            f"/onchain/simple/networks/{NETWORK}/token_price/{token_address}",
            params={"include_24hr_price_change": "true"},
        )
