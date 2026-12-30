"""Check build coverage and campaign evidence before spending. No user-level joins."""
import argparse
import subprocess
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from apple import SOURCES, UNLOCK, latest

# Only builds with a verified copy destination. Update after archive inspection.
COPY_VERSIONS = {'1.2.3', '1.2.4', '1.2.5', '1.2.6'}
ROOT = Path(__file__).resolve().parents[1]


def report(folder):
    builds = defaultdict(Counter)
    sources = defaultdict(Counter)
    surfaces = defaultdict(Counter)
    detail = defaultdict(Counter)
    dates = defaultdict(set)
    for number, day, row in latest(folder, usage=True):
        if number > 14 or row.get('Pre-Order', '').strip():
            continue
        surface = row['Source Type'], row.get('Page Type') or 'Unavailable'
        if number == 14:
            if row['Event'] == 'Page view' and surface[1] in ('Product page', 'Store sheet'):
                surfaces[surface]['views'] += int(row['Counts'])
                dates['views'].add(date.fromisoformat(day))
            continue
        if number in (3, 4, 5, 6):
            if row['Download Type'] != 'First-time download':
                continue
            if number in (5, 6) and row['Event'] != 'Install':
                continue
            metric = 'first' if number in (3, 4) else 'installs'
            count = int(row['Counts'])
        elif number in (7, 8):
            metric, count = 'sessions', int(row['Sessions'])
        elif row['Content Apple Identifier'] == UNLOCK and Decimal(row['Proceeds in USD']) >= 0:
            metric = 'unlocks' if Decimal(row['Proceeds in USD']) else 'free'
            count = int(row['Purchases'])
        else:
            continue
        if number in (4, 6, 8, 13):
            ref = row['Source Info']
            # Keep each breakdown independent, including a campaign spanning several sources.
            for label, value in [('campaign', row['Campaign']), ('referrer', SOURCES.get(ref, ref)),
                                 ('page', row['Page Title'])]:
                if value and value.lower() not in ('unavailable', 'default product page'):
                    detail[label, value][metric] += count
            continue
        dates[metric].add(date.fromisoformat(day))
        sources[row['Source Type']][metric] += count
        if metric in ('first', 'unlocks', 'free'):
            surfaces[surface][metric] += count
        if metric in ('first', 'installs', 'sessions'):
            builds[row['App Version']][metric] += count

    if not dates['first']:
        raise ValueError('Missing standard first downloads')
    print('UTC. Excludes identified preorders. Unlocks count positive proceeds only.')
    print('Free counts zero-proceeds unlocks such as offer codes. Separate giveaway downloads before judging growth or ad cost.')
    for metric in ('first', 'views', 'installs', 'sessions', 'unlocks', 'free'):
        days = dates[metric]
        print(metric, f'{min(days)} to {max(days)}' if days else 'unknown')
    print('Usage sharing sample only for installs and sessions. Sessions include returning players.')
    print('Independent breakdowns. Never add tables or treat these as a matched funnel.')
    for name, table in [('version', builds), ('source', sources), ('surface', surfaces), ('detail', detail)]:
        keys = ['first', 'views'] if name == 'surface' else ['first', 'installs', 'sessions']
        if name != 'version':
            keys += ['unlocks', 'free']
        print(' | '.join([name, *keys]))
        for key, values in sorted(table.items()):
            label = ' / '.join(key) if name in ('surface', 'detail') else key
            print(' | '.join([label, *(str(values.get(k, '?')) for k in keys)]))
    if not any(builds[v]['first'] > 0 for v in COPY_VERSIONS):
        print('HOLD: no first downloads reported on a verified Tenjin copy build.')
    else:
        print('Copy build observed. Check Apple copies separately for attributed channels.')
    if not any(k == 'campaign' and v['unlocks'] for (k, _), v in detail.items()):
        print('Tagged purchase counts unavailable in detailed API data. Check Apple Metrics campaign exports.')
    print('Compare acquisition cost with net proceeds at equal cohort age. $1 per first is a reference only.')
    return min(dates['first'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, nargs='?', help='Reuse a private Apple export offline')
    args = parser.parse_args()
    if args.folder:
        report(args.folder)
        return
    path = subprocess.check_output(['node', 'Attribution/fetch.mjs'], cwd=ROOT, text=True).strip()
    print('Private Apple exports', path)
    start = report(Path(path))
    end = datetime.now(timezone.utc).date()
    print('Tenjin through current partial UTC day. Receipt dates differ from acquisition dates.', flush=True)
    for group in ('channel', 'skan-apple-events', 'skan-network-events'):
        subprocess.run(['node', 'Scripts/marketing-live.mjs', 'tenjin', str(start), str(end),
                        '--group', group], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
