#!/usr/bin/env python3
"""Build a recent-paper feed with verified Korean paper explainers.

Usage: forfuturescientist_feed.py [--hours 72] [--out site/forfuturescientist/feed]

Gathers science & engineering stories from keyless open sources, merges
duplicates, ranks them with an HN-like gravity formula and writes
<out>/latest.json (plus a dated copy). Runs locally or in the Pages workflow.

Sources:
  Hacker News (Algolia)  — stories with points, filtered to science/engineering
  Hugging Face papers    — daily AI papers with upvotes
  arXiv                  — newest preprints across AI, robotics, physics, bio, math
  RSS                    — primary journal research, excluding news and commentary
"""
import datetime as dt
import email.utils
import html
import json
import math
import shutil
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "forfuturescientist/2.0 (+https://github.com/imjw0826/mechanical-research-atlas)"}
NOW = dt.datetime.now(dt.timezone.utc)
HF_LIMIT = 100
RSS_LIMIT = 30
ARXIV_LIMIT = 12
MAX_PAPERS = 300

# Topic tags: first match wins, so specific topics come before broad ones.
TOPICS = [
    ("ai", r"\b(ai|llms?|gpt|transformer|neural|deep learning|machine learning|language model|diffusion model|reinforcement learning|agents?|openai|anthropic|deepmind|benchmark|multimodal|vision-language|reasoning model)\b"),
    ("robotics", r"\b(robot\w*|humanoid|drone|autonomous|manipulat\w*|exoskeleton|lidar|self-driving)\b"),
    ("space", r"\b(nasa|esa|spacex|rocket|orbit\w*|satellite|mars|moon|lunar|asteroid|comet|galax\w*|telescope|jwst|exoplanet|black hole|cosmolog\w*|star|stellar|supernova|astro\w*)\b"),
    ("bio", r"\b(cell|cells|gene\w*|genom\w*|protein\w*|crispr|brain|neuro\w*|cancer|vaccine|virus|bacteri\w*|immune|disease|clinical|patients?|drug|medic\w*|biolog\w*|evolution\w*|species|dna|rna|microbiome|enzyme)\b"),
    ("earth", r"\b(earthquake|tecton\w*|volcan\w*|ocean\w*|glacier|ice sheet|climate|weather|hurricane|wildfire|geolog\w*|atmospher\w*|drought|sea level)\b"),
    ("energy", r"\b(battery|batteries|solar|fusion|nuclear|reactor|hydrogen|grid|carbon|emission\w*|energy|photovoltaic|wind power|geotherm\w*|lithium)\b"),
    ("materials", r"\b(material\w*|metamaterial|alloy|polymer|graphene|semiconductor|crystal\w*|superconduct\w*|ceramic|composite|nano\w*|2d material|thin film)\b"),
    ("physics", r"\b(quantum|qubit|physic\w*|particle|photon\w*|laser|optic\w*|plasma|gravit\w*|relativity|entangle\w*|condensed matter|magnet\w*|fluid|turbulen\w*)\b"),
    ("math", r"\b(math\w*|theorem|proof|conjecture|prime|topolog\w*|algebra\w*|geometr\w*|equation)\b"),
    ("engineering", r"\b(engineer\w*|mechanical|manufactur\w*|3d print\w*|chip|cpu|gpu|hardware|sensor|circuit|aircraft|bridge|structur\w*|vehicle|engines?|turbine)\b"),
    ("computing", r"\b(algorithm\w*|compiler|database|cryptograph\w*|programming|software|linux|kernel|distributed|computer)\b"),
]
TOPIC_RE = [(name, re.compile(rx, re.I)) for name, rx in TOPICS]
# A Hacker News story must look like science/engineering to be listed.
SCIENCE_DOMAINS = re.compile(r"(arxiv\.org|nature\.com|science\.org|quantamagazine|phys\.org|spectrum\.ieee|sciencedaily|newscientist|pnas\.org|cell\.com|biorxiv|medrxiv|nasa\.gov|esa\.int|mit\.edu|stanford\.edu|berkeley\.edu|caltech\.edu|\.ac\.uk|\.edu/|acm\.org|scientificamerican|techxplore|eurekalert|nih\.gov|openreview|aps\.org|iop\.org|wiley\.com|springer|sciencedirect)", re.I)
HN_EXCLUDE = re.compile(r"^(ask hn|tell hn|launch hn|show hn: .*(saas|startup))|\b(hiring|layoffs?|ipo|stock|lawsuit|election|trump|ceo|acquires?|acquisition|funding round|raises \$|sues?|sued|court|bankrupt\w*|evict\w*|scared|porn|politic\w*|moratorium)\b", re.I)

