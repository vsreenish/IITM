"""cost.py — the price table, and what one model call costs.

Prices are US dollars per one million tokens: (input, output). The table has a
version, so every run records which prices its cost figures were worked out with.
"""

PRICE_TABLE_VERSION = "2026-12"

PRICES = {
    # model                     (input, output)
    "gpt-4o-mini":              (0.15, 0.60),
    "gpt-4o":                   (2.50, 10.00),
    "text-embedding-3-small":   (0.02, 0.0),
    "text-embedding-3-large":   (0.13, 0.0),
    # The offline stand-ins carry realistic prices, so cost tracking is exercised
    # even when no real model is called.
    "fake-llm":                 (0.15, 0.60),
    "fake-embed":               (0.02, 0.0),
    "fake-judge":               (2.50, 10.00),
}


def cost_usd(model: str, tokens_in: int, tokens_out: int = 0) -> float:
    """The cost of one model call. An unknown model is an error, never a silent zero."""
    if model not in PRICES:
        raise KeyError(f"No price for model '{model}'. Add it to PRICES in src/pipeline/cost.py.")

    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def add_price(model: str, price_in: float, price_out: float) -> None:
    """Put a model in the table. Used for a model that models.yaml lists with its own prices."""
    PRICES[model] = (price_in, price_out)
