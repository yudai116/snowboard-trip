# data.py と stars.json から、template.html のデザインで比較ページ（index.html）を作る
import json, os, re, html, sys
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
from data import C, ROUTE, LV, TIN
E = html.escape
TPL = open(os.path.join(S, "template.html"), encoding="utf-8").read()
STYLE = re.search(r"<style>.*?</style>", TPL, re.S).group(0)
SCRIPT = re.search(r"<script>.*?</script>", TPL, re.S).group(0)
SCRIPT = SCRIPT.replace("state.plan = firstVerdict ? firstVerdict.dataset.plan : null;",
  "state.plan = firstVerdict ? firstVerdict.dataset.plan : (document.querySelector('.card') || {dataset: {}}).dataset.plan || null;")
SCRIPT = SCRIPT.replace("if (v && v.dataset.plan) state.plan = v.dataset.plan;",
  "if (v && v.dataset.plan) state.plan = v.dataset.plan; else { var fc = document.querySelector(mode === 'all' ? '.card' : '.card[data-mode=' + mode + ']'); if (fc) state.plan = fc.dataset.plan; }")
STARS = json.load(open(os.path.join(S, "stars.json"), encoding="utf-8"))
OTHERS = json.load(open(os.path.join(S, "others.json"), encoding="utf-8"))
AREAS = [("niigata", "新潟"), ("nagano", "長野"), ("fukushima", "福島"), ("gunma", "群馬")]
AREA_JA = dict(AREAS)
TOMIN = 3000

def yen(v): return f"¥{v:,}"

GEL = json.load(open(os.path.join(S, "gel.json"), encoding="utf-8"))
def gel_key(name):
    hits = [(name.find(k), -len(k), k) for k in GEL if k in name]
    return min(hits)[2] if hits else None
FEW = 5  # リフトがこの本数以下はマイナス
for c in C:
    s = STARS.get(c["id"], {})
    c["star"] = s.get("star", 1); c["rev"] = s
    c["gel"] = GEL[gel_key(c["resort"])]
    c["few"] = c["gel"]["lifts"] <= FEW
    if c["few"]: c["cons"] = [f'リフトが{c["gel"]["lifts"]}本と少ない（滑れる範囲が狭く、2日だと飽きやすい）'] + c["cons"]
    elif c["gel"]["courses"] <= 5: c["cons"] = [f'コースが{c["gel"]["courses"]}本と少なめ（リフトは{c["gel"]["lifts"]}本）'] + c["cons"]
# 並び：★の多い順 → 同じ★の中はリフト5本以下を後ろに → 安い順
C.sort(key=lambda c: (-c["star"], c["few"], c["pp"]))
for i, c in enumerate(C, 1): c["rank"] = i
BY = {c["id"]: c for c in C}
DEF = C[0]["id"]  # 最初に選ばれている候補（一覧の先頭）
cheapest = min(c["pp"] for c in C if not c["incomplete"])

REC = json.load(open(os.path.join(S, "rec.json"), encoding="utf-8"))  # おすすめ（全体・エリア別・目的別）

def stars_txt(n): return "★" * n + "☆" * (3 - n)
def title(c): return f'{c["resort"]}＋{c["hotel"]}'

def badges(c):
    b = []
    if c["pp"] == cheapest: b.append('<span class="badge cheap">最安</span>')
    b.append(f'<span class="badge">{stars_txt(c["star"])}</span>')
    if c["few"]: b.append(f'<span class="badge few">リフト{c["gel"]["lifts"]}本</span>')
    if c["l2"] == 0 and "込み" in c["l2txt"]: b.append('<span class="badge">2日券込み</span>')
    if c["rb"] == 0 or (c["src"] == "ORION"): b.append('<span class="badge">レンタル込み</span>')
    if "0分" in c["slope"] or "1分" in c["slope"]: b.append('<span class="badge fast">ゲレンデ目の前</span>')
    if c.get("tomin"): b.append('<span class="badge">都民割の対象</span>')
    b.append(f'<span class="badge">{AREA_JA[c["area"]]}</span><span class="badge">{E(c["co"])}</span>')
    return "".join(b)

def gspec(c):
    g = c["gel"]; few = " bad" if c["few"] else ""
    items = [f'<span class="gs{few}">リフト<b class="num">{g["lifts"]}</b>本</span>', f'<span class="gs">コース<b class="num">{g["courses"]}</b>本</span>']
    if g.get("deg"): items.append(f'<span class="gs">最大斜度<b class="num">{g["deg"]}</b>°</span>')
    if g.get("run"): items.append(f'<span class="gs">最長<b class="num">{g["run"]/1000:.1f}</b>km</span>')
    return f'<div class="gspec">{"".join(items)}</div>'

