# InvestaBot

Personal Discord bot for US stock, crypto, and options buy signals using technical analysis + Perplexity AI news sentiment.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# fill in .env with your keys
python main.py
```

**Required `.env` keys:**

| Key | Source |
|---|---|
| `DISCORD_TOKEN` | Discord Developer Portal |
| `DISCORD_CHANNEL_ID` | Right-click channel → Copy ID (enable Developer Mode) |
| `POLYGON_API_KEY` | polygon.io |
| `PERPLEXITY_API_KEY` | perplexity.ai/settings/api |

## Commands

| Command | Description |
|---|---|
| `/analyze AAPL` | Full technical + sentiment report |
| `/watchlist add AAPL` | Add to watchlist |
| `/watchlist remove AAPL` | Remove from watchlist |
| `/watchlist show` | List all watched tickers |
| `/signals` | Signals fired in last 24h |
| `/accuracy` | Hit rate by signal type |
| `/hold AAPL` | Recommended hold duration |

## Scheduled Alerts

- **6:30 AM ET (weekdays)** — pre-market watchlist scan
- **Every 4 hours** — crypto scan (BTC, ETH, SOL)
- **Midnight daily** — outcome logging for past signals

## Signal Logic

- **Swing:** RSI < 35 + MACD bullish crossover + volume ≥ 1.5× avg = max 100 pts
- **Long-term:** Price > 200-day EMA + RSI 40–60 = max 100 pts
- Signals below `SIGNAL_CONFIDENCE_THRESHOLD` (default 60) are not posted
- Perplexity negative sentiment suppresses any signal
- Swing price target = entry + 1.5 × ATR-14 (configurable via `ATR_TARGET_MULTIPLIER`)
