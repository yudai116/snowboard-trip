# build.py と同じデータから Markdown 版を作る
import os, sys
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import build as B
C, REC, BY, yen, ROUTE = B.C, B.REC, B.BY, B.yen, B.ROUTE
L = []; w = L.append
def nm(c): return f'{c["resort"]}＋{c["hotel"]}'
def ppx(c): return yen(c["pp"]) + ("※" if c["incomplete"] else "")
w("# スノボ旅行 新幹線・行き先おまかせ 2027/2/21（日）〜22（月）\n")
w("6人（男4・女2）・初心者と中級者・全員23歳以上・東京駅発・予算 1人4〜5万円（新幹線＋宿1泊2食＋リフト2日）。2026/12/12 調査。\n")
w("金額は1人あたり＝（4名1室×4人＋2名1室×2人）÷6＋2日目リフト＋駅からの交通。レンタルは別。※は2日目のリフト代が未確認（ビッグホリデー）。\n")
a = C[0]  # 日程の例に使う（一覧の先頭）
w("## 1. おすすめ\n")
w("### エリア別のおすすめ\n")
for k, ja in B.AREAS:
    c = BY[REC[k]["id"]]; w(f'- **{ja}**：{nm(c)} {ppx(c)} — ' + "／".join(REC[k]["reasons"]))
w("\n### 目的別\n\n| 目的 | プラン | 1人あたり | 理由 |\n|---|---|---|---|")
for p in REC["purpose"]:
    c = BY[p["id"]]; w(f'| {p["what"]} | {nm(c)} | {ppx(c)} | {p["why"]} |')
F = REC.get("filter")
if F:
    w("\n### 条件で絞った結果\n"); w(F["intro"] + "\n")
    w("| 結果 | プラン | 綺麗 | バス・トイレ | 朝夕バイキング | 新幹線駅からバス | ¥45,000以下 |\n|---|---|---|---|---|---|---|")
    rows = []
    for c in C:
        ch = B.fcheck(c); ok = all(v.startswith("○") for v in ch)
        rows.append((not ok, -sum(v.startswith("○") for v in ch), c["pp"], f"{c['rank']}. {nm(c)}", c["url"], ok, ch))
    for x in F["extra"]:
        rows.append((True, -sum(v.startswith("○") for v in x["c"]), 99999, x["name"] + "（カード外）", x["url"], False, x["c"]))
    for nf, no, _, n, u, ok, ch in sorted(rows, key=lambda t: t[:3]):
        w(f'| {"✓ 合う" if ok else f"外れ（○{-no}/5）"} | [{n}]({u}) | ' + " | ".join(ch) + " |")
w("\n## 2. 比較表（★の多い順→安い順）\n")
w("同じ★の中はリフト5本以下を後ろにして安い順。★★★＝天然温泉の大浴場・楽天トラベル3.5以上・100件以上、★★＝3.0以上・15件以上、★＝それ以外（悪いのではなく、確かめられた特長が少ないという意味）。口コミはすべて楽天トラベルにそろえた。\n")
w("| # | ★ | エリア | プラン | リフト/コース | 会社 | 東京→駅 | 1人あたり | 都民なら | レンタル/人（2日） | 楽天 |\n|---|---|---|---|---|---|---|---|---|---|---|")
for c in C:
    r = c["rev"] or {}; rv = f'{r["score"]}（{r["count"]}件）' if r.get("score") else "未確認"
    rent = "未確認" if c["rb"] is None else yen(c["rb"] + c["rw"])
    w(f'| {c["rank"]} | {"★"*c["star"]} | {B.AREA_JA[c["area"]]} | {nm(c)} | {c["gel"]["lifts"]}本/{c["gel"]["courses"]}本{"（リフト少）" if c["few"] else ""} | {c["co"]} | {ROUTE[c["route"]]} | {ppx(c)} | {yen(c["pp"]-3000) if c.get("tomin") else "—"} | {rent} | {rv} |')
