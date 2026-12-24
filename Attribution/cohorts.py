"""Summarize overlapping Apple Analytics exports without joining Pacific sales."""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from filecmp import cmp
from pathlib import Path
from tempfile import TemporaryDirectory

from apple import analytics


def summarize(folders, country, through):
    # fetch.mjs produces overlapping rolling snapshots. Each processing segment
    # should be identical across copies. apple.latest handles event revisions.
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for folder in folders:
            if not folder.is_dir():
                raise ValueError(f'Missing folder {folder}')
            for path in folder.glob('[0-9]*-*.tsv'):
                target = root / path.name
                if target.exists():
                    if not cmp(target, path, shallow=False):
                        raise ValueError(f'Conflicting copies of {path.name}')
                else:
                    target.symlink_to(path.resolve())
        groups = analytics(root, country)

    first = defaultdict(Decimal)
    purchases = defaultdict(list)
    for (day, scope, source, _, _, _, _, cohort), metrics in groups.items():
        event = date.fromisoformat(day)
        if scope != 'standard' or event > through:
            continue
        if 'first' in metrics:
            first[event, source] += metrics['first']
        if 'units' in metrics:
            try:
                start = date.fromisoformat(cohort)
            except ValueError:
                print(f'Unassigned download date on {day}, {source}', file=sys.stderr)
                continue
            age = (event - start).days
            if age < 0:
                raise ValueError('Purchase before download')
            purchases[start, source].append((age, metrics['units'], metrics['proceeds']))

    if not first:
        raise ValueError('No first downloads in reporting window')
    for key in sorted(first.keys() | purchases.keys()):
        start, source = key
        elapsed = (through - start).days + 1
        for window in (7, 14, 30):
            rows = [r for r in purchases[key] if r[0] < window]
            yield [start, source, first.get(key, 'unknown'), window, min(window, elapsed),
                   'elapsed' if elapsed >= window else 'partial',
                   sum(r[1] for r in rows) if rows else 'unknown',
                   sum(r[2] for r in rows) if rows else 'unknown']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs='+')
    parser.add_argument('--through', type=date.fromisoformat, required=True)
    parser.add_argument('--country', default='US')
    args = parser.parse_args()
    writer = csv.writer(sys.stdout)
    writer.writerow(['UTC download date', 'source', 'first downloads', 'window days',
                     'calendar days elapsed', 'window', 'reported units', 'reported proceeds USD'])
    writer.writerows(summarize(args.folders, args.country.upper(), args.through))
