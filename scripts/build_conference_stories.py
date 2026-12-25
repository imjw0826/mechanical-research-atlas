"""Build reading guides for the highlighted papers from the same selection as the archives.

Each paper has a plain-language walkthrough (data/conference-stories.json) and, where written,
a detailed summary for engineering students (data/conference-expert.json) with equations in TeX.
"""
import argparse
import json
import re
from build_ai_conferences import ROOT, HIGHLIGHTS, STORIES, display_text, e, primary_pdf, safe_url
from site_design import head, header

EXPERT = json.loads((ROOT / 'data/conference-expert.json').read_text())
MATH = re.compile(r'(?<!\\)\$(.+?)(?<!\\)\$')


def rich(text):
    """Escape text and turn $...$ into TeX spans that assets/math.js renders."""
    assert text and text.count('$') - text.count('\\$') == 2 * len(MATH.findall(text)), text
    parts, last = [], 0
    for match in MATH.finditer(text):
        parts.append(e(text[last:match.start()]))
        parts.append(f'<span class="m">{e(match[1])}</span>')
        last = match.end()
    parts.append(e(text[last:]))
    return ''.join(parts).replace('\\$', '$')


def block(item):
    if isinstance(item, str):
        return f'<p>{rich(item)}</p>'
    if 'eq' in item:
        label = f'<span class="eq-label">{e(item["label"])}</span>' if item.get('label') else ''
        where = ''
        if item.get('where'):
            rows = ''.join(f'<dt><span class="m">{e(sym)}</span></dt><dd>{rich(meaning)}</dd>' for sym, meaning in item['where'])
            where = f'<dl class="where">{rows}</dl>'
        note = f'<p class="eq-note">{rich(item["note"])}</p>' if item.get('note') else ''
        return f'<div class="eq"><div class="tex">{e(item["eq"])}</div>{label}</div>{where}{note}'
    if 'fig' in item:
        title = f' · {rich(item["title"])}' if item.get('title') else ''
        text = ''.join(f'<p>{rich(p)}</p>' for p in item['text'])
        return f'<figure class="fig-note"><figcaption>{e(item["fig"])}{title}</figcaption>{text}</figure>'
    if 'items' in item:
        tag = 'ol' if item.get('ordered') else 'ul'
        return f'<{tag}>' + ''.join(f'<li>{rich(i)}</li>' for i in item['items']) + f'</{tag}>'
    if 'table' in item:
        table = item['table']
        head_row = ''.join(f'<th>{rich(c)}</th>' for c in table['head'])
        rows = ''.join('<tr>' + ''.join(f'<td>{rich(c)}</td>' for c in row) + '</tr>' for row in table['rows'])
        caption = f'<caption>{rich(table["caption"])}</caption>' if table.get('caption') else ''
        return f'<div class="table-scroll"><table>{caption}<thead><tr>{head_row}</tr></thead><tbody>{rows}</tbody></table></div>'
    if 'note' in item:
        return f'<div class="example"><strong>{e(item.get("label", "읽을 때 주의"))}</strong><p>{rich(item["note"])}</p></div>'
    raise ValueError(item)


def page(field, title, description, content, math=False):
    math = ('<link rel="stylesheet" href="../../assets/katex/katex.min.css">\n'
            '<script src="../../assets/katex/katex.min.js" defer></script>\n'
            '<script src="../../assets/math.js?v=20261225" defer></script>\n') if math else ''
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · Lab Atlas</title>
<meta name="description" content="{e(description)}">
{head('../../')}
<link rel="stylesheet" href="../../assets/stories.css?v=20261225-expert">
{math}</head><body>{header('../../', field)}
<main class="reading">{content}</main>
</body></html>
'''


def walkthrough(key, story, paper):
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
    plain_links, plain_body = [], []
    for number, section in enumerate(sections, 1):
        heading = e(section['heading'])
        assert heading and section['paragraphs'] and all(section['paragraphs'])
        plain_links.append(f'<a href="#part-{number}">{heading}</a>')
        paragraphs = ''.join(f'<p>{e(p)}</p>' for p in section['paragraphs'])
        if section.get('example'):
            paragraphs += f'<div class="example"><strong>이해를 위한 가상 예시</strong><p>{e(section["example"])}</p></div>'
        plain_body.append(f'<section id="part-{number}"><h2>{heading}</h2>{paragraphs}</section>')
    expert = EXPERT.get(key)
    if not expert:
        return f'''<div class="basis">{source}</div>
