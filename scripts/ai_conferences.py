#!/usr/bin/env python3
"""Collect the complete official Papers indexes, reconcile events, and annotate.

No model/API key is used. One-line English descriptions are verbatim author
TL;DRs where supplied, otherwise bounded contribution-sentence excerpts.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VENUES = {
    'neurips': {'name': 'NeurIPS', 'domain': 'neurips.cc', 'full_name': 'Conference on Neural Information Processing Systems'},
    'icml': {'name': 'ICML', 'domain': 'icml.cc', 'full_name': 'International Conference on Machine Learning'},
    'iclr': {'name': 'ICLR', 'domain': 'iclr.cc', 'full_name': 'International Conference on Learning Representations'},
}
CATEGORIES = [
    ('language', '언어·LLM·에이전트'), ('vision', '비전·멀티모달'),
    ('generative', '생성모델'), ('rl', '강화학습·로봇'),
    ('theory', '이론·최적화'), ('learning', '학습방법·표현학습'),
    ('trust', '신뢰성·안전·사회'), ('science', '과학·의료 응용'),
    ('data', '데이터·평가·시스템'), ('applications', '기타 응용·시계열'),
    ('other', '기타·분야 미기재'),
]
TRACKS = {'main': '본 학회', 'datasets': '데이터셋·평가', 'position': '포지션 페이퍼',
          'journal': '저널 연계', 'reproducibility': '재현성'}


def normalized_title(title):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', title)).strip().casefold()


def clean(value):
    value = unescape(str(value or ''))
    value = re.sub(r'</?(?:p|br|strong|em|b|i|sup|sub|a|span)(?:\s[^>]*)?/?>', ' ', value, flags=re.I)
    return re.sub(r'\s+', ' ', value).strip()


def track(event):
    source = (event.get('sourceurl') or '').lower()
    kind = (event.get('event_type') or '').lower()
    if 'position' in source:
        return 'position'
    if 'datasets' in source:
        return 'datasets'
    if 'mlrc' in source:
        return 'reproducibility'
    if any(s in source for s in ['tmlr', 'jmlr', 'ann-stats', 'journal-track']) or 'journal' in kind:
        return 'journal'
    return 'main'


def exclusion(event):
    kind = (event.get('event_type') or '').lower()
    if 'blog' in kind:
        return 'blog_post_not_paper'
    if 'bridging the future' in kind:
        return 'outreach_poster_not_paper'
    if not event.get('authors') and event.get('name') == 'Oral Presentations':
        return 'session_heading_not_paper'
    if event.get('decision') and 'accept' not in event['decision'].lower():
        return 'not_accepted'
    return None


def publication_key(event):
    value = event.get('paper_url') or ''
    if not value.startswith(('https://', 'http://')):
        return None
    parsed = urlparse(value)
    if parsed.netloc == 'openreview.net':
        forum = parse_qs(parsed.query).get('id', [''])[0]
        if not forum or re.match(r'\d{4}-Oral-', forum):
            return None  # Program-only aliases, not actual OpenReview forum IDs.
    return value.rstrip('/')


def reconcile(events):
    """Union real publication links and exact titles with shared authors.

    Do not use uid or submission numbers: these are not globally unique in the
    official export. Every input event is either retained in a paper or excluded
    with a reason; duplicate presentations remain in event_ids/presentations.
    """
    included = [p for p in events if not exclusion(p)]
    excluded = [{'event_id': p['id'], 'title': p['name'], 'reason': exclusion(p)}
                for p in events if exclusion(p)]
    parent = list(range(len(included)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        parent[find(j)] = find(i)

    by_link, by_title = {}, defaultdict(list)
    for i, paper in enumerate(included):
        key = publication_key(paper)
        if key:
            if key in by_link:
                union(i, by_link[key])
            by_link[key] = i
        title = normalized_title(paper['name'])
        authors = {normalized_title(a['fullname']) for a in paper['authors']}
        for j in by_title[title]:
            previous = {normalized_title(a['fullname']) for a in included[j]['authors']}
            if authors & previous:
                union(i, j)
            else:
                raise ValueError(f'Ambiguous equal title; manual review required: {title}')
        by_title[title].append(i)
    groups = defaultdict(list)
    for i, paper in enumerate(included):
        groups[find(i)].append(paper)
    return list(groups.values()), excluded


def category(topic, title):
    """Map the organizer's taxonomy first, use title rules only when absent."""
    value = (topic or '').casefold()
    if value:
        if any(s in value for s in ['language', 'speech', 'dialog', 'large language', 'foundation model']):
            return 'language', 'official_topic'
        if any(s in value for s in ['generative', 'autoencoder', 'image and video generation']):
            return 'generative', 'official_topic'
        if any(s in value for s in ['reinforcement', 'robotics']):
            return 'rl', 'official_topic'
        if any(s in value for s in ['computer vision', 'multimodal']):
            return 'vision', 'official_topic'
        if any(s in value for s in ['social aspects', 'robustness', 'interpretability', 'privacy', 'safety']):
            return 'trust', 'official_topic'
        if any(s in value for s in ['optimization', 'theory', 'probabilistic']):
            return 'theory', 'official_topic'
        if any(s in value for s in ['health', 'medicine', 'chemistry', 'physics', 'earth sciences', 'genetics', 'cell biology', 'neuroscience', 'climate']):
            return 'science', 'official_topic'
        if any(s in value for s in ['data-centric', 'evaluation', 'systems']):
            return 'data', 'official_topic'
        if value.startswith(('deep learning', 'general machine learning')):
            return 'learning', 'official_topic'
        if value.startswith('applications'):
            return 'applications', 'official_topic'
    rules = [
        ('trust', r'\b(fairness|privacy|jailbreak|backdoor|unlearning|alignment|safety|security|watermark|interpretability|copyright)\b'),
        ('rl', r'\b(robot\w*|reinforcement learning|bandits?|policy gradient|locomotion|manipulation)\b'),
        ('generative', r'\b(diffusion|flow matching|generative|image generation|video generation)\b'),
        ('language', r'\b(llms?|language models?|agents?|text|reasoning|speech|dialogue|retrieval.augmented)\b'),
        ('vision', r'\b(vision|visual|image|video|3d|point cloud|multimodal|segmentation)\b'),
        ('science', r'\b(molecular|molecule|protein|drug|medical|clinical|health|physics|neural operator|pde|climate|brain|chemical|biology)\b'),
        ('theory', r'\b(convergence|regret|theorem|optimality|bounds?|optimization|bayesian|markov|monte carlo)\b'),
        ('data', r'\b(benchmark|dataset|evaluation|compression|quantization|pruning|efficient|distributed|federated)\b'),
        ('applications', r'\b(time.series|forecasting|recommendation|traffic|anomaly detection)\b'),
        ('learning', r'\b(learning|representation|neural network|transformer|graph|causal|classification)\b'),
    ]
    for name, pattern in rules:
        if re.search(pattern, title, re.I):
            return name, 'title_rule'
    return 'other', 'unclassified'