ARXIV_CATS = {
    "ai": ["cs.AI", "cs.LG", "cs.CL", "cs.CV"],
    "robotics": ["cs.RO"],
    "physics": ["quant-ph", "physics.flu-dyn", "physics.optics"],
    "materials": ["cond-mat.mtrl-sci", "cond-mat.soft"],
    "space": ["astro-ph.EP", "astro-ph.GA"],
    "bio": ["q-bio.NC", "q-bio.BM"],
    "math": ["math.CO", "math.NT"],
    "engineering": ["eess.SY", "physics.app-ph"],
}

# name, url, kind, base weight (rough stand-in for "points" of a fresh item)
FEEDS = [
    ("Nature", "https://www.nature.com/nature.rss", "paper", 44),
    ("Science", "https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=science", "paper", 42),
    ("Science Advances", "https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=sciadv", "paper", 22),
    ("Science Robotics", "https://www.science.org/action/showFeed?type=etoc&feed=rss&jc=scirobotics", "paper", 26),
    ("Cell", "https://www.cell.com/cell/current.rss", "paper", 30),
    ("PNAS", "https://www.pnas.org/action/showFeed?type=etoc&feed=rss&jc=pnas", "paper", 20),
    ("Nature Materials", "https://www.nature.com/nmat.rss", "paper", 26),
    ("Nature Energy", "https://www.nature.com/nenergy.rss", "paper", 26),
    ("Nature Machine Intelligence", "https://www.nature.com/natmachintell.rss", "paper", 26),
    ("Nature Physics", "https://www.nature.com/nphys.rss", "paper", 26),
    ("Nature Communications", "https://www.nature.com/ncomms.rss", "paper", 20),
    ("Nature Chemistry", "https://www.nature.com/nchem.rss", "paper", 24),
    ("Nature Biotechnology", "https://www.nature.com/nbt.rss", "paper", 26),
    ("Communications Engineering", "https://www.nature.com/commseng.rss", "paper", 10),
    ("Physical Review Letters", "https://feeds.aps.org/rss/recent/prl.xml", "paper", 20),
    ("engrXiv", "https://engrxiv.org/gateway/plugin/WebFeedGatewayPlugin/rss2", "preprint", 6),
]


def log(*a):
    print(*a, file=sys.stderr)


def fetch(url, timeout=30):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - every source is best effort
            if attempt == 2:
                log(f"  ! {url[:80]} → {e}")
                return None
            time.sleep(1.5 * (attempt + 1))


def topic(text, fallback="science"):
    for name, rx in TOPIC_RE:
        if rx.search(text or ""):
            return name
    return fallback


def domain(url):
    host = urllib.parse.urlparse(url or "").netloc.lower()
    return host[4:] if host.startswith("www.") else host


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            try:
                d = dt.datetime.strptime(s[:10], "%Y-%m-%d")
            except ValueError:
                return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def clean(s):
    return " ".join(re.sub(r"<[^>]+>", " ", s or "").split())


