"""Expose each BOK entry as a stable reference without copying source passages."""

LEVELS = {"Familiarity": 1, "Usage": 2, "Assessment": 3}
TIERS = ("Core-Tier1", "Core-Tier2", "Elective")


# Short editorial paraphrases for the initial teaching paths. No assessment
# evidence is implied by a Japanese summary or by reaching an area-level link.
SUMMARIES = {
    "j17.SE.tools-and-environments.outcome3": "小規模なチームで管理対象を特定し、ソースの版管理ツールを使う。",
    "j17.AL.basic-analysis.outcome6": "入力規模を変えて実測し、理論から予測した所要時間の傾向を検討する。",
    "j17.AL.fundamental-data-structures-and-algorithms.outcome2": "複数の探索法を実装し、計算時間の増え方が異なる理由を示す。",
    "j17.HCI.foundations.outcome5": "既存のアプリケーションで簡単なユーザビリティテストを計画し実施する。",
    "j17.PD.parallelism-fundamentals.outcome1": "並列化で結果を早く得ることと、共有資源の利用を調整することを区別する。",
    "j17.SDF.development-methods.outcome4": "チェックリストを用いて自分のコードに典型的な誤りがないか確認する。",
    "j17.SDF.development-methods.outcome5": "小規模なチームでコードの正しさを検討するレビューに参加する。",
    "j17.SDF.development-methods.outcome7": "処理を手続きに抽象化できる箇所を見つけ、コードを整理する。",
    "j17.SDF.development-methods.outcome8": "小さなプログラムに複数のテスト手法とデバッグ手法を適用する。",
}


def expand(part):
    items = []
    for unit in part["items"]:
        if unit["standard"] != "j17" or unit["kind"] != "unit":
            items.append(unit)
            continue
        meta = unit["details"].copy()
        uid = unit["id"]
        topics = meta.pop("topics")
        outcomes = meta.pop("outcomes")
        items.append(dict(unit, details=meta))
        if not topics or not outcomes or {r[0] for r in topics} != {r[0] for r in outcomes}:
            raise ValueError(f"incomplete BOK unit {uid}")
        for kind, label, rows in [("topic", "トピック", topics), ("outcome", "到達目標", outcomes)]:
            for number, (tier, page, *rest) in enumerate(rows, 1):
                if tier not in TIERS or type(page) is not int or not 1 <= page <= 143:
                    raise ValueError(f"invalid BOK tier or page in {uid}")
                if len(rest) != int(kind == "outcome") or (rest and rest[0] not in LEVELS):
                    raise ValueError(f"invalid outcome level in {uid}")
                details = dict(tier=tier, number=number, review=meta["review"], followup=meta["followup"])
                entry = dict(id=f"{uid}.{kind}{number}", kind=kind, parent=uid, standard="j17",
                             version=unit["version"], title=f"{unit['title']} / {label} {number}",
                             url=f"{unit['url'].split('#')[0]}#page={page}",
                             locator=f"BOK p.{page} {unit['parent'][4:]}/{unit['title']} {kind} {number}",
                             details=details)
                if rest:
                    details["level"] = rest[0]
                    entry["expected"] = LEVELS[rest[0]]
                if entry["id"] in SUMMARIES:
                    entry["summary"] = SUMMARIES[entry["id"]]
                    details["review"] = "summarized"
                items.append(entry)
    return dict(part, items=items)