def excerpt(abstract, tldr=None):
    text = clean(tldr or abstract).replace('**', '').replace('__', '')
    if not text:
        raise ValueError('Missing author abstract: do not invent a summary')
    if tldr:
        selected, kind = text, 'author_tldr'
    else:
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z"(])', text)
        contribution_patterns = [
            r'\b(we (?:propose|introduce|present|develop|establish|design|derive|formulate|model)|this (?:paper|work|study) (?:proposes|introduces|presents|develops))\b',
            r'\bwe (?:study|investigate|analy[sz]e|characteri[sz]e|demonstrate|prove|show|provide|identify|reveal|offer)\b',
            r'\b(this (?:paper|work|study) (?:studies|investigates|examines|explores|addresses)|our (?:method|framework|approach|model))\b',
        ]
        selected = sentences[0]
        for pattern in contribution_patterns:
            match = next((s for s in sentences if re.search(pattern, s, re.I)), None)
            if match:
                selected = match
                break
        kind = 'abstract_excerpt'
    words = selected.split()
    truncated = len(words) > 55
    if truncated:
        selected = ' '.join(words[:55]).rstrip('.,;:') + '…'
    return selected, kind, truncated


def compile_venue(slug, year, events, abstracts, download_html, as_of, sources):
    groups, excluded = reconcile(events)
    papers = []
    for group in groups:
        # A poster is usually the canonical submission, whereas an oral can
        # carry an alias link, shortened title, or different source number.
        group.sort(key=lambda p: (p['eventtype'] != 'Poster', not bool(publication_key(p)), p['id']))
        primary = group[0]
        abstract_event = next((p for p in group if abstracts.get(str(p['id']))), None)
        if not abstract_event:
            raise ValueError(f'No abstract for {slug}: {primary["name"]}')
        tldr = next((p.get('tldr') or p.get('tl_dr') for p in group if p.get('tldr') or p.get('tl_dr')), None)
        summary, summary_kind, truncated = excerpt(abstracts[str(abstract_event['id'])], tldr)
        original_topic = next((p.get('topic') for p in group if p.get('topic')), None)
        cat, cat_source = category(original_topic, primary['name'])
        tracks = sorted({track(p) for p in group})
        poster_url = urljoin('https://' + VENUES[slug]['domain'], primary['virtualsite_url'])
        paper_url = next((p['paper_url'] for p in group if publication_key(p)), poster_url)
        papers.append({
            'id': str(primary['id']), 'title': clean(primary['name']),
            'authors': [a['fullname'] for a in primary['authors']],
            'summary': summary, 'summary_kind': summary_kind, 'summary_truncated': truncated,
            'abstract_event_id': abstract_event['id'], 'category': cat,
            'category_source': cat_source, 'original_topic': original_topic,
            'tracks': tracks, 'presentations': sorted({p['eventtype'] for p in group}),
            'decision': primary.get('decision'), 'paper_url': paper_url, 'program_url': poster_url,
            'event_ids': sorted(p['id'] for p in group),
            'title_variants': sorted({clean(p['name']) for p in group}),
        })
    papers.sort(key=lambda p: normalized_title(p['title']))
    # The independent Downloads HTML contains all poster events (and excludes
    # oral events by design). Preserve any differences instead of hiding them.
    download_ids = {int(m[0]) for m in re.findall(r'/virtual/\d+/poster/(\d+)" class="(Poster)"', download_html)}
    poster_ids = {p['id'] for p in events if p['eventtype'] == 'Poster'}
    covered = [i for p in papers for i in p['event_ids']]
    excluded_ids = {p['event_id'] for p in excluded}
    assert len(covered) == len(set(covered)), 'An event is assigned twice'
    assert set(covered) | excluded_ids == {p['id'] for p in events}, 'Missing source event'
    assert set(covered).isdisjoint(excluded_ids)
    assert download_ids <= poster_ids, 'Downloads contains papers absent from program; reconcile before publish'
    assert sum(Counter(p['category'] for p in papers).values()) == len(papers)
    return {
        'schema_version': 1, 'conference': slug, **VENUES[slug], 'year': year, 'as_of': as_of,
        'scope': 'All research-paper entries in the official public Papers index; duplicate oral/poster events merged. Main, datasets/evaluations, position, journal and reproducibility tracks included where listed. Workshops, blog posts, outreach and session headings excluded.',
        'sources': sources,
        'coverage': {
            'raw_events': len(events), 'unique_papers': len(papers), 'represented_events': len(covered),
            'merged_presentations': len(covered) - len(papers),
            'excluded_events': excluded, 'download_poster_count': len(download_ids),
            'program_poster_count': len(poster_ids),
            'program_only_poster_ids': sorted(poster_ids - download_ids),
            'missing_source_event_ids': [], 'missing_summaries': 0,
            'categories': dict(Counter(p['category'] for p in papers)),
            'tracks': dict(Counter(t for p in papers for t in p['tracks'])),
            'summary_kinds': dict(Counter(p['summary_kind'] for p in papers)),
            'category_sources': dict(Counter(p['category_source'] for p in papers)),
        },
        'papers': papers,
    }


