"""Built-in coding tools for lightweight mode (stdlib-only, Python 3.9+ compatible)."""
from __future__ import annotations

import difflib
import fnmatch
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

HARNESS_MODES = ("darkmode", "lightweight")
DEFAULT_MODE = "lightweight"

SKIP_DIRS = frozenset({
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", "dist", "build",
    ".next", ".nuxt", ".cache", "target", ".idea",
})

MAX_READ_LINES = 2000
DEFAULT_READ_LINES = 200
MAX_READ_CHARS = 40000
MAX_LINE_CHARS = 2000
MAX_FIND_RESULTS = 500
DEFAULT_FIND_RESULTS = 100
MAX_GREP_RESULTS = 500
DEFAULT_GREP_RESULTS = 100
MAX_GREP_LINE_CHARS = 500
MAX_GREP_FILE_BYTES = 2 * 1024 * 1024
MAX_IMAGE_BYTES = 20 * 1024 * 1024

REQUIRED_ARGS: dict[str, tuple[str, ...]] = {
    "bash": ("command",),
    "read": ("path",),
    "edit": ("path", "old_text", "new_text"),
    "write": ("path", "content"),
    "find": (),
    "grep": ("pattern",),
    "view_image": ("path",),
}


def normalize_mode(mode: Any) -> str:
    if isinstance(mode, str):
        val = mode.strip().lower()
        if val in HARNESS_MODES:
            return val
    return DEFAULT_MODE


