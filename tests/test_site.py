from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
import json
from urllib.parse import urlsplit, parse_qs
from scripts.build import ROOT, compile_data, read_parts
from scripts.site import publish


class Site(TestCase):
    def test_public_contract(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            publish(compile_data(read_parts(ROOT/'data')), dest)
            data = json.loads((dest/'v1/curriculum.json').read_text())
            self.assertEqual(len(data['lessons']), 247)
            self.assertEqual(len({l['editor'] for l in data['lessons']}), 247)
            for unit in data['lessons']:
                query = parse_qs(urlsplit(unit['editor']).query)
                self.assertTrue(query['project_url'][0].endswith('.sb3'))
                slug = 'editor' if unit['course'] == 'intro' else unit['course']
                self.assertIn('guides-'+slug+'/', unit['guide'])
                self.assertIn('guides-'+slug+'/', query['project_url'][0])
                if unit['course'] == 'template':
                    sha = next(c['sha'] for c in data['courses'] if c['id'] == 'template')
                    self.assertEqual(query['project_url'], ['https://raw.githubusercontent.com/kubohiroya/turbowarp-plus-guides-template/'+sha+'/story/inspector/'+unit['id']+'-4.0.sb3'])
                    if unit['id'] == 'binary-search':
                        self.assertEqual([parse_qs(urlsplit(link).query)['project_url'][0].split('/')[-1]
                                          for link in unit['prepared']], ['prepared-9.sb3', 'prepared-8.sb3'])
                if unit['id'].startswith('block-'):
                    self.assertIn('tutorial_url',query)
            self.assertEqual({p['stage'] for p in data['paths']},set('L'+str(i) for i in range(5)))
            for p in data['paths']:
                self.assertIn(p['id'], (dest/'app.js').read_text())
                self.assertGreater(p['minutes'],0)

    def test_family_header(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)
            publish(compile_data(read_parts(ROOT/'data')), dest)
            pages = sorted(p.name for p in dest.glob('*.html'))
            self.assertEqual(pages, ['audit.html', 'index.html', 'school.html'])
            for name in pages:
                page = (dest/name).read_text()
                self.assertEqual(page.count('<turbowarp-plus-header '), 1, name)
                self.assertIn('section="learn"', page)
                self.assertIn('href="index.html" aria-current=', page)
                for tab in ('apps', 'extensions', 'kamishibai-works', 'courses', 'glossary', 'develop', 'dashboard'):
                    self.assertIn('href="../'+tab+'.html"', page)
                self.assertEqual(page.count('<footer>'), 1, name)
                self.assertNotIn('<!--f', page)

    def test_practice_entries(self):
        import re
        data = compile_data(read_parts(ROOT/'data'))
        ids = {unit['course']+'/'+unit['id'] for unit in data['lessons']}
        js = (ROOT/'web/app.js').read_text()
        table = js.split('const practice=new Map([')[1].split(']);')[0]
        entries = re.findall(r"'([a-z-]+/[a-z0-9-]+)'", table)
        self.assertEqual(len(set(entries)), 45)
        self.assertFalse(set(entries) - ids)
        for table in ('digitalTasks', 'networkTasks', 'controlTasks', 'libraryTasks', 'poseTasks', 'inquiryTasks', 'mapTasks', 'systemsTasks', 'theoryTasks', 'projectionTasks'):
            tasks = js.split('const '+table+'=new Map([')[1].split(']);')[0]
            refs = re.findall(r"\['([^']+)',", tasks)
            self.assertEqual(len(set(refs)), 8 if table == 'libraryTasks' else 10)
            self.assertFalse(set(refs) - {i['id'] for i in data['items']})

        tiers = {i['id']:i['details']['tier'] for i in data['items'] if i['kind']=='outcome' and i['standard']=='j17'}
        tasks = js.split('const projectionTasks=new Map([')[1].split(']);')[0]
        labels = {'Core-Tier1':'コア1','Core-Tier2':'コア2','Elective':'専門選択'}
        for ref,label in re.findall(r"\['([^']+)','([^　]+)　",tasks):
            self.assertEqual(label,labels[tiers[ref]])
