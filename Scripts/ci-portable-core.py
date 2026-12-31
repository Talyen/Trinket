#!/usr/bin/env python3
"""Run pure-Swift package suites (TrinketCore, TrinketContent, BattleEngine) on Linux or macOS.

BattleEngine's balance-tool targets run here too: its build already compiles them.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile

from internal.cli import load_sibling

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('TrinketCore', 'TrinketContent', 'BattleEngine')
TOOL_SUITES = {'BattleEngine': ('BattleBalanceTools', 'BalanceSweepCLI')}


def run_suite(package: str, suite: str, scratch_root: Path, build_path: Path, proof) -> int:
    package_path = ROOT / 'Packages' / package
    events = scratch_root / f'{suite}.events.jsonl'
    catalog = scratch_root / f'{suite}.catalog'
    jobs = os.environ.get('TRINKET_PORTABLE_SWIFT_JOBS', '3')
    command = [
        'swift', 'test',
        '--jobs', jobs,
        '--package-path', str(package_path),
        '--scratch-path', str(build_path),
        '--filter', f'^{suite}Tests[.]',
    ]
    subprocess.run(
        command + ['--event-stream-version', '0', '--event-stream-output-path', str(events)],
        cwd=ROOT,
        check=True,
    )
    with catalog.open('w', encoding='utf-8') as stream:
        subprocess.run(command + ['list', '--skip-build'], cwd=ROOT, stdout=stream, check=True)
    result = proof.execution(suite, events, catalog)
    if result['passed'] <= 0:
        raise ValueError(f'{suite} executed zero passing tests')
    print(f"Verified {result['passed']} portable {suite} tests.", flush=True)
    return int(result['passed'])


def main() -> int:
    proof = load_sibling('portable_results', 'native-test-results.py')
    selected = tuple(sys.argv[1:]) or PACKAGES
    for package in selected:
        if package not in PACKAGES:
            raise ValueError(f'Unsupported portable package: {package}')
    total = 0
    with tempfile.TemporaryDirectory(prefix='trinket-portable-swift-') as temporary:
        scratch_root = Path(temporary)
        # CI caches this directory between pushes. Every run still compiles
        # changed inputs and executes all tests with fresh event evidence.
        build_path = Path(os.environ.get('TRINKET_PORTABLE_SWIFT_BUILD') or scratch_root / 'build').resolve()
        for package in selected:
            for suite in (package, *TOOL_SUITES.get(package, ())):
                total += run_suite(package, suite, scratch_root, build_path, proof)
    print(f'Verified {total} total portable Swift tests across {", ".join(selected)}.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
