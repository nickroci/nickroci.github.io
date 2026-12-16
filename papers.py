"""Render the owf-research papers folder as site pages, with TeX math typeset by KaTeX."""
from subprocess import check_output
from urllib.parse import urljoin, urlsplit
import json, re
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.footnote import footnote_plugin
import nh3
from readmes import AUTH

REPO = 'owf-research'
LOCAL = f'/{REPO}/papers/'
KATEX = '''<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist/katex.min.css" integrity="sha384-WwGtaC6ywCHxA5cstpj/3+xIZvTez8dq2IcBQaXRkenHZ7FVVq1ZROtURwfbtTlG" crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.19.1/dist/katex.min.js" integrity="sha384-a1WQdjRj162i159OYq041X6I4K8NenkrI09LlPmiHg0YOb7CR+wJOraXwK9abpnE" crossorigin="anonymous"></script>
<script>addEventListener('DOMContentLoaded',()=>{for(const el of document.querySelectorAll('.math'))
katex.render(el.textContent,el,{displayMode:el.tagName==='DIV',throwOnError:false})})</script>'''

md = (MarkdownIt('commonmark', {'html': False}).enable('table').enable('strikethrough')
      .use(dollarmath_plugin, double_inline=True).use(footnote_plugin)
      .use(anchors_plugin, max_level=4))

def fetch(url):
    return check_output(['curl', '-fsSL', '--retry', '3', *AUTH, url])

def papers(repo):
    """Return {slug: (title, html)} for the papers README and every paper it links to."""
    branch = repo['default_branch']
    raw = f'https://raw.githubusercontent.com/nickroci/{REPO}/{branch}/'
    blob = f'https://github.com/nickroci/{REPO}/blob/{branch}/'
    index = fetch(raw + 'papers/README.md').decode()
    linked = set(re.findall(r'\]\(([A-Za-z0-9_-]+)\.md[)#]', index))
    sources = {'': index}
    for slug in sorted(linked):
        sources[slug] = fetch(raw + f'papers/{slug}.md').decode()

    def relink(href):
        if href.startswith('#') or urlsplit(href).scheme:
            return href
        target = urlsplit(urljoin(f'https://x/papers/', href))
        stem = target.path.removeprefix('/papers/').removesuffix('.md')
        frag = '#' + target.fragment if target.fragment else ''
        if target.path in ('/papers/', '/papers/README.md'):
            return LOCAL + frag
        if target.path.startswith('/papers/') and stem in linked:
            return f'{LOCAL}{stem}/{frag}'
        return urljoin(blob, target.path.lstrip('/')) + frag

    pages = {}
    for slug, text in sources.items():
        soup = BeautifulSoup(md.render(text), 'html.parser')
        for a in soup.find_all('a', href=True):
            a['href'] = relink(a['href'])
        for img in soup.find_all('img', src=True):
            if not urlsplit(img['src']).scheme:
                img['src'] = urljoin(raw + 'papers/', img['src'])
        heading = soup.find('h1')
        title = heading.get_text(' ', strip=True) if heading else 'Research papers'
        html = nh3.clean(soup.decode_contents(), attributes={**nh3.ALLOWED_ATTRIBUTES,
            '*': {'id', 'title'}, 'span': {'class'}, 'div': {'class'},
            'img': {'src', 'alt', 'width', 'height'}, 'th': {'style'}, 'td': {'style'}})
        pages[slug] = (title, html)
    return pages
