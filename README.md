# lightweight

A coding-agent harness built for **fast and lightweight models**, forked from [microsoft/FreeHand](https://github.com/microsoft/FreeHand).

Vanilla `bash`-only FreeHand works best on frontier models, while faster/smaller models often stumble on raw shell edits and unbounded search output. `lightweight` adds a structured coding toolset, a dedicated workflow prompt with separate tool instructions, auto-compaction by default, multi-provider switching in CLI & Web UI, and an interactive Web folder picker.

## Install

On macOS (Apple Silicon / Intel) or Linux (x64 / arm64):

```bash
curl -LsSf https://raw.githubusercontent.com/spflw/lightweight/main/install.sh | sh
```

The installer downloads the standalone binary from [GitHub Releases](https://github.com/spflw/lightweight/releases) into `~/.local/bin/lightweight` and verifies its SHA256 checksum. No Python or dependencies required.

You can also download binaries directly from [Releases](https://github.com/spflw/lightweight/releases):
- `lightweight-macos-arm64` (Apple Silicon)
- `lightweight-macos-x64` (Intel Mac)
- `lightweight-linux-x64`
- `lightweight-linux-arm64`

## Quick start

```bash
lightweight login                              # Sign in (ChatGPT / OpenAI / Anthropic / DeepSeek / OpenRouter / etc.)
cd your/project
lightweight                                    # Interactive CLI
lightweight web                                # Browser UI
lightweight -p "fix the failing test"          # Headless mode
lightweight --system-prompt ./prompt.md        # Custom system prompt from file (tool instructions stay attached separately)
lightweight --system-prompt ./prompt.md web    # Custom system prompt in Browser UI
```

## Features

- **Structured tools + `bash`**:
  - `read` — line-numbered file reader with `offset`/`limit` and binary protection
  - `edit` — exact targeted replacements with unique-match checks, line hints, and unified diff output
  - `write` — create or overwrite files with automatic parent directory creation
  - `find` — glob file search that skips `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`
  - `grep` — regex search (`rg` when available, stdlib fallback) with bounded output
  - `view_image` — inspect local PNG, JPEG, GIF, or WebP images
  - `bash` — shell execution with per-command `timeout_s` and background job support
- **Separate system prompt & tool instructions**: `--system-prompt path/to/prompt.md` replaces only the base system prompt while preserving `tools_lightweight.md`.
- **Auto-compaction enabled by default** to keep context within limits on fast models.
- **Multi-provider switching everywhere**: switch models across all configured providers/connections in CLI (`/model`, with provider labels shown on every model, banner, and footer) and inside active Web UI sessions (automatic transcript conversion across OpenAI Responses, Anthropic Messages, and Chat Completions).
- **Web UI folder picker**: browse directories or open the native OS folder dialog (`Choose in Finder…` / `zenity` / `kdialog`), with proper handling of spaces in paths.
- **Minimal Web UI**: no splash animations; clean text branding (`lightweight`).
- **DeepSeek / OpenAI-compatible streaming fix**: deduplicates repeated `function.name` chunks in SSE streams.

## Build from source

```bash
git clone https://github.com/spflw/lightweight.git && cd lightweight
uv sync --extra dev
uv run lightweight
```

## License

MIT — forked from [microsoft/FreeHand](https://github.com/microsoft/FreeHand). See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
