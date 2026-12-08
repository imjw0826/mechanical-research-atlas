#!/usr/bin/env python3
"""Archive the publisher-deposited ASME paper census, with auditable exclusions.

Public Crossref metadata supplies author abstracts, not generated descriptions.
The separately verified publisher TOCs are the completeness boundary. Programs,
unpublished abstracts, workshops and upcoming submission calls are not proceedings.
"""
import argparse
from collections import Counter
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

from ai_conferences import excerpt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/mechanical-conferences'
OUT = ROOT / 'site/mechanical-conferences/data'
AS_OF = '2026-12-08'
VENUES = [
    dict(slug='idetc', name='IDETC/CIE', series='IDETC-CIE', event='IDETC-CIE2025', year=2025,
         full_name='International Design Engineering Technical Conferences and Computers and Information in Engineering Conference', default='design'),
    dict(slug='imece', name='IMECE', series='IMECE', event='IMECE2025', year=2025,
         full_name='International Mechanical Engineering Congress and Exposition', default='general'),
    dict(slug='turbo-expo', name='Turbo Expo', series='GT', event='GT2026', year=2026,
         full_name='ASME Turbo Expo: Turbomachinery Technical Conference and Exposition', default='energy'),
    dict(slug='msec', name='MSEC', series='MSEC', event='MSEC2026', year=2026,
         full_name='International Manufacturing Science and Engineering Conference', default='manufacturing'),
    dict(slug='omae', name='OMAE', series='OMAE', event='OMAE2026', year=2026,
         full_name='International Conference on Ocean, Offshore and Arctic Engineering', default='marine'),
    dict(slug='fedsm', name='FEDSM', series='FEDSM', event='FEDSM2026', year=2026,
         full_name='Fluids Engineering Division Summer Meeting', default='fluids'),
]
CATEGORIES = [
    ('design', '설계·최적화·메커니즘'), ('manufacturing', '제조·생산·적층제조'),
    ('dynamics', '고체역학·진동·구조'), ('fluids', '유체역학·공력·다상유동'),
    ('thermal', '열전달·냉각·열관리'), ('energy', '에너지·연소·터보기계'),
    ('materials', '재료·복합재·표면'), ('control', '로봇·제어·메카트로닉스'),
    ('marine', '해양·해양구조·극지'), ('bio', '바이오·의공학'),
    ('computing', '계산·데이터·계측'), ('general', '교육·융합·기타'),
]
# Apply specific physical topics before generic computational vocabulary.
RULES = [
    ('bio', r'\b(bio(?:mechanic|medical|mimetic|inspir)|tissue|cellular|prosthe|orthop|blood|arter|cardi|rehabilitat|patient|surgical|implant)'),
    ('manufacturing', r'\b(manufactur|machining|milling|cutting tool|additive|3d print|printing|laser powder|weld|forming|toolpath|sinter|deposition|surface finish)'),
    ('thermal', r'\b(heat transfer|heat exchang|thermal manag|cooling|film cool|heat sink|thermal conduct|heat flux|boiling|condens|refriger|thermoelectric|heat pump|thermophotovoltaic)'),
    ('control', r'\b(robot|control|actuat|mechatronic|autonom|manipulat|exoskeleton|kinematic|trajectory|tracking|reinforcement learning)'),
    ('dynamics', r'\b(vibrat|rotordynamic|rotor dynamic|fatigue|fracture|buckling|elastic|structural|stress|strain|damage|crack|seismic|modal|resonan|damping|stiffness|plasticity|impact load)'),
    ('materials', r'\b(material|composite|alloy|microstructur|metamaterial|coating|corrosion|tribolog|wear|lubricat|ceramic|polymer|adhesi)'),
    ('energy', r'\b(combust|fuel|hydrogen|ammonia|decarbon|emission|power cycle|power plant|gas turbine|steam turbine|wind turbine|energy storage|battery|batteries|electroly|carbon capture|sustainable energy)'),
    ('fluids', r'\b(flow|fluid|turbulen|aerodyn|airfoil|aerofoil|cavitat|vortex|vortices|boundary layer|multiphase|droplet|bubble|nozzle|hydrodyn|compressor|diffuser|wake|cfd)'),
    ('marine', r'\b(ocean|offshore|marine|mooring|wave|ship|vessel|arctic|iceberg|sea ice|subsea|riser|hull|floating|anchor|seabed)'),
    ('design', r'\b(design|optimi[sz]|topolog|mechanism|linkage|origami|gear|cad\b|product|configuration)'),
    ('computing', r'\b(machine learning|neural|deep learning|data.driven|digital twin|sensor|measurement|uncertainty|surrogate|finite element|computational|simulation|numerical|identification)'),
    ('general', r'\b(education|teaching|student|curriculum|pedagog|course|outreach)'),
]


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.in_title = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'jats:title':
            self.in_title += 1
        if tag.endswith((':p', ':sec')) or tag in {'p', 'br'}:
            self.parts.append(' ')

    def handle_endtag(self, tag):
        if tag == 'jats:title':
            self.in_title -= 1
        if tag.endswith((':p', ':sec')) or tag in {'p', 'br'}:
            self.parts.append(' ')

    def handle_data(self, value):
        if not self.in_title:
            self.parts.append(value)


def plain(value):
    parser = PlainText()
    parser.feed(value or '')
    # Crossref sometimes double-escapes entities inside JATS.
    return re.sub(r'\s+', ' ', unescape(''.join(parser.parts))).strip()


def category(title, volume, default):
    for text, source in [(title, 'title_rule'), (volume, 'volume_rule')]:
        for key, pattern in RULES:
            if re.search(pattern, text, re.I):
                return key, source
    return default, 'conference_scope'


