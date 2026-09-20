from zenrouter.providers.tokens import (
    context_remaining,
    count_words,
    estimate_cost,
    estimate_tokens,
    tokens_from_words,
    words_from_tokens,
)


def test_estimate_tokens_chars_div_4():
    assert estimate_tokens("") == 1
    assert estimate_tokens("abcd" * 10) == 10


def test_words_tokens_conversions():
    assert count_words("  hello   world ") == 2
    assert tokens_from_words(100) == 130.0
    assert words_from_tokens(130) == 100.0


def test_estimate_cost_per_million():
    assert estimate_cost(1_000_000, 500_000, 1.0, 4.0) == 3.0


def test_context_remaining():
    assert context_remaining(8000, 1000, 500) == 6500
