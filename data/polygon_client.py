import httpx
import pandas as pd

BASE_URL = "https://api.polygon.io"

class PolygonClient:
    def __init__(self, api_key: str):
        self._http = httpx.AsyncClient(
            base_url=BASE_URL,
            params={"apiKey": api_key},
            timeout=30,
        )

    async def get_ohlcv(self, ticker: str, from_date: str, to_date: str,
                         timespan: str = "day", multiplier: int = 1) -> pd.DataFrame:
        url = f"/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{from_date}/{to_date}"
        r = await self._http.get(url, params={"adjusted": "true", "sort": "asc", "limit": 5000})
        r.raise_for_status()
        results = r.json().get("results", [])
        if not results:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        return pd.DataFrame([
            {"open": row["o"], "high": row["h"], "low": row["l"],
             "close": row["c"], "volume": row["v"]}
            for row in results
        ])

    async def get_unusual_options(self, ticker: str, min_volume: int = 500) -> list[dict]:
        r = await self._http.get(
            f"/v3/snapshot/options/{ticker}",
            params={"limit": 50, "sort": "day.volume", "order": "desc"},
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        out = []
        for row in results:
            if row["details"]["contract_type"] != "call":
                continue
            vol = row["day"]["volume"]
            oi = row["day"].get("open_interest", 1) or 1
            if vol < min_volume or vol / oi < 2:
                continue
            out.append({
                "contract_type": row["details"]["contract_type"],
                "strike_price": row["details"]["strike_price"],
                "expiration_date": row["details"]["expiration_date"],
                "volume": vol,
                "open_interest": oi,
                "last": row["day"]["last"],
                "ask": row["day"]["ask"],
            })
        return out

    async def get_top_movers(self, limit: int = 20) -> list[str]:
        """Return deduplicated tickers from today's top gainers and losers."""
        g = await self._http.get(
            "/v2/snapshot/locale/us/markets/stocks/gainers",
            params={"limit": limit},
        )
        g.raise_for_status()
        lo = await self._http.get(
            "/v2/snapshot/locale/us/markets/stocks/losers",
            params={"limit": limit},
        )
        lo.raise_for_status()
        seen: set[str] = set()
        result: list[str] = []
        for t in g.json().get("tickers", [])[:limit] + lo.json().get("tickers", [])[:limit]:
            ticker = t["ticker"]
            if ticker not in seen:
                seen.add(ticker)
                result.append(ticker)
        return result

    async def close(self) -> None:
        await self._http.aclose()