def exclusion(item):
    title = plain(' '.join(item.get('title', [])))
    if re.fullmatch(r'.*\bFront Matter', title, re.I) or re.search(r'-fm\d*$', item['DOI'], re.I):
        return 'front_matter_not_research_paper'
    return None


def query_url(year):
    end = AS_OF if year == int(AS_OF[:4]) else f'{year}-12-31'
    return ('https://api.crossref.org/works?filter=prefix:10.1115,'
            f'from-pub-date:{year}-01-01,until-pub-date:{end},type:proceedings-article&rows=1000')


def fetch_year(year):
    """Follow the cursor to the empty final page, never stop at the first 1,000."""
    items, cursor, total = [], '*', None
    while True:
        url = query_url(year) + '&cursor=' + quote(cursor, safe='')
        for attempt in range(5):
            try:
                request = Request(url, headers={'User-Agent': 'LabAtlasMechanicalArchive/1.0 (public scholarly metadata)'})
                with urlopen(request, timeout=120) as response:
                    result = json.load(response)['message']
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(3 * (attempt + 1))
        if total is None:
            total = result['total-results']
        assert result['total-results'] == total, 'Registry changed during snapshot: retry collection'
        batch = result['items']
        if not batch:
            break
        items.extend(batch)
        print(f'{year}: {len(items):,}/{total:,} registry records', flush=True)
        new_cursor = result['next-cursor']
        assert new_cursor != cursor, 'Repeated cursor would silently truncate the census'
        cursor = new_cursor
        time.sleep(1)
    assert len(items) == len({p['DOI'].lower() for p in items}) == total
    return items


def compile_venue(venue, items, snapshot):
    selected = [p for p in items if p.get('event', {}).get('acronym') == venue['event']]
    assert selected, venue['event']
    assert len({p['DOI'].lower() for p in selected}) == len(selected)
    papers, excluded, volumes = [], [], {}
    for item in selected:
        doi = item['DOI'].lower()
        volume = plain(' '.join(item['container-title']))
        url = item['resource']['primary']['URL']
        match = re.fullmatch(r'https://asmedigitalcollection.asme.org/([^/]+)/proceedings/([^/]+)/(\d+)/([^/]+)/(\d+)', url)
        assert match and match[1] == venue['series'] and match[2] == venue['event'], url
        volume_id = match[3]
        if volume_id not in volumes:
            volumes[volume_id] = dict(id=volume_id, title=volume,
                url=f'https://asmedigitalcollection.asme.org/{match[1]}/{match[2]}/volume/{volume_id}',
                source_dois=[], paper_dois=[], excluded_dois=[])
        volumes[volume_id]['source_dois'].append(doi)
        reason = exclusion(item)
        if reason:
            excluded.append(dict(doi=doi, title=plain(item['title'][0]), reason=reason, volume_id=volume_id))
            volumes[volume_id]['excluded_dois'].append(doi)
            continue
        title = plain(' '.join(item['title']))
        abstract = plain(item.get('abstract'))
        assert title and abstract, doi
        authors = [' '.join(filter(None, [p.get('given'), p.get('family')])) or p.get('name', '') for p in item.get('author', [])]
        assert authors and all(authors), doi
        summary, kind, truncated = excerpt(abstract)
        cat, cat_source = category(title, volume, venue['default'])
        papers.append(dict(id=doi.split('/')[-1], doi=doi, title=title, authors=authors,
            summary=summary, summary_kind=kind, summary_truncated=truncated,
            category=cat, category_source=cat_source, original_topic=volume,
            volume_id=volume_id, tracks=[volume_id], presentations=[],
            paper_url='https://doi.org/' + doi, program_url=url))
        volumes[volume_id]['paper_dois'].append(doi)
    papers.sort(key=lambda p: (p['title'].casefold(), p['doi']))
    for v in volumes.values():
        for k in ['source_dois', 'paper_dois', 'excluded_dois']:
            v[k].sort()
    coverage = dict(source_records=len(selected), unique_papers=len(papers),
        volumes=len(volumes), excluded_records=excluded,
        missing_source_dois=[], missing_summaries=0,
        categories=dict(Counter(p['category'] for p in papers)),
        summary_types=dict(Counter(p['summary_kind'] for p in papers)))
    return dict(schema_version=1, conference=venue['slug'], name=venue['name'], full_name=venue['full_name'],
        year=venue['year'], event=venue['event'], as_of=AS_OF,
        scope='latest_public_archival_proceedings',
        source_url=f'https://asmedigitalcollection.asme.org/{venue["series"]}',
        snapshot=snapshot, coverage=coverage,
        volumes=sorted(volumes.values(), key=lambda v: int(v['id'])), papers=papers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true', help='Refresh the public registry snapshot')
    args = parser.parse_args()
    cache = SOURCE / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    items, snapshots = [], []
    for year in [2025, 2026]:
        path = cache / f'crossref-{year}.json'
        if args.refresh or not path.exists():
            path.write_text(json.dumps(fetch_year(year), ensure_ascii=False, separators=(',', ':')))
        raw = path.read_bytes()
        batch = json.loads(raw)
        assert len(batch) == len({p['DOI'].lower() for p in batch})
        items.extend(batch)
        snapshots.append(dict(url=query_url(year), records=len(batch), sha256=hashlib.sha256(raw).hexdigest()))
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for venue in VENUES:
        data = compile_venue(venue, items, snapshots)
        path = OUT / f'{venue["slug"]}-{venue["year"]}.json'
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
        entries.append({k: data[k] for k in ['conference', 'name', 'full_name', 'year', 'source_url', 'coverage']})
        print(f'{venue["name"]} {venue["year"]}: {len(data["papers"]):,} papers, {len(data["volumes"])} volumes')
    (OUT / 'manifest.json').write_text(json.dumps(dict(as_of=AS_OF, conferences=entries), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
