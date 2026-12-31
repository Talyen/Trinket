#!/usr/bin/env python3
"""Select audited leaf-script regression families; unknown/shared inputs run all."""

from __future__ import annotations

import argparse
from fnmatch import fnmatchcase
from pathlib import Path

from internal.cli import ROOT, validate_repo_paths

# Explicit full-suite exceptions take precedence over the ownership registry.
# test_script_selection.py requires every other Scripts/ leaf to have an owner.
INTENTIONALLY_UNMAPPED = {
    "Scripts/internal/cli.py": "shared CLI and file helpers; a narrow route would miss consumers",
    "Scripts/Tests/script_test_support.py": "shared fixtures used across regression suites",
    "Scripts/test-scripts.sh": "the runner itself; self-hosted, always full suite",
    "Scripts/config/script-regressions.tsv": "shared regression ownership; verify all consumers",
    ".github/workflows/tests.yml": "shared test orchestration; declared consumers cannot narrow its coverage",
}
# Product inputs have their own handoff gates. A regression may still claim one
# explicitly in the registry, which takes precedence over this exclusion.
PRODUCT_ROOTS = frozenset({
    "Packages", "Trinket", "TrinketUITests", "ContentManifest", "ArtManifest",
    "MusicManifest", "SoundManifest", "Raw Assets", "AssetSources",
    "StoreKit", "Performance",
})
REGISTRY = "Scripts/config/script-regressions.tsv"


