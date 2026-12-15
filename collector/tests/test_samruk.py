"""Samruk public detail supplement and time boundaries."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import radar


class Samruk(unittest.TestCase):
    def test_backfill(self):
        rows = radar.verified_samruk(radar.parse_iso('2026-11-25'))
        self.assertEqual(len(rows), len({r['key'] for r in rows}))
        for r in rows:
            self.assertIn('item/' + r['ref'] + '/advert', r['url'])
            self.assertTrue(r['org'])
            self.assertLess(radar.parse_iso(r['opens_at']), radar.parse_iso(r['closes_at']))

    def test_clock(self):
        row = dict(status='Опубликовано', deadline='2026-12-18',
                   opens_at='2026-12-17T10:00:00+05:00', closes_at='2026-12-18T10:00:00+05:00')
        for stamp, expected in [('17T04:59', False), ('17T05:00', True), ('18T05:00', False)]:
            now = radar.parse_iso('2026-12-' + stamp + 'Z')
            self.assertEqual(radar.is_open(row, now.date().isoformat(), now), expected)

    def test_bad_page(self):
        with patch.object(radar, 'fetch', return_value={}):
            with self.assertRaises(ValueError):
                radar.src_zaksk(radar.load_config(), radar.parse_iso('2026-11-25'), None)

    def test_live_priority(self):
        now = radar.datetime.now(radar.timezone.utc)
        row = radar.verified_samruk(radar.parse_iso('2026-11-25'))[0]
        with tempfile.TemporaryDirectory() as d, patch.dict(radar.SOURCES, {
            'zaksk': lambda *_: [dict(row, status='Отменено', org='')]
        }):
            out = radar.main(['--only', 'zaksk', '--days', str(max(400, (now.year-2025)*366)),
                              '--out', d+'/r.json', '--db', d+'/d.sqlite'])
            found = [i for i in out['items'] if i['key'] == row['key']]
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]['status'], 'Отменено')
            self.assertEqual(found[0]['org'], row['org'])
