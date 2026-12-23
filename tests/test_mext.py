"""Check the structure against the numbered clauses in the two MEXT notices."""
import json
import unittest

from scripts.build import ROOT, compile_data


class MextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = json.loads((ROOT / 'data/mext.json').read_text())
        cls.catalog = compile_data([source])
        cls.items = {row['id']: row for row in cls.catalog['items']}

    def test_outline(self):
        # Printed pages. The final inquiry has no ア/イ subdivision.
        pages = {'jhs-d': ['134', '134', '134', '135'],
                 'i': ['190–191', '191', '191', '191–192'],
                 'ii': ['192–193', '193', '193', '193–194', '194']}
        expected = set()
        for subject, numbers in pages.items():
            for number, page in enumerate(numbers, 1):
                key = f'mext-{subject}-{number}'
                section = self.items[key]
                self.assertEqual(section['standard'], 'mext-' + subject)
                self.assertEqual(section['version'], '2017' if subject == 'jhs-d' else '2018')
                self.assertIn(f'({number}) p.{page}', section['locator'])
                self.assertTrue(section['details']['activity'])
                expected.add(key)
                if key == 'mext-ii-5':
                    self.assertEqual(section['kind'], 'inquiry')
                    continue
                self.assertEqual(section['kind'], 'section')
                for letter, kana in [('a', 'ア'), ('i', 'イ')]:
                    for sub in ([''] if subject == 'jhs-d' else ['1', '2', '3']):
                        child = f'{key}-{letter}' + ('-' + sub if sub else '')
                        expected.add(child)
                        row = self.items[child]
                        self.assertEqual(row['parent'], key)
                        code = kana + (f"({'アイウ'[int(sub)-1]})" if sub else '')
                        self.assertIn(f'({number}){code} p.', row['locator'])
                        kind = 'knowledge' if key == 'mext-ii-1' else 'knowledge-skills'
                        self.assertEqual(row['kind'], kind if letter == 'a'
                                         else 'thinking-judgement-expression')
        self.assertEqual(expected, set(self.items))

    def test_sources_and_unmapped(self):
        sources = {s['id']: s['url'] for s in self.catalog['standards']}
        self.assertEqual(set(sources), {'mext-jhs-d', 'mext-i', 'mext-ii'})
        self.assertFalse(self.catalog['mappings'])
        leaves = [r for r in self.items.values() if r['kind'] != 'section']
        self.assertEqual(len(leaves), 57)
        for row in leaves:
            self.assertTrue(row['summary'])
            printed = int(row['locator'].split(' p.')[1].split('–')[0])
            self.assertEqual(row['url'], sources[row['standard']] + f'#page={printed + 2}')
