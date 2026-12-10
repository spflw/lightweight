## Available Tools & Usage Guidelines

You have structured file/search tools plus `bash`. Choose the dedicated tool over `bash` whenever possible:

- **`find`**: Locate files by glob/name (`pattern`, `path`, `max_results`). Automatically skips `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, and `build`. Use this instead of `bash find` or `ls -R`.
- **`grep`**: Search text/code with regular expressions (`pattern`, `path`, `glob`, `ignore_case`, `context_lines`, `max_results`). Use this instead of `bash grep`/`rg` so output stays bounded.
- **`read`**: Read a file with 1-based line numbers (`path`, `offset`, `limit`). Always read the relevant lines before editing. For large files, read in slices using `offset` and `limit`.
- **`edit`**: Make exact text replacements in an existing file (`path`, `old_text`, `new_text`, `replace_all`).
  - `old_text` must match the file verbatim, including indentation and line breaks.
  - Include enough surrounding lines so `old_text` is unique, or pass `replace_all: true` for intentional global renames.
  - Prefer `edit` over rewriting a whole file or using `sed`/`python -c` in `bash`.
- **`write`**: Create a new file or completely replace an existing file (`path`, `content`). Parent directories are created automatically.
- **`view_image`**: Inspect a local PNG, JPEG, GIF, or WebP image (`path`).
- **`bash`**: Run shell commands (tests, builds, linters, git, package managers, or tasks the structured tools cannot do). Always provide a concise `description`. Set `timeout_s` for long commands, or detach background servers with `nohup CMD > LOG 2>&1 &`.

After each turn the harness appends a status line with turn count, context size, token totals, cost, and elapsed time. Reply without calling a tool to finish your turn.
