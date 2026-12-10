# lightweight

Fork of [microsoft/FreeHand](https://github.com/microsoft/FreeHand) for smaller and faster models.

Adds `read`, `edit`, `write`, `find`, `grep`, and `view_image` alongside `bash`, auto-compaction by default, multi-provider model switching in CLI and Web UI, `--system-prompt`, and a folder picker in the Web UI.

## Install

macOS (`arm64` / `x64`) and Linux (`x64` / `arm64`):

```sh
curl -LsSf https://raw.githubusercontent.com/spflw/lightweight/main/install.sh | sh
```

Or grab a binary from [Releases](https://github.com/spflw/lightweight/releases).

## Usage

```sh
lightweight login
lightweight
lightweight web
lightweight -p "fix the failing test"
lightweight --system-prompt ./prompt.md
lightweight --system-prompt ./prompt.md web
```

`--system-prompt` takes a path to a `.md`/text file and replaces the base prompt while keeping the tool instructions separate.

Tools available to the model: `read`, `edit`, `write`, `find`, `grep`, `view_image`, `bash`.

## Build from source

```sh
git clone https://github.com/spflw/lightweight.git
cd lightweight
uv sync --extra dev
uv run lightweight
```

## License

MIT ([LICENSE](LICENSE), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
