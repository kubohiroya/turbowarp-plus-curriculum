"""Build teacher assessment sheets, independently of coverage and student results."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHOOL = ROOT/'school'
BASE = 'https://kubohiroya.github.io/turbowarp-plus-guides-'
GROUPS = {'SDF':'development','SE':'development','IAS':'security','IS':'intelligence','IM':'management'}


def export_school(data, target, audit):
    labs=json.loads((SCHOOL/'labs.json').read_text())
    activities=json.loads((SCHOOL/'activities.json').read_text())
    lessons={l['course']+'/'+l['id']:l for l in data['lessons']}
    items={i['id']:i for i in data['items']}
    groups={name:{} for name in ['school',*GROUPS.values()]}
    related={}
    for row in audit['rows']:
        code=row['activity']
        if bool(code) != (row['category'] in ('A','B')):
            raise ValueError(row['id'])
        if code:
            related.setdefault(code,[]).append(row['id'])
    if related.keys()!=activities.keys():
        raise ValueError('missing or unused activity')
    for row in audit['rows']:
        code=row['activity']
        if not code:
            continue
        k=row['id']
        i=items[k]
        spec=activities[code]
        lesson=spec['lesson']
        l=lessons[lesson]
        sources=[]
        if 'lab' in spec:
            kind=spec['lab']
            lab=labs[kind]
            if not re.fullmatch('[0-9a-f]{40}',lab['sha']):
                raise ValueError(kind)
            root='turbowarp-plus-guides-'+lab['repo']
            sources=[[lab['title'],BASE+lab['repo']+'/'+kind+'/'],
                     ['実習の固定版',f"https://github.com/kubohiroya/{root}/blob/{lab['sha']}/docs/{kind}/index.html"]]
        linked=[m for m in data['mappings'] if m['item']==k and m['level']]
        table=groups[GROUPS.get(row['area'],'school')]
        table[k]=dict(spec,id=code,item=k,related=related[code],version=2,category=row['category'],
                      previous=row['previous'],decision=row['state'],standard=row['area'],edition=i['version'],
                      goal=row['focus'] or i.get('summary',''),source=i['url'],locator=i['locator'],
                      titleLesson=l['title'],guide=l['guide'],editor=l['editor'],pin=l['url'],
                      practice=l['assessment'],sources=sources,
                      evidence=[dict(lesson=m['lesson'],url=m['evidence'],reason=m['reason']) for m in linked])
    for name,rows in groups.items():
        write_rows(rows,target,name)


def write_rows(rows,target,name):
    (target/f'{name}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    with (target/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out)
        writer.writerow('項目ID 原典版 参照位置 原典 要求行為 課題ID 版 前提単元 単元の固定版 単元課題 実習・補完 参照先 条件 横断課題 提出物 観点1 観点2 単元の個別根拠 初回判定 現在の単元判定 教材区分'.split())
        for r in rows.values():
            writer.writerow([r[k] for k in ('item','edition','locator','source','goal','id','version','lesson','pin','practice','kind')]+
                ['\n'.join(url for _,url in r['sources']),r['condition'],r['task'],r['artifact'],*r['criteria'],
                 '\n'.join(e['url'] for e in r['evidence']),r['previous'],r['decision'],r["category"]])