<p class="read-basis"><strong>전공자용 정리 없음.</strong> 이 논문은 전문을 구하지 못해 수식·그림을 담은 정리를 만들지 않았습니다. 아래는 초록과 공개 자료를 바탕으로 한 입문용 설명입니다.</p>
<details class="brief"><summary>핵심만 보기</summary>
<p>{e(story["method"])}</p><p>{e(story["result"])}</p></details>
<nav id="contents" aria-label="글 목차">{''.join(plain_links)}</nav>
{chr(10).join(plain_body)}
<a class="return" href="#contents">목차로 ↑</a>'''
    assert expert['basis'] in {'fulltext', 'abstract'} and expert['read'].strip() and len(expert['sections']) >= 3
    basis = ('전문을 읽고 정리했습니다' if expert['basis'] == 'fulltext' else
             '전문을 구하지 못해 초록과 공개 자료만 바탕으로 정리했습니다. 수식·그림 내용은 싣지 않았습니다')
    links, body = [], []
    for number, section in enumerate(expert['sections'], 1):
        heading = e(section['heading'])
        assert heading and section['blocks']
        links.append(f'<a href="#s-{number}">{heading}</a>')
        body.append(f'<section id="s-{number}"><h2>{heading}</h2>{"".join(block(b) for b in section["blocks"])}</section>')
    if expert.get('terms'):
        links.append('<a href="#terms">더 공부할 개념</a>')
        terms = ''.join(f'<dt>{rich(term)}</dt><dd>{rich(note)}</dd>' for term, note in expert['terms'])
        body.append(f'<section id="terms"><h2>더 공부할 개념</h2><dl class="terms">{terms}</dl></section>')
    return f'''<div class="basis">{source}</div>
<p class="read-basis"><strong>{basis}.</strong> {rich(expert["read"])}</p>
<nav id="contents" aria-label="글 목차">{''.join(links)}</nav>
{chr(10).join(body)}
<details class="plain"><summary>입문용 쉬운 설명 보기</summary>
{chr(10).join(plain_body)}
</details>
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
            tag = '<span class="tag">전공자용 정리</span>' if key in EXPERT else ''
            index += f'<div class="entry"><a href="{key}.html">{e(story["title"])}{tag}</a><a class="pdf" href="{safe_url(pdf_url)}" aria-label="{e(story["title"])} {pdf_label}" target="_blank" rel="noopener noreferrer">{pdf_label} ↗</a></div>'
            following = ids[(position + 1) % len(ids)]
            expert = EXPERT.get(key)
            subtitle = f'<p class="paper-title" lang="en">{e(display_text(p["title"]))}</p>' if expert else ''
            lead = rich(expert['tldr']) if expert else e(story['lead'])
            content = f'''<nav class="trail"><a href="./#{slug}">← {title}</a><a href="{path}#paper-{key}">{name}</a></nav>
<article>
<h1>{e(story["title"])}</h1>
{subtitle}<p class="lead">{lead}</p>
{walkthrough(key, story, p)}
<aside aria-label="논문 정보">
<a class="badge" href="{safe_url(badge["url"])}">{e(badge["label"])} ↗</a>
<h2 lang="en"><a href="{safe_url(p["paper_url"])}">{e(display_text(p["title"]))} ↗</a></h2>
<div>{e(", ".join(p["authors"]))}</div>
</aside></article>
<a class="next" href="{following}.html"><span>다음 글 →</span>{e(STORIES[following]["title"])}</a>'''
            pages[key + '.html'] = page(field, story['title'], story['lead'], content, math=bool(expert))
        index += '</section>'
    pages['index.html'] = page(field, title, f'{label} 학회의 주요 논문을 전공자 관점에서 수식·그림과 함께 정리합니다.', index)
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
    assert set(EXPERT) <= set(STORIES), set(EXPERT) - set(STORIES)
    count = build('ai', 'AI', 'neurips', check)
    count += build('mechanical', '기계공학', 'idetc', check)
    assert count == len(selected)
