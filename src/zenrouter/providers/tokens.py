"""Token math. Estimates only; exact counts depend on model tokenizer."""

from __future__ import annotations


def count_words(text: str) -> int:
    """Split on whitespace."""
    return len(text.split())


def estimate_tokens(text: str) -> int:
    """Tokens ≈ Characters ÷ 4."""
    return max(1, len(text) // 4)


def tokens_from_words(words: int) -> float:
    """Tokens ≈ Words × 1.3."""
    return words * 1.3


def words_from_tokens(tokens: float) -> float:
    """Words ≈ Tokens ÷ 1.3."""
    return tokens / 1.3


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price: float,
    output_price: float,
) -> float:
    """Cost = (in ÷ 1M × in_price) + (out ÷ 1M × out_price). Prices per 1M tokens."""
    return (input_tokens / 1_000_000 * input_price) + (output_tokens / 1_000_000 * output_price)


def context_remaining(context_limit: int, input_tokens: int, output_tokens: int) -> int:
    """Remaining = Context Limit − Input Tokens − Output Tokens."""
    return context_limit - input_tokens - output_tokens
