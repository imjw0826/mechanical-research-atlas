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
from site_design import head as design_head, header as design_header

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'site/ai-conferences'
ARCHIVE_VERSION = '20261224-stories'
STORIES = json.loads((ROOT / 'data/conference-stories.json').read_text())
HIGHLIGHTS = json.loads((ROOT / 'data/conference-highlights.json').read_text())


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


def highlight_filter(data):
    edition = f'{data["conference"]}-{data["year"]}'
    highlights = HIGHLIGHTS.get(edition, {})
    assert highlights.keys() <= {str(p['id']) for p in data['papers']}, data['conference']
    if not highlights:
        return '', highlights
    button = f'<button type="button" data-category="highlights" aria-pressed="false"><span>주목 논문</span><span>{len(highlights):,}</span></button>'
    return button, highlights


def primary_pdf(story):
    publisher = story.get('publisher_pdf', '')
    if publisher.startswith('https://raw.githubusercontent.com/mlresearch/'):
        return publisher, 'ICML PDF'
    if story.get('pdf'):
        return story['pdf'], '공개 PDF'
    assert publisher.startswith('https://asmedigitalcollection.asme.org/')
    return publisher, 'ASME PDF (유료 가능)'


def paper_html(p, highlight=None, base="./"):
    authors = ', '.join(p['authors'])
    short_authors = ', '.join(p['authors'][:3]) + (' 외' if len(p['authors']) > 3 else '')
    marker = ' data-highlight' if highlight else ''
    citation = ''
    pdf_link = ''
    if highlight:
        pdf_url, label = primary_pdf(STORIES[str(p['id'])])
        pdf_link = f'<a href="{safe_url(pdf_url)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'
        reason = highlight.get('reason')
        citation = f'<div class="paper-highlight"><a class="highlight-label" href="{safe_url(highlight["url"])}" target="_blank" rel="noopener noreferrer">{e(highlight["label"])} ↗</a>'
        if reason:
            citation += f'<span>{e(reason)}</span>'
        citation += f'</div><a class="story-link" href="{base}stories/{e(p["id"])}.html">{e(STORIES[str(p["id"])]["title"])} →</a>\n'
    return f'''<li class="paper" id="paper-{e(p['id'])}" data-tracks="{e(' '.join(p['tracks']))}" data-presentations="{e(' '.join(p['presentations']))}"{marker}>
{citation}<h3><a href="{safe_url(p['program_url'])}" target="_blank" rel="noopener noreferrer" lang="en">{e(display_text(p['title']))}<span class="external" aria-hidden="true">↗</span></a></h3>
<p class="summary" lang="en">{e(display_text(p['summary']))}</p>
<div class="paper-meta"><span class="authors" title="{e(authors)}">{e(short_authors)}</span>{pdf_link}<a href="{safe_url(p['paper_url'])}" target="_blank" rel="noopener noreferrer">원문 ↗</a></div>
<span class="search-authors" hidden>{e(authors)} {e(p['title'])} {e(p.get('original_topic') or '')}</span></li>'''


def render(data, manifest):
    slug, name = data['conference'], data['name']
    base = './' if slug == 'neurips' else '../'
    atlas = '../' if slug == 'neurips' else '../../'
    c, year = data['coverage'], data['year']
    count = c['unique_papers']
    tabs = ''.join(f'<a href="{base}{"" if v["conference"] == "neurips" else v["conference"] + "/"}" {"aria-current=page" if v["conference"] == slug else ""}>{e(v["name"])}</a>' for v in manifest['conferences'])
    category_buttons = f'<button type="button" data-category="all" aria-pressed="true"><span>전체 주제</span><span>{count:,}</span></button>'
    highlight_button, highlights = highlight_filter(data)
    category_buttons += highlight_button
    sections = []
    for cat, label in CATEGORIES:
        papers = [p for p in data['papers'] if p['category'] == cat]
        if not papers:
            continue
        category_buttons += f'<button type="button" data-category="{cat}" aria-pressed="false"><span>{label}</span><span>{len(papers):,}</span></button>'
        rows = ''.join(paper_html(p, highlights.get(str(p['id'])), base) for p in papers)
        sections.append(f'<section class="topic-group" id="topic-{cat}" data-category="{cat}"><div class="topic-heading"><h2>{label}</h2><span class="topic-count">{len(papers):,}편</span></div><ul class="paper-list">{rows}</ul></section>')
    options = ''.join(f'<option value="{t}">{label} ({c["tracks"][t]:,})</option>' for t, label in TRACKS.items() if t in c['tracks'])
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{name} {year} 전체 논문 {count:,}편 · AI 논문 아카이브</title>
<meta name="description" content="{name} {year} 공식 공개 논문 목록 전체 {count:,}편. 주제별 분류, 영어 한 줄 요약과 원문 링크를 제공합니다.">
{design_head(atlas)}
<link rel="stylesheet" href="{base}archive.css?v={ARCHIVE_VERSION}">
</head><body data-conference="{slug}" data-total="{count}">
<a class="skip" href="#papers">논문 목록으로 건너뛰기</a>
{design_header(atlas, 'ai')}
<main class="wrap"><nav class="conference-tabs" aria-label="학회 선택">{tabs}</nav>
<section class="masthead" aria-label="학회"><h1>{name}<span>{year}</span></h1><a class="story-index" href="{base}stories/#{slug}">주목 논문 읽기 →</a></section>
<div class="archive-layout"><aside class="topic-nav" aria-label="주제 필터"><div class="topic-buttons">{category_buttons}</div></aside>
<div class="results"><form class="toolbar" role="search" onsubmit="return false"><div class="search-field"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/></svg><label class="sr-only" for="search">논문·저자·요약 검색</label><input id="search" type="search" placeholder="논문 검색" autocomplete="off"></div><label class="sr-only" for="track">트랙 선택</label><select id="track"><option value="all">모든 트랙</option>{options}</select><label class="sr-only" for="presentation">발표 유형</label><select id="presentation"><option value="all">모든 발표</option><option value="Oral">Oral</option><option value="Poster">Poster</option></select></form>
<div class="results-info"><p id="result-count" role="status" aria-live="polite">전체 {count:,}편</p><button id="reset" type="button" hidden>초기화</button></div>
<div id="papers">{''.join(sections)}</div><div id="empty" hidden><h2>검색 결과가 없습니다</h2><button type="button" id="empty-reset">초기화</button></div>
</div></div>
<footer><a href="#" class="back-top">맨 위로 ↑</a></footer>
</main><script src="{base}archive.js?v={ARCHIVE_VERSION}" defer></script></body></html>'''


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
