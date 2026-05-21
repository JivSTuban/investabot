from data.sp500 import SP500_TICKERS


def test_sp500_tickers_is_list_with_known_names():
    assert isinstance(SP500_TICKERS, list)
    assert len(SP500_TICKERS) >= 50
    assert "AAPL" in SP500_TICKERS
    assert "MSFT" in SP500_TICKERS
    assert "NVDA" in SP500_TICKERS


def test_sp500_tickers_no_duplicates():
    assert len(set(SP500_TICKERS)) == len(SP500_TICKERS)


def test_sp500_tickers_all_strings():
    assert all(isinstance(t, str) for t in SP500_TICKERS)
