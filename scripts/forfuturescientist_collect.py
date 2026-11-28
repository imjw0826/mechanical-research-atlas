#!/usr/bin/env python3
"""forfuturescientist: collect today's news candidates from open sources.

Usage: forfuturescientist_collect.py [YYYY-MM-DD] [--days N]

Writes data/forfuturescientist/candidates/<date>.json — a ranked pool of papers and signals
that the daily editor (Claude) reads before writing the issue. Nothing here
writes articles; it only gathers and scores evidence.

Sources (all keyless; an OPENALEX_API_KEY in .env is used when present):
  1. OpenAlex  — recent works per atlas area, ranked by venue tier from the atlas
  2. arXiv     — newest preprints in engineering-relevant categories
  3. RSS feeds — journal TOCs and science news listed in data/forfuturescientist/feeds.json
  4. Hacker News (Algolia) — engineering stories with community traction
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "forfuturescientist/1.0 (+https://github.com/imjw0826/mechanical-research-atlas)"}

# OpenAlex subfield ids / search terms per atlas area.
AREAS = {
    "robotics": {"subfields": [2207], "search": "robot"},
    "bio": {"subfields": [2204], "search": None},
    "manufacturing": {"subfields": [2209], "search": None},
    "fluids": {"subfields": [2202, 1507], "search": "flow"},
    "thermal": {"subfields": [2102], "search": None},
    "solids": {"subfields": [2211, 2206], "search": None},
    "dynamics": {"subfields": [2210, 3102], "search": "vibration OR control OR dynamics"},
    "materials": {"subfields": [2500, 2502, 2505], "search": None},
    "ai": {"subfields": [2210, 2206], "search": "machine learning OR neural network"},
}
ARXIV = {
    "robotics": ["cs.RO"],
    "dynamics": ["eess.SY"],
    "fluids": ["physics.flu-dyn"],
    "materials": ["cond-mat.mtrl-sci", "cond-mat.soft"],
    "ai": ["physics.comp-ph"],
    "bio": ["physics.bio-ph"],
    "thermal": ["physics.app-ph"],
}


def fetch(url, timeout=40):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - network sources are best effort
            if attempt == 3:
                print(f"  ! {url[:90]} → {e}", file=sys.stderr)
                return None
            time.sleep(2 ** attempt)


def api_key():
    try:
        with open(os.path.join(ROOT, ".env")) as f:
            for line in f:
                if line.startswith("OPENALEX_API_KEY="):
                    return line.split("=", 1)[1].strip()
    except FileNotFoundError:
        pass
    return None


def load_venues():
    """Atlas venue tiers: name(lower) → {tier, h}."""
    with open(os.path.join(ROOT, "site", "data.json")) as f:
        data = json.load(f)
    return {v["name"].lower(): {"tier": v.get("tier"), "h": v.get("h") or 0} for v in data["venues"]}


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def openalex(area, cfg, since, until, key, venues):
    sub = "|".join(str(s) for s in cfg["subfields"])
    flt = [f"from_publication_date:{since}", f"to_publication_date:{until}", "type:article|preprint", "has_doi:true",
           f"primary_topic.subfield.id:{sub}"]
    if cfg["search"]:
        flt.append(f"title_and_abstract.search:{cfg['search']}")
    params = {
        "filter": ",".join(flt),
        "sort": "cited_by_count:desc",
        "per_page": 50,
        "select": "id,doi,title,publication_date,cited_by_count,primary_location,authorships,primary_topic,abstract_inverted_index",
    }
    if key:
        params["api_key"] = key
    raw = fetch("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
    if not raw:
        return []
    out = []
    for w in json.loads(raw).get("results", []):
        src = ((w.get("primary_location") or {}).get("source") or {})
        venue = src.get("display_name") or ""
        vinfo = venues.get(venue.lower(), {})
        abstract = ""
        inv = w.get("abstract_inverted_index")
        if inv:
            pos = sorted((p, word) for word, ps in inv.items() for p in ps)
            abstract = " ".join(word for _, word in pos)[:900]
        insts = sorted({i.get("display_name") for a in w.get("authorships", []) for i in a.get("institutions", []) if i.get("display_name")})
        out.append({
            "source": "openalex",
            "area": area,
            "title": w.get("title"),
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:8]],
            "institutions": insts[:6],
            "venue": venue,
            "venue_tier": vinfo.get("tier"),
            "venue_h": vinfo.get("h", 0),
            "date": w.get("publication_date"),
            "doi": w.get("doi"),
            "url": w.get("doi") or w.get("id"),
            "openalex_id": w.get("id"),
            "cited_by": w.get("cited_by_count", 0),
            "topic": (w.get("primary_topic") or {}).get("display_name"),
            "abstract": abstract,
        })
    return out


def arxiv(area, cats, n=15):
    q = " OR ".join(f"cat:{c}" for c in cats)
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": q, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": n})
    raw = fetch(url)
    if not raw:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(raw).findall("a:entry", ns):
        out.append({
            "source": "arxiv",
            "area": area,
            "title": " ".join((e.findtext("a:title", "", ns)).split()),
            "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:8],
            "venue": "arXiv " + "/".join(cats),
            "venue_tier": None,
            "venue_h": 0,
            "date": (e.findtext("a:published", "", ns))[:10],
            "doi": None,
            "url": e.findtext("a:id", "", ns),
            "cited_by": 0,
            "abstract": " ".join((e.findtext("a:summary", "", ns)).split())[:900],
        })
    time.sleep(3)  # arXiv asks for ≥3 s between calls
    return out


def rss(feeds):
    out = []
    for f in feeds:
        raw = fetch(f["url"], timeout=25)
        if not raw:
            continue
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            continue
        items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry") \
            or root.findall(".//{http://purl.org/rss/1.0/}item")
        for it in items[: f.get("limit", 12)]:
            def t(tag):
                for cand in (tag, "{http://www.w3.org/2005/Atom}" + tag, "{http://purl.org/rss/1.0/}" + tag):
                    el = it.find(cand)
                    if el is not None:
                        return (el.text or el.get("href") or "").strip()
                return ""
            date = t("pubDate") or t("updated") or t("{http://purl.org/dc/elements/1.1/}date")
            out.append({
                "source": "rss",
                "feed": f["name"],
                "kind": f.get("kind", "journal"),
                "area": f.get("area"),
                "title": " ".join(t("title").split()),
                "url": t("link"),
                "date": date,
                "summary": re.sub(r"<[^>]+>", " ", t("description") or t("summary"))[:500].strip(),
            })
    return out


CROSSREF = {  # core journals whose RSS is blocked or thin (see docs/forfuturescientist/sources.md)
    "fluids": [("Journal of Fluid Mechanics", "0022-1120")],
    "manufacturing": [("ASME J. Mechanical Design", "1050-0472"), ("ASME J. Manufacturing Sci. Eng.", "1087-1357")],
    "solids": [("J. Mechanics and Physics of Solids", "0022-5096")],
}


def crossref(since, until):
    out = []
    for area, journals in CROSSREF.items():
        for name, issn in journals:
            url = f"https://api.crossref.org/journals/{issn}/works?" + urllib.parse.urlencode(
                {"filter": f"from-pub-date:{since},until-pub-date:{until}", "sort": "published", "order": "desc", "rows": 15})
            raw = fetch(url)
            if not raw:
                continue
            for w in json.loads(raw).get("message", {}).get("items", []):
                parts = (w.get("published") or w.get("issued") or {}).get("date-parts", [[None]])[0]
                out.append({
                    "source": "crossref", "area": area,
                    "title": " ".join((w.get("title") or [""])[0].split()),
                    "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in w.get("author", [])[:8]],
                    "venue": name, "venue_tier": "core", "venue_h": 0,
                    "date": "-".join(f"{x:02d}" if i else str(x) for i, x in enumerate(parts) if x) or None,
                    "doi": "https://doi.org/" + w["DOI"], "url": "https://doi.org/" + w["DOI"],
                    "cited_by": w.get("is-referenced-by-count", 0),
                    "abstract": re.sub(r"<[^>]+>", " ", w.get("abstract", ""))[:900].strip(),
                })
    return out


def hf_daily():
    raw = fetch("https://huggingface.co/api/daily_papers?limit=30")
    if not raw:
        return []
    return [{"title": p["paper"]["title"], "upvotes": p["paper"].get("upvotes", 0),
             "url": f"https://huggingface.co/papers/{p['paper']['id']}", "arxiv": p["paper"]["id"]}
            for p in json.loads(raw) if p.get("paper")]


def bluesky(terms=("soft robotics", "fluid dynamics", "metamaterial", "additive manufacturing", "humanoid robot")):
    out = []
    for term in terms:
        raw = fetch("https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode({"q": term, "limit": 10, "sort": "top"}))
        if not raw:
            continue
        for p in json.loads(raw).get("posts", []):
            rec = p.get("record", {})
            out.append({"query": term, "text": rec.get("text", "")[:280], "likes": p.get("likeCount", 0),
                        "author": p.get("author", {}).get("handle"), "date": rec.get("createdAt", "")[:10],
                        "url": f"https://bsky.app/profile/{p.get('author', {}).get('handle')}/post/{p.get('uri', '').rsplit('/', 1)[-1]}"})
    return out


def hackernews(since_ts):
    terms = ["robot", "materials science", "fluid dynamics", "battery", "mechanical engineering", "3D printing", "fusion"]
    out = []
    for term in terms:
        url = "https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {"query": term, "tags": "story", "numericFilters": f"created_at_i>{since_ts},points>40", "hitsPerPage": 10})
        raw = fetch(url)
        if not raw:
            continue
        for h in json.loads(raw).get("hits", []):
            out.append({"source": "hackernews", "query": term, "title": h.get("title"), "url": h.get("url"),
                        "points": h.get("points"), "comments": h.get("num_comments"),
                        "discussion": f"https://news.ycombinator.com/item?id={h.get('objectID')}"})
    return out


def score(c, today):
    s = {"core": 3.0, "major": 1.5}.get(c.get("venue_tier"), 0.0)
    s += min(c.get("venue_h", 0), 800) / 400
    s += min(c.get("cited_by", 0), 50) / 10
    try:
        age = (today - dt.date.fromisoformat(c["date"][:10])).days
        if age < 0:  # misdated future issue — not news yet
            return -1.0
        s += max(0, 30 - age) / 15
    except (TypeError, ValueError, KeyError):
        pass
    if c.get("abstract"):
        s += 0.5
    if c.get("source") == "openalex" and not c.get("venue_tier"):
        s -= 2.0  # venue outside the atlas' tracked set: keep, but rank below known venues
    return round(s, 2)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    today = dt.date.fromisoformat(args[0]) if args else dt.date.today()
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 30
    since = (today - dt.timedelta(days=days)).isoformat()
    key, venues = api_key(), load_venues()
    feeds_path = os.path.join(ROOT, "data", "forfuturescientist", "feeds.json")
    feeds = json.load(open(feeds_path)) if os.path.exists(feeds_path) else []

    papers = []
    for area, cfg in AREAS.items():
        print(f"OpenAlex {area}…", file=sys.stderr)
        papers += openalex(area, cfg, since, today.isoformat(), key, venues)
        time.sleep(0.3)
    for area, cats in ARXIV.items():
        print(f"arXiv {area}…", file=sys.stderr)
        papers += arxiv(area, cats)

    print("Crossref…", file=sys.stderr)
    papers += crossref(since, today.isoformat())

    seen, uniq = set(), []
    for p in papers:
        k = (p.get("doi") or "").lower() or norm_title(p["title"])
        if not p.get("title") or k in seen:
            continue
        seen.add(k)
        p["score"] = score(p, today)
        uniq.append(p)
    uniq.sort(key=lambda p: -p["score"])

    print("RSS…", file=sys.stderr)
    feed_items = rss(feeds)
    print("Hacker News…", file=sys.stderr)
    since_ts = int(dt.datetime.combine(today - dt.timedelta(days=7), dt.time()).timestamp())
    hn = hackernews(since_ts)
    print("Hugging Face / Bluesky…", file=sys.stderr)
    hf, bsky = hf_daily(), bluesky()

    by_area = {}
    for p in uniq:
        by_area.setdefault(p["area"], []).append(p)
    out = {
        "date": today.isoformat(),
        "window": {"since": since, "days": days},
        "counts": {"papers": len(uniq), "feed_items": len(feed_items), "hackernews": len(hn), "hf_daily": len(hf), "bluesky": len(bsky)},
        "top_by_area": {a: ps[:8] for a, ps in by_area.items()},
        "papers": uniq[:200],
        "feeds": feed_items,
        "hackernews": hn,
        "hf_daily": hf,
        "bluesky": bsky,
    }
    path = os.path.join(ROOT, "data", "forfuturescientist", "candidates", f"{today.isoformat()}.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"wrote {path}: {out['counts']}", file=sys.stderr)


if __name__ == "__main__":
    main()
