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
