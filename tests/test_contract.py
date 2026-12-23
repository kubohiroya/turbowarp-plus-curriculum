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


class ActivityEvidence(unittest.TestCase):
    def mapping(self):
        data = example()
        row = data['mappings'][0]
        row.update(level=2, status='partial', evidence='https://example.org/lesson/blob/'+'a'*40+'/story/lesson.yml#L2',
                   assessments=[dict(id='exercise', version=1, anchor='practice-0', type='task',
                                     artifact='検査結果', condition='実機', gap='独力での実装')])
        return data, row, row['assessments'][0]

    def test_evidence_is_additive(self):
        data, row, activity = self.mapping()
        self.assertEqual(compile_data([data])['mappings'][0]['assessments'], [activity])
        row['status'] = 'reviewed'
        with self.assertRaisesRegex(ValueError, 'unresolved'):
            compile_data([data])
        del activity['gap']
        compile_data([data])

    def test_require_evidence_and_unique_id(self):
        for change in ('duplicate', 'wrong repo', 'missing gap', 'choice'):
            data, row, activity = self.mapping()
            if change == 'duplicate':
                row['assessments'].append(activity.copy())
            elif change == 'wrong repo':
                row['evidence'] = 'https://example.org/unpinned'
            elif change == 'missing gap':
                del activity['gap']
            else:
                activity['type'] = 'single'
            with self.subTest(change=change), self.assertRaises(ValueError):
                compile_data([data])

    def test_never_publish_responses(self):
        data, _, activity = self.mapping()
        activity['response'] = 'private'
        with self.assertRaises(ValidationError):
            compile_data([data])
