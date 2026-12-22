"""Read the ordered verification commands shared by handoff and the full-tree CI gate."""
from __future__ import annotations

import argparse
from collections.abc import Iterator, Mapping
import os
from pathlib import Path
import shlex
import subprocess
import sys


def selected_slices(root: Path, environment: Mapping[str, str], *,
                    style_checked: bool, platform: str = 'all') -> Iterator[tuple[int, list[str], list[str]]]:
    """Yield registry ordinal, command arguments and local input patterns in order."""
    config = root / (environment.get('TRINKET_CHEAP_SLICES_CONFIG') or 'Scripts/config/cheap-slices.txt')
    count = 0
    for line_number, line in enumerate(config.read_text().splitlines(), 1):
        command, _, metadata = line.partition('#')
        if not command.strip():
            continue
        count += 1
        flags = metadata.split()
        if platform != 'all' and (platform == 'linux') != ('portable' in flags):
            continue
        if style_checked and 'skip-when-style-checked' in flags:
            continue
        lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|<>')
        lexer.whitespace_split = True
        argv = list(lexer)
        if any(token in {';', '&', '&&', '|', '||', '<', '>', '>>', '<<'} for token in argv):
            raise ValueError(f'{config}:{line_number}: expected an executable argument list')
        patterns = next((flag.removeprefix('local-paths=').split(',') for flag in flags
                         if flag.startswith('local-paths=')), [])
        yield count, argv, patterns
    if not count:
        raise ValueError(f'Cheap-slice registry is empty: {config}')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--style-checked', action='store_true')
    parser.add_argument('--platform', choices=('all', 'linux', 'macos'), default='all')
    args = parser.parse_args()
    try:
        checks = list(selected_slices(Path.cwd(), os.environ, style_checked=args.style_checked, platform=args.platform))
        if not checks:
            raise ValueError('No full-tree checks selected from the cheap-slice registry.')
        for _, argv, _ in checks:
            result = subprocess.run(argv)
            if result.returncode:
                return result.returncode if result.returncode > 0 else 128 - result.returncode
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
