"""Check the allowlisted publication package, asset links, hashes and exclusions."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import hashlib
import json
import posixpath
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
release = Path(sys.argv[1]) if len(sys.argv)>1 else sorted((ROOT/'dist').glob('procurement-*'))[-1]
if release.suffix == '.zip': release=release.with_suffix('')
public=release/'public'
manifest=json.loads((release/'manifest.json').read_text(encoding='utf-8'))
for name,digest in manifest.items():
    assert hashlib.sha256((public/name).read_bytes()).hexdigest()==digest, name
for excluded in ['.git','.agent','docs','New draft','_archive','info.txt','marketing.txt','zakupki','agent','base.html']:
    assert not (public/excluded).exists(), excluded

class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[];self.ids=set()
    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if 'id' in data:
            assert data['id'] not in self.ids, data['id']
            self.ids.add(data['id'])
        for attr in ['href','src']:
            if attr in data: self.links.append(data[attr])

for file in public.rglob('*.html'):
    parser=Links();parser.feed(file.read_text(encoding='utf-8'))
    base='/'+file.relative_to(public).as_posix()
    for link in parser.links:
        url=urlsplit(link)
        if url.scheme or url.netloc: continue
        if not url.path:
            if url.fragment: assert unquote(url.fragment) in parser.ids, (base,link)
            continue
        target=posixpath.normpath(posixpath.join(posixpath.dirname(base),unquote(url.path)))
        if url.path.endswith('/'): target+='/' if not target.endswith('/') else ''
        local=public/target.lstrip('/')
        if local.is_dir(): local=local/'index.html'
        assert local.is_file(), (base,link,str(local))
from urllib.robotparser import RobotFileParser
import re

robots=RobotFileParser()
robots.parse((public/'robots.txt').read_text(encoding='utf8').splitlines())
assert robots.site_maps()==['https://iirest.ru/sitemap.xml']
urls={node.text for node in ET.parse(public/'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
assert urls=={'https://iirest.ru/'}
for bot in ['Yandex','Googlebot','OAI-SearchBot','GPTBot','ChatGPT-User','PerplexityBot']:
    assert all(robots.can_fetch(bot,url) for url in urls)
    for path in ['agent/', 'zakupki/', 'brandbook/', 'llms.txt', 'llms-en.txt', 'assets/landing/procurement-og.png']:
        assert robots.can_fetch(bot,'https://iirest.ru/'+path), (bot,path)
home=(public/'index.html').read_text(encoding='utf8')
parser=Links()
parser.feed(home)
for name in ['llms.txt','llms-en.txt']:
    guide=(public/name).read_text(encoding='utf8')
    assert '/'+name in parser.links
    for link in re.findall(r'\]\((https://iirest\.ru/[^)]*)\)',guide):
        target=urlsplit(link)
        assert link in urls or (public/target.path.lstrip('/')).is_file() or (target.path=='/' and target.fragment in parser.ids), link
for name in ['index.html','llms.txt','llms-en.txt']:
    assert not re.search(r'/(agent|zakupki)(?:/|[?#"]|$)|ИИ-аналитик|AI analyst|\bSaaS\b', (public/name).read_text(encoding='utf8'), re.I), name
service=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',home,re.S)[1])
assert service['@type']=='Service' and service['url'] in urls
assert service['mainEntityOfPage']['isPartOf']['publisher']['@id']==service['provider']['@id']
assert f'<meta name="description" content="{service["description"]}">' in home
assert 'content="index,follow' in home and home.count('<h1>')==1
assert 'content="noindex' in (public/'brandbook/index.html').read_text(encoding='utf8')
assert home.count('itemprop="acceptedAnswer"')==home.count('itemprop="mainEntity"')==12
assert 'Verification: 72e9869e3f8ce995' in (public/'yandex_72e9869e3f8ce995.html').read_text()
print('Robots, sitemap, AI guides, structured data and Yandex verification passed')
print(f'Validated {len(manifest)} public files; hashes, local links, duplicate IDs and private exclusions passed')
for path, flow in [('index.html','consultation')]:
    html=(public/path).read_text(encoding='utf-8')
    canonical='https://iirest.ru/'+path.removesuffix('index.html')
    assert f'rel="canonical" href="{canonical}"' in html
    assert f'property="og:url" content="{canonical}"' in html
    assert f'data-form="procurement-{flow}"' in html
    assert canonical in (public/'sitemap.xml').read_text(encoding='utf-8')
    assert (public/'assets/landing'/'procurement-og.png').is_file()
conf=(release/'nginx-procurement.conf.example').read_text()
assert 'location = /agent { return 410; }' in conf
assert 'location ^~ /agent/ { return 410; }' in conf
for path in ['/index.html','/zakupki','/zakupki/','/zakupki/index.html']:
    assert 'location = '+path+' { return 301 /$is_args$args; }' in conf
assert not (public/'audit').exists()
assert 'data-cta="audit"' in html and 'type="file"' not in html
for path in ['/audit', '/audit/', '/audit/index.html']:
    assert 'location = '+path+' { return 301 "/$is_args$args#audit"; }' in conf
print('Landing metadata, forms and audit redirect configuration passed')

assert (public/'brandbook/index.html').read_bytes()==(ROOT/'docs/brand/iiRest-Fold/index.html').read_bytes()
assert '/assets/landing/iirest.svg' in html and '/assets/css/landing.css' in html
assert not (public/'contact').exists()
assert 'id="contacts"' in html and '/contact/' not in html
for path in ['/contact', '/contact/', '/contact/index.html']:
    assert 'location = '+path+' { return 301 "/$is_args$args#contacts"; }' in conf
print('Fold brandbook and shared page assets passed')
