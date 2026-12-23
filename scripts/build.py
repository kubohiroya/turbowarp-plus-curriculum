"""Compile locally pinned curriculum fragments. No network or course builds."""
import json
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


identity = dict(id=ID, aliases=many(ID), retired={"type": "boolean"})
types = {
    "standards": obj("id version title url", **identity, version=STR, title=STR, url=URL),
    "items": obj("id standard version title kind url locator", **identity, standard=ID,
                 version=STR, title=STR, kind=STR, url=URL, locator=STR, parent=ID,
                 summary=STR, expected=LEVEL, details={"type": "object"}),
    "courses": obj("id repo sha title", **identity, repo=URL, sha=SHA, title=STR),
    "lessons": obj("course id title url", **identity, course=ID, title=STR, url=URL,
                   goals=many(STR), activities=many(STR), assessment=STR, minutes={"type":"integer","minimum":1},
                   environment=STR, requires=many(STR), notes=STR),
    "mappings": obj("lesson item version status level", lesson=STR, item=ID, version=STR,
                    status=choice("unknown gap partial reviewed na"), level=LEVEL,
                    evidence=URL, sha=SHA, reason=STR),
    "paths": obj("id title stage lessons", **identity, title=STR,
                 stage=choice("L0 L1 L2 L3 L4"), lessons=many(STR, 1))
}
SCHEMA = {"$schema":"https://json-schema.org/draft/2020-12/schema",
          **obj("schema", schema={"const":1}, **{k:many(v) for k,v in types.items()})}


def compile_data(parts):
    data = {"schema": 1, **{k:[] for k in types}}
    for part in parts:
        Draft202012Validator(SCHEMA).validate(part)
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
            graph.add(lesson(unit['course']+'/'+unit['id']), *map(lesson, unit.get('requires', [])))
    graph.prepare()
    for path in data['paths']:
        if not path.get('retired'):
            path['lessons'] = list(map(lesson, path['lessons']))
            if len(set(path['lessons'])) != len(path['lessons']):
                raise ValueError('duplicate path step: ' + path['id'])
    seen = set()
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
        if m['level'] or m['status'] in ('reviewed','partial'):
            if (m['status'] not in ('reviewed','partial') or not m['level']
                    or not m.get('evidence') or m.get('sha') != sha or not m.get('reason')):
                raise ValueError(f'unsupported coverage: {pair}')
        if m['status'] in ('na','gap') and not m.get('reason'):
            raise ValueError(f'missing reason: {pair}')
    return data


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + '\n'


if __name__ == '__main__':
    parts = [json.loads(p.read_text()) for p in sorted((ROOT/'data').glob('*.json'))]
    result = compile_data(parts)
    out = ROOT/'build'
    out.mkdir(exist_ok=True)
    (out/'curriculum.json').write_text(encode(result))
    (out/'schema.json').write_text(encode(SCHEMA))
    print({k:len(result[k]) for k in types})
