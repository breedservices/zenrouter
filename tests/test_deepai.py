from zenrouter.providers.deepai import generate_api_key, parse_body, resolve_model


def test_api_key_format():
    key = generate_api_key("ua")
    assert key.startswith("tryit-")
    assert len(key.split("-")) == 3


def test_resolve_model_fallback():
    assert resolve_model("standard", ["standard"]) == "standard"
    assert resolve_model("gpt-4", ["standard"]) == "standard"


def test_parse_body_splits_tool_parts():
    assert parse_body("hello\x1c{\"type\": \"x\"}") == "hello"
    assert parse_body("plain") == "plain"
