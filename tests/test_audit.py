import csv
import json
import tempfile
from collections import Counter
from pathlib import Path
from unittest import TestCase

from scripts.audit import classify
from scripts.build import ROOT, compile_data, read_parts
from scripts.site import publish


class Coverage(TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.target = Path(folder.name)/'v1'
        cls.data = compile_data(read_parts(ROOT/'data'))
        publish(cls.data, cls.target.parent)
        cls.audit = json.loads((cls.target/'audit.json').read_text())
        cls.rows = {r['id']:r for r in cls.audit['rows'] if r['counted']}

    def test_denominators_and_owners(self):
        self.assertEqual(len(self.rows),1200)
        counts = Counter(r['area'] for r in self.rows.values())
        self.assertEqual(len(counts),22)
        areas = [area for o in self.audit['owners'] for area in o['areas']]
        self.assertCountEqual(areas,list(counts))
        self.assertEqual([counts[k] for k in ['mext-jhs-d','mext-i','mext-ii','SDF','SE']],[8,24,25,39,127])
        self.assertEqual(sum(bool(r['focus']) for r in self.rows.values()),166)
        self.assertNotIn('j17.SDF',self.rows)

    def test_snapshot_and_distinct_targets(self):
        b = self.audit['initial']
        self.assertEqual((len(b['courses']),len(b['lessons'])),(14,152))
        self.assertEqual(sum(r['previous']=='部分対応' for r in self.rows.values()),12)
        self.assertEqual(sum(r['state']=='部分対応' for r in self.rows.values()),25)
        self.assertEqual(sum(len(r['extra']) for r in self.rows.values()),100)
        self.assertEqual(sum(bool(r['extra']) for r in self.rows.values()),93)
        self.assertEqual(self.rows['j17.SDF.development-methods.outcome5']['state'],'未確認')
        self.assertEqual(self.rows['j17.SDF.development-methods.outcome7']['state'],'部分対応')
        self.assertEqual(self.rows['j17.PD.parallel-performance.outcome2']['extra'],[])

    def test_level_is_not_a_review(self):
        for status,n,result in [('partial',3,'部分対応'),('reviewed',1,'部分対応'),('reviewed',2,'確認済み')]:
            self.assertEqual(classify({'expected':2},[dict(status=status,level=n)])[0],result)

    def test_csv(self):
        for suffix,count in [('all',2545),('targets',1200)]:
            with (self.target/f'audit-{suffix}.csv').open(encoding='utf-8-sig',newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),count)
            self.assertEqual(len({r['項目ID'] for r in rows}),count)
            self.assertEqual({r['項目ID'] for r in rows if r['分母']=='1'},set(self.rows))
            for row in rows:
                self.assertTrue(row['担当Issue'].startswith('https://github.com/'))
                self.assertNotIn(None,row)
                if row['単元']:
                    self.assertTrue(row['固定根拠'] and row['評価課題'])
