#!/usr/bin/env python3
"""Check every candidate quote word for word against its cited source (needs internet).

    python scripts/verify_pool_sources.py [--cache DIR]

Resolves ("aps", date, keyword) sources through the American Presidency Project date search,
downloads each page once (cached), and checks the quote against the page text after normalising
case, punctuation, dashes and quote marks. Writes research/verification.json (url + status + nearest text).
"""
from __future__ import annotations

import difflib
import hashlib
import html
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from presidential_candidates import E  # noqa: E402

CACHE = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else ROOT.parent / "pres-pool-research" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
APP = "https://www.presidency.ucsb.edu"


def fetch(url: str) -> str:
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".html")
    if not f.exists() or f.stat().st_size < 500:
        subprocess.run(["curl", "-sL", "-m", "40", "-A", "Mozilla/5.0", "-o", str(f), url], check=False)
    return f.read_text(errors="ignore") if f.exists() else ""


def norm(s: str) -> str:
    s = html.unescape(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = re.sub(r"['\u2019]", "", s)           # can't == cant on both sides
    s = s.replace("usama", "osama").replace("qaida", "qaeda").replace("ash heap", "ashheap").replace("wind swept", "windswept")   # the archive's transliterations
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def text_of(page: str) -> str:
    page = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page)
    return norm(re.sub(r"<[^>]+>", " ", page))


def resolve(src) -> str | None:
    if src[0] == "url":
        return src[1]
    _, date, kw = src
    mm, dd, yy = date.split("-")
    hits = []
    for pg in range(0, 8):
        q = f"{APP}/advanced-search?field-keywords=&from%5Bdate%5D={date}&to%5Bdate%5D={date}&items_per_page=50&page={pg}"
        new = re.findall(r'href="(/documents/[^"]+)"[^>]*>([^<]+)<', fetch(q))
        new = [h for h in new if h not in hits]
        if not new:
            break
        hits += new
    toks = set(kw.lower().split()) - {"of", "the", "a", "an", "to", "on", "in", "and"}
    bad = {"response", "balls", "exchange", "digest", "statement", "press", "letter", "nomination", "memorandum", "reply"} - toks
    for href, title in hits:
        slug = set(href.split("/")[-1].split("-"))
        if toks <= slug and not (bad & slug):
            return APP + href
    return None


def main() -> None:
    out, ok = {}, 0
    for e in E:
        url = resolve(e["source"])
        res = {"url": url, "status": "no-source"}
        if url:
            doc = text_of(fetch(url))
            q = norm(e["text"])
            if q in doc:
                res["status"] = "verified"; ok += 1
            else:
                res["status"] = "MISMATCH" if len(doc) > 2000 else "empty-page"
                # nearest window of the document, to help fix the wording
                words, qw = doc.split(), q.split()
                best, bi = 0, 0
                step = 5
                for i in range(0, max(1, len(words) - len(qw)), step):
                    r = difflib.SequenceMatcher(None, " ".join(words[i:i + len(qw) + 5]), q).quick_ratio()
                    if r > best: best, bi = r, i
                res["nearest"] = " ".join(words[max(0, bi - 3):bi + len(qw) + 8]); res["ratio"] = round(best, 2)
        out[e["id"]] = res
        print(f"{res['status']:11} {e['id']:28} {res.get('url') or ''}")
    d = ROOT.parent / "pres-pool-research"; d.mkdir(exist_ok=True)
    (d / "verification.json").write_text(json.dumps(out, indent=1))
    print(f"\n{ok}/{len(E)} verified")


if __name__ == "__main__":
    main()