def lightweight_tool_specs(bash_spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Tool specifications for lightweight mode: structured file/search tools plus bash."""
    return [
        {
            "type": "function",
            "name": "read",
            "description": (
                "Read a text file with 1-based line numbers. Use offset and limit to read slices of large files "
                "(default limit: 200 lines, max 2000). Prefer this over bash cat/head/tail/sed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path (relative to workdir or absolute)."},
                    "offset": {"type": "integer", "description": "1-based starting line number (default 1)."},
                    "limit": {"type": "integer", "description": "Maximum number of lines to return (default 200, max 2000)."},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "edit",
            "description": (
                "Make a targeted text replacement in an existing file. Fails if old_text is not found or matches "
                "more than once (unless replace_all is true). Always read the file first so old_text matches "
                "indentation and surrounding lines exactly."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path to modify."},
                    "old_text": {"type": "string", "description": "Exact existing text to replace."},
                    "new_text": {"type": "string", "description": "Replacement text."},
                    "replace_all": {
                        "type": "boolean",
                        "description": "Replace every occurrence of old_text instead of requiring a unique match (default false).",
                    },
                },
                "required": ["path", "old_text", "new_text"],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "write",
            "description": (
                "Create a new file or completely overwrite an existing file with UTF-8 text. Parent directories "
                "are created automatically. Use edit instead for small changes to existing files."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path to create or overwrite."},
                    "content": {"type": "string", "description": "Complete UTF-8 file contents."},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "find",
            "description": (
                "Find files by name or glob pattern (e.g. '*.py', '**/test_*.ts', '*config*'). Automatically skips "
                ".git, node_modules, .venv, __pycache__, dist and build."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob pattern to match file name or relative path (default '*')."},
                    "path": {"type": "string", "description": "Directory to search in (default: workdir)."},
                    "max_results": {"type": "integer", "description": "Maximum number of paths to return (default 100, max 500)."},
                },
                "required": [],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "grep",
            "description": (
                "Search file contents using a regular expression. Returns matching file:line:text entries. "
                "Automatically skips binary files and dependency/build folders."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regular expression pattern to search for."},
                    "path": {"type": "string", "description": "File or directory to search (default: workdir)."},
                    "glob": {"type": "string", "description": "Optional filename glob filter (e.g. '*.py', '*.js')."},
                    "ignore_case": {"type": "boolean", "description": "Case-insensitive search (default false)."},
                    "context_lines": {"type": "integer", "description": "Lines of context before and after each match (0-10, default 0)."},
                    "max_results": {"type": "integer", "description": "Maximum number of matches to return (default 100, max 500)."},
                },
                "required": ["pattern"],
                "additionalProperties": False,
            },
        },
        {
            "type": "function",
            "name": "view_image",
            "description": (
                "Inspect a local image file (PNG, JPEG, GIF, or WebP) by attaching it to the conversation context."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Image file path (relative to workdir or absolute)."},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
        bash_spec,
    ]


def _parse_int(value: Any, name: str, default: int, minimum: int, maximum: int) -> tuple[int | None, str | None]:
    if value is None:
        return default, None
    if isinstance(value, bool):
        return None, f"{name} must be an integer, got boolean"
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None, f"{name} must be an integer, got {json.dumps(value)[:100]}"
    if parsed < minimum or parsed > maximum:
        return None, f"{name} must be between {minimum} and {maximum}, got {parsed}"
    return parsed, None


def validate_args(name: str | None, args: Any) -> str | None:
    if not isinstance(args, dict):
        return f"{name}: arguments must be a JSON object; nothing was run"
    missing = [k for k in REQUIRED_ARGS.get(str(name), ()) if not isinstance(args.get(k), str)]
    if missing:
        return f"{name}: missing or invalid argument(s) {', '.join(missing)}; nothing was run. Received: {json.dumps(args)[:500]}"
    if name == "bash":
        t = args.get("timeout_s")
        if t is not None and not (isinstance(t, (int, float)) and not isinstance(t, bool)
                                  or (isinstance(t, str) and t.strip().isdigit())):
            return "bash: timeout_s must be a number of seconds; nothing was run"
    elif name == "read":
        for key, lo, hi in (("offset", 1, 10_000_000), ("limit", 1, MAX_READ_LINES)):
            _, err = _parse_int(args.get(key), key, lo, lo, hi)
            if err:
                return f"read: {err}; nothing was run"
    elif name == "edit":
        if "replace_all" in args and not isinstance(args["replace_all"], bool):
            return "edit: replace_all must be a boolean; nothing was run"
    elif name == "find":
        if "pattern" in args and args["pattern"] is not None and not isinstance(args["pattern"], str):
            return "find: pattern must be a string; nothing was run"
        if "path" in args and args["path"] is not None and not isinstance(args["path"], str):
            return "find: path must be a string; nothing was run"
        _, err = _parse_int(args.get("max_results"), "max_results", DEFAULT_FIND_RESULTS, 1, MAX_FIND_RESULTS)
        if err:
            return f"find: {err}; nothing was run"
    elif name == "grep":
        if "path" in args and args["path"] is not None and not isinstance(args["path"], str):
            return "grep: path must be a string; nothing was run"
        if "glob" in args and args["glob"] is not None and not isinstance(args["glob"], str):
            return "grep: glob must be a string; nothing was run"
        if "ignore_case" in args and not isinstance(args["ignore_case"], bool):
            return "grep: ignore_case must be a boolean; nothing was run"
        _, err = _parse_int(args.get("context_lines"), "context_lines", 0, 0, 10)
        if err:
            return f"grep: {err}; nothing was run"
        _, err = _parse_int(args.get("max_results"), "max_results", DEFAULT_GREP_RESULTS, 1, MAX_GREP_RESULTS)
        if err:
            return f"grep: {err}; nothing was run"
    return None


def _workdir(agent: Any) -> Path:
    return Path(agent.cfg.get("workdir") or os.getcwd()).expanduser().resolve()


def _resolve_path(workdir: Path, raw: str | None) -> Path:
    if not raw or not raw.strip():
        return workdir
    p = Path(raw.strip()).expanduser()
    if not p.is_absolute():
        p = workdir / p
    return p.resolve()


def _rel_display(workdir: Path, path: Path) -> str:
    try:
        rel = path.relative_to(workdir)
        return str(rel) if str(rel) != "." else "."
    except ValueError:
        return str(path)


def _wait_tools_gate(agent: Any) -> None:
    gate = getattr(agent, "tools_gate", None)
    while gate is not None and not gate.wait(0.2):
        agent._check_cancel()


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def run_read(agent: Any, args: dict[str, Any]) -> str:
    t0 = time.time()
    wd = _workdir(agent)
    target = _resolve_path(wd, args["path"])
    rel = _rel_display(wd, target)
    offset, _ = _parse_int(args.get("offset"), "offset", 1, 1, 10_000_000)
    limit, _ = _parse_int(args.get("limit"), "limit", DEFAULT_READ_LINES, 1, MAX_READ_LINES)
    assert offset is not None and limit is not None
    if not target.exists():
        msg = f"read: file not found: {rel}"
        agent.journal("tool_result", tool="read", path=rel, ok=False, error=msg, duration_s=round(time.time() - t0, 2))
        return msg
    if target.is_dir():
        try:
            entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            shown = [f"{e.name}/" if e.is_dir() else e.name for e in entries[:50]]
            more = f"\n… and {len(entries) - 50} more entries" if len(entries) > 50 else ""
            msg = f"read: {rel} is a directory (use `find` to search files). Top entries:\n" + "\n".join(shown) + more
        except OSError as exc:
            msg = f"read: {rel} is a directory ({exc})"
        agent.journal("tool_result", tool="read", path=rel, ok=False, error="is a directory",
                      duration_s=round(time.time() - t0, 2))
        return msg
    try:
        raw = target.read_bytes()
    except OSError as exc:
        msg = f"read: cannot read {rel}: {exc}"
        agent.journal("tool_result", tool="read", path=rel, ok=False, error=str(exc),
                      duration_s=round(time.time() - t0, 2))
        return msg
    if _is_binary(raw):
        msg = f"read: {rel} appears to be a binary file ({len(raw):,} bytes). Use view_image for images or bash for binary tools."
        agent.journal("tool_result", tool="read", path=rel, ok=False, error="binary file",
                      duration_s=round(time.time() - t0, 2))
        return msg
    text = raw.decode("utf-8", errors="replace")
    all_lines = text.splitlines()
    total = len(all_lines)
    if total == 0:
        msg = f"{rel}: (empty file, 0 lines)"
        agent.journal("tool_result", tool="read", path=rel, ok=True, lines=0, total_lines=0,
                      duration_s=round(time.time() - t0, 2))
        return msg
    if offset > total:
        msg = f"read: offset {offset} is past end of {rel} ({total} lines)."
        agent.journal("tool_result", tool="read", path=rel, ok=False, error="offset past EOF",
                      total_lines=total, duration_s=round(time.time() - t0, 2))
        return msg
    slice_lines = all_lines[offset - 1 : offset - 1 + limit]
    width = max(4, len(str(offset + len(slice_lines) - 1)))
    out_lines: list[str] = []
    chars = 0
    truncated_chars = False
    for idx, line in enumerate(slice_lines, start=offset):
        if len(line) > MAX_LINE_CHARS:
            line = line[:MAX_LINE_CHARS] + f" …[+{len(line) - MAX_LINE_CHARS} chars]"
        formatted = f"{idx:>{width}} | {line}"
        if chars + len(formatted) + 1 > MAX_READ_CHARS and out_lines:
            truncated_chars = True
            break
        out_lines.append(formatted)
        chars += len(formatted) + 1
    end_line = offset + len(out_lines) - 1
    header = f"File: {rel} (lines {offset}-{end_line} of {total})"
    footer_parts: list[str] = []
    if truncated_chars:
        footer_parts.append(f"[truncated at {MAX_READ_CHARS:,} chars; call read with offset={end_line + 1} to continue]")
    elif end_line < total:
        footer_parts.append(f"[{total - end_line} more lines; call read with offset={end_line + 1} to continue]")
    result = header + "\n" + "\n".join(out_lines)
    if footer_parts:
        result += "\n" + " ".join(footer_parts)
    agent.journal("tool_result", tool="read", path=rel, ok=True, offset=offset, end_line=end_line,
                  total_lines=total, duration_s=round(time.time() - t0, 2))
    return result


def run_write(agent: Any, args: dict[str, Any]) -> str:
    _wait_tools_gate(agent)
    t0 = time.time()
    wd = _workdir(agent)
    target = _resolve_path(wd, args["path"])
    rel = _rel_display(wd, target)
    content = args["content"]
    if target.exists() and target.is_dir():
        msg = f"write: {rel} is a directory"
        agent.journal("tool_result", tool="write", path=rel, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg
    existed = target.exists()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = content.encode("utf-8")
        target.write_bytes(raw)
    except OSError as exc:
        msg = f"write: cannot write {rel}: {exc}"
        agent.journal("tool_result", tool="write", path=rel, ok=False, error=str(exc),
                      duration_s=round(time.time() - t0, 2))
        return msg
    lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
    action = "Overwrote" if existed else "Created"
    agent.meta["patches"] = agent.meta.get("patches", 0) + 1
    agent.journal("tool_result", tool="write", path=rel, ok=True, created=not existed,
                  bytes=len(raw), lines=lines, duration_s=round(time.time() - t0, 2))
    return f"{action} {rel} ({lines} lines, {len(raw):,} bytes)"


def run_edit(agent: Any, args: dict[str, Any]) -> str:
    _wait_tools_gate(agent)
    t0 = time.time()
    wd = _workdir(agent)
    target = _resolve_path(wd, args["path"])
    rel = _rel_display(wd, target)
    old_text = args["old_text"]
    new_text = args["new_text"]
    replace_all = bool(args.get("replace_all", False))
    if not old_text:
        msg = "edit: old_text must not be empty (use write to create a file or include surrounding context in old_text)"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg
    if old_text == new_text:
        msg = f"edit: old_text and new_text are identical for {rel}; no changes made"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error="no-op",
                      duration_s=round(time.time() - t0, 2))
        return msg
    if not target.exists():
        msg = f"edit: file not found: {rel} (use write to create a new file)"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error="not found",
                      duration_s=round(time.time() - t0, 2))
        return msg
    if target.is_dir():
        msg = f"edit: {rel} is a directory"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error="is a directory",
                      duration_s=round(time.time() - t0, 2))
        return msg
    try:
        raw = target.read_bytes()
    except OSError as exc:
        msg = f"edit: cannot read {rel}: {exc}"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error=str(exc),
                      duration_s=round(time.time() - t0, 2))
        return msg
    if _is_binary(raw):
        msg = f"edit: {rel} is a binary file"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error="binary file",
                      duration_s=round(time.time() - t0, 2))
        return msg
    original = raw.decode("utf-8", errors="replace")
    count = original.count(old_text)
    if count == 0:
        msg = (f"edit: old_text not found in {rel}. Read the file with `read` to verify exact whitespace, "
               "indentation, and line endings.")
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error="old_text not found",
                      duration_s=round(time.time() - t0, 2))
        return msg
    if count > 1 and not replace_all:
        positions: list[int] = []
        pos = 0
        while len(positions) < 10:
            found = original.find(old_text, pos)
            if found < 0:
                break
            positions.append(original.count("\n", 0, found) + 1)
            pos = found + max(1, len(old_text))
        line_hint = ", ".join(str(n) for n in positions)
        msg = (f"edit: old_text matched {count} times in {rel} (lines: {line_hint}). "
               "Include more surrounding lines in old_text for a unique match, or set replace_all=true.")
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error=f"ambiguous ({count} matches)",
                      duration_s=round(time.time() - t0, 2))
        return msg
    updated = original.replace(old_text, new_text) if replace_all else original.replace(old_text, new_text, 1)
    try:
        target.write_bytes(updated.encode("utf-8"))
    except OSError as exc:
        msg = f"edit: cannot write {rel}: {exc}"
        agent.journal("tool_result", tool="edit", path=rel, ok=False, error=str(exc),
                      duration_s=round(time.time() - t0, 2))
        return msg
    diff_lines = list(difflib.unified_diff(
        original.splitlines(), updated.splitlines(),
        fromfile=f"a/{rel}", tofile=f"b/{rel}", n=2, lineterm="",
    ))
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    diff_preview = "\n".join(diff_lines[:80])
    if len(diff_lines) > 80:
        diff_preview += f"\n… [{len(diff_lines) - 80} more diff lines]"
    replaced = count if replace_all else 1
    agent.meta["patches"] = agent.meta.get("patches", 0) + 1
    agent.journal("tool_result", tool="edit", path=rel, ok=True, replacements=replaced,
                  added=added, removed=removed, diff=diff_preview[:8000],
                  duration_s=round(time.time() - t0, 2))
    return f"Edited {rel} ({replaced} replacement{'s' if replaced != 1 else ''}, +{added} -{removed})\n{diff_preview}"


def _match_glob(rel_posix: str, name: str, pattern: str) -> bool:
    if pattern in ("*", "**", "**/*"):
        return True
    if "/" not in pattern:
        return fnmatch.fnmatch(name, pattern)
    pat = pattern.lstrip("./")
    if fnmatch.fnmatch(rel_posix, pat):
        return True
    if pat.startswith("**/"):
        tail = pat[3:]
        if fnmatch.fnmatch(rel_posix, tail) or ("/" not in tail and fnmatch.fnmatch(name, tail)):
            return True
    return False


def run_find(agent: Any, args: dict[str, Any]) -> str:
    t0 = time.time()
    wd = _workdir(agent)
    base = _resolve_path(wd, args.get("path"))
    pattern = str(args.get("pattern") or "*").strip() or "*"
    max_results, _ = _parse_int(args.get("max_results"), "max_results", DEFAULT_FIND_RESULTS, 1, MAX_FIND_RESULTS)
    assert max_results is not None
    rel_base = _rel_display(wd, base)
    if not base.exists():
        msg = f"find: path not found: {rel_base}"
        agent.journal("tool_result", tool="find", path=rel_base, pattern=pattern, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg
    if not base.is_dir():
        msg = f"find: {rel_base} is not a directory"
        agent.journal("tool_result", tool="find", path=rel_base, pattern=pattern, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg
    matches: list[str] = []
    truncated = False
    for root, dirs, files in os.walk(base):
        agent._check_cancel()
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        root_path = Path(root)
        for fname in sorted(files):
            fpath = root_path / fname
            rel_posix = fpath.relative_to(base).as_posix()
            if _match_glob(rel_posix, fname, pattern):
                matches.append(_rel_display(wd, fpath))
                if len(matches) >= max_results:
                    truncated = True
                    break
        if truncated:
            break
    agent.journal("tool_result", tool="find", path=rel_base, pattern=pattern, ok=True,
                  count=len(matches), truncated=truncated, duration_s=round(time.time() - t0, 2))
    if not matches:
        return f"No files matched '{pattern}' in {rel_base}."
    header = f"Found {len(matches)} file{'s' if len(matches) != 1 else ''} matching '{pattern}' in {rel_base}"
    if truncated:
        header += f" (stopped at max_results={max_results}; narrow pattern or path)"
    return header + ":\n" + "\n".join(matches)


def _grep_with_rg(agent: Any, rg: str, pattern: str, target: Path, wd: Path,
                  glob_pat: str | None, ignore_case: bool, context_lines: int,
                  max_results: int) -> tuple[list[str], bool] | None:
    cmd = [rg, "--no-heading", "--line-number", "--color=never", "--max-filesize", "2M"]
    if ignore_case:
        cmd.append("-i")
    if context_lines > 0:
        cmd.extend(["-C", str(context_lines)])
    if glob_pat:
        cmd.extend(["-g", glob_pat])
    for skipped in sorted(SKIP_DIRS):
        cmd.extend(["-g", f"!{skipped}/**"])
    cmd.extend(["--", pattern, str(target)])
    try:
        proc = subprocess.run(cmd, cwd=str(wd), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode not in (0, 1):
        return None
    lines = proc.stdout.splitlines()
    out: list[str] = []
    match_count = 0
    truncated = False
    wd_prefix = str(wd) + os.sep
    for line in lines:
        if line.startswith(wd_prefix):
            line = line[len(wd_prefix):]
        if len(line) > MAX_GREP_LINE_CHARS:
            line = line[:MAX_GREP_LINE_CHARS] + " …[truncated]"
        out.append(line)
        if line != "--":
            match_count += 1
        if match_count >= max_results * (1 + 2 * context_lines) and context_lines > 0:
            truncated = True
            break
        if context_lines == 0 and match_count >= max_results:
            truncated = len(lines) > len(out)
            break
    return out, truncated


def _grep_python(agent: Any, pattern: str, target: Path, wd: Path,
                 glob_pat: str | None, ignore_case: bool, context_lines: int,
                 max_results: int) -> tuple[list[str], bool, str | None]:
    flags = re.IGNORECASE if ignore_case else 0
    try:
        rx = re.compile(pattern, flags)
    except re.error as exc:
        return [], False, f"grep: invalid regex '{pattern}': {exc}"
    files: list[Path] = []
    if target.is_file():
        files = [target]
    else:
        for root, dirs, fnames in os.walk(target):
            agent._check_cancel()
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            rpath = Path(root)
            for fname in sorted(fnames):
                fpath = rpath / fname
                if glob_pat and not _match_glob(fpath.relative_to(target).as_posix(), fname, glob_pat):
                    continue
                files.append(fpath)
    out: list[str] = []
    total_matches = 0
    truncated = False
    for fpath in files:
        agent._check_cancel()
        try:
            if fpath.stat().st_size > MAX_GREP_FILE_BYTES:
                continue
            raw = fpath.read_bytes()
        except OSError:
            continue
        if _is_binary(raw):
            continue
        lines = raw.decode("utf-8", errors="replace").splitlines()
        rel = _rel_display(wd, fpath)
        for idx, line in enumerate(lines):
            if rx.search(line):
                total_matches += 1
                start = max(0, idx - context_lines)
                end = min(len(lines), idx + context_lines + 1)
                if context_lines > 0 and out:
                    out.append("--")
                for cidx in range(start, end):
                    sep = ":" if cidx == idx else "-"
                    text = lines[cidx]
                    if len(text) > MAX_GREP_LINE_CHARS:
                        text = text[:MAX_GREP_LINE_CHARS] + " …[truncated]"
                    out.append(f"{rel}{sep}{cidx + 1}{sep}{text}")
                if total_matches >= max_results:
                    truncated = True
                    break
        if truncated:
            break
    return out, truncated, None


def run_grep(agent: Any, args: dict[str, Any]) -> str:
    t0 = time.time()
    wd = _workdir(agent)
    pattern = args["pattern"]
    target = _resolve_path(wd, args.get("path"))
    glob_pat = args.get("glob")
    ignore_case = bool(args.get("ignore_case", False))
    context_lines, _ = _parse_int(args.get("context_lines"), "context_lines", 0, 0, 10)
    max_results, _ = _parse_int(args.get("max_results"), "max_results", DEFAULT_GREP_RESULTS, 1, MAX_GREP_RESULTS)
    assert context_lines is not None and max_results is not None
    rel = _rel_display(wd, target)
    if not target.exists():
        msg = f"grep: path not found: {rel}"
        agent.journal("tool_result", tool="grep", path=rel, pattern=pattern, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg
    rg = shutil.which("rg")
    out: list[str]
    truncated = False
    rg_res = (_grep_with_rg(agent, rg, pattern, target, wd, glob_pat, ignore_case, context_lines, max_results)
              if rg else None)
    if rg_res is not None:
        out, truncated = rg_res
    else:
        out, truncated, err = _grep_python(agent, pattern, target, wd, glob_pat, ignore_case,
                                           context_lines, max_results)
        if err:
            agent.journal("tool_result", tool="grep", path=rel, pattern=pattern, ok=False, error=err,
                          duration_s=round(time.time() - t0, 2))
            return err
    agent.journal("tool_result", tool="grep", path=rel, pattern=pattern, ok=True,
                  count=len(out), truncated=truncated, duration_s=round(time.time() - t0, 2))
    if not out:
        return f"No matches for /{pattern}/ in {rel}."
    result = "\n".join(out)
    if len(result) > MAX_READ_CHARS:
        result = result[:MAX_READ_CHARS] + f"\n…[truncated at {MAX_READ_CHARS:,} chars; narrow path or pattern]"
        truncated = True
    if truncated:
        result += f"\n[results capped at max_results={max_results}; narrow path, glob, or pattern]"
    return result


def run_view_image(agent: Any, args: dict[str, Any], image_part_fn: Any) -> tuple[str, dict[str, Any] | None]:
    t0 = time.time()
    wd = _workdir(agent)
    target = _resolve_path(wd, args["path"])
    rel = _rel_display(wd, target)
    if not target.exists() or not target.is_file():
        msg = f"view_image: image file not found: {rel}"
        agent.journal("tool_result", tool="view_image", path=rel, ok=False, error=msg,
                      duration_s=round(time.time() - t0, 2))
        return msg, None
    try:
        size = target.stat().st_size
        if size > MAX_IMAGE_BYTES:
            msg = f"view_image: {rel} is too large ({size:,} bytes; limit {MAX_IMAGE_BYTES:,} bytes)"
            agent.journal("tool_result", tool="view_image", path=rel, ok=False, error=msg,
                          duration_s=round(time.time() - t0, 2))
            return msg, None
        data = target.read_bytes()
    except OSError as exc:
        msg = f"view_image: cannot read {rel}: {exc}"
        agent.journal("tool_result", tool="view_image", path=rel, ok=False, error=str(exc),
                      duration_s=round(time.time() - t0, 2))
        return msg, None
    part = image_part_fn(data)
    if part is None:
        msg = f"view_image: {rel} is not a supported image (PNG, JPEG, GIF, or WebP)"
        agent.journal("tool_result", tool="view_image", path=rel, ok=False, error="unsupported image",
                      duration_s=round(time.time() - t0, 2))
        return msg, None
    agent.meta["images"] = agent.meta.get("images", 0) + 1
    agent.journal("tool_result", tool="view_image", path=rel, ok=True, bytes=len(data),
                  duration_s=round(time.time() - t0, 2))
    return f"Attached image {rel} ({len(data):,} bytes) for inspection.", part
