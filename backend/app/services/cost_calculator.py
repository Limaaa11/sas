"""Static per-model pricing table and cost calculation.

Prices are USD per 1,000 tokens: (input_price, output_price).
Source: provider pricing pages, snapshotted at implementation time.
Update PRICING_TABLE as providers change rates; MVP does not fetch live prices.
"""

PRICING_TABLE: dict[str, tuple[float, float]] = {
    "gpt-4o": (0.003, 0.006),
    "gpt-4o-mini": (0.00015, 0.0006),
    "claude-3-5-sonnet": (0.003, 0.015),
    "claude-3-5-sonnet-20241022": (0.003, 0.015),
    "gemini-1.5-pro": (0.0035, 0.014),
    "gemini-1.5-flash": (0.000075, 0.0003),
    "deepseek-chat": (0.00014, 0.00028),
}

DEFAULT_PRICING = (0.003, 0.006)  # Fallback: treat unknown models as gpt-4o tier


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Returns the estimated cost in USD for a single LLM call."""
    input_price, output_price = PRICING_TABLE.get(model, DEFAULT_PRICING)
    cost = (input_tokens / 1000) * input_price + (output_tokens / 1000) * output_price
    return round(cost, 8)
