#!/usr/bin/env python3
"""forfuturescientist: validate an issue and register it in the archive index.

Usage: forfuturescientist_publish.py site/forfuturescientist/issues/YYYY-MM-DD.json [--check-links]

Checks the issue against docs/forfuturescientist/SCHEMA.md, optionally resolves every DOI
through Crossref/OpenAlex (--check-links), then rewrites
site/forfuturescientist/issues/index.json with the issue listed newest-first.
Exits non-zero on any error, so an issue with a broken fact never ships.
"""
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"latest", "classic", "trend", "brief"}
AREAS = {"robotics", "bio", "manufacturing", "fluids", "thermal", "solids", "dynamics", "materials", "ai"}
UA = {"User-Agent": "forfuturescientist/1.0"}


def doi_ok(doi):
    """Resolve a DOI via OpenAlex, falling back to Crossref (OpenAlex lags new papers by days)."""
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    for url, pick in ((f"https://api.openalex.org/works/doi:{d}", lambda j: j.get("title")),
                      (f"https://api.crossref.org/works/{d}", lambda j: (j["message"].get("title") or [None])[0])):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                title = pick(json.load(r))
            if title:
                return title
        except Exception:  # noqa: BLE001
            continue
    return None


def validate(issue, check_links):
    errs = []
    for k in ("date", "title", "lede", "items"):
        if not issue.get(k):
            errs.append(f"missing top-level '{k}'")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", issue.get("date", "")):
        errs.append("date must be YYYY-MM-DD")
    ids = set()
    for i, it in enumerate(issue.get("items", [])):
        tag = f"items[{i}] {it.get('headline', '')[:30]!r}"
        if it.get("id") in ids:
            errs.append(f"{tag}: duplicate id")
        ids.add(it.get("id"))
        if it.get("kind") not in KINDS:
            errs.append(f"{tag}: kind must be one of {sorted(KINDS)}")
        if it.get("area") not in AREAS:
            errs.append(f"{tag}: area must be one of {sorted(AREAS)}")
        for k in ("headline", "summary"):
            if not it.get(k):
                errs.append(f"{tag}: missing {k}")
        if it.get("kind") in {"latest", "classic"} and not (it.get("paper") or {}).get("title"):
            errs.append(f"{tag}: {it.get('kind')} needs paper.title")
        if not it.get("sources") and not (it.get("paper") or {}).get("url"):
            errs.append(f"{tag}: needs at least one source or paper.url")
        doi = (it.get("paper") or {}).get("doi")
        if check_links and doi and not doi_ok(doi):
            errs.append(f"{tag}: DOI {doi} did not resolve in OpenAlex")
    kinds = [it.get("kind") for it in issue.get("items", [])]
    if "latest" not in kinds:
        errs.append("issue has no 'latest' item")
    return errs


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    issue = json.load(open(path))
    errs = validate(issue, "--check-links" in sys.argv)
    if errs:
        print("✗ issue rejected:\n  " + "\n  ".join(errs))
        sys.exit(1)

    idx_path = os.path.join(ROOT, "site", "forfuturescientist", "issues", "index.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {"issues": []}
    entry = {"date": issue["date"], "title": issue["title"], "lede": issue["lede"], "count": len(issue["items"])}
    idx["issues"] = sorted([e for e in idx["issues"] if e["date"] != issue["date"]] + [entry],
                           key=lambda e: e["date"], reverse=True)
    idx["updated"] = idx["issues"][0]["date"]
    with open(idx_path, "w") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    print(f"✓ {issue['date']} published ({len(issue['items'])} items); archive has {len(idx['issues'])} issues")


if __name__ == "__main__":
    main()
