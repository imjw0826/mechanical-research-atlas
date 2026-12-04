#!/usr/bin/env python3
"""Collect this week's most-discussed papers for the weekly forfuturescientist pick.

A paper qualifies by attention *during the week*, not by its publication date:
an older paper that Hacker News or Hugging Face talked about this week is a candidate.

Usage: forfuturescientist_weekly.py [--week 2026-W49] [--top 40] [--out data/forfuturescientist/weekly]

The week defaults to the last complete ISO week in KST (run on Monday morning → the
Monday–Sunday that just ended). Output: <out>/<week>-candidates.json, ranked by weekly heat.
Writing Korean explainers is a separate, human/agent step (see data/forfuturescientist/WEEKLY.md).
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forfuturescientist_feed as feed  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
PAPER_FEEDS = [f for f in feed.FEEDS if f[2] == "paper"]


def week_bounds(label=None, now=None):
    """Return (label, start_utc, end_utc) for an ISO week measured in KST."""
    if label:
        year, wk = label.split("-W")
        start = dt.datetime.fromisocalendar(int(year), int(wk), 1).replace(tzinfo=KST)
    else:
        today = (now or dt.datetime.now(KST)).astimezone(KST).date()
        monday = today - dt.timedelta(days=today.weekday())
        start = dt.datetime.combine(monday - dt.timedelta(days=7), dt.time(), KST)
    iso = start.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}", start.astimezone(dt.timezone.utc), (start + dt.timedelta(days=7)).astimezone(dt.timezone.utc)


def signal(source, value, detail, url=None):
    return {"source": source, "value": value, "detail": detail, "url": url}


def hn_week(start, end):
    """Every HN story in the window that links straight to a paper, whatever the paper's date."""
    out = []
    for page in range(10):
        raw = feed.fetch("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {"tags": "story", "hitsPerPage": 1000, "page": page,
             "numericFilters": f"created_at_i>{int(start.timestamp())},created_at_i<{int(end.timestamp())},points>15"}))
        if not raw:
            break
        hits = json.loads(raw).get("hits", [])
        for h in hits:
            url = h.get("url") or ""
            rec = feed.item(h.get("title") or "", url, "Hacker News", "paper", 0, None)
            if not feed.is_paper(rec):
                continue
            pts, com = h.get("points") or 0, h.get("num_comments") or 0
            out.append((feed.paper_key(url), url, h.get("title") or "", 8 * math.log2(1 + pts) + 2 * math.log2(1 + com),
                        signal("Hacker News", pts, f"{pts} points · {com} comments",
                               f"https://news.ycombinator.com/item?id={h['objectID']}")))
        if len(hits) < 1000:
            break
    return out


def hf_week(label):
    raw = feed.fetch(f"https://huggingface.co/api/daily_papers?week={label}&limit=100")
    out = []
    for p in json.loads(raw) if raw else []:
        paper = p.get("paper") or {}
        if not paper.get("id"):
            continue
        up = paper.get("upvotes") or 0
        url = f"https://arxiv.org/abs/{paper['id']}"
        out.append((feed.paper_key(url), url, paper.get("title", ""), 12 + 7 * math.log2(1 + up),
                    signal("HF Papers", up, f"추천 {up}", f"https://huggingface.co/papers/{paper['id']}"),
                    {"published": paper.get("publishedAt"), "abstract": feed.clean(paper.get("summary", "")),
                     "authors": ", ".join(a.get("name", "") for a in paper.get("authors", [])[:3])}))
    return out


def journals(start, end):
    """Journal papers published since the week began get their source weight as baseline attention."""
    out = []
    with ThreadPoolExecutor(8) as pool:
        for f, items in zip(PAPER_FEEDS, pool.map(feed.rss, PAPER_FEEDS)):
            for r in items:
                when = feed.parse_date(r.get("time"))
                # RSS keeps only the latest items, so accept anything from the week start to now.
                if when and start <= when and feed.is_paper(r):
                    out.append((feed.paper_key(r["url"]), r["url"], r["title"], f[3],
                                signal(f[0], f[3], f"{f[0]} 게재"),
                                {"published": r.get("time"), "abstract": r.get("abstract") or r.get("blurb", ""),
                                 "venue": f[0], "kind": "paper"}))
    return out


