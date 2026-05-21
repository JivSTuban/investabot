# tests/test_data/test_coingecko_client.py
import pytest
import httpx
import respx
import pandas as pd
from data.coingecko_client import CoinGeckoClient

CG_BASE = "https://api.coingecko.com"

@pytest.fixture
def client():
    return CoinGeckoClient()

def test_resolve_id_known_tickers(client):
    assert client.resolve_id("BTC") == "bitcoin"
    assert client.resolve_id("ETH") == "ethereum"
    assert client.resolve_id("SOL") == "solana"

def test_resolve_id_unknown_returns_none(client):
    assert client.resolve_id("UNKNOWN") is None

@respx.mock
async def test_get_crypto_ohlcv_returns_dataframe(client):
    respx.get(f"{CG_BASE}/api/v3/coins/bitcoin/ohlc").mock(
        return_value=httpx.Response(200, json=[
            [1704067200000, 42000.0, 43000.0, 41500.0, 42500.0],
            [1704081600000, 42500.0, 44000.0, 42000.0, 43800.0],
        ])
    )
    df = await client.get_crypto_ohlcv("BTC")
    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert len(df) == 2
    assert df["close"].iloc[1] == 43800.0

@pytest.mark.asyncio
async def test_get_crypto_ohlcv_raises_on_unknown_ticker(client):
    with pytest.raises(ValueError, match="Unknown crypto ticker"):
        await client.get_crypto_ohlcv("FAKECOIN")
