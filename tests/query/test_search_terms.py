"""How a free-text query is split into search terms."""

import pytest
from mcu_errata_mcp.query.peripherals import expand
from mcu_errata_mcp.query.search import _text_pattern, query_terms


@pytest.mark.parametrize(
    "query,terms",
    [
        ("spi flash read", ["spi flash", "read"]),
        ("USB OTG enumeration", ["usb otg", "enumeration"]),
        ("brown out reset loop", ["brown out", "reset", "loop"]),
        ("uart fifo", ["uart", "fifo"]),
        ("i2c dma", ["i2c", "dma"]),
        ("spi_flash", ["spi_flash"]),
    ],
)
def test_two_words_naming_one_peripheral_are_one_term(query, terms):
    assert query_terms(query) == terms


def test_terms_keep_order_and_drop_duplicates():
    assert query_terms("uart uart dma") == ["uart", "dma"]


@pytest.mark.parametrize("text", ["spi flash", "spi_flash", "spi-flash"])
def test_two_word_term_matches_any_separator(text):
    assert _text_pattern("spi flash").search(f"reads from {text} stall")


def test_two_word_term_needs_both_words_in_order():
    pattern = _text_pattern("brown out")
    assert pattern.search("after a brown-out reset")
    assert not pattern.search("brown and out")


@pytest.mark.parametrize("word", ["bod", "BOD", "bor", "brownout", "brown-out"])
def test_brownout_words_share_the_reset_group(word):
    assert "brownout" in expand(word) and "reset" in expand(word)
