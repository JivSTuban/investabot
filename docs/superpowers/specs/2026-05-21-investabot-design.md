# InvestaBot — Design Spec
**Date:** 2026-05-21
**Status:** Approved

---

## Overview

A personal Discord bot that delivers stock, crypto, and options buy signals using a combination of technical analysis and AI-powered news sentiment. Signals fire on a schedule and on-demand. A built-in SQLite knowledge base tracks signal outcomes over time, giving the bot a measurable track record.

---

## Goals

- Notify best time to buy across US stocks, crypto, and options
- Recommend what to buy (watchlist + top movers)
- Advise how long to hold (swing: days–weeks, long-term: months–years)
- Personal use only (single Discord server, single user)

---

## Architecture

Single Python async process — modular monolith. Clean module boundaries, one deployment unit.

```
investabot/
├── bot/          # Discord bot, slash commands, message formatting
├── data/         # Polygon.io client (stocks + options), CoinGecko (crypto)
├── signals/      # Technical analysis engine (RSI, MACD, EMA, volume)
├── ai/           # Perplexity API client — news sentiment, macro context
├── storage/      # SQLite knowledge base — signals, outcomes, watchlist
├── scheduler/    # APScheduler jobs — pre-market scan, post-market summary
└── main.py       # Entry point, wires everything together
```

### Key Libraries
- `discord.py` — async Discord bot framework
- `apscheduler` — scheduled scan jobs
- `polygon-api-client` — Polygon.io Python SDK
- `httpx` — async HTTP for Perplexity and CoinGecko
- `pandas` / `ta` — OHLCV data manipulation and technical indicators
- `sqlite3` (stdlib) — knowledge base persistence

---

## Data Sources

| Asset Class | Source | Notes |
|---|---|---|
| US Stocks (OHLCV) | Polygon.io | Real-time + historical, paid tier |
| Options chain | Polygon.io | Unusual activity detection |
| Crypto | CoinGecko | Free, no API key, rate-limited |
| News / Sentiment | Perplexity API | On-demand query per ticker |

---

## Signal Logic

### Technical Indicators

**Swing Buy Signal** (hold 5–15 days):
- RSI (14) < 35 — oversold
- MACD bullish crossover (signal line cross)
- Volume ≥ 1.5× 20-day average

**Long-Term Buy Signal** (hold 3–12 months):
- Price > 200-day EMA — in uptrend
- RSI (14) between 40–60 — not overextended
- 52-week price trend positive

**Options Signal:**
- Polygon unusual options activity — large call sweeps above ask price

**Crypto:**
- Same RSI/MACD logic applied to 4-hour candles via CoinGecko

### Confidence Score
Each signal receives a score (0–100) based on how many indicators align. Only signals scoring ≥ 60 are posted to Discord. Score is shown in each alert.

### Price Target Calculation
Swing trade targets are calculated as `entry_price + (1.5 × ATR_14)` where ATR_14 is the 14-period Average True Range. The multiplier (1.5) is configurable via `.env`. Long-term targets are not generated (hold duration drives the decision, not a fixed price target).

### Perplexity Sentiment Overlay
After any technical signal fires, the bot queries Perplexity:
> "What is the current news sentiment for [ticker]? Any upcoming earnings, FDA dates, or macro risks?"

The response is summarized (2–3 sentences) and appended to the alert. Strongly negative news can suppress a signal below the posting threshold or flag it with a warning.

---

## Knowledge Base (SQLite)

Three tables track signal performance over time:

```sql
signals  (id, ticker, type, confidence, price_at_signal, timestamp)
outcomes (signal_id, price_7d, price_30d, pct_change_7d, pct_change_30d, hit_target)
watchlist (ticker, added_date, notes)
```

A background job checks back 7 and 30 days after each signal to record actual price movement. The `/accuracy` command surfaces hit rates by signal type (swing vs long-term, stocks vs crypto).

---

## Discord Commands

| Command | Description |
|---|---|
| `/analyze <ticker>` | Full on-demand technical + sentiment report |
| `/watchlist add <ticker>` | Add ticker to watchlist |
| `/watchlist remove <ticker>` | Remove ticker from watchlist |
| `/watchlist show` | List all watched tickers |
| `/signals` | Show signals fired in the last 24 hours |
| `/accuracy` | Knowledge base hit rate by signal type |
| `/hold <ticker>` | Recommended hold duration for current signal |

---

## Scheduled Jobs

| Job | Time (US Eastern) | Description |
|---|---|---|
| Pre-market scan | 6:30 AM weekdays | Scan watchlist + top Polygon movers |
| Post-market summary | 4:30 PM weekdays | Daily P&L on active signals, new setups |
| Crypto scan | Every 4 hours, 24/7 | RSI/MACD on 4h candles |
| Outcome logger | Daily, midnight | Check 7d/30d prices for past signals |

---

## Alert Format

```
🟢 BUY SIGNAL — $AAPL (Swing)
Confidence: 78/100
Price: $182.45 | RSI: 32 | MACD: Bullish crossover
Volume: 2.1x average
📰 Sentiment: Positive — strong iPhone demand reports, no near-term earnings risk
⏱ Suggested hold: 5–15 days | Target: +8% (1.5× ATR-based)
```

---

## Configuration

All secrets and settings stored in `.env`:

```
DISCORD_TOKEN=
DISCORD_CHANNEL_ID=
POLYGON_API_KEY=
PERPLEXITY_API_KEY=
SIGNAL_CONFIDENCE_THRESHOLD=60
```

---

## Deployment

Single Python process. Runs on:
- Local Mac (launchd or `nohup`)
- VPS: Railway, Fly.io, or any $5/mo Linux box

No Docker required for initial deployment. Python 3.11+.

---

## Out of Scope (v1)

- Automated order execution (no brokerage integration)
- Multi-user support
- Web dashboard
- Backtesting engine (knowledge base outcome tracking is a lightweight proxy)
- Options Greeks analysis