def item(title, url, source, kind, heat, when, **extra):
    """heat ranks stories across sources; points holds a real community count (HN points, HF upvotes) or None."""
    title = clean(title)
    return {"title": title, "url": url, "domain": domain(url), "source": source, "kind": kind,
            "topic": extra.pop("topic", None) or topic(title + " " + extra.get("blurb", "")),
            "heat": round(heat, 1), "points": extra.pop("points", None),
            "time": when.isoformat() if when else None, **extra}


def hackernews(hours):
    since = int((NOW - dt.timedelta(hours=hours)).timestamp())
    out, seen = [], set()
    for page in range(4):
        raw = fetch("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {"tags": "story", "numericFilters": f"created_at_i>{since},points>25", "hitsPerPage": 200, "page": page}))
        if not raw:
            break
        hits = json.loads(raw).get("hits", [])
        for h in hits:
            title, url = h.get("title") or "", h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
            if h["objectID"] in seen or HN_EXCLUDE.search(title):
                continue
            t, sci = topic(title, fallback=None), bool(SCIENCE_DOMAINS.search(url))
            # Off-domain stories need more traction; Show HN only when it links to research.
            if not (t or sci) or (not sci and (h.get("points") or 0) < 60) or (title.startswith("Show HN") and not sci):
                continue
            seen.add(h["objectID"])
            pts = h.get("points") or 0
            out.append(item(title, url, "Hacker News", "discussion", 8 * math.log2(1 + pts),
                            dt.datetime.fromtimestamp(h["created_at_i"], dt.timezone.utc), topic=t or topic(url), points=pts,
                            comments=h.get("num_comments") or 0, by=h.get("author"),
                            discussion=f"https://news.ycombinator.com/item?id={h['objectID']}"))
        if len(hits) < 200:
            break
    return out


def huggingface():
    raw = fetch(f"https://huggingface.co/api/daily_papers?limit={HF_LIMIT}")
    out = []
    for p in json.loads(raw) if raw else []:
        paper = p.get("paper") or {}
        if not paper.get("id"):
            continue
        out.append(item(paper.get("title", ""), f"https://arxiv.org/abs/{paper['id']}", "HF Papers", "paper",
                        12 + 7 * math.log2(1 + (paper.get("upvotes") or 0)),
                        parse_date(paper.get("publishedAt") or p.get("publishedAt")), topic="ai", points=paper.get("upvotes") or 0, comments=p.get("numComments") or 0,
                        discussion=f"https://huggingface.co/papers/{paper['id']}",
                        abstract=clean(paper.get("summary", "")), blurb=clean(paper.get("summary", ""))[:280],
                        by=", ".join(a.get("name", "") for a in paper.get("authors", [])[:2])))
    return out


def arxiv(tp, cats, n=ARXIV_LIMIT):
    raw = fetch("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": " OR ".join(f"cat:{c}" for c in cats), "sortBy": "submittedDate", "sortOrder": "descending",
         "max_results": n}))
    time.sleep(3)  # arXiv asks for ≥3 s between calls
    if not raw:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(raw).findall("a:entry", ns):
        authors = [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)]
        out.append(item(e.findtext("a:title", "", ns), e.findtext("a:id", "", ns), "arXiv", "preprint", 5,
                        parse_date(e.findtext("a:published", "", ns)), topic=tp,
                        abstract=clean(e.findtext("a:summary", "", ns)),
                        blurb=clean(e.findtext("a:summary", "", ns))[:280],
                        by=authors[0] + (" et al." if len(authors) > 1 else "") if authors else None,
                        venue=cats[0]))
    return out


