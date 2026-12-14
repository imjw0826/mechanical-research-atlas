#!/usr/bin/env python3
"""Build site/snu-labs/index.html from data/snu-labs/labs-*.json.

Usage: python3 scripts/build_snu_labs.py [--check]
"""
from html import escape
from pathlib import Path
import json
import sys

from site_design import head, header

ROOT = Path(__file__).resolve().parents[1]
DATA = sorted((ROOT / 'data' / 'snu-labs').glob('labs-*.json'))[-1]
OUT = ROOT / 'site' / 'snu-labs' / 'index.html'
JSON_OUT = OUT.parent / 'labs.json'
AREAS = ['로보틱스·제어', '열·에너지', '유체', '고체·설계·생산', '바이오·의공학',
         'AI·시뮬레이션', '자동차·모빌리티', '광학·센서']


def e(value):
    return escape(str(value or ''), quote=True)


def link(url, text):
    url = str(url or '')
    if not url.startswith(('https://', 'http://')):
        return e(text)
    return f'<a href="{e(url)}" rel="noreferrer">{e(text)}</a>'


def host(url):
    return str(url).split('//', 1)[-1].split('/', 1)[0].removeprefix('www.')


def paper(p):
    meta = ' · '.join(x for x in [str(p.get('year') or ''), p.get('venue') or ''] if x)
    return (f'<li><p class="paper-title">{link(p.get("url"), p["title"])}</p>'
            f'<p class="meta">{e(meta)}</p><p>{e(p.get("about"))}</p></li>')


def industry(i):
    year = f' · {e(i["year"])}' if i.get('year') else ''
    sources = ''.join(f'<a href="{e(s)}" rel="noreferrer">{e(host(s))}</a>'
                      for s in i.get('sources', []) if str(s).startswith(('https://', 'http://')))
    return (f'<li><p class="company"><b>{e(i["company"])}</b><span class="badge">{e(i["kind"])}</span>'
            f'<span class="meta">{year.removeprefix(" · ")}</span></p>'
            f'<p>{e(i.get("detail"))}</p><p class="src">출처 {sources}</p></li>')


def lab(n, d):
    has = bool(d['industry'])
    search = ' '.join([d['pi'], d.get('pi_en', ''), d['lab_ko'], d.get('lab_en', ''), d.get('field', ''),
                       d['area'], ' '.join(d.get('keywords', [])), d['summary'], d['direction'],
                       ' '.join(p['title'] + ' ' + (p.get('about') or '') for p in d['recent_papers']),
                       ' '.join(i['company'] + ' ' + i.get('detail', '') for i in d['industry'])]).lower()
    kws = ''.join(f'<span class="badge">{e(k)}</span>' for k in d.get('keywords', []))
    if has:
        ind = f'<ul class="industry">{"".join(industry(i) for i in d["industry"])}</ul>'
    else:
        ind = '<p class="empty">공개 자료에서 기업 연계 연구를 찾지 못했습니다.</p>'
    notes = ''.join(f'<p><b>{label}</b> {e(d.get(key))}</p>'
                    for label, key in [('기업 조사 범위', 'industry_note'), ('조사 메모', 'notes')] if d.get(key))
    sources = ''.join(f'<li>{link(s, s)}</li>' for s in d.get('sources', []))
    return f'''<section id="lab-{n}" class="lab" data-area="{e(d['area'])}" data-industry="{'yes' if has else 'no'}" data-search="{e(search)}">
<div class="lab-head"><p class="eyebrow">{e(d['area'])} · {e(d.get('field'))}</p>
<h2>{e(d['lab_ko'])}</h2>
<p class="meta">{e(d.get('lab_en'))}</p>
<p class="pi"><b>{e(d['pi'])} 교수</b> <span class="meta">{e(d.get('pi_en'))}</span> {link(d['url'], '연구실 홈페이지')}</p>
<div class="badges">{kws}</div></div>
<dl><div><dt>연구 주제</dt><dd>{e(d['summary'])}</dd></div>
<div><dt>최근 연구 방향</dt><dd>{e(d['direction'])}</dd></div></dl>
<h3>최근 논문 <span class="meta">{len(d['recent_papers'])}편</span></h3>
<ol class="papers">{''.join(paper(p) for p in d['recent_papers'])}</ol>
<h3>기업 연관 연구 <span class="meta">{len(d['industry'])}건</span></h3>
{ind}
<details class="memo"><summary>조사 메모와 출처</summary>{notes}<ul>{sources}</ul></details>
</section>'''


