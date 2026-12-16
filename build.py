from readmes import readme, AUTH
from papers import papers as render_papers, KATEX, LOCAL as PAPERS
from html import escape as esc
from pathlib import Path
from subprocess import check_output
import json, re

base = 'https://nickroci.github.io/'
out = Path('public')
out.mkdir(exist_ok=True)
repos = {}
page = 1
while True:
    batch = json.loads(check_output(['curl','-fsSL','--retry','3',*AUTH,
        f'https://api.github.com/users/nickroci/repos?type=owner&per_page=100&page={page}']))
    for r in batch:
        if r['visibility']=='public' and not r['private'] and r['owner']['login']=='nickroci':
            name = r['name']
            assert re.fullmatch(r'[A-Za-z0-9_.-]+', name) and name not in ('.','..')
            repos[name] = r
    if len(batch)<100:
        break
    page += 1
assert repos.pop('nickroci.github.io')
fallback = {
 'TurboGears2Frozen':'A Python dependency package for consistent TurboGears 2 installations across projects.',
 'tgext.djangoforms':'An extension for using Django forms in TurboGears applications.',
 'esp32-s2-sunset':'A CircuitPython project for the ESP32-S2 using Wi-Fi, a real-time clock and sleep alarms.',
}
urls = [base]
FEATURED = 'owf-research'
TITLES = {FEATURED: 'owf-research: one-way functions and provability in True₀, in Lean 4'}
def render(path, title, summary, body, head=''):
    folder = out / path
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'index.html').write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · Nicholas Holden</title><link rel="canonical" href="{base}{path}">
<meta name="description" content="{esc(summary)}"><link rel="stylesheet" href="/style.css">{head}
<header><a href="/">Nicholas Holden</a><a href="https://github.com/nickroci">GitHub ↗</a></header>
<main>{body}</main><footer><a href="https://github.com/nickroci/nickroci.github.io">Directory source ↗</a> · Updated daily</footer></html>""")

rows = []
for name,r in sorted(repos.items(),key=lambda item:(item[0]==FEATURED,item[1]['pushed_at']),reverse=True):
    path = 'owf-research/' if name=='owf-research' else f'projects/{name}/'
    urls.append(base+path)
    desc = r['description']
    if not desc or desc==name:
        desc = fallback.get(name, f'Public GitHub repository for {name}.')
    title = TITLES.get(name, name)
    papers = f'<p><a href="{PAPERS}">Research papers →</a></p>' if name==FEATURED else ''
    info = ' · '.join(filter(None,['Featured' if name==FEATURED else '','Fork' if r['fork'] else 'Project',r['language'],'Archived' if r['archived'] else '',r['pushed_at'][:10]]))
    rows.append(f'<article><small>{esc(info)}</small><h2><a href="/{path}">{esc(title)} →</a></h2><p>{esc(desc)}</p>{papers}</article>')
    url = 'https://github.com/nickroci/'+name
    content = readme(r)
    print(name, 'README' if content else 'summary')
    if name==FEATURED and content:
        # Point the README's links into papers/ at the rendered pages on this site.
        content = re.sub(r'https://github\.com/nickroci/owf-research/(?:blob|tree)/[^/"]+/papers(?:/README\.md|/)?(?=["#])', PAPERS, content)
        content = re.sub(r'https://github\.com/nickroci/owf-research/blob/[^/"]+/papers/([A-Za-z0-9_-]+)\.md(?=["#])', PAPERS+r'\1/', content)
    if content:
        callout = f'''<aside><small>Start here</small><h2><a href="{PAPERS}">Research papers →</a></h2>
        <p>Drafts on one-way functions, meta-complexity and circuit-complexity barriers, each with its review status.</p></aside>''' if name==FEATURED else ''
        render(path,title,desc,f'''<nav><a href="/">← All projects</a>
        <a href="{url}">{name} on GitHub ↗</a></nav>
        {callout}<div class="readme">{content}</div>''')
    if name==FEATURED:
        for slug,(ptitle,html) in render_papers(r).items():
            ppath = f'{FEATURED}/papers/' + (f'{slug}/' if slug else '')
            urls.append(base+ppath)
            up = f'<a href="{PAPERS}">← All papers</a>' if slug else f'<a href="/{FEATURED}/">← {FEATURED}</a>'
            render(ppath, ptitle, desc, f'''<nav>{up}
            <a href="https://github.com/nickroci/{FEATURED}/blob/{r['default_branch']}/papers/{slug+'.md' if slug else 'README.md'}">Source on GitHub ↗</a></nav>
            <div class="readme paper">{html}</div>''', KATEX)
    else:
        topics = ' · '.join(map(esc,r['topics']))
        render(path,name,desc,f"""<a href="/">← All projects</a><h1>{name}</h1><p>{esc(desc)}</p>
        <p><small>{topics}</small></p><article>{'Fork' if r['fork'] else 'Repository'} · Last push {r['pushed_at'][:10]} · Created {r['created_at'][:10]}
        <p>{esc(r['language'] or 'Source')} · {r['stargazers_count']} stars · {r['forks_count']} forks</p>
        <a href="{url}">View repository ↗</a> &nbsp; <a href="{url}/commits">Commit history ↗</a></article>""")
summary = 'Public repositories and forks by Nicholas Holden, covering formal proofs in Lean, coding agents, web development and embedded systems.'
render('', 'Projects and research',summary,f"""<small>Public repositories / {len(rows):02}</small>
<h1>Projects and research</h1><p>Formal proofs, coding tools and experiments, ordered by latest push.</p>
<input type="search" aria-label="Filter projects" placeholder="Filter by project, language or topic">
<section>{''.join(rows)}</section><p id="empty" hidden>No matching projects.</p>
<script>document.querySelector('input').oninput=function(){{
for(const row of document.querySelectorAll('article'))row.hidden=!row.textContent.toLowerCase().includes(this.value.trim().toLowerCase());
document.getElementById('empty').hidden=!!document.querySelector('article:not([hidden])');
}}</script>""")
(out/'style.css').write_text(Path('style.css').read_text())
(out/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{u}</loc></url>' for u in urls)+'</urlset>')
(out/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n')
file='googled1fee0610591f5b1.html'
(out/file).write_text('google-site-verification: '+file)
print(len(rows),'public projects')

if 'owf-research' in repos:
    owf = out/'owf-research'
    (owf/file).write_bytes((out/file).read_bytes())
    (owf/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{u}</loc></url>' for u in urls if u.startswith(base+'owf-research/'))+'</urlset>')
    (owf/'style.css').write_bytes((out/'style.css').read_bytes())