def rss(feed):
    name, url, kind, weight = feed
    raw = fetch(url, timeout=20)
    if not raw:
        return []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    A, R, DC = "{http://www.w3.org/2005/Atom}", "{http://purl.org/rss/1.0/}", "{http://purl.org/dc/elements/1.1/}"
    entries = root.findall(".//item") or root.findall(f".//{A}entry") or root.findall(f".//{R}item")
    out = []
    for e in entries[:RSS_LIMIT]:
        def t(tag):
            for c in (tag, A + tag, R + tag):
                el = e.find(c)
                if el is not None:
                    return (el.text or el.get("href") or "").strip()
            return ""
        title, link = t("title"), t("link")
        if not title or not link or re.match(r"^(correction|retraction|author correction|publisher correction)", title, re.I):
            continue
        when = parse_date(t("pubDate") or t("updated") or t("published") or t(DC + "date"))
        desc = t("description") or t("summary") or t("{http://purl.org/rss/1.0/modules/content/}encoded")
        blurb = clean(desc)[:280]
        sections = " ".join((el.text or "") for el in e.iter()
                            if el.tag.rsplit("}", 1)[-1] in {"type", "section", "category"})
        record = item(title, link, name, kind, weight, when, blurb=blurb,
                      abstract=clean(desc), venue=name, image=image(e, desc))
        if is_paper(record) and not NON_RESEARCH.search(sections):
            out.append(record)
    return out


MEDIA = "{http://search.yahoo.com/mrss/}"


def image(e, desc):
    """Best-effort thumbnail from an RSS entry: media:*, enclosure, then the first <img> in the description."""
    for tag in (MEDIA + "thumbnail", MEDIA + "content", "enclosure"):
        for el in e.iter(tag):
            u = el.get("url") or ""
            if u.startswith("http") and (tag != "enclosure" or (el.get("type") or "image").startswith("image")):
                return html.unescape(u)
    for raw in (desc or "", "".join(el.text or "" for el in e.iter("{http://purl.org/rss/1.0/modules/content/}encoded"))):
        m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)', raw)
        if m:
            return html.unescape(m.group(1))
    return None


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def merge(items):
    """Merge the same story seen on several sources: keep the best title, sum the signals."""
    def key(it):
        m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", it["url"])
        if m:
            return "arxiv:" + m.group(1)
        m = re.search(r"(10\.\d{4,9}/[^\s?#]+)", it["url"])
        if m:
            return "doi:" + m.group(1).lower()
        return "url:" + norm(re.sub(r"^https?://(www\.)?", "", it["url"]).split("?")[0]) or "t:" + norm(it["title"])
    by = {}
    for it in items:
        k = key(it)
        if k not in by:
            by[k] = dict(it, also=[])
            continue
        cur = by[k]
        cur["heat"] += it["heat"]
        if it["points"] is not None:
            cur["points"] = (cur["points"] or 0) + it["points"]
        cur["also"].append({"source": it["source"], "url": it.get("discussion") or it["url"]})
        for field in ("abstract", "blurb", "image", "by", "venue"):
            if not cur.get(field) and it.get(field):
                cur[field] = it[field]
        if it["source"] == "Hacker News":  # HN discussion is the comment link of record
            cur.update(comments=it.get("comments", 0), discussion=it["discussion"], by=cur.get("by") or it.get("by"))
        if it["time"] and (not cur["time"] or it["time"] < cur["time"]):
            cur["time"] = it["time"]
    # Same title across sources (e.g. RSS + HN of a news page)
    by_title = {}
    for it in by.values():
        k = norm(it["title"])[:80]
        if k in by_title:
            by_title[k]["heat"] += it["heat"]
            by_title[k]["also"].append({"source": it["source"], "url": it.get("discussion") or it["url"]})
        else:
            by_title[k] = it
    return list(by_title.values())


def rank(it):
    when = parse_date(it["time"]) or NOW - dt.timedelta(hours=24)
    hours = max(0.0, (NOW - when).total_seconds() / 3600)
    return (it["heat"] + 1) / (hours + 8) ** 1.1


NON_RESEARCH = re.compile(r"\b(news|editorial|perspective|commentary|correction|retraction|obituary|podcast|book review|expression of concern)\b", re.I)


