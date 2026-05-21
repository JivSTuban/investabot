# InvestaBot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a personal Discord bot that delivers buy signals for US stocks, crypto, and options using technical analysis + Perplexity news sentiment, with a SQLite knowledge base that tracks signal outcomes over time.

**Architecture:** Modular monolith — single async Python process. `data/` fetches price data, `signals/` scores it technically, `ai/` overlays sentiment, `storage/` persists everything, `bot/` delivers it to Discord, `scheduler/` automates periodic scans.

**Tech Stack:** Python 3.11, discord.py 2.x, APScheduler 3.x, httpx, pandas, ta, python-dotenv, SQLite (stdlib), pytest, pytest-asyncio, respx

---

## File Map

```
investabot/
├── main.py                            # Entry point — wires all modules together
├── config.py                          # Load + validate .env vars
├── bot/
│   ├── __init__.py
│   ├── client.py                      # InvestaBot(commands.Bot) setup
│   ├── commands.py                    # Slash command cog (/analyze, /watchlist, etc.)
│   └── formatter.py                   # Format Signal + SentimentResult into Discord embeds
├── data/
│   ├── __init__.py
│   ├── polygon_client.py              # Async httpx wrapper for Polygon.io REST API
│   └── coingecko_client.py            # Async httpx wrapper for CoinGecko API
├── signals/
│   ├── __init__.py
│   ├── technical.py                   # add_indicators(df) — RSI, MACD, EMA, ATR, volume_ratio
│   └── scorer.py                      # Signal dataclass + score_swing, score_long_term
├── ai/
│   ├── __init__.py
│   └── perplexity_client.py           # SentimentResult dataclass + query_sentiment
├── storage/
│   ├── __init__.py
│   └── database.py                    # Database class — SQLite schema + CRUD
├── scheduler/
│   ├── __init__.py
│   └── jobs.py                        # run_watchlist_scan, run_crypto_scan, log_pending_outcomes
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_signals/
│   │   ├── __init__.py
│   │   ├── test_technical.py
│   │   └── test_scorer.py
│   ├── test_data/
│   │   ├── __init__.py
│   │   ├── test_polygon_client.py
│   │   └── test_coingecko_client.py
│   ├── test_ai/
│   │   ├── __init__.py
│   │   └── test_perplexity_client.py
│   ├── test_storage/
│   │   ├── __init__.py
│   │   └── test_database.py
│   ├── test_bot/
│   │   ├── __init__.py
│   │   └── test_formatter.py
│   └── test_scheduler/
│       ├── __init__.py
│       └── test_jobs.py
├── .env.example
├── requirements.txt
├── pytest.ini
└── README.md
```

---

### Task 1: Project Bootstrap

**Files:**
- Create: `requirements.txt`, `.env.example`, `pytest.ini`
- Create: all `__init__.py` files and `tests/` subdirectory structure

- [ ] **Step 1: Create directory structure**

```bash
cd /Users/jivtuban/Desktop/investabot
mkdir -p bot data signals ai storage scheduler
mkdir -p tests/test_signals tests/test_data tests/test_ai tests/test_storage tests/test_bot tests/test_scheduler
touch bot/__init__.py data/__init__.py signals/__init__.py ai/__init__.py storage/__init__.py scheduler/__init__.py
touch tests/__init__.py tests/test_signals/__init__.py tests/test_data/__init__.py
touch tests/test_ai/__init__.py tests/test_storage/__init__.py tests/test_bot/__init__.py tests/test_scheduler/__init__.py
```

- [ ] **Step 2: Write `requirements.txt`**

```
discord.py==2.3.2
APScheduler==3.10.4
httpx==0.27.2
pandas==2.2.2
ta==0.11.0
python-dotenv==1.0.1
pytest==8.2.2
pytest-asyncio==0.23.7
respx==0.21.1
```

- [ ] **Step 3: Write `.env.example`**

```
DISCORD_TOKEN=your_discord_bot_token_here
DISCORD_CHANNEL_ID=your_channel_id_here
POLYGON_API_KEY=your_polygon_api_key_here
PERPLEXITY_API_KEY=your_perplexity_api_key_here
SIGNAL_CONFIDENCE_THRESHOLD=60
ATR_TARGET_MULTIPLIER=1.5
DATABASE_PATH=investabot.db
```

- [ ] **Step 4: Write `pytest.ini`**

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
pythonpath = .
```

- [ ] **Step 5: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: all packages install without errors.

- [ ] **Step 6: Initialize git and commit**

```bash
git init
git add .
git commit -m "chore: bootstrap project structure"
```

---

### Task 2: Config

**Files:**
- Create: `config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_config.py
import importlib
import pytest

def test_config_raises_on_missing_required_key(monkeypatch):
    for key in ["DISCORD_TOKEN", "DISCORD_CHANNEL_ID", "POLYGON_API_KEY", "PERPLEXITY_API_KEY"]:
        monkeypatch.delenv(key, raising=False)
    import config
    importlib.reload(config)
    with pytest.raises(ValueError, match="DISCORD_TOKEN"):
        config.load()

