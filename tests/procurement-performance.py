"""Three cold-cache Lighthouse Mobile runs using an already installed CLI."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import gzip
import json
import os
import statistics
import subprocess
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.agent'
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def handle(self):
        try: super().handle()
        except ConnectionResetError: pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
cli = next((Path.home()/'AppData/Local/npm-cache/_npx').glob('*/node_modules/lighthouse/cli/index.js'))
with sync_playwright() as p:
    chrome = p.chromium.executable_path
env = {**os.environ, 'CHROME_PATH': chrome}
results=[]
try:
    for run in range(1,4):
        output = OUT / f'procurement-lighthouse-{run}.json'
        command = ['node',str(cli),f'http://127.0.0.1:{server.server_port}/',
                   '--chrome-flags=--headless=new --no-sandbox', '--output=json',
                   '--output-path='+str(output),'--only-categories=performance,accessibility,best-practices,seo','--quiet']
        process=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True,timeout=150)
        if process.returncode: raise RuntimeError(process.stderr[-3000:])
        report=json.loads(output.read_text(encoding='utf-8'))
        metrics={key:report['audits'][key]['numericValue'] for key in ['largest-contentful-paint','total-blocking-time','cumulative-layout-shift']}
        row={'run':run,'lighthouse':report['lighthouseVersion'],'userAgent':report['userAgent'],
             'scores':{key:value['score'] for key,value in report['categories'].items()},**metrics}
        results.append(row)
        print(json.dumps(row),flush=True)
    summary={'runs':results,'medianPerformance':statistics.median(r['scores']['performance'] for r in results),
             'medianTBT':statistics.median(r['total-blocking-time'] for r in results),
             'ownJsGzipBytes':sum(len(gzip.compress(p.read_bytes())) for p in (ROOT/'assets/js').glob('*.js')),
             'cssGzipBytes':len(gzip.compress((ROOT/'assets/css/landing.css').read_bytes())),
             'fontsBytes':sum(p.stat().st_size for p in (ROOT/'assets/fonts').glob('*.woff2'))}
    (OUT/'procurement-performance.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    assert summary['medianPerformance'] >= .9
    assert summary['medianTBT'] <= 200
    assert summary['ownJsGzipBytes'] <= 60000 and summary['cssGzipBytes'] <= 50000
    print('Performance budgets passed',flush=True)
finally:
    server.shutdown()
