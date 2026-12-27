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
        self.assertEqual(sum(bool(r['focus']) for r in self.rows.values()),440)
        self.assertNotIn('j17.SDF',self.rows)

    def test_snapshot_and_distinct_targets(self):
        b = self.audit['initial']
        self.assertEqual((len(b['courses']),len(b['lessons'])),(14,152))
        self.assertEqual(sum(r['previous']=='部分対応' for r in self.rows.values()),12)
        self.assertEqual(sum(r['state']=='部分対応' for r in self.rows.values()),100)
        self.assertEqual(sum(len(r['extra']) for r in self.rows.values()),98)
        self.assertEqual(sum(bool(r['extra']) for r in self.rows.values()),92)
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

    def test_review(self):
        self.assertEqual(Counter(r['category'] for r in self.rows.values()),
                         {'A':139,'B':165,'C':193,'未精査':703})
        sheets={}
        for name,count in [('school',54),('development',95),('security',16),('intelligence',19),('management',15)]:
            text=(self.target/(name+'.json')).read_text()
            self.assertNotRegex(text.lower(),r'sql|python|alloy|booking\.als|festival-v1')
            batch=json.loads(text)
            self.assertEqual(len({x['id'] for x in batch.values()}),count)
            with (self.target/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
                self.assertEqual({r['項目ID']:r['課題ID'] for r in csv.DictReader(f)},
                                 {k:v['id'] for k,v in batch.items()})
            sheets.update(batch)
        self.assertEqual(len(sheets),304)
        for k,r in self.rows.items():
            self.assertEqual(k in sheets,r['category'] in ('A','B'))
            if r['category']!='未精査':
                self.assertTrue(r['reason'])
            if r['category']=='C':
                self.assertFalse(r['extra'] or r['activity'])
            if k in sheets:
                s=sheets[k]
                self.assertEqual(s['id'],r['activity'])
                self.assertEqual(len(set(s['criteria'])),2)
                self.assertEqual(set(s['related']),{j for j,y in sheets.items() if y['id']==s['id']})
                self.assertTrue(s['guide'] and s['editor'] and s['pin'])
        for name in ['../booking.als','../festival-v1.csv','library_lab.py','library-data.json']:
            self.assertFalse((self.target/name).exists())

    def test_activity_sources(self):
        for table,code,lab in [('management','work-information-management-concepts','library'),
                               ('intelligence','work-natural-language-processing','inquiry')]:
            batch=json.loads((self.target/(table+'.json')).read_text())
            records=[s for s in batch.values() if s['id']==code]
            self.assertTrue(records)
            for s in records:
                self.assertTrue(s['sources'][0][1].endswith('/'+lab+'/'))
                self.assertIn('/docs/'+lab+'/',s['sources'][1][1])
