#!/usr/bin/env python3
"""Check execution-plan lifecycle under Docs/Plans/."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, timedelta
from pathlib import Path

from internal.cli import ROOT, load_sibling, validate_repo_paths

PLAN_STATUSES = {"active", "blocked", "complete", "cancelled"}
ARCHIVED_PLAN_STATUSES = {"complete", "cancelled"}
PLAN_WARNING_DAYS = 3
DOC_WARNINGS: list[str] = []


def declares_execution_plan(path: Path) -> bool:
    """True when the file carries execution-plan front matter.

    Only the front-matter block is inspected (bounded read): a prose mention
    of the marker elsewhere must not flag a documentation page, and the full
    text is never loaded for this scan.
    """
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            first = handle.readline().strip()
            if first != "---":
                return False
            # Cap the scan well above real front matter (~7 lines) so a
            # ---led document without a closing fence cannot turn this into
            # a full-text read.
            for _ in range(40):
                line = handle.readline()
                if not line:
                    return False
                stripped = line.strip()
                if stripped == "---":
                    return False
                if re.fullmatch(r"type:[ \t]*execution-plan", stripped):
                    return True
            return False
    except OSError:
        return False


def plan_metadata(path: Path) -> tuple[dict[str, str], list[str]]:
    """Parse the deliberately small plan front matter without a YAML dependency."""
    lines = path.read_text(encoding="utf-8").splitlines()
    errors: list[str] = []
    if not lines or lines[0].strip() != "---":
        return {}, ["missing front matter"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return {}, ["front matter is not closed"]
    metadata: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        match = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*):[ \t]*(.+)", line)
        if match is None:
            errors.append(f"invalid metadata line {line!r}")
            continue
        key, value = match.groups()
        if key in metadata:
            errors.append(f"duplicate {key}")
        metadata[key] = value.strip()
    for key in ("type", "status", "created", "updated", "expires"):
        if not metadata.get(key):
            errors.append(f"missing {key}")
    if metadata.get("type") and metadata["type"] != "execution-plan":
        errors.append("type must be execution-plan")
    status = metadata.get("status", "")
    if status and status not in PLAN_STATUSES:
        errors.append(f"status must be one of {', '.join(sorted(PLAN_STATUSES))}")
    if status == "blocked" and not metadata.get("reason"):
        errors.append("blocked plans require reason")
    parsed_dates: dict[str, date] = {}
    for key in ("created", "updated", "expires"):
        value = metadata.get(key, "")
        if not value:
            continue
        try:
            parsed_dates[key] = date.fromisoformat(value)
        except ValueError:
            errors.append(f"{key} must be an ISO date")
    if parsed_dates.get("created") and parsed_dates.get("updated") and parsed_dates["updated"] < parsed_dates["created"]:
        errors.append("updated must not precede created")
    if (
        status not in ARCHIVED_PLAN_STATUSES
        and parsed_dates.get("created")
        and parsed_dates.get("expires")
        and parsed_dates["expires"] <= parsed_dates["created"]
    ):
        errors.append("expires must be later than created")
    return metadata, errors


def plan_failures(
    files: list[Path], *, final: bool = False, keep_plan: bool = False,
    paths: set[Path] | None = None, scoped: bool = False,
) -> list[str]:
    failures: list[str] = []
    plans_dir = ROOT / "Docs" / "Plans"
    parallel_plan_paths = sorted((ROOT / ".agents" / "plans").glob("*.md"))
    if scoped and paths is not None:
        files = [path for path in files if path.resolve() in paths]
    parallel_plan_paths.extend(
        path
        for path in files
        if path.is_file()
        and path.parent != plans_dir
        and declares_execution_plan(path)
    )
    for path in sorted(set(parallel_plan_paths)):
        if scoped and paths is not None and path.resolve() not in paths:
            continue
        failures.append(
            f"{path.relative_to(ROOT)}: execution plans are allowed only directly under Docs/Plans/"
        )
    active_plans = 0
    plan_paths = sorted(plans_dir.glob("*.md"))
    for plan_path in plan_paths:
        if plan_path.name == "README.md":
            continue
        if scoped and paths is not None and plan_path.resolve() not in paths:
            continue
        metadata, errors = plan_metadata(plan_path)
        relative_plan = plan_path.relative_to(ROOT)
        if errors:
            failures.append(f"{relative_plan}: " + "; ".join(errors))
            continue
        status = metadata["status"]
        if status in ARCHIVED_PLAN_STATUSES:
            failures.append(
                f"{relative_plan}: {status} plans must be deleted after updating canonical owners"
            )
            continue
        expires = date.fromisoformat(metadata["expires"])
        today = date.today()
        if expires <= today:
            DOC_WARNINGS.append(
                f"{relative_plan}: {status} plan expired on {expires}; review its disposition when resuming this work"
            )
        elif expires <= today + timedelta(days=PLAN_WARNING_DAYS):
            DOC_WARNINGS.append(
                f"{relative_plan}: {status} plan expires on {expires}; review its disposition when resuming this work"
            )
        if status == "active":
            active_plans += 1
            if final and not keep_plan and (paths is None or plan_path.resolve() in paths):
                failures.append(
                    f"{relative_plan}: active plan remains at final handoff; update canonical owners and delete it, or pass --keep-plan"
                )
    if active_plans > 3:
        DOC_WARNINGS.append(f"Docs/Plans/: {active_plans} active plans are present")
    return failures


def parse_arguments(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--final", action="store_true", help="require active plans in scope to be closed")
    parser.add_argument("--keep-plan", action="store_true", help="allow intentionally unfinished active plans")
    parser.add_argument("--paths", nargs="+", help="repository file scope (check-docs scopes dependencies; check-plans scopes final closure)")
    args = parser.parse_args()
    if args.paths is not None:
        try:
            validated = validate_repo_paths(args.paths)
        except ValueError as error:
            parser.error(str(error))
        args.paths = {(ROOT / value).resolve() for value in validated}
    return args


def main() -> int:
    args = parse_arguments(__doc__)
    check_links = load_sibling("check_links", "check-links.py")

    DOC_WARNINGS.clear()
    files = check_links.markdown_files()
    failures = plan_failures(files, final=args.final, keep_plan=args.keep_plan, paths=args.paths)
    if failures:
        print("Execution plan checks failed:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    print(f"Execution plan checks passed ({len(files)} Markdown files).")
    for warning in DOC_WARNINGS:
        print(f"Warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
