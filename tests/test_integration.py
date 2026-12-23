from unittest import TestCase
from scripts.build import ROOT, compile_data, read_parts


class Curriculum(TestCase):
    def test_crosswalk(self):
        data = compile_data(read_parts(ROOT / 'data'))
        items = {i['id']: i for i in data['items']}
        courses = {c['id']: c for c in data['courses']}
        goals = set()
        for m in data['mappings']:
            if not m['level']:
                continue
            cid = m['lesson'].split('/')[0]
            self.assertTrue(m['evidence'].startswith(courses[cid]['repo']+'/blob/'+m['sha']+'/'))
            self.assertIn('#L', m['evidence'])
            goals.add(items[m['item']]['kind'])
        self.assertIn('outcome', goals)
        self.assertTrue({'knowledge-skills', 'thinking-judgement-expression'} <= goals)
        self.assertTrue(data['paths'])

    def test_report_counts(self):
        data = compile_data(read_parts(ROOT / 'data'))
        baseline = {x['lesson'] for x in data['mappings'] if x['level'] and not x['lesson'].startswith('parallel/')}
        self.assertEqual(len(baseline), 155)
        self.assertEqual(sum('対応なし' in x['notes'] for x in data['lessons']), 26)
