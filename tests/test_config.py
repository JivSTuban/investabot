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
