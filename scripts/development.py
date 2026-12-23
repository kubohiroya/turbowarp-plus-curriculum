"""Keep supplemental assignments separate from audited course evidence."""
from pathlib import Path
if __package__:
    from . import security, intelligence, management
else:
    import security, intelligence, management

BASELINE = '99f03966e29f5af9f638baabbde3515a72548119'
PRIOR = {'j17.SDF.development-methods.outcome7','j17.SDF.development-methods.outcome8',
         'j17.SE.tools-and-environments.outcome3'}
RUBRIC = {
    'Familiarity':'具体例と用語を対応させ、成り立たない場合も説明できる',
    'Usage':'別の人が手順を再現でき、正常時と境界・例外時の予想と結果を照合できる',
    'Assessment':'同じ条件で複数案を比較し、判断が変わる条件を説明できる',
}
FORMAL = [
    ['予約モデル v1（.als）','booking.als'],
    ['Alloy 6.2.0','https://github.com/AlloyTools/org.alloytools.alloy/releases/tag/v6.2.0'],
    ['言語仕様','https://alloytools.org/spec.html'],
]


def development(data,audit,collection='development'):
    areas,prefix,baseline,case = {
        'development': (('SDF','SE'),'dev-',BASELINE,None),
        'security': (('IAS',),'ias-',security.BASELINE,security.security_case),
        'management': (('IM',),'im-',management.BASELINE,management.case),
        'intelligence': (('IS',),'is-',intelligence.BASELINE,intelligence.case),
    }[collection]
    items = {i['id']:i for i in data['items']}
    targets = {r['id']:r for r in audit['rows'] if r['counted'] and r['area'] in areas}
    lessons = {l['id']:l for l in data['lessons']}
    rows = {}
    for line in (Path(__file__).resolve().parents[1]/collection/'tasks.txt').read_text().splitlines():
        key,uid,task,artifact,first = line.split('|')
        if key in rows or not all(line.split('|')):
            raise ValueError(key)
        i,r,l = items[key],targets[key],lessons[uid]
        area = r['area']
        level = i['details']['level']
        formal = '.formal-methods.' in key
        condition = ('個人で取り組む。実装は完成例を閉じて新規に作り、境界値と修正理由を残す。'
                     if area=='SDF' else '判断の根拠に版と担当を記す。')
        condition += ' 共同作業は二人以上で実施。模擬・単独の場合は共同部分を保留。'
        if formal:
            condition += ' 外部演習は利用許可のある端末で配布版のライセンスに従いAlloy 6.2.0で両方のcheckを実行。代替は下の全探索または紙の遷移表。ツール操作は別評価。'
        sources = FORMAL if formal else []
        if key=='j17.SE.requirements-engineering.outcome7':
            sources = [['ISO/IEC/IEEE 29148:2011','https://www.iso.org/standard/45171.html']]
            condition += ' 原典指定の2011年版を利用できる場合は契約の範囲で要求品質の各特性と照合。利用できない場合は課題文の三観点で代替し、規格による評価は保留。'
        if key=='j17.SE.software-construction.outcome8':
            sources = [['Git講座の固定版',l['url'].split('/blob/')[0]+'/tree/'+l['url'].split('/blob/')[1].split('/')[0]]]
            condition += ' 許可された既存システムの固定版を使用。小規模な講座内の変更追跡で代替した場合、大規模な変更分析は保留。'
        external = False
        if case:
            condition,sources,external = case(i)
        evidence = [dict(lesson=m['lesson'],url=m['evidence'],reason=m['reason'])
                    for m in data['mappings'] if m['item']==key]
        rows[key] = dict(item=key,id=prefix+key,version=1,standard=area,edition=i['version'],
            locator=i['locator'],title=r['focus'],goal=i['details']['tier']+' ／ '+level+'　'+audit['levels'][i['expected']],
            source=i['url'],lesson=l['course']+'/'+uid,pin=l['url'],guide=l['guide'],editor=l['editor'],
            titleLesson=l['title'],practice=l['assessment'],kind=area,condition=condition,
            sources=sources,task=task,artifact=artifact,criteria=[first,RUBRIC[level]],
            baseline=baseline,previous='部分対応' if key in PRIOR else '未確認',decision=r['state'],evidence=evidence)
        if case:
            rows[key]['external'] = external
            rows[key]['goal'] += ' ／ '+r['focus']
    if rows.keys()!=targets.keys():
        raise ValueError('Incomplete development tasks')
    return rows
