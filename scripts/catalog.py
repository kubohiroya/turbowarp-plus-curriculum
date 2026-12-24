"""Compare the dashboard's course list with the local, pinned inventory."""
import argparse
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'turbowarp-plus-guides-'


def courses(text):
    categories = yaml.safe_load(text)['categories']
    groups = [x['packages'] for x in categories if x['id'] == 'courses']
    if len(groups) != 1 or not groups[0]:
        raise ValueError('expected a nonempty courses category')
    ids = ['intro' if name == PREFIX + 'editor' else name.removeprefix(PREFIX)
           for name in groups[0]]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate catalog entry')
    return ids


def compare(ids, inventory, extras):
    pinned = {course['id'] for course in inventory['courses']}
    expected = set(ids)
    return {'missing': sorted(expected - pinned),
            'unexpected': sorted(pinned - expected - extras),
            'now_listed': sorted(expected & extras),
            'preview': sorted((pinned & extras) - expected)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--preview', action='append', default=[])
    args = parser.parse_args()
    ids = courses(args.catalog.read_text())
    inventory = json.loads((ROOT/'data/inventory.json').read_text())
    diff = compare(ids, inventory, set(args.preview))
    print(json.dumps(dict(count=len(ids), **diff), ensure_ascii=False))
    if diff['missing'] or diff['unexpected'] or diff['now_listed']:
        raise SystemExit(1)
