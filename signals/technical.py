import pandas as pd
import ta


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add technical indicators to OHLCV DataFrame.

    Args:
        df: DataFrame with columns [open, high, low, close, volume]

    Returns:
        DataFrame with added columns: rsi, macd, macd_signal, ema_200, atr, volume_ratio
    """
    df = df.copy()

    # RSI (14-period)
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()

    # MACD
    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()

    # EMA 200 (only if enough data)
    if len(df) >= 200:
        df["ema_200"] = ta.trend.EMAIndicator(df["close"], window=200).ema_indicator()
    else:
        df["ema_200"] = pd.Series([float("nan")] * len(df), index=df.index)

    # ATR (14-period, only if enough data)
    if len(df) >= 14:
        df["atr"] = ta.volatility.AverageTrueRange(
            df["high"], df["low"], df["close"], window=14
        ).average_true_range()
    else:
        df["atr"] = pd.Series([float("nan")] * len(df), index=df.index)

    # Volume Ratio (current volume vs 20-period MA)
    df["volume_ratio"] = df["volume"] / df["volume"].rolling(20).mean()

    return df
