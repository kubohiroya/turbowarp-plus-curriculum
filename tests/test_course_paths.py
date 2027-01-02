from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from graphlib import CycleError

from scripts.build import ROOT, compile_data, read_parts
from scripts.course_paths import read_overview, validate_overview, validate_unit_learning, SUPPLEMENTAL, LEVELS
from scripts.site import publish


class CoursePaths(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = compile_data(read_parts(ROOT / 'data'))
        cls.courses = cls.data['courses']
        cls.lessons = cls.data['lessons']
        cls.overview = read_overview(cls.courses, cls.lessons)
        cls.source = json.loads((ROOT/'overview/course-paths.json').read_text())
        cls.metadata = json.loads((ROOT/'overview/unit-learning.json').read_text())

    def test_git_units_open_their_part_and_local_work_needs_no_github(self):
        git = next(node for group in self.overview['groups'] for node in group['courses']
                   if node['id'] == 'git')
        units = git['unitLearning']
        self.assertEqual(len(units), 25)
        for part, first, last in [('local', 1, 10), ('github', 11, 15), ('applied', 16, 25)]:
            for number in range(first, last + 1):
                unit = units[number - 1]
                self.assertEqual(unit['path'], f'talk-lessons/{part}.html#chapter-{number:02}')
                if part == 'local':
                    self.assertNotIn('github', unit['environments'])

    def test_editor_links_follow_the_printed_unit_numbers(self):
        units = {u['id']: u for group in self.overview['groups'] for node in group['courses']
                 if node['id'] == 'intro' for u in node['unitLearning']}
        for uid, anchor in [('chapter_11', '11'), ('chapter_11_2', '11-2'), ('chapter_12', '12'),
                            ('keyword-search', '24'), ('chapter_52_2', '52-2'), ('chapter_56', '56')]:
            self.assertEqual(units[uid]['path'], 'talk-lessons/#chapter-' + anchor)
        self.assertEqual(len({u['path'] for u in units.values()}), len(units))
        self.assertNotIn('label', units['chapter_09'])
        self.assertEqual([units[u]['label'] for u in ('chapter_11_2', 'chapter_12', 'keyword-search', 'chapter_56')],
                         ['11-2', '12', '24', '56'])

    def test_every_active_course_once_and_export(self):
        nodes = [node for group in self.overview['groups'] for node in group['courses']]
        self.assertEqual(len(nodes), 21)
        self.assertEqual(sum(n['kind'] == 'activity' for n in nodes), 2)
        self.assertEqual({n['id'] for n in nodes if n['kind'] == 'course'}, {c['id'] for c in self.courses if not c.get('retired') and c['id'] not in SUPPLEMENTAL})
        self.assertEqual(len({n['id'] for n in nodes}), len(nodes))
        self.assertEqual(sum(n.get('units', 0) for n in nodes), 278)
        by_id = {n['id']: n for n in nodes}
        self.assertEqual(by_id['programming']['minutes'], 40)
        self.assertEqual(by_id['programming']['path'], 'programming/')
        self.assertEqual(by_id['tekona-workshop']['sourceRepo'], 'turbowarp-kamishibai-samples-tekona')
        self.assertEqual(by_id['tekona-workshop']['path'], 'ws40/')
        self.assertEqual(by_id['tekona-workshop']['recommendations'], [])
        self.assertEqual(by_id['programming-basics']['units'], 19)
        self.assertEqual(by_id['programming-basics']['entryLevel'], 'beginner')
        self.assertEqual(by_id['programming-basics']['exitLevel'], 'intermediate')
        self.assertEqual(by_id['intro']['units'], 76)
        self.assertEqual(by_id['intro']['recommendations'], [])
        self.assertEqual(by_id['kamishibai-authoring']['recommendations'], [])
        self.assertEqual(by_id['git']['entryLevel'], 'foundation')
        self.assertEqual(by_id['git']['exitLevel'], 'intermediate')
        self.assertEqual(by_id['debugging']['entryLevel'], 'beginner')
        self.assertEqual(by_id['pair-programming']['entryLevel'], 'beginner')
        self.assertEqual(by_id['parallel']['entryLevel'], 'foundation')
        self.assertEqual(by_id['parallel']['exitLevel'], 'advanced')
        for cid in ('pair-programming','parallel','algorithms','vibe-coding','component-design','refactoring'):
            for edge in by_id[cid]['recommendations']:
                self.assertTrue(edge['toUnits'])
        def edges(cid): return {e['from']:e for e in by_id[cid]['recommendations']}
        self.assertEqual(edges('parallel')['algorithms']['kind'], 'optional')
        self.assertEqual(edges('parallel')['events']['kind'], 'recommended')
        self.assertEqual(edges('pair-programming')['git']['kind'], 'optional')
        self.assertNotIn('component-design', edges('refactoring'))
        self.assertIn('javascript', by_id['extension-authoring']['unitLearning'][1]['priorSkills'])
        self.assertEqual(by_id['kamishibai-authoring']['unitLearning'][6]['path'], 'blocks/include.html')
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            publish(deepcopy(self.data), dest)
            self.assertEqual(json.loads((dest/'v1/course-paths.json').read_text()), self.overview)
            exported=json.loads((dest/'v1/curriculum.json').read_text())
            self.assertEqual(sum('learning' in l for l in exported['lessons']),278)
            lookup={(l['course'],l['id']):l for l in exported['lessons']}
            for node in nodes:
                for unit in node.get('unitLearning', []):
                    lesson=lookup[node['id'],unit['id']]
                    self.assertTrue(lesson['guide'].endswith('/'+unit['path']))
                    self.assertEqual(lesson['learning']['stage'],unit['stage'])
                    self.assertEqual(lesson['learning']['priorSkills'],unit['priorSkills'])
                    self.assertEqual(unit['source'],lesson['url'])
            self.assertIn('../courses.html#recommended-learning-paths', (dest/'index.html').read_text())

    def test_programming_basics_prerequisites_and_outcomes(self):
        by_id = {n['id']: n for g in self.overview['groups'] for n in g['courses']}
        units = {row['id']: row for row in by_id['programming-basics']['unitLearning']}
        self.assertEqual(len(units), 19)
        self.assertIn('condition', units['touching']['priorSkills'])
        self.assertEqual(units['random-costume']['recommendedUnits'], ['conditions', 'variables'])
        self.assertEqual(units['first-project']['priorSkills'], [])
        self.assertIn('event', units['input-events']['outcomeSkills'])
        self.assertNotIn('event', units['input-events']['priorSkills'])
        self.assertIn('condition', units['conditions']['outcomeSkills'])
        self.assertNotIn('condition', units['conditions']['priorSkills'])
        self.assertIn('boolean-logic', units['logic-stop']['outcomeSkills'])
        self.assertIn('local-notes', units['plan']['environments'])
        for uid in ('plan','build'):
            self.assertNotIn('function', units[uid]['priorSkills'])
            self.assertIn('learningNote', units[uid])
        for row in units.values():
            self.assertTrue(row['outcomeSkills'])
        broken = deepcopy(self.metadata)
        broken['courses']['programming-basics']['units']['first-project']['outcomeSkills'] = ['unknown']
        with self.assertRaises(ValueError):
            validate_unit_learning(broken, self.courses, self.lessons)

    def test_rejects_missing_duplicate_unknown_and_cyclic(self):
        def invalid(d, prior='not-a-course', units=[]):
            d['groups'][0]['courses'][0]['recommendations'].append(
                dict(fromUnits=units, toUnits=[], reason={'en':'test','ja':'テスト'},kind='optional', **{'from':prior}))
        for mutate in [
            lambda d: d['groups'][1]['courses'].pop(),
            lambda d: d['groups'][1]['courses'].append(deepcopy(d['groups'][0]['courses'][0])),
            invalid,
            lambda d: invalid(d,'state-design',['state-design-model']),
            lambda d: d['groups'][1]['courses'][0]['recommendations'][0]['toUnits'].append('not-a-unit'),
        ]:
            data = deepcopy(self.source)
            mutate(data)
            with self.assertRaises((ValueError, CycleError)):
                validate_overview(data, self.courses, self.metadata)

    def test_rejects_unit_drift_stale_revision_unknown_vocabulary_and_forward_ref(self):
        def unit(d):return d['courses']['parallel']['units']['parallel-01']
        for mutate in [
            lambda d:d['courses']['parallel']['units'].pop('parallel-01'),
            lambda d:d['courses']['parallel'].update(sourceSha='a'*40),
            lambda d:unit(d)['priorSkills'].append('unknown'),
            lambda d:unit(d)['environments'].append('unknown'),
            lambda d:unit(d)['recommendedUnits'].append('parallel-02'),
            lambda d:unit(d).update(stage='mastery'),
        ]:
            data=deepcopy(self.metadata)
            mutate(data)
            with self.assertRaises(ValueError):
                validate_unit_learning(data,self.courses,self.lessons)
