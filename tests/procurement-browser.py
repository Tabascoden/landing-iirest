"""Browser contract tests; all submissions are intercepted, never sent to n8n.
Run: python tests/procurement-browser.py
Starts its own temporary local HTTP server and shuts it down on completion.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/qa/2026-12-15'
OUT.mkdir(parents=True,exist_ok=True)
ENDPOINT = 'https://test.invalid/leads'
CONFIG = """window.iiRestLeadConfig={enabled:true,endpoint:'https://test.invalid/leads',privacyUrl:'https://test.invalid/privacy',consentVersion:'test-v1',deduplicationVerified:true};"""
INIT = """window.events=[];window.ym=(...args)=>window.events.push(args);"""
results = []

class Handler(SimpleHTTPRequestHandler):
    def handle(self):
        try: super().handle()
        except ConnectionError: pass
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{server.server_port}'

def passed(label):
    results.append(label)
    print('PASS', label, flush=True)

def check_overflow(page):
    return page.evaluate('document.documentElement.scrollWidth <= innerWidth')

try:
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    ctx.route("https://**/*", lambda route: route.abort())
    for path, name in [('/', 'procurement'), ('/audit/', 'audit')]:
        page.set_viewport_size({'width':1200,'height':630})
        page.goto(BASE+'/docs/'+name+'-og.html')
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(ROOT/'assets/landing'/(name+'-og.png')))
        assert page.goto(BASE+path+'?utm_medium=test&secret=value').status == 200
        assert page.locator('link[rel=canonical]').get_attribute('href') == 'https://iirest.ru'+path
        assert page.locator('h1').count()==1
        page.evaluate("document.fonts.ready")
        for width in [1440, 768, 390, 320]:
            page.set_viewport_size({'width':width,'height':844})
            assert check_overflow(page), (path,width)
            if width in (390,1440):
                page.screenshot(path=str(OUT/f'{name}-{width}.png'),full_page=True)
            if width==390:
                cta=page.locator('[data-cta=hero]').bounding_box()
                assert cta['y']+cta['height'] < 844
                if path=='/':
                    expect(page.locator('.hero .actions a')).to_have_count(1)
            page.evaluate("document.documentElement.style.fontSize='200%'")
            assert check_overflow(page), (path,width,'200%')
            page.evaluate("document.documentElement.style.fontSize=''")
        page.locator('[data-cta=hero]').press('Enter')
        expect(page.locator('#contact' if path=='/' else '#form-title')).to_be_focused()
        if path == '/':
            expect(page.locator('dialog')).to_be_visible()
            expect(page.locator('dialog .hint')).to_contain_text('Откроется почта')
            page.locator('dialog [type=submit]').click()
            expect(page.locator('#message-error')).to_contain_text('Укажите удобное время')
            page.keyboard.press('Escape')
            expect(page.locator('dialog')).to_be_hidden()
            screens = page.locator('#example .purchase-screen')
            expect(screens).to_have_count(3)
            for screen in screens.all():
                img = screen.locator('img')
                img.scroll_into_view_if_needed()
                img.evaluate('image => image.decode()')
                assert img.evaluate('image => image.naturalWidth >= 1000 && image.width <= innerWidth')
                expect(screen.locator('a')).to_have_attribute('href',img.get_attribute('src'))
            expect(page.locator('#formats')).to_contain_text('40 000–90 000 ₽')
            expect(page.locator('#process .invitation [data-cross]')).to_have_text('Получить экспресс-аудит')
            expect(page.locator('#onsite li')).to_have_count(4)
            page.locator('#onsite summary').click()
            expect(page.locator('#onsite details p')).to_be_visible()
            page.locator('#process [data-cta]').click()
            expect(page.locator('dialog #contact')).to_be_focused()
            page.keyboard.press('Escape')
            questions = page.locator('#faq details')
            expect(questions).to_have_count(7)
            for question in questions.all():
                question.locator('summary').press('Enter')
                expect(question.locator('p')).to_be_visible()
                assert check_overflow(page)
                question.locator('summary').press('Enter')
                expect(question.locator('p')).to_be_hidden()
            page.locator('.final [data-cta]').click()
            expect(page.locator('dialog #contact')).to_be_focused()
            page.keyboard.press('Escape')
        if name=='audit':
            page.locator('#report').scroll_into_view_if_needed()
            page.wait_for_function("events.some(e=>e[2]==='audit_report_view')")
        page.locator('#process [data-cross]' if path=='/' else 'main [data-cross]').click()
        assert page.url==BASE+('/audit/?utm_medium=test#request' if path=='/' else '/?utm_medium=test#process'), page.url
        if path=='/':
            expect(page.locator('#request #form-title')).to_be_in_viewport()
    passed('OG previews, both layouts, 200% text, keyboard focus, report and UTM links')
    page.set_viewport_size(dict(width=1440,height=900))
    for path in ['/contact/', '/brandbook/', '/agent/']:
        page.goto(BASE+path,wait_until='domcontentloaded')
        assert page.locator('h1').count() == 1
        if path == '/contact/':
            for width in (320,390,768,1440):
                page.set_viewport_size(dict(width=width,height=900))
                assert check_overflow(page)
                expect(page.locator('.contact-panel a[data-contact]')).to_have_count(2)
                if width in (390,1440):
                    page.screenshot(path=str(OUT/f'contact-{width}.png'),full_page=True)
        elif path == '/brandbook/':
            expect(page.locator('section')).to_have_count(10)
            assert 'noindex' in page.locator('meta[name=robots]').get_attribute('content')
    passed('Contacts, brandbook and retained agent page load')
    assert not errors, errors

    # No JS and missing handler: no enabled controls, GET leakage or fake success.
    nojs = browser.new_context(java_script_enabled=False, viewport={'width':390,'height':844})
    nj = nojs.new_page();nj.goto(BASE+'/audit/')
    expect(nj.locator('#channels')).to_be_visible()
    nj.goto(BASE)
    expect(nj.locator('[name=contact]')).to_be_disabled()
    expect(nj.locator('.form-fallback')).to_be_visible()
    assert nj.locator('a[href^="mailto:"]').count() > 0
    nojs.close()
    ctx.route('**/lead-config.js', lambda route: route.fulfill(status=200,content_type='application/javascript',body=CONFIG))
    ctx.route('**/lead-form.js',lambda route:route.abort())
    page.goto(BASE,wait_until='load')
    expect(page.locator('[name=contact]')).to_be_disabled()
    ctx.unroute('**/lead-form.js')
    passed('No JS or failed handler: disabled form with direct contact fallback')

    requests = []
    response = {'status':200,'body':json.dumps({'accepted':True,'lead_id':'mock-1'})}
    def receiver(route):
        requests.append(route.request.post_data_json)
        if response.get('abort'):
            route.abort('failed')
        elif response.get('hold'):
            response['route'] = route
        else:
            route.fulfill(status=response['status'],content_type='application/json',body=response['body'])
    ctx.route(ENDPOINT,receiver)
    def fresh():
        page.goto(BASE+'/?utm_source=test&unexpected=private&utm_campaign='+('x'*230),wait_until='load')
        page.locator('[data-cta=hero]').click()
        expect(page.locator('[name=contact]')).to_be_enabled()
    def fill(contact='test+audit@example.org'):
        page.locator('[name="contact"]').fill(contact)
        if page.locator('#consultation').count():
            page.locator('#message').fill('Завтра после 15:00')
        page.locator('[name="consent"]').check()
    def submit(): page.locator('[type=submit]').click()
    fresh();submit()
    expect(page.locator('#contact-error')).to_have_text('Укажите телефон или email')
    expect(page.locator('#consent-error')).to_have_text('Подтвердите согласие на обработку данных')
    assert len(requests)==0
    fill('@nickname');submit()
    expect(page.locator('#contact-error')).to_contain_text('Укажите телефон')
    assert len(requests)==0
    passed('Empty contact, missing consent, invalid format block requests')

    for contact in ['test+audit@example.org','+44 (20) 7946-0958']:
        fresh();fill(contact);submit()
        expect(page.locator('.form-status')).to_contain_text('Заявка принята')
        payload=requests[-1]
        assert payload['contact']==contact
        assert payload['message']=='Завтра после 15:00'
        assert payload['page']=='https://iirest.ru/'
        assert set(payload['utm'])=={'utm_source','utm_campaign'}
        assert len(payload['utm']['utm_campaign'])==200
        if contact.startswith('+44'): assert payload['phone']=='+442079460958'
        assert payload['consent']=={'accepted':True,'version':'test-v1'}
        count=len(requests)
        page.evaluate("document.querySelector('form').requestSubmit()")
        page.keyboard.press('Escape')
        page.locator('[data-cta=header]').click()
        assert len(requests)==count
        assert page.evaluate("events.filter(e=>e[2]==='consultation_submit_success').length")==1
    passed('Email + alias, international phone; strict success and no resubmit')
    assert page.evaluate('localStorage.length') == 0
    events=page.evaluate('events')
    for event in events:
        assert 'test+audit@example.org' not in json.dumps(event)
        if len(event)>3: assert set(event[3]) <= {'landing_version','cta_source','placement','error_type'}
    passed('Canonical payload, UTM allowlist/limits, analytics without PII, no localStorage')

    for body in ['', '<html>ok</html>', '{}', '{"accepted":false,"lead_id":"x"}', '{"accepted":true,"lead_id":""}', '{"accepted":true,"lead_id":123}']:
        response.update(status=200,body=body)
        fresh();fill();submit()
        expect(page.locator('.form-status')).to_contain_text('Не удалось подтвердить')
        expect(page.locator('[name="contact"]')).to_have_value('test+audit@example.org')
        assert page.evaluate("events.filter(e=>e[2]==='consultation_submit_success').length")==0
    passed('Empty, HTML, false, absent/empty/non-string lead ID never show success')

    for status_code in [400,429,500]:
        response.update(status=status_code,body='{}')
        fresh();fill();submit()
        expect(page.locator('.form-status')).to_contain_text('Не удалось подтвердить')
        expect(page.locator('[type=submit]')).to_be_enabled()
    response.update(abort=True)
    fresh();fill();submit()
    expect(page.locator('.form-status')).to_contain_text('Не удалось подтвердить')
    response.pop('abort')
    passed('HTTP 400/429/500 and network failure preserve inputs and allow retry')

    response.update(status=500,body='{}')
    fresh();fill();submit();expect(page.locator('.form-status')).to_contain_text('Не удалось')
    first_id=requests[-1]['request_id'];submit();expect(page.locator('.form-status')).to_contain_text('Не удалось')
    assert requests[-1]['request_id']==first_id
    page.locator('[name="contact"]').fill('changed@example.org')
    submit();expect(page.locator('.form-status')).to_contain_text('Не удалось')
    assert requests[-1]['request_id']!=first_id
    passed('Retry preserves request_id; edited content creates a new request_id')

    response.update(hold=True)
    fresh();fill();page.clock.install();submit()
    expect(page.locator('[type=submit]')).to_have_text('Отправляем…')
    count=len(requests)
    page.evaluate("document.querySelector('form').requestSubmit()")
    assert len(requests)==count
    page.clock.fast_forward(15001)
    expect(page.locator('.form-status')).to_contain_text('Не удалось подтвердить')
    timeout_id=requests[-1]['request_id']
    response['route'].abort()
    response.pop('hold');response.pop('route')
    response.update(status=202,body='{"accepted":true,"lead_id":"recovered"}')
    submit();expect(page.locator('.form-status')).to_contain_text('Заявка принята')
    assert requests[-1]['request_id']==timeout_id
    passed('Pending blocks double-submit; 15s timeout and retry reuse the same ID')

    for path,flow,source,version in [('/', 'consultation','consulting','procurement-v2'),('/audit/','audit','hero','audit-v1')]:
        page.set_viewport_size({'width':390,'height':844})
        page.goto(BASE+path)
        cta=page.locator('[data-cta='+source+']')
        cta.click()
        expect(page.locator('#form-title' if flow=='audit' else '#contact')).to_be_focused()
        form=page.locator('form')
        form.screenshot(path=str(OUT/f'{flow}-ready.png'))
        submit()
        expect(page.locator('#contact')).to_be_focused()
        fill('+79001112233')
        response.update(abort=True)
        submit()
        expect(page.locator('.form-status')).to_contain_text('Не удалось')
        form.screenshot(path=str(OUT/f'{flow}-error.png'))
        previous=requests[-1]
        response.pop('abort')
        response.update(status=201)
        submit()
        expect(page.locator('.form-status.success')).to_be_visible()
        assert previous==requests[-1]
        assert previous['cta_source']==source and previous['form']=='procurement-'+flow
        assert previous['landing_version']==version and previous['page']=='https://iirest.ru'+path
        if flow=='consultation': page.keyboard.press('Escape')
        cta.click()
        expect(page.locator('.form-status')).to_be_focused()
        form.screenshot(path=str(OUT/f'{flow}-success.png'))
        goals=page.evaluate("events.map(e=>e[2])")
        for goal in ['cta_click','form_view','form_start','submit_attempt','submit_error','submit_success']:
            assert flow+'_'+goal in goals, goals
        assert goals.count(flow+'_submit_success')==1
    passed('Both lead types, retry, focus, events and confirmation')
    page.goto(BASE+'/contact/',wait_until='load');fill();submit()
    expect(page.locator('.form-status')).to_contain_text('Заявка принята')
    assert requests[-1]['form']=='contact' and requests[-1]['page']=='https://iirest.ru/contact/'
    passed('Contact form')
    assert not errors, errors
    axe_candidates=list((Path.home()/'AppData/Local/npm-cache/_npx').glob('*/node_modules/axe-core/axe.min.js'))
    if axe_candidates:
        for path, name in [('/', 'procurement'), ('/audit/', 'audit')]:
            page.goto(BASE+path)
            page.add_script_tag(path=str(axe_candidates[0]))
            axe=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})")
            assert not axe['violations'], [(v['id'], [n['target'] for n in v['nodes']]) for v in axe['violations']]
        passed('axe WCAG A/AA automated scan: zero violations')

    browser.close()
finally:
    server.shutdown()
    (OUT/'procurement-test-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')

print(f'{len(results)} scenario groups passed')
