"""Render private reports into a local copy of the gallery. Use disjoint Reddit exports."""
import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def snapshot(root, reddit, period):
    ads = defaultdict(lambda: [Decimal(0), 0, 0])
    for name in reddit:
        for r in rows(root / name):
            if r['Currency'] != 'USD':
                raise ValueError('Expected USD')
            values = ads[r['Ad Name']]
            values[0] += Decimal(r['Amount Spent (USD)'])
            values[1] += int(r['Impressions'])
            values[2] += int(r['Clicks'])
    views = defaultdict(int)
    for r in rows(root / 'detailed.csv'):
        if r['campaign'] and r['views'].isdigit():
            views[r['campaign'], r['surface']] += int(r['views'])
    return dict(period=period, network=list(rows(root / 'reconciled.csv')),
                ads=[[k, float(v), i, c] for k, (v, i, c) in sorted(ads.items())],
                views=[[k, s, v] for (k, s), v in sorted(views.items())])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--period', required=True)
    parser.add_argument('--reddit', nargs='+', required=True)
    parser.add_argument('--output', type=Path, nargs='+', required=True)
    args = parser.parse_args()
    if len(set(args.reddit)) != len(args.reddit):
        parser.error('Repeated Reddit export')
    data = snapshot(args.root, args.reddit, args.period)
    template = Path(__file__).with_name('index.html')
    encoded = json.dumps(data, allow_nan=False).replace('<', r'\u003c')
    html = template.read_text().replace('/*snapshot*/null', encoded)
    for directory in args.output:
        if directory.resolve().is_relative_to(template.resolve().parents[2]):
            parser.error('Private reports belong outside the checkout')
        (directory / 'index.html').write_text(html)
