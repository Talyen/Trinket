"""Exercise private marketing reports using only synthetic fixtures."""

import io
import os
from contextlib import redirect_stdout
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from script_test_support import ROOT, run_captured
import marketing
from AdReview import gallery, performance


class MarketingTests(unittest.TestCase):
    def test_quarantine_invalid_and_reused_campaign_links(self):
        base = 'https://apps.apple.com/us/app/trinket/id6811284921?pt=129447770&mt=8&ct='
        link = base + 'tr-v2-short'
        command = ['node', 'Scripts/marketing-live.mjs', 'links', link]
        result = run_captured(command + [base + 'trinket-r26-mx'], cwd=ROOT, expected=0)
        self.assertIn('tr-v2-short | default page', result.stdout)
        for invalid in [link, base + 'tr-a&ct=tr-b', base.replace('129447770', '123') + 'tr-a',
                        base.replace('apps.apple.com', 'example.com') + 'tr-a']:
            run_captured(command + [invalid], cwd=ROOT, expected=1)

    def test_build_coverage_excludes_preorders_revisions_and_usage_from_first_downloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            header = ('Date\tApp Apple Identifier\tSource Type\tApp Version\tPre-Order\tDownload Type\tCounts\tEvent\n')
            row = '2026-12-25\t6811284921\tApp referrer\t1.2.3\t\tFirst-time download\t8\tInstall\n'
            (folder / '3-2026-12-25-0.tsv').write_text(header + row)
            revised = row.replace('1.2.3', '1.2.1') + row.replace('\t\tFirst', '\tPre-order\tFirst')
            (folder / '3-2026-12-26-0.tsv').write_text(header + revised)
            (folder / '5-2026-12-26-0.tsv').write_text(header + row)
            purchases = ('Date\tApp Apple Identifier\tSource Type\tContent Apple Identifier\tProceeds in USD\tPurchases\n'
                         '2026-12-25\t6811284921\tApp referrer\t6811501717\t0.00\t15\n'
                         '2026-12-25\t6811284921\tApp referrer\t6811501717\t3.50\t1\n')
            (folder / '12-2026-12-26-0.tsv').write_text(purchases)
            views = ('Date\tApp Apple Identifier\tSource Type\tPage Type\tEvent\tCounts\n'
                     '2026-12-25\t6811284921\tApp referrer\tProduct page\tPage view\t40\n'
                     '2026-12-25\t6811284921\tApp referrer\tProduct page\tTap\t9\n')
            (folder / '14-2026-12-26-0.tsv').write_text(views)
            cmd = ['python3', '-B', 'Attribution/measurement.py', tmp]
            result = run_captured(cmd, cwd=ROOT, expected=0)
            self.assertIn('HOLD:', result.stdout)
            self.assertIn('1.2.3 | ? | 8 | ?', result.stdout)
            self.assertIn('App referrer | 8 | 8 | ? | 1 | 15', result.stdout)
            self.assertIn('App referrer / Product page | ? | 40 | ? | ?', result.stdout)
            (folder / '3-2026-12-27-0.tsv').write_text(header + row)
            self.assertIn('Copy build observed', run_captured(cmd, cwd=ROOT, expected=0).stdout)

    def test_creative_review_pauses_only_measured_losers(self):
        header = run_captured(['python3', 'Scripts/creative_trials.py', '--header'], cwd=ROOT, expected=0).stdout
        rows = [f'TikTok,round,{name},{name},Control,same,20,20,{spend},9000,{starts},{held},,,'
                for name, spend, starts, held in [('Control', 20, 1000, 300), ('Winner', 20, 1000, 400),
                                                  ('Loser', 20, 1000, 100), ('Sparse', '', 50, 40)]]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'round.csv'
            path.write_text(header + '\n'.join(rows) + '\n')
            result = run_captured(['python3', 'Scripts/creative_trials.py', str(path)], cwd=ROOT, expected=0).stdout
        for expected in ('reported spend USD 60.00 (1 unreported)', '1 CANDIDATE Winner', '2 CANDIDATE Control',
                         '3 PAUSE Loser', 'HOLD Sparse'):
            self.assertIn(expected, result)

    def test_tenjin_filters_app_and_network_across_pages_and_preserves_unknowns(self):
        stub = """
        globalThis.fetch = async (url, options) => {
          const {origin, pathname, searchParams: q} = new URL(url)
          if (origin !== 'https://api.tenjin.com' || pathname !== '/v2/reports/spend' ||
              options.method !== 'GET' || options.headers.Authorization !== 'Bearer synthetic' ||
              q.get('group_by') !== 'campaign') throw Error('unexpected request')
          const row = {platform:'ios', store_id:'6811284921', ad_network_name:'Reddit',
            name:'R28', spend:0.56, impressions:200, clicks:2, installs:0, tracked_installs:null}
          const records = q.get('page') === '1'
            ? [{...row, store_id:'other'}, {...row, ad_network_name:'Meta'}] : [row]
          return {ok:true, json:async () => ({
            meta:{count:3, start_date:'2026-12-25', end_date:'2026-12-25', granularity:'totals-daily'},
            data:records.map(attributes => ({attributes}))
          })}
        }
        process.argv = ['node','report','reddit','2026-12-25']
        await import('./Scripts/marketing-live.mjs')
        """
        with tempfile.TemporaryDirectory() as tmp:
            result = run_captured(['node', '--input-type=module', '-e', stub], cwd=ROOT, expected=0,
                                  env=dict(PATH=os.environ['PATH'], HOME=tmp, TRINKET_TENJIN_TOKEN='synthetic'))
        self.assertEqual(result.stdout.splitlines()[1:], ['Reddit / R28 | 0.56 | 200 | 2 | 0 | ?'])
        self.assertNotIn('synthetic', result.stdout + result.stderr)

    def test_skan_events_separate_sources_and_keep_hidden_values_unknown(self):
        stub = """
        const source = process.env.SOURCE
        globalThis.fetch = async url => {
          const {pathname, searchParams: q} = new URL(url)
          if (pathname !== '/v2/reports/' + source ||
              q.get('group_by') !== (source === 'skan_apple' ? 'channel,app,conversion_value'
                : 'channel,app,campaign,conversion_value')) throw Error('wrong report')
          const row = {platform:'ios', store_id:'6811284921', ad_network_name:'TikTok',
            campaign_name:'T6', first_download_count:2, redownload_count:1, conversion_value_count:3}
          return {ok:true, json:async () => ({
            meta:{count:4, start_date:'2026-12-25', end_date:'2026-12-25', granularity:'totals-daily'},
            data:[1,0,null,2].map(conversion_value => ({attributes:{...row, conversion_value}}))
          })}
        }
        process.argv = ['node','report','tenjin','2026-12-25','--group', process.env.GROUP]
        await import('./Scripts/marketing-live.mjs')
        """
        for group, source in [('skan-apple-events', 'skan_apple'), ('skan-network-events', 'skan_ad_network')]:
            with self.subTest(group=group), tempfile.TemporaryDirectory() as tmp:
                result = run_captured(['node', '--input-type=module', '-e', stub], cwd=ROOT, expected=0,
                                      env=dict(PATH=os.environ['PATH'], HOME=tmp, TRINKET_TENJIN_TOKEN='synthetic',
                                               GROUP=group, SOURCE=source))
                suffix = '' if source == 'skan_apple' else ' / T6'
                self.assertEqual(result.stdout.splitlines()[1:], [
                    f'TikTok / CV {label}{suffix} | 2 | 1 | 3'
                    for label in ['1 paid unlock', '0 open', 'unknown', '2 unmapped']])

    def test_campaign_reports_isolate_tokens_units_and_missing_metrics(self):
        stub = """
        const responses = {
          'api.ads.apple.com': { result: { rows: [{metadata:{name:'A'}, totalMetrics:{taps:0}}] },
            pagination:{totalCount:1} },
          'googleads.googleapis.com': { results: [{campaign:{name:'G'}, customer:{currencyCode:'USD'},
            metrics:{costMicros:'1200000', impressions:'50', clicks:'0'}}] },
          'graph.facebook.com': { data: [{campaign_name:'M', spend:'0', clicks:'0'}], paging:{next:'private'} },
          'ads-api.reddit.com': { data: {metrics:[{campaign_id:'R', spend:30000, currency:'CAD'}]}, pagination:{} },
          'business-api.tiktok.com': { code:0, data:{list:[{metrics:{campaign_name:'T',clicks:'2'}}],
            page_info:{total_page:1}} }
        }
        globalThis.fetch = async (url, options) => {
          const host = new URL(url).hostname
          const token = options.headers.Authorization || options.headers['Access-Token']
          if (!token.endsWith('secret-' + host)) throw Error('wrong credential')
          return {ok:true, json:async () => responses[host]}
        }
        process.argv = ['node','report','all','2026-12-24']
        await import('./Scripts/marketing-live.mjs')
        """
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(PATH=os.environ['PATH'], HOME=tmp, TRINKET_META_VERSION='v24.0',
                       TRINKET_GOOGLE_DEVELOPER_TOKEN='private')
            for name, host in zip(('APPLE', 'GOOGLE', 'META', 'REDDIT', 'TIKTOK'),
                                  ('api.ads.apple.com', 'googleads.googleapis.com', 'graph.facebook.com',
                                   'ads-api.reddit.com', 'business-api.tiktok.com')):
                env[f'TRINKET_{name}_ACCOUNT'] = '123'
                env[f'TRINKET_{name}_TOKEN'] = 'secret-' + host
            result = run_captured(['node', '--input-type=module', '-e', stub], env=env, cwd=ROOT, expected=0)
        for row in ('A | ? ? | ? | 0', 'G | 1.2 USD | 50 | 0', 'M | 0 ? | ? | 0',
                    'R | 0.03 CAD | ? | ?', 'T | ? ? | ? | 2', 'PARTIAL'):
            self.assertIn(row, result.stdout)
        self.assertNotRegex(result.stdout + result.stderr, 'private|secret')

    def test_cached_report_keeps_scope_unknown_and_exact_campaign(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(marketing, 'REPORTS', Path(tmp)):
            folder = Path(tmp) / '2026-12-25'
            folder.mkdir()
            (folder / 'acquisition-US.csv').write_text(
                'scope,campaign,first\ndetailed,T6,unknown\ndetailed,T60,0\n')
            output = io.StringIO()
            with patch('sys.argv', ['marketing.py', 't6', '--report', folder.name]), redirect_stdout(output):
                marketing.main()
            self.assertIn('detailed | T6 | unknown', output.getvalue())
            self.assertNotIn('T60', output.getvalue())

    def test_apple_breakdowns_keep_overlapping_sources_and_suppressed_days_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder, count in [('app-referrer', '3'), ('product-page', '-')]:
                path = root / folder
                path.mkdir()
                (path / 'trinket!-first_time_downloads-example.csv').write_text(
                    'Name,Trinket!\nStart Date,12/24/26\nEnd Date,12/25/26\n'
                    f'Date,Shared First-Time Downloads\n12/24/26,2\n12/25/26,{count}\n')
            reports = performance.apple_breakdowns(root)
            self.assertIsNone(performance.apple_metrics(root))
            self.assertEqual(reports['Referring app']['rows'], [['Shared', '—', 5, '—']])
            self.assertEqual(reports['Product page']['rows'], [])
            self.assertEqual(reports['Product page']['daily'], [['2026-12-24', 'Shared', '—', 2, '—']])

    def test_dashboard_distinguishes_blank_from_confirmed_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'decisions.csv').write_text(
                'platform,experiment,period,action,reason,spend,impressions,clicks,views,first,purchases,source\n'
                'Test,T6,day,hold,lag,1,10,0,,,,\n')
            row, = performance.decisions(Path(tmp))
            self.assertIsNone(row['first'])
            self.assertEqual(row['clicks'], 0)
            template = (ROOT / 'Scripts/AdReview/index.html').read_text()
            self.assertEqual(template.count('/*snapshot*/null'), 1)

    def test_gallery_keeps_original_capture_link_and_escapes_copy(self):
        html = gallery.render({'en-US': dict(name='A&B', subtitle='Test', keywords='word',
                                             phone=[{'file': 'fox.png'}], pad=[])})
        self.assertIn('A&amp;B', html)
        self.assertIn('href="fox.png"', html)
