from zenrouter.providers.telnyx import Telnyx, extract_usage


def test_extract_usage():
    body = (
        'data: {"choices": [{"delta": {"content": "hi"}}]}\n'
        'data: {"choices": [{"delta": {}, "finish_reason": "stop"}], "usage": {"total_tokens": 9}}\n'
        "data: [DONE]\n"
    )
    assert extract_usage(body) == {"total_tokens": 9}
    assert extract_usage("data: [DONE]\n") == {}


def test_payload_native_tokens_and_system():
    ai = Telnyx(model="moonshotai/Kimi-K2.6", max_tokens=50, messages=[{"role": "system", "content": "sys"}])
    p = ai._payload()
    assert p["max_tokens"] == 50
    assert p["stream"] is True
    assert p["messages"][0]["role"] == "system"
    ai.close()
    ai2 = Telnyx()
    assert "max_tokens" not in ai2._payload()
    ai2.close()
