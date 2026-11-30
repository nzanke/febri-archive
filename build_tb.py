#!/usr/bin/env python3
"""
TORNADO BASE（dot-anime.com/tb/、バンダイビジュアルのウェブマガジン、2006〜2008年。閉鎖済み）から、
インタビューとコラムを選んで tb.js を作る。
元データは tools/dotanime/dotanime_pages.json（GitHub Actions で保存ページから集めたもの。tools/dotanime/ の cdx.py → pages.py）。

- インタビューは記事検索と連載一覧に、コラムは連載一覧にだけ出す（連載まんが・作品の宣伝ページ・お知らせは載せない）
- 前編・後編や「お知らせ」と「解説」に分かれたページは1本の記事にまとめる
- ページに正しい日付がない記事は、インターネットアーカイブに最初に保存された月を「頃」として出す
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "tools" / "dotanime" / "dotanime_pages.json"
OUT = HERE / "tb.js"
SITE = "TORNADO BASE"
LAST = "2008-08-01"  # 更新終了（2008年8月）

pages = {r["path"]: r for r in json.loads(SRC.read_text(encoding="utf-8"))}


def h(path, i=0):
    hs = [x for x in pages.get(path, {}).get("h", []) if x]
    return hs[i] if len(hs) > i else ""


def page_title(path):
    t = pages.get(path, {}).get("title", "")
    return re.sub(r"^TORNADO BASE\s*/\s*", "", t).strip()


YOMI = re.compile(r"（[ぁ-ゖ・ー\s]+）")  # 人名の後ろの読み仮名


def person(x):  # 「高橋正典（たかはし・まさのり）」→「高橋正典」。読み仮名の付かない見出しは人名でないとみなす
    return YOMI.sub("", x).strip() if YOMI.search(x) else ""


def zen(n):  # 全角数字を半角に
    return int(str(n).translate(str.maketrans("０１２３４５６７８９", "0123456789")))


def art(path, title, kind, series=None, num=None):
    r = pages[path]
    d = r.get("date", "")
    est = False
    if not re.fullmatch(r"200[6-8]-(0[1-9]|1[0-2])-\d\d", d or ""):
        d, est = min(f"{r['first'][:4]}-{r['first'][4:6]}-01", LAST), True  # 更新終了より後にはしない
    x = {"t": re.sub(r"\s+", " ", title).strip(), "d": d, "c": SITE, "u": r["url"],
         "a": f"https://web.archive.org/web/{r['last']}/{r['url']}"}
    if est:
        x["e"] = 1
    return {"x": x, "kind": kind, "series": series, "num": num}


arts = []
P = "/tb/"

# ---- インタビュー ----
for p in sorted(pages):
    m = re.fullmatch(r"/tb/interview/(\d{4}_\w+)/", p)
    if m:
        arts.append(art(p, page_title(p).replace("特集・", "特集インタビュー "), "interview", "特集インタビュー"))
    m = re.fullmatch(r"/tb/tb_sydmead/cr-talk(\d+)_1\.html", p)
    if m and h(p):
        arts.append(art(p, f"SYD MEAD creator's talk {h(p)}", "interview", "SYD MEAD creator's talk", int(m.group(1))))
    m = re.fullmatch(r"/tb/tb_event/report_(\d+)-1\.html", p)
    if m:
        sub = next((x for x in pages[p].get("h", []) if x and x not in ("オープニング", "【イベントログ】", "関連サイト", "DVD情報")), "")
        arts.append(art(p, f"Event Report {m.group(1)} {sub}", "interview", "Event Report", int(m.group(1))))
    m = re.fullmatch(r"/tb/adm/(\d+)/", p)
    if m:
        arts.append(art(p, f"ARTISAN de la MUSIQUE 音楽職人 {YOMI.sub('', h(p))}", "interview", "ARTISAN de la MUSIQUE 音楽職人", int(m.group(1))))
if "/tb/tb_sydmead/news_bl_oshii01.html" in pages:
    arts.append(art("/tb/tb_sydmead/news_bl_oshii01.html", "押井守、『ブレードランナー』を語る！", "interview", "SYD MEAD creator's talk", 99))
if "/tb/animec_sp/" in pages:
    names = "・".join(x for x in map(person, pages["/tb/animec_sp/"].get("h", [])) if x)
    arts.append(art("/tb/animec_sp/", f"アニメックの頃… SPECIAL鼎談 {names}".strip(), "interview", "アニメックの頃…", 99))
if "/tb/tb_emodama_sp/index.html" in pages:
    names = "・".join(x for x in map(person, pages["/tb/tb_emodama_sp/index.html"].get("h", [])) if x)
    arts.append(art("/tb/tb_emodama_sp/index.html", f"エモーション魂 外伝 {names}".strip(), "interview", "エモーション魂", 99))

# ---- コラム ----
for p in sorted(pages):
    m = re.fullmatch(r"/tb/tb_essay/essay_(\d+)_(\d+)\.html", p)
    if m and h(p):
        n = int(m.group(2))
        name = page_title(p) or "エッセイ"  # 書き手ごとの連載名（例：数土直志のアニメビジネス漂流記）
        arts.append(art(p, f"{name} {h(p)}", "column", name, n if n else 999))
    m = re.fullmatch(r"/tb/tb_emodama/(\d+)\.html", p)
    if m:
        arts.append(art(p, f"エモーション魂 {h(p)}", "column", "エモーション魂", int(m.group(1))))
    m = re.fullmatch(r"/tb/askmt/(\d+)_01\.html", p)
    if m and h(p):
        q = h(p, 1)
        arts.append(art(p, f"もりたけしに訊け！ {YOMI.sub('', h(p))}" + (f" {q}" if q else ""), "column", "もりたけしに訊け！", int(m.group(1))))
    m = re.fullmatch(r"/tb/ani-mode/(\d+)/01_1\.html", p)
    if m:
        names = [person(x) for k in ("01_1", "01_2") for x in pages.get(f"/tb/ani-mode/{m.group(1)}/{k}.html", {}).get("h", [])]
        who = "・".join(x for x in names if x)
        arts.append(art(p, f"ani-mode アニメとアパレルの現在 第{int(m.group(1))}回 {who}", "column", "ani-mode アニメとアパレルの現在", int(m.group(1))))
    m = re.fullmatch(r"/tb/narita_works/(\d+)\.html", p)
    if m:
        n = int(m.group(1))
        c = f"/tb/narita_works/{m.group(1)}c.html"
        sub = h(c) if c in pages else (h(p, 1) if h(p, 1) not in ("", "お知らせ") else f"第{n}回")
        arts.append(art(c if c in pages else p, f"成田亨と特撮美術 {sub}", "column", "成田亨と特撮美術", n))
if "/tb/askmt/index.html" in pages:
    arts.append(art("/tb/askmt/index.html", f"もりたけしに訊け！ {YOMI.sub('', h('/tb/askmt/index.html'))} {h('/tb/askmt/index.html', 1)}", "column", "もりたけしに訊け！", 998))
if "/tb/narita_works/index.html" in pages:
    arts.append(art("/tb/narita_works/index.html", "成田亨と特撮美術 プロローグ", "column", "成田亨と特撮美術", 0))
# アニメックの頃…：第N回ごとに1本（題名は、その回の最初のページの「第N回 「…」」）
chap = {}
for p in sorted(pages):
    m = re.fullmatch(r"/tb/animec/(\d+)_(?:a_)?1\.html", p)
    if m:
        n = int(m.group(1))
        hit = next((x for x in [h(q) for q in pages if q.startswith(f"/tb/animec/{m.group(1)}_")] if re.match(rf"第\s*{n}\s*回|第{str(n).translate(str.maketrans('0123456789', '０１２３４５６７８９'))}回", x)), "")
        chap[n] = (p, hit or f"第{n}回")
for p, n in (("/tb/animec/dict01.html", 11), ("/tb/animec/dict02_1.html", 12)):
    if p in pages:
        chap[n] = (p, h(p))
for n, (p, t) in sorted(chap.items()):
    arts.append(art(p, f"アニメックの頃… {t}", "column", "アニメックの頃…", n))

# ---- 出力 ----
items = [a["x"] for a in arts if a["kind"] == "interview"]
items.sort(key=lambda x: (x["d"], x["t"]), reverse=True)
groups = {}
for a in arts:
    groups.setdefault(a["series"], []).append(a)
series = []
for name, xs in groups.items():
    xs.sort(key=lambda a: (a["num"] if a["num"] is not None else 0, a["x"]["d"]))
    series.append({"s": "tb-" + str(len(series)), "n": name, "site": SITE, "items": [a["x"] for a in xs]})
series.sort(key=lambda g: min(x["d"] for x in g["items"]))
dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
OUT.write_text("window.TB_DATA = " + dump(items) + ";\nwindow.TB_SERIES = " + dump(series) + ";\n", encoding="utf-8")
print(f"tb.js を書き出しました: 記事検索 {len(items)} 件、連載 {len(series)} 本（{OUT.stat().st_size / 1e3:.0f} KB）")
for g in series:
    print(f"  {g['n']}: {len(g['items'])} 本")
