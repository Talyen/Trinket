#!/usr/bin/env python3
"""Select the required CI toolchain and prove Metal can compile and link."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile
import time

from internal.ci_simulator_services import prepare_components

ROOT = Path(__file__).resolve().parents[1]


def installed_xcodes(directory: Path) -> list[tuple[Path, str, str]]:
    installations = {}
    for app in sorted(directory.glob("Xcode*.app")):
        app = app.resolve()
        if app in installations:
            continue
        try:
            with (app / "Contents/version.plist").open("rb") as source:
                version = plistlib.load(source)
            # Info.plist's DTXcodeBuild can differ from the actual product build.
            product_version, build = version["CFBundleShortVersionString"], version["ProductBuildVersion"]
            if not isinstance(product_version, str) or not re.fullmatch(r"\d+(?:\.\d+)*", product_version):
                continue
            if not isinstance(build, str) or not build:
                continue
            installations[app] = (app, product_version, build)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return list(installations.values())


def qualified_builds(approved: dict) -> list[tuple[str, str]]:
    preferred = (approved["version"], approved["build"])
    entries = approved.get("qualified_builds", [approved])
    if not isinstance(entries, list) or not entries:
        raise ValueError("Expected a nonempty qualified Xcode build list")
    identities = []
    for entry in entries:
        version, build = entry["version"], entry["build"]
        if (not isinstance(version, str) or not re.fullmatch(r"\d+(?:\.\d+)*", version)
                or not isinstance(build, str) or not re.fullmatch(r"[0-9]+[A-Z][0-9]+[a-z]?", build)):
            raise ValueError("Invalid qualified Xcode identity")
        identities.append((version, build))
    if preferred not in identities or len(set(identities)) != len(identities):
        raise ValueError("Qualified Xcode builds must be unique and include the preferred build")
    return [preferred, *(identity for identity in identities if identity != preferred)]


def select_xcode(installations: list[tuple[Path, str, str]], channel: str,
                 approved: dict, requested_build: str = "") -> tuple[Path, str, str]:
    if requested_build:
        if channel != "latest":
            raise RuntimeError("An explicit candidate build requires the latest validation channel")
        if not re.fullmatch(r"[0-9]+[A-Z][0-9]+[a-z]?", requested_build):
            raise RuntimeError("Invalid Xcode product build")
        matches = [item for item in installations if item[2] == requested_build]
        if not matches:
            raise RuntimeError(f"Candidate Xcode build {requested_build} is not installed; "
                               f"available: {[(version, build) for _, version, build in installations]}")
        return matches[0]
    if channel in ("verified", "release"):
        for identity in qualified_builds(approved):
            matches = [item for item in installations if item[1:] == identity]
            if matches:
                return matches[0]
        if channel == "release":
            raise RuntimeError("No qualified release Xcode is installed")
        # Runner rollouts must not require a source change before CI can compile.
        # Prefer an installed release build over a newer beta when the preference is absent.
        releases = [item for item in installations if item[2][-1:].isdigit()]
        return select_xcode(releases or installations, 'latest', approved)
    if not installations:
        raise RuntimeError("No readable Xcode installation found")
    def order(item):
        return tuple(int(part) for part in item[1].split(".")), tuple(
            (0, int(part)) if part.isdigit() else (1, part) for part in re.findall(r"\d+|\D+", item[2])
        )
    return max(installations, key=order)


def native_packages(approved: dict, version: str, build: str) -> list[str]:
    for entry in approved.get('qualified_builds', [approved]):
        if (entry['version'], entry['build']) == (version, build):
            packages = entry.get('native_packages', ['BattleEngine', 'TrinketCore'])
            if (not isinstance(packages, list) or any(package not in
                    ('BattleEngine', 'TrinketCore', 'TrinketContent') for package in packages)
                    or len(set(packages)) != len(packages)):
                raise ValueError('Invalid qualified native package list')
            return packages
    # These packages already support host execution. An image rollout should not
    # turn their ordinary tests into simulator jobs solely for lack of parity history.
    return ['BattleEngine', 'TrinketCore', 'TrinketContent']


def metal_probe(environment: dict[str, str], directory: Path) -> bool:
    source = directory / "probe.metal"
    source.write_text("#include <metal_stdlib>\nusing namespace metal;\n"
                      "kernel void probe(device float *out [[buffer(0)]], uint id [[thread_position_in_grid]]) "
                      "{ out[id] = 1.0f; }\n")
    try:
        for arguments in (
            ["metal", "-c", str(source), "-o", str(directory / "probe.air")],
            ["metallib", str(directory / "probe.air"), "-o", str(directory / "probe.metallib")],
        ):
            result = subprocess.run(["xcrun", "--sdk", "iphonesimulator", *arguments],
                                    env=environment, timeout=30, check=False)
            if result.returncode:
                return False
        return (directory / "probe.metallib").is_file()
    except subprocess.TimeoutExpired:
        return False


def ensure_metal(environment: dict[str, str]) -> None:
    with tempfile.TemporaryDirectory(prefix="trinket-metal-") as temporary:
        directory = Path(temporary)
        if metal_probe(environment, directory):
            print("Metal compiler and linker are ready.", flush=True)
            return
        for attempt in range(3):
            if attempt:
                time.sleep((10, 30)[attempt - 1])
            print(f"Installing Metal toolchain (attempt {attempt + 1}/3).", flush=True)
            try:
                result = subprocess.run(
                    ["xcodebuild", "-downloadComponent", "MetalToolchain"],
                    env=environment, timeout=120, check=False,
                )
            except subprocess.TimeoutExpired:
                print("Metal download exceeded two minutes.", flush=True)
                continue
            if result.returncode == 0 and metal_probe(environment, directory):
                print("Metal compiler and linker are ready.", flush=True)
                return
        raise RuntimeError("Metal is unavailable for the selected Xcode after three attempts. "
                           "No app build or test verification has occurred; inspect the runner image and Apple catalog logs.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=("verified", "release", "latest"), default="verified")
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--build", default="", help="Exact candidate product build; requires --channel latest")
    args = parser.parse_args()
    approved = json.loads((ROOT / "Scripts/config/ci-xcode.json").read_text())
    installations = installed_xcodes(Path("/Applications"))
    inventory = [(version, build) for _, version, build in installations]
    image = f"{os.environ.get('ImageOS', 'unknown')} / {os.environ.get('ImageVersion', 'unknown')}"
    print(f"Runner image: {image}; installed Xcode builds: {inventory}", flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as output:
            output.write(f"### Xcode environment\n\nRunner image: `{image}`\n\nInstalled Xcode builds: `{inventory}`\n\n")
    app, version, build = select_xcode(installations, args.channel, approved, args.build)
    reason = ("exact candidate" if args.build else "newest installed" if args.channel == "latest" else
              "preferred qualified build" if (version, build) == (approved["version"], approved["build"]) else
              "qualified rollout fallback" if (version, build) in qualified_builds(approved) else
              "available runner fallback")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as output:
            output.write(f"Selected Xcode: `{version} ({build})` — {reason}.\n\n")
    environment = {**os.environ, "DEVELOPER_DIR": str(app / "Contents/Developer")}
    print(f"Selecting Xcode: {app} ({version}, build {build}, channel {args.channel}; {reason})", flush=True)
    subprocess.run(["xcodebuild", "-version"], env=environment, timeout=30, check=True)
    prepare_components(environment)
    subprocess.run(["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
                   env=environment, timeout=30, check=True)
    if args.metal:
        ensure_metal(environment)
    native = native_packages(approved, version, build)
    print(f'Native packages for {build}: {native}', flush=True)
    with Path(os.environ["GITHUB_ENV"]).open("a") as output:
        for key, value in {"DEVELOPER_DIR": environment["DEVELOPER_DIR"], "XCODE_PATH": str(app),
                           "XCODE_VERSION": version, "XCODE_BUILD": build,
                           "TRINKET_QUALIFIED_XCODE": str((version, build) in qualified_builds(approved)).lower(),
                           "TRINKET_CI_ADAPTIVE": '1',
                           "TRINKET_CI_NATIVE_PACKAGES": ' '.join(native)}.items():
            output.write(f"{key}={value}\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Xcode setup failed: {error}")
