"""Build teacher assessment sheets, independently of coverage and student results."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHOOL = ROOT/'school'
BASE = 'https://kubohiroya.github.io/turbowarp-plus-guides-'
MODES = {
    'network':'学校で許可された相手と架空の質問だけを交換する。1台の場合は役割を交代し、実通信・再接続は未実施と記す。接続情報は提出しない。',
    'control':'センサーを使う場合は許可済み端末で無地の紙を測る。記録値や手入力で代替できるが、実測や機器の動作は未確認とする。受付の乱数実験は常に模擬。',
    'media':'自作素材または利用条件を確認した素材を使う。実際の外部配布は不要。協力者がいないときは計画と自己確認まで。利用者の反応は未観察と記す。',
    'digital':'教材の数値を手計算してから実行する。自分の端末の性能と教材上の模擬計算機の値を区別する。',
    'pose':'教材内の固定された数値例を用いる。撮影不要。学習・比較・最終確認の例を混ぜず、実際の利用者への性能は推定しない。',
    'library':'教材の架空の貸出記録と蔵書表を使う。原表を保存し、除外と整形の理由を書く。外部統計は不要。追加する場合は発行元、表番号、版、利用条件、取得日を記す。',
    'inquiry':'作品の複製で作業する。1台なら交代し、共同接続とは区別する。協力者なしなら試験計画までとし、利用者評価の結果は書かない。',
    'history':'ITUの放送史とW3Cの1992年保存版を閲覧し、出典・対象年代・閲覧日を記す。資料を再配布せず自分の言葉で比較する。閲覧できない場合は授業用の放送原稿と更新可能な掲示を比べ、年代の照合は保留する。',
    'code':'例題を見たあと別の空の作品を作る。完成例の入力値変更・追試だけでは独力実装を確認できない。端末なしでは手順図と机上テストまで。',
}
HISTORY = [
    ['ITU 通信史・1920年代の放送','https://www.itu.int/en/history/pages/itushistory-page-2.aspx'],
    ['W3C 1992年11月3日保存版','https://www.w3.org/History/19921103-hypertext/hypertext/WWW/TheProject.html']
]


def build(data):
    labs=json.loads((SCHOOL/'labs.json').read_text())
    targets={i['id']:i for i in data['items'] if i['standard'].startswith('mext-') and i['kind']!='section'}
    lessons={l['course']+'/'+l['id']:l for l in data['lessons']}
    prior=json.loads((SCHOOL/'baseline.json').read_text())
    rows={}
    for line in (SCHOOL/'tasks.txt').read_text().splitlines():
        key,lesson,activity,task,artifact,first,second=line.split('|')
        if key in rows or first==second or not all(line.split('|')):
            raise ValueError(key)
        i=targets[key]
        l=lessons[lesson]
        kind,_,number=activity.partition(':')
        sources=[]
        if kind in labs:
            lab=labs[kind]
            if not re.fullmatch('[0-9a-f]{40}',lab['sha']) or int(number)<1:
                raise ValueError(activity)
            root='turbowarp-plus-guides-'+lab['repo']
            sources=[[lab['title'],BASE+lab['repo']+'/'+kind+'/'],
                     ['実習の固定版',f"https://github.com/kubohiroya/{root}/blob/{lab['sha']}/docs/{kind}/index.html#L{number}"]]
        elif kind=='history':
            sources=HISTORY
        linked=[m for m in data['mappings'] if m['item']==key and m['level']]
        decision=('確認済み' if any(m['status']=='reviewed' for m in linked) else
                  '部分対応' if linked else '直接根拠は未確認')
        rows[key]=dict(previous='部分対応' if key in prior['partial'] else '直接根拠は未確認',
            decision=decision,baseline=prior['sha'],id='school-'+key,item=key,version=1,standard=i['standard'],edition=i['version'],
            title=i['title'],goal=i['summary'],source=i['url'],locator=i['locator'],lesson=lesson,
            titleLesson=l['title'],guide=l['guide'],editor=l['editor'],pin=l['url'],practice=l['assessment'],
            task=task,artifact=artifact,criteria=[first,second],condition=MODES[kind],kind=kind,sources=sources,
            evidence=[dict(lesson=m['lesson'],url=m['evidence'],reason=m['reason']) for m in linked])
    if rows.keys()!=targets.keys():
        raise ValueError('school item missing')
    return rows


def export_school(data,target):
    write_rows(build(data),target,"school")


def write_rows(rows,target,name):
    (target/f'{name}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    with (target/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out)
        extra = ['実施区分','資料名・版'] if name in ('security','intelligence','management') else []
        writer.writerow('項目ID 原典版 参照位置 原典 要求行為 課題ID 版 前提単元 単元の固定版 単元課題 実習・補完 参照先 条件 横断課題 提出物 観点1 観点2 単元の個別根拠 前回版 前回判定 現在の単元判定'.split()+extra)
        for r in rows.values():
            mode = ['外部補完' if r.get('external') else '教室課題', '\n'.join(label for label,_ in r['sources'])] if extra else []
            writer.writerow([r[k] for k in ('item','edition','locator','source','goal','id','version','lesson','pin','practice','kind')]+
                ['\n'.join(url for _,url in r['sources']),r['condition'],r['task'],r['artifact'],*r['criteria'],
                 '\n'.join(e['url'] for e in r['evidence']),r['baseline'],r['previous'],r['decision']]+mode)