def paper_key(url):
    """The same paper keeps its reading URL across publishers and version changes."""
    match = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", url or "")
    if match:
        return "arxiv:" + match.group(1)
    match = re.search(r"(10\.\d{4,9}/[^\s?#]+)", url or "")
    if match:
        return "doi:" + match.group(1).removesuffix(".pdf").lower()
    return re.sub(r"[?#].*$", "", url or "").rstrip("/")


def is_paper(record):
    if record.get("kind") not in {"paper", "preprint"}:
        return False
    url = record.get("url", "")
    if not url.startswith(("http://", "https://")):
        return False
    host = domain(url)
    if NON_RESEARCH.search(record.get("title", "")):
        return False
    # TOC-only single-page entries are often editorials/book notices, not studies.
    pages = re.search(r"\bPage\s+(\d+)\s*[-–]\s*(\d+)", record.get("blurb", ""))
    if host.endswith("science.org") and pages and pages[1] == pages[2] and len(record.get("abstract", "")) < 180:
        return False
    # Nature's general RSS also contains journalism with d41586 identifiers.
    if host.endswith("nature.com"):
        return bool(re.search(r"/articles/s\d{5}-", url))
    # science.org/content/... is journalism; studies live under /doi/.
    if host.endswith("science.org"):
        return "/doi/" in url
    return host in {"arxiv.org", "export.arxiv.org", "doi.org", "www.doi.org", "openreview.net",
                    "eprint.iacr.org", "science.org", "cell.com", "pnas.org", "journals.aps.org",
                    "link.aps.org", "pubs.acs.org", "sciencedirect.com", "ieeexplore.ieee.org", "engrxiv.org"}


def prepare_papers(records, explainers):
    """Only recent primary papers survive; curated prose never changes paper facts."""
    annotations = {paper_key(e["url"]): e for e in explainers}
    candidates = [dict(r) for r in records if is_paper(r)]
    present = {paper_key(r["url"]) for r in candidates}
    for key, e in annotations.items():
        if key not in present:
            candidates.append(item(e["title"], e["url"], e["venue"], e["kind"], 25,
                                   parse_date(e["published"]), by=e.get("authors"), abstract=e.get("abstract", "")))
    cutoff = NOW - dt.timedelta(days=30)
    result = []
    for r in merge(candidates):
        key = paper_key(r["url"])
        e = annotations.get(key)
        # Curated publication metadata is checked against the primary paper.
        if e:
            r.update(title=e["title"], url=e["url"], domain=domain(e["url"]),
                     time=e["published"], kind=e["kind"], venue=e["venue"],
                     by=e.get("authors") or r.get("by"), headline=e["headline"],
                     blurb=e["summary"], explainer=e)
        when = parse_date(r.get("time"))
        # A weekly pick may be an older paper that was discussed this week; it stays
        # for 30 days from the pick, not from publication.
        picked = parse_date(e.get("picked_at")) if e else None
        recent = cutoff < when if when else False
        if not when or when > NOW + dt.timedelta(hours=12) or not (recent or (picked and picked > cutoff)):
            continue
        r["id"] = key
        if "arxiv.org" in domain(r["url"]):
            r["kind"] = "preprint"
        r["rank_score"] = round(rank(r), 4)
        result.append(r)
    # Recent, source-checked explainers lead; community interest sorts each group.
    # The newest weekly pick comes first, then older picks, then the rest by attention.
    return sorted(result, key=lambda r: (not bool(r.get("explainer")), week_order(r), -r["rank_score"]))[:MAX_PAPERS]


def week_order(record):
    """Sort key: later ISO weeks first; explainers without a week after every weekly pick."""
    week = (record.get("explainer") or {}).get("week") or ""
    match = re.match(r"(\d{4})-W(\d{2})$", week)
    return -(int(match[1]) * 100 + int(match[2])) if match else 0


