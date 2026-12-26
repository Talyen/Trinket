#!/usr/bin/env python3
"""Token-aware Swift policies used by the shared source-policy gate."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from internal.policy_scan import candidates
from internal.cli import pinned_tool_path

ROOT = Path(__file__).resolve().parents[2]
API_BANS = {
    "NavigationView": "Use NavigationStack instead of NavigationView",
    "ObservableObject": "Use @Observable instead of ObservableObject",
    "@Published": "Use @Observable properties instead of @Published",
    "@StateObject": "Use @Observable + @Environment(Type.self) instead of @StateObject",
    "@EnvironmentObject": "Use @Environment(Type.self) instead of @EnvironmentObject",
    "@ObservedObject": "Use @Bindable / @Environment(Type.self) instead of @ObservedObject",
}
MODIFIER_BANS = {
    "tabItem": "Use Tab(...) + TabView(selection:) instead of .tabItem",
    "tabBarMinimizeBehavior": "Keep the root tab bar fully expanded; omit .tabBarMinimizeBehavior",
}
ON_CHANGE_SINGLE_PARAM_MESSAGE = "Use two-parameter (or zero-parameter) onChange instead of single-parameter onChange"
XCTEST_MESSAGE = "Use Swift Testing instead of XCTest outside TrinketUITests"
REASON_MESSAGE = "swiftlint:disable must include ' - <reason>'"
DISABLE = re.compile(r"^\s*swiftlint:disable\b")
REASON = re.compile(r"\s+-\s+\S")


def is_package_test(path: Path) -> bool:
    return path.parts[0] == "Packages" and "Tests" in path.parts and "TrinketUITests" not in path.parts


def candidate_paths(check: str, paths: list[str], root: Path) -> list[Path]:
    pattern = (
        "|".join([*API_BANS, *MODIFIER_BANS, "onChange", "XCTest", "XCTAssert", "XCTFail", "XCTUnwrap"])
        if check == "api-bans" else "swiftlint:disable"
    )
    globs = ('*.swift', '!**/Generated/**') if check == 'swiftlint-reasons' else ('*.swift',)
    found = candidates(pattern, paths, root, globs=globs)
    return sorted(path for path in found if "Generated" not in path.relative_to(root).parts
                  or is_package_test(path.relative_to(root)))


def formatter_tokens(source: str, root: Path) -> list[dict]:
    pins = (root / "Scripts/tool-versions.env").read_text(encoding="utf-8")
    expected = re.search(r"^SWIFTFORMAT_VERSION=(\S+)$", pins, re.MULTILINE)
    if expected is None:
        raise RuntimeError("SWIFTFORMAT_VERSION is missing from Scripts/tool-versions.env")
    binary = shutil.which('swiftformat', path=pinned_tool_path(root))
    if binary is None:
        raise RuntimeError("SwiftFormat is missing; run ./Scripts/ensure-ci-tools.sh")
    result = subprocess.run(
        [binary, "stdin", "--disable", "all", "--output-tokens", "--quiet", "--cache", "ignore"],
        input=source, capture_output=True, text=True, cwd=root,
    )
    if result.returncode:
        raise RuntimeError(f"SwiftFormat tokenization failed (exit {result.returncode}): {result.stderr.strip()}")
    try:
        payload = json.loads(result.stdout)
        tokens = payload["tokens"]
        if payload["version"] != expected.group(1):
            raise RuntimeError(f"SwiftFormat version mismatch: expected {expected.group(1)}, found {payload['version']}")
        if not isinstance(tokens, list) or any(
            not isinstance(token["type"], str) or not isinstance(token["string"], str)
            or token["type"] == "error" for token in tokens
        ):
            raise ValueError("invalid token stream")
        # The exporter must describe the original source, even around directives.
        if "".join(token["string"] for token in tokens) != source:
            raise ValueError("token export changed the source")
    except (ValueError, KeyError, TypeError) as error:
        raise RuntimeError(f"Invalid SwiftFormat token export: {error}") from error
    return tokens


def _single_param_on_change(code: list[tuple[int, str, str]], index: int) -> bool:
    if index + 1 >= len(code) or code[index + 1][2] != "(":
        return False
    depth = 0
    close_paren = None
    for j in range(index + 1, len(code)):
        text = code[j][2]
        if text == "(":
            depth += 1
        elif text == ")":
            depth -= 1
            if depth == 0:
                close_paren = j
                break
        elif depth == 1 and text == "perform" and j + 1 < len(code) and code[j + 1][2] == ":":
            return True
    if close_paren is None or close_paren + 1 >= len(code) or code[close_paren + 1][2] != "{":
        return False
    cursor = close_paren + 2
    if cursor < len(code) and code[cursor][2] == "[":
        bracket_depth = 0
        while cursor < len(code):
            if code[cursor][2] == "[":
                bracket_depth += 1
            elif code[cursor][2] == "]":
                bracket_depth -= 1
                if bracket_depth == 0:
                    cursor += 1
                    break
            cursor += 1
    header: list[str] = []
    paren_depth = 0
    for j in range(cursor, len(code)):
        text = code[j][2]
        if text in ("{", "}") and paren_depth == 0:
            return False
        if text == "(":
            paren_depth += 1
        elif text == ")":
            paren_depth -= 1
        elif text == "in" and paren_depth == 0:
            if not header:
                return False
            inner = header[1:-1] if len(header) >= 2 and header[0] == "(" and header[-1] == ")" else header
            return "," not in inner
        header.append(text)
    return False


def violations(check: str, tokens: list[dict], path: Path) -> list[tuple[int, str]]:
    findings: list[tuple[int, str]] = []
    package_test = is_package_test(path)
    line = 1
    line_comment: str | None = None
    comment_line = 1
    block_depth = 0
    code: list[tuple[int, str, str]] = []
    for token in tokens:
        kind, text = token["type"], token["string"]
        if kind == "startOfScope" and text == "/*":
            block_depth += 1
        elif kind == "endOfScope" and text == "*/":
            block_depth -= 1
        elif kind == "startOfScope" and text == "//" and block_depth == 0:
            line_comment = ""
            comment_line = line
        elif line_comment is not None and kind != "linebreak":
            line_comment += text

        if check == "api-bans" and not block_depth and line_comment is None:
            if kind not in ("space", "linebreak"):
                code.append((line, kind, text))
            if kind in ("identifier", "keyword"):
                name = text.strip("`")
                if "Generated" not in path.parts and name in API_BANS:
                    findings.append((line, API_BANS[name]))
                if package_test and (name in ("XCTest", "XCTestCase", "XCTFail", "XCTUnwrap") or name.startswith("XCTAssert")):
                    findings.append((line, XCTEST_MESSAGE))

        if kind == "linebreak":
            if check == "swiftlint-reasons" and line_comment is not None and DISABLE.match(line_comment) and not REASON.search(line_comment):
                findings.append((comment_line, REASON_MESSAGE))
            line_comment = None
            line += 1
    if check == "swiftlint-reasons" and line_comment is not None and DISABLE.match(line_comment) and not REASON.search(line_comment):
        findings.append((comment_line, REASON_MESSAGE))
    if check == "api-bans" and "Generated" not in path.parts:
        for index, (tok_line, kind, text) in enumerate(code):
            if kind != "identifier" or index == 0 or code[index - 1][2] != ".":
                continue
            name = text.strip("`")
            if name in MODIFIER_BANS:
                findings.append((tok_line, MODIFIER_BANS[name]))
            elif name == "onChange" and _single_param_on_change(code, index):
                findings.append((tok_line, ON_CHANGE_SINGLE_PARAM_MESSAGE))
    return sorted(set(findings))
