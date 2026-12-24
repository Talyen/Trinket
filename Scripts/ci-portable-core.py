#!/usr/bin/env python3
"""Run platform-independent Core suites without replacing Apple package proof."""
from pathlib import Path
import shutil
import subprocess
import tempfile

from internal.cli import load_sibling

CORE = Path(__file__).resolve().parents[1] / 'Packages/TrinketCore'
SUITES = load_sibling('ci_owners', 'ci-path-filter.py').PORTABLE_CORE
SOURCES = tuple(name for name in SUITES if name not in ('CoreValueTypes', 'EffectModel')) + (
    'CombatRounding', 'GoldBalance', 'ProgressionEnums', 'Collection+Safe', 'HomesteadTypes',
    'Keyword', 'DamageCondition', 'Effect', 'Effect+Properties',
)


def main():
    proof = load_sibling('portable_results', 'native-test-results.py')
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        # Use the real manifest and unmodified source files. No substitutes for
        # Foundation localization, resource lookup or Apple logging.
        for directory, names in [('Sources/TrinketCore', SOURCES),
                                 ('Tests/TrinketCoreTests', [name + 'Tests' for name in SUITES])]:
            (root / directory).mkdir(parents=True)
            for name in names:
                shutil.copyfile(CORE / directory / (name + '.swift'), root / directory / (name + '.swift'))
        shutil.copyfile(CORE / 'Package.swift', root / 'Package.swift')
        shutil.copytree(CORE / 'Sources/TrinketCore/Resources', root / 'Sources/TrinketCore/Resources')
        events, catalog = root / 'events.jsonl', root / 'catalog'
        command = ['swift', 'test', '--jobs', '3', '--filter', '^TrinketCoreTests[.]']
        subprocess.run(command + ['--event-stream-version', '0', '--event-stream-output-path', str(events)],
                       cwd=root, check=True)
        with catalog.open('w') as stream:
            subprocess.run(command + ['list', '--skip-build'], cwd=root, stdout=stream, check=True)
        result = proof.execution('TrinketCore', events, catalog)
        for suite in SUITES:
            if not any(test.startswith(suite + 'Tests/') for test in result['executed_tests']):
                raise ValueError(f'Missing portable suite {suite}')
        print(f"Verified {result['passed']} portable Core functions.")


if __name__ == '__main__':
    main()
