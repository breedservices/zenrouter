from zenrouter.providers.freeai import build_payload, parse_sse_deltas


def test_build_payload_history_and_tokens():
    msgs = [{"role": "user", "content": "hi"}]
    p = build_payload(msgs, model="qwen7b", stream=False, max_tokens=120)
    assert p["model"] == "qwen7b"
    assert p["messages"] == msgs
    assert p["max_tokens"] == 120
    assert p["stream"] is False


def test_parse_sse_deltas():
    body = (
        'data: {"choices": [{"delta": {"content": "Hi"}}]}\n'
        'data: {"choices": [{"delta": {"content": " there"}}]}\n'
        "data: [DONE]\n"
    )
    assert parse_sse_deltas(body) == ["Hi", " there"]
