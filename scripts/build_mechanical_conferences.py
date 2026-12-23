#!/usr/bin/env python3
"""Render the complete mechanical conference census in the shared archive UI."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from build_ai_conferences import ARCHIVE_VERSION, e, highlight_filter, paper_html, safe_url
from mechanical_conferences import CATEGORIES
from site_design import head, header

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'site/mechanical-conferences'


def validate(data):
    papers, coverage = data['papers'], data['coverage']
    assert len(papers) == coverage['unique_papers']
    dois = [p['doi'] for p in papers]
    assert len(set(dois)) == len(dois)
    assert len({p['id'] for p in papers}) == len(papers)
    excluded = {p['doi'] for p in coverage['excluded_records']}
    assert len(excluded) == len(coverage['excluded_records'])
    assert set(dois).isdisjoint(excluded)
    assert len(papers) + len(excluded) == coverage['source_records']
    assert coverage['volumes'] == len(data['volumes'])
    assert not coverage['missing_source_dois'] and coverage['missing_summaries'] == 0
    assert dict(Counter(p['category'] for p in papers)) == coverage['categories']
    assert dict(Counter(p['summary_kind'] for p in papers)) == coverage['summary_types']
    source, represented, omitted = [], [], []
    for volume in data['volumes']:
        source.extend(volume['source_dois'])
        represented.extend(volume['paper_dois'])
        omitted.extend(volume['excluded_dois'])
        assert set(volume['paper_dois']) | set(volume['excluded_dois']) == set(volume['source_dois'])
        assert set(volume['paper_dois']).isdisjoint(volume['excluded_dois'])
        assert set(volume['paper_dois']) == {p['doi'] for p in papers if p['volume_id'] == volume['id']}
        safe_url(volume['url'])
    assert len(source) == len(set(source)) == coverage['source_records']
    assert len(represented) == len(set(represented)) == len(papers) and set(represented) == set(dois)
    assert set(omitted) == excluded
    for paper in papers:
        assert paper['title'] and paper['summary'] and paper['authors']
        assert paper['category'] in dict(CATEGORIES)
        assert paper['summary_kind'] == 'abstract_excerpt'
        assert paper['category_source'] in {'title_rule', 'volume_rule', 'conference_scope'}
        assert not re.search(r'</?jats:|&(?:amp|lt|gt);', paper['summary'])
        assert not paper['title'].endswith('Front Matter')
        safe_url(paper['paper_url'])
        safe_url(paper['program_url'])


def render(data, manifest):
    slug, name, year = data['conference'], data['name'], data['year']
    base = './' if slug == 'idetc' else '../'
    root = '../' if slug == 'idetc' else '../../'
    shared = root + 'ai-conferences/'
    count = len(data['papers'])
    tabs = ''.join(f'<a href="{base}{"" if v["conference"] == "idetc" else v["conference"] + "/"}" {"aria-current=page" if v["conference"] == slug else ""}>{e(v["name"])}</a>' for v in manifest['conferences'])
    buttons = f'<button type="button" data-category="all" aria-pressed="true"><span>전체 주제</span><span>{count:,}</span></button>'
    highlight_button, highlights = highlight_filter(data)
    buttons += highlight_button
    sections = []
    for key, label in CATEGORIES:
        papers = [p for p in data['papers'] if p['category'] == key]
        if not papers:
            continue
        buttons += f'<button type="button" data-category="{key}" aria-pressed="false"><span>{label}</span><span>{len(papers):,}</span></button>'
        rows = ''.join(paper_html(p, highlights.get(str(p['id'])), base) for p in papers)
        sections.append(f'<section class="topic-group" id="topic-{key}" data-category="{key}"><div class="topic-heading"><h2>{label}</h2><span class="topic-count">{len(papers):,}편</span></div><ul class="paper-list">{rows}</ul></section>')
    volumes = sorted(data['volumes'], key=lambda v: (int(re.search(r'Volume (\d+)', v['title'])[1]), v['title']))
    options = ''.join(f'<option value="{v["id"]}" title="{e(v["title"])}">{e(v["title"].split(":", 1)[0])} ({len(v["paper_dois"]):,})</option>' for v in volumes)
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(name)} {year} · 기계공학 논문 아카이브</title>
<meta name="description" content="{e(name)} {year} 공개 출판 논문 {count:,}편. 주제별 분류, 저자 영어 초록 발췌와 원문 링크.">
{head(root)}
<link rel="stylesheet" href="{shared}archive.css?v={ARCHIVE_VERSION}">
<link rel="stylesheet" href="{base}mechanical.css">
</head><body data-conference="{slug}" data-total="{count}">
<a class="skip" href="#papers">논문 목록으로 건너뛰기</a>
{header(root, 'mechanical')}
<main class="wrap"><nav class="conference-tabs" aria-label="학회 선택">{tabs}</nav>
<section class="masthead" aria-label="학회"><h1>{e(name)}<span>{year}</span></h1><a class="story-index" href="{base}stories/#{slug}">주목 논문 읽기 →</a></section>
<div class="archive-layout"><aside class="topic-nav" aria-label="주제 필터"><div class="topic-buttons">{buttons}</div></aside>
<div class="results"><form class="toolbar" role="search" onsubmit="return false"><div class="search-field"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/></svg><label class="sr-only" for="search">논문·저자·요약 검색</label><input id="search" type="search" placeholder="논문 검색" autocomplete="off"></div><label class="sr-only" for="track">논문집 권 선택</label><select id="track"><option value="all">모든 논문집</option>{options}</select></form>
<div class="results-info"><p id="result-count" role="status" aria-live="polite">전체 {count:,}편</p><button id="reset" type="button" hidden>초기화</button></div>
<div id="papers">{''.join(sections)}</div><div id="empty" hidden><h2>검색 결과가 없습니다</h2><button type="button" id="empty-reset">초기화</button></div>
</div></div><footer><a href="#" class="back-top">맨 위로 ↑</a></footer>
</main><script src="{shared}archive.js?v={ARCHIVE_VERSION}" defer></script></body></html>'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    manifest = json.loads((OUT / 'data/manifest.json').read_text())
    audit = json.loads((ROOT / 'data/mechanical-conferences/toc-verification.json').read_text())
    audited = {v['venue']: v for v in audit['venues']}
    assert set(audited) == {e['name'] for e in manifest['conferences']}
    for entry in manifest['conferences']:
        slug, year = entry['conference'], entry['year']
        data = json.loads((OUT / f'data/{slug}-{year}.json').read_text())
        validate(data)
        assert data['coverage'] == entry['coverage']
        official = audited[data['name']]
        assert official['latest_digital_collection_year'] == year
        official_volumes = {v[0]: v for v in official['volumes']}
        assert set(official_volumes) == {v['url'] for v in data['volumes']}
        for volume in data['volumes']:
            row = official_volumes[volume['url']]
            assert [len(volume['paper_dois']), len(volume['excluded_dois'])] == row[1:3]
            digest = hashlib.sha256('\n'.join(sorted(volume['source_dois'])).encode()).hexdigest()
            assert digest == row[3], f'Publisher TOC DOI set differs: {volume["url"]}'
        directory = OUT if slug == 'idetc' else OUT / slug
        rendered = render(data, manifest)
        if args.check:
            assert (directory / 'index.html').read_text() == rendered, f'Stale generated HTML: {slug}'
        else:
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'index.html').write_text(rendered)
        print(f'{slug}: validated {len(data["papers"]):,} static paper rows')


if __name__ == '__main__':
    main()
