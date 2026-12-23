"""IM case. Use the pinned library CSVs in both browser and standalone SQLite exercises."""
import csv
import json
from pathlib import Path

BASELINE = 'a37b3b579e6626c9c1ca7b98dd44ae9c9b08171a'
ROOT = Path(__file__).resolve().parents[1]
LABS = json.loads((ROOT/'school/labs.json').read_text())
EXTERNAL = {
    'database-systems': {7}, 'data-modeling': {8}, 'indexing': {5},
    'relational-databases': {2}, 'query-languages': {1,2,3,5,6},
    'transaction-processing': set(range(1,8)), 'physical-database-design': {9},
}
PG = 'https://www.postgresql.org/docs/16/'


def case(item):
    unit = item['parent'].split('.')[-1]
    n = item['details']['number']
    external = n in EXTERNAL.get(unit,set())
    path = 'inquiry' if unit=='information-storage-and-retrieval' or (
        unit=='information-management-concepts' and n in (1,7,11)) else 'library'
    lab = LABS[path]
    repo = 'turbowarp-plus-guides-'+lab['repo']
    sources = [[lab['title'],f'https://kubohiroya.github.io/{repo}/{path}/'],
               ['実習の固定版',f"https://github.com/kubohiroya/{repo}/blob/{lab['sha']}/docs/{path}/index.html"]]
    condition = '架空の蔵書・貸出を使う。追加した条件や例は元の記録と分けて提出する。'
    if external:
        condition += ' 外部補完。利用許可のある練習環境で実行し、製品と版・入力・実行結果を提出。紙の表や模擬操作で代替した場合は実機評価を保留。'
        if unit=='transaction-processing' and n in (5,6):
            sources.append(['PostgreSQL 16 分離レベル',PG+'transaction-iso.html'])
            condition += ' PostgreSQL 16の練習用DBで二つの接続の実行順を記録する。'
        elif unit=='query-languages' and n==6:
            sources.append(['PostgreSQL 16 手続き',PG+'sql-createprocedure.html'])
        elif unit=='query-languages' and n==5:
            sources.append(['Java SE 21 Stream','https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Stream.html'])
        elif unit=='data-modeling':
            sources.append(['W3C XML Schema 1.0 第2版','https://www.w3.org/TR/xmlschema-0/'])
        else:
            sources.extend([['Python 3.12 sqlite3','https://docs.python.org/3.12/library/sqlite3.html'],
                            ['SQLite 3 実行計画','https://sqlite.org/eqp.html'],
                            ['SQLite 3 トランザクション','https://sqlite.org/lang_transaction.html']])
            condition += ' 下の実習ファイルを保存し python library_lab.py で実行。課題に合わせSQLを変えて、同じ結果になるか検査する。'
    return condition,sources,external


def export_lab(target):
    base = ROOT/'management'
    code = (base/'library_lab.py').read_text()
    rows = {}
    for key in ('books','loans'):
        path = base/(key+'.csv')
        text = path.read_text(encoding='utf-8')
        code = code.replace(key.upper()+' = None',key.upper()+' = '+repr(text))
        rows[key] = list(csv.DictReader(text.splitlines()))
    (target/'library_lab.py').write_text(code,encoding='utf-8')
    (target/'library-data.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
