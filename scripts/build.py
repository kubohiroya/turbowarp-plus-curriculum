"""Compile locally pinned curriculum fragments. No network or course builds."""
import json
from copy import deepcopy
from pathlib import Path
from graphlib import TopologicalSorter
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
STR = {"type": "string", "pattern": r"\S"}
ID = dict(STR, pattern=r"^[a-zA-Z0-9._-]+$")
URL = dict(STR, pattern=r"^https://[^/\s]+/\S*")
SHA = dict(STR, pattern=r"^[a-f0-9]{40}$")
LEVEL = {"type": "integer", "minimum": 0, "maximum": 3}


def obj(required, **props):
    return dict(type="object", properties=props, required=required.split(), additionalProperties=False)


def many(item, minimum=0):
    return dict(type="array", items=item, minItems=minimum)


def choice(values):
    return {"enum": values.split()}


# Only the task design belongs in this public dataset. No submission fields.
activity = obj("id version anchor type artifact condition", id=ID, anchor=ID,
               version={"type":"integer", "minimum":1},
               type=choice("single multiple order number task"),
               artifact=STR, condition=STR, gap=STR)

identity = dict(id=ID, aliases=many(ID), retired={"type": "boolean"})
types = {
    "standards": obj("id version title url", **identity, version=STR, title=STR, url=URL),
    "items": obj("id standard version title kind url locator", **identity, standard=ID,
                 version=STR, title=STR, kind=STR, url=URL, locator=STR, parent=ID,
                 summary=STR, expected=LEVEL, details={"type": "object"}),
    "courses": obj("id repo sha title", **identity, repo=URL, sha=SHA, title=STR),
    "lessons": obj("course id title url", **identity, course=ID, title=STR, url=URL,
                   goals=many(STR), activities=many(STR), assessment=STR, minutes={"type":"integer","minimum":1},
                   transfer=obj("task record evidence", task=STR, record=STR, evidence=URL),
                   environment=STR, requires=many(STR), notes=STR),
    "mappings": obj("lesson item version status level", lesson=STR, item=ID, version=STR,
                    status=choice("unknown gap partial reviewed na"), level=LEVEL,
                    evidence=URL, sha=SHA, reason=STR, assessments=many(activity, 1)),
    "paths": obj("id title stage lessons", **identity, title=STR,
                 stage=choice("L0 L1 L2 L3 L4"), lessons=many(STR, 1))
}
SCHEMA = {"$schema":"https://json-schema.org/draft/2020-12/schema",
          **obj("schema", schema={"const":1}, **{k:many(v) for k,v in types.items()})}


