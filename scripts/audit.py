"""Join the frozen #275 inventory, current evidence and optional activities by exact ID."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVEL = ['未確認', '説明', '利用・実装', '比較・評価']
SCHOOL = {'mext-jhs-d':'中学校D', 'mext-i':'情報Ⅰ', 'mext-ii':'情報Ⅱ'}


def load(name):
    return json.loads((ROOT/'audit'/name).read_text())


def supplements():
    # Read only the existing literal exercise tables, without executing JS.
    js = (ROOT/'web/app.js').read_text()
    links = dict(re.findall(r"const (\w+)=link\('(https://[^']+)'",js))
    rows = defaultdict(list)
    tables = re.findall(r"const (\w+)Tasks=new Map\(\[(.*?)\]\);",js,re.S)
    for name,body in tables:
        key = 'mapLab' if name == 'map' else name
        tasks = re.findall(r"\['([^']+)','([^']+)'\]",body)
        if not tasks or len(tasks) != body.count("['"):
            raise ValueError('unsupported task table '+name)
        for uid,text in tasks:
            rows[uid].append(dict(url=links[key],task=text))
    return rows


def indexed(mappings):
    rows = defaultdict(list)
    for m in mappings:
        rows[m['item']].append(m)
    return rows


def classify(item, mappings):
    level = max((m['level'] for m in mappings),default=0)
    expected = item.get('expected')
    if any(m['status']=='reviewed' and m['level'] >= (expected or 1) for m in mappings):
        return '確認済み',level,'確認済みの条件と版を維持'
    if not level:
        return '未確認',0,'個別根拠を調査。教材の不存在は未判定'
    if not expected:
        return '部分対応',level,'告示の要求行為と成果物を照合。数値水準は未設定'
    if level < expected:
        return '部分対応',level,LEVEL[level]+'から'+LEVEL[expected]+'への課題が必要'
    return '部分対応',level,'水準相当の活動あり。目標全体の証拠と採点基準を要確認'


def report(data):
    gaps = load("school-gaps.json")
    initial = load('initial.json')
    before, now = indexed(initial['mappings']), indexed(data['mappings'])
    extra = supplements()
    owners = load('owners.json')
    owner = {key:o['issue'] for o in owners for key in o['areas']}
    lines = (ROOT/'audit/focus.txt').read_text().splitlines()
    focus = {key+'.outcome'+str(n):text for key,line in zip(lines[::2],lines[1::2],strict=True)
             for n,text in enumerate(line.split('|'),1)}
    items = {i['id']:i for i in data['items']}
    targets = {k for k,i in items.items() if (i['kind']=='outcome' if i['standard']=='j17' else i['kind']!='section')}
    if not set(extra)<=targets or not set(before)<=items.keys():
        raise ValueError('unresolved audit reference')
    if set(focus)!={k for k in targets if k.startswith(('j17.SDF.','j17.SE.','j17.IAS.','j17.IS.','j17.IM.'))}:
        raise ValueError('check J17 focus numbering')
    review=load('review.json')
    if not review.keys() <= targets:
        raise ValueError('unknown review target')
    rows=[]
    for k,i in items.items():
        counted=k in targets
        area=k.split('.')[1] if i['standard']=='j17' else i['standard']
        old,base,_=classify(i,before[k])
        state,level,gap=classify(i,now[k])
        if k in gaps and state=='部分対応':
            gap=gaps[k]
        if (i['standard'] in SCHOOL or area in ('IAS','IS','IM')) and state=='部分対応' and k not in gaps:
            missing=[a['gap'] for m in now[k] for a in m.get('assessments',[]) if a.get('gap')]
            if missing:
                gap=' '.join(missing)
        if not counted:
            gap='分類見出し・トピック。下位目標へ継承しない'
        if any(m['version']!=i['version'] for m in before[k]):
            raise ValueError('standard revision changed '+k)
        rows.append(dict(id=k,area=area,issue=owner[area],counted=counted,state=state,level=level,
                         category=review.get(k,{}).get('category','未精査'),activity=review.get(k,{}).get('activity',''),
                         reason=review.get(k,{}).get('reason',''),previous=old,base=base,gap=gap,focus=focus.get(k,''),extra=extra.get(k,[])))
    return dict(initial=initial,owners=owners,rows=rows,schools=SCHOOL,levels=LEVEL)


def export(data,target):
    audit=report(data)
    (target/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,separators=(',',':')))
    items={i['id']:i for i in data['items']}
    lessons={l['course']+'/'+l['id']:l for l in data['lessons']}
    by_item=indexed(data['mappings'])
    previous=indexed(audit['initial']['mappings'])
    for name in ('targets','all'):
        with (target/f'audit-{name}.csv').open('w',encoding='utf-8-sig',newline='') as out:
            writer=csv.writer(out)
            writer.writerow('項目ID 分野 版 種類 分母 項目 確認観点 原典位置 原典 区分 要求 初回 初回水準 初回単元 現在 現水準 残る確認 単元 教材 評価課題 判定理由 固定根拠 課題別根拠 補足のみ 担当Issue 教材区分 課題ID 精査理由'.split())
            for r in audit['rows']:
                if name=='targets' and not r['counted']:
                    continue
                k=r['id']
                i=items[k]
                ms=by_item[k]
                ls=[lessons[m['lesson']] for m in ms]
                writer.writerow([k,r['area'],i['version'],i['kind'],int(r['counted']),i['title'],
                    r['focus'] or i.get('summary',''),i['locator'],i['url'],i.get('details',{}).get('tier',''),
                    LEVEL[i['expected']] if i.get('expected') else i.get('summary',''),
                    r['previous'],LEVEL[r['base']],or_empty(previous[k],'lesson'),r['state'],LEVEL[r['level']],
                    r['gap'],or_empty(ms,'lesson'),or_empty(ls,'guide'),or_empty(ls,'assessment'),or_empty(ms,'reason'),
                    or_empty(ms,'evidence'),json.dumps([a for m in ms for a in m.get('assessments',[])],ensure_ascii=False),
                    '\n'.join(t['task']+' '+t['url'] for t in r['extra']),
                    'https://github.com/kubohiroya/turbowarp-plus-packages/issues/'+str(r['issue']),
                    r['category'],r['activity'],r['reason']])


    return audit


def or_empty(rows,key):
    return '\n'.join(r.get(key,'') for r in rows)