def gtxt(g):
    t = f'リフト{g["lifts"]}本・コース{g["courses"]}本'
    if g.get("deg"): t += f'・最大斜度{g["deg"]}°'
    if g.get("run"): t += f'・最長滑走{g["run"]:,}m'
    if g.get("diff"): t += f'・標高差{g["diff"]}m'
    return t

def levels(c):
    v = c["gel"].get("lv")
    if v:
        return f'<div class="levels"><span class="lv g"><i></i>初級 {v[0]}%</span><span class="lv r"><i></i>中級 {v[1]}%</span><span class="lv k"><i></i>上級 {v[2]}%</span></div>'
    for k, v in LV.items():
        if k in c["resort"]:
            return f'<div class="levels"><span class="lv g"><i></i>初級 {v[0]}%</span><span class="lv r"><i></i>中級 {v[1]}%</span><span class="lv k"><i></i>上級 {v[2]}%</span></div>'
    return ""

def breakdown(c):
    rows = [f'<tr><td>ツアー代金 4名1室<small>{yen(c["p4"])} × 4人（往復新幹線・宿2食・リフト）</small></td><td>{yen(c["p4"]*4)}</td></tr>',
            f'<tr><td>ツアー代金 2名1室<small>{yen(c["p2"])} × 2人</small></td><td>{yen(c["p2"]*2)}</td></tr>']
    if c["l2"]:
        rows.append(f'<tr><td>2日目のリフト<small>{E(c["l2txt"])} × 6人</small></td><td>{yen(c["l2"]*6)}</td></tr>')
    elif c["l2"] is None:
        rows.append(f'<tr><td>2日目のリフト<small>{E(c["l2txt"])}</small></td><td>未確認</td></tr>')
    else:
        rows.append(f'<tr><td>リフト<small>{E(c["l2txt"])}</small></td><td>込み</td></tr>')
    if c["local"]:
        rows.append(f'<tr><td>駅⇔宿・ゲレンデの交通（各自払い）<small>{E(c["localtxt"])} × 6人</small></td><td>{yen(c["local"]*6)}</td></tr>')
    else:
        rows.append(f'<tr><td>駅⇔宿・ゲレンデの交通<small>{E(c["localtxt"])}</small></td><td>¥0</td></tr>')
    tot = c["pp"] * 6
    lab = "合計（6人） ／ 1人あたり" + ("（2日目リフト別）" if c["incomplete"] else "")
    rows.append(f'<tr class="total"><td>{lab}</td><td>{yen(tot)} ／ {yen(c["pp"])}</td></tr>')
    if c.get("tomin"):
        rows.append(f'<tr><td>都民なら<small>東京都「被災地応援ツアー」1人1泊¥3,000引き（トラベルインに申請・後日返金。枠がなくなると終了）</small></td><td>{yen(c["pp"]-TOMIN)}</td></tr>')
    if c["rb"] is None:
        rows.append('<tr class="rental"><td>レンタル（借りる人だけ）<small>ツアーに込みのレンタルなし。現地で借りる（料金は未確認）</small></td><td>未確認</td></tr>')
    else:
        note = c.get("rentnote") or f'ボードセット 2日 {yen(c["rb"])}＋ウェア 2日 {yen(c["rw"])}'
        rows.append(f'<tr class="rental"><td>レンタル（借りる人だけ・1人あたり）<small>{E(note)}</small></td><td>＋{yen(c["rb"]+c["rw"])}</td></tr>')
    return '<table class="breakdown">' + "".join(rows) + "</table>"

def review_block(c):
    r = c["rev"]
    if not r or not r.get("score"):
        return f'<p class="muted">口コミ（楽天トラベル）：{E(r.get("note","未確認")) if r else "未確認"}</p>'
    sub = "・".join(f"{k}{v}" for k, v in (r.get("items") or {}).items())
    s = f'<p class="muted">楽天トラベル <b>{r["score"]}</b>（{r["count"]}件）{("｜" + E(sub)) if sub else ""}</p>'
    if r.get("food"): s += f'<p class="pro">ご飯の実態：{E(r["food"])}</p>'
    if r.get("worry"): s += f'<p class="con">口コミで気になる点：{E(r["worry"])}</p>'
    return s