def compile_data(parts):
    data = {"schema": 1, **{k:[] for k in types}}
    validator = Draft202012Validator(SCHEMA)
    for raw in parts:
        part = deepcopy(raw)
        validator.validate(part)
        if any(s['id'] == 'j17' for s in part.get('standards', [])):
            if __package__:
                from .j17 import expand
            else:
                from j17 import expand
            part = expand(part)
            validator.validate(part)
        for name in types:
            data[name].extend(part.get(name, []))

    def index(name):
        result = {}
        for row in data[name]:
            prefix = row['course'] + '/' if name == 'lessons' else ''
            for key in [row['id'], *row.get('aliases', [])]:
                if prefix + key in result:
                    raise ValueError(f'duplicate {name}: {prefix}{key}')
                result[prefix + key] = row
        return result

    tables = {name:index(name) for name in types if name != 'mappings'}

    def ref(name, key):
        row = tables[name].get(key)
        if not row or row.get('retired'):
            raise ValueError(f'missing or retired {name}: {key}')
        return row

    def lesson(key):
        course, _, unit = key.partition('/')
        canonical = ref('courses', course)['id']
        return canonical + '/' + ref('lessons', canonical + '/' + unit)['id']

    hierarchy = TopologicalSorter()
    for item in data['items']:
        if item.get('retired'):
            continue
        standard = ref('standards', item['standard'])
        if standard['version'] != item['version']:
            raise ValueError('standard version: ' + item['id'])
        if 'parent' in item:
            parent = ref('items', item['parent'])
            if parent['standard'] != item['standard']:
                raise ValueError('cross-standard parent: ' + item['id'])
            hierarchy.add(item['id'], parent['id'])
    hierarchy.prepare()
    graph = TopologicalSorter()
    for unit in data['lessons']:
        if not unit.get('retired'):
            if ref('courses', unit['course'])['id'] != unit['course']:
                raise ValueError('use canonical course ID: ' + unit['course'])
            if 'transfer' in unit:
                course = ref('courses', unit['course'])
                prefix = f"{course['repo']}/blob/{course['sha']}/story/transfer-checks.json#L"
                line = unit['transfer']['evidence'].removeprefix(prefix)
                if not line.isdecimal() or int(line) < 1:
                    raise ValueError('invalid transfer evidence: ' + unit['id'])
            if 'requires' in unit:
                unit['requires'] = list(map(lesson, unit['requires']))
            graph.add(lesson(unit['course']+'/'+unit['id']), *unit.get('requires', []))
    graph.prepare()
    for path in data['paths']:
        if not path.get('retired'):
            path['lessons'] = list(map(lesson, path['lessons']))
            if len(set(path['lessons'])) != len(path['lessons']):
                raise ValueError('duplicate path step: ' + path['id'])
    seen = set()
    definitions = {}
    for m in data['mappings']:
        item = ref('items', m['item'])
        m['item'], m['lesson'] = item['id'], lesson(m['lesson'])
        pair = m['lesson'], m['item']
        if pair in seen or item['version'] != m['version']:
            raise ValueError(f'duplicate or mismatched version: {pair}')
        seen.add(pair)
        sha = ref('courses', m['lesson'].split('/')[0])['sha']
        if m.get('sha', sha) != sha:
            raise ValueError(f'stale evidence: {pair}')
        if 'assessments' in m:
            course = ref('courses', m['lesson'].split('/')[0])
            prefix = f"{course['repo']}/blob/{sha}/story/"
            if m['status'] not in ('partial', 'reviewed') or not m.get('evidence', '').startswith(prefix):
                raise ValueError(f'unpinned activity evidence: {pair}')
            ids = set()
            for a in m['assessments']:
                key = m['lesson'], a['id']
                definition = a['version'], a['anchor'], a['type']
                if key in ids or definitions.setdefault(key, definition) != definition:
                    raise ValueError(f'duplicate or inconsistent activity: {key}')
                ids.add(key)
                if m['status'] == 'partial' and not a.get('gap'):
                    raise ValueError(f'missing activity gap: {key}')
                if m['status'] == 'reviewed' and a.get('gap'):
                    raise ValueError(f'unresolved activity gap: {key}')
            if m['level'] >= 2 and all(a['type'] in ('single','multiple','order') for a in m['assessments']):
                raise ValueError(f'selection alone cannot demonstrate implementation: {pair}')
        if m['status'] == 'reviewed' and m['level'] < item.get('expected', 0):
            raise ValueError(f'below expected level: {pair}')
        if m['level'] or m['status'] in ('reviewed','partial'):
            if (m['status'] not in ('reviewed','partial') or not m['level']
                    or not m.get('evidence') or m.get('sha') != sha or not m.get('reason')):
                raise ValueError(f'unsupported coverage: {pair}')
        if m['status'] in ('na','gap') and not m.get('reason'):
            raise ValueError(f'missing reason: {pair}')
    return data


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + '\n'


def unique_keys(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError('duplicate JSON key: ' + key)
        row[key] = value
    return row


def read_parts(folder):
    return [json.loads(p.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
            for p in sorted(folder.glob('*.json'))]


if __name__ == '__main__':
    parts = read_parts(ROOT/'data')
    result = compile_data(parts)
    out = ROOT/'build'
    out.mkdir(exist_ok=True)
    (out/'curriculum.json').write_text(encode(result))
    (out/'schema.json').write_text(encode(SCHEMA))
    print({k:len(result[k]) for k in types})
