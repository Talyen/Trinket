#!/usr/bin/env python3
"""CI path filter against the GitHub compare API (no full checkout).

Push workflows cannot use dorny/paths-filter REST mode (that is PR-only).
This script lists files via compare/{before}...{sha} and writes GITHUB_OUTPUT.
"""

from __future__ import annotations

import base64
import hashlib
from collections.abc import Callable
import re
import functools
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


from internal.path_matching import glob_match
from internal.source_ownership import build_inputs, generated_paths

Z40 = "0000000000000000000000000000000000000000"

CODE_INCLUDES = (
    "Trinket/**",
    "Packages/**",
    "TrinketUITests/**",
    "project.yml",
    "Trinket.xcodeproj/**",
    "*.xctestplan",
)
# Build/test/generate scripts must still run macos jobs; lint/CI glue stays infra.
CODE_SCRIPT_INCLUDES = (
    "Scripts/setup-ci-xcode.py",
    "Scripts/internal/ci_simulator_services.py",
    "Scripts/internal/ci_capabilities.py",
    "Scripts/ci-test-capability.py",
    "Scripts/config/ci-xcode.json",
    "Scripts/build.sh",
    "Scripts/build-metadata.py",
    "Scripts/build-source-times.py",
    "Scripts/native-test-results.py",
    "Scripts/internal/cli.py",
    "Scripts/internal/path_matching.py",
    "Scripts/internal/source_ownership.py",
    "Scripts/config/generated-paths.tsv",
    "Scripts/restore-ci-test-products.sh",
    "Scripts/build-*.sh",
    "Scripts/build-for-testing.sh",
    "Scripts/build-freshness.sh",
    "Scripts/test.sh",
    "Scripts/phase-timing.py",
    "Scripts/ci_ui_retry.py",
    ".github/actions/package-cache/**",
    "Scripts/test-*.sh",
    "Scripts/generate.sh",
    "Scripts/ensure-simulator.sh",
    "Scripts/stage-ci-*.sh",
    "Scripts/prune-*.sh",
    "Scripts/run-env.sh",
    "Scripts/xcode-runner.sh",
    "Scripts/ci-path-filter.py",
    "Scripts/lib/**",
    ".github/actions/setup-trinket/**",
    ".github/actions/checkout-trinket/**",
    ".github/actions/restore-and-build/**",
    ".github/actions/build-cache-key/**",
    ".github/actions/test-job/**",
    ".github/workflows/tests.yml",
    ".github/workflows/ci.yml",
)
CODE_EXCLUDES = ("**/*.md",)
INFRA_INCLUDES = (
    "Scripts/**",
    ".githooks/**",
    ".github/actions/**",
    ".github/workflows/**",
    ".swiftlint.yml",
    ".swiftformat",
    "cliff.toml",
)
INFRA_EXCLUDES = ("Scripts/**/*.md",)


@functools.cache
def configured_inputs() -> dict[str, tuple[str, ...]]:
    # The API-only job downloads these literal registries beside this script.
    return build_inputs(Path(__file__).resolve().parent)


def generation_inputs() -> tuple[tuple[str, ...], ...]:
    parsed = configured_inputs()
    return tuple(parsed[name] for name in (
        'TRINKET_CONTENT_GENERATION_INPUTS', 'TRINKET_ASSET_GENERATION_INPUTS', 'TRINKET_PROJECT_GENERATION_INPUTS',
    ))


def is_generation_input(path: str, inputs: tuple[str, ...]) -> bool:
    return any(glob_match(path, entry) or path.startswith(entry + "/") for entry in inputs)


def matches_any(path: str, patterns: tuple[str, ...]) -> bool:
    return any(glob_match(path, pattern) for pattern in patterns)


def is_code_path(path: str) -> bool:
    if matches_any(path, CODE_EXCLUDES):
        return False
    content_inputs, asset_inputs, project_inputs = generation_inputs()
    return (matches_any(path, CODE_INCLUDES) or matches_any(path, CODE_SCRIPT_INCLUDES)
            or is_generation_input(path, content_inputs + asset_inputs + project_inputs))


