#!/usr/bin/env python3
"""Validate the source-checked venue review and render its static reading page.

The research JSON is edited from primary-source reading notes, never inferred
from Lab Atlas's usage tiers. Historical papers stay separate from latest papers.
"""
import argparse
from collections import Counter
from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
AREA = {
    "robotics": "로봇·자율시스템", "bio": "바이오·의공학",
    "manufacturing": "설계·제조", "fluids": "유체·항공",
    "thermal": "열·에너지", "solids": "고체·구조",
    "dynamics": "동역학·제어", "materials": "재료·나노", "ai": "AI·계산과학",
}
DEPTH = {"fulltext": "본문 일부 확인", "abstract": "초록 확인", "metadata": "서지 확인·내용 평가 보류"}
SIGNAL = {"award": "공식 수상·후보", "editor_highlight": "편집자 선정",
          "attention_metric": "주목 지표", "editorial": "연구적 중요성으로 선정"}


def text(value):
    if value is None:
        return "확인되지 않음"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def e(value):
    return escape(text(value), quote=True)


def url(value):
    return isinstance(value, str) and urlparse(value).scheme in {"http", "https"} and bool(urlparse(value).netloc)


def link(label, href):
    return f'<a href="{e(href)}" rel="noreferrer">{e(label)}</a>' if url(href) else e(label)


def validate(data, inventory):
    cutoff = date.fromisoformat(data["as_of"])
    expected = {v["name"] for v in inventory["venues"] if v["batch"]}
    names = [v["name"] for v in data["venues"]]
    assert len(names) == len(set(names)), "Duplicate venues"
    assert set(names) == expected, f"Venue mismatch: {set(names) ^ expected}"
    for v in data["venues"]:
        assert v["type"] in {"journal", "conference"}, v["name"]
        assert isinstance(v["latest"], dict) and v.get("notes_ko"), v["name"]
        assert v.get("sources"), f"No sources: {v['name']}"
        for s in v["sources"]:
            assert url(s["url"]), s
        for k in ["titles", "abstracts", "fulltexts"]:
            n = v["screened"].get(k)
            assert n is None or (isinstance(n, int) and n >= 0), (v["name"], k, n)
        for p in v["papers"]:
            for k in ["title", "headline_ko", "summary_ko", "method_ko", "result_ko", "limitation_ko", "selection_reason_ko"]:
                assert p.get(k), (v["name"], k)
            assert isinstance(p["belongs_to_latest"], bool), p["title"]
            assert p["reading_depth"] in DEPTH, p["title"]
            assert p["signal_type"] in SIGNAL, p["title"]
            assert url(p["url"]) and p["evidence"], p["title"]
            assert all(url(s["url"]) and s.get("detail") for s in p["evidence"]), p["title"]
            if p["signal_type"] != "editorial":
                assert url(p.get("signal_url")), f"Missing signal source: {p['title']}"
            published = p.get("published")
            if isinstance(published, str) and len(published) >= 10:
                assert date.fromisoformat(published[:10]) <= cutoff, f"Future paper: {p['title']}"


def paper_html(p):
    fields = [("어떻게 연구했나", "method_ko"), ("무엇을 발견했나", "result_ko"),
              ("어디까지 해석할 수 있나", "limitation_ko"), ("선정 이유", "selection_reason_ko")]
    signal_label = "소속기관 수상 기록" if p.get("signal_provenance") == "author_institution" else SIGNAL[p["signal_type"]]
    signal = link(signal_label, p.get("signal_url"))
    authors = p.get("authors") or "저자 정보는 원문 참고"
    if isinstance(authors, list):
        authors = ", ".join(authors)
    return f'''<article class="paper">
<p class="eyebrow">{e(DEPTH[p['reading_depth']])} · {signal}</p>
<h3>{e(p['headline_ko'])}</h3>
<p class="original">{link(p['title'], p['url'])}</p>
<p class="meta">{e(authors)} · 공개일 {e(p.get('published'))} · {e(p.get('issue_label'))}</p>
<p>{e(p['summary_ko'])}</p>
<dl>{''.join(f'<div><dt>{e(label)}</dt><dd>{e(p[key])}</dd></div>' for label, key in fields)}</dl>
{f'<p class="note">{e(p.get("caveat_ko"))}</p>' if p.get('caveat_ko') else ''}
<details><summary>확인한 원문과 근거</summary><ul>{''.join(f'<li>{link(s["detail"], s["url"])}</li>' for s in p['evidence'])}</ul></details>
</article>'''