w("\n## 3. 候補ごとの詳細と料金の内訳\n")
for c in C:
    r = c["rev"] or {}
    w(f'### {c["rank"]}. {"★"*c["star"]} {nm(c)}（{c["co"]}）— 1人 {ppx(c)}\n')
    w("- 良い点：" + "／".join(c["pros"])); w("- 気になる点：" + "／".join(c["cons"]))
    if r.get("score"):
        w(f'- 口コミ（楽天トラベル）：{r["score"]}（{r["count"]}件）' + ("　" + "・".join(f"{k}{v}" for k, v in (r.get("items") or {}).items()) if r.get("items") else ""))
        if r.get("food"): w(f'  - ご飯の実態：{r["food"]}')
        if r.get("worry"): w(f'  - 気になる点：{r["worry"]}')
    else: w(f'- 口コミ（楽天トラベル）：{r.get("note","未確認")}')
    g = c["gel"]; w(f'- ゲレンデの規模：{B.gtxt(g)}' + ("　**リフト5本以下でマイナス**" if c["few"] else "") + (f'（{g["note"]}）' if g.get("note") else "") + f'　出典：{g["src"]} {g["url"]}')
    w(f'- ①滑れる時間：1日目 {c["ski1"]}／2日目 {c["ski2"]}')
    w(f'- ②宿⇔ゲレンデ：{c["slope"]}'); w(f'- ③駅から宿：{ROUTE[c["route"]]}／{c["station"]}')
    w(f'- ④食事：{c["meal"]}'); w(f'- ⑤お風呂：{r.get("bath") or c["bath"]}'); w(f'- ⑥レンタル：{c["rent"]}')
    w(f'- ⑦リフト券：{c["lift"]}'); w(f'- ⑧空き（2/21）：{c.get("avail") or B.AVAIL[c["src"]]}')
    lines = [f'4名1室 {yen(c["p4"])}×4＝{yen(c["p4"]*4)}', f'2名1室 {yen(c["p2"])}×2＝{yen(c["p2"]*2)}']
    if c["l2"]: lines.append(f'2日目リフト {yen(c["l2"])}×6＝{yen(c["l2"]*6)}（{c["l2txt"]}）')
    elif c["l2"] is None: lines.append(f'2日目リフト 未確認（{c["l2txt"]}）')
    else: lines.append(f'リフト 込み（{c["l2txt"]}）')
    lines.append(f'駅⇔宿の交通 {yen(c["local"])}×6＝{yen(c["local"]*6)}（{c["localtxt"]}）' if c["local"] else f'駅⇔宿の交通 ¥0（{c["localtxt"]}）')
    w("- ⑨内訳：" + "＋".join(lines) + f'＝合計 {yen(c["pp"]*6)} ÷6人＝**{ppx(c)}**' + (f'（都民なら {yen(c["pp"]-3000)}）' if c.get("tomin") else ""))
    w(f'- ⑩予約：{c["url"]}\n')
w(f"## 4. 日ごとのスケジュール（例：{nm(a)}）\n")
st = B.STN[a["route"]]
w(f'- 1日目 2/21（日）：朝 東京駅発（{B.TRAIN[a["route"]]}。上野・大宮からも乗車可。時間帯は予約時に選ぶ）→ {st}駅 → {a["station"]} → 滑走 {a["ski1"]} → 宿で夕食・お風呂')
w(f'- 2日目 2/22（月）：朝食・チェックアウト → 滑走 {a["ski2"]} → 夕方 {st}駅 → 夜 東京駅着')
w("- ほかのプランも同じ流れ。駅から宿までの行き方は各候補の③を参照（ページでは候補ごとに切り替えて表示）。\n")
w("## 5. 予約URL一覧\n")
for c in C: w(f'- {c["rank"]}. {nm(c)}（{c["co"]}）：{c["url"]}')
w("\n## 6. キャンセル料と予約の締切\n\n| 予約先 | 対象 | キャンセル料 | 補足 |\n|---|---|---|---|")
seen = {}
for c in C: seen.setdefault(c["cancel"]["who"], (c["cancel"], []))[1].append(str(c["rank"]))
for who, (k, ids) in seen.items():
    w(f'| {who} | #{",".join(ids)} | ' + "、".join(f"{x} {y}" for x, y, _ in k["steps"]) + f' | {k["note"]} |')
w("| 駅からのシャトル・直通バス | 該当プラン | 予約のみ（無料または当日払い） | 郡山のシャトルは前日16時、グリーンプラザ上越の直通バスは前日17時までに予約 |")
w("\n## 7. 注意点\n")
for n in REC["notes"]: w(f'- **{n["t"]}**：{n["b"]}')
w("\n## 8. そのほかの候補（カードにしていないもの・1人¥50,000以下）\n"); w(B.OTHERS["intro"] + "\n")
def gs(o):
    g = B.GEL.get(o.get("gkey") or "")
    return ("【リフト少】" if g and g["lifts"] <= 5 else "") + (f'{o["gkey"]} リフト{g["lifts"]}本・コース{g["courses"]}本' if g else "リフト・コース数は未確認")
for o in B.OTHERS["list"]: w(f'- {o["resort"]}＋{o["hotel"]}（{gs(o)}／{o["co"]}・{o["note"]}）{yen(o["pp"])}：{o["url"]}')
w("\n## 9. 除外した候補と理由\n"); [w(f"- {x}") for x in REC["excluded"]]
w("\n## 10. 出典\n"); [w(f"- {t}：{u}") for t, u in REC["sources"]]
w("\n" + REC["volume"])
open(os.path.join(os.path.dirname(S), "スノボ旅行_おまかせ新幹線_2月21日.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("md ok", len(L))
