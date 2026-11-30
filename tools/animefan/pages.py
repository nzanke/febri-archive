"""animefan.com（1999〜2000年ごろ）の保存ページから、タイトル・見出し・日付と、目次ページのリンク一覧を抜き出す（GitHub Actions で実行）
画像と、ドメインが移った後（2001年以降）だけの保存は飛ばす。番号付きのページ（?id= など）は別のページとして扱う。結果は tools/animefan/animefan_pages.json"""
import json, re, time, urllib.request, html as H
from concurrent.futures import ThreadPoolExecutor

OUT = "tools/animefan/animefan_pages.json"
SKIP = re.compile(r"\.(jpg|png|gif|swf|css|js)$|\.cfm$|\.php$", re.I)

def path(u): return re.sub(r"^https?://[^/]+", "", u).split("#")[0]  # ?id= も含めて区別する

def fetch(ts, url, tries=2):
    for i in range(tries):
        try:
            req = urllib.request.Request(f"https://web.archive.org/web/{ts}id_/{url}", headers={"User-Agent": "archive-index-builder"})
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read()
            for enc in ("utf-8", "cp932", "euc-jp"):
                try: return raw.decode(enc)
                except UnicodeDecodeError: pass
            return raw.decode("utf-8", "replace")
        except Exception as e:
            time.sleep(4 * (i + 1))
    return None

def text(s): return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def parse(doc, base):
    t = re.search(r"<title>(.*?)</title>", doc, re.S | re.I)
    hs = [text(m) for m in re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>", doc, re.S | re.I)][:4]
    m = re.search(r"(20[01]\d)\s*[./年-]\s*(\d{1,2})\s*[./月-]\s*(\d{1,2})", text(doc))
    links = []
    for href, body in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', doc, re.S | re.I):
        href = re.sub(r"^https?://web\.archive\.org/web/\d+(?:id_)?/", "", href)
        tx = text(body)
        if tx and not href.startswith(("mailto", "javascript", "#")) and len(tx) >= 4:
            links.append([href, tx[:120]])
    return {"title": text(t.group(1)) if t else "", "h": hs,
            "date": f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else "",
            "head": text(doc)[:300], "links": links[:200] if base.endswith(("index.html", "/")) else []}

cdx = [e for e in json.load(open("tools/animefan/animefan_cdx.json")) if e["first"] < "2001"]
seen, todo = set(), []
for e in cdx:
    p = path(e["url"]).lower()
    if "html" not in e["mime"] or SKIP.search(p.split("?")[0]) or p in seen:
        continue
    seen.add(p); todo.append(e)
print("todo", len(todo), flush=True)
try:
    res = {r["path"]: r for r in json.load(open(OUT))}
except FileNotFoundError:
    res = {}
todo = [e for e in todo if path(e["url"]).lower() not in res]

def work(e):
    doc = fetch(e["first"], e["url"]) or fetch(e["last"], e["url"])  # ドメインが移る前の保存を優先
    r = {"path": path(e["url"]).lower(), "url": e["url"], "first": e["first"], "last": e["last"]}
    if doc: r.update(parse(doc, r["path"]))
    return r

def save():
    json.dump(sorted(res.values(), key=lambda r: r["path"]), open(OUT, "w"), ensure_ascii=False, indent=0)
with ThreadPoolExecutor(4) as ex:
    for i, r in enumerate(ex.map(work, todo), 1):
        res[r["path"]] = r
        print(f"[{i}/{len(todo)}] {r['path']} {r.get('title','')[:40]}", flush=True)
        if i % 25 == 0: save()
save()
print("total", len(res))
