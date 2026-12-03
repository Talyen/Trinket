"""Markdown heading ranges shared by documentation links and focused reads."""

from __future__ import annotations

import re
from html import unescape
from dataclasses import dataclass
from pathlib import Path

from internal.cli import physical_lines

HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)(?:\s+#+)?\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def unfenced_lines(lines: list[str]):
    fence = ""
    for number, line in enumerate(lines, 1):
        match = FENCE.match(line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip():
                fence = ""
            continue
        if match and not (match[1][0] == "`" and "`" in match[2]):
            fence = match[1]
            continue
        yield number, line


def github_slug(heading: str) -> str:
    # Slugs are based on the rendered heading text, not link destinations or
    # formatting markup. Preserve literal underscores inside identifiers.
    text = re.sub(r'!?\[([^\]]+)\]\([^)]*\)', r'\1', heading)
    text = re.sub(r'<[^>]*>', '', text)
    text = re.sub(r'(?<!\w)(_+)(\S(?:.*?\S)?)\1(?!\w)', r'\2', text)
    text = unescape(text).strip().lower()
    return re.sub(r'[^\w -]', '', text, flags=re.UNICODE).replace(' ', '-')


@dataclass
class Heading:
    title: str
    slug: str
    level: int
    start: int
    end: int
    parents: tuple[int, ...]


def headings(lines: list[str]) -> list[Heading]:
    result: list[Heading] = []
    stack: list[int] = []
    used: set[str] = set()
    for number, line in unfenced_lines(lines):
        match = HEADING.match(line)
        if match is None:
            continue
        level, title = len(match[1]), match[2]
        while stack and result[stack[-1]].level >= level:
            result[stack.pop()].end = number - 1
        base = github_slug(title)
        slug, suffix = base, 0
        while slug in used:
            suffix += 1
            slug = f"{base}-{suffix}"
        used.add(slug)
        result.append(Heading(title, slug, level, number, len(lines), tuple(stack)))
        stack.append(len(result) - 1)
    return result


def heading_slugs(path: Path) -> set[str]:
    return {heading.slug for heading in headings(physical_lines(path.read_text(encoding="utf-8")))}
