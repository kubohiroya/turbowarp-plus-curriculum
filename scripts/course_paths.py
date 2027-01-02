"""Review-derived, unit-scoped learning navigation (not mastery or hard requirements)."""
from graphlib import TopologicalSorter
from collections import defaultdict
import re
import json

if __package__:
    from .build import ROOT, unique_keys
else:
    from build import ROOT, unique_keys

GROUPS = ('entry', 'foundation', 'science', 'development', 'creative',
          'evaluate', 'publish')
LEVELS = ('beginner', 'foundation', 'intermediate', 'advanced')
# The older inspector examples are evidence, not a public course.
SUPPLEMENTAL = {'template'}


def localized(value):
    return (isinstance(value, dict) and set(value) == {'ja', 'en'} and
            all(isinstance(text, str) and text.strip() for text in value.values()))


def safe_path(value):
    return (isinstance(value, str) and bool(value) and not value.startswith('/') and
            ':' not in value and '\\' not in value and '..' not in value.split('/') and
            not any(c.isspace() for c in value))


def unique_refs(value, expected):
    return (isinstance(value, list) and all(isinstance(x, str) and x in expected for x in value)
            and len(value) == len(set(value)))


def unit_path(course, uid, number):
    if course == 'git':
        part = 'local' if number <= 10 else 'github' if number <= 15 else 'applied'
        return f'talk-lessons/{part}.html#chapter-{number:02}'
    if course == 'kamishibai-authoring' and uid.startswith('block-'):
        return 'blocks/' + uid[6:] + '.html'
    # Sub-units (chapter_11_2) keep the printed numbers of the units after them.
    if course == 'intro' and uid.startswith('chapter_'):
        return 'talk-lessons/#' + uid.replace('_', '-')
    if course == 'intro' and uid == 'keyword-search':
        return 'talk-lessons/#chapter-24'
    return 'talk-lessons/' + (f'{number:02}.html' if course == 'parallel' else f'#chapter-{number:02}')


def unit_label(course, uid, number):
    """The printed number (11-2) where it differs from the position in the course."""
    if course != 'intro':
        return {}
    label = re.sub(r'\b0', '', unit_path(course, uid, number).split('#chapter-')[1])
    return {} if label == str(number) else {'label': label}


def validate_unit_learning(metadata, courses, lessons):
    """Match every judgment to a canonical pinned course and unit, fail closed on drift."""
    if (set(metadata) != {'schema', 'skills', 'environments', 'courses'} or metadata['schema'] != 1):
        raise ValueError('unit learning: unsupported schema')
    for name in ('skills', 'environments'):
        values = metadata[name]
        if not isinstance(values, dict) or not values or any(
                not re.fullmatch(r'[a-z0-9-]+', k) or not localized(v) for k, v in values.items()):
            raise ValueError('unit learning: invalid vocabulary ' + name)
    expected = {c['id']: c for c in courses if not c.get('retired') and c['id'] not in SUPPLEMENTAL}
    if set(metadata['courses']) != set(expected):
        raise ValueError('unit learning: course coverage mismatch')
    units = defaultdict(list)
    for lesson in lessons:
        if lesson['course'] in expected and not lesson.get('retired'):
            units[lesson['course']].append(lesson['id'])
    for identifier, course in metadata['courses'].items():
        if (set(course) != {'sourceSha', 'units'} or course['sourceSha'] != expected[identifier]['sha']):
            raise ValueError('unit learning: stale source revision ' + identifier)
        if not units[identifier] or set(course['units']) != set(units[identifier]):
            raise ValueError('unit learning: unit coverage mismatch ' + identifier)
        earlier = set()
        for uid in units[identifier]:
            row = course['units'][uid]
            required = {'stage', 'priorSkills', 'environments', 'recommendedUnits'}
            if (not required <= set(row) or set(row) - required - {'outcomeSkills', 'learningNote'} or
                    'outcomeSkills' in row and (not row['outcomeSkills'] or not unique_refs(row['outcomeSkills'], metadata['skills'])) or
                    'learningNote' in row and not localized(row['learningNote']) or
                    row['stage'] not in LEVELS or
                    not unique_refs(row['priorSkills'], metadata['skills']) or
                    not unique_refs(row['environments'], metadata['environments']) or
                    not row['environments'] or
                    not unique_refs(row['recommendedUnits'], earlier)):
                raise ValueError('unit learning: invalid unit or preceding reference ' + identifier + '/' + uid)
            earlier.add(uid)
    return metadata