def latest_week(stories):
    weeks = sorted({s["explainer"]["week"] for s in stories if (s.get("explainer") or {}).get("week")})
    if not weeks:
        return None
    year, wk = weeks[-1].split("-W")
    start = dt.date.fromisocalendar(int(year), int(wk), 1)
    return {"id": weeks[-1], "from": start.isoformat(), "to": (start + dt.timedelta(days=6)).isoformat(),
            "count": sum((s.get("explainer") or {}).get("week") == weeks[-1] for s in stories)}


def combine_with_cache(live, cached):
    """Live records replace cached votes; absent papers stay eligible for 30 days."""
    result = list(live)
    seen = {paper_key(r["url"]) for r in result}
    for record in cached:
        key = paper_key(record["url"])
        if key not in seen:
            result.append(record)
            seen.add(key)
    return result


def main():
    hours = int(sys.argv[sys.argv.index("--hours") + 1]) if "--hours" in sys.argv else 72
    out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "site", "forfuturescientist", "feed")
    cache_path = os.path.join(out_dir, "latest.json")
    cached = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    carried = 0

    if "--from-cache" in sys.argv:
        records = cached.get("stories", [])
        candidate_counts = cached.get("collection", {}).get("candidate_counts", {})
    else:
        with ThreadPoolExecutor(8) as pool:
            rss_jobs = [pool.submit(rss, f) for f in FEEDS]
            hn_job, hf_job = pool.submit(hackernews, hours), pool.submit(huggingface)
            arx = []
            for tp, cats in ARXIV_CATS.items():  # sequential: arXiv rate limit
                arx += arxiv(tp, cats)
            counts = {"Hacker News": len(hn := hn_job.result()), "HF Papers": len(hf := hf_job.result()), "arXiv": len(arx)}
            feed_items = []
            for f, j in zip(FEEDS, rss_jobs):
                got = j.result()
                counts[f[0]] = len(got)
                feed_items += got
            records = hf + arx + feed_items
            # HN is an attention signal, never a source of standalone news items.
            signals = {paper_key(s["url"]): s for s in hn}
            for record in records:
                signal = signals.get(paper_key(record["url"]))
                if signal:
                    record.update(heat=record["heat"] + signal["heat"], discussion=signal["discussion"],
                                  comments=signal.get("comments", 0), hn_points=signal["points"])
            candidate_counts = counts.copy()
        # Keep still-recent cached papers when a feed is unavailable or paginated.
        # Replace duplicate cache entries with live records instead of adding votes.
        fresh_count = len(records)
        records = combine_with_cache(records, cached.get("stories", []))
        carried = len(records) - fresh_count
    editorial_path = os.path.join(ROOT, "data", "forfuturescientist", "explainers.json")
    explainers = json.load(open(editorial_path))["papers"]
    stories = prepare_papers(records, explainers)
    counts = dict(Counter(s["source"] for s in stories))

    log("sources:", json.dumps(counts, ensure_ascii=False))
    doc = {"generated": NOW.isoformat(timespec="seconds"), "window_hours": 30 * 24, "sources": counts,
           "focus": "research-papers", "week": latest_week(stories), "explained_count": sum(bool(s.get("explainer")) for s in stories),
           "collection": {"mode": "editorial-only" if "--from-cache" in sys.argv else "live",
                          "candidate_counts": candidate_counts, "cache_carried_candidates": carried,
                          "limits": {"hf": HF_LIMIT, "rss_per_feed": RSS_LIMIT,
                                     "arxiv_per_group": ARXIV_LIMIT, "display": MAX_PAPERS}},
           "count": len(stories), "stories": stories}
    os.makedirs(out_dir, exist_ok=True)
    for name in ("latest.json", NOW.astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat() + ".json"):
        with open(os.path.join(out_dir, name), "w") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    shutil.copy(os.path.join(ROOT, "data", "forfuturescientist", "classics.json"), os.path.join(out_dir, "classics.json"))
    log(f"wrote {len(stories)} stories → {out_dir}/latest.json")


if __name__ == "__main__":
    main()