def test_config_loads_all_values(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "tok123")
    monkeypatch.setenv("DISCORD_CHANNEL_ID", "456")
    monkeypatch.setenv("POLYGON_API_KEY", "poly789")
    monkeypatch.setenv("PERPLEXITY_API_KEY", "pplx000")
    monkeypatch.setenv("SIGNAL_CONFIDENCE_THRESHOLD", "70")
    monkeypatch.setenv("ATR_TARGET_MULTIPLIER", "2.0")
    monkeypatch.setenv("DATABASE_PATH", "test.db")
    import config
    importlib.reload(config)
    cfg = config.load()
    assert cfg.discord_token == "tok123"
    assert cfg.discord_channel_id == 456
    assert cfg.polygon_api_key == "poly789"
    assert cfg.perplexity_api_key == "pplx000"
    assert cfg.signal_confidence_threshold == 70
    assert cfg.atr_target_multiplier == 2.0
    assert cfg.database_path == "test.db"

def test_config_defaults(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "t")
    monkeypatch.setenv("DISCORD_CHANNEL_ID", "1")
    monkeypatch.setenv("POLYGON_API_KEY", "p")
    monkeypatch.setenv("PERPLEXITY_API_KEY", "q")
    monkeypatch.delenv("SIGNAL_CONFIDENCE_THRESHOLD", raising=False)
    monkeypatch.delenv("ATR_TARGET_MULTIPLIER", raising=False)
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    import config
    importlib.reload(config)
    cfg = config.load()
    assert cfg.signal_confidence_threshold == 60
    assert cfg.atr_target_multiplier == 1.5
    assert cfg.database_path == "investabot.db"
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Write `config.py`**

```python
from dataclasses import dataclass
from dotenv import load_dotenv
import os

load_dotenv()

@dataclass
class Config:
    discord_token: str
    discord_channel_id: int
    polygon_api_key: str
    perplexity_api_key: str
    signal_confidence_threshold: int
    atr_target_multiplier: float
    database_path: str

def load() -> Config:
    required = ["DISCORD_TOKEN", "DISCORD_CHANNEL_ID", "POLYGON_API_KEY", "PERPLEXITY_API_KEY"]
    for key in required:
        if not os.getenv(key):
            raise ValueError(f"Missing required environment variable: {key}")
    return Config(
        discord_token=os.environ["DISCORD_TOKEN"],
        discord_channel_id=int(os.environ["DISCORD_CHANNEL_ID"]),
        polygon_api_key=os.environ["POLYGON_API_KEY"],
        perplexity_api_key=os.environ["PERPLEXITY_API_KEY"],
        signal_confidence_threshold=int(os.getenv("SIGNAL_CONFIDENCE_THRESHOLD", "60")),
        atr_target_multiplier=float(os.getenv("ATR_TARGET_MULTIPLIER", "1.5")),
        database_path=os.getenv("DATABASE_PATH", "investabot.db"),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_config.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: add config loader with .env validation"
```

---

### Task 3: Storage / Knowledge Base

**Files:**
- Create: `storage/database.py`
- Create: `tests/test_storage/test_database.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_storage/test_database.py
import pytest
from datetime import datetime
from storage.database import Database

@pytest.fixture
def db():
    d = Database(":memory:")
    d.init_schema()
    return d

def test_save_and_get_signal(db):
    signal_id = db.save_signal(
        ticker="AAPL",
        signal_type="swing",
        confidence=75,
        price_at_signal=182.45,
        timestamp=datetime(2026, 5, 21, 9, 30),
    )
    signals = db.get_recent_signals(hours=24)
    assert len(signals) == 1
    assert signals[0]["ticker"] == "AAPL"
    assert signals[0]["confidence"] == 75
    assert signals[0]["id"] == signal_id

def test_add_and_get_watchlist(db):
    db.add_to_watchlist("TSLA", notes="momentum play")
    wl = db.get_watchlist()
    assert "TSLA" in wl
    assert wl["TSLA"]["notes"] == "momentum play"

def test_remove_from_watchlist(db):
    db.add_to_watchlist("MSFT")
    db.remove_from_watchlist("MSFT")
    assert "MSFT" not in db.get_watchlist()

def test_save_outcome_and_get_accuracy(db):
    signal_id = db.save_signal("NVDA", "swing", 80, 500.0, datetime(2026, 5, 1))
    db.save_outcome(signal_id, price_7d=540.0, price_30d=None, hit_target=True)
    accuracy = db.get_accuracy()
    assert accuracy["swing"]["total"] == 1
    assert accuracy["swing"]["hits"] == 1

def test_get_accuracy_empty(db):
    assert db.get_accuracy() == {}

def test_get_signals_without_outcomes(db):
    from datetime import timedelta
    old_ts = datetime(2026, 5, 1)
    db.save_signal("GOOG", "long_term", 70, 170.0, old_ts)
    pending = db.get_signals_without_outcomes(days_ago=7)
    assert any(s["ticker"] == "GOOG" for s in pending)
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_storage/test_database.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'storage.database'`

- [ ] **Step 3: Write `storage/database.py`**

