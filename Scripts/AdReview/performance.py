"""Render private reports into a local copy of the gallery. Use disjoint Reddit exports."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def apple_metrics(root):
    """Join one Apple Metrics breakdown at a time. Never combine dimensions."""
    period = None
    totals = defaultdict(dict)
    daily = defaultdict(dict)
    metrics = ['Product Page Views', 'First-Time Downloads', 'In-App Purchases']
    for metric in metrics:
        stem = metric.lower().replace('-', '_').replace(' ', '_')
        files = list(root.glob(f'trinket!-{stem}-*.csv'))
        if not files:
            continue
        if len(files) != 1:
            raise ValueError(f'Expected one {metric} export')
        with files[0].open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream)
            if next(reader) != ['Name', 'Trinket!']:
                raise ValueError('Unexpected app')
            start, end = (datetime.strptime(next(reader)[1], '%m/%d/%y').date()
                          for _ in range(2))
            if end < start or (period and period != (start, end)):
                raise ValueError('Apple metric periods must match')
            period = start, end
            headers = next(row for row in reader if row)
            if headers[0] != 'Date' or len(set(headers)) != len(headers):
                raise ValueError('Expected unique daily metric columns')
            data = [row for row in reader if row]
            days = {datetime.strptime(row[0], '%m/%d/%y').date() for row in data}
            if (len(days) != len(data) or len(days) != (end - start).days + 1
                    or min(days) != start or max(days) != end
                    or any(len(row) != len(headers) for row in data)):
                raise ValueError('Incomplete or repeated Apple metric dates')
            for i, column in enumerate(headers[1:], 1):
                if not column.endswith(' ' + metric):
                    raise ValueError(f'Unexpected metric column {column}')
                tag = column.removesuffix(' ' + metric)
                values = []
                for row in data:
                    if row[i] in ('', '-', '—'):
                        continue
                    value = Decimal(row[i])
                    if not value.is_finite() or value != int(value) or value < 0:
                        raise ValueError('Expected a nonnegative Apple count')
                    values.append(int(value))
                    if value:
                        day = datetime.strptime(row[0], '%m/%d/%y').date().isoformat()
                        daily[day, tag][metric] = int(value)
                if len(values) == len(data) and sum(values):
                    totals[tag][metric] = sum(values)
    if not period:
        return None

    def counts(values):
        return [values.get(metric, '—') for metric in metrics]

    return dict(period=' to '.join(map(str, period)),
                rows=[[tag, *counts(v)] for tag, v in sorted(totals.items())],
                daily=[[day, tag, *counts(v)] for (day, tag), v in sorted(daily.items(), reverse=True)])


def apple_breakdowns(root):
    folders = {'Referring app': 'app-referrer', 'Referring website': 'web-referrer',
               'Product page': 'product-page'}
    return {label: report for label, folder in folders.items()
            if (report := apple_metrics(root / folder))}


def search_sources(root):
    """Use one standard revision per day. Do not add detailed or paid totals."""
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location('apple_reports', Path(__file__).resolve().parents[2] / 'Attribution/apple.py')
    reports = module_from_spec(spec)
    spec.loader.exec_module(reports)
    counts = defaultdict(lambda: defaultdict(int))
    dates = defaultdict(set)
    for number, day, r in reports.latest(root):
        if number not in (14, 3, 12) or r.get('Pre-Order', '').strip():
            continue
        dates[number].add(day)
        if r['Source Type'] != 'App Store search' or r['Device'] not in ('iPhone', 'iPad'):
            continue
        if number == 14 and r['Event'] == 'Impression':
            key, value = 'impressions', int(r['Counts'])
        elif number == 14 and r['Event'] == 'Page view' and r['Page Type'] == 'Product page':
            key, value = 'views', int(r['Counts'])
        elif number == 3 and r['Download Type'] == 'First-time download':
            key, value = 'downloads', int(r['Counts'])
        elif number == 12 and r['Content Apple Identifier'] == reports.UNLOCK:
            key, value = 'units', int(r['Purchases'])
        else:
            continue
        counts[day, r['Territory']][key] += value
    return dict(days={str(k): sorted(v) for k, v in dates.items()},
                rows=[[day, country, *(values.get(k, '—') for k in
                       ('impressions', 'views', 'downloads', 'units'))]
                      for (day, country), values in sorted(counts.items(), reverse=True)])


def decisions(root):
    """Optional private, manually reconciled reporting windows. Blank counts stay unknown."""
    path = root / 'decisions.csv'
    if not path.exists():
        return []
    result = []
    seen = set()
    for row in rows(path):
        key = row['platform'], row['experiment']
        if key in seen or not all(x.strip() for x in (*key, row['period'], row['action'], row['reason'])):
            raise ValueError(f'Incomplete or duplicate decision: {key}')
        seen.add(key)
        for field in ('spend', 'impressions', 'clicks', 'views', 'first', 'purchases'):
            value = row[field].strip()
            row[field] = None if not value else float(value) if field == 'spend' else int(value)
            if row[field] is not None and row[field] < 0:
                raise ValueError(f'Invalid {field} for {key}')
        if row['first'] is not None and not row['source'].strip():
            raise ValueError(f'Missing first download evidence: {key}')
        result.append(row)
    return result


def snapshot(root, reddit, period):
    network = list(rows(root / 'reconciled.csv'))
    imported = {r['campaign'].strip() for r in network
                if r['level'] == 'campaign' and r['network'] == 'Reddit'}
    unmatched = defaultdict(Decimal)
    ads = defaultdict(lambda: [Decimal(0), 0, 0])
    for name in reddit:
        for r in rows(root / name):
            if r['Currency'] != 'USD':
                raise ValueError('Expected USD')
            values = ads[r['Ad Name']]
            spend = Decimal(r['Amount Spent (USD)'])
            group = r['Ad Group Name'].strip()
            if group not in imported:
                unmatched[group] += spend
            values[0] += spend
            values[1] += int(r['Impressions'])
            values[2] += int(r['Clicks'])
    views = defaultdict(int)
    for r in rows(root / 'detailed.csv'):
        if r['campaign'] and r['views'].isdigit():
            views[r['campaign'], r['surface']] += int(r['views'])
    return dict(period=period, search=search_sources(root), apple=apple_metrics(root),
                breakdowns=apple_breakdowns(root),
                network=network, decisions=decisions(root),
                missingGroups=[[group, float(cost)] for group, cost in
                               sorted(unmatched.items(), key=lambda pair: -pair[1]) if cost > 0],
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
