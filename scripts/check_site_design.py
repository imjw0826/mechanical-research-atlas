#!/usr/bin/env python3
"""Check that every served HTML page uses the shared shell and real assets."""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote
from site_design import head, header

ROOT = Path(__file__).resolve().parents[1] / 'site'


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'link' and attrs.get('rel') in {'stylesheet', 'preload'}:
            self.urls.append(attrs.get('href', ''))
        if tag == 'script' and attrs.get('src'):
            self.urls.append(attrs['src'])


def main():
    pages = sorted(ROOT.rglob('*.html'))
    for path in pages:
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text()
        prefix = '../' * (len(path.relative_to(ROOT).parts) - 1)
        active = ('papers' if rel.startswith('forfuturescientist/') else
                  'ai' if rel.startswith('ai-conferences/') else
                  'mechanical' if rel.startswith('mechanical-conferences/') else
                  'venues' if rel.startswith('venue-review/') else
                  'snu' if rel.startswith('snu-labs/') else
                  'trend' if rel == 'trend.html' else 'atlas')
        assert head(prefix) in text, f'Stale or missing shared styles: {rel}'
        assert header(prefix, active) in text, f'Stale or missing shared navigation: {rel}'
        assert text.count('class="atlas-header"') == 1, f'Duplicate header: {rel}'
        document_head = text.split('</head>', 1)[0]
        assert 'fonts.googleapis.com' not in document_head, f'Legacy font family: {rel}'
        parser = Assets()
        parser.feed(document_head)
        for url in parser.urls:
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc:
                continue
            asset = (path.parent / unquote(parsed.path)).resolve()
            assert asset.is_file(), f'Missing asset in {rel}: {url}'
        print(f'{rel}: shared shell and assets verified')
    template = (ROOT / 'template.html').read_text()
    index = (ROOT / 'index.html').read_text()
    payload = re.search(r'<script id="data" type="application/json">(.*?)</script>', index, re.S)[1]
    assert template.replace('__DATA__', payload) == index, 'Main page differs from its template'
    print(f'{len(pages)} HTML files verified; main template synchronized')


if __name__ == '__main__':
    main()
