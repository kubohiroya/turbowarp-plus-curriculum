import unittest
from scripts.catalog import courses, compare


class Catalog(unittest.TestCase):
    def test_have_to_review_new_courses_and_promotions(self):
        ids = courses('categories: [{id: courses, packages: [turbowarp-plus-guides-git, turbowarp-plus-guides-new]}]')
        inv = {'courses': [{'id': 'git'}, {'id': 'old'}, {'id': 'parallel'}]}
        diff = compare(ids, inv, {'parallel'})
        self.assertEqual(diff, dict(missing=['new'], unexpected=['old'], now_listed=[], preview=['parallel']))
        self.assertEqual(compare(ids+['parallel'], inv, {'parallel'})['now_listed'], ['parallel'])

    def test_editor_keeps_its_curriculum_id(self):
        self.assertEqual(courses('categories: [{id: courses, packages: [turbowarp-plus-guides-editor]}]'), ['intro'])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            courses('categories: [{id: courses, packages: [git, git]}]')
