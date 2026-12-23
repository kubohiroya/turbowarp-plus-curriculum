"""Verify the declared exercise anchor at the exact evidence line in a pinned checkout."""
import argparse
import json
import re
import subprocess
from pathlib import Path


def check(data, folder):
    checked = 0
    for m in data['mappings']:
        if not m.get('assessments'):
            continue
        match = re.fullmatch(r'https://github.com/kubohiroya/([\w-]+)/blob/([0-9a-f]{40})/([\w./-]+)#L([1-9]\d*)',m['evidence'])
        if not match:
            raise ValueError(m['evidence'])
        repo, sha, path, number = match.groups()
        if sha != m['sha'] or '..' in path.split('/'):
            raise ValueError(m['evidence'])
        line = subprocess.check_output(['git','show',sha+':'+path],cwd=folder/repo).decode().splitlines()[int(number)-1]
        anchors = {task['anchor'] for task in m['assessments']}
        source = re.fullmatch(r"""\s*["']?anchor["']?\s*:\s*["']?([a-zA-Z0-9_-]+)["']?,?\s*""",line)
        if not source or source[1] not in anchors:
            raise ValueError(f"{m['lesson']} {m['evidence']} expected {anchors}")
        checked += 1
    return checked


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,help='parent of the guide clones, including the pinned commits')
    data = json.loads((Path(__file__).resolve().parents[1]/'build/curriculum.json').read_text())
    print(check(data,parser.parse_args().folder),'verified assessment references')
