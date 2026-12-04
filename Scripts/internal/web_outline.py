"""Navigation outlines for HTML, CSS, and JavaScript so agents can read slices."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser

WEB_SUFFIXES = {".html", ".css", ".js", ".mjs"}

HTML_LANDMARKS = {"head", "body", "header", "main", "nav", "section", "article",
                  "aside", "footer", "dialog", "template", "script", "style", "form"}
HTML_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "source", "track", "wbr"}
JS_DECLARATION = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
    r"(?P<kind>function\*?|class|const|let|var)\s+(?P<name>[\w$]+)")
JS_SECTION_COMMENT = re.compile(r"^\s*//\s*([A-Z][^\n]{2,80})$")


@dataclass(frozen=True)
class WebEntry:
    start: int
    end: int
    depth: int
    label: str


def _masked(source: str, *, line_comments: bool) -> str:
    """Blank comments and string bodies while keeping newlines and offsets."""
    pattern = r"/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'"
    if line_comments:
        pattern += r"|`(?:\\.|[^`\\])*`|(?<![:\\])//[^\n]*"
    return re.sub(pattern, lambda match: re.sub(r"[^\n]", " ", match.group()), source, flags=re.S)


def _brace_blocks(source: str, *, line_comments: bool) -> list[tuple[int, int, int, int]]:
    """Return (open offset, start line, end line, depth) for every brace block."""
    text = _masked(source, line_comments=line_comments)
    blocks, stack, line = [], [], 1
    for offset, character in enumerate(text):
        if character == "\n":
            line += 1
        elif character == "{":
            stack.append((offset, line))
        elif character == "}" and stack:
            opened, start = stack.pop()
            blocks.append((opened, start, line, len(stack)))
    return sorted(blocks)


def _line_of(source: str, offset: int) -> int:
    return source.count("\n", 0, offset) + 1


def css_outline(source: str) -> list[WebEntry]:
    text = _masked(source, line_comments=False)
    entries = []
    parents: list[tuple[int, int, str]] = []
    for opened, _, end, depth in _brace_blocks(source, line_comments=False):
        if depth > 1:
            continue
        boundary = max(text.rfind("{", 0, opened), text.rfind("}", 0, opened), text.rfind(";", 0, opened))
        prelude_start = boundary + 1
        prelude = " ".join(text[prelude_start:opened].split())
        if not prelude:
            continue
        lead = len(text[prelude_start:opened]) - len(text[prelude_start:opened].lstrip())
        start = _line_of(source, prelude_start + lead)
        if depth == 0:
            parents.append((start, end, prelude))
        else:
            parent = next((label for low, high, label in reversed(parents) if low <= start <= high), None)
            prelude = f"{prelude}  [in {parent}]" if parent else prelude
        entries.append(WebEntry(start, end, depth, prelude))
    return entries


def js_outline(source: str) -> list[WebEntry]:
    """Block-owning declarations at any depth, other declarations near the top, and section comments."""
    masked = _masked(source, line_comments=True)
    blocks = {start: end for _, start, end, _ in _brace_blocks(source, line_comments=True)}
    depths, depth = [], 0
    for line in masked.split("\n"):
        depths.append(depth)
        depth = max(0, depth + line.count("{") - line.count("}"))
    entries = []
    for number, line in enumerate(source.split("\n"), 1):
        depth = depths[number - 1]
        comment = JS_SECTION_COMMENT.match(line)
        if comment and depth <= 1:
            entries.append(WebEntry(number, number, depth, f"// {comment.group(1).strip()}"))
            continue
        match = JS_DECLARATION.match(line)
        if match and (number in blocks or depth <= 1):
            kind = match.group("kind").rstrip("*")
            entries.append(WebEntry(number, blocks.get(number, number), depth, f"{kind} {match.group('name')}"))
    return entries


class _HTMLLandmarks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int, str | None]] = []
        self.entries: list[WebEntry] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in HTML_VOID:
            return
        values = dict(attrs)
        label = None
        inside_svg = any(name == "svg" for name, _, _ in self.stack)
        if not inside_svg and (values.get("id") or tag in HTML_LANDMARKS):
            label = tag + (f"#{values['id']}" if values.get("id") else "")
            if values.get("class") and not values.get("id"):
                label += "." + ".".join(values["class"].split()[:2])
        self.stack.append((tag, self.getpos()[0], label))

    def handle_data(self, data: str) -> None:
        if self.stack and self.stack[-1][0] == "style":
            offset = self.getpos()[0] - 1
            depth = sum(1 for _, _, label in self.stack if label)
            for entry in css_outline(data):
                self.entries.append(WebEntry(entry.start + offset, entry.end + offset,
                                             depth + entry.depth, entry.label))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                for _, start, label in self.stack[index:]:
                    if label:
                        depth = sum(1 for _, _, outer in self.stack[:index] if outer)
                        self.entries.append(WebEntry(start, self.getpos()[0], depth, label))
                del self.stack[index:]
                return


def html_outline(source: str) -> list[WebEntry]:
    parser = _HTMLLandmarks()
    parser.feed(source)
    parser.close()
    return sorted(parser.entries, key=lambda entry: (entry.start, -entry.end))


def web_outline(suffix: str, source: str) -> list[WebEntry]:
    if suffix == ".html":
        return html_outline(source)
    if suffix == ".css":
        return css_outline(source)
    return js_outline(source)