def build():
    data = json.loads(DATA.read_text())
    labs = sorted(data['labs'], key=lambda d: (AREAS.index(d['area']) if d['area'] in AREAS else 99, d['pi']))
    n_papers = sum(len(d['recent_papers']) for d in labs)
    n_ind = sum(1 for d in labs if d['industry'])
    areas = [a for a in AREAS if any(d['area'] == a for d in labs)]
    options = ''.join(f'<option value="{e(a)}">{e(a)} ({sum(d["area"] == a for d in labs)})</option>' for a in areas)
    toc = ''.join(f'<a href="#lab-{n}">{e(d["lab_ko"])} <span class="meta">{e(d["pi"])}</span></a>'
                  for n, d in enumerate(labs))
    body = ''.join(lab(n, d) for n, d in enumerate(labs))
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>서울대 기계공학부 연구실 · Lab Atlas</title>
<meta name="description" content="서울대 기계공학부 연구실 {len(labs)}곳의 연구 주제, 최근 논문, 연구 방향, 기업 연관 연구를 출처와 함께 정리했습니다.">
{head('../')}<link rel="stylesheet" href="snu-labs.css"></head><body>
{header('../', 'snu')}
<main class="wrap snu-page"><div class="intro">
<h1>서울대 기계공학부 연구실</h1>
<p class="lede">연구실마다 최근 논문으로 본 연구 주제와 방향, 기업과 함께한 연구를 정리했습니다. {e(data['collected_at'])} 기준 조사입니다.</p>
<div class="stats"><span><b>{len(labs)}</b>개 연구실</span><span><b>{n_papers}</b>편 최근 논문</span><span><b>{n_ind}</b>곳 기업 연계 확인</span></div>
</div>
<details class="method"><summary>조사 기준과 한계</summary><ol>
<li>대상: {e(data['scope'])}. 명예·객원·겸임 교수는 넣지 않았습니다.</li>
<li>최근 논문: 연구실 논문 목록을 먼저 보고, 없으면 OpenAlex 기록 중 교수 분야와 맞고 다른 출처로 저자가 확인되는 것을 골랐습니다. 동명이인 논문은 뺐습니다. 대략 2024~2026년 논문 4~6편이며 전체 목록이 아닙니다.</li>
<li>기업 연관 연구: 연구실 홈페이지의 과제·후원·뉴스, 대학 보도자료와 언론 기사, 논문 공저자 소속에서 직접 확인한 것만 적었습니다. 학생 장학 지원이나 교수 개인 경력은 조사 메모에만 남겼습니다. 기업 과제는 공개하지 않는 경우가 많아, 비어 있어도 협력이 없다는 뜻은 아닙니다.</li>
<li>요약과 연구 방향은 논문 제목·초록과 연구실 소개를 바탕으로 이 조사에서 쓴 해석입니다.</li>
</ol><p><a href="labs.json" download>조사 데이터 JSON</a></p></details>
<div class="filters"><label for="search">연구실·교수·주제·기업 검색<input id="search" type="search" placeholder="수소, SLAM, 현대자동차…"></label>
<label for="area">분야<select id="area"><option value="all">전체</option>{options}</select></label>
<label for="industry">기업 연계<select id="industry"><option value="all">전체</option><option value="yes">있음</option><option value="no">찾지 못함</option></select></label>
</div>
<p id="count" role="status" aria-live="polite">{len(labs)}개 연구실 표시</p>
<details class="contents"><summary>연구실 바로가기</summary><div>{toc}</div></details>
<div id="labs">{body}</div>
<p id="empty" class="empty" hidden>조건에 맞는 연구실이 없습니다.</p>
</main>
<footer><div class="wrap">연구실 목록 출처: <a href="{e(data['roster_source'])}" rel="noreferrer">서울대 기계공학부 교수진</a>. 각 항목의 출처는 연구실 카드의 조사 메모에 있습니다.</div></footer>
<script src="snu-labs.js"></script>
</body></html>
'''


def main():
    html = build()
    if '--check' in sys.argv:
        assert OUT.read_text() == html, 'site/snu-labs/index.html is stale; run scripts/build_snu_labs.py'
        assert JSON_OUT.read_text() == DATA.read_text(), 'site/snu-labs/labs.json is stale; run scripts/build_snu_labs.py'
        print('snu-labs page up to date')
    else:
        OUT.write_text(html)
        JSON_OUT.write_text(DATA.read_text())
        print(f'wrote {OUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