SMOKE_INCLUDES = (
    "Scripts/internal/ci_simulator_services.py",
    "Scripts/internal/ci_capabilities.py",
    "Scripts/ci-test-capability.py",
    "Scripts/ci-ui-profile.py",
    ".github/actions/setup-functional-ui/**",
    "Scripts/setup-ci-xcode.py",
    "Scripts/config/ci-xcode.json",
    "Trinket/**",
    "TrinketUITests/**",
    "Packages/TrinketBattleFeature/**",
    "Packages/TrinketFeatureSupport/**",
    "Packages/TrinketDesignSystem/**",
    "StoreKit/**",
    "project.yml",
    "Smoke.xctestplan",
    "FullUI.xctestplan",
    "Scripts/build-for-testing.sh",
    # Package lanes do not exercise the app cache or publish UI test products.
    "Scripts/build-freshness.sh",
    "Scripts/build-metadata.py",
    "Scripts/build-source-times.py",
    "Scripts/internal/cli.py",
    "Scripts/internal/path_matching.py",
    "Scripts/internal/source_ownership.py",
    "Scripts/config/generated-paths.tsv",
    "Scripts/build-inputs.env",
    "Scripts/stage-ci-test-artifact.sh",
    "Scripts/prune-derived-data-cache.sh",
    "Scripts/test.sh",
    "Scripts/ensure-simulator.sh",
    "Scripts/run-env.sh",
    "Scripts/xcode-runner.sh",
    "Scripts/ci-path-filter.py",
    "Scripts/lib/app-build.sh",
    "Scripts/lib/simctl.sh",
    "Scripts/lib/slots.sh",
    ".github/actions/setup-trinket/**",
    ".github/actions/checkout-trinket/**",
    ".github/actions/restore-and-build/**",
    ".github/actions/build-cache-key/**",
    ".github/actions/test-job/**",
    ".github/workflows/tests.yml",
    ".github/workflows/ci.yml",
)
SMOKE_EXCLUDES = ("**/*.md", "TrinketUITests/Performance/**", "TrinketUITests/Profiles/**", "TrinketUITests/Soak/**")


def is_infra_path(path: str) -> bool:
    return matches_any(path, INFRA_INCLUDES) and not matches_any(path, INFRA_EXCLUDES)


def is_smoke_path(path: str) -> bool:
    if matches_any(path, SMOKE_EXCLUDES):
        return False
    return matches_any(path, SMOKE_INCLUDES)


@functools.cache
def asset_outputs() -> tuple[str, ...]:
    return generated_paths(Path(__file__).resolve().parent, ('asset',))


def is_asset_path(path: str) -> bool:
    _, asset_inputs, _ = generation_inputs()
    return not path.endswith(".md") and is_generation_input(path, asset_inputs + asset_outputs())


def classify(paths: list[str]) -> tuple[bool, bool, bool]:
    return (
        any(is_code_path(p) for p in paths),
        any(is_asset_path(p) for p in paths),
        any(is_infra_path(p) for p in paths),
    )


def needs_smoke(paths: list[str]) -> bool:
    return any(is_smoke_path(p) for p in paths)


PORTABLE_CORE = ('BattleGoldFlow', 'CombatantProgression', 'EnemyPowerCurve', 'ExperienceScaling',
                 'ItemSlot', 'SaturatedArithmetic', 'SeededRandomNumberGenerator',
                 'CoreValueTypes', 'EffectModel', 'TalentModels')


def portable_tests_only(paths: list[str]) -> bool:
    files = {f"Packages/TrinketCore/Tests/TrinketCoreTests/{name}Tests.swift" for name in PORTABLE_CORE}
    changed = {path for path in paths if not path.endswith(".md")}
    return bool(changed) and changed <= files


SHARDS = {
    "Engine": ["BattleEngine"],
    "Core": ["TrinketCore"],
    "Persistence": ["TrinketPersistence"],
    "State": ["TrinketAppState"],
    "Content": ["TrinketContent", "TrinketDesignSystem"],
    "Support": ["TrinketFeatureSupport"],
    "Battle": ["TrinketBattleFeature"],
}

# Consolidated CI shards: pure-Swift logic runs on Linux, and all iOS-only
# packages share one simulator runner to avoid Mac runner starvation.
VERIFIED_SHARDS = {
    "Logic": ["BattleEngine", "TrinketCore", "TrinketContent"],
    "iOS": [
        "TrinketPersistence",
        "TrinketDesignSystem",
        "TrinketFeatureSupport",
        "TrinketBattleFeature",
        "TrinketAppState",
    ],
}


# Reviewed static layouts keep Tests private and shared support under Sources.
# Update only after reviewing target/input ownership; never refresh automatically.
REVIEWED_MANIFESTS = {
    "BattleEngine": "4ca9c6872ba881291a2bfa9250c6aca7302ac2cd2b217557450e1a7352c738ca",
    "TrinketAppState": "e026c7900401372251274797db498c63362187ea3e5afc70b04948721d3e9d62",
    "TrinketBattleFeature": "46eaca06c824d132825f3200f217d9785af3343d1a6d5855e18d1e546bc0adde",
    "TrinketContent": "83b90d1a12ce676a77c1abe98c8e46d4a1f01e3055b86d13b105d6460261862e",
    "TrinketCore": "d6cc7e7d5f85ca06b22e2c121822620d8d904277f21b71b4e53fd4d025360018",
    "TrinketDesignSystem": "bc4e863150cdbef2d07298a9269985b16b0198bda6ae6e5c1c15825f6cdbd35d",
    "TrinketFeatureSupport": "848545ef78f4f1ae2599ece09989a4cdd0dac4890fecceb6b0cfdd17ecb4aae7",
    "TrinketPersistence": "8972ab501d19e26f87d0614a975c66c0543a9dad861ce0b3171ad6418fca8c5e",
}


