import csv
import gzip
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from analytics import forecast
from api import health, predict, read
from collect import FIELDS
from warehouse import clean, load

ROW = ['1','2025-04-01T10:00:00','2025-04-01T11:30:00','DOT','Street','BRONX','40.8','-73.9','Closed']


class PlatformTest(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(clean(ROW, Counter())[-1], 1.5)

    def test_invalid(self):
        row = ROW.copy()
        row[2], row[6] = '2024-01-01', '91'
        audit = Counter()
        self.assertEqual(clean(row, audit)[-3:], (None, None, None))
        self.assertEqual(audit, {'invalid_closure': 1, 'unmapped': 1})

    @patch.dict(os.environ, DATABASE_URL='')
    def test_repeatable_load(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.gz'
            with gzip.open(path, 'wt', newline='') as stream:
                csv.writer(stream).writerows([FIELDS, ROW, ROW, ['bad']])
            for _ in range(2):
                db, audit = load(path, Path(folder)/'test.db')
                self.assertEqual(audit, {'input':3, 'duplicates':1, 'loaded':1, 'rejected':1})
                self.assertEqual(db.execute('SELECT requests FROM daily_volume').fetchone()[0], 1)
                db.close()

    def test_weekly(self):
        result = forecast(list(range(1, 8))*6)
        self.assertEqual(result['next'], list(range(1, 8)))
        self.assertEqual(result['mae'], 0)

    def test_snapshot(self):
        r = read()
        total = health()['quality']['loaded']
        self.assertEqual(sum(r['areas']['Citywide']['series']), total)
        self.assertEqual(sum(sum(v['series']) for k,v in r['areas'].items() if k!='Citywide'), total)
        self.assertEqual(sum(x[2] for x in r['areas']['Citywide']['grid']) + r['audit'].get('unmapped',0), total)
        for area, problem, hours, n in r['model']['estimates'][:5]:
            self.assertEqual(predict(area, problem)['hours'], hours)
            self.assertTrue(0 <= hours <= 168 and n >= 30)
