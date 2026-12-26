"""Report store discovery and estimate market lift from private Apple exports."""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from apple import APP, latest, read, sales


def discovery(folder):
    """UTC Analytics. Do not mix detailed and standard rows or infer suppressed counts."""
    totals = defaultdict(Counter)
    for number, day, row in latest(folder):
        if number not in (3, 14) or row.get('Pre-Order'):
            continue
        group = totals[day, row['Territory'], row['Source Type']]
        if number == 3:
            if row['Download Type'] == 'First-time download':
                group['first'] += int(row['Counts'])
        elif row['Event'] == 'Impression':
            group['impressions'] += int(row['Counts'])
        elif row['Event'] == 'Page view' and row['Page Type'] in ('Product page', 'Store sheet'):
            group['views'] += int(row['Counts'])
    for key, group in sorted(totals.items()):
        if group:
            yield [*key, *(group.get(k, 'unknown') for k in ('impressions', 'views', 'first'))]


def market_units(folders):
    """Pacific Sales and Trends. A missing daily file is never a zero day."""
    days = {}
    for folder in folders:
        for day, (world, *_) in sales(folder).items():
            units = Counter()
            for row in read(folder / f'sales{day}.tsv'):
                if row['Apple Identifier'] == APP and row['Product Type Identifier'] == '1F':
                    units[row['Country Code']] += int(row['Units'])
            if sum(units.values()) != world or days.setdefault(day, units) != units:
                raise ValueError(f'Conflicting sales on {day}')
    if not days:
        raise ValueError('No daily sales reports')
    return days


def lift(days, start, test, control, spend):
    """Matched additive change. Use only for similar pre-period levels and trends."""
    if test == control or not spend.is_finite() or spend <= 0:
        raise ValueError('Use distinct markets and positive incremental USD spend')
    weeks = []
    for offset in (-7, 0, 7, 14):
        week = [start + timedelta(days=offset + i) for i in range(7)]
        missing = [day.isoformat() for day in week if day not in days]
        if missing:
            raise ValueError(f'Missing Pacific sales dates: {missing}')
        weeks.append([sum(days[d][market] for d in week) for market in (test, control)])
    if min(weeks[0]) <= 0:
        raise ValueError('Both markets need baseline activity')
    for i, (a, b) in enumerate(weeks):
        delta = (a - weeks[0][0]) - (b - weeks[0][1])
        cost = round(spend / delta, 2) if i == 1 and delta > 0 else 'n/a'
        yield [['baseline', 'test', 'follow-up 1', 'follow-up 2'][i], a, b, delta, cost]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--history', type=Path, nargs='+', help='Earlier sales snapshots')
    parser.add_argument('--lift', nargs=4, metavar=('START_PT', 'TEST', 'CONTROL', 'EXTRA_USD'))
    args = parser.parse_args()
    out = csv.writer(sys.stdout)
    if args.lift:
        start, test, control, spend = args.lift
        data = market_units([args.folder, *(args.history or [])])
        out.writerow(['Pacific week', test, control, 'estimated extra app units', 'test USD per extra unit'])
        out.writerows(lift(data, date.fromisoformat(start), test.upper(), control.upper(), Decimal(spend)))
    else:
        out.writerow(['UTC date', 'territory', 'source including ads', 'impressions', 'product and sheet views',
                      'reported first downloads excluding preorders'])
        out.writerows(discovery(args.folder))