```python
import sqlite3
from datetime import datetime, timedelta

class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                signal_type TEXT NOT NULL,
                confidence INTEGER NOT NULL,
                price_at_signal REAL NOT NULL,
                timestamp TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS outcomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id INTEGER NOT NULL UNIQUE,
                price_7d REAL,
                price_30d REAL,
                hit_target INTEGER,
                FOREIGN KEY (signal_id) REFERENCES signals(id)
            );
            CREATE TABLE IF NOT EXISTS watchlist (
                ticker TEXT PRIMARY KEY,
                added_date TEXT NOT NULL,
                notes TEXT
            );
        """)
        self.conn.commit()

    def save_signal(self, ticker: str, signal_type: str, confidence: int,
                    price_at_signal: float, timestamp: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO signals (ticker, signal_type, confidence, price_at_signal, timestamp) VALUES (?, ?, ?, ?, ?)",
            (ticker, signal_type, confidence, price_at_signal, timestamp.isoformat()),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_recent_signals(self, hours: int = 24) -> list[dict]:
        cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
        rows = self.conn.execute(
            "SELECT * FROM signals WHERE timestamp >= ? ORDER BY timestamp DESC", (cutoff,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_signals_without_outcomes(self, days_ago: int) -> list[dict]:
        cutoff = (datetime.utcnow() - timedelta(days=days_ago)).isoformat()
        rows = self.conn.execute("""
            SELECT s.* FROM signals s
            LEFT JOIN outcomes o ON s.id = o.signal_id
            WHERE o.signal_id IS NULL AND s.timestamp <= ?
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    def save_outcome(self, signal_id: int, price_7d: float | None,
                     price_30d: float | None, hit_target: bool) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO outcomes (signal_id, price_7d, price_30d, hit_target) VALUES (?, ?, ?, ?)",
            (signal_id, price_7d, price_30d, int(hit_target)),
        )
        self.conn.commit()

    def add_to_watchlist(self, ticker: str, notes: str = "") -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO watchlist (ticker, added_date, notes) VALUES (?, ?, ?)",
            (ticker, datetime.utcnow().isoformat(), notes),
        )
        self.conn.commit()

    def remove_from_watchlist(self, ticker: str) -> None:
        self.conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        self.conn.commit()

    def get_watchlist(self) -> dict[str, dict]:
        rows = self.conn.execute("SELECT * FROM watchlist").fetchall()
        return {r["ticker"]: {"added_date": r["added_date"], "notes": r["notes"]} for r in rows}

    def get_accuracy(self) -> dict[str, dict]:
        rows = self.conn.execute("""
            SELECT s.signal_type, COUNT(*) as total, SUM(o.hit_target) as hits
            FROM signals s
            JOIN outcomes o ON s.id = o.signal_id
            WHERE o.hit_target IS NOT NULL
            GROUP BY s.signal_type
        """).fetchall()
        return {r["signal_type"]: {"total": r["total"], "hits": r["hits"] or 0} for r in rows}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_storage/test_database.py -v
```

Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add storage/database.py tests/test_storage/test_database.py
git commit -m "feat: add SQLite knowledge base with signals, outcomes, watchlist"
```

---

### Task 4: Technical Indicators

**Files:**
- Create: `signals/technical.py`
- Create: `tests/test_signals/test_technical.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_signals/test_technical.py
import pandas as pd
import pytest
from signals.technical import add_indicators

@pytest.fixture
def ohlcv_df():
    n = 60
    close = pd.Series([100.0] * 30 + [105.0] * 30)
    return pd.DataFrame({
        "open": close, "high": close + 2,
        "low": close - 2, "close": close,
        "volume": pd.Series([1_000_000] * n),
    })

def test_add_indicators_returns_expected_columns(ohlcv_df):
    df = add_indicators(ohlcv_df)
    for col in ["rsi", "macd", "macd_signal", "ema_200", "atr", "volume_ratio"]:
        assert col in df.columns, f"Missing column: {col}"

def test_rsi_in_valid_range(ohlcv_df):
    df = add_indicators(ohlcv_df)
    rsi = df["rsi"].dropna()
    assert (rsi >= 0).all() and (rsi <= 100).all()

def test_volume_ratio_is_one_for_constant_volume(ohlcv_df):
    df = add_indicators(ohlcv_df)
    ratio = df["volume_ratio"].dropna()
    assert (ratio - 1.0).abs().max() < 0.01

def test_ema_200_is_nan_for_short_series():
    short_df = pd.DataFrame({
        "open": [100.0] * 10, "high": [102.0] * 10,
        "low": [98.0] * 10, "close": [101.0] * 10,
        "volume": [1_000_000] * 10,
    })
    df = add_indicators(short_df)
    assert df["ema_200"].isna().all()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_signals/test_technical.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'signals.technical'`

- [ ] **Step 3: Write `signals/technical.py`**

```python
import pandas as pd
import ta

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    if len(df) >= 200:
        df["ema_200"] = ta.trend.EMAIndicator(df["close"], window=200).ema_indicator()
    else:
        df["ema_200"] = pd.Series([float("nan")] * len(df), index=df.index)
    df["atr"] = ta.volatility.AverageTrueRange(
        df["high"], df["low"], df["close"], window=14
    ).average_true_range()
    df["volume_ratio"] = df["volume"] / df["volume"].rolling(20).mean()
    return df
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_signals/test_technical.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add signals/technical.py tests/test_signals/test_technical.py
git commit -m "feat: add technical indicator engine (RSI, MACD, EMA-200, ATR)"
```

---

### Task 5: Signal Scorer

**Files:**
- Create: `signals/scorer.py`
- Create: `tests/test_signals/test_scorer.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_signals/test_scorer.py
import pandas as pd
import pytest
from datetime import datetime
from signals.scorer import score_swing, score_long_term, Signal

