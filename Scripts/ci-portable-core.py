#!/usr/bin/env python3
"""Run pure-Swift package suites (TrinketCore, TrinketContent, BattleEngine) on Linux or macOS.

BattleEngine's balance-tool targets run here too: its build already compiles them.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from internal.cli import load_sibling

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('TrinketCore', 'TrinketContent', 'BattleEngine')
TOOL_SUITES = {'BattleEngine': ('BattleBalanceTools', 'BalanceSweepCLI')}


def split_events(events: Path, suites: tuple[str, ...], scratch_root: Path) -> dict[str, Path]:
    """Give each suite its own event stream so one process still yields separate strict proofs."""
    streams: dict[str, list[str]] = {suite: [] for suite in suites}
    for line in events.read_text(encoding='utf-8').splitlines():
        record = json.loads(line)
        payload = record['payload']
        identifier = payload.get('id') if record['kind'] == 'test' else payload.get('testID')
        # Run boundaries and issues without a test apply to every suite.
        owners = suites if identifier is None else [
            suite for suite in suites if identifier.split('.', 1)[0] == f'{suite}Tests'
        ]
        if not owners:
            raise ValueError(f'Unexpected native test module: {identifier}')
        for suite in owners:
            streams[suite].append(line)
    paths = {}
    for suite, lines in streams.items():
        paths[suite] = scratch_root / f'{suite}.events.jsonl'
        paths[suite].write_text('\n'.join(lines), encoding='utf-8')
    return paths


def run_package(package: str, scratch_root: Path, build_path: Path, proof) -> int:
    suites = (package, *TOOL_SUITES.get(package, ()))
    events = scratch_root / f'{package}.all-events.jsonl'
    catalog = scratch_root / f'{package}.catalog'
    jobs = os.environ.get('TRINKET_PORTABLE_SWIFT_JOBS', '3')
    command = [
        'swift', 'test',
        '--jobs', jobs,
        '--package-path', str(ROOT / 'Packages' / package),
        '--scratch-path', str(build_path),
        '--filter', f"^({'|'.join(suites)})Tests[.]",
    ]
    subprocess.run(
        command + ['--event-stream-version', '0', '--event-stream-output-path', str(events)],
        cwd=ROOT,
        check=True,
    )
    with catalog.open('w', encoding='utf-8') as stream:
        subprocess.run(command + ['list', '--skip-build'], cwd=ROOT, stdout=stream, check=True)
    total = 0
    for suite, suite_events in split_events(events, suites, scratch_root).items():
        result = proof.execution(suite, suite_events, catalog)
        if result['passed'] <= 0:
            raise ValueError(f'{suite} executed zero passing tests')
        print(f"Verified {result['passed']} portable {suite} tests.", flush=True)
        total += int(result['passed'])
    return total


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
            total += run_package(package, scratch_root, build_path, proof)
    print(f'Verified {total} total portable Swift tests across {", ".join(selected)}.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
