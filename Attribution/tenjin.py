"""Compare matching Tenjin Channel and Campaign exports without combining install sources."""
import argparse
import csv
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from apple import APP


def read(path, fields):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream)
        missing = fields.difference(rows.fieldnames or [])
        if missing:
            raise ValueError(f'{path.name} lacks {sorted(missing)}')
        for row in rows:
            # Tenjin leaves spend empty for Organic. Never impute paid spend.
            if row['ad_network_name'] == 'Organic' and row['spend'] == '':
                continue
            spend = Decimal(row['spend'])
            if not row['ad_network_name'] or not spend.is_finite():
                raise ValueError(f'Invalid channel or spend at {path.name}:{rows.line_num}')
            yield row, spend


def report(channels, campaigns):
    common = {'ad_network_name', 'spend'}
    totals = {}
    for row, spend in read(channels, common):
        name = row['ad_network_name']
        if name in totals:
            raise ValueError(f'Expected one total per channel, repeated {name}')
        totals[name] = spend

    metrics = ['impressions', 'clicks', 'installs', 'tracked_installs']
    groups = defaultdict(list)
    for row, spend in read(campaigns, common.union(metrics, {'campaign', 'store_id', 'platform'})):
        if row['store_id'] != APP or row['platform'] != 'ios':
            raise ValueError('Filter both exports to Trinket iOS')
        counts = [int(row[key]) if row[key] else None for key in metrics]
        groups[row['ad_network_name']].append((row['campaign'], spend, counts))

    if not groups or set(groups) != set(totals):
        raise ValueError('Channel sets differ or are empty. Check dates, filters and refresh times.')
    for name, rows in groups.items():
        subtotal = sum(cost for _, cost, _ in rows)
        if round(subtotal, 2) != round(totals[name], 2):
            raise ValueError(f'{name}: campaigns {subtotal:.2f} vs channel {totals[name]:.2f}')

    writer = csv.writer(sys.stdout)
    writer.writerow(['level', 'network', 'campaign', 'USD', 'impressions', 'network clicks',
                     'network installs', 'Tenjin installs', 'USD per network click'])

    def emit(level, name, campaign, cost, counts):
        clicks = counts[1]
        writer.writerow([level, name, campaign, f'{cost:.2f}',
                         *('unknown' if n is None else n for n in counts),
                         f'{cost / clicks:.3f}' if clicks else 'unknown'])

    for name, rows in sorted(groups.items()):
        counts = [None if None in col else sum(col) for col in zip(*(row[2] for row in rows))]
        emit('channel', name, '', totals[name], counts)
        for campaign, cost, counts in rows:
            emit('campaign', name, campaign, cost, counts)
    print(f'{len(totals)} channels, {sum(map(len, groups.values()))} rows, '
          f'USD {sum(totals.values()):.2f}', file=sys.stderr)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('channels', type=Path)
    parser.add_argument('campaigns', type=Path)
    args = parser.parse_args()
    report(args.channels, args.campaigns)
