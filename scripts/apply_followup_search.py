#!/usr/bin/env python3
"""Merge a follow-up search for labs with no collected publication list into data/direct-publications.

usage: apply_followup_search.py RESULTS_DIR [--date YYYY-MM-DD]

RESULTS_DIR holds one <lab-id>.json per lab:
  {id, status: found|not_found|blocked|needs_browser, lab_name, lab_url,
   sources: [{url, kind, total_on_page, copied, truncated, via?}],
   papers: [{citation_raw, title, year, source_url, publication_type?}],
   tried: [{url, result}], note, browser_capture?}

Entries were read from official pages (lab sites, department profiles, university repositories,
or a record the official profile links to). Pages were read with a text fetcher or, for pages that
render only with JavaScript, a browser. Results are always stored as partial: nothing is human-reviewed
and many lists were copied only in part. Existing records that already hold papers are left alone.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "direct-publications"
UNIVERSITY = {"mit": "MIT", "stanford": "Stanford University", "nus": "National University of Singapore",
              "cambridge": "University of Cambridge", "ntu": "Nanyang Technological University", "eth": "ETH Zurich",
              "harvard": "Harvard University", "oxford": "University of Oxford", "delft": "Delft University of Technology",
              "imperial": "Imperial College London", "snu": "Seoul National University", "kaist": "KAIST", "postech": "POSTECH"}
KIND_KO = {"lab_site": "연구실 사이트", "department_profile": "학과·기관 프로필", "institutional_repository": "대학 연구성과 저장소",
           "personal_site": "교수 개인 사이트", "orcid_linked_from_official_profile": "공식 프로필이 연결한 ORCID 기록"}
OTHER = re.compile(r"patent|award|thes[ei]s|book|white.paper|report", re.I)
YEAR = re.compile(r"(?<!\d)(19[5-9]\d|20[0-3]\d)(?!\d)")


def roster(uni):
    path = OUT / "kaist-official-roster.json" if uni == "kaist" else ROOT / "data" / f"roster-{uni}.json"
    return json.loads(path.read_text(encoding="utf-8"))["labs"]


def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    date = next((argv[i + 1] for i, a in enumerate(argv) if a == "--date"), "2026-12-26")
    results = sorted(Path(args[0]).glob("*.json"))
    rosters = {}
    counts = {}
    for path in results:
        res = json.loads(path.read_text(encoding="utf-8"))
        lab_id = res["id"]
        uni, idx = lab_id.rsplit("-", 1)
        rec_path = OUT / f"{lab_id}.json"
        old = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}
        kept = []
        if old.get("papers"):
            if not all(OTHER.search(clean(p.get("publication_type"))) for p in old["papers"]):
                print("keep existing", lab_id)
                continue
            kept = old["papers"]  # only books/white papers so far: keep them and add the papers found now
        person = rosters.setdefault(uni, roster(uni))[int(idx) - 1]
        papers, seen = list(kept), {re.sub(r"\W+", "", clean(p.get("citation_raw")).casefold()) for p in kept}
        for p in res.get("papers") or []:
            cit = clean(p.get("citation_raw"))
            key = re.sub(r"\W+", "", cit.casefold())
            if len(cit) < 15 or key in seen:
                continue
            seen.add(key)
            year = p.get("year")
            if not isinstance(year, int):
                years = [int(y) for y in YEAR.findall(cit)]
                year = max(years) if years else None
            row = {"title": clean(p.get("title")) or None, "year": year, "citation_raw": cit,
                   "source_url": p.get("source_url")}
            if p.get("publication_type"):
                row["publication_type"] = clean(p["publication_type"])
            papers.append(row)
        sources = res.get("sources") or []
        status = res["status"]
        if len(papers) > len(kept):
            kinds = ", ".join(dict.fromkeys(KIND_KO.get(s.get("kind"), s.get("kind") or "기타") for s in sources))
            truncated = any(s.get("truncated") for s in sources)
            browser = res.get("browser_capture") or any(s.get("via") == "browser" for s in sources)
            note = (f"{date} 후속 조사: {kinds}에서 논문 {len(papers) - len(kept)}건을 옮김"
                    f"({'자바스크립트 페이지는 브라우저로 열어 ' if browser else ''}화면 문구 기준, 사람 검수 전). "
                    + ("목록 일부만 옮김. " if truncated else "") + clean(res.get("note")))
            new_status = "partial"
        elif status == "blocked":
            note = f"{date} 후속 조사: 공식 논문 페이지 접속 불가. {clean(res.get('note'))}"
            new_status = "blocked"
        else:
            note = f"{date} 후속 조사: 공식 사이트에서 논문 목록을 찾지 못함. {clean(res.get('note'))}"
            new_status = "partial"  # site reached, no list found
        record = {k: v for k, v in old.items() if k not in ("papers", "status", "coverage_notes", "accessed_at")}
        record.update({
            "university": old.get("university") or UNIVERSITY.get(uni, uni), "university_key": uni,
            "pi": old.get("pi") or person.get("pi") or person.get("name"),
            "lab_name": res.get("lab_name") or old.get("lab_name") or ", ".join(person.get("labs") or []) or None,
            "lab_url": res.get("lab_url") or old.get("lab_url") or person.get("url"),
            "publication_urls": list(dict.fromkeys([s["url"] for s in sources if s.get("url")]
                                                   + list(old.get("publication_urls") or []))),
            "accessed_at": f"{date}T00:00:00+00:00", "coverage_notes": note, "status": new_status,
            "investigation_stage": "full_site_attempted",
            "extraction": ("followup_browser_v1" if res.get("browser_capture") else "followup_fetch_fields_v1") if len(papers) > len(kept)
            else old.get("extraction"),
            "followup_search": {"date": date, "result": status, "sources": sources, "tried": res.get("tried") or [],
                                "identity_ok": res.get("identity_ok")},
            "papers": papers,
        })
        if record.get("extraction") is None:
            record.pop("extraction")
        if old.get("coverage_notes") and old.get("coverage_notes") != note:
            record["previous_coverage_notes"] = old["coverage_notes"]
        rec_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        counts[status] = counts.get(status, 0) + 1
        print(lab_id, status, len(papers))
    print(counts)


if __name__ == "__main__":
    main(sys.argv[1:])
