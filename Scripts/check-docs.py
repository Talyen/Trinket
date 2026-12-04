#!/usr/bin/env python3
"""Check repository documentation for broken local links and known drift."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from internal.cli import ROOT, load_sibling
from internal.doc_diagnostics import report_failures
from internal.change_routing import guidance_references
from internal.agent_tasks import load_tasks, validate_reference


_check_links = load_sibling("check_links", "check-links.py")
_check_testplan_sync = load_sibling("check_testplan_sync", "check-testplan-sync.py")
_check_plans = load_sibling("check_plans", "check-plans.py")

TEST_SUITE_DECL = re.compile(
    r"\b(?:final\s+)?(?:struct|class|actor|enum)\s+([A-Za-z][A-Za-z0-9_]*Tests)\b"
)


def test_suite_names() -> set[str]:
    """Index existing test suite files and declared *Tests types."""
    names: set[str] = set()
    for swift in (ROOT / "Packages").glob("*/Tests/**/*.swift"):
        text = swift.read_text(encoding="utf-8", errors="replace")
        names.update(TEST_SUITE_DECL.findall(text))
        if swift.stem.endswith("Tests"):
            names.add(swift.stem)
    for tests_dir in (ROOT / "Packages").glob("*/Tests/*"):
        if tests_dir.is_dir():
            names.add(tests_dir.name)
    return names


def proposal_evidence_failures(path: Path) -> list[str]:
    """Resolve each proposal's primary identifier in the file its evidence links to."""
    failures: list[str] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        columns = [column.strip() for column in line.strip("|").split("|")]
        if len(columns) < 3 or columns[0] == "Owning audit" or columns[0].startswith("---"):
            continue
        evidence = columns[2]
        symbol = re.match(r"^\[`([A-Za-z_][A-Za-z0-9_]*)`\]\(", evidence)
        target = next(_check_links.link_targets([evidence]), None)
        location = f"{path.relative_to(ROOT)}:{line_number}"
        if not symbol or not target:
            failures.append(f"{location}: primary evidence must link a code identifier to its source file")
            continue
        source = (path.parent / unquote(target[1])).resolve()
        if not source.is_relative_to(ROOT) or not source.is_file():
            failures.append(f"{location}: missing repository source file {target[1]}")
            continue
        if source.suffix.lower() == ".md":
            failures.append(f"{location}: primary evidence must cite source code")
            continue
        if (ROOT / ".git").exists():
            ignored = subprocess.run(["git", "check-ignore", "-q", "--", str(source)], cwd=ROOT)
            if ignored.returncode != 1:
                failures.append(f"{location}: cannot verify {target[1]} as a nonignored source file")
                continue
        identifier = symbol[1]
        try:
            contents = source.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            failures.append(f"{location}: cannot read {target[1]} as source: {error}")
            continue
        if not re.search(rf"\b{identifier}\b", contents):
            failures.append(f"{location}: {source.relative_to(ROOT)} does not contain {identifier!r}")
    return failures


AUDIT_GUIDE_PATTERN = re.compile(r"^(\d{2})_[A-Za-z0-9]+\.md$")
AUDIT_RETIRED_NUMBERS = {"05", "08", "11"}


def audit_inventory_failures() -> list[str]:
    """Keep the audit ownership table, guide files, and retired numbers consistent."""
    audits_dir = ROOT / "Docs" / "Audits"
    failures: list[str] = []
    guides: dict[str, str] = {}
    if audits_dir.is_dir():
        for path in sorted(audits_dir.glob("[0-9][0-9]_*.md")):
            match = AUDIT_GUIDE_PATTERN.match(path.name)
            if match:
                guides[path.name] = match.group(1)
    linked: set[str] = set()
    readme = audits_dir / "README.md"
    if readme.is_file():
        in_ownership = False
        for line in readme.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                if stripped == "## Ownership":
                    in_ownership = True
                elif in_ownership:
                    break
                continue
            if not in_ownership:
                continue
            for _, target in _check_links.link_targets([line]):
                if "/" not in target and AUDIT_GUIDE_PATTERN.match(Path(target).name):
                    linked.add(Path(target).name)
    for name in sorted(set(guides) - linked):
        failures.append(
            f"Docs/Audits/{name}: guide is not listed in the Docs/Audits/README.md ownership table"
        )
    for name in sorted(linked - set(guides)):
        failures.append(
            f"Docs/Audits/README.md: ownership table links {name}, which does not exist"
        )
    for name, number in sorted(guides.items()):
        if number in AUDIT_RETIRED_NUMBERS:
            failures.append(f"Docs/Audits/{name}: reuses retired audit number {number}")
        lines = (audits_dir / name).read_text(encoding="utf-8").splitlines()
        heading = next((line for line in lines if line.startswith("# ")), "")
        if not heading.startswith(f"# {number}."):
            failures.append(
                f"Docs/Audits/{name}: top heading does not start with '# {number}.'"
            )
    return failures