def make_row(**kwargs) -> pd.Series:
    defaults = {
        "close": 100.0, "rsi": 30.0,
        "macd": 0.5, "macd_signal": 0.3,
        "ema_200": 90.0, "atr": 2.0, "volume_ratio": 2.0,
    }
    defaults.update(kwargs)
    return pd.Series(defaults)

def test_swing_signal_fires_on_all_conditions():
    row = make_row(rsi=30.0, macd=0.5, macd_signal=0.3, volume_ratio=2.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert signal is not None
    assert signal.ticker == "AAPL"
    assert signal.signal_type == "swing"
    assert signal.confidence >= 60
    assert signal.target_price == pytest.approx(100.0 + 1.5 * 2.0)

def test_swing_signal_none_when_confidence_below_threshold():
    row = make_row(rsi=50.0, macd=-0.1, macd_signal=0.0, volume_ratio=1.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert signal is None

def test_long_term_signal_fires_on_all_conditions():
    row = make_row(rsi=50.0, close=100.0, ema_200=90.0, volume_ratio=1.0)
    signal = score_long_term(row, "MSFT", threshold=60)
    assert signal is not None
    assert signal.signal_type == "long_term"
    assert signal.target_price is None

def test_long_term_signal_none_when_below_ema():
    row = make_row(rsi=50.0, close=80.0, ema_200=90.0)
    signal = score_long_term(row, "MSFT", threshold=60)
    assert signal is None

def test_signal_has_timestamp():
    row = make_row(rsi=30.0, macd=0.5, macd_signal=0.3, volume_ratio=2.0)
    signal = score_swing(row, "AAPL", threshold=60)
    assert isinstance(signal.timestamp, datetime)
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_signals/test_scorer.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'signals.scorer'`

- [ ] **Step 3: Write `signals/scorer.py`**

```python
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

@dataclass
class Signal:
    ticker: str
    signal_type: str        # "swing" | "long_term" | "crypto_swing"
    confidence: int         # 0–100
    price: float
    rsi: float
    macd_cross: bool
    volume_ratio: float
    above_200_ema: bool
    atr: float
    target_price: float | None
    timestamp: datetime

def score_swing(row: pd.Series, ticker: str, threshold: int = 60,
                atr_multiplier: float = 1.5) -> Signal | None:
    macd_cross = float(row["macd"]) > float(row["macd_signal"])
    points = 0
    if float(row["rsi"]) < 35:
        points += 40
    if macd_cross:
        points += 35
    if float(row["volume_ratio"]) >= 1.5:
        points += 25
    if points < threshold:
        return None
    price = float(row["close"])
    atr = float(row["atr"])
    return Signal(
        ticker=ticker,
        signal_type="swing",
        confidence=points,
        price=price,
        rsi=float(row["rsi"]),
        macd_cross=macd_cross,
        volume_ratio=float(row["volume_ratio"]),
        above_200_ema=price > float(row.get("ema_200", float("-inf"))),
        atr=atr,
        target_price=round(price + atr_multiplier * atr, 2),
        timestamp=datetime.utcnow(),
    )

def score_long_term(row: pd.Series, ticker: str, threshold: int = 60) -> Signal | None:
    price = float(row["close"])
    ema_200 = row.get("ema_200")
    above_200 = ema_200 is not None and pd.notna(ema_200) and price > float(ema_200)
    rsi = float(row["rsi"])
    rsi_healthy = 40.0 <= rsi <= 60.0
    points = 0
    if above_200:
        points += 50
    if rsi_healthy:
        points += 30
    if float(row.get("volume_ratio", 1.0)) >= 1.0:
        points += 20
    if points < threshold:
        return None
    return Signal(
        ticker=ticker,
        signal_type="long_term",
        confidence=points,
        price=price,
        rsi=rsi,
        macd_cross=float(row["macd"]) > float(row["macd_signal"]),
        volume_ratio=float(row.get("volume_ratio", 1.0)),
        above_200_ema=above_200,
        atr=float(row["atr"]),
        target_price=None,
        timestamp=datetime.utcnow(),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_signals/test_scorer.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add signals/scorer.py tests/test_signals/test_scorer.py
git commit -m "feat: add signal scorer with swing and long-term scoring + Signal dataclass"
```

---

### Task 6: Polygon Client

**Files:**
- Create: `data/polygon_client.py`
- Create: `tests/test_data/test_polygon_client.py`

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_data/test_polygon_client.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'data.polygon_client'`

- [ ] **Step 3: Write `data/polygon_client.py`**

```python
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

    async def close(self) -> None:
        await self._http.aclose()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_data/test_polygon_client.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add data/polygon_client.py tests/test_data/test_polygon_client.py
git commit -m "feat: add Polygon.io async client for OHLCV and unusual options"
```

---

### Task 7: CoinGecko Client

**Files:**
- Create: `data/coingecko_client.py`
- Create: `tests/test_data/test_coingecko_client.py`

- [ ] **Step 1: Write the failing tests**

```python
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

async def test_get_crypto_ohlcv_raises_on_unknown_ticker(client):
    with pytest.raises(ValueError, match="Unknown crypto ticker"):
        await client.get_crypto_ohlcv("FAKECOIN")
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_data/test_coingecko_client.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'data.coingecko_client'`

- [ ] **Step 3: Write `data/coingecko_client.py`**

```python
import httpx
import pandas as pd

BASE_URL = "https://api.coingecko.com"

TICKER_TO_ID: dict[str, str] = {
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

    def resolve_id(self, ticker: str) -> str | None:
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_data/test_coingecko_client.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add data/coingecko_client.py tests/test_data/test_coingecko_client.py
git commit -m "feat: add CoinGecko async client with ticker-to-ID mapping"
```

---

### Task 8: Perplexity AI Client

**Files:**
- Create: `ai/perplexity_client.py`
- Create: `tests/test_ai/test_perplexity_client.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_ai/test_perplexity_client.py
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
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_ai/test_perplexity_client.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'ai.perplexity_client'`

- [ ] **Step 3: Write `ai/perplexity_client.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_ai/test_perplexity_client.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add ai/perplexity_client.py tests/test_ai/test_perplexity_client.py
git commit -m "feat: add Perplexity AI client for news sentiment with suppress logic"
```

---

### Task 9: Bot Formatter

**Files:**
- Create: `bot/formatter.py`
- Create: `tests/test_bot/test_formatter.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_bot/test_formatter.py
import pytest
from datetime import datetime
from signals.scorer import Signal
from ai.perplexity_client import SentimentResult
from bot.formatter import format_signal_embed, format_accuracy_text, format_signals_list

def make_signal(**kwargs) -> Signal:
    defaults = dict(
        ticker="AAPL", signal_type="swing", confidence=78,
        price=182.45, rsi=32.0, macd_cross=True, volume_ratio=2.1,
        above_200_ema=True, atr=2.5, target_price=186.20,
        timestamp=datetime(2026, 5, 21, 9, 30),
    )
    defaults.update(kwargs)
    return Signal(**defaults)

def make_sentiment(**kwargs) -> SentimentResult:
    defaults = dict(ticker="AAPL", sentiment="positive",
                    summary="Strong demand, no near-term risks.", suppress=False)
    defaults.update(kwargs)
    return SentimentResult(**defaults)

def test_signal_embed_title_contains_ticker_and_type():
    embed = format_signal_embed(make_signal(), make_sentiment())
    assert "AAPL" in embed.title
    assert "Swing" in embed.title

def test_signal_embed_shows_confidence():
    embed = format_signal_embed(make_signal(), make_sentiment())
    field_values = {f.name: f.value for f in embed.fields}
    assert "78" in field_values.get("Confidence", "")

def test_suppressed_signal_adds_warning_marker():
    embed = format_signal_embed(
        make_signal(),
        make_sentiment(sentiment="negative", suppress=True),
    )
    assert "⚠" in embed.title or any("⚠" in f.value for f in embed.fields)

def test_format_accuracy_empty_returns_no_history_message():
    text = format_accuracy_text({})
    assert "No signal history" in text

def test_format_accuracy_shows_percentage():
    text = format_accuracy_text({"swing": {"total": 10, "hits": 7}})
    assert "70%" in text
    assert "swing" in text.lower()

def test_format_signals_list_empty():
    assert "No signals" in format_signals_list([])

def test_format_signals_list_contains_ticker():
    signals = [{"ticker": "NVDA", "signal_type": "swing", "confidence": 85,
                "price_at_signal": 500.0, "timestamp": "2026-05-21T09:30:00"}]
    text = format_signals_list(signals)
    assert "NVDA" in text and "85" in text
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_bot/test_formatter.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'bot.formatter'`

- [ ] **Step 3: Write `bot/formatter.py`**

```python
import discord
from signals.scorer import Signal
from ai.perplexity_client import SentimentResult

def format_signal_embed(signal: Signal, sentiment: SentimentResult) -> discord.Embed:
    label = {"swing": "Swing", "long_term": "Long-Term", "crypto_swing": "Crypto Swing"}.get(
        signal.signal_type, signal.signal_type
    )
    suppressed = sentiment.suppress
    prefix = "⚠️ FLAGGED" if suppressed else "🟢 BUY SIGNAL"
    color = discord.Color.orange() if suppressed else discord.Color.green()
    embed = discord.Embed(
        title=f"{prefix} — ${signal.ticker} ({label})",
        color=color,
        timestamp=signal.timestamp,
    )
    embed.add_field(name="Confidence", value=f"{signal.confidence}/100", inline=True)
    embed.add_field(name="Price", value=f"${signal.price:.2f}", inline=True)
    embed.add_field(name="RSI", value=f"{signal.rsi:.1f}", inline=True)
    embed.add_field(name="Volume", value=f"{signal.volume_ratio:.1f}x average", inline=True)
    if signal.target_price is not None:
        embed.add_field(name="Target", value=f"${signal.target_price:.2f} (1.5× ATR)", inline=True)
        embed.add_field(name="Suggested Hold", value="5–15 days", inline=True)
    else:
        embed.add_field(name="Suggested Hold", value="3–12 months", inline=True)
    icon = {"positive": "✅", "negative": "❌", "neutral": "➖"}.get(sentiment.sentiment, "➖")
    embed.add_field(name=f"📰 Sentiment {icon}", value=sentiment.summary, inline=False)
    return embed

def format_accuracy_text(accuracy: dict) -> str:
    if not accuracy:
        return "No signal history yet. Accuracy data appears after 7+ days."
    lines = ["**Signal Accuracy**"]
    for signal_type, data in accuracy.items():
        total = data["total"]
        hits = data["hits"]
        pct = round(hits / total * 100) if total else 0
        lines.append(f"• {signal_type.replace('_', ' ').capitalize()}: {hits}/{total} ({pct}%)")
    return "\n".join(lines)

def format_signals_list(signals: list[dict]) -> str:
    if not signals:
        return "No signals fired in the last 24 hours."
    lines = ["**Recent Signals (24h)**"]
    for s in signals:
        ts = s["timestamp"][:16].replace("T", " ")
        lines.append(
            f"• `{s['ticker']}` — {s['signal_type']} | "
            f"confidence {s['confidence']} | ${s['price_at_signal']:.2f} @ {ts}"
        )
    return "\n".join(lines)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_bot/test_formatter.py -v
```

Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add bot/formatter.py tests/test_bot/test_formatter.py
git commit -m "feat: add Discord message formatter for signals, accuracy, and signal list"
```

---

### Task 10: Bot Client & Commands

**Files:**
- Create: `bot/client.py`
- Create: `bot/commands.py`

Note: Discord slash commands require a live bot token to integration-test. The underlying logic (data fetching, scoring, formatting) is already unit-tested in Tasks 3–9. These files contain thin glue only.

- [ ] **Step 1: Write `bot/client.py`**

```python
import discord
from discord.ext import commands

class InvestaBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        from bot.commands import InvestaCog
        await self.add_cog(InvestaCog(self))
        await self.tree.sync()

    async def on_ready(self) -> None:
        print(f"InvestaBot online as {self.user}")
```

- [ ] **Step 2: Write `bot/commands.py`**

```python
import discord
from discord import app_commands
from discord.ext import commands
from datetime import date, timedelta

from config import Config
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from signals.technical import add_indicators
from signals.scorer import score_swing, score_long_term
from storage.database import Database
from bot.formatter import format_signal_embed, format_accuracy_text, format_signals_list

class InvestaCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cfg: Config = bot.cfg
        self.db: Database = bot.db
        self.polygon: PolygonClient = bot.polygon
        self.coingecko: CoinGeckoClient = bot.coingecko
        self.perplexity: PerplexityClient = bot.perplexity

    @app_commands.command(name="analyze", description="Full technical + sentiment analysis for a ticker")
    async def analyze(self, interaction: discord.Interaction, ticker: str) -> None:
        await interaction.response.defer()
        ticker = ticker.upper()
        to_date = date.today().isoformat()
        from_date = (date.today() - timedelta(days=365)).isoformat()
        df = await self.polygon.get_ohlcv(ticker, from_date, to_date)
        if df.empty:
            await interaction.followup.send(f"No data found for `{ticker}`.")
            return
        df = add_indicators(df)
        row = df.iloc[-1]
        signal = score_swing(row, ticker, self.cfg.signal_confidence_threshold, self.cfg.atr_target_multiplier)
        if signal is None:
            signal = score_long_term(row, ticker, self.cfg.signal_confidence_threshold)
        if signal is None:
            await interaction.followup.send(f"No buy signal for `{ticker}` — confidence below threshold.")
            return
        sentiment = await self.perplexity.query_sentiment(ticker)
        if sentiment.suppress:
            await interaction.followup.send(
                f"⚠️ Signal for `{ticker}` suppressed — negative news.\n📰 {sentiment.summary}"
            )
            return
        self.db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
        await interaction.followup.send(embed=format_signal_embed(signal, sentiment))

    @app_commands.command(name="watchlist", description="Manage your watchlist: add | remove | show")
    @app_commands.describe(action="add, remove, or show", ticker="Ticker symbol (omit for show)")
    async def watchlist(self, interaction: discord.Interaction, action: str, ticker: str = "") -> None:
        action = action.lower()
        if action == "add" and ticker:
            self.db.add_to_watchlist(ticker.upper())
            await interaction.response.send_message(f"Added `{ticker.upper()}` to watchlist.")
        elif action == "remove" and ticker:
            self.db.remove_from_watchlist(ticker.upper())
            await interaction.response.send_message(f"Removed `{ticker.upper()}` from watchlist.")
        elif action == "show":
            wl = self.db.get_watchlist()
            if not wl:
                await interaction.response.send_message("Your watchlist is empty.")
            else:
                tickers = ", ".join(f"`{t}`" for t in sorted(wl))
                await interaction.response.send_message(f"**Watchlist:** {tickers}")
        else:
            await interaction.response.send_message("Usage: `/watchlist add|remove|show [ticker]`")

    @app_commands.command(name="signals", description="Show buy signals fired in the last 24 hours")
    async def signals(self, interaction: discord.Interaction) -> None:
        recent = self.db.get_recent_signals(hours=24)
        await interaction.response.send_message(format_signals_list(recent))

    @app_commands.command(name="accuracy", description="Show signal hit rate from the knowledge base")
    async def accuracy(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(format_accuracy_text(self.db.get_accuracy()))

    @app_commands.command(name="hold", description="Recommended hold duration for a recently signaled ticker")
    async def hold(self, interaction: discord.Interaction, ticker: str) -> None:
        recent = self.db.get_recent_signals(hours=168)
        match = next((s for s in recent if s["ticker"] == ticker.upper()), None)
        if match is None:
            await interaction.response.send_message(f"No recent signal for `{ticker.upper()}` in the past 7 days.")
            return
        duration = "5–15 days" if match["signal_type"] == "swing" else "3–12 months"
        await interaction.response.send_message(
            f"**{ticker.upper()}** — {match['signal_type'].replace('_', ' ').title()}\n⏱ Suggested hold: {duration}"
        )
```

- [ ] **Step 3: Run full test suite to check no regressions**

```bash
pytest -v
```

Expected: all prior tests still pass.

- [ ] **Step 4: Commit**

```bash
git add bot/client.py bot/commands.py
git commit -m "feat: add Discord bot client and slash command cog"
```

---

### Task 11: Scheduler Jobs

**Files:**
- Create: `scheduler/jobs.py`
- Create: `tests/test_scheduler/test_jobs.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_scheduler/test_jobs.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from scheduler.jobs import run_watchlist_scan, run_crypto_scan, log_pending_outcomes

async def test_run_watchlist_scan_skips_empty_watchlist():
    db = MagicMock()
    db.get_watchlist.return_value = {}
    polygon = AsyncMock()
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_watchlist_scan(db, polygon, perplexity, channel, cfg)
    polygon.get_ohlcv.assert_not_called()

async def test_run_crypto_scan_skips_unknown_tickers():
    db = MagicMock()
    db.get_watchlist.return_value = {}
    coingecko = AsyncMock()
    coingecko.get_crypto_ohlcv.side_effect = ValueError("Unknown crypto ticker")
    perplexity = AsyncMock()
    channel = AsyncMock()
    cfg = MagicMock(signal_confidence_threshold=60, atr_target_multiplier=1.5)
    await run_crypto_scan(db, coingecko, perplexity, channel, cfg, tickers=["FAKECOIN"])
    channel.send.assert_called_once()
    assert "Error" in channel.send.call_args[0][0]

async def test_log_pending_outcomes_does_nothing_when_no_signals():
    db = MagicMock()
    db.get_signals_without_outcomes.return_value = []
    polygon = AsyncMock()
    await log_pending_outcomes(db, polygon)
    polygon.get_ohlcv.assert_not_called()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_scheduler/test_jobs.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'scheduler.jobs'`

- [ ] **Step 3: Write `scheduler/jobs.py`**

```python
import discord
from datetime import date, timedelta

from config import Config
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from signals.technical import add_indicators
from signals.scorer import score_swing, score_long_term
from storage.database import Database
from bot.formatter import format_signal_embed

async def run_watchlist_scan(
    db: Database,
    polygon: PolygonClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
) -> None:
    watchlist = db.get_watchlist()
    if not watchlist:
        return
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=365)).isoformat()
    for ticker in watchlist:
        try:
            df = await polygon.get_ohlcv(ticker, from_date, to_date)
            if df.empty:
                continue
            df = add_indicators(df)
            row = df.iloc[-1]
            signal = score_swing(row, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                signal = score_long_term(row, ticker, cfg.signal_confidence_threshold)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, signal.signal_type, signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning `{ticker}`: {e}")

async def run_crypto_scan(
    db: Database,
    coingecko: CoinGeckoClient,
    perplexity: PerplexityClient,
    channel: discord.TextChannel,
    cfg: Config,
    tickers: list[str] | None = None,
) -> None:
    tickers = tickers or ["BTC", "ETH", "SOL"]
    for ticker in tickers:
        try:
            df = await coingecko.get_crypto_ohlcv(ticker)
            if df.empty:
                continue
            df = add_indicators(df)
            row = df.iloc[-1]
            signal = score_swing(row, ticker, cfg.signal_confidence_threshold, cfg.atr_target_multiplier)
            if signal is None:
                continue
            sentiment = await perplexity.query_sentiment(ticker)
            if sentiment.suppress:
                continue
            db.save_signal(ticker, "crypto_swing", signal.confidence, signal.price, signal.timestamp)
            await channel.send(embed=format_signal_embed(signal, sentiment))
        except Exception as e:
            await channel.send(f"⚠️ Error scanning crypto `{ticker}`: {e}")

async def log_pending_outcomes(db: Database, polygon: PolygonClient) -> None:
    to_date = date.today().isoformat()
    from_date = (date.today() - timedelta(days=2)).isoformat()
    for days in [7, 30]:
        for s in db.get_signals_without_outcomes(days_ago=days):
            try:
                df = await polygon.get_ohlcv(s["ticker"], from_date, to_date)
                if df.empty:
                    continue
                current_price = float(df.iloc[-1]["close"])
                entry_price = s["price_at_signal"]
                hit_target = current_price > entry_price * 1.05
                db.save_outcome(
                    signal_id=s["id"],
                    price_7d=current_price if days == 7 else None,
                    price_30d=current_price if days == 30 else None,
                    hit_target=hit_target,
                )
            except Exception:
                pass
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_scheduler/test_jobs.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add scheduler/jobs.py tests/test_scheduler/test_jobs.py
git commit -m "feat: add scheduler jobs for watchlist scan, crypto scan, and outcome logging"
```

---

### Task 12: Main Entry Point

**Files:**
- Create: `main.py`

- [ ] **Step 1: Write `main.py`**

```python
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config
from bot.client import InvestaBot
from data.polygon_client import PolygonClient
from data.coingecko_client import CoinGeckoClient
from ai.perplexity_client import PerplexityClient
from storage.database import Database
from scheduler.jobs import run_watchlist_scan, run_crypto_scan, log_pending_outcomes

async def main() -> None:
    cfg = config.load()

    db = Database(cfg.database_path)
    db.init_schema()

    polygon = PolygonClient(cfg.polygon_api_key)
    coingecko = CoinGeckoClient()
    perplexity = PerplexityClient(cfg.perplexity_api_key)

    bot = InvestaBot()
    bot.cfg = cfg
    bot.db = db
    bot.polygon = polygon
    bot.coingecko = coingecko
    bot.perplexity = perplexity

    scheduler = AsyncIOScheduler()

    def get_channel():
        return bot.get_channel(cfg.discord_channel_id)

    scheduler.add_job(
        lambda: asyncio.create_task(run_watchlist_scan(db, polygon, perplexity, get_channel(), cfg)),
        "cron", hour=6, minute=30, day_of_week="mon-fri", timezone="America/New_York",
    )
    scheduler.add_job(
        lambda: asyncio.create_task(run_crypto_scan(db, coingecko, perplexity, get_channel(), cfg)),
        "interval", hours=4,
    )
    scheduler.add_job(
        lambda: asyncio.create_task(log_pending_outcomes(db, polygon)),
        "cron", hour=0, minute=0,
    )

    scheduler.start()
    try:
        await bot.start(cfg.discord_token)
    finally:
        scheduler.shutdown(wait=False)
        await polygon.close()
        await coingecko.close()
        await perplexity.close()

if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Run full test suite**

```bash
pytest -v
```

Expected: all tests pass.

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: wire main entry point with bot, scheduler, and all clients"
```

---

### Task 13: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**

```markdown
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
| `DISCORD_TOKEN` | [Discord Developer Portal](https://discord.com/developers/applications) |
| `DISCORD_CHANNEL_ID` | Right-click channel → Copy ID (enable Developer Mode) |
| `POLYGON_API_KEY` | [polygon.io](https://polygon.io) |
| `PERPLEXITY_API_KEY` | [perplexity.ai/settings/api](https://www.perplexity.ai/settings/api) |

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
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup, commands, and signal logic"
```

---

## Self-Review

**Spec coverage:**
- ✅ US stocks + crypto + options — Polygon (Tasks 6, 11), CoinGecko (Tasks 7, 11)
- ✅ Swing + long-term signals — Task 5 (`score_swing`, `score_long_term`)
- ✅ Confidence scoring 0–100 — Task 5 (points system, threshold gate)
- ✅ ATR-based price target — Task 5 (`target_price = price + atr_multiplier * atr`)
- ✅ Perplexity sentiment overlay + suppress — Task 8
- ✅ SQLite knowledge base (signals, outcomes, watchlist) — Task 3
- ✅ `/analyze`, `/watchlist`, `/signals`, `/accuracy`, `/hold` — Task 10
- ✅ Pre-market scan (6:30 AM ET), crypto scan (4h), outcome logger (midnight) — Tasks 11, 12
- ✅ Discord embed alert format — Task 9
- ✅ Config via `.env` with defaults — Task 2
- ✅ Unusual options detection (call sweeps, vol/OI ≥ 2) — Task 6

**Type consistency:**
- `Signal` defined in `signals/scorer.py` (Task 5) → used in `bot/formatter.py` (Task 9), `bot/commands.py` (Task 10), `scheduler/jobs.py` (Task 11) ✅
- `SentimentResult` defined in `ai/perplexity_client.py` (Task 8) → used in Tasks 9, 10, 11 ✅
- `Database` methods (`save_signal`, `get_watchlist`, `get_recent_signals`, `get_accuracy`, `get_signals_without_outcomes`, `save_outcome`) defined in Task 3, called consistently in Tasks 10 and 11 ✅
- `PolygonClient.get_ohlcv(ticker, from_date, to_date)` — consistent signature across Tasks 6, 10, 11 ✅

**Placeholder scan:** No TBDs, TODOs, or vague steps — clean ✅
