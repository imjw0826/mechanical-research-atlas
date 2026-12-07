#!/usr/bin/env python3
"""Render all papers into static HTML; JavaScript only filters existing rows."""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from ai_conferences import CATEGORIES, TRACKS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'site/ai-conferences'


def e(value):
    return escape(str(value), quote=True)


def safe_url(value):
    assert urlparse(value).scheme in {'http', 'https'} and urlparse(value).netloc, value
    return e(value)


def display_text(value):
    """Readable plain-text math without running MathJax on 20,000 papers.

    Original TeX titles remain unchanged in the downloadable data and search.
    """
    value = value.replace(r'\$', '\x00DOLLAR\x00')
    value = re.sub(r'\$([^$]+)\$', r'\1', value)
    for _ in range(4):
        value = re.sub(r'\\(?:text|texttt|textbf|mathrm|mathbf|mathcal|mathbb|boldsymbol|operatorname)\{([^{}]*)\}', r'\1', value)
    symbols = {'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'epsilon': 'ε',
               'theta': 'θ', 'lambda': 'λ', 'pi': 'π', 'sigma': 'σ', 'phi': 'φ',
               'varphi': 'φ', 'omega': 'ω', 'tau': 'τ', 'mu': 'μ', 'chi': 'χ',
               'Delta': 'Δ', 'Phi': 'Φ', 'Omega': 'Ω', 'times': '×', 'infty': '∞',
               'nabla': '∇', 'partial': '∂', 'ell': 'ℓ', 'psi': 'ψ', 'Psi': 'Ψ',
               'rho': 'ρ', 'xi': 'ξ', 'Xi': 'Ξ', 'eta': 'η', 'nu': 'ν',
               'kappa': 'κ', 'zeta': 'ζ', 'upsilon': 'υ', 'varepsilon': 'ϵ',
               'leq': '≤', 'geq': '≥', 'sim': '∼'}
    value = re.sub(r'\\([A-Za-z]+)', lambda m: symbols.get(m[1], m[0]), value)
    value = re.sub(r'([_^])\{([^{}]*)\}', r'\1\2', value)
    return value.replace('\x00DOLLAR\x00', '$')


def validate(data):
    papers = data['papers']
    c = data['coverage']
    assert len(papers) == c['unique_papers']
    assert len({p['id'] for p in papers}) == len(papers)
    event_ids = [i for p in papers for i in p['event_ids']]
    excluded = {p['event_id'] for p in c['excluded_events']}
    assert len(event_ids) == len(set(event_ids)) == c['represented_events']
    assert set(event_ids).isdisjoint(excluded)
    assert len(event_ids) + len(excluded) == c['raw_events']
    assert not c['missing_source_event_ids'] and c['missing_summaries'] == 0
    assert dict(Counter(p['category'] for p in papers)) == c['categories']
    assert dict(Counter(t for p in papers for t in p['tracks'])) == c['tracks']
    for p in papers:
        assert p['title'] and p['summary'] and p['authors'], p['id']
        assert p['category'] in dict(CATEGORIES) and all(t in TRACKS for t in p['tracks'])
        assert p['summary_kind'] in {'author_tldr', 'abstract_excerpt'}
        assert p['abstract_event_id'] in p['event_ids']
        safe_url(p['paper_url'])
        safe_url(p['program_url'])


def paper_html(p):
    authors = ', '.join(p['authors'])
    short_authors = ', '.join(p['authors'][:3]) + (' 외' if len(p['authors']) > 3 else '')
    kinds = ' · '.join(p['presentations'])
    tracks = ' · '.join(TRACKS[t] for t in p['tracks'])
    source = '저자 TL;DR' if p['summary_kind'] == 'author_tldr' else '초록 발췌'
    return f'''<li class="paper" id="paper-{e(p['id'])}" data-tracks="{e(' '.join(p['tracks']))}" data-presentations="{e(' '.join(p['presentations']))}">
<h3><a href="{safe_url(p['program_url'])}" target="_blank" rel="noopener noreferrer" lang="en">{e(display_text(p['title']))}<span class="external" aria-hidden="true">↗</span></a></h3>
<p class="summary" lang="en">{e(display_text(p['summary']))}</p>
<div class="paper-meta"><span class="authors" title="{e(authors)}">{e(short_authors)}</span><span>{e(kinds)}</span><span>{e(tracks)}</span><span>{source}</span><a href="{safe_url(p['paper_url'])}" target="_blank" rel="noopener noreferrer">원문 ↗</a><a class="permalink" href="#paper-{e(p['id'])}" aria-label="이 논문 고유 링크">#</a></div>
<span class="search-authors" hidden>{e(authors)} {e(p['title'])} {e(p.get('original_topic') or '')}</span></li>'''


