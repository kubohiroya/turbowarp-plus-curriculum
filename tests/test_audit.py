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
        self.assertEqual(sum(r['state']=='部分対応' for r in self.rows.values()),98)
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

    def test_school(self):
        tasks=json.loads((self.target/'school.json').read_text())
        self.assertEqual(set(tasks),{k for k in self.rows if k.startswith('mext-')})
        self.assertEqual(len({r['id'] for r in tasks.values()}),57)
        self.assertEqual(Counter(r['standard'] for r in tasks.values() if r['decision']=='部分対応'),
                         {'mext-jhs-d':4,'mext-i':12,'mext-ii':11})
        self.assertEqual(sum(r['previous']=='部分対応' for r in tasks.values()),8)
        for uid,r in tasks.items():
            self.assertEqual(r['decision'].removeprefix('直接根拠は'),self.rows[uid]['state'])
            self.assertEqual(len(set(r['criteria'])),2)
            self.assertIn('/blob/',r['pin'])
            self.assertTrue(r['artifact'] and r['condition'])
            self.assertTrue(r['kind']=='code' or len(r['sources'])==2)
        with (self.target/'school.csv').open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual([r['項目ID'] for r in rows],list(tasks))
        self.assertTrue(all(None not in r for r in rows))

    def test_development(self):
        rows=json.loads((self.target/'development.json').read_text())
        self.assertEqual(set(rows),{k for k,r in self.rows.items() if r['area'] in ('SDF','SE')})
        self.assertEqual(len(set(r['task'] for r in rows.values())),166)
        self.assertEqual(Counter(r['standard'] for r in rows.values() if r['decision']=='部分対応'),{'SDF':14,'SE':16})
        self.assertEqual(sum(r['previous']=='部分対応' for r in rows.values()),3)
        for k,r in rows.items():
            self.assertEqual(r['decision'],self.rows[k]['state'])
            self.assertEqual(bool(r['evidence']),r['decision']=='部分対応')
            self.assertEqual(len(set(r['criteria'])),2)
            self.assertRegex(r['pin'],r'/blob/[0-9a-f]{40}/.+#L[0-9]+$')
            self.assertIn('#page=',r['source'])

    def test_security(self):
        rows=json.loads((self.target/'security.json').read_text())
        self.assertEqual(set(rows),{k for k,r in self.rows.items() if r['area']=='IAS'})
        self.assertEqual(len({r['task'] for r in rows.values()}),99)
        self.assertEqual(Counter(r['decision'] for r in rows.values()),{'部分対応':13,'未確認':86})
        self.assertEqual(sum(r['external'] for r in rows.values()),19)
        for key,r in rows.items():
            self.assertEqual(r['decision'],self.rows[key]['state'])
            self.assertEqual(r['previous'],'未確認')
            self.assertEqual(len(set(r['criteria'])),2)
            self.assertEqual(r['external'],'外部補完' in r['condition'])
            self.assertRegex(r['pin'],r'/blob/[0-9a-f]{40}/.+#L[0-9]+$')
            self.assertIn('#page=',r['source'])
            self.assertTrue((self.target.parent/r['sources'][1][1]).is_file())
        with (self.target/'security.csv').open(encoding='utf-8-sig') as stream:
            self.assertEqual(len(list(csv.reader(stream))),100)

    def test_intelligence(self):
        rows=json.loads((self.target/'intelligence.json').read_text())
        self.assertEqual(set(rows),{k for k,r in self.rows.items() if r['area']=='IS'})
        self.assertEqual(len({r['task'] for r in rows.values()}),80)
        self.assertEqual(Counter(r['decision'] for r in rows.values()),{'部分対応':4,'未確認':76})
        self.assertEqual(sum(r['external'] for r in rows.values()),43)
        for key,r in rows.items():
            self.assertEqual(r['decision'],self.rows[key]['state'])
            self.assertEqual(bool(r['evidence']),r['decision']=='部分対応')
            self.assertEqual(len(set(r['criteria'])),2)
            self.assertEqual(r['external'],'外部補完' in r['condition'])
            self.assertRegex(r['pin'],r'/blob/[0-9a-f]{40}/.+#L[0-9]+$')
            self.assertIn('#page=',r['source'])
        self.assertFalse(rows['j17.IS.basic-machine-learning.outcome5']['evidence'])
        with (self.target/'intelligence.csv').open(encoding='utf-8-sig') as stream:
            self.assertEqual(len(list(csv.reader(stream))),81)

    def test_management(self):
        rows=json.loads((self.target/'management.json').read_text())
        self.assertEqual(set(rows),{k for k,r in self.rows.items() if r['area']=='IM'})
        self.assertEqual(len({r['task'] for r in rows.values()}),95)
        self.assertEqual(Counter(r['decision'] for r in rows.values()),{'部分対応':10,'未確認':85})
        self.assertEqual(sum(r['external'] for r in rows.values()),17)
        for key,r in rows.items():
            self.assertEqual(r['decision'],self.rows[key]['state'])
            self.assertEqual(bool(r['evidence']),r['decision']=='部分対応')
            self.assertEqual(len(set(r['criteria'])),2)
            self.assertEqual(r['external'],'外部補完' in r['condition'])
            self.assertRegex(r['pin'],r'/blob/[0-9a-f]{40}/.+#L[0-9]+$')
            self.assertIn('#page=',r['source'])
        self.assertFalse(rows['j17.IM.query-languages.outcome2']['evidence'])
        with (self.target/'management.csv').open(encoding='utf-8-sig') as stream:
            self.assertEqual(len(list(csv.reader(stream))),96)

    def test_library_lab(self):
        import runpy
        import sqlite3
        from contextlib import closing
        lab=runpy.run_path(str(self.target/'library_lab.py'))
        data=json.loads((self.target/'library-data.json').read_text())
        self.assertEqual(len(data['loans']),10)
        self.assertEqual(data['loans'][1]['book'],' b2 ')
        with closing(sqlite3.connect(':memory:',isolation_level=None)) as db:
            lab['load'](db)
            self.assertEqual(lab['counts'](db),(3,2,7))
            for a,b,err in [('L02','B2','PRIMARYKEY'),('L11','B9','FOREIGNKEY')]:
                self.assertEqual(lab['trial'](db,a,b),'ROLLBACK SQLITE_CONSTRAINT_'+err)
                self.assertEqual(lab['counts'](db),(3,2,7))
            self.assertEqual(lab['trial'](db,'L11','B2'),'COMMIT')
            self.assertEqual(lab['counts'](db),(4,4,14))
            query="SELECT loan FROM loans WHERE book='B2' ORDER BY loan"
            before=db.execute(query).fetchall()
            db.execute('CREATE INDEX by_book ON loans(book,loan)')
            self.assertEqual(before,db.execute(query).fetchall())
