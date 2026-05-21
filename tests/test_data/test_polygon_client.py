# tests/test_data/test_polygon_client.py
import pytest
import httpx
import respx
import pandas as pd
from data.polygon_client import PolygonClient

POLY_BASE = "https://api.polygon.io"

@pytest.fixture
def client():
    return PolygonClient(api_key="test-key")

@respx.mock
async def test_get_ohlcv_returns_dataframe(client):
    respx.get(f"{POLY_BASE}/v2/aggs/ticker/AAPL/range/1/day/2026-01-01/2026-05-21").mock(
        return_value=httpx.Response(200, json={
            "results": [
                {"o": 180.0, "h": 185.0, "l": 179.0, "c": 182.0, "v": 1_500_000, "t": 1704067200000},
                {"o": 182.0, "h": 186.0, "l": 181.0, "c": 184.0, "v": 2_000_000, "t": 1704153600000},
            ]
        })
    )
    df = await client.get_ohlcv("AAPL", "2026-01-01", "2026-05-21")
    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert len(df) == 2
    assert df["close"].iloc[0] == 182.0

@respx.mock
async def test_get_unusual_options_filters_calls_with_high_volume_ratio(client):
    respx.get(f"{POLY_BASE}/v3/snapshot/options/AAPL").mock(
        return_value=httpx.Response(200, json={
            "results": [
                {
                    "details": {"contract_type": "call", "strike_price": 190.0, "expiration_date": "2026-06-20"},
                    "day": {"volume": 5000, "open_interest": 1000, "last": 2.50, "ask": 2.30},
                },
                {
                    "details": {"contract_type": "put", "strike_price": 175.0, "expiration_date": "2026-06-20"},
                    "day": {"volume": 8000, "open_interest": 500, "last": 1.10, "ask": 1.20},
                },
            ]
        })
    )
    options = await client.get_unusual_options("AAPL")
    assert len(options) == 1
    assert options[0]["contract_type"] == "call"
    assert options[0]["volume"] == 5000

@respx.mock
async def test_get_ohlcv_returns_empty_df_on_no_results(client):
    respx.get(f"{POLY_BASE}/v2/aggs/ticker/XYZ/range/1/day/2026-01-01/2026-05-21").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    df = await client.get_ohlcv("XYZ", "2026-01-01", "2026-05-21")
    assert df.empty

@respx.mock
async def test_get_top_movers_returns_ticker_list(client):
    respx.get(f"{POLY_BASE}/v2/snapshot/locale/us/markets/stocks/gainers").mock(
        return_value=httpx.Response(200, json={"tickers": [{"ticker": "AAPL"}, {"ticker": "TSLA"}]})
    )
    respx.get(f"{POLY_BASE}/v2/snapshot/locale/us/markets/stocks/losers").mock(
        return_value=httpx.Response(200, json={"tickers": [{"ticker": "NVDA"}]})
    )
    result = await client.get_top_movers(limit=5)
    assert "AAPL" in result
    assert "TSLA" in result
    assert "NVDA" in result

@respx.mock
async def test_get_top_movers_deduplicates(client):
    respx.get(f"{POLY_BASE}/v2/snapshot/locale/us/markets/stocks/gainers").mock(
        return_value=httpx.Response(200, json={"tickers": [{"ticker": "AAPL"}]})
    )
    respx.get(f"{POLY_BASE}/v2/snapshot/locale/us/markets/stocks/losers").mock(
        return_value=httpx.Response(200, json={"tickers": [{"ticker": "AAPL"}]})
    )
    result = await client.get_top_movers(limit=5)
    assert result.count("AAPL") == 1