def render(data, manifest):
    slug, name = data['conference'], data['name']
    base = './' if slug == 'neurips' else '../'
    atlas = '../' if slug == 'neurips' else '../../'
    c, year = data['coverage'], data['year']
    count = c['unique_papers']
    tabs = ''.join(f'<a href="{base}{"" if v["conference"] == "neurips" else v["conference"] + "/"}" {"aria-current=page" if v["conference"] == slug else ""}>{e(v["name"])}<span>{v["coverage"]["unique_papers"]:,}</span></a>' for v in manifest['conferences'])
    category_buttons = f'<button type="button" data-category="all" aria-pressed="true"><span>전체 주제</span><span>{count:,}</span></button>'
    sections = []
    for cat, label in CATEGORIES:
        papers = [p for p in data['papers'] if p['category'] == cat]
        if not papers:
            continue
        category_buttons += f'<button type="button" data-category="{cat}" aria-pressed="false"><span>{label}</span><span>{len(papers):,}</span></button>'
        sections.append(f'<section class="topic-group" id="topic-{cat}" data-category="{cat}"><div class="topic-heading"><h2>{label}</h2><span class="topic-count">{len(papers):,}편</span></div><ul class="paper-list">{"".join(paper_html(p) for p in papers)}</ul></section>')
    options = ''.join(f'<option value="{t}">{label} ({c["tracks"][t]:,})</option>' for t, label in TRACKS.items() if t in c['tracks'])
    track_text = ' · '.join(f'{label} {c["tracks"][t]:,}' for t, label in TRACKS.items() if t in c['tracks'])
    source_links = ' · '.join(f'<a href="{safe_url(v["url"])}" target="_blank" rel="noopener noreferrer">{e({"orals-posters":"공식 논문 목록", "abstracts":"공식 초록", "downloads":"공식 다운로드 목록"}[k])}</a>' for k, v in data['sources'].items())
    differences = (f'<p>ICLR의 Downloads 목록에는 없는 포스터 ID {", ".join(map(str, c["program_only_poster_ids"]))}도 공식 Papers 데이터에 있어 포함했습니다.</p>' if c['program_only_poster_ids'] else '')
    excluded_counts = Counter(p['reason'] for p in c['excluded_events'])
    excluded_labels = {'blog_post_not_paper': '블로그 글', 'outreach_poster_not_paper': '교육·커뮤니티 활동 포스터', 'session_heading_not_paper': '세션 제목', 'not_accepted': '비채택 항목'}
    excluded_text = ', '.join(f'{excluded_labels[k]} {n}건' for k, n in excluded_counts.items()) or '없음'
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{name} {year} 전체 논문 {count:,}편 · AI 논문 아카이브</title>
<meta name="description" content="{name} {year} 공식 공개 논문 목록 전체 {count:,}편. 주제별 분류, 영어 한 줄 요약과 원문 링크를 제공합니다.">
<meta name="color-scheme" content="light dark"><link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="{base}archive.css"><script>try{{const t=localStorage.getItem('atlas-ai-theme');if(t==='dark'||t==='light')document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
</head><body data-conference="{slug}" data-total="{count}">
<a class="skip" href="#papers">논문 목록으로 건너뛰기</a>
<header class="site-header"><div class="header-inner"><a class="brand" href="{base}">AI 논문 아카이브<span>by Lab Atlas</span></a><nav aria-label="사이트 메뉴"><a href="{atlas}">Lab Atlas</a><a href="#method">수집 기준</a><button type="button" id="theme" aria-label="어두운 화면으로 전환" title="화면 테마 전환"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M20.9 13A9 9 0 0 1 11 3.1 9 9 0 1 0 20.9 13Z"/></svg></button></nav></div></header>
<main class="wrap"><nav class="conference-tabs" aria-label="학회 선택">{tabs}</nav>
<section class="masthead" aria-label="학회 소개"><div><p class="eyebrow">LATEST PUBLIC SEASON · {year}</p><h1>{name}<span>{year}</span></h1><p class="full-name" lang="en">{e(data['full_name'])}</p></div><div class="paper-total"><strong>{count:,}</strong><span>편의 논문 · 중복 발표 통합</span></div></section>
<div class="intro-note"><p>이번 시즌 논문을 주제별로 한눈에. 저자의 영어 요약·초록에서 연구의 출발점을 살펴보세요.</p><p class="scope-line">{track_text}<br><span>{e(data['as_of'])} 수집 · 공식 Papers 목록 전체 수록 · 워크숍 논문 별도 · <a href="{base}data/{slug}-{year}.json" download>전체 목록 JSON ↓</a></span></p></div>
<div class="archive-layout"><aside class="topic-nav" aria-label="주제 필터"><p class="eyebrow">BROWSE BY TOPIC</p><div class="topic-buttons">{category_buttons}</div><p class="sidebar-note">공식 분야를 크게 묶었습니다.<br>분야 미기재 논문은 제목으로 보완 분류했습니다.</p></aside>
<div class="results"><form class="toolbar" role="search" onsubmit="return false"><div class="search-field"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/></svg><label class="sr-only" for="search">논문·저자·요약 검색</label><input id="search" type="search" placeholder="논문 제목, 저자, 키워드 검색" autocomplete="off"><kbd>/</kbd></div><label class="sr-only" for="track">트랙 선택</label><select id="track"><option value="all">모든 트랙</option>{options}</select><label class="sr-only" for="presentation">발표 유형</label><select id="presentation"><option value="all">모든 발표</option><option value="Oral">Oral</option><option value="Poster">Poster</option></select></form>
<div class="results-info"><p id="result-count" role="status" aria-live="polite">전체 {count:,}편</p><button id="reset" type="button" hidden>필터 초기화 <span aria-hidden="true">↺</span></button><span>주제별 · 제목 A–Z</span></div>
<noscript><p class="notice">JavaScript 없이도 모든 논문을 읽을 수 있습니다. 검색·필터를 사용하려면 JavaScript를 켜세요.</p></noscript>
<div id="papers">{''.join(sections)}</div><div id="empty" hidden><h2>일치하는 논문이 없습니다</h2><p>다른 검색어를 입력하거나 필터를 초기화하세요.</p><button type="button" id="empty-reset">전체 논문 보기</button></div>
</div></div>
<details id="method" class="method"><summary>어디까지 수록했고, 어떻게 요약·분류했나</summary><div class="method-body">
<h2>공식 목록의 모든 논문, 발표 중복은 한 번만</h2><p>2026-12-07 기준 최신 공개 시즌은 세 학회 모두 2026년입니다. <a href="https://iclr.cc/Conferences/2027/Dates">ICLR 2027</a>은 최종 결정 전입니다. 각 학회의 공식 <a href="https://{e(data['domain'])}/virtual/{year}/papers.html">Papers</a> 목록과 공개 JSON을 수집했습니다. 본 학회 및 목록에 실린 데이터셋·평가, 포지션, 저널 연계, 재현성 논문을 포함합니다. 워크숍·튜토리얼·초청강연 및 별도 Creative AI·대회·교육 프로그램은 이 Papers 색인 범위에 포함하지 않습니다. 저널 연계는 이번 시즌 발표 기준이며 최초 발행 연도가 이전일 수 있습니다.</p>
<p>{c['raw_events']:,}개 원본 항목 중 비논문 {len(c['excluded_events'])}건을 구분하고, 중복 발표 {c['merged_presentations']}건을 통합해 {count:,}편을 수록했습니다. 제외 항목: {excluded_text}. 각 논문에 원본 event ID들을 보관했고, 설명되지 않은 원본 누락은 0건입니다. 이것은 현재 공개된 프로그램 기준 수량이며 최초 합격 통계와 동일한 값이라는 뜻은 아닙니다.</p>{differences}
<h2>영어 한 줄 설명</h2><p>저자 TL;DR이 제공되면 우선 사용합니다. 이번 공식 내려받기 데이터에는 TL;DR 필드가 없어 모든 논문에 저자 초록의 제안·기여 문장 또는 첫 문장을 발췌했습니다. 긴 문장은 최대 55단어에서 …로 줄이며, 행마다 ‘초록 발췌’로 표시합니다. 인공지능이 새로 작성한 요약이나 본문 전체를 읽고 검증한 해설이 아닙니다. 원문과 공식 페이지로 바로 연결합니다.</p>
<h2>주제 분류</h2><p>공식 분야가 있으면 11개 큰 주제로 묶고, 없으면 제목 키워드 규칙을 사용합니다. 공식 분야 기반 {c['category_sources'].get('official_topic',0):,}편, 제목 보완 {c['category_sources'].get('title_rule',0):,}편, 기타·분야 미기재 {c['category_sources'].get('unclassified',0):,}편입니다. 이는 탐색용 편집 분류이며 학회가 승인한 새 분류나 중요도 순위가 아닙니다. 원래 분야와 분류 근거도 JSON에 보존합니다.</p>
<p class="source-links">{source_links}<br><a href="{base}data/manifest.json" download>수량·해시·제외 항목 대조표 JSON ↓</a></p>
</div></details>
<footer><a href="{atlas}">Lab Atlas</a><p>수록 기준 {e(data['as_of'])} · 전체 목록은 기본으로 모두 표시됩니다. 페이지 나누기·더보기 제한이 없습니다.</p><a href="#" class="back-top">맨 위로 ↑</a></footer>
</main><script src="{base}archive.js" defer></script></body></html>'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    manifest = json.loads((OUT / 'data/manifest.json').read_text())
    for entry in manifest['conferences']:
        slug, year = entry['conference'], entry['year']
        data = json.loads((OUT / f'data/{slug}-{year}.json').read_text())
        validate(data)
        assert data['coverage'] == entry['coverage']
        directory = OUT if slug == 'neurips' else OUT / slug
        rendered = render(data, manifest)
        if args.check:
            assert (directory / 'index.html').read_text() == rendered, f'Stale generated HTML: {slug}'
        else:
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'index.html').write_text(rendered)
        print(f'{slug}: validated {len(data["papers"]):,} static paper rows')


if __name__ == '__main__':
    main()
