from subprocess import check_output
from urllib.parse import urljoin, quote
from bs4 import BeautifulSoup
import nh3
import os

# Authenticated API calls avoid the 60/hour unauthenticated limit on shared runner IPs.
AUTH = ['-H', f"Authorization: Bearer {os.environ['GH_TOKEN']}"] if os.environ.get('GH_TOKEN') else []

def readme(repo):
    name = repo['name']
    endpoint = f'https://api.github.com/repos/nickroci/{name}/readme'
    directories = ['']
    if name == 'tgext.djangoforms':
        directories.append('turbodjangoforms/')
    for directory in directories:
        response = check_output(['curl', '-sSL', '--retry', '3', *AUTH, '-H',
            'Accept: application/vnd.github.html+json', '-w', '%{http_code}',
            (endpoint + '/' + directory).rstrip('/')])
        if response[-3:] == b'404':
            continue
        if response[-3:] != b'200':
            raise RuntimeError(f"{name}: GitHub returned {response[-3:]}")
        soup = BeautifulSoup(response[:-3].decode(), 'html.parser')
        if not soup.get_text(strip=True) and not soup.img:
            continue
        branch = quote(repo['default_branch'], safe='')
        root = f'https://github.com/nickroci/{name}/blob/{branch}/'
        raw = f'https://raw.githubusercontent.com/nickroci/{name}/{branch}/'
        for anchor in soup.select('a.anchor[href^="#"]'):
            anchor.parent['id'] = anchor['href'][1:]
            anchor.decompose()
        for element in soup.select('[id]'):
            element['id'] = element['id'].removeprefix('user-content-')
        for tag, attr, prefix in [('a','href',root), ('img','src',raw)]:
            for item in soup.find_all(tag):
                link = item.get(attr,'')
                if link and not link.startswith('#'):
                    item[attr] = urljoin(prefix if link.startswith('/') else prefix+directory, link.lstrip('/'))
        return nh3.clean(soup.decode_contents(), attributes={**nh3.ALLOWED_ATTRIBUTES,
            '*': {'id','title','dir'}, 'img': {'src','alt','width','height'}})
