# signals/scorer.py
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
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
    target_price: Optional[float]
    timestamp: datetime

def score_swing(row: pd.Series, ticker: str, threshold: int = 60,
                atr_multiplier: float = 1.5) -> Optional[Signal]:
    """
    Score a swing trading signal based on:
    - RSI < 35: +40pts
    - MACD crossover (macd > macd_signal): +35pts
    - Volume ratio >= 1.5: +25pts
    Returns Signal if confidence >= threshold, else None.
    """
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

def score_long_term(row: pd.Series, ticker: str, threshold: int = 60) -> Optional[Signal]:
    """
    Score a long-term trend signal based on:
    - Price above 200 EMA: +50pts
    - RSI between 40–60: +30pts
    - Volume ratio >= 1.0: +20pts
    Returns Signal if confidence >= threshold, else None.
    """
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