def regression_routes(root: Path = ROOT) -> dict[str, set[str]]:
    """Read the shared dependency registry without importing test modules."""
    routes: dict[str, set[str]] = {}
    try:
        for number, line in enumerate((root / REGISTRY).read_text().splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            columns = line.split("\t")
            if len(columns) != 2:
                raise ValueError(f"line {number}: expected input and suites separated by one tab")
            owner, names = columns
            if (not owner or owner != owner.strip() or Path(owner).is_absolute()
                    or ".." in Path(owner).parts or (root / owner).is_dir()):
                raise ValueError(f"line {number}: invalid input path: {owner!r}")
            if owner in routes:
                raise ValueError(f"line {number}: duplicate input: {owner}")
            modules = names.split(",")
            if len(modules) != len(set(modules)) or any(
                Path(name).name != name or name != name.strip() or not (
                    name.startswith("test") and name.endswith(".py")
                    or name.startswith("test-") and name.endswith(".sh")
                ) for name in modules
            ):
                raise ValueError(f"line {number}: expected unique test suite basenames")
            routes[owner] = {f"Scripts/Tests/{name}" for name in modules}
    except (OSError, ValueError) as error:
        raise ValueError(f"{REGISTRY}: invalid test ownership: {error}") from error
    return routes


def select_tests(paths: list[str], root: Path = ROOT) -> list[str]:
    available = sorted(
        path.relative_to(root).as_posix()
        for path in (root / "Scripts/Tests").iterdir()
        if path.is_file() and (
            (path.name.startswith("test") and path.suffix == ".py")
            or (path.name.startswith("test-") and path.suffix == ".sh")
        )
    )
    if not paths:
        return available
    # Validate the complete scope before a full-suite fallback can short-circuit it.
    paths = [Path(path).as_posix() for path in paths]
    if any(Path(path).is_absolute() for path in paths):
        raise ValueError("--paths requires repository-relative files")
    validate_repo_paths(paths, root)
    exact = {}
    globs = {}
    for owner, suites in regression_routes(root).items():
        if any(symbol in owner for symbol in "*?["):
            globs[owner] = suites
        else:
            exact[owner] = suites
    available_set = set(available)
    selected: set[str] = set()
    for path in paths:
        if path.endswith(".md"):
            continue
        if path in INTENTIONALLY_UNMAPPED:
            return available
        # Editing a regression module runs just itself.
        if path in available_set:
            selected.add(path)
            continue
        suites = set(exact.get(path, ()))
        for pattern, consumers in globs.items():
            if fnmatchcase(path, pattern):
                suites.update(consumers)
        if suites:
            selected.update(suites)
        elif path.partition("/")[0] not in PRODUCT_ROOTS:
            return available
    missing = selected - available_set
    if missing:
        raise ValueError(f"selected regression modules are missing: {', '.join(sorted(missing))}")
    return sorted(selected)


# These suites run on Linux for every push. Newly added suites stay with the
# weekly and manual Mac job until their portability has been checked.
PORTABLE = frozenset(f'Scripts/Tests/test_{name}.py' for name in (
    'codegen_abilities', 'codegen_common', 'codegen_homestead', 'codegen_stages',
    'codegen_talents', 'codegen_triggers', 'localization', 'localization_content_inventory',
    'agent_diff', 'build_size',
    'check_unused_assets', 'ci_balance_sweep', 'content_boundary_regressions',
    'diagnostic_retention', 'exhaustive_report_regressions', 'full_ui', 'package_diagnostics',
    'playthrough_sweep', 'retired_releases', 'shared_build_lease',
    'storage_report', 'ui_stability', 'verification_policy', 'worktree_retention', 'profile_device',
    'aggregate_performance', 'build_symbols', 'cache_footprint', 'marketing',
    'ci_capabilities', 'ci_effort', 'ci_path_filter', 'ci_xcode', 'compare_performance',
    'evidence_audit', 'profile_exports', 'profile_inventory', 'release_notes_user',
    'build_metadata', 'build_source_times', 'internal_cli', 'test_timing',
    'performance_scenarios', 'ui_registration', 'tooling_evidence',
    'agent_callers', 'agent_context', 'agent_integration', 'agent_read', 'agent_search',
    'asset_library', 'audit_tooling_regressions', 'balance_report_retention',
    'build_artifacts', 'build_process', 'ci_build_scripts', 'ci_gate_scripts',
    'ci_handoff_routing', 'ci_improvements', 'ci_retry', 'ci_session_scripts',
    'ci_simulator_services', 'content_codegen', 'content_inspect', 'deploy_verification',
    'documentation', 'expiring_evidence', 'failure_diagnostics', 'git_safety', 'inspection',
    'launch_trailer', 'media_asset_scripts', 'output_retention', 'player_coverage',
    'policy_scripts', 'pre_push', 'press_kit', 'project_generation', 'release_retention',
    'resource_lease', 'script_selection', 'simulator_idle_cleanup', 'swift_invariants',
    'swift_style_policy', 'testflight', 'ui_policy', 'worktree_storage',
)) | {'Scripts/Tests/test-lib-args.sh', 'Scripts/Tests/test-lib-tempdir.sh'}
# Portable suites whose macOS-only cases skip on Linux also run on the Mac.
APPLE_CASES = frozenset({'Scripts/Tests/test_agent_integration.py'})


def partition(suites: list[str], platform: str) -> list[str]:
    if platform == 'all':
        return suites
    if missing := PORTABLE.difference(suites):
        raise ValueError(f'Missing portable suites: {sorted(missing)}')
    if platform == 'linux':
        return [path for path in suites if path in PORTABLE]
    return [path for path in suites if path not in PORTABLE or path in APPLE_CASES]


def shard(suites: list[str], index: int, count: int, root: Path = ROOT) -> list[str]:
    """Return one disjoint part, balancing source size as a stable stand-in for runtime."""
    if not 1 <= index <= count:
        raise ValueError('--shard requires INDEX/COUNT with 1 <= INDEX <= COUNT')
    parts: list[list[str]] = [[] for _ in range(count)]
    sizes = [0] * count
    for size, suite in sorted(((root / suite).stat().st_size, suite) for suite in suites)[::-1]:
        lightest = sizes.index(min(sizes))
        parts[lightest].append(suite)
        sizes[lightest] += size
    return sorted(parts[index - 1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="+", default=[])
    parser.add_argument('--platform', choices=('all', 'macos', 'linux'), default='all')
    parser.add_argument('--shard', default='1/1', metavar='INDEX/COUNT')
    args = parser.parse_args()
    try:
        index, _, count = args.shard.partition('/')
        suites = partition(select_tests(args.paths), args.platform)
        print("\n".join(shard(suites, int(index), int(count))))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
