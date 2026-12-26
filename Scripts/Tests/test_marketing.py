"""Exercise private marketing reports using only synthetic fixtures."""

import io
from contextlib import redirect_stdout
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from script_test_support import ROOT
import marketing
from AdReview import gallery, performance


class MarketingTests(unittest.TestCase):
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
