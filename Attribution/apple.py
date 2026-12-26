"""Report on local, uncompressed daily App Store Connect exports. No network access."""
import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

APP = '6811284921'
UNLOCK = '6811501717'
SOURCES = {'com.zhiliaoapp.musically': 'TikTok', 'com.ss.iphone.ugc.tiktok.pro': 'TikTok Pro - Events',
           'com.google.ios.youtube': 'YouTube',
           'com.reddit.Reddit': 'Reddit', 'com.facebook.Facebook': 'Facebook',
           'com.burbn.instagram': 'Instagram'}


def read(file):
    with file.open(encoding='utf-8-sig') as stream:
        yield from csv.DictReader(stream, delimiter='\t')


def latest(folder, *, usage=False):
    # Select the latest revision for each event date before filtering territory.
    revisions = defaultdict(lambda: defaultdict(list))
    parts = defaultdict(set)
    for file in sorted(folder.glob('*.tsv')):
        match = re.fullmatch(r'([3-8]|12|13|14|15)-(\d{4}-\d\d-\d\d)-(\d+)\.tsv', file.name)
        if not match:
            continue
        number, processed, segment = match.groups()
        if not usage and 5 <= int(number) <= 8:
            continue
        parts[number, processed].add(int(segment))
        for row in read(file):
            if row['App Apple Identifier'] == APP:
                revisions[int(number), row['Date']][processed].append(row)
    for batch, indices in parts.items():
        if indices != set(range(max(indices) + 1)):
            raise ValueError(f'Missing segment in {batch}')
    for (number, day), versions in revisions.items():
        for row in versions[max(versions)]:
            yield number, day, row


def analytics(folder, country, device=None):
    groups = defaultdict(lambda: defaultdict(Decimal))
    for n, day, row in latest(folder):
        if row['Territory'] != country or row.get('Pre-Order', '').strip():
            continue
        if device and row['Device'] != device:
            continue
        scope = 'detailed' if n in (4, 13, 15) else 'standard'
        ref = row.get('Source Info', '')
        key = (day, scope, row['Source Type'], SOURCES.get(ref, ref), row.get('Campaign', ''),
               row['Page Type'], row.get('Page Title', ''), row.get('App Download Date', ''))
        if n in (14, 15) and row['Event'] == 'Page view' and row['Page Type'] in ('Store sheet', 'Product page'):
            groups[key]['views'] += Decimal(row['Counts'])
        elif n in (3, 4) and row['Download Type'] == 'First-time download':
            groups[key]['first'] += Decimal(row['Counts'])
        elif n in (12, 13) and row['Content Apple Identifier'] == UNLOCK:
            groups[key]['units'] += Decimal(row['Purchases'])
            groups[key]['proceeds'] += Decimal(row['Proceeds in USD'])
    return groups


def sales(folder):
    days = {}
    for file in sorted(folder.glob('sales*')):
        if not file.is_file() or not re.fullmatch(r'sales[0-9-]+(?:\.tsv)?', file.name):
            continue
        totals = defaultdict(lambda: [0, 0, 0, Decimal(0)])
        for row in read(file):
            if row['Apple Identifier'] not in (APP, UNLOCK):
                continue
            if row['Begin Date'] != row['End Date']:
                raise ValueError('Expected daily sales exports')
            day = datetime.strptime(row['Begin Date'], '%m/%d/%Y').date()
            units = int(row['Units'])
            us = row['Country Code'] == 'US'
            result = totals[day]
            if row['Apple Identifier'] == APP and row['Product Type Identifier'] == '1F':
                result[0] += units
                if us:
                    result[1] += units
            if us and row['Apple Identifier'] == UNLOCK and row['Product Type Identifier'] == 'IA1':
                proceeds = Decimal(row['Developer Proceeds'])
                if proceeds:
                    if row['Currency of Proceeds'] != 'USD':
                        raise ValueError('Unexpected US proceeds currency')
                    result[2] += units
                    result[3] += units * proceeds
        for day, result in totals.items():
            if days.setdefault(day, result) != result:
                raise ValueError(f'Conflicting daily sales for {day}')
    return days


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--sales', action='store_true', help='Separate Pacific sales ledger')
    parser.add_argument('--country', default='US', help='Analytics territory only')
    parser.add_argument('--scope', choices=['standard', 'detailed'], default='detailed')
    parser.add_argument('--device', help='Exact Analytics Device value, e.g. iPhone')
    args = parser.parse_args()
    if args.sales and args.device:
        parser.error('Device filtering is available for Analytics only')
    writer = csv.writer(sys.stdout)
    if args.sales:
        rows = sales(args.folder)
        if not rows:
            sys.exit('No daily sales exports')
        writer.writerow(['Pacific day', 'Worldwide app units', 'US app units', 'US paid unlock units', 'US proceeds USD'])
        for date, values in sorted(rows.items()):
            writer.writerow([date, *values])
    else:
        rows = analytics(args.folder, args.country.upper(), args.device)
        selected = [k for k in sorted(rows) if k[1] == args.scope]
        if not selected:
            sys.exit('No matching analytics rows. Missing data is not zero.')
        writer.writerow(['UTC day', 'scope', 'source', 'referrer', 'campaign', 'surface', 'page',
                         'purchase cohort download day', 'views', 'first downloads', 'unlock units', 'proceeds USD'])
        for key in selected:
            writer.writerow([*key, *(rows[key].get(m, 'unknown') for m in ('views', 'first', 'units', 'proceeds'))])
