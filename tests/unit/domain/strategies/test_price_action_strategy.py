import pytest
from unittest.mock import mock_open, patch
from domain.strategies.price_action_strategy import PriceActionStrategy


@pytest.fixture
def strategy() -> PriceActionStrategy:
    return PriceActionStrategy()


def test_name():
    assert PriceActionStrategy.name == "priceAction"


def test_get_prompt_reads_file(strategy):
    with patch("builtins.open", mock_open(read_data="test prompt content")):
        result = strategy.get_prompt()
    assert result == "test prompt content"


def test_format_message_contains_key_fields(strategy, sample_analysis):
    message = strategy.format_message(sample_analysis)

    assert "WINM26" in message
    assert "buy" in message
    assert "bullish" in message
    assert "80%" in message
    assert "125000.0" in message


def test_format_message_not_empty(strategy, sample_analysis):
    message = strategy.format_message(sample_analysis)
    assert len(message) > 0
