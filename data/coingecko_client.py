from typing import Optional
import httpx
import pandas as pd

BASE_URL = "https://api.coingecko.com"

TICKER_TO_ID: dict = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "BNB": "binancecoin",
    "XRP": "ripple",
    "ADA": "cardano",
    "DOGE": "dogecoin",
    "AVAX": "avalanche-2",
    "MATIC": "matic-network",
    "DOT": "polkadot",
}


class CoinGeckoClient:
    def __init__(self):
        self._http = httpx.AsyncClient(base_url=BASE_URL, timeout=30)

    def resolve_id(self, ticker: str) -> Optional[str]:
        return TICKER_TO_ID.get(ticker.upper())

    async def get_crypto_ohlcv(self, ticker: str, days: int = 30) -> pd.DataFrame:
        coin_id = self.resolve_id(ticker)
        if coin_id is None:
            raise ValueError(f"Unknown crypto ticker: {ticker}")
        r = await self._http.get(
            f"/api/v3/coins/{coin_id}/ohlc",
            params={"vs_currency": "usd", "days": days},
        )
        r.raise_for_status()
        data = r.json()
        df = pd.DataFrame(data, columns=["timestamp", "open", "high", "low", "close"])
        df["volume"] = 0.0
        return df[["open", "high", "low", "close", "volume"]]

    async def close(self) -> None:
        await self._http.aclose()