def info(c):
    r = c["rev"] or {}
    bath = r.get("bath") or c["bath"]
    g = c["gel"]
    gl = f'{gtxt(g)}<br><small>{E(g["note"]) + "。" if g.get("note") else ""}出典：<a href="{E(g["url"])}" target="_blank" rel="noopener">{E(g["src"])}</a></small>'
    items = [("ゲレンデの規模", gl), ("滑れる時間", f'1日目：{c["ski1"]}<br>2日目：{c["ski2"]}'),
             ("宿⇔ゲレンデ", c["slope"]), ("駅から宿", f'{ROUTE[c["route"]]}<br>{c["station"]}'),
             ("食事", c["meal"]), ("お風呂", bath), ("レンタル", c["rent"]), ("リフト券", c["lift"]),
             ("空き（2/21）", c.get("avail") or AVAIL[c["src"]]), ("禁煙", r.get("smoke") or "全室禁煙（ツアーの表示）" if c["src"]=="TIN" else (r.get("smoke") or "禁煙の部屋（ツアーの表示）"))]
    lis = "".join(f'<tr><td>{k}</td><td>{v if "<br>" in v else E(v)}</td></tr>' for k, v in items)
    return f'<table class="breakdown info">{lis}</table>'

PHOTOS = json.load(open(os.path.join(S, "photos.json"), encoding="utf-8"))
def photos(c):
    p = PHOTOS.get(c["id"], {}); figs = []
    if p.get("hotel"):
        figs.append(f'<figure><img src="img/{p["hotel"]}.jpg" alt="{E(c["hotel"])}" loading="lazy"><figcaption>宿：{E(c["hotel"].split("（")[0])}</figcaption></figure>')
    else:
        figs.append(f'<figure class="nophoto"><a href="{E(c["url"])}" target="_blank" rel="noopener">宿の写真は{E(c["co"])}のページで見られます ↗</a></figure>')
    if p.get("gel"):
        figs.append(f'<figure><img src="img/{p["gel"]}.jpg" alt="{E(c["resort"])}" loading="lazy"><figcaption>ゲレンデ：{E(c["resort"].split("（")[0])}</figcaption></figure>')
    credits = sorted({x for x in [p.get("hcredit"), "トラベルイン" if p.get("gel") else None] if x})
    cr = f'<p class="photo-credit">写真：{"・".join(credits)}のツアーページより</p>' if credits else ""
    return f'<div class="photos">{"".join(figs)}</div>{cr}'

AVAIL = {"TIN": "4名1室・2名1室とも「〇」（空きあり。何室かは出ない）",
         "BH": "4名1室・2名1室とも在庫あり（表示上限9）。1予約9名まで、部屋タイプが違うと別予約",
         "ORION": "在庫表示「☆」（意味は未確認）。リクエスト予約で、成立は申込後の回答待ち"}

def card(c):
    pc = "".join(f'<p class="pro">{E(p)}</p>' for p in c["pros"]) + "".join(f'<p class="con">{E(p)}</p>' for p in c["cons"])
    if c["incomplete"]: pc += '<p class="con">金額は2日目のリフト代を含まない</p>'
    sel = " selected" if c["id"] == DEF else ""
    ok, cond = cond_block(c); nok = sum(v.startswith("○") for v in fcheck(c))
    return f'''
      <article class="card{sel}{" pass" if ok else ""}" id="card-{c["id"]}" data-mode="{c["area"]}" data-plan="{c["id"]}">
        <div class="card-head">
          <div class="rank num">{c["rank"]}</div>
          <div>
            <h3>{E(title(c))}</h3>
            <div class="badges"><span class="badge viewing"{"" if sel else " hidden"}>表示中</span>{badges(c)}</div>
          </div>
        </div>
        <div class="price-row">
          <div class="price-big num"><span class="yen">¥</span>{c["pp"]:,}{"<small>＋2日目リフト</small>" if c["incomplete"] else ""}</div>
          <div class="price-unit">1人あたり（新幹線・宿2食・リフト2日・現地交通）</div>
        </div>
        {gspec(c)}
        <p class="mini"><span class="{"cok" if ok else "cn"}">{"✓ 条件に全部合う" if ok else f"条件 ○{nok}/5"}</span><span>宿 {stars_txt(c["star"])}</span><span>{E(c["station"].split("→")[0])}から{E(short_access(c))}</span></p>
        <details class="cmore">
          <summary>詳細を見る（写真・条件・良い点・口コミ・内訳）</summary>
          {photos(c)}
          {cond}
          {levels(c)}
          <div class="pc">{pc}{review_block(c)}</div>
          <details>
            <summary>宿・滑走・レンタルの詳細</summary>
            {info(c)}
          </details>
          <details>
            <summary>料金の内訳を見る</summary>
            {breakdown(c)}
          </details>
        </details>
        <div class="btns">
          <a class="btn" href="{E(c["url"])}" target="_blank" rel="noopener">このツアーを見る・予約 <small>{E(c["co"])}</small></a>
          <button class="btn show" type="button" data-show="{c["id"]}">日程・キャンセル料を見る</button>
        </div>
      </article>'''

