"""Shared static shell used by every Lab Atlas page and page generator."""


def head(root=''):
    return f'''<link rel="preload" href="{root}assets/fonts/Geist-Variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<script src="{root}assets/theme.js"></script>
<link rel="stylesheet" href="{root}assets/design.css">
<script src="{root}assets/site.js" defer></script>'''


def header(root='', active='atlas'):
    links = [('atlas', '', '연구 아틀라스'), ('papers', 'forfuturescientist/', '논문 읽기'),
             ('ai', 'ai-conferences/', 'AI 학회'),
             ('mechanical', 'mechanical-conferences/', '기계공학 학회'), ('venues', 'venue-review/', '학회·저널'),
             ('snu', 'snu-labs/', '서울대 연구실'),
             ('trend', 'trend.html', '연구 트렌드')]
    nav = ''.join(f'<a href="{root}{path or "./"}"{" aria-current=page" if key == active else ""}>{label}</a>'
                  for key, path, label in links)
    return f'''<header class="atlas-header"><div class="atlas-shell">
<a class="atlas-brand" href="{root or './'}">Lab Atlas</a>
<nav class="atlas-nav" aria-label="주 메뉴">{nav}</nav>
<button class="atlas-theme" id="site-theme" type="button" aria-label="화면 테마 전환"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M20.9 13A9 9 0 0 1 11 3.1 9 9 0 1 0 20.9 13Z"/></svg></button>
</div></header>'''
