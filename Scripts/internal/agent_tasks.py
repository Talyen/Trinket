"""Small authored concern index: navigation hints, never policy or coverage proof."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

from internal.markdown import headings
from internal.cli import physical_lines
from urllib.parse import unquote


def validate_reference(root: Path, reference: str) -> None:
    name, separator, anchor = reference.partition('#')
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f'reference must stay within the repository: {reference}')
    source = path.read_text()
    if separator and not any(entry.slug == unquote(anchor) for entry in headings(physical_lines(source))):
        raise ValueError(f'missing heading #{anchor} in {name}')


def within(name: str, scopes: list[str]) -> bool:
    return not scopes or any(name == scope or name.startswith(scope + "/") for scope in scopes)


def load_tasks(root: Path) -> list[dict]:
    path = root / "Scripts/config/agent-tasks.json"
    if not path.exists():
        return []
    tasks = json.loads(path.read_text())
    if not isinstance(tasks, list):
        raise ValueError("agent task index must contain a list")
    ids = set()
    checked_references = set()
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get("id"), str) or not task["id"] or task["id"] in ids:
            raise ValueError("agent task IDs must be nonempty and unique")
        ids.add(task["id"])
        if not isinstance(task.get("label"), str) or not task["label"].strip():
            raise ValueError(f"{task['id']}: missing label")
        for field in ("aliases", "symbols", "sources", "tests", "contracts"):
            values = task.get(field)
            if not isinstance(values, list) or not values or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError(f"{task['id']}: {field} must contain nonempty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{task['id']}: duplicate {field}")
        for reference in (*task["sources"], *task["tests"], *task["contracts"]):
            if reference in checked_references:
                continue
            name = reference.partition("#")[0]
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError(f"{task['id']}: index paths must be repository-relative")
            validate_reference(root, reference)
            checked_references.add(reference)
    return tasks


def task_row(task: dict) -> str:
    return f"{task['label']} ({task['id']}): " + shlex.join(
        ["python3", "Scripts/agent-brief.py", "--task", task["id"]])


def find_tasks(root: Path, query: str, scopes: list[str]) -> list[str]:
    return [task_row(task) for task in matching_tasks(root, query, scopes)]


def matching_tasks(root: Path, query: str, scopes: list[str]) -> list[dict]:
    words = set(re.findall(r"\w+", query.casefold()))
    if not words:
        raise ValueError("--task requires a concern name, such as 'Shop purchase'")
    matches = []
    for task in load_tasks(root):
        names = [task["id"], task["label"], *task["aliases"]]
        if not any(words <= set(re.findall(r"\w+", name.casefold())) for name in names):
            continue
        if not any(within(name, scopes) for name in task["sources"]):
            continue
        matches.append(task)
    return matches


def select_task(root: Path, query: str) -> dict:
    matches = matching_tasks(root, query, [])
    matches = [task for task in matches if task['id'].casefold() == query.strip().casefold()] or matches
    if len(matches) != 1:
        choices = ", ".join(task["id"] for task in matches) or "none"
        message = f"--task requires one indexed concern; matches: {choices}."
        if not matches:
            words = set(re.findall(r"\w+", query.casefold()))
            ranked = []
            for task in load_tasks(root):
                score = max(len(words & set(re.findall(r"\w+", name.casefold())))
                            for name in (task['id'], task['label'], *task['aliases']))
                if score:
                    ranked.append((-score, task['id'], task))
            if ranked:
                message += "\nPossible concerns (navigation only; no scope selected):\n" + "\n".join(
                    "  " + task_row(task) for _, _, task in sorted(ranked)[:5])
        raise ValueError(message + "\nList concerns: python3 Scripts/agent-search.py --task --overview")
    return matches[0]


def related_tests(root: Path, symbol: str, source_files: set[str], test_files: set[str], ignore_case: bool) -> set[str]:
    selected = set()
    for task in load_tasks(root):
        matches = any(name.casefold() == symbol.casefold() if ignore_case else name == symbol for name in task["symbols"])
        if matches and source_files.intersection(task["sources"]):
            selected.update(test_files.intersection(task["tests"]))
    return selected


def initial_reference(reference: str) -> str:
    if reference.partition('#')[0] == 'Docs/AgentContext/content-and-manifests.md':
        return reference.partition('#')[0] + '#shared-safeguards'
    if reference in {'Docs/AgentContext/battle-engine.md', 'Docs/AgentContext/persistence.md', 'Docs/AgentContext/swiftui-features.md', 'Docs/AgentContext/battle-runtime.md'}:
        return reference + '#ownership'
    if reference == 'Docs/Platform/Localization.md':
        return reference + '#agent-workflow'
    return reference


def guidance_command(root: Path, task: dict | None, guides: list[str], *, full: bool = False) -> str:
    """Print a stateless batch read; only initial applicable guidance is expanded."""
    command = ['python3', 'Scripts/agent-read.py', '--full']
    references = [reference if full else initial_reference(reference) for reference in guides]
    if not full and 'Docs/AgentContext/swiftui-features.md' in guides:
        references.append('Docs/AgentContext/swiftui-features.md#interaction-constraints')
    for reference in dict.fromkeys([*references, *(task['contracts'] if task else [])]):
        validate_reference(root, reference)
        command.append(reference)
    return shlex.join(command)
