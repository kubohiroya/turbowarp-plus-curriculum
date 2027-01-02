import unittest
from collections import Counter
from scripts.inventory import ROOT, REVISIONS, OVERRIDES, SECONDARY, APPLY, links, read

DATA = read(ROOT/'data/inventory.json')


class Inventory(unittest.TestCase):
    def test_source_totals_and_references(self):
        self.assertEqual({c['id']: c['sha'] for c in DATA['courses']}, REVISIONS)
        counts = Counter(x['course'] for x in DATA['lessons'])
        self.assertEqual(counts.pop('parallel'), 15)
        self.assertEqual(counts.pop('algorithms'), 15)
        self.assertEqual(counts.pop('component-design'), 15)
        self.assertEqual(counts.pop('programming-basics'), 19)
        self.assertEqual(counts.pop('github'), 10)
        self.assertEqual((len(counts), sum(counts.values())), (14, 201))
        self.assertEqual(counts['intro'], 76)
        self.assertEqual(counts['git'], 25)
        for unit in DATA['lessons']:
            self.assertIn('/blob/' + REVISIONS[unit['course']] + '/story/', unit['url'])
            self.assertIn('#L', unit['url'])
            self.assertTrue(unit['assessment'])
        ids = Counter(x['id'] for x in DATA['lessons'])
        for uid in APPLY.union(' '.join((*OVERRIDES.values(), *SECONDARY.values())).split()):
            self.assertEqual(ids[uid], 1, uid)

    def test_review_boundaries(self):
        units = DATA['lessons']
        git = [u['environment'] for u in units if u['course']=='git']
        self.assertEqual([x[:2] for x in git], ['前編']*10 + ['後編']*5 + ['応用']*10)
        self.assertEqual(sum(any(a.startswith('操作待ち') for a in u['activities']) for u in units), 30)
        planned = {x['id'] for x in units if x['notes']=='計画のみ'}
        self.assertEqual(len(planned), 0)
        self.assertEqual({m['lesson'].split('/')[1] for m in DATA['mappings'] if m['level']==0}, planned)
        unit = next(u for u in units if u['id']=='debugging-repair')
        changed = list(links(dict(id='debugging', sha='a'*40), unit, unit['url'], False))
        self.assertTrue(changed)
        self.assertTrue(all(m['status']=='unknown' and m['level']==0 for m in changed))

    def test_intro_transfer_evidence(self):
        from scripts.inventory import TRANSFER_AREAS
        tasks = {l['id']:l['transfer'] for l in DATA['lessons'] if 'transfer' in l}
        self.assertEqual(len(tasks),42)
        self.assertEqual(tasks.keys(),TRANSFER_AREAS.keys())
        for uid,t in tasks.items():
            rows = [m for m in DATA['mappings'] if m['lesson']=='intro/'+uid]
            self.assertEqual(len(rows),1)
            m = rows[0]
            self.assertEqual((m['item'],m['status'],m['level']),('j17.'+TRANSFER_AREAS[uid],'partial',2))
            self.assertEqual(m['evidence'],t['evidence'])
            self.assertIn(t['record'],m['reason'])
