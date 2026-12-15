"""Build a new allowlisted release directory; never copy the working tree wholesale."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
release = ROOT / 'dist' / ('procurement-' + stamp)
public = release / 'public'
public.mkdir(parents=True, exist_ok=False)
files = [
    'index.html', 'audit/index.html', 'contact/index.html', 'brandbook/index.html', 'site.css',
    'logo.svg', 'favicon.svg', 'favicon.ico', 'favicon.png',
    'robots.txt', 'sitemap.xml', 'llms.txt', 'llms-en.txt', 'yandex_72e9869e3f8ce995.html',
    'hero-dashboard-780.webp', 'hero-dashboard-780.jpg',
    'agent/index.html', 'agent/agent.css', 'agent/agent.js', 'agent/manager-thinking-hero.jpg',
]
files.extend(str(p.relative_to(ROOT)).replace('\\', '/') for p in (ROOT / 'assets').rglob('*') if p.is_file())
manifest = {}
for name in sorted(set(files)):
    src = ROOT / name
    if not src.is_file():
        raise FileNotFoundError(name)
    target = public / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target)
    manifest[name] = hashlib.sha256(target.read_bytes()).hexdigest()
(release / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
shutil.copy2(ROOT / 'deploy/nginx-procurement.conf.example', release)
shutil.copy2(ROOT / 'docs/release-procurement.md', release / 'README.md')
shutil.make_archive(str(release), 'zip', release)
print(release)
print(str(release) + '.zip')
