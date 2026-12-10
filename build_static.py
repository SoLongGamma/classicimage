"""Build a static copy of the reader (for GitHub Pages) into ./site."""
import json, os, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, OUT, BOOK = os.path.join(ROOT, "static"), os.path.join(ROOT, "site"), 1399

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(SRC, OUT)
b = json.load(open(os.path.join(ROOT, "cache", f"{BOOK}.json")))
api = os.path.join(OUT, "api", "book", str(BOOK))
os.makedirs(api)
json.dump({"id": BOOK, "title": b.get("title"), "author": b.get("author"),
           "chapters": [c["label"] for c in b["chapters"]]}, open(api + ".json", "w"))
draws = os.listdir(os.path.join(SRC, "img", "draw"))
for n, c in enumerate(b["chapters"]):
    art = {s: f"img/{BOOK}-{n}-{s}.jpg" for s in ("etching", "manga")
           if os.path.exists(os.path.join(SRC, "img", f"{BOOK}-{n}-{s}.jpg"))}
    d = {int(f.split("-")[2][:-4]): f"img/draw/{f}" for f in draws if f.startswith(f"{BOOK}-{n}-")}
    json.dump({"label": c["label"], "paras": c["paras"], "art": art, "draws": d,
               "total": len(b["chapters"])}, open(os.path.join(api, f"{n}.json"), "w"))
p = os.path.join(OUT, "index.html")
s = open(p).read()
s = (s.replace('"/manifest.json', '"manifest.json').replace('"/icon-192.png', '"icon-192.png')
     .replace("`/api/book/${BOOK}/${n}`", "`api/book/${BOOK}/${n}.json`")
     .replace("`/api/book/${BOOK}`", "`api/book/${BOOK}.json`")
     .replace("`/img/${BOOK}-", "`img/${BOOK}-")
     .replace("const r=await fetch(`/api/draw/${BOOK}/${n}/${p.dataset.p}`,{method:'POST'}),j=await r.json();",
              "throw new Error('Live drawing is available in the full app.');"))
open(p, "w").write(s)
m = os.path.join(OUT, "manifest.json")
open(m, "w").write(open(m).read().replace('"/', '"'))
open(os.path.join(OUT, ".nojekyll"), "w").close()
print("built", OUT)
