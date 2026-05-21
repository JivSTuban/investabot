import pytest
import httpx
import respx
from ai.perplexity_client import PerplexityClient, SentimentResult

@pytest.fixture
def client():
    return PerplexityClient(api_key="test-key")

@respx.mock
async def test_positive_sentiment_does_not_suppress(client):
    respx.post("https://api.perplexity.ai/chat/completions").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content":
                "SENTIMENT: positive\nSUMMARY: Strong iPhone demand, no near-term earnings risk for AAPL."
            }}]
        })
    )
    result = await client.query_sentiment("AAPL")
    assert isinstance(result, SentimentResult)
    assert result.sentiment == "positive"
    assert result.suppress is False
    assert len(result.summary) > 5

@respx.mock
async def test_negative_sentiment_sets_suppress_true(client):
    respx.post("https://api.perplexity.ai/chat/completions").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content":
                "SENTIMENT: negative\nSUMMARY: Ongoing SEC investigation and revenue miss."
            }}]
        })
    )
    result = await client.query_sentiment("COIN")
    assert result.sentiment == "negative"
    assert result.suppress is True

@respx.mock
async def test_neutral_sentiment_does_not_suppress(client):
    respx.post("https://api.perplexity.ai/chat/completions").mock(
        return_value=httpx.Response(200, json={
            "choices": [{"message": {"content":
                "SENTIMENT: neutral\nSUMMARY: No major news for this ticker."
            }}]
        })
    )
    result = await client.query_sentiment("INTC")
    assert result.sentiment == "neutral"
    assert result.suppress is False