def all_packages() -> set[str]:
    return set(configured_inputs()["TRINKET_TEST_PACKAGES"])


def affected_packages(paths: list[str], load_dependencies: Callable[[], dict[str, set[str]]]) -> set[str]:
    owners = all_packages()
    selected = set()
    changed_sources = set()
    for path in paths:
        if path.endswith(".md"):
            continue
        if path.startswith("TrinketUITests/") or path.endswith(".xctestplan"):
            continue
        # App Swift sources import the packages, never the reverse. The app
        # build and Smoke remain required. Manifests and shared inputs stay broad.
        if path.startswith("Trinket/") and path.endswith(".swift"):
            continue
        if path.startswith("Packages/"):
            parts = path.split("/")
            if len(parts) < 3 or parts[1] not in owners or parts[-1] == "Package.swift":
                return owners
            selected.add(parts[1])
            # Test targets are private to their package. Shared test support
            # lives under Sources and still invalidates dependent packages.
            if len(parts) < 4 or parts[2] != "Tests":
                changed_sources.add(parts[1])
        elif is_code_path(path):
            return owners
    if not selected or selected == owners:
        return selected
    dependencies = load_dependencies()
    if set(dependencies) != owners or any(not deps <= owners for deps in dependencies.values()):
        return owners
    while True:
        expanded = changed_sources | {owner for owner, deps in dependencies.items() if deps & changed_sources}
        if expanded == changed_sources:
            return selected | expanded
        changed_sources = expanded


def package_matrix(selected: set[str], *, staged: bool = False) -> dict:
    shards = VERIFIED_SHARDS if staged else SHARDS
    members = [package for packages in shards.values() for package in packages]
    if len(members) != len(set(members)) or set(members) != all_packages():
        raise ValueError("CI shards must cover the configured test packages exactly once")
    entries = [{"name": name, "packages": " ".join(p for p in packages if p in selected)}
               for name, packages in shards.items() if any(p in selected for p in packages)]
    # GitHub validates matrices even for skipped jobs; keep an inert nonempty
    # matrix while the independent units output prevents its execution.
    return {"include": entries or [{"name": "Engine", "packages": "BattleEngine"}]}


def package_stages(selected: set[str]) -> dict:
    native = [package for package in VERIFIED_SHARDS["Logic"] if package in selected]
    remaining = selected.difference(native)
    # GitHub validates even disabled matrices, so retain a nonempty placeholder.
    row = {"name": "Logic", "packages": " ".join(native) or "BattleEngine"}
    return {"logic": {"enabled": bool(native), "matrix": {"include": [row]}},
            "remaining": {"enabled": bool(remaining), "matrix": package_matrix(remaining, staged=True)}}


def dependency_graph(repo: str, sha: str, token: str) -> dict[str, set[str]]:
    graph = {}
    for package in all_packages():
        url = f"https://api.github.com/repos/{repo}/contents/Packages/{package}/Package.swift?ref={sha}"
        data = github_json(url, token)
        if not isinstance(data.get("content"), str):
            raise ValueError(f"Missing dependency manifest content in {package}")
        manifest = base64.b64decode(data["content"])
        if hashlib.sha256(manifest).hexdigest() != REVIEWED_MANIFESTS.get(package):
            print(f"::warning::Review {package}/Package.swift ownership in ci-path-filter.py. "
                  "Package selection has expanded to every suite.")
            raise ValueError(f"Unreviewed target layout in {package}")
        source = manifest.decode("utf-8")
        # These packages use repository-relative local dependencies. Unknown
        # package forms force the full portfolio rather than guessing ownership.
        paths = re.findall(r'\.package\(path:\s*"\.\./([^"/]+)"\)', source)
        if len(paths) != len(re.findall(r'\.package\(', source)):
            raise ValueError(f"Unsupported dependency declaration in {package}")
        graph[package] = set(paths)
    return graph


def portable_scripts_only(paths: list[str]) -> bool:
    # Read the same allowlist used by the Linux worker. Missing or deleted
    # suites are rejected by partition() on the runner.
    from script_test_selection import PORTABLE
    return bool(paths) and set(paths) <= PORTABLE


