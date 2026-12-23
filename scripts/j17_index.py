"""Rebuild the structural index from a local copy of IPSJ's 143-page BOK."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = "https://www.ipsj.or.jp/annai/committee/education/j07/"
PDF = BASE + "9faeag000000uisc-att/J17CSBOK.pdf"
REPORT = BASE + "9faeag000000uisc-att/report-180326.pdf#page=4"
DIGEST = "14e0220f8853d7e7af9f27037c044f89cc0b9b23484800362ef6016326d22744"
FOLLOWUP = "https://github.com/kubohiroya/turbowarp-plus-packages/issues/292"
# IPSJ report, table 1; the BOK unit headers provide an independent hours check.
AREAS = {
    "AL": ("アルゴリズムと計算量",19,9),
    "AR": ("コンピュータアーキテクチャ",0,16),
    "CN": ("計算科学",1,0),
    "DS": ("離散構造",37,4),
    "GV": ("グラフィックスと可視化",2,1),
    "HCI": ("ヒューマンコンピュータインタラクション",4,4),
    "IAS": ("情報保証とセキュリティ",3,6),
    "IM": ("情報管理",1,9),
    "IS": ("知的システム",0,10),
    "MR": ("メディア表現",1,1),
    "NC": ("ネットワークと通信",3,7),
    "OS": ("オペレーティングシステム",4,11),
    "PBD": ("プラットフォーム別開発",0,0),
    "PD": ("並列・分散コンピューティング",5,10),
    "PL": ("プログラミング言語",8,20),
    "SDF": ("ソフトウェア開発基礎",43,0),
    "SE": ("ソフトウェア工学",8,20),
    "SF": ("システム基礎",18,9),
    "SP": ("社会的課題と専門職実践",9,5),
}


def entries(lines, initial, outcomes=False):
    rows = []
    tier = initial
    for page, text in lines:
        if text in ('[Core-Tier1]', '[Core-Tier2]', '[Elective]'):
            tier = text[1:-1]
        elif not outcomes and text.startswith('•'):
            rows.append([tier, page])
        elif outcomes:
            n = re.match(r'^(\d+)\.\s+', text)
            if n:
                if int(n[1]) != len(rows)+1:
                    raise ValueError(text)
                rows.append([tier, page])
            level = re.search(r'\[(Familiarity|Usage|Assessment)\]', text)
            if level:
                rows[-1].append(level[1])
    if not rows or any(not r[0] or len(r) != (3 if outcomes else 2) for r in rows):
        raise ValueError(rows)
    return rows


def index(file):
    if hashlib.sha256(file.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected BOK edition. Review source before changing IDs.")
    raw = subprocess.check_output(['pdftotext','-layout',str(file),'-']).decode()
    lines = [(p, line.rstrip()) for p, block in enumerate(raw.split('\f'), 1)
             for line in block.split('\n')]
    offsets = [i for i, (_, line) in enumerate(lines[:-1])
               if not lines[i][1][0:1].isspace() and re.match(r'^[A-Z]{2,3}/', line) and
               re.match(r'^\[(Elective|[\d.]+ Core-Tier)', lines[i+1][1])]
    common = dict(standard='j17', version='2017')
    items = [dict(**common, id='j17.'+code, title=title, kind='area', url=REPORT,
                  locator='表1 '+code, details=dict(tier1Hours=t1,tier2Hours=t2))
             for code, (title,t1,t2) in AREAS.items()]
    for start, end in zip(offsets, offsets[1:]+[len(lines)]):
        page, label = lines[start]
        code, title = label.split('/',1)
        uid = 'j17.'+code+'.'+re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')
        header = lines[start+1][1]
        hours = {tier:float(n) for n,tier in re.findall(r'([\d.]+) (Core-Tier[12])',header)}
        tier = next(iter(hours)) if len(hours)==1 else ('Elective' if not hours else None)
        chunk = [(p,l.strip()) for p,l in lines[start:end]]
        text = [line for _, line in chunk]
        t, o = text.index('Topics:'), text.index('Learning outcomes:')
        details = dict(tier1Hours=hours.get('Core-Tier1',0), tier2Hours=hours.get('Core-Tier2',0),
                       topics=entries(chunk[t+1:o],tier), outcomes=entries(chunk[o+1:],tier,True),
                       review='indexed', followup=FOLLOWUP)
        items.append(dict(**common, id=uid, title=title, kind='unit', parent='j17.'+code,
                          url=PDF+'#page='+str(page), locator=f'BOK p.{page} {label}', details=details))
    standard = dict(id='j17', version='2017', title='J17-CS', url=BASE+'ed_j17-CS.html')
    return dict(schema=1, standards=[standard], items=items)


if __name__ == '__main__':
    data = index(Path(sys.argv[1]))
    print(json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('},{','},\n{'))
