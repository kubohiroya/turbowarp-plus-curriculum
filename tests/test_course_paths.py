from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from graphlib import CycleError

from scripts.build import ROOT, compile_data, read_parts
from scripts.course_paths import read_overview, validate_overview, SUPPLEMENTAL
from scripts.site import publish


class CoursePaths(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = compile_data(read_parts(ROOT / 'data'))
        cls.courses = cls.data['courses']
        cls.overview = read_overview(cls.courses, cls.data['lessons'])

    def test_every_active_course_once_and_export(self):
        nodes = [node for group in self.overview['groups'] for node in group['courses']]
        self.assertEqual(len(nodes), 19)
        self.assertEqual(sum(n['kind'] == 'activity' for n in nodes), 2)
        self.assertEqual({n['id'] for n in nodes if n['kind'] == 'course'}, {c['id'] for c in self.courses if not c.get('retired') and c['id'] not in SUPPLEMENTAL})
        self.assertEqual(len({n['id'] for n in nodes}), len(nodes))
        by_id = {n['id']: n for n in nodes}
        self.assertEqual(by_id['kamishibai-authoring']['after'], ['intro'])
        self.assertEqual(by_id['git']['after'], ['intro'])
        self.assertEqual(by_id['programming']['minutes'], 40)
        self.assertEqual(by_id['programming']['path'], 'programming/')
        self.assertEqual(by_id['tekona-workshop']['sourceRepo'], 'turbowarp-kamishibai-samples-tekona')
        self.assertEqual(by_id['tekona-workshop']['path'], 'ws40/')
        self.assertEqual(by_id['tekona-workshop']['after'], [])
        self.assertEqual(by_id['intro']['units'], 56)
        self.assertEqual(by_id['intro']['after'], ['programming'])
        self.assertIn('debugging', by_id['vibe-coding']['after'])
        self.assertIn('git', by_id['vibe-coding']['after'])
        self.assertIn('events', by_id['parallel']['after'])
        self.assertEqual(by_id['component-design']['after'], ['state-design','functions','debugging'])
        self.assertIn('component-design', by_id['refactoring']['after'])
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            publish(deepcopy(self.data), dest)
            self.assertEqual(json.loads((dest/'v1/course-paths.json').read_text()), self.overview)
            self.assertIn('../courses.html#recommended-learning-paths', (dest/'index.html').read_text())

    def test_rejects_missing_duplicate_unknown_and_cyclic(self):
        for mutate in [
            lambda d: d['groups'][1]['courses'].pop(),
            lambda d: d['groups'][1]['courses'].append(deepcopy(d['groups'][0]['courses'][0])),
            lambda d: d['groups'][0]['courses'][0]['after'].append('not-a-course'),
            lambda d: d['groups'][0]['courses'][0]['after'].append('state-design'),
        ]:
            data = deepcopy(self.overview)
            mutate(data)
            with self.assertRaises((ValueError, CycleError)):
                validate_overview(data, self.courses)
