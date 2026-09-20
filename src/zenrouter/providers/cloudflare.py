"""Cloudflare playground provider over raw websocket. History, no token cap."""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator, Mapping, Sequence
from datetime import timedelta
from typing import Any, Self

import wreq
from wreq.exceptions import TimeoutError as WreqTimeoutError

WS_URL = "wss://playground.ai.cloudflare.com/agents/playground/{agent}?_pk={pk}&model={model}"
ORIGIN = "https://playground.ai.cloudflare.com"
DEFAULT_MODEL = "glm-4.7-flash"

MODEL_ALIASES = {
    "deepseek-coder-6.7b": "@hf/thebloke/deepseek-coder-6.7b-instruct-awq",
    "deepseek-coder-6.7b-base": "@hf/thebloke/deepseek-coder-6.7b-base-awq",
    "deepseek-distill-qwen-32b": "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
    "deepseek-math-7b": "@cf/deepseek-ai/deepseek-math-7b-instruct",
    "discolm-german-7b-v1": "@cf/thebloke/discolm-german-7b-v1-awq",
    "falcon-7b": "@cf/tiiuae/falcon-7b-instruct",
    "gemma-2b-lora": "@cf/google/gemma-2b-it-lora",
    "gemma-3-12b": "@cf/google/gemma-3-12b-it",
    "gemma-4-26b-a4b-it": "@cf/google/gemma-4-26b-a4b-it",
    "gemma-7b": "@hf/google/gemma-7b-it",
    "gemma-7b-it-lora": "@cf/google/gemma-7b-it-lora",
    "gemma-sea-lion-v4-27b": "@cf/aisingapore/gemma-sea-lion-v4-27b-it",
    "glm-4.7-flash": "@cf/zai-org/glm-4.7-flash",
    "glm-5.2": "@cf/zai-org/glm-5.2",
    "gpt-oss-120b": "@cf/openai/gpt-oss-120b",
    "gpt-oss-20b": "@cf/openai/gpt-oss-20b",
    "granite-4.0-h-micro": "@cf/ibm-granite/granite-4.0-h-micro",
    "hermes-2-pro-mistral-7b": "@hf/nousresearch/hermes-2-pro-mistral-7b",
    "kimi-k2.6": "@cf/moonshotai/kimi-k2.6",
    "kimi-k2.7-code": "@cf/moonshotai/kimi-k2.7-code",
    "llama-2-13b": "@hf/thebloke/llama-2-13b-chat-awq",
    "llama-2-7b": "@cf/meta/llama-2-7b-chat-int8",
    "llama-2-7b-fp16": "@cf/meta/llama-2-7b-chat-fp16",
    "llama-2-7b-lora": "@cf/meta-llama/llama-2-7b-chat-hf-lora",
    "llama-3-8b": "@hf/meta-llama/meta-llama-3-8b-instruct",
    "llama-3.1-8b": "@cf/meta/llama-3.1-8b-instruct-fp8",
    "llama-3.2-11b-vision": "@cf/meta/llama-3.2-11b-vision-instruct",
    "llama-3.2-1b": "@cf/meta/llama-3.2-1b-instruct",
    "llama-3.2-3b": "@cf/meta/llama-3.2-3b-instruct",
    "llama-3.3-70b": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    "llama-4-scout": "@cf/meta/llama-4-scout-17b-16e-instruct",
    "llama-guard-3-8b": "@cf/meta/llama-guard-3-8b",
    "llamaguard-7b": "@hf/thebloke/llamaguard-7b-awq",
    "mistral-7b-v0.1": "@hf/thebloke/mistral-7b-instruct-v0.1-awq",
    "mistral-7b-v0.2": "@hf/mistral/mistral-7b-instruct-v0.2",
    "mistral-7b-v0.2-lora": "@cf/mistral/mistral-7b-instruct-v0.2-lora",
    "mistral-small-3.1-24b": "@cf/mistralai/mistral-small-3.1-24b-instruct",
    "nemotron-3-120b": "@cf/nvidia/nemotron-3-120b-a12b",
    "neural-7b-v3-1": "@hf/thebloke/neural-chat-7b-v3-1-awq",
    "openchat-3.5-0106": "@cf/openchat/openchat-3.5-0106",
    "openhermes-2.5-mistral-7b": "@hf/thebloke/openhermes-2.5-mistral-7b-awq",
    "phi-2": "@cf/microsoft/phi-2",
    "qwen-1.5-1.8b": "@cf/qwen/qwen1.5-1.8b-chat",
    "qwen-1.5-14b": "@cf/qwen/qwen1.5-14b-chat-awq",
    "qwen-1.5-7b": "@cf/qwen/qwen1.5-7b-chat-awq",
    "qwen-2.5-coder-32b": "@cf/qwen/qwen2.5-coder-32b-instruct",
    "qwen1.5-0.5b": "@cf/qwen/qwen1.5-0.5b-chat",
    "qwen3-30b-a3b": "@cf/qwen/qwen3-30b-a3b-fp8",
    "qwq-32b": "@cf/qwen/qwq-32b",
    "sqlcoder-7b-2": "@cf/defog/sqlcoder-7b-2",
    "starling-lm-7b-beta": "@hf/nexusflow/starling-lm-7b-beta",
    "tinyllama-1.1b-v1.0": "@cf/tinyllama/tinyllama-1.1b-chat-v1.0",
    "una-cybertron-7b-v2-bf16": "@cf/fblgit/una-cybertron-7b-v2-bf16",
    "zephyr-7b-beta": "@hf/thebloke/zephyr-7b-beta-awq",
}


