import json, os, re, urllib.request, urllib.parse, html
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
CACHE = os.path.join(ROOT, "cache")
UA = {"User-Agent": "ClassicImage-prototype/0.1"}

POPULAR = [
    (1399, "Anna Karenina", "Leo Tolstoy"),
    (1342, "Pride and Prejudice", "Jane Austen"),
    (84, "Frankenstein", "Mary Shelley"),
    (345, "Dracula", "Bram Stoker"),
    (2701, "Moby-Dick", "Herman Melville"),
    (1661, "The Adventures of Sherlock Holmes", "Arthur Conan Doyle"),
    (11, "Alice's Adventures in Wonderland", "Lewis Carroll"),
    (64317, "The Great Gatsby", "F. Scott Fitzgerald"),
    (1260, "Jane Eyre", "Charlotte Brontë"),
    (2554, "Crime and Punishment", "Fyodor Dostoyevsky"),
]

HEADING = re.compile(
    r"^\s*((CHAPTER|Chapter|LETTER|Letter|STAVE|Stave)\s+([0-9]+|[IVXLCDM]+|[A-Z][a-z]+(-[a-z]+)?)\b.*"
    r"|[IVXLC]+\.?\s*|[IVXLC]+\.\s+[A-Z][A-Z' ,.-]+)\s*$")
PART = re.compile(r"^\s*(PART|Part|BOOK|Book|VOLUME|Volume)\s+([0-9]+|[A-Za-z]+)\b.*$")


EPILOGUE = re.compile(r"^\s*(EPILOGUE|Epilogue)\.?\s*$")
STORY = re.compile(r"^\s*[IVXLC]+\.\s+[A-Z][A-Z' ,.-]+\s*$")


def fetch(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def load_book(book_id):
    path = os.path.join(CACHE, f"{book_id}.json")
    if os.path.exists(path):
        return json.load(open(path))
    raw = fetch(f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt").replace("\r\n", "\n")
    meta = lambda k: (re.search(rf"^{k}:\s*(.+)$", raw, re.M) or [None, ""])[1].strip()
    title, author = meta("Title"), re.sub(r"^(graf|Count)\s+", "", meta("Author"))
    s = re.search(r"\*\*\* ?START OF.*?\*\*\*", raw)
    e = re.search(r"\*\*\* ?END OF", raw)
    body = raw[s.end() if s else 0: e.start() if e else len(raw)]
    book = {"id": book_id, "title": title, "author": author, "chapters": split_chapters(body)}
    json.dump(book, open(path, "w"))
    return book


def paragraphs(text):
    out = []
    for p in re.split(r"\n\s*\n", text):
        p = re.sub(r"\s*\n\s*", " ", p).strip()
        if p and not re.fullmatch(r"[*\s.]+", p):
            out.append(p.replace("_", ""))
    return out


def nice(text):
    out = []
    for w in text.strip(" []").split():
        if re.fullmatch(r"[IVXLCDM]+[.,]?", w, re.I) and w.upper() != "I'":
            out.append(w.upper())
        elif w.isupper():
            out.append(w[0] + w[1:].lower())
        else:
            out.append(w)
    return " ".join(out)


def key(prt, head):
    m = re.match(r"^\s*(?:([A-Za-z]+)\s+)?([0-9]+|[IVXLCDM]+)\b", head, re.I)
    if not m:
        return (prt, head)
    return (prt.lower(), (m.group(1) or "chapter").lower(), m.group(2).upper())


def split_chapters(body):
    lines = body.split("\n")
    marks, part, part_at = [], "", 0
    for i, ln in enumerate(lines):
        t = ln.strip()
        if (PART.match(ln) or EPILOGUE.match(ln)) and len(t) < 40:
            part, part_at = nice(t), i
        elif HEADING.match(ln) and len(t) < 80:
            if STORY.match(ln):
                part, part_at = nice(t), 10**9
            elif key("", t)[2:] in [("1",), ("I",)] and i - part_at > 200:
                part = ""
            marks.append((i, t, part))
    secs = []
    for k, (i, head, prt) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        paras = paragraphs("\n".join(lines[i + 1:end]))
        secs.append((head, prt, paras, sum(len(p) for p in paras) < 400))
    keys = [key("", h) for h, p, _, _ in secs]
    chapters = []
    for k, (head, prt, paras, short) in enumerate(secs):
        if short:
            continue
        if k >= 2 and secs[k - 1][3] and secs[k - 2][3] and keys[k] in keys[k + 1:]:
            continue
        h = nice(head)
        if re.fullmatch(r"[IVXLC]+\.?", h):
            h = "Chapter " + h.rstrip(".")
        label = h if h == prt else (f"{prt} · {h}" if prt else h)
        chapters.append({"label": label, "paras": paras})
    if len(chapters) < 2:
        paras, chapters, chunk = paragraphs(body), [], []
        for p in paras:
            chunk.append(p)
            if sum(len(x) for x in chunk) > 12000:
                chapters.append({"label": f"Section {len(chapters)+1}", "paras": chunk}); chunk = []
        if chunk:
            chapters.append({"label": f"Section {len(chapters)+1}", "paras": chunk})
    return chapters


def search(q):
    x = fetch("https://www.gutenberg.org/ebooks/search.opds/?query=" + urllib.parse.quote_plus(q))
    res = []
    for ent in re.findall(r"<entry>(.*?)</entry>", x, re.S):
        m = re.search(r"/ebooks/(\d+)\.opds</id>", ent)
        if not m:
            continue
        t = re.search(r"<title>(.*?)</title>", ent, re.S)
        c = re.search(r"<content[^>]*>(.*?)</content>", ent, re.S)
        res.append({"id": int(m.group(1)), "title": html.unescape(t.group(1)) if t else "",
                    "author": html.unescape(c.group(1)) if c else ""})
    return res


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=STATIC, **k)

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == "/api/popular":
                return self.send_json([{"id": i, "title": t, "author": a} for i, t, a in POPULAR])
            if u.path == "/api/search":
                return self.send_json(search(q.get("q", [""])[0]))
            m = re.fullmatch(r"/api/book/(\d+)", u.path)
            if m:
                b = load_book(int(m.group(1)))
                return self.send_json({"id": b["id"], "title": b["title"], "author": b["author"],
                                       "chapters": [c["label"] for c in b["chapters"]]})
            m = re.fullmatch(r"/api/book/(\d+)/(\d+)", u.path)
            if m:
                bid, n = int(m.group(1)), int(m.group(2))
                b = load_book(bid)
                c = b["chapters"][n]
                art = {s: f"/img/{bid}-{n}-{s}.jpg" for s in ("etching", "line", "manga")
                       if os.path.exists(os.path.join(STATIC, "img", f"{bid}-{n}-{s}.jpg"))}
                return self.send_json({"label": c["label"], "paras": c["paras"], "art": art,
                                       "total": len(b["chapters"])})
        except Exception as ex:
            return self.send_json({"error": str(ex)}, 500)
        return super().do_GET()


if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    port = int(os.environ.get("PORT", 8080))
    print(f"ClassicImage on :{port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
