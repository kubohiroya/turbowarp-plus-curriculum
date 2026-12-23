"""Rebuild the #275 snapshot from a full clone. Normal releases work offline."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = '668d566a82a186f6bd545d205795bf0880f76222'


def original(name):
    return json.loads(subprocess.check_output(
        ['git', 'show', f'{REV}:data/{name}.json'], cwd=ROOT))


if __name__ == '__main__':
    inv = original('inventory')
    courses = {c['id']:c['sha'] for c in inv['courses'] if c['id'] != 'parallel'}
    lessons = sorted(l['course']+'/'+l['id'] for l in inv['lessons'] if l['course'] in courses)
    mappings = [m for m in inv['mappings']+original('practice')['mappings'] if m['lesson'] in lessons]
    snapshot = dict(revision=REV, courses=courses, lessons=lessons,
                    mappings=[{k:m[k] for k in ('item','lesson','level','status','version')} for m in mappings])
    (ROOT/'audit/initial.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+'\n')
