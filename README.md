# lightweight

A coding-agent harness tailored for **fast and lightweight models**, forked from [microsoft/FreeHand](https://github.com/microsoft/FreeHand).

Unlike vanilla `bash`-only FreeHand (which is optimized for frontier models), `lightweight` gives fast models a structured toolset, a dedicated workflow prompt, separate tool instructions, auto-compaction, multi-provider switching in both CLI and Web UI, and an interactive folder picker.

## Features

- **Structured toolset + `bash`**:
  - `read` — 1-based line-numbered file reads with `offset`/`limit` and binary protection
  - `edit` — exact targeted replacements with unique-match checks, line hints, and unified diff output
  - `write` — create or overwrite files with automatic parent directory creation
  - `find` — glob file search that skips `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`
  - `grep` — regex search (`rg` when installed, Python stdlib fallback) with bounded output
  - `view_image` — inspect local PNG/JPEG/GIF/WebP images directly
  - `bash` — shell execution with model-chosen `timeout_s` and detached background job support
- **Separate system prompt and tool instructions**:
  - `--system-prompt path/to/prompt.md` replaces only the base system prompt while keeping tool usage instructions (`tools_lightweight.md`) attached separately.
- **Auto-compaction enabled by default** to keep fast models from overflowing context.
- **Multi-provider switching everywhere**:
  - Switch between models across all configured providers/connections in CLI (`/model`, with provider labels shown per model and in the status bar/banner) and inside active Web UI sessions (automatic transcript conversion on API switch).
- **Web UI folder picker**: interactive folder browser + native OS picker (`Choose in Finder…` / `zenity` / `kdialog`) with full support for spaces in paths.
- **DeepSeek / OpenAI-compatible streaming fix**: properly handles providers that repeat `function.name` on every streamed tool-call delta chunk.

## Download Binary (macOS & Linux)

Prebuilt standalone single-file binaries are published on [GitHub Releases](https://github.com/spflw/lightweight/releases) for:
- `lightweight-macos-arm64` (Apple Silicon)
- `lightweight-macos-x64` (Intel Mac)
- `lightweight-linux-x64`
- `lightweight-linux-arm64`

Example install (macOS Apple Silicon):

```bash
curl -LsSf https://github.com/spflw/lightweight/releases/latest/download/lightweight-macos-arm64 -o ~/.local/bin/lightweight
chmod +x ~/.local/bin/lightweight
```

On macOS, if Gatekeeper warns on first run: `xattr -d com.apple.quarantine ~/.local/bin/lightweight`.

## Usage

```bash
lightweight login                              # Sign in or add API keys
lightweight                                    # Interactive CLI in current directory
lightweight web                                # Browser interface
lightweight -p "fix the failing test"          # Headless mode
lightweight --system-prompt ./prompt.md        # Custom system prompt from .md file (tool instructions kept separate)
lightweight --system-prompt ./prompt.md web    # Custom system prompt in Web UI
```

## Build from Source

```bash
git clone https://github.com/spflw/lightweight.git && cd lightweight
uv sync --extra dev
uv run lightweight
```

## License

MIT — based on [microsoft/FreeHand](https://github.com/microsoft/FreeHand). See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