STN = {"yuzawa": "越後湯沢", "nagano": "長野", "iiyama": "飯山", "ueda": "上田", "koriyama": "郡山", "karuizawa": "軽井沢"}
TRAIN = {"yuzawa": "上越新幹線", "nagano": "北陸新幹線", "iiyama": "北陸新幹線", "ueda": "北陸新幹線", "koriyama": "東北新幹線", "karuizawa": "北陸新幹線"}
def schedule(c):
    st = STN[c["route"]]
    d1 = [("朝", f'東京駅 発（{TRAIN[c["route"]]}）', "列車の時間帯は予約のときに選ぶ。上野・大宮からも乗れる", True),
          ("", f'{st}駅 着', ROUTE[c["route"]].split(" ", 1)[1], False),
          ("", "宿・ゲレンデへ", c["station"], False),
          ("昼", "滑走", c["ski1"], True),
          ("夜", "宿で夕食・お風呂", c["meal"].split("／")[0], False)]
    d2 = [("朝", "朝食・チェックアウト", "荷物は宿かスキー場に預ける", False),
          ("", "滑走", c["ski2"], True),
          ("夕方", f'{st}駅へ戻る', c["station"].split("→")[1] if "→" in c["station"] else "", False),
          ("夜", "東京駅 着", ROUTE[c["route"]].split(" ", 1)[1], True)]
    def ol(lst): return "".join(f'<li{" class=\"key\"" if k else ""}><span class="t">{t}</span><span class="dot"></span><span class="what">{E(w)}<small>{E(s)}</small></span></li>' for t, w, s, k in lst)
    hid = "" if c["id"] == DEF else " hidden"
    return f'''<div class="plan-block" data-plan="{c["id"]}"{hid}>
      <div class="day"><h3>1日目 2/21（日）</h3><ol class="timeline">{ol(d1)}</ol></div>
      <div class="day"><h3>2日目 2/22（月）</h3><ol class="timeline">{ol(d2)}</ol></div>
      <p class="muted">時刻・所要時間は目安です。列車は予約の画面で時間帯を選びます（駅からのバスに間に合う時間を選ぶ）。</p>
    </div>'''

def cancel(c):
    k = c["cancel"]; hid = "" if c["id"] == DEF else " hidden"
    steps = "".join(f'<div class="step {cl}">{E(a)}<b>{E(b)}</b></div>' for a, b, cl in k["steps"])
    extra = ""
    if c["route"] == "koriyama" or "シャトル" in c["localtxt"] and "予約" in c["localtxt"]:
        extra = '<p class="muted">駅からのシャトルバスは別に予約（前日16〜17時まで）。</p>'
    return f'''<div class="plan-block" data-plan="{c["id"]}"{hid}>
      <div class="cancel"><h3>{E(k["who"])}（コース番号 {E(c["course"] or "")}）</h3><div class="steps">{steps}</div><p class="muted">{E(k["note"])}</p>{extra}</div>
      <div class="cancel"><h3>リフト券・レンタル</h3><p class="muted">ツアーに込みのリフト券・レンタルはツアーのキャンセル料に含まれます。スキー場のWebで別に買うリフト券は、多くが購入後のキャンセル不可（八方・野沢・ネコマ・Hakuba Valley共通券）。猪苗代のWeb予約は当日中なら無料。</p></div>
    </div>'''

def verdict(rec, mode, label, hidden):
    c = BY[rec["id"]]
    rs = "".join(f"<li>{E(x)}</li>" for x in rec["reasons"])
    facts = f'''<dl class="facts"><div class="fact"><dt>移動</dt><dd>{E(ROUTE[c["route"]].split(" ")[0].replace("東京→",""))}</dd></div>
      <div class="fact"><dt>宿</dt><dd>{stars_txt(c["star"])}</dd></div>
      <div class="fact"><dt>予算5万</dt><dd>{("−" + yen(50000 - c["pp"])) if c["pp"] <= 50000 else ("+" + yen(c["pp"] - 50000))}</dd></div></dl>'''
    return f'''
  <section class="verdict"{' id="best"' if mode=="all" else ""} data-mode="{mode}" data-plan="{c["id"]}" aria-labelledby="best-{mode}"{" hidden" if hidden else ""}>
    <span class="label">{E(label)}</span>
    <h2 id="best-{mode}">{E(title(c))}</h2>
    <div class="price-row">
      <div class="price-big num"><span class="yen">¥</span>{c["pp"]:,}</div>
      <div class="price-unit">1人あたり（6人・総額 {yen(c["pp"]*6)}）</div>
    </div>
    {facts}
    <ul class="reasons">{rs}</ul>
    <div class="deadline">無料で取り消せるのは <span class="num">1/31</span> まで。申込は <span class="num">2/11</span> まで</div>
    <div class="btns">
      <a class="btn" href="{E(c["url"])}" target="_blank" rel="noopener">このツアーを予約 <small>{E(c["co"])}</small></a>
      <button class="btn show" type="button" data-show="{c["id"]}">日程・キャンセル料を見る</button>
    </div>
  </section>'''

