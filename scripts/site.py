"""Generate a self-contained Pages directory from the pinned curriculum."""
from pathlib import Path
import shutil
from collections import Counter
from urllib.parse import quote
if __package__:
    from .course_paths import read_overview, unit_path
    from .audit import export
    from .school import export_school
    from .build import ROOT, compile_data, read_parts, encode
else:
    from course_paths import read_overview, unit_path
    from audit import export
    from school import export_school
    from build import ROOT, compile_data, read_parts, encode

BASE = 'https://kubohiroya.github.io/'
VERSION = 'v1'


def publish(data, dest):
    numbers = Counter()
    for lesson in data['lessons']:
        course, uid = lesson['course'], lesson['id']
        numbers[course] += 1
        n = f'{numbers[course]:02}'
        slug = 'editor' if course == 'intro' else course
        root = BASE + 'turbowarp-plus-guides-' + slug + '/'
        parallel = course == 'parallel'
        lesson['guide'] = root + unit_path(course, uid, numbers[course])
        project = root + ('talk-lessons/'+uid+'.sb3' if parallel else 'work/'+uid+'-4.0.sb3')
        params = 'lang=ja&screen=editor&' + ('' if parallel else 'autoplay=1&')
        lesson['editor'] = BASE + 'turbowarp-plus-editor/editor.html?' + params + 'project_url=' + quote(project, safe='')
        if course == 'template':
            source = next(c for c in data['courses'] if c['id'] == course)
            folder = source['sha'] + '/story/inspector/'
            lesson['guide'] = source['repo'] + '/tree/' + folder
            project = source['repo'].replace('https://github.com/', 'https://raw.githubusercontent.com/') + '/' + folder + uid + '-4.0.sb3'
            lesson['editor'] = BASE + 'turbowarp-plus-editor/editor.html?' + params + 'project_url=' + quote(project, safe='')
            if uid == 'binary-search':
                # Start the preparation stack manually, before recording.
                lesson['prepared'] = [
                    BASE + 'turbowarp-plus-editor/editor.html?lang=ja&screen=editor&project_url=' +
                    quote(project.rsplit('/', 1)[0] + '/prepared-' + key + '.sb3', safe='')
                    for key in ('9', '8')
                ]
        if course == 'kamishibai-authoring' and uid.startswith('block-'):
            stem = root+'blocks/'+uid[6:]
            lesson['guide'] = stem+'.html'
            lesson['editor'] = (BASE+'turbowarp-plus-editor/editor.html?lang=ja&mode=edit&screen=editor'
                                +'&tutorial_url='+quote(stem+'-talk-4.0.sb3',safe='')
                                +'&project_url='+quote(stem+'.sb3',safe=''))
    for route in data['paths']:
        selected = {x['course']+'/'+x['id']:x for x in data['lessons'] if x['course']+'/'+x['id'] in route['lessons']}
        route['minutes'] = sum(x.get('minutes', 15) for x in selected.values())
        route['estimated'] = any('minutes' not in x for x in selected.values())
    target = dest / VERSION
    target.mkdir(parents=True, exist_ok=True)
    overview = read_overview(data['courses'], data['lessons'])
    # Preserve source goals and curriculum alignment; enrich the published unit record separately.
    unit_learning = {(node['id'], row['id']): row for group in overview['groups']
                     for node in group['courses'] for row in node.get('unitLearning', [])}
    for lesson in data['lessons']:
        row = unit_learning.get((lesson['course'], lesson['id']))
        if row:
            lesson['learning'] = {key: row[key] for key in ('stage', 'priorSkills', 'environments', 'recommendedUnits', 'outcomeSkills', 'learningNote') if key in row}
    data['learningMetadata'] = {key: overview[key] for key in ('skills', 'environments')}
    (target / 'curriculum.json').write_text(encode(data),encoding='utf-8')
    (target / 'course-paths.json').write_text(encode(overview), encoding='utf-8')
    audit = export(data, target)
    export_school(data, target, audit)
    for path in [dest/"booking.als", dest/"festival-v1.csv", target/"library_lab.py", target/"library-data.json"]:
        path.unlink(missing_ok=True)
    # The family header, tabs and footer are the same on every page, so they are kept once.
    parts = {name: (ROOT/'web'/(name+'.html')).read_text(encoding='utf-8') for name in ('family', 'footer')}
    for src in (ROOT/'web').iterdir():
        if src.stem in parts:
            continue
        if src.suffix != '.html':
            shutil.copyfile(src, dest/src.name)
            continue
        page = src.read_text(encoding='utf-8')
        for name, part in parts.items():
            if name == 'family':
                part = part.replace(' data-here', ' aria-current="'+('page' if src.name == 'index.html' else 'true')+'"')
            marker = '<!--'+name+'-->\n'
            assert page.count(marker) == 1, (src.name, name)
            page = page.replace(marker, part)
        (dest/src.name).write_text(page, encoding='utf-8')


if __name__ == '__main__':
    publish(compile_data(read_parts(ROOT/'data')), ROOT/'build/site')