def resolve_model(model: str) -> str:
    """Short name to full playground id. Unknown falls back to default."""
    return MODEL_ALIASES.get(model, MODEL_ALIASES[DEFAULT_MODEL])


def build_cf_messages(messages: Sequence[Mapping[str, str]]) -> list[dict[str, Any]]:
    """History to playground message parts."""
    return [
        {"role": m["role"], "parts": [{"type": "text", "text": m["content"]}], "id": f"msg_{i}"}
        for i, m in enumerate(messages)
    ]


def extract_delta(raw: str) -> str | None:
    """Pull text-delta from a use_chat_response frame. None = ignore."""
    try:
        frame = json.loads(raw)
    except ValueError:
        return None
    if frame.get("type") != "cf_agent_use_chat_response":
        return None
    try:
        body = json.loads(frame.get("body", "{}"))
    except ValueError:
        return None
    if body.get("type") == "text-delta":
        return body.get("delta", "")
    return None


def is_done(raw: str) -> bool:
    """Finish frame or error frame ends the exchange."""
    try:
        frame = json.loads(raw)
    except ValueError:
        return False
    if frame.get("error"):
        return True
    if frame.get("type") != "cf_agent_use_chat_response":
        return False
    try:
        body = json.loads(frame.get("body", "{}"))
    except ValueError:
        return False
    return body.get("type") in ("finish-step", "finish")


class Cloudflare:
    """Async Cloudflare playground chat client. Holds message history."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        messages: Sequence[Mapping[str, str]] | None = None,
        **client_kwargs: Any,
    ) -> None:
        self.model = model
        self.messages: list[dict[str, str]] = [dict(m) for m in messages] if messages else []
        self._kwargs = client_kwargs

    def close(self) -> None:
        pass

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        self.close()

    def add(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})

    async def _exchange(self) -> AsyncGenerator[str]:
        full_id = resolve_model(self.model)
        agent = "playground-" + uuid.uuid4().hex[:11]
        url = WS_URL.format(agent=agent, pk=uuid.uuid4(), model=full_id)
        ws = await wreq.websocket(url, headers={"origin": ORIGIN})

        async def _send(obj: Any) -> None:
            await ws.send(wreq.Message.from_text(json.dumps(obj)))

        try:
            await _send({"type": "cf_agent_stream_resume_request"})
            await _send({"name": agent, "agent": "playground", "type": "cf_agent_identity"})
            await _send(
                {
                    "state": {
                        "model": full_id,
                        "temperature": 1,
                        "stream": True,
                        "system": "You are a helpful assistant.",
                        "useExternalProvider": False,
                        "externalProvider": "openai",
                        "generativeUI": False,
                    },
                    "type": "cf_agent_state",
                }
            )
            await _send(
                {
                    "mcp": {"prompts": [], "resources": [], "servers": {}, "tools": []},
                    "type": "cf_agent_mcp_servers",
                }
            )
            await _send({"type": "cf_agent_stream_resume_none"})
            await asyncio.sleep(1)
            await _send(
                {
                    "id": "req_" + uuid.uuid4().hex[:8],
                    "init": {
                        "method": "POST",
                        "body": json.dumps(
                            {"messages": build_cf_messages(self.messages), "trigger": "submit-message"}
                        ),
                    },
                    "type": "cf_agent_use_chat_request",
                }
            )
            stalls = 0
            while True:
                try:
                    msg = await ws.recv(timeout=timedelta(seconds=30))
                except WreqTimeoutError:
                    stalls += 1
                    if stalls >= 3:
                        break
                    continue
                stalls = 0
                if msg is None:
                    break
                raw = msg.text or msg.data
                if isinstance(raw, bytes):
                    raw = raw.decode(errors="ignore")
                delta = extract_delta(raw)
                if delta:
                    yield delta
                if is_done(raw):
                    break
        finally:
            await ws.close()

    async def complete(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> tuple[str, dict[str, Any]]:
        """Send history (+ optional new message), return (text, {}). No usage reported."""
        if content is not None:
            self.add(role, content)
        parts: list[str] = []
        async for delta in self._exchange():
            parts.append(delta)
        text = "".join(parts)
        self.add("assistant", text)
        return text, {}

    async def stream(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> AsyncGenerator[str]:
        """Send history (+ optional new message), yield live deltas."""
        if content is not None:
            self.add(role, content)
        parts: list[str] = []
        async for delta in self._exchange():
            parts.append(delta)
            yield delta
        self.add("assistant", "".join(parts))