def venue_html(v, i):
    latest = v["latest"]
    current = [p for p in v["papers"] if p["belongs_to_latest"]]
    background = [p for p in v["papers"] if not p["belongs_to_latest"]]
    n = v["screened"]
    counts = ' · '.join(f'{label} {n[k] if n.get(k) is not None else "미집계"}' for k, label in [("titles", "제목"), ("abstracts", "초록"), ("fulltexts", "본문")])
    return f'''<section id="venue-{i}" class="venue" data-search="{e(json.dumps(v,ensure_ascii=False).lower())}" data-type="{e(v['type'])}">
<div class="venue-head"><p class="eyebrow">{'학술대회' if v['type']=='conference' else '저널'} · {e(AREA[v['area']])}</p>
<h2>{e(v['name'])}</h2>
<p>{link(latest.get('label') or '최신 회차 확인 보류', latest.get('url'))}</p></div>
<details class="scope" {'open' if not current else ''}><summary>최신판·열람 범위 확인</summary><p><b>확인 범위</b> {e(latest.get('scope'))}</p>
<p>{e(latest.get('verification'))}</p><p class="meta">열람 기록: {e(counts)}. {e(n.get('note') or '')}</p>
<p>{e(v['notes_ko'])}</p></details>
{''.join(paper_html(p) for p in current) if current else '<p class="empty">최신판에서 근거를 갖춰 선정한 논문이 아직 없습니다. 아래 출처·접근 제한을 확인하세요.</p>'}
{f'<details class="background"><summary>이전 회차 참고 논문 {len(background)}편 — 최신판 선정과 별도</summary>{"".join(paper_html(p) for p in background)}</details>' if background else ''}
<details class="sources"><summary>최신판·수상·목차 확인 출처</summary><ul>{''.join(f'<li>{link(s["title"], s["url"])}</li>' for s in v['sources'])}</ul></details>
</section>'''


