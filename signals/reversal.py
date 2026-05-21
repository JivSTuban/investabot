from datetime import datetime
from typing import Optional
import pandas as pd
from signals.scorer import Signal


def score_reversal(
    df: pd.DataFrame,
    ticker: str,
    threshold: int = 60,
    atr_multiplier: float = 1.5,
) -> Optional[Signal]:
    """
    Score a reversal/discount signal on a full indicator DataFrame.

    Conditions:
    - RSI recovered from <30: any of last 5 bars (before final) had RSI < 30,
      and the final bar RSI > 30 → +40 pts
    - Near 52-week low: current close ≤ df min close × 1.15 → +35 pts
    - MACD bullish crossover on final bar: prev macd ≤ prev signal,
      current macd > current signal → +25 pts

    Returns None if points < threshold.
    """
    if len(df) < 10:
        return None

    last = df.iloc[-1]
    prev = df.iloc[-2]

    rsi_now = float(last["rsi"])
    rsi_window = df["rsi"].iloc[-6:-1]
    rsi_recovered = bool((rsi_window < 30).any()) and rsi_now > 30

    low_52w = float(df["close"].min())
    near_low = float(last["close"]) <= low_52w * 1.15

    macd_cross = (
        float(last["macd"]) > float(last["macd_signal"])
        and float(prev["macd"]) <= float(prev["macd_signal"])
    )

    points = 0
    if rsi_recovered:
        points += 40
    if near_low:
        points += 35
    if macd_cross:
        points += 25

    if points < threshold:
        return None

    price = float(last["close"])
    atr = float(last["atr"])
    ema_200 = last.get("ema_200")
    above_200 = (
        ema_200 is not None and pd.notna(ema_200) and price > float(ema_200)
    )
    target = round(price + atr_multiplier * atr, 2) if atr > 0 else None

    return Signal(
        ticker=ticker,
        signal_type="reversal",
        confidence=points,
        price=price,
        rsi=rsi_now,
        macd_cross=macd_cross,
        volume_ratio=float(last["volume_ratio"]),
        above_200_ema=above_200,
        atr=atr,
        target_price=target,
        timestamp=datetime.utcnow(),
    )