def fcheck(c):
    F = REC["filter"]; r = c["rev"] or {}
    cl = (r.get("items") or {}).get("清潔さ"); n = r.get("count") or 0
    if cl and n >= 15: a = ("○ " if cl >= 3.5 else "× ") + f"清潔さ{cl}（{n:,}件）"
    elif cl: a = f"△ 清潔さ{cl}（口コミ{n}件で少ない）"
    else: a = "△ 楽天の清潔さの評価なし"
    b = F["bath"].get(c["id"], "△ 未確認")
    ml = c["meal"]; parts = ml.split("／")
    if "未確認" in ml: m = "△ 食事の内容は未確認"
    elif len(parts) == 2 and all(re.search("バイキング|ビュッフェ", p) and "ハーフ" not in p for p in parts): m = "○ " + ml
    else: m = "× " + ml
    st = c["station"]
    if re.search("JR上越線|長野電鉄|磐越西線|しなの鉄道", st.split("、または")[0]): t = "× " + st.split("→")[0] + "から在来線に乗り換え"
    else: t = "○ " + "→".join(st.split("→")[:2])
    if c["incomplete"]: p = f"△ {yen(c['pp'])}＋2日目リフト（未確認）"
    elif c["pp"] <= 45000: p = f"○ {yen(c['pp'])}"
    else: p = f"× {yen(c['pp'])}"
    return [a, b, m, t, p]

HEADS = ["綺麗", "バス・トイレ", "朝夕バイキング", "新幹線駅からバス", "¥45,000以下"]
def chips(ch):
    return "".join(f'<li class="{"ok" if v.startswith("○") else ("ng" if v.startswith("×") else "un")}"><span>{E(h)}</span>{E(v)}</li>' for h, v in zip(HEADS, ch))

def short_access(c):
    st = c["station"].split("、または")[0].split("→")
    t = st[1] if len(st) > 1 else st[0]
    return re.sub(r"（.*?）", "", t)

def cond_block(c):
    ch = fcheck(c); ok = all(v.startswith("○") for v in ch); n = sum(v.startswith("○") for v in ch)
    note = REC["filter"]["manual_notes"].get(c["id"], "")
    head = "✓ 条件に全部合う" if ok else f"条件 ○ {n}/5"
    return ok, f'''<div class="fl{" pass" if ok else ""}"><div class="fl-h"><b>{head}</b></div><ul>{chips(ch)}</ul>{f'<p class="muted">{E(note)}</p>' if note else ""}</div>'''

def cond_intro():
    npass = sum(all(v.startswith("○") for v in fcheck(c)) for c in C)
    intro = REC["filter"]["intro"].split("。カードの全")[0] + "。"
    return npass, f'''<div class="condbar"><button type="button" class="sortbtn" id="only-pass" aria-pressed="false">条件に全部合うものだけ（{npass}件）</button><details class="hint"><summary>条件の中身</summary><p class="muted">{E(intro)} 各カードの「詳細を見る」で○×を見られます。</p></details></div>'''

def extra_cond():
    rows = "".join(f'''<div class="fl"><div class="fl-h"><a href="{E(x["url"])}" target="_blank" rel="noopener">{E(x["name"])} ↗</a></div><ul>{chips(x["c"])}</ul>{f'<p class="muted">{E(x["note"])}</p>' if x.get("note") else ""}</div>''' for x in REC["filter"]["extra"])
    return f'<details><summary>カードにしていない宿の条件チェック（{len(REC["filter"]["extra"])}件）</summary>{rows}</details>'

def purpose():
    lis = ""
    for p in REC["purpose"]:
        c = BY[p["id"]]
        lis += f'<tr><td><b>{E(p["what"])}</b><small>{E(p["why"])}</small></td><td><button class="btn show" type="button" data-show="{c["id"]}" style="min-height:40px">{E(c["hotel"].split("（")[0])} {yen(c["pp"])}</button></td></tr>'
    return f'<section id="purpose" aria-labelledby="purpose-title"><h2 id="purpose-title">目的別のおすすめ</h2><table class="breakdown purpose">{lis}</table></section>'

def others():
    def gs(o):
        g = GEL.get(o.get("gkey") or "")
        if not g: return "リフト・コース数は未確認"
        return ("【リフト少】" if g["lifts"] <= FEW else "") + f'{o["gkey"]}：リフト{g["lifts"]}本・コース{g["courses"]}本'
    trs = "".join(f'<tr><td>{E(o["resort"])}＋{E(o["hotel"])}<small>{E(gs(o))}</small><small>{E(o["co"])}・{E(o["note"])}</small></td><td><a href="{E(o["url"])}" target="_blank" rel="noopener">{yen(o["pp"])}</a></td></tr>' for o in OTHERS["list"])
    return f'<details><summary>そのほかの候補（{len(OTHERS["list"])}件・カードにしていないもの）</summary><p class="muted">{E(OTHERS["intro"])}</p><table class="breakdown">{trs}</table></details>'

