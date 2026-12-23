"""Assessment conditions for the IAS teaching case. No activity grants coverage."""
BASELINE = 'b5dfa64663adc6b19d05220fc2e9d5b5859f1630'
NIST = 'https://csrc.nist.gov/pubs/sp/'
REFERENCES = {
    '監査': ['NIST SP 800-53A Rev.5', NIST+'800/53/a/r5/final'],
    '調査': ['NIST SP 800-86（2006）', NIST+'800/86/final'],
    '鍵管理': ['NIST SP 800-57 Part 1 Rev.5', NIST+'800/57/pt1/r5/final'],
    '開発': ['NIST SSDF 1.1', NIST+'800/218/final'],
    '運用': ['NIST CSF 2.0', 'https://www.nist.gov/cyberframework'],
}


def security_case(i):
    unit = i['parent'].split('.')[-1]
    n = i['details']['number']
    ref = {
        'digital-forensics':'調査', 'cryptography':'鍵管理',
        'secure-software-engineering':'開発','defensive-programming':'開発',
        'principles-of-secure-design':'監査','platform-security':'監査',
    }.get(unit,'運用')
    sources = [REFERENCES[ref],['文化祭の模擬ログ v1','festival-v1.csv']]
    condition = '架空の作品K2のみを使用。実名・実際の履歴・秘密情報は扱わず、外部送信や実公開はしない。'
    if ref=='調査':
        condition += ' 模擬ログを複製し、行番号と根拠を記す。学校の演習規則に従い、法的判断は担当者に委ねる。'
    if ref=='監査':
        condition += ' 掲載の権限表と記録を照合し、担当役に理由を聞いて再点検する。'
    external = (ref=='調査' and n in {3,6,7,8,9,10,11,13,14,15} or
                ref=='鍵管理' and n in {5,6,7,11,12} or
                unit=='secure-software-engineering' and n==5 or
                unit=='defensive-programming' and n==12 or
                unit=='web-security' and n==4 or
                unit=='network-security' and n==8)
    if external:
        condition += (' 外部補完。参照資料は公開版を閲覧し、演習は教員が許可した隔離環境・訓練用データに限定。'
                      '教室では紙の判定表または模擬記録で代替し、専門実技・原典の未実施部分は保留。')
    else:
        condition += ' 公開資料は参照用。閲覧できない場合は下の事例と紙の記録で検討する。'
    return condition,sources,external
