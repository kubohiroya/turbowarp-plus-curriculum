"""J17-CS IS. Prerequisites and optional exercises are separate from direct evidence."""
import json
from pathlib import Path

BASELINE = '6657bbc2d4436da7522363fde9a54693bf0b92f9'
ROOT = Path(__file__).resolve().parents[1]
BOOK = 'https://artint.info/3e/html/ArtInt3e.html'
CHAPTERS = {
    'fundamental-issues':'1', 'basic-search-strategies':'3・4', 'advanced-search':'3・14',
    'basic-knowledge-representation-and-reasoning':'5・15',
    'advanced-representation-and-reasoning':'5・6・15・16',
    'reasoning-under-uncertainty':'9・12', 'agents':'2・14',
    'basic-machine-learning':'7・10・13', 'advanced-machine-learning':'7・8・10・13',
    'natural-language-processing':'8・15', 'robotics':'2・3', 'perception-and-computer-vision':'7・8',
}
POSE = json.loads((ROOT/'school/labs.json').read_text())['pose']
MAP = dict(repo='functions',sha='8ed24087dac3baae32dca8c3a0b18e0748cf4692',title='地図と幅優先探索')


def case(item):
    unit = item['parent'].split('.')[-1]
    n = item['details']['number']
    chapter = CHAPTERS[unit]
    external = (unit in {'advanced-search','advanced-representation-and-reasoning','natural-language-processing'}
                or (unit=='basic-search-strategies' and n in {5,6,7,8})
                or (unit=='basic-knowledge-representation-and-reasoning' and n in {1,2})
                or (unit=='reasoning-under-uncertainty' and n in {2,4,5,6,7})
                or (unit=='advanced-machine-learning' and n in {2,4,6})
                or (unit=='robotics' and n in {1,2,3,5})
                or (unit=='perception-and-computer-vision' and n in {3,6,7}))
    sources = []
    condition = '実装の課題では自分で作ったコードと試験結果を示す。手計算や見本の操作だけなら実装は保留。'
    if unit in {'basic-search-strategies','advanced-search'} or (unit=='robotics' and n in {4,6,7}):
        path,lab = 'map',MAP
        condition += ' 地図実習は経路探索の導入。重み・座標など追加する条件を明記する。'
    elif unit in {'basic-machine-learning','advanced-machine-learning','perception-and-computer-vision'}:
        path,lab = 'pose',POSE
        condition += ' ポーズ実習は架空の24例。学習8・比較10・最終6を分離し、最終確認後の調整は禁止。実測には自作記号を使い、個人を撮影しない。'
    else:
        lab = None
    if lab:
        repo = 'turbowarp-plus-guides-'+lab['repo']
        sources.extend([[lab['title'],f'https://kubohiroya.github.io/{repo}/{path}/'],
                        ['実習の固定版',f"https://github.com/kubohiroya/{repo}/blob/{lab['sha']}/docs/{path}/index.html"]])
    if unit=='robotics':
        condition += ' 教員が許可した教材機のみ。紙の地図や画面で代替した場合は実機操作を保留。'
    if external:
        sources.append([f'Poole & Mackworth 第3版（2023）関連章 {chapter}',BOOK])
        condition += (' 外部補完。関連章は背景理論の参照用（HTML版 CC BY-NC-ND 4.0）。'
                      '利用できない場合は紙の状態図や手計算で考え方を示し、未実施の専門演習は保留。')
    return condition,sources,external
