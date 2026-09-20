<h1 align="center">zenrouter</h1>

<p align="center">Free-AI CLI router. One prompt in, auto-routed model out.</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.13-blue" alt="python" />
  <img src="https://img.shields.io/badge/managed-uv-purple" alt="uv" />
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license" />
</p>

<h2>Setup</h2>

```bash
uv sync --group dev
uv build
```

<h2>Usage</h2>

```bash
zenrouter "whats the date today"
zenrouter --model qwen "how are you doing"
zenrouter -m kimi --tokens 120 "summarise this briefly"
zenrouter --system "reply in 3 words" "introduce yourself"
zenrouter --interactive
zenrouter -i --compress "start by saying hi"
zenrouter --version
```

<details>
<summary><b>All flags</b></summary>

| Flag | Description |
| --- | --- |
| `prompt` | Prompt to send. Bare `zenrouter <prompt>` routes automatically. |
| `--model, -m` | Section key (`qwen`), bare id (`qwen7b`), or qualified `section/id`. Omitted = random. |
| `--tokens` | Max tokens|
| `--system` | System prompt |
| `--interactive, -i` | TUI chat with history, live replies, token totals (`/exit` quits). |
| `--compress, -c` | Compression instruction added to the system prompt. |
| `--version, -V` | Print version. |

</details>

<h2>Models</h2>

<p>Supports <b>KIMI K3</b>, <b>GLM 5.2</b>, <b>MiniMax M3</b>, <b>QWEN3</b>, <b>Gemma 4</b>, <b>Gemini</b>, <b>DeepSeek</b> and much more, across free providers — with automatic routing and random picks per family.</p>

<details>
<summary><b>Full list</b></summary>

- **qwen**: `qwen7b`, `qwen3-8b`, `qwen-coder`, `qwen3-coder`, `qwen-2.5-coder-32b`, `qwq-32b`, `Qwen3-235B-A22B`
- **deepseek**: `deepseek-r1-7b`, `deepseek-distill-qwen-32b`, `deepseek-v3.2`
- **mistral**: `mistral`, `mistral-small-3.1-24b`
- **llama**: `llama-3.1-8b`, `Meta-Llama-3.1-8B/70B-Instruct`, `Llama-3.3-70B-Instruct`
- **gpt**: `gpt-oss-20b`
- **kimi**: `Kimi-K2.6`, `Kimi-K2.6-long`, `Kimi-K2.5`, `Kimi-K3`
- **minimax**: `MiniMax-M2.7`, `MiniMax-M3-MXFP8`
- **glm**: `glm-4.7-flash`, `GLM-5.1-FP8`, `GLM-5.2`
- **google**: `gemini-2.5-flash-lite`, `gemma-4`, `gemma-4-26b-a4b-it`, `gemma-7b-it-lora`, `gemma-2b-it`

</details>

<h2>Routing</h2>

<p>Sections group model families (<code>models.json</code>). A section key routes a <b>random</b> model from that section; bare ids must be unique or you qualify them (<code>deepseek/deepseek-r1-7b</code>).</p>

<h2>Layout</h2>

```
src/zenrouter/
  cli/          # app, main, once, interactive, version
  providers/    # freeai, deepai, cloudflare, telnyx, router, models.json, compress
  client.py     # shared wreq HTTP client
```

<h2>Dev</h2>

```bash
uv run pytest
uv run ruff check src tests
```