EXTRA_CSS = """
<style>
[hidden] { display: none !important; }
.fl { background: var(--surface); border-radius: var(--radius); box-shadow: var(--shadow); padding: 14px 16px; margin: 10px 0; border: 2px solid transparent; display: grid; gap: 8px; }
.fl.pass { border-color: var(--good); }
.fl-h { display: grid; gap: 2px; }
.fl-h b { font-size: 13px; color: var(--ink-2); }
.fl.pass .fl-h b { color: var(--good); }
.fl-h a { font-weight: 700; font-size: 16px; color: var(--ink); }
.fl ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.fl li { font-size: 14px; display: grid; grid-template-columns: 7.5em minmax(0,1fr); gap: 6px; padding: 4px 8px; border-radius: 8px; }
.fl li span { color: var(--ink-2); font-size: 13px; }
.fl li.ok { background: var(--good-soft); }
.fl li.ng { background: var(--bad-soft); color: var(--bad); font-weight: 700; }
.fl li.un { background: var(--warn-soft); }
.fl p { margin: 0; }
.card .fl { box-shadow: none; margin: 8px 0; padding: 10px 12px; }
.mini { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 6px 0 2px; font-size: 13px; color: var(--ink-2); }
.mini .cok { color: var(--good); font-weight: 700; }
.mini .cn { font-weight: 700; color: var(--ink); }
details.cmore { border-top: 1px solid var(--line); margin-top: 8px; }
details.cmore > summary { cursor: pointer; min-height: 48px; display: flex; align-items: center; font-weight: 700; }
.condbar { margin: 4px 0 10px; }
details.hint > summary { cursor: pointer; min-height: 40px; display: flex; align-items: center; font-size: 14px; color: var(--ink-2); }
.condbar p { margin: 6px 0 0; font-size: 13px; }
.only-pass .cards .card:not(.pass), .only-pass .bars .bar:not(.pass) { display: none; }
@media (min-width: 900px) {
  .wrap { max-width: 1240px; padding-left: max(32px, env(safe-area-inset-left, 0px)); padding-right: max(32px, env(safe-area-inset-right, 0px)); }
  .hero-band { margin-left: calc(-1 * max(32px, env(safe-area-inset-left, 0px))); margin-right: calc(-1 * max(32px, env(safe-area-inset-right, 0px))); padding-left: max(32px, env(safe-area-inset-left, 0px)); padding-right: max(32px, env(safe-area-inset-right, 0px)); border-radius: 0 0 16px 16px; }
  .hero-band h1 { font-size: 40px; line-height: 1.1; }
  .modes { grid-template-columns: repeat(5, minmax(0, 1fr)); max-width: 760px; }
  .verdict { max-width: 760px; }
  .toc { justify-content: center; }
  .breakdown.purpose { max-width: 900px; }
  .bars { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 28px; }
  .cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start; }
  #schedule .plan-block, #cancel .plan-block { max-width: 900px; }
  #notes, #more { max-width: 900px; }
}
@media (min-width: 1200px) {
  .cards { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
.sorts { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin: 8px 0 4px; }
.sorts span { font-size: 13px; color: var(--ink-2); margin-right: 2px; }
.sortbtn { min-height: 44px; padding: 0 14px; border-radius: 22px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); font: inherit; font-size: 14px; font-weight: 700; cursor: pointer; }
.sortbtn[aria-pressed="true"] { background: var(--ink); color: var(--surface); border-color: var(--ink); }
.sortbtn:focus-visible { outline: 3px solid var(--ice); outline-offset: 2px; }
.sort-note { margin: 0 0 8px; font-size: 13px; }
.gspec { display: flex; flex-wrap: wrap; gap: 6px; }
.gs { font-size: 13px; padding: 4px 10px; border-radius: 8px; background: var(--surface-2); color: var(--ink-2); }
.gs b { font-size: 18px; color: var(--ink); margin: 0 2px; }
.gs.bad { background: var(--bad-soft); color: var(--bad); font-weight: 700; }
.gs.bad b { color: var(--bad); }
.badge.few { background: var(--bad-soft); color: var(--bad); }
.breakdown td small + small { margin-top: 2px; }
.photos { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap: 8px; margin: 0; }
.photos figure { margin: 0; min-width: 0; }
.photos img { display: block; width: 100%; aspect-ratio: 3 / 2; object-fit: cover; border-radius: 10px; background: var(--surface-2, var(--bg)); }
.photos figcaption { font-size: 13px; color: var(--ink-2); margin-top: 4px; line-height: 1.35; }
.photos .nophoto { display: flex; align-items: center; justify-content: center; aspect-ratio: 3 / 2; border-radius: 10px; border: 1px dashed var(--line, var(--ink-2)); padding: 8px; text-align: center; font-size: 13px; }
.photo-credit { font-size: 13px; color: var(--ink-2); margin: -6px 0 0; }
.breakdown.info td:first-child { white-space: nowrap; color: var(--ink-2); font-size: 13px; width: 6.5em; vertical-align: top; }
.breakdown.info td:last-child { text-align: left; white-space: normal; font-family: var(--font-body); font-size: 14px; }
.breakdown.purpose td:last-child { white-space: normal; text-align: right; }
.breakdown.purpose td small { display: block; }
.price-big small { font-size: 14px; font-family: var(--font-body); color: var(--ink-2); margin-left: 4px; }
.pc .muted { margin: 4px 0 0; display: block; }
</style>"""

