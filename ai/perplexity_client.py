import httpx
from dataclasses import dataclass

PROMPT = (
    "Analyze current news sentiment for the stock ticker {ticker}. "
    "Reply in exactly this format:\n"
    "SENTIMENT: positive|neutral|negative\n"
    "SUMMARY: 2-3 sentences covering catalysts, earnings dates, or macro risks.\n"
    "Be factual and concise."
)

@dataclass
class SentimentResult:
    ticker: str
    sentiment: str   # "positive" | "neutral" | "negative"
    summary: str
    suppress: bool   # True when negative sentiment should block the signal

class PerplexityClient:
    def __init__(self, api_key: str):
        self._http = httpx.AsyncClient(
            base_url="https://api.perplexity.ai",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            timeout=30,
        )

    async def query_sentiment(self, ticker: str) -> SentimentResult:
        payload = {
            "model": "sonar",
            "messages": [{"role": "user", "content": PROMPT.format(ticker=ticker)}],
        }
        r = await self._http.post("/chat/completions", json=payload)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        return self._parse(ticker, content)

    def _parse(self, ticker: str, content: str) -> SentimentResult:
        sentiment = "neutral"
        summary = content
        for line in content.splitlines():
            if line.startswith("SENTIMENT:"):
                val = line.split(":", 1)[1].strip().lower()
                if val in ("positive", "negative", "neutral"):
                    sentiment = val
            elif line.startswith("SUMMARY:"):
                summary = line.split(":", 1)[1].strip()
        return SentimentResult(
            ticker=ticker,
            sentiment=sentiment,
            summary=summary,
            suppress=(sentiment == "negative"),
        )

    async def close(self) -> None:
        await self._http.aclose()