def render(data, inventory):
    venues = data["venues"]
    papers = [p for v in venues for p in v["papers"] if p["belongs_to_latest"]]
    old = sum(not p["belongs_to_latest"] for v in venues for p in v["papers"])
    depths = Counter(p["reading_depth"] for p in papers)
    signals = Counter(p.get("signal_provenance") for p in papers)
    with_papers = sum(any(p["belongs_to_latest"] for p in v["papers"]) for v in venues)
    nav = ''.join(f'<a href="#venue-{i}">{e(v["name"])}</a>' for i,v in enumerate(venues))
    sections = ''.join(venue_html(v, i) for i,v in enumerate(venues))
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>학회·저널별 최신 논문 읽기 · Lab Atlas</title>
<meta name="description" content="대표 학회·저널 40곳의 최신 공개판과 중요 논문. 선정 근거, 원문 열람 범위와 한계를 함께 공개합니다.">
<link rel="stylesheet" href="review.css"></head><body>
<header><nav><a href="../">Lab Atlas</a><a href="../forfuturescientist/">논문 해설</a><a href="#method">조사 기준</a></nav></header>
<main><div class="intro"><p class="eyebrow">VENUE READING NOTES · {e(data['as_of'])} 기준</p>
<h1>학회와 저널에서<br>지금 읽을 논문</h1>
<p class="lede">로봇부터 열·에너지, 설계와 AI까지. 최신 공개판을 확인하고, 주목 근거와 연구 내용을 함께 읽습니다.</p>
<div class="stats"><span><b>{len(venues)}</b>곳 조사 시도</span><span><b>{with_papers}</b>곳 논문·후보 선정</span><span><b>{len(papers)}</b>편 논문·후보</span></div>
<p class="note">대표 40곳에 대한 1차 선별 조사입니다. 모든 학회·저널의 모든 논문을 정독한 결과가 아닙니다. 논문·후보 {len(papers)}편 중 본문 일부 확인 {depths['fulltext']}편, 초록 확인 {depths['abstract']}편, 서지 확인·내용 평가 보류 {depths['metadata']}편입니다.{f' 이전 회차 참고 {old}편은 별도로 표시합니다.' if old else ''}</p>
<p class="meta">선정 근거: 공식 주관기관 수상 기록 {signals['official_organizer']}편 · 소속기관 수상 기록 {signals['author_institution']}편 · 편집부 강조 {signals['publisher']}편 · 연구적 중요성에 따른 편집 판단 {signals['editorial_judgment']}편.</p></div>
<details id="method" class="method"><summary>어디서 가져왔고, 어떤 기준으로 골랐나</summary>
<ol><li>모집단: Lab Atlas의 학회·저널 {inventory['catalog_total']:,}곳. 이 중 핵심 269곳·주요 302곳이라는 표시는 참여 대학·연구실 수로 계산한 이용 지표이며 명성 순위가 아닙니다. 9개 분야를 아우르는 학회 17곳·저널 23곳을 먼저 선정했습니다.</li>
<li>최신판: 조사일 이전 실제 공개된 공식 논문집·최신 호를 확인합니다. 호 구분이 없는 연속 출판 저널은 최신 공개 논문 묶음을 명시합니다. 최신 회차 확인에 실패하면 그 사실을 표시하며 이전 호를 최신이라고 부르지 않습니다.</li>
<li>선정: 공식 수상·후보, 편집자 하이라이트, 날짜가 명시된 주목 지표를 우선합니다. 해당 근거가 없으면 문제의 중요성·방법의 새로움·검증 범위·기계공학 연관성에 따른 편집 판단이라고 표시합니다. 모든 선정 논문이 객관적으로 유명하다는 뜻은 아닙니다.</li>
<li>읽기: 목차·초록·본문을 구분합니다. 본문 일부 확인은 연구 논문의 방법·주요 결과 또는 서술형 리뷰의 선정 논리·주제 종합·결론 등 근거에 명시한 절을 읽었다는 뜻이며 논문 전체의 완독이나 부록의 독립 재현을 뜻하지 않습니다. 공개 초록만 확인한 논문에는 초록에서 확인한 범위만 설명합니다. 열람 기록은 실제 검토한 수이고, 논문집 전체 규모나 전수 검토율이 아닙니다.</li>
<li>날짜: 최초 온라인 공개일과 권·호 날짜를 구분합니다. 미래 날짜가 붙은 호가 이미 온라인에 공개된 경우 원문 공개 여부를 별도로 기록합니다. 논문이 최신 호에 속한다고 해서 최초 공개일도 최근인 것은 아닙니다.</li>
<li>접근 제한: 유료 본문, 차단된 목차, 아직 공개되지 않은 논문집은 보류합니다. 선정한 논문이 없는 항목도 숨기지 않습니다. 이 조사는 자동 갱신되지 않는 조사일 기준 스냅샷입니다.</li></ol>
<p><a href="review.json" download>조사 데이터 JSON</a> · <a href="inventory.json" download>전체 학회·저널 조사 현황표</a></p></details>
<div class="filters"><label for="search">학회·저널·논문 검색<input id="search" type="search" placeholder="ICRA, 열전달, 수상…"></label>
<label for="type">종류<select id="type"><option value="all">전체</option><option value="conference">학술대회</option><option value="journal">저널</option></select></label>
<p id="count" role="status" aria-live="polite">{len(venues)}곳 표시</p></div>
<details class="contents"><summary>학회·저널 바로가기</summary><div>{nav}</div></details>
<div id="venues">{sections}</div><p id="no-results" hidden>일치하는 학회·저널·논문이 없습니다.</p>
<footer>원문과 공식 발표를 우선한 조사 기록입니다. 해석의 한계와 접근하지 못한 범위는 각 항목에 공개합니다.</footer></main>
<script src="review.js"></script></body></html>'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default="2026-12-03")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    directory = ROOT / "data" / "venue-review"
    inventory = json.loads((directory / f"inventory-{args.as_of}.json").read_text())
    data = json.loads((directory / f"review-{args.as_of}.json").read_text())
    validate(data, inventory)
    if not args.check:
        out = ROOT / "site" / "venue-review"
        out.mkdir(exist_ok=True)
        (out / "index.html").write_text(render(data, inventory))
        for name, obj in [("review", data), ("inventory", inventory)]:
            (out / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"venues": len(data['venues']), "papers": sum(len(v['papers']) for v in data['venues'])}))


if __name__ == "__main__":
    main()
