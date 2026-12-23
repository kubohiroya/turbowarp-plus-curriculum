import unittest
from jsonschema import ValidationError
from scripts.build import compile_data, encode, SCHEMA, Draft202012Validator


def example():
    url = 'https://example.org/lesson'
    sha = 'a'*40
    return dict(schema=1, standards=[dict(id='s', title='標準', version='1', url=url)],
                items=[dict(id='i', standard='s', title='項目', version='1', kind='goal', url=url, locator='p1')],
                courses=[dict(id='c', repo=url, sha=sha, title='講座')],
                lessons=[dict(id='u', course='c', title='単元', aliases=['old'], url=url)],
                mappings=[dict(lesson='c/old', item='i', version='1', level=1, status='reviewed',
                               evidence=url, sha=sha, reason='実習の説明課題')],
                paths=[dict(id='p', stage='L1', title='中学', lessons=['c/u'])])


class Contract(unittest.TestCase):
    def test_contract(self):
        Draft202012Validator.check_schema(SCHEMA)
        a = compile_data([example()])
        self.assertEqual(a['mappings'][0]['lesson'], 'c/u')
        self.assertEqual(encode(a), encode(compile_data([example()])))

    def test_invalid(self):
        for name, mod in [('items',dict(parent='missing')), ('items',dict(version='2')),
                          ('lessons',dict(requires=['c/old'])), ('lessons',dict(retired=True)),
                          ('courses',dict(aliases=['c'])), ('mappings',dict(sha='b'*40)),
                          ('mappings',dict(evidence=None)), ('mappings',dict(status='unknown')),
                          ('paths',dict(lessons=['c/old','c/u']))]:
            with self.subTest(mod=mod), self.assertRaises((ValueError, ValidationError)):
                x = example()
                x[name][0].update(mod)
                compile_data([x])

    def test_no_evidence(self):
        x = example()
        del x['mappings'][0]['evidence']
        with self.assertRaises(ValueError):
            compile_data([x])

    def test_alias_cycle_and_nonmutation(self):
        x = example()
        x['paths'][0]['lessons'] = ['c/old']
        compile_data([x])
        self.assertEqual(x['paths'][0]['lessons'], ['c/old'])
        x['lessons'][0]['requires'] = ['c/b']
        x['lessons'].append(dict(course='c', id='b', title='B', url='https://example.org/b', requires=['c/old']))
        with self.assertRaises(ValueError):
            compile_data([x])

    def test_required_level_and_unassessed(self):
        x = example()
        x['items'][0]['expected'] = 3
        with self.assertRaises(ValueError):
            compile_data([x])
        x['mappings'][0]['status'] = 'partial'
        self.assertEqual(compile_data([x])['mappings'][0]['level'], 1)
        x['mappings'] = []
        self.assertEqual(len(compile_data([x])['items']), 1)
