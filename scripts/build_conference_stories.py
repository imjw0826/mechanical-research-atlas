"""Build plain-language reading guides from the same selection as the archives."""
import argparse
import json
from build_ai_conferences import ROOT, HIGHLIGHTS, STORIES, display_text, e, primary_pdf, safe_url
from site_design import head, header


def page(field, title, description, content):
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · Lab Atlas</title>
<meta name="description" content="{e(description)}">
{head('../../')}
<link rel="stylesheet" href="../../assets/stories.css?v=20261225-pdf">
</head><body>{header('../../', field)}
<main class="reading">{content}</main>
</body></html>
'''


def walkthrough(story, paper):
    sections = story['sections']
    assert len(sections) >= 4 and any(s.get('example') for s in sections)
    pdf = story.get('pdf')
    publisher = story.get('publisher_pdf')
    sources = []
    if publisher:
        label = 'ASME 출판본 PDF' if 'asmedigitalcollection.asme.org' in publisher else 'ICML 출판본 PDF'
        sources.append(f'<a href="{safe_url(publisher)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>')
    elif paper['paper_url'].startswith('https://openreview.net/forum?id='):
        review_pdf = paper['paper_url'].replace('/forum?', '/pdf?')
        sources.append(f'<a href="{safe_url(review_pdf)}" target="_blank" rel="noopener noreferrer">OpenReview PDF ↗</a>')
    if pdf and pdf != publisher:
        label = 'arXiv 공개본' if 'arxiv.org' in pdf else 'DLR 공개본'
        sources.insert(0, f'<a href="{safe_url(pdf)}" target="_blank" rel="noopener noreferrer">{label} PDF ↗</a>')
    if not pdf:
        sources.append(f'<a href="{safe_url(paper["paper_url"])}" target="_blank" rel="noopener noreferrer">출판사에서 열기 ↗</a>')
        sources.append('<span>ASME에서 기관 로그인이나 결제를 요청할 수 있습니다. 해설은 공개 초록을 바탕으로 작성했습니다.</span>')
    elif story.get('abstract_based'):
        sources.append('<span>공개 출판본입니다. 해설은 논문 초록을 바탕으로 작성했습니다.</span>')
    source = ''.join(sources)
    links, body = [], []
    for number, section in enumerate(sections, 1):
        heading = e(section['heading'])
        assert heading and section['paragraphs'] and all(section['paragraphs'])
        links.append(f'<a href="#part-{number}">{heading}</a>')
        paragraphs = ''.join(f'<p>{e(p)}</p>' for p in section['paragraphs'])
        if section.get('example'):
            paragraphs += f'<div class="example"><strong>이해를 위한 가상 예시</strong><p>{e(section["example"])}</p></div>'
        body.append(f'<section id="part-{number}"><h2>{heading}</h2>{paragraphs}</section>')
    return f'''<div class="basis">{source}</div>
<details class="brief"><summary>핵심만 보기</summary>
<p>{e(story["method"])}</p><p>{e(story["result"])}</p></details>
<nav id="contents" aria-label="글 목차">{''.join(links)}</nav>
{chr(10).join(body)}
<a class="return" href="#contents">목차로 ↑</a>'''


def build(field, label, first, check):
    archive = ROOT / 'site' / f'{field}-conferences'
    directory = archive / 'stories'
    manifest = json.loads((archive / 'data/manifest.json').read_text())
    other, other_label = ('mechanical', '기계공학') if field == 'ai' else ('ai', 'AI')
    title = f'{label} 주목 논문'
    index = f'<nav class="trail"><a href="../">← {label} 학회</a><a href="../../{other}-conferences/stories/">{other_label} 주목 논문 →</a></nav><h1>{title}</h1>'
    pages = {}
    for venue in manifest['conferences']:
        slug = venue['conference']
        edition = f'{slug}-{venue["year"]}'
        name = e(f'{venue["name"]} {venue["year"]}')
        papers = json.loads((archive / 'data' / f'{edition}.json').read_text())['papers']
        lookup = {str(p['id']): p for p in papers}
        path = '../' if slug == first else f'../{slug}/'
        picks = HIGHLIGHTS[edition]
        ids = list(picks)
        index += f'<section id="{slug}"><h2><a href="{path}">{name}</a></h2>'
        for position, key in enumerate(ids):
            p, badge, story = lookup[key], picks[key], STORIES[key]
            assert all(story[k].strip() for k in ('title', 'lead', 'method', 'result'))
            pdf_url, pdf_label = primary_pdf(story)
            if field == 'mechanical':
                assert key in story['publisher_pdf'].lower()
            index += f'<div class="entry"><a href="{key}.html">{e(story["title"])}</a><a class="pdf" href="{safe_url(pdf_url)}" aria-label="{e(story["title"])} {pdf_label}" target="_blank" rel="noopener noreferrer">{pdf_label} ↗</a></div>'
            following = ids[(position + 1) % len(ids)]
            content = f'''<nav class="trail"><a href="./#{slug}">← {title}</a><a href="{path}#paper-{key}">{name}</a></nav>
<article>
<h1>{e(story["title"])}</h1>
<p class="lead">{e(story["lead"])}</p>
{walkthrough(story, p)}
<aside aria-label="논문 정보">
<a class="badge" href="{safe_url(badge["url"])}">{e(badge["label"])} ↗</a>
<h2 lang="en"><a href="{safe_url(p["paper_url"])}">{e(display_text(p["title"]))} ↗</a></h2>
<div>{e(", ".join(p["authors"]))}</div>
</aside></article>
<a class="next" href="{following}.html"><span>다음 글 →</span>{e(STORIES[following]["title"])}</a>'''
            pages[key + '.html'] = page(field, story['title'], story['lead'], content)
        index += '</section>'
    pages['index.html'] = page(field, title, f'{label} 학회의 주요 연구를 쉬운 한국어로 소개합니다.', index)
    if check:
        assert {p.name for p in directory.glob('*.html')} == set(pages)
    else:
        directory.mkdir(exist_ok=True)
    for filename, html in pages.items():
        target = directory / filename
        if check:
            assert target.read_text() == html, target
        else:
            target.write_text(html)
    print(f'{label}: {len(pages)-1} stories')
    return len(pages)-1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    check = parser.parse_args().check
    selected = [key for picks in HIGHLIGHTS.values() for key in picks]
    assert len(selected) == len(set(selected)) and set(selected) == set(STORIES)
    count = build('ai', 'AI', 'neurips', check)
    count += build('mechanical', '기계공학', 'idetc', check)
    assert count == len(selected)