def arxiv_meta(ids):
    """Fill title/abstract/first-submission date for arXiv candidates (one batched call per 50)."""
    meta, ns = {}, {"a": "http://www.w3.org/2005/Atom"}
    for i in range(0, len(ids), 50):
        raw = feed.fetch("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {"id_list": ",".join(ids[i:i + 50]), "max_results": 50}))
        time.sleep(3)
        if not raw:
            continue
        for e in ET.fromstring(raw).findall("a:entry", ns):
            aid = e.findtext("a:id", "", ns).rsplit("/", 1)[-1].split("v")[0]
            authors = [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)]
            meta["arxiv:" + aid] = {"title": feed.clean(e.findtext("a:title", "", ns)),
                                    "published": e.findtext("a:published", "", ns),
                                    "abstract": feed.clean(e.findtext("a:summary", "", ns)),
                                    "authors": ", ".join(authors[:3]) + (" 외" if len(authors) > 3 else "")}
    return meta


def collect(label, start, end, top):
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(hn_week, start, end), pool.submit(hf_week, label), pool.submit(journals, start, end)]
        rows = [r for j in jobs for r in j.result()]
    explained = {feed.paper_key(e["url"]): e.get("week") for e in
                 json.load(open(os.path.join(feed.ROOT, "data", "forfuturescientist", "explainers.json")))["papers"]}
    merged = {}
    for key, url, title, heat, sig, *extra in rows:
        c = merged.setdefault(key, {"key": key, "url": url, "title": feed.clean(title), "heat": 0.0, "signals": [],
                                    "kind": "preprint" if key.startswith("arxiv:") else "paper",
                                    "venue": "arXiv" if key.startswith("arxiv:") else feed.domain(url)})
        c["heat"] += heat
        c["signals"].append(sig)
        for k, v in (extra[0] if extra else {}).items():
            if v and not c.get(k):
                c[k] = v
    ranked = sorted(merged.values(), key=lambda c: -c["heat"])[: top * 2]
    meta = arxiv_meta([c["key"][6:] for c in ranked if c["key"].startswith("arxiv:")])
    for c in ranked:
        c.update({k: v for k, v in meta.get(c["key"], {}).items() if v})
        c["heat"] = round(c["heat"], 1)
        c["already_explained"] = c["key"] in explained
        when = feed.parse_date(c.get("published"))
        c["published_before_week"] = bool(when and when < start)
    return ranked[:top]


def main():
    arg = lambda name, default=None: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default  # noqa: E731
    label, start, end = week_bounds(arg("--week"))
    top = int(arg("--top", 40))
    out_dir = arg("--out", os.path.join(feed.ROOT, "data", "forfuturescientist", "weekly"))
    candidates = collect(label, start, end, top)
    doc = {"week": label, "from": start.astimezone(KST).date().isoformat(),
           "to": (end - dt.timedelta(seconds=1)).astimezone(KST).date().isoformat(),
           "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "scoring": "HF 12+7·log2(1+추천) + HN 8·log2(1+points)+2·log2(1+댓글) + 이번 주 게재 학술지 가중치; 시간 감쇠 없음",
           "count": len(candidates), "candidates": candidates}
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{label}-candidates.json")
    with open(path, "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    feed.log(f"{label} ({doc['from']}–{doc['to']}): {len(candidates)} candidates → {path}")
    for c in candidates[:15]:
        feed.log(f"  {c['heat']:6.1f}  {'✓' if c['already_explained'] else ' '} {c['title'][:80]}  [{', '.join(s['source'] for s in c['signals'])}]")


if __name__ == "__main__":
    main()
