#!/usr/bin/env python3
"""Check repository documentation for broken local links."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from internal.markdown import heading_slugs, unfenced_lines
from internal.cli import ROOT
from internal.doc_diagnostics import report_failures
SKIP_PARTS = {".git", ".DerivedData", ".tools", ".build", "Generated", "BalanceSweepReports"}


def link_targets(lines: list[str]):
    """Read inline destinations outside fences/code, preserving balanced parentheses."""
    visible = dict(unfenced_lines(lines))
    text = '\n'.join(visible.get(number, '') for number in range(1, len(lines) + 1))
    # Code spans can cross physical lines. Only an equal-length backtick run closes one.
    masked = list(text)
    for paragraph in re.finditer(r'\S.*?(?=\n[ \t]*\n|\Z)', text, re.S):
        runs = list(re.finditer(r'`+', paragraph[0]))
        index = 0
        while index < len(runs):
            opening = runs[index]
            prefix = paragraph[0][:opening.start()]
            escaped = (len(prefix) - len(prefix.rstrip('\\'))) % 2
            closing = None if escaped else next((other for other in range(index + 1, len(runs))
                                                if len(runs[other][0]) == len(opening[0])), None)
            if closing is None:
                index += 1
                continue
            for offset in range(paragraph.start() + opening.start(), paragraph.start() + runs[closing].end()):
                if masked[offset] != '\n':
                    masked[offset] = ' '
            index = closing + 1
    text = ''.join(masked)
    brackets: list[int] = []
    cursor = 0
    while cursor < len(text):
        if text[cursor] == '\\':
            cursor += 2
            continue
        if text[cursor] == '[':
            brackets.append(cursor)
            cursor += 1
            continue
        if text[cursor] != ']' or not brackets:
            cursor += 1
            continue
        opening = brackets.pop()
        if cursor + 1 >= len(text) or text[cursor + 1] != '(':
            cursor += 1
            continue
        start = end = cursor + 2
        while start < len(text) and text[start].isspace():
            start += 1
        end = start
        cursor += 1
        if start < len(text) and text[start] == '<':
            end = text.find('>', start + 1)
            if end < 0:
                continue
            target = text[start + 1:end]
            end += 1
        else:
            depth = 0
            while end < len(text):
                character = text[end]
                if character == '\\' and end + 1 < len(text):
                    end += 2
                    continue
                if character == '(':
                    depth += 1
                elif character == ')':
                    if depth == 0:
                        break
                    depth -= 1
                elif character.isspace():
                    break
                end += 1
            if depth:
                continue
            target = text[start:end]
        if not re.match(r'(?:\s+(?:"[^"\n]*"|\'[^\'\n]*\'|\([^\n]*?\)))?\s*\)', text[end:]):
            continue
        yield text.count('\n', 0, opening) + 1, re.sub(r'\\([!"#$%&\'()*+,\-./:;<=>?@\[\]\\^_`{|}~])', r'\1', target)
        cursor = end + 1


def markdown_files() -> list[Path]:
    """Return tracked and untracked authored Markdown while respecting ignores."""
    if (ROOT / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
            capture_output=True, text=True, check=True,
        )
        return sorted(
            ROOT / name for name in set(result.stdout.split("\0"))
            if name and not SKIP_PARTS.intersection(Path(name).parts) and (ROOT / name).is_file()
        )

    # Keep the checker usable from a source export without a Git metadata
    # directory. The normal repository path above is deliberately narrower.
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if path.is_file() and not SKIP_PARTS.intersection(path.relative_to(ROOT).parts)
    )


def local_links(source: Path):
    """Resolve local destinations for both inbound selection and validation."""
    for line_number, target in link_targets(source.read_text(encoding="utf-8").splitlines()):
        if not target or target.startswith("//") or re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target):
            continue
        path_text, _, fragment = target.partition("#")
        path_text = unquote(path_text.partition("?")[0])
        if path_text.startswith("/"):
            destination = ROOT / path_text.lstrip("/")
        elif path_text:
            destination = source.parent / path_text
        else:
            destination = source
        yield line_number, path_text, destination.resolve(), unquote(fragment)


def broken_links(files: list[Path]) -> list[str]:
    failures: list[str] = []
    slug_cache: dict[Path, set[str]] = {}
    resolved_root = ROOT.resolve()
    for source in files:
        for line_number, path_text, destination, fragment in local_links(source):
            location = f"{source.relative_to(ROOT)}:{line_number}"
            if not destination.exists():
                failures.append(f"{location}: missing link target {path_text}")
                continue
            if not fragment:
                continue
            if destination.is_dir():
                destination = destination / "README.md"
            if destination.suffix != ".md":
                continue
            display = destination.relative_to(resolved_root) if destination.is_relative_to(resolved_root) else destination
            if not destination.is_file():
                failures.append(f"{location}: missing heading target {display}#{fragment}")
                continue
            if destination not in slug_cache:
                slug_cache[destination] = heading_slugs(destination)
            if fragment not in slug_cache[destination]:
                failures.append(f"{location}: missing heading {display}#{fragment}")
    return failures


def affected_documents(files: list[Path], paths: set[Path]) -> list[Path]:
    """Check edited documents and inbound links to changed/deleted targets."""
    affected = set(paths)
    # Git reports individual deleted files, even when their directory disappears.
    for path in paths:
        for parent in path.parents:
            if parent in affected or parent.exists():
                break
            affected.add(parent)

    selected = []
    for source in files:
        if source.resolve() in affected:
            selected.append(source)
            continue
        for _, _, destination, _ in local_links(source):
            if destination in affected or (destination.is_dir() and destination / "README.md" in affected):
                selected.append(source)
                break
    return selected


def main() -> int:
    if sys.argv[1:]:
        print(f"Usage: {Path(sys.argv[0]).name}", file=sys.stderr)
        return 2
    files = markdown_files()
    failures = broken_links(files)
    if failures:
        report_failures("Documentation link checks failed:", failures, root=ROOT)
        return 1
    print(f"Documentation links passed ({len(files)} Markdown files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
