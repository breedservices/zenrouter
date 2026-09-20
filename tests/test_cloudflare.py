from zenrouter.providers.cloudflare import (
    build_cf_messages,
    extract_delta,
    is_done,
    resolve_model,
)


def test_resolve_model_alias_and_fallback():
    assert resolve_model("glm-4.7-flash") == "@cf/zai-org/glm-4.7-flash"
    assert resolve_model("nope") == "@cf/zai-org/glm-4.7-flash"


def test_build_cf_messages():
    msgs = build_cf_messages([{"role": "user", "content": "hi"}])
    assert msgs == [{"role": "user", "parts": [{"type": "text", "text": "hi"}], "id": "msg_0"}]


def test_extract_delta_and_done():
    import json

    delta = json.dumps(
        {"type": "cf_agent_use_chat_response", "body": json.dumps({"type": "text-delta", "delta": "hi"})}
    )
    assert extract_delta(delta) == "hi"
    assert not is_done(delta)
    fin = json.dumps(
        {"type": "cf_agent_use_chat_response", "body": json.dumps({"type": "finish"})}
    )
    assert extract_delta(fin) is None
    assert is_done(fin)
    assert is_done(json.dumps({"error": True}))
    assert extract_delta("garbage") is None