def download(url, path, refresh=False):
    if path.exists() and not refresh:
        return path.read_bytes()
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'LabAtlas-PaperIndex/1.0'}), timeout=120) as response:
                body = response.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            return body
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, default=2026)
    parser.add_argument('--as-of', default='2026-12-07')
    parser.add_argument('--cache-dir', type=Path, default=ROOT / 'data/ai-conferences/.cache')
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    jobs = []
    for slug, venue in VENUES.items():
        for kind in ['orals-posters', 'abstracts', 'downloads']:
            url = f'https://{venue["domain"]}/Downloads/{args.year}' if kind == 'downloads' else f'https://{venue["domain"]}/static/virtual/data/{slug}-{args.year}-{kind}.json'
            jobs.append((slug, kind, url))

    def fetch(job):
        slug, kind, url = job
        suffix = 'html' if kind == 'downloads' else 'json'
        body = download(url, args.cache_dir / f'{slug}-{args.year}-{kind}.{suffix}', args.refresh)
        return slug, kind, body, {'url': url, 'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}

    fetched, provenance = defaultdict(dict), defaultdict(dict)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for slug, kind, body, source in pool.map(fetch, jobs):
            fetched[slug][kind] = body
            provenance[slug][kind] = source
    out = ROOT / 'site/ai-conferences/data'
    out.mkdir(parents=True, exist_ok=True)
    manifest = {'as_of': args.as_of, 'year': args.year, 'categories': CATEGORIES,
                'tracks': TRACKS, 'conferences': []}
    for slug in VENUES:
        raw = json.loads(fetched[slug]['orals-posters'])
        assert raw['count'] == len(raw['results']) and not raw.get('next'), 'Truncated official source'
        assert len({p['id'] for p in raw['results']}) == len(raw['results']), 'Duplicate event IDs'
        corpus = compile_venue(slug, args.year, raw['results'], json.loads(fetched[slug]['abstracts']),
                               fetched[slug]['downloads'].decode(), args.as_of, provenance[slug])
        target = out / f'{slug}-{args.year}.json'
        target.write_text(json.dumps(corpus, ensure_ascii=False, separators=(',', ':')) + '\n')
        manifest['conferences'].append({k: v for k, v in corpus.items() if k != 'papers'})
        print(f'{slug}: {len(corpus["papers"]):,} papers; {corpus["coverage"]["raw_events"]:,} events reconciled')
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
