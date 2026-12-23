"""Course-level recommendations; distinct from the unit-level curriculum schema."""
from graphlib import TopologicalSorter
import re
import json

if __package__:
    from .build import ROOT, unique_keys
else:
    from build import ROOT, unique_keys

GROUPS = ('entry', 'foundation', 'science', 'development', 'creative',
          'evaluate', 'publish')
# The older inspector examples remain in the unit-level inventory as evidence,
# but the template is not a public course on the dashboard.
SUPPLEMENTAL = {'template'}


def localized(value):
    return (isinstance(value, dict) and set(value) == {'ja', 'en'} and
            all(isinstance(text, str) and text.strip() for text in value.values()))


def safe_path(value):
    # Repository-relative published path, optionally with a fragment.
    return (isinstance(value, str) and bool(value) and not value.startswith('/') and
            ':' not in value and '\\' not in value and '..' not in value.split('/') and
            not any(c.isspace() for c in value))


def validate_overview(data, courses):
    """Validate IDs against the active pinned course inventory and reject cycles."""
    if not isinstance(data, dict) or set(data) != {'schema', 'groups'} or data['schema'] != 2:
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
            after = node.get('after')
            if (set(node) - {'id', 'titleEn', 'after', 'note', 'kind', 'level', 'tags',
                             'links', 'repoId', 'sourceRepo', 'path', 'titleJa', 'description',
                             'minutes', 'activities', 'units'} or
                    node.get('kind') not in ('course', 'activity') or
                    node.get('level') not in ('beginner', 'foundation', 'intermediate', 'advanced') or
                    not isinstance(node.get('tags'), list) or not node['tags'] or
                    not all(localized(tag) for tag in node['tags']) or
                    not isinstance(identifier, str) or not identifier or
                    not isinstance(node.get('titleEn'), str) or not node['titleEn'].strip() or
                    not isinstance(after, list) or not all(isinstance(x, str) for x in after) or
                    len(after) != len(set(after)) or
                    'note' in node and not localized(node['note'])):
                raise ValueError('course paths: invalid course: ' + str(identifier))
            if identifier in nodes:
                raise ValueError('course paths: duplicate course: ' + identifier)
            if node['kind'] == 'activity':
                if (bool(node.get('repoId')) == bool(node.get('sourceRepo')) or
                        'sourceRepo' in node and not re.fullmatch(r'[a-z0-9-]+', node['sourceRepo']) or
                        not safe_path(node.get('path')) or
                        not isinstance(node.get('titleJa'), str) or not node['titleJa'].strip() or
                        not localized(node.get('description')) or
                        not all(type(node.get(key)) is int and node[key] > 0
                                for key in ('minutes', 'activities'))):
                    raise ValueError('course paths: invalid activity: ' + identifier)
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
        raise ValueError(f'course paths: missing {sorted(expected - actual)}; '
                         f'unexpected {sorted(actual - expected)}')
    for identifier, node in nodes.items():
        if set(node['after']) - set(nodes):
            raise ValueError('course paths: unknown recommendation: ' + identifier)
        graph.add(identifier, *node['after'])
    graph.prepare()  # Reject self-edges and all cyclic recommendations.
    return data


def read_overview(courses, lessons):
    path = ROOT / 'overview' / 'course-paths.json'
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    validate_overview(data, courses)
    from collections import Counter
    counts = Counter(lesson['course'] for lesson in lessons)
    for group in data['groups']:
        for node in group['courses']:
            if node['kind'] == 'course':
                node['units'] = counts[node['id']]
                if not node['units']:
                    raise ValueError('course paths: no units: ' + node['id'])
                parts = [link['units'] for link in node.get('links', []) if 'units' in link]
                if parts and sum(parts) != node['units']:
                    raise ValueError('course paths: part units do not match: ' + node['id'])
    return data
