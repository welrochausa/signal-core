from types import SimpleNamespace

from app.chart_source_guards import missing_tradingview_credentials_message


def test_not_tradingview_skips_check():
    assert missing_tradingview_credentials_message("mock") is None
    assert missing_tradingview_credentials_message("investing") is None


def test_tradingview_ok_when_both_set():
    cfg = SimpleNamespace(TRADINGVIEW_EMAIL="a@b.co", TRADINGVIEW_PASSWORD="secret")
    assert missing_tradingview_credentials_message("tradingView", cfg) is None


def test_tradingview_fails_when_email_missing():
    cfg = SimpleNamespace(TRADINGVIEW_EMAIL="", TRADINGVIEW_PASSWORD="secret")
    msg = missing_tradingview_credentials_message("tradingView", cfg)
    assert msg is not None
    assert "TRADINGVIEW_EMAIL" in msg


def test_tradingview_fails_when_password_missing():
    cfg = SimpleNamespace(TRADINGVIEW_EMAIL="a@b.co", TRADINGVIEW_PASSWORD="")
    msg = missing_tradingview_credentials_message("tradingView", cfg)
    assert msg is not None
