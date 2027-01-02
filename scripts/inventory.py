"""Extract pinned evidence from local, unmodified course checkouts (#275)."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'turbowarp-plus-guides-'
# Review applies only to these revisions. A changed course must be reviewed again.
REVISIONS = {
    'algorithms': 'ddf7c09f7c5551dcd06b4ee3173cb1a267d1da81',
    'component-design': '65298055021b38c88456df9983f7f84edc18d539',
    'debugging': '72fa85ce6f92ddba52f0910a1c555cf7d8c1c602',
    'distribution': '6ca81ba6f3b2d39e3a1cb7f9e5c6816532fadb7e',
    'events': 'a5aebf24d1829498bf6ffb523d3bad776f45dadf',
    'extension-authoring': '4aee184420c412403380e64e420e3e6e1d8811c2',
    'functions': '99fee08873bee7aa422ac2aa4d0064fe9126e4a1',
    'git': '4b75f1a154459a9725d5e3723dcb54f9b8bb9e44',
    'github': 'e656ddb20cebd18eb719a9015797cf0db14fc6f2',
    'intro': '37b1bb62549482a1bf6fdeffdda2c25ab569afaf',
    'kamishibai-authoring': '011cd2d5fbd697ec80c3ef13521adfe871352f7c',
    'pair-programming': 'e216b7e64e299777eed02d6601e278e73dda3003',
    'parallel': '7ce83444f52f1abe2fe9780770cec069a28a37bd',
    'playtesting': '9252df65b4750f72ef45bc8f9fd115868d83eea9',
    'programming-basics': '720298e403aac63d2c1ab6720c12e61db485e377',
    'refactoring': '704f2af96289b2a228ad781a5238bbba56c3ace4',
    'remix': 'cc67b50997aa23c2b8dd9ea919f6c58f65f7677e',
    'state-design': '64d0e5a0b4e7516ab991c317c288700f23ac49b9',
    'vibe-coding': '855bf0560c8a50f177473dd1b12d31506c7df4e6',
}

# Area-level relevance only. Levels describe the assessed activity, not completion
# of a J17 unit or proof of a student's mastery. Keys are stable lesson IDs.
AREAS = {
    'algorithms': 'AL', 'component-design': 'SE', 'programming-basics': 'SDF',
    'debugging': 'SDF', 'distribution': 'SE', 'events': 'SDF',
    'extension-authoring': 'PBD', 'functions': 'SDF', 'git': 'SE', 'github': 'SE',
    'kamishibai-authoring': 'MR', 'pair-programming': 'SE', 'parallel': 'PD',
    'playtesting': 'HCI', 'refactoring': 'SE', 'remix': 'SE',
    'state-design': 'SDF', 'vibe-coding': 'SE'
}
# Only the additional practice (not the basic navigation check) supports these links.
TRANSFER_AREAS = {
    uid: area for area, ids in {
        'HCI': 'chapter_01 chapter_05 chapter_11 chapter_39 chapter_53 chapter_56',
        'SDF': 'chapter_03 chapter_04 chapter_07 chapter_09 chapter_10 chapter_11_3 chapter_11_4 chapter_11_6 '
               'chapter_11_10 chapter_11_11 chapter_11_12 chapter_15 chapter_16_2 chapter_17 chapter_18 keyword-search',
        'SE': 'chapter_02 chapter_11_2 chapter_11_5 chapter_11_7 chapter_11_8 chapter_11_9 chapter_11_13 '
              'chapter_11_14 chapter_11_15 chapter_11_16 chapter_14 chapter_16 chapter_32 chapter_37 chapter_42 chapter_43',
        'MR': 'chapter_26 chapter_28 chapter_33',
        'PBD': 'chapter_29',
    }.items() for uid in ids.split()
}
BLOCK_AREAS = {
    'block-' + name: area for area, names in {
        'SDF': 'include macro variable repeat condition memory list signal',
        'HCI': 'click pose choice reader ending language',
        'MR': 'move sound sparkle faces finale',
    }.items() for name in names.split()
}
OVERRIDES = {
    'MR': 'git-story-tour chapter_41_2 parallel-16',
    'SP': 'remix-credit remix-permission git-publish-safely vibe-rules github-license github-education',
    'HCI': 'chapter_08 chapter_27 github-readme distribution-audience distribution-instructions kamishibai-authoring-scene',
    'PD': 'events-parallel events-race events-guard',
    'SDF': 'chapter_06 chapter_12 chapter_22 chapter_31 chapter_54 chapter_19 chapter_20 chapter_21 chapter_21_2 chapter_23 chapter_34 chapter_35 chapter_36',
    'SE': 'chapter_13 chapter_25 chapter_38 chapter_40 chapter_41 chapter_44 chapter_45 chapter_46 chapter_47 chapter_49 chapter_50 chapter_50_2 chapter_51 chapter_52 chapter_52_2 chapter_55',
    'IAS': 'chapter_30 chapter_48 github-repository github-ssh'
}
# Secondary links only where the check actually asks for the corresponding work.
SECONDARY = {
    'mext-jhs-d-1-a': 'chapter_48 extension-authoring-share',
    'mext-jhs-d-2-a': 'debugging-repair',
    'mext-i-3-i-2': 'debugging-pause debugging-repair refactoring-extract',
    'mext-i-3-a-2': 'refactoring-baseline',
    'mext-i-1-a-2': 'remix-permission remix-credit github-license github-education',
    'mext-i-4-a-1': 'github-ssh',
    'mext-i-2-i-3': 'playtesting-again playtesting-change kamishibai-authoring-scene',
    'mext-ii-4-a-2': 'vibe-spec vibe-testing git-pr-review github-rules',
    'mext-ii-4-i-3': 'debugging-regression refactoring-baseline'
}
APPLY = set("""
block-include block-macro block-memory block-list block-sparkle block-signal block-faces block-finale
git-story-home git-story-lines git-story-assets git-story-issues git-story-ending git-story-review
git-story-conflict git-story-checks git-story-publish
debugging-reproduce debugging-repair debugging-pause debugging-regression
functions-inputs functions-testing refactoring-extract refactoring-rename refactoring-move
refactoring-baseline refactoring-steps playtesting-change playtesting-observe
kamishibai-authoring-assets git-snapshot git-stage git-branch git-recovery git-merge
vibe-spec vibe-prompt remix-adapt remix-credit
""".split())


def links(course, lesson, url, reviewed):
    uid = lesson['id']
    key = f"{course['id']}/{uid}"
    area = next((a for a, ids in OVERRIDES.items() if uid in ids.split()), AREAS.get(course['id']))
    if course['id']=='kamishibai-authoring' and uid.startswith('block-') and uid not in BLOCK_AREAS:
        lesson['notes'] += '／基準未調査'
        return
    if course['id']=='kamishibai-authoring':
        area = BLOCK_AREAS.get(uid, area)
    transfer = lesson.get('transfer')
    if transfer and course['id']=='intro':
        area = TRANSFER_AREAS[uid]
        url = transfer['evidence']
    if not area:
        if reviewed and course['id'] == 'intro':
            lesson['notes'] += '／対応なし（単独の画面操作・保存先等の確認。別の作品に適用する課題を要する）'
        else:
            lesson['notes'] += '／基準未調査'
        return
    items = ['j17.' + area] + [k for k, ids in SECONDARY.items() if uid in ids.split()]
    if course['id']=='programming-basics':
        concept = ('fundamental-data-structures' if uid in ('lists',) else
                   'development-methods' if uid in ('debug-test','build','present') else
                   'algorithms-and-design' if uid in ('repeat','conditions','logic-stop','plan') else
                   'fundamental-programming-concepts')
        items = ['j17.SDF', 'j17.SDF.'+concept]
        if uid in ('first-project','coordinates','input-events','repeat','forever','conditions','variables','logic-stop','messages','lists','custom-blocks','arguments','touching','ask-answer','random-costume','build'):
            items.append('mext-i-3-a-2')
        if uid in ('debug-test','plan','build','present'):
            items.append('mext-i-3-i-2')
        for item in items:
            row = dict(lesson=key, item=item, version='2017' if item.startswith('j17.') else '2018',
                       evidence=url, sha=course['sha'])
            if not reviewed:
                yield dict(row, status='unknown', level=0, reason='教材版の再確認が必要。')
            else:
                gap='標準Scratchでの小規模な実習。教育課程全体の充足、独力制作の実測、ネットワーク・計測制御は別途確認。'
                yield dict(row, status='partial', level=2 if uid in ('build','present') else 1,
                           reason=('計画と期待結果の記録：' if uid=='plan' else '予想・自分で作成・実行確認：')+lesson['assessment']+' '+gap)
        return
    if course['id']=='component-design':
        # Explicitly limited to the evaluated component task, not attainment
        # of all software engineering outcomes or an Information II system.
        items += ['j17.SDF'] if uid in {'responsibility','contract','local-state','small-test','parameter','invalid-input'} else []
        if uid in {'responsibility','parameter','dependency','replaceable','transfer','capstone'}:
            items.append('mext-ii-4-i-2')
        if uid in {'transfer','capstone'}:
            items.append('mext-ii-4-a-3')
        if uid in {'two-clients','capstone'}:
            items.append('mext-ii-4-i-3')
    if course['id']=='algorithms':
        group = 'basic-analysis' if uid=='complexity' else ('algorithmic-strategies' if uid in ('recursion','merge-sort') else 'fundamental-data-structures-and-algorithms')
        items += ['j17.AL.'+group, 'j17.SDF.algorithms-and-design']
        if uid in ('tree','heap','graph','graph-search'):
            items.append('j17.DS.graphs-and-trees')
        if uid in ('algorithm','arrays','linear-search','binary-search','bubble-sort','complexity'):
            items.append('mext-i-3-a-2')

    for item in items:
        row = dict(lesson=key, item=item, version='2017' if item.startswith(('j17.', 'mext-jhs-')) else '2018',
                   evidence=url, sha=course['sha'])
        if not reviewed:
            yield dict(row, status='unknown', level=0, reason='版変更または計画段階。台本と評価課題の再確認が必要。')
        elif course['id']=='component-design':
            gap='部品単位の試作・説明と評価。業務システム全体、独力実装の達成、全到達目標の認定は別の確認を要する。'
            yield dict(row,status='partial',level=2,
                       reason='部品の契約・複数の利用側での実習：'+lesson['assessment']+' '+gap,
                       assessments=[dict(id=uid+'-practice', version=1, anchor=lesson['notes'], type='task',
                                         condition='標準Scratchブロック。完成例の条件変更と独力制作を区別する。',
                                         artifact=lesson['assessment'], gap=gap)])
        elif course['id']=='algorithms':
            yield dict(row,status='partial',level=1,
                       reason='完成例の予想・変更・説明：'+lesson['assessment']+' 独力実装・一般的な証明・達成水準の評価は別課題。')
        elif course['id']=='github':
            # The exercises model GitHub's rules in blocks; nothing here shows work on GitHub itself.
            gap='GitHubに接続しない模擬実習と説明の評価。実際のリポジトリでの操作と、基準の項目全体の達成は別の確認を要する。'
            yield dict(row, status='partial', level=1, reason='評価対象：'+lesson['assessment']+' '+gap)
        elif transfer:
            yield dict(row, status='partial', level=2, reason='応用課題で確認すること：' + transfer['record'])
        else:
            yield dict(row, status='partial', level=2 if uid in APPLY else 1,
                       reason='評価対象：' + lesson['assessment'] +
                       ('通信を使う作品への適用は未確認。' if item == 'mext-jhs-d-2-a' else ''))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def script_evidence(path, presentation):
    import yaml
    source = path.read_text(encoding='utf-8')
    story = yaml.safe_load(source)
    steps = story['scenes']['practice']
    actions = [v['anchor'] for step in steps for k, v in step.items() if k.endswith('.say')]
    anchor = next((a for a in actions if a in ('try', 'practice-0')), actions[0])
    lines = [i for i, text in enumerate(source.splitlines(), 1)
             if re.fullmatch(r'\s*anchor:\s*' + re.escape(anchor) + r'\s*', text)]
    if len(lines) != 1:
        raise ValueError(f'{path}: ambiguous anchor {anchor}')
    waits = presentation.get('operationWaits', {})
    messages = [s['broadcastMessageAndWait'] for scene in story['scenes'].values() for s in scene
                if 'broadcastMessageAndWait' in s]
    if set(messages) != set(waits):
        raise ValueError(f'{path}: wait mismatch')
    activities = [f"操作待ち {waits[m]['target']} {waits[m]['action']}" for m in messages]
    return story['variables'], anchor, lines[0], activities


def units(folder, course):
    base = f"{course['repo']}/blob/{course['sha']}/story/"
    story = folder / 'story'
    manifest = read(story/'course.json')
    if course['id'] == 'programming-basics':
        rows = read(story/'units.json')
        checks = read(story/'assessment-checks.json')
        if [r[0] for r in rows] != [u['id'] for u in manifest['lessons']]:
            raise ValueError('programming-basics: unit order drift')
        details_path = story/'unit-details.json'
        details = read(details_path)
        if set(details) != set(checks):
            raise ValueError('programming-basics: detailed unit coverage mismatch')
        lines = details_path.read_text().splitlines()
        for row, spec in zip(rows, manifest['lessons']):
            uid, title, _, stage, minutes, _, _, goal, question, action, modify, rubric, *_ = row
            presentation = read(story/spec['presentation'])
            if checks[uid] != rubric or presentation['rubric'] != rubric or presentation['goal'] != goal:
                raise ValueError('programming-basics: assessment drift '+uid)
            detail = details[uid]
            if not all(len(detail[k]) >= 3 for k in ('steps','cases','assessment')):
                raise ValueError('programming-basics: incomplete observable tasks '+uid)
            start = next(n for n,line in enumerate(lines,1) if line.startswith('  "'+uid+'": {'))
            end = next(n for n,line in enumerate(lines[start:],start+1) if line.startswith('  }'))
            yield dict(id=uid,title=title,goals=[goal],activities=detail['steps']+[detail['challenge']],
                       assessment='／'.join(detail['assessment']),
                       url=base+'unit-details.json#L'+str(start)+'-L'+str(end),
                       notes='単元の実習・期待結果・評価課題',minutes=minutes,
                       environment='標準Scratchブロック、アカウント不要。PC編集。' if uid not in ('plan','present') else
                         ('制作計画・記録（エディターは必須でない）' if uid=='plan' else 'PC編集・他者試用または自己テスト（別条件）。'))
        return
    checks = read(story/'assessment-checks.json') if course['id'] not in ('git','github','parallel','algorithms','component-design') else {}
    tasks = {}
    task_file = story/'transfer-checks.json'
    if course['id']=='intro' and task_file.exists():
        tasks = read(task_file)
        if set(tasks) != set(TRANSFER_AREAS) or not set(tasks) <= set(checks):
            raise ValueError('review the intro transfer tasks and area assignments')
        lines = task_file.read_text(encoding='utf-8').splitlines()
        for uid, task in tasks.items():
            # Keep each task on one line so the pinned URL includes the task and record.
            indexes = [n for n, s in enumerate(lines,1) if s.strip().startswith(json.dumps(uid)+':')]
            if len(indexes)!=1 or json.loads('{'+lines[indexes[0]-1].strip().rstrip(',')+'}') != {uid:task}:
                raise ValueError('ambiguous task evidence: '+uid)
            task['evidence'] = base+'transfer-checks.json#L'+str(indexes[0])
    elif course['id']=='intro' and course['sha']==REVISIONS['intro']:
        raise ValueError('missing intro transfer tasks')
    for spec in manifest['lessons']:
        uid = spec['id']
        presentation = read(story/spec['presentation'])
        if presentation['id'] != uid:
            raise ValueError(f'{uid}: presentation mismatch')
        if course['id'] in ('algorithms','component-design'):
            import yaml
            source = (story/spec['source']).read_text()
            doc = yaml.safe_load(source)
            anchor = next(v['anchor'] for step in doc['scenes']['practice']
                          for k,v in step.items() if k == 'Pura.say')
            marker = f'"anchor": "{anchor}"'
            tasks = [a for a in read(story/'activities.json')['items']
                     if a['lesson']==uid and a['type']=='task']
            if source.count(marker)!=1 or len(tasks)!=1 or tasks[0]['rubric']!=presentation['rubric']:
                raise ValueError(course['id']+' source/evaluation mismatch: '+uid)
            line = source[:source.index(marker)].count('\n')+1
            yield dict(id=uid,title=doc['variables']['title'],goals=[presentation['goal']],
                       activities=[presentation['practice']],assessment=tasks[0]['rubric'],
                       url=base+spec['source']+f'#L{line}',notes=anchor,minutes=(50 if uid=='capstone' and course['id']=='component-design' else 25),
                       environment=('標準Scratch・同じスプライトのマイブロックとローカル変数。' if course['id']=='component-design' else '構造化データ・観察パネル（手動または紙で代替）' if presentation.get('inspection')
                                    else '標準Scratchブロック・リスト。'))
            continue
        if course['id'] == 'parallel':
            source = (story/spec['source']).read_text()
            anchor = 'try-' + uid[-2:]
            marker = f'"anchor": "{anchor}"'
            if source.count(marker) != 1 or not (folder/'docs'/presentation['project']).is_file():
                raise ValueError('parallel source mismatch: ' + uid)
            line = source[:source.index(marker)].count('\n') + 1
            yield dict(id=uid, title=presentation['title'], goals=[presentation['goal']],
                       activities=[presentation['practice']], assessment=presentation['rubric'],
                       url=base + spec['source'] + f'#L{line}', notes=anchor,
                       environment=presentation['requires'] + ' 端末区分 ' + presentation['device'])
            continue
        var, anchor, line, waits = script_evidence(story/spec['source'], presentation)
        unit = dict(id=uid, title=var['title'], goals=[var['summary']], url=base + spec['source'] + f'#L{line}',
                    notes=anchor, activities=waits)
        if course['id'] == 'git':
            unit.update(assessment=spec['end'], minutes=spec['minutes'],
                        environment={1:'前編・GitHub不要', 2:'前編・GitHub不要', 3:'後編・実操作はGitHub認証・権限・許可済み練習先が必要',
                                     4: ('応用編・見本を比較' if uid=='git-story-tour' else
                                         '応用編・共有操作にはGitHub認証と練習先の権限が必要')}[spec['part']])
        elif course['id'] == 'github':
            rows = [a for a in read(story/'activities.json')['items'] if a['lesson']==uid and a['type']=='task']
            if len(rows)!=1:
                raise ValueError('github evaluation mismatch: '+uid)
            unit.update(goals=[presentation['goal']], activities=[presentation['practice'], rows[0]['prompt']],
                        assessment=presentation['rubric']+'／応用課題：'+rows[0]['rubric'],
                        environment='模擬実習はGitHub不要。実際に操作するときはGitHubのアカウントと権限が必要。')
        else:
            unit['assessment'] = checks[uid]
            if uid in tasks:
                unit['transfer'] = tasks[uid]
        yield unit
    if course['id'] == 'kamishibai-authoring':
        import yaml
        for name, check in read(story/'blocks/assessment-checks.json').items():
            rel = f'blocks/{name}.k4.yml'
            source = (story/rel).read_text()
            v = yaml.safe_load(source)['variables']
            line = next(i for i,t in enumerate(source.splitlines(),1) if 'anchor: practice-' in t)
            yield dict(id='block-'+name, title=v['title'], goals=[v['summary']],
                       url=base+rel+f'#L{line}', assessment=check,
                       notes='ブロック台本編', activities=[check])


def generate(root):
    courses, lessons, mappings = [], [], []
    folders = {}
    for folder in root.iterdir():
        if not any((folder/'story'/name).is_file() for name in ('course.json', 'course.tsv')):
            continue
        cid = folder.name.removeprefix(PREFIX)
        if cid == 'editor':
            cid = 'intro'
        if cid in folders:
            raise ValueError(f'duplicate checkout: {cid}')
        folders[cid] = folder
    if set(REVISIONS) - folders.keys():
        raise ValueError(f'missing checkouts: {sorted(set(REVISIONS) - folders.keys())}')
    for cid, folder in sorted(folders.items()):
        def git(*args):
            return subprocess.check_output(['git', '-C', folder, *args], text=True).strip()
        if git('status', '--porcelain', '--', 'story'):
            raise ValueError(f'{cid}: modified source')
        sha = git('rev-parse', 'HEAD')
        manifest = folder/'story/course.json'
        title = read(manifest)['title'] if manifest.exists() else 'プラとモコの並列プログラミング講座'
        course = dict(id=cid, title=title, repo='https://github.com/kubohiroya/'+PREFIX+('editor' if cid == 'intro' else cid), sha=sha)
        courses.append(course)
        for lesson in units(folder, course):
            lesson['course'] = cid
            lessons.append(lesson)
            checked = REVISIONS.get(cid) == sha and lesson['notes'] != '計画のみ'
            mappings.extend(links(course, lesson, lesson['url'], checked))
    return dict(courses=courses, lessons=lessons, mappings=mappings)


def render(data):
    def lines(rows):
        return ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in rows)
    return '{"schema":1,\n' + ',\n'.join(f'"{k}":[\n{lines(rows)}\n]' for k, rows in data.items()) + '}\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = generate(args.sources)
    target = ROOT/'data/inventory.json'
    changed = render(data)
    if args.check:
        if target.read_text() != changed:
            raise SystemExit('inventory drift: review added, changed or missing courses and lessons')
    else:
        target.write_text(changed)
    for key, rows in data.items():
        print(key, len(rows))