def write_output(code: bool, assets: bool, infra: bool, smoke: bool = False, packages: set[str] | None = None,
                 *, portable: bool = False, linux_only: bool = False) -> None:
    payload = (
        f"code={'true' if code else 'false'}\n"
        f"assets={'true' if assets else 'false'}\n"
        f"infra={'true' if infra else 'false'}\n"
        f"smoke={'true' if smoke else 'false'}\n"
    )
    payload += f"linux-only={'true' if linux_only else 'false'}\n"
    payload += f"portable-core={'true' if portable else 'false'}\n"
    selected = all_packages() if packages is None else packages
    payload += f"units={'true' if selected else 'false'}\n"
    payload += "unit-matrix=" + json.dumps(package_matrix(selected), separators=(",", ":")) + "\n"
    payload += "unit-stages=" + json.dumps(package_stages(selected), separators=(",", ":")) + "\n"
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with Path(output_path).open("a", encoding="utf-8") as handle:
            handle.write(payload)
    print(payload, end="")


def github_json(url: str, token: str, *, timeout: int = 30) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "trinket-ci-path-filter",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("GitHub response must be an object")
    return payload


def compare_filenames(repo: str, before: str, sha: str, token: str) -> list[str] | None:
    encoded = urllib.parse.quote(f"{before}...{sha}")
    url = f"https://api.github.com/repos/{repo}/compare/{encoded}?per_page=100"
    try:
        payload = github_json(url, token, timeout=60)
    except urllib.error.HTTPError as error:
        if error.code in {404, 422}:
            return None
        body = error.read().decode("utf-8", errors="replace")
        raise SystemExit(f"compare API failed ({error.code}): {body}") from error
    except (OSError, ValueError):
        return None
    # Merge-base comparisons omit changes removed by a rewind or divergent push.
    # Only an ancestor-to-descendant comparison can safely narrow verification.
    if payload.get("status") not in ("ahead", "identical"):
        return None
    files = payload.get("files")
    # Compare pagination only pages commits; files stop at 300 on page one.
    if not isinstance(files, list) or payload.get("truncated") or len(files) >= 300:
        return None
    names: list[str] = []
    for entry in files:
        if not isinstance(entry, dict) or not isinstance(entry.get("filename"), str) or not entry["filename"]:
            return None
        if entry.get("status") == "renamed" and not entry.get("previous_filename"):
            return None
        for key in ("filename", "previous_filename"):
            name = entry.get(key)
            if name:
                if not isinstance(name, str):
                    return None
                names.append(name)
    return names


def main() -> None:
    event_name = os.environ.get("EVENT_NAME") or os.environ.get("GITHUB_EVENT_NAME", "")
    if event_name == "workflow_dispatch":
        print("workflow_dispatch: treating code, assets, infra, and smoke as changed.")
        write_output(True, True, True, True)
        return

    before = os.environ.get("BEFORE") or os.environ.get("GITHUB_EVENT_BEFORE", "")
    sha = os.environ.get("SHA") or os.environ.get("GITHUB_SHA", "")
    if not sha or before in ("", Z40):
        print("No previous commit; treating code, assets, infra, and smoke as changed.")
        write_output(True, True, True, True)
        return

    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if not repo or not token:
        raise SystemExit("GITHUB_REPOSITORY and GH_TOKEN/GITHUB_TOKEN are required.")

    filenames = compare_filenames(repo, before, sha, token)
    if filenames is None:
        print("Compare evidence incomplete; treating code, assets, infra, and smoke as changed.")
        write_output(True, True, True, True)
        return

    code, assets, infra = classify(filenames)
    smoke = needs_smoke(filenames)
    print(f"Changed files: {len(filenames)}; code={code}; assets={assets}; infra={infra}; smoke={smoke}")
    selected = all_packages()
    try:
        selected = affected_packages(filenames, lambda: dependency_graph(repo, sha, token))
    except (OSError, ValueError, KeyError, urllib.error.URLError):
        print("Dependency evidence unavailable; selecting all package suites.")
    # Transfer only private portable test edits with reviewed package layouts.
    # Production edits retain full Apple coverage and transitive dependents.
    transfer = selected == {"TrinketCore"} and portable_tests_only(filenames)
    portable = bool(selected & set(VERIFIED_SHARDS["Logic"])) or "Scripts/ci-portable-core.py" in filenames
    linux_only = infra and not (code or assets or smoke or selected) and portable_scripts_only(filenames)
    write_output(code, assets, infra, smoke, set() if transfer else selected, portable=portable, linux_only=linux_only)


if __name__ == "__main__":
    main()
