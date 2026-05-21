import discord
from signals.scorer import Signal
from ai.perplexity_client import SentimentResult


def format_signal_embed(signal: Signal, sentiment: SentimentResult) -> discord.Embed:
    """Format a Signal and SentimentResult as a Discord Embed."""
    label = {
        "swing": "Swing",
        "long_term": "Long-Term",
        "crypto_swing": "Crypto Swing",
        "reversal": "Reversal",
    }.get(signal.signal_type, signal.signal_type)
    suppressed = sentiment.suppress
    if suppressed:
        prefix = "⚠️ FLAGGED"
    elif signal.signal_type == "reversal":
        prefix = "📉 DISCOUNT SIGNAL"
    else:
        prefix = "🟢 BUY SIGNAL"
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
    if signal.signal_type == "reversal":
        hold = "2–8 weeks"
    elif signal.target_price is not None:
        hold = "5–15 days"
    else:
        hold = "3–12 months"
    embed.add_field(name="Suggested Hold", value=hold, inline=True)
    icon = {"positive": "✅", "negative": "❌", "neutral": "➖"}.get(sentiment.sentiment, "➖")
    embed.add_field(name=f"📰 Sentiment {icon}", value=sentiment.summary, inline=False)
    return embed


def format_accuracy_text(accuracy: dict) -> str:
    """Format signal accuracy data as plain text for Discord message."""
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
    """Format a list of recent signals as plain text for Discord message."""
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