def validate_overview(data, courses, metadata=None):
    """Validate unit-scoped navigation; optional edges must also form a DAG."""
    if not isinstance(data, dict) or set(data) != {'schema', 'groups'} or data['schema'] != 3:
        raise ValueError('course paths: unsupported schema')
    groups = data['groups']
    if not isinstance(groups, list) or [g.get('id') for g in groups] != list(GROUPS):
        raise ValueError('course paths: invalid group order')
    graph = TopologicalSorter()
    nodes = {}
    for group in groups:
        if (set(group) - {'id', 'title', 'note', 'courses'} or
                not localized(group.get('title')) or
                'note' in group and not localized(group['note']) or
                not isinstance(group.get('courses'), list) or not group['courses']):
            raise ValueError('course paths: invalid group: ' + group['id'])
        for node in group['courses']:
            identifier = node.get('id')
            if (set(node) - {'id', 'titleEn', 'recommendations', 'note', 'kind', 'tags', 'learning',
                             'links', 'repoId', 'sourceRepo', 'path', 'titleJa', 'description',
                             'minutes', 'activities'} or
                    node.get('kind') not in ('course', 'activity') or
                    not isinstance(node.get('tags'), list) or not node['tags'] or
                    not all(localized(tag) for tag in node['tags']) or
                    not isinstance(identifier, str) or not re.fullmatch(r'[a-z0-9-]+', identifier) or
                    not isinstance(node.get('titleEn'), str) or not node['titleEn'].strip() or
                    not isinstance(node.get('recommendations'), list) or
                    'note' in node and not localized(node['note'])):
                raise ValueError('course paths: invalid course: ' + str(identifier))
            if identifier in nodes:
                raise ValueError('course paths: duplicate course: ' + identifier)
            if node['kind'] == 'activity':
                row = node.get('learning', {})
                if (bool(node.get('repoId')) == bool(node.get('sourceRepo')) or
                        'sourceRepo' in node and not re.fullmatch(r'[a-z0-9-]+', node['sourceRepo']) or
                        not safe_path(node.get('path')) or
                        not isinstance(node.get('titleJa'), str) or not node['titleJa'].strip() or
                        not localized(node.get('description')) or
                        not all(type(node.get(key)) is int and node[key] > 0 for key in ('minutes', 'activities')) or
                        set(row) != {'stage', 'priorSkills', 'environments'} or row['stage'] not in LEVELS or
                        metadata is not None and (not unique_refs(row['priorSkills'], metadata['skills']) or
                                                  not unique_refs(row['environments'], metadata['environments']))):
                    raise ValueError('course paths: invalid activity: ' + identifier)
            elif 'learning' in node:
                raise ValueError('course paths: course judgments belong in unit-learning.json')
            for link in node.get('links', []):
                if (not localized(link.get('title')) or not safe_path(link.get('path')) or
                        'units' in link and (type(link['units']) is not int or link['units'] <= 0)):
                    raise ValueError('course paths: invalid resource link: ' + identifier)
            nodes[identifier] = node
    expected = {course['id'] for course in courses if not course.get('retired') and course['id'] not in SUPPLEMENTAL}
    actual = {identifier for identifier, node in nodes.items() if node['kind'] == 'course'}
    if any(node['kind'] == 'activity' and 'repoId' in node and node['repoId'] not in expected for node in nodes.values()):
        raise ValueError('course paths: activity references unknown source course')
    if actual != expected:
        raise ValueError(f'course paths: missing {sorted(expected - actual)}; unexpected {sorted(actual - expected)}')
    for identifier, node in nodes.items():
        seen = set()
        for edge in node['recommendations']:
            prior = edge.get('from')
            if (set(edge) != {'from', 'kind', 'fromUnits', 'toUnits', 'reason'} or
                    prior not in nodes or prior in seen or edge['kind'] not in ('recommended', 'optional') or
                    not localized(edge['reason'])):
                raise ValueError('course paths: invalid recommendation ' + identifier)
            seen.add(prior)
            for key, cid in [('fromUnits', prior), ('toUnits', identifier)]:
                if nodes[cid]['kind'] == 'activity':
                    if edge[key] != []:
                        raise ValueError('course paths: activity cannot reference course units')
                elif not edge[key] or metadata is not None and not unique_refs(edge[key], metadata['courses'][cid]['units']):
                    raise ValueError('course paths: invalid unit-scoped recommendation ' + cid)
        graph.add(identifier, *seen)
    graph.prepare()
    return data


def read_overview(courses, lessons):
    def read(name):
        return json.loads((ROOT/'overview'/name).read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    metadata = validate_unit_learning(read('unit-learning.json'), courses, lessons)
    data = validate_overview(read('course-paths.json'), courses, metadata)
    data.update(skills=metadata['skills'], environments=metadata['environments'])
    by_course = defaultdict(list)
    for lesson in lessons:
        if not lesson.get('retired'):
            by_course[lesson['course']].append(lesson)
    for group in data['groups']:
        for node in group['courses']:
            cid = node['id']
            if node['kind'] == 'course':
                course = metadata['courses'][cid]
                node['sourceSha'] = course['sourceSha']
                node['unitLearning'] = [
                    dict(id=lesson['id'], number=i, title=lesson['title'],
                         path=unit_path(cid, lesson['id'], i), source=lesson['url'],
                         **unit_label(cid, lesson['id'], i), **course['units'][lesson['id']])
                    for i, lesson in enumerate(by_course[cid], 1)]
                node['units'] = len(node['unitLearning'])
                parts = [link['units'] for link in node.get('links', []) if 'units' in link]
                if parts and sum(parts) != node['units']:
                    raise ValueError('course paths: part units do not match: ' + cid)
                stages = [row['stage'] for row in node['unitLearning']]
            else:
                stages = [node['learning']['stage']]
            node['entryLevel'] = stages[0]
            node['levels'] = [level for level in LEVELS if level in stages]
            node['exitLevel'] = node['levels'][-1]
    return data
