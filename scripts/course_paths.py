"""Course-level recommendations; distinct from the unit-level curriculum schema."""
from graphlib import TopologicalSorter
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


def validate_overview(data, courses):
    """Validate IDs against the active pinned course inventory and reject cycles."""
    if not isinstance(data, dict) or set(data) != {'schema', 'groups'} or data['schema'] != 1:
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
            if (set(node) - {'id', 'titleEn', 'after', 'note'} or
                    not isinstance(identifier, str) or not identifier or
                    not isinstance(node.get('titleEn'), str) or not node['titleEn'].strip() or
                    not isinstance(after, list) or not all(isinstance(x, str) for x in after) or
                    len(after) != len(set(after)) or
                    'note' in node and not localized(node['note'])):
                raise ValueError('course paths: invalid course: ' + str(identifier))
            if identifier in nodes:
                raise ValueError('course paths: duplicate course: ' + identifier)
            nodes[identifier] = node
    expected = {course['id'] for course in courses if not course.get('retired') and course['id'] not in SUPPLEMENTAL}
    if set(nodes) != expected:
        raise ValueError(f'course paths: missing {sorted(expected - set(nodes))}; '
                         f'unexpected {sorted(set(nodes) - expected)}')
    for identifier, node in nodes.items():
        if set(node['after']) - set(nodes):
            raise ValueError('course paths: unknown recommendation: ' + identifier)
        graph.add(identifier, *node['after'])
    graph.prepare()  # Reject self-edges and all cyclic recommendations.
    return data


def read_overview(courses):
    path = ROOT / 'overview' / 'course-paths.json'
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    return validate_overview(data, courses)