def build():
    allrec = REC["all"]
    modes = '<button class="mode" type="button" data-mode="all" aria-pressed="true">すべて<small>%d件</small></button>' % len(C)
    for a, ja in AREAS:
        n = [c for c in C if c["area"] == a]
        modes += f'<button class="mode" type="button" data-mode="{a}" aria-pressed="false">{ja}<small>{yen(min(c["pp"] for c in n))}〜</small></button>'
    verdicts = ""
    for a, ja in AREAS:
        verdicts += verdict(REC[a], a, f"{ja}ならこれ", True)
    bars = "".join(f'<button class="bar{" pass" if all(v.startswith("○") for v in fcheck(c)) else ""}" type="button" data-mode="{c["area"]}" data-plan="{c["id"]}" data-value="{c["pp"]}" data-lifts="{c["gel"]["lifts"]}" data-star="{c["star"]}" data-rank="{c["rank"]}" aria-pressed="{str(c["id"]==DEF).lower()}"><span class="name">{c["rank"]}. {E(c["resort"].split("（")[0])}＋{E(c["hotel"].split("（")[0])}{"※" if c["incomplete"] else ""}（{"★"*c["star"]}・リフト{c["gel"]["lifts"]}本{"・少" if c["few"] else ""}）</span><span class="val num">{yen(c["pp"])}</span><span class="track"><span class="fill" style="display:block;width:80%"></span></span></button>' for c in C)
    cards = "".join(card(c) for c in C)
    sch = "".join(schedule(c) for c in C); can = "".join(cancel(c) for c in C)
    first = BY[DEF]
    notes = "".join(f'<div class="note{(" " + n.get("cls","")) if n.get("cls") else ""}"><b>{E(n["t"])}</b>{E(n["b"])}</div>' for n in REC["notes"])
    excl = "".join(f"<li>{E(x)}</li>" for x in REC["excluded"])
    srcs = "".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a></li>' for t, u in REC["sources"])
    body = f'''<title>鎌パスノボv2</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Zen+Kaku+Gothic+New:wght@400;500;700;900&display=swap">
{STYLE}{EXTRA_CSS}
<div class="wrap">
  <header class="hero-band">
    <div>
      <div class="eyebrow">SNOWBOARD TRIP</div>
      <h1>鎌パスノボv2</h1>
      <div class="trip-meta"><span>2/21（日）〜22（月）</span><span>6人（男4・女2）</span><span>予算 4〜5万円/人</span><span>2026/12/12 調査</span></div>
    </div>
    <div>
      <div class="mode-label" id="mode-label">エリアで選ぶ（全部 新幹線）</div>
      <div class="modes" role="group" aria-labelledby="mode-label">{modes}</div>
    </div>
    <svg class="ridge" viewBox="0 0 400 44" preserveAspectRatio="none" aria-hidden="true"><path d="M0 44 L0 30 L40 18 L70 26 L120 6 L160 22 L200 12 L250 28 L300 4 L340 20 L370 14 L400 24 L400 44 Z"/></svg>
  </header>
  {verdicts}
  <nav class="toc" aria-label="目次"><a href="#purpose">目的別</a><a href="#compare">候補</a><a href="#schedule">日程</a><a href="#cancel">キャンセル料</a><a href="#notes">注意</a><a href="#more">詳細</a></nav>
  {purpose()}
  <section id="compare" aria-labelledby="compare-title">
    <h2 id="compare-title">候補を比べる <small id="compare-count">おすすめ順・全{len(C)}件</small></h2>
    <details class="hint"><summary>並び順・金額・★の見方</summary><p class="muted">並びは宿の★が多い順、同じ★の中はリフト5本以下のゲレンデを後ろにして安い順。リフト5本以下は滑れる範囲が狭いので赤で示しています。金額は1人あたり（4名1室×4人＋2名1室×2人の平均）で、往復新幹線・宿2食・リフト2日・駅からの交通を含み、レンタルは別。※は2日目のリフト代が未確認。★★★＝天然温泉の大浴場・楽天トラベル3.5以上・100件以上、★★＝3.0以上・15件以上、★＝それ以外（悪いという意味ではなく、確かめられた特長が少ないという意味）。</p></details>
    <div class="sorts" role="group" aria-label="棒グラフの並べ替え"><span>並べ替え</span><button type="button" class="sortbtn" data-sort="rank" aria-pressed="true">総合</button><button type="button" class="sortbtn" data-sort="price" aria-pressed="false">金額</button><button type="button" class="sortbtn" data-sort="lifts" aria-pressed="false">リフト数</button><button type="button" class="sortbtn" data-sort="star" aria-pressed="false">ホテルの★</button></div>
    <p class="muted sort-note" id="sort-note">総合＝★の多い順→リフト5本以下を後ろ→安い順</p>
    {cond_intro()[1]}
    <div class="bars" id="bars" aria-label="1人あたりの費用の比較">{bars}</div>
    <div class="cards">{cards}</div>
  </section>
  <section id="schedule" aria-labelledby="schedule-title"><h2 id="schedule-title">日程</h2>
    <div class="viewing-bar">表示中：<b data-plan-name>{E(title(first))}</b></div>{sch}</section>
  <section id="cancel" aria-labelledby="cancel-title"><h2 id="cancel-title">キャンセル料</h2>
    <div class="viewing-bar">表示中：<b data-plan-name>{E(title(first))}</b></div>{can}</section>
  <section id="notes" aria-labelledby="notes-title"><h2 id="notes-title">注意</h2><div class="notes">{notes}</div></section>
  <section id="more" aria-labelledby="more-title"><h2 id="more-title">詳細</h2>
    <div class="more">
      {others()}
      {extra_cond()}
      <details><summary>除外した候補と理由</summary><ul>{excl}</ul></details>
      <details><summary>出典URL</summary><ul>{srcs}</ul></details>
    </div>
    <p class="muted">{E(REC["volume"])}</p>
  </section>
  <footer>料金・空きは 2026/12/12 時点。予約前に各サイトで確認してください。</footer>
</div>
{SCRIPT}
<script>
{{
  const box = document.getElementById("bars"), note = document.getElementById("sort-note");
  const num = (b, k) => Number(b.dataset[k]) || 0;
  const rules = {{
    rank: [(a, b) => num(a, "rank") - num(b, "rank"), "総合＝★の多い順→リフト5本以下を後ろ→安い順"],
    price: [(a, b) => num(a, "value") - num(b, "value") || num(a, "rank") - num(b, "rank"), "1人あたりの金額が安い順"],
    lifts: [(a, b) => num(b, "lifts") - num(a, "lifts") || num(a, "value") - num(b, "value"), "リフトが多い順（同じ本数なら安い順）"],
    star: [(a, b) => num(b, "star") - num(a, "star") || num(a, "value") - num(b, "value"), "ホテルの★が多い順（同じ★なら安い順）"]
  }};
  const op = document.getElementById("only-pass"), sec = document.getElementById("compare");
  op.addEventListener("click", () => {{ const on = op.getAttribute("aria-pressed") !== "true"; op.setAttribute("aria-pressed", String(on)); sec.classList.toggle("only-pass", on); }});
  document.querySelectorAll(".sortbtn[data-sort]").forEach(btn => btn.addEventListener("click", () => {{
    const [cmp, text] = rules[btn.dataset.sort];
    [...box.querySelectorAll(".bar")].sort(cmp).forEach(b => box.appendChild(b));
    document.querySelectorAll(".sortbtn[data-sort]").forEach(x => x.setAttribute("aria-pressed", String(x === btn)));
    note.textContent = text;
  }}));
}}
</script>'''
    open(os.path.join(S, "index.html"), "w", encoding="utf-8").write("<!DOCTYPE html>\n<html lang=\"ja\">\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<meta name=\"claude:search\" content=\"新幹線で行く1泊2日のスノーボード旅行ツアーの比較ページ。6人分の1人あたり総額を横棒と候補カードで比べ、エリア（新潟・長野・福島・群馬）で絞り込める。各候補カードに条件（綺麗・バストイレ・朝夕バイキング・新幹線駅からバス・予算）の○×があり、条件に全部合うものだけに絞れる。パソコンでは候補カードが2〜3列に並ぶ。費用の棒は総合・金額・リフト数・ホテルの★で並べ替えられる。各候補に宿とゲレンデの写真、料金の内訳、口コミ、日程、キャンセル料、予約先のリンクがある。スキーツアー比較・旅行プラン表。\">\n" + body + "\n</html>\n")
    print("ok", len(C), "cards")

if __name__ == "__main__":
    build()
