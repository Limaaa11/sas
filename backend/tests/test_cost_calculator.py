from app.services.cost_calculator import calculate_cost


def test_gpt4o_pricing():
    # 150 input, 45 output -> 150/1000*0.003 + 45/1000*0.006
    cost = calculate_cost("gpt-4o", 150, 45)
    assert cost == round(150 / 1000 * 0.003 + 45 / 1000 * 0.006, 8)


def test_claude_pricing():
    cost = calculate_cost("claude-3-5-sonnet", 200, 120)
    assert cost == round(200 / 1000 * 0.003 + 120 / 1000 * 0.015, 8)


def test_zero_tokens_zero_cost():
    assert calculate_cost("gpt-4o", 0, 0) == 0.0


def test_unknown_model_uses_default_pricing():
    cost = calculate_cost("some-future-model", 1000, 1000)
    assert cost == round(1 * 0.003 + 1 * 0.006, 8)


def test_deepseek_is_cheapest():
    deepseek_cost = calculate_cost("deepseek-chat", 1000, 1000)
    gpt4o_cost = calculate_cost("gpt-4o", 1000, 1000)
    assert deepseek_cost < gpt4o_cost