def structural_checks(
    files: list[Path], *, final: bool = False, keep_plan: bool = False,
    paths: set[Path] | None = None, closure_paths: set[Path] | None = None,
) -> list[str]:
    failures: list[str] = []
    relative = {path.relative_to(ROOT) for path in files}
    changed = None if paths is None else {path.relative_to(ROOT).as_posix() for path in paths}

    def touches(*prefixes: str) -> bool:
        return changed is None or any(name == prefix or name.startswith(prefix.rstrip('/') + '/')
                                      for name in changed for prefix in prefixes)

    for manifest in sorted((ROOT / "Packages").glob("*/Package.swift")):
        package = manifest.parent.relative_to(ROOT)
        if not touches(package.as_posix()):
            continue
        if package / "README.md" not in relative and package / "AGENTS.md" not in relative:
            failures.append(f"{package}: package has neither README.md nor AGENTS.md")

    ui_plans = [f'{suite}.xctestplan' for suite in _check_testplan_sync.SUITES]
    if touches(*ui_plans, 'TrinketUITests',
               'Scripts/config/ui-tests.tsv', 'Scripts/check-testplan-sync.py',
               'Scripts/internal/ui_registration.py', '.github/workflows'):
        failures.extend(_check_testplan_sync.testplan_failures())

    # A guide can cite another package's suites. A changed Swift test can
    # invalidate any guide, while unrelated edits need no suite inventory.
    test_sources_changed = changed is None or any(
        re.match(r"^Packages/[^/]+/Tests/.+\.swift$", name) for name in changed
    )
    test_guides = [
        guide for guide in sorted((ROOT / "Packages").glob("*/Tests/README.md"))
        if test_sources_changed or guide in paths
    ]
    suites = test_suite_names() if test_guides else set()
    for tests_readme in test_guides:
        text = tests_readme.read_text(encoding="utf-8")
        for name in set(re.findall(r"`([A-Za-z][A-Za-z0-9_*]*Tests)`", text)):
            if "*" not in name and name not in suites:
                failures.append(
                    f"{tests_readme.relative_to(ROOT)}: referenced suite {name} does not exist "
                    "under any Packages/*/Tests directory"
                )

    references = guidance_references()
    try:
        references.update(reference for task in load_tasks(ROOT) for reference in task['contracts'])
        for reference in sorted(references):
            if not touches('Scripts/internal/change_routing.py', 'Scripts/internal/agent_tasks.py',
                           'Scripts/config/agent-tasks.json', reference.partition('#')[0]):
                continue
            validate_reference(ROOT, reference)
    except (OSError, ValueError) as error:
        failures.append(f'Guidance routing: {error}')

    failures.extend(_check_plans.plan_failures(files, final=final, keep_plan=keep_plan,
                                             paths=paths if paths is not None else closure_paths,
                                             scoped=paths is not None))
    if touches('Docs/Audits'):
        failures.extend(audit_inventory_failures())
    return failures


def main() -> int:
    args = _check_plans.parse_arguments(__doc__)
    files = _check_links.markdown_files()
    paths = None if os.environ.get('GITHUB_ACTIONS') == 'true' else args.paths
    # Changes to the checker itself need its full consistency surface. Hosted
    # and unscoped invocations also retain the full repository gate.
    checker_inputs = {'Scripts/check-docs.py', 'Scripts/check-links.py', 'Scripts/check-plans.py',
                      'Scripts/internal/markdown.py', 'Scripts/internal/doc_diagnostics.py'}
    if paths is not None and any((ROOT / name).resolve() in paths for name in checker_inputs):
        paths = None
    selected = files if paths is None else _check_links.affected_documents(files, paths)
    _check_plans.DOC_WARNINGS.clear()
    failures = _check_links.broken_links(selected) + structural_checks(
        files, final=args.final, keep_plan=args.keep_plan, paths=paths, closure_paths=args.paths,
    )
    proposals = ROOT / "Docs/Audits/Proposals.md"
    if proposals in selected:
        failures.extend(proposal_evidence_failures(proposals))
    if failures:
        report_failures("Documentation checks failed:", failures, root=ROOT)
        return 1
    print(f"Documentation checks passed ({len(selected)} Markdown files; {'full repository' if paths is None else 'affected inputs and inbound links'}).")
    for warning in _check_plans.DOC_WARNINGS:
        print(f"Warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
