"""Browser contract tests; all submissions are intercepted, never sent to n8n.
Run: python tests/procurement-browser.py
Starts its own temporary local HTTP server and shuts it down on completion.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json
import re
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
    # Exercise the production hostname using only local files and a stub tag.
    metrics = browser.new_context(service_workers='block')
    probe = metrics.new_page()
    tags = []
    def local_site(route):
        from urllib.parse import urlsplit
        url = urlsplit(route.request.url)
        if url.hostname == 'mc.yandex.ru' and url.path == '/metrika/tag.js':
            tags.append(url.path)
            return route.fulfill(content_type='application/javascript',body='')
        if url.hostname != 'iirest.ru':
            return route.abort()
        file = ROOT / url.path.lstrip('/')
        if file.is_dir(): file = file / 'index.html'
        if not file.is_file(): return route.abort()
        route.fulfill(path=file)
    metrics.route('**/*', local_site)
    probe.goto('https://iirest.ru/?secret=private')
    assert len(tags)==1
    calls=probe.evaluate('() => window.ym.a.map(args=>Array.from(args))')
    assert sum(call[:2]==[105886469,'init'] for call in calls)==1
    hits=[call[2] for call in calls if call[1]=='hit']
    assert hits==['https://iirest.ru/']
    assert 'private' not in json.dumps(calls)
    probe.evaluate("document.querySelector('.app-login').addEventListener('click', e=>e.preventDefault())")
    probe.locator('.app-login').click()
    assert probe.evaluate("ym.a.filter(args=>args[2]==='app_transition').length")==1
    metrics.close()
    passed('Local simulation of production Metrika tag, canonical hit and app transition')
    for path, name in [('/', 'procurement')]:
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
            expect(page.locator('dialog [name=consent]')).to_be_visible()
            page.locator('dialog [type=submit]').click()
            expect(page.locator('textarea#message')).to_have_accessible_name('Комментарий (необязательно)')
            expect(page.locator('#message')).to_have_attribute('maxlength','1000')
            expect(page.locator('#message-error')).to_be_empty()
            assert page.locator('dialog').evaluate('d => d.scrollWidth <= d.clientWidth')
            page.keyboard.press('Escape')
            expect(page.locator('dialog')).to_be_hidden()
            screens = page.locator('#example .purchase-screen')
            tabs = page.locator('#example').get_by_role('tab')
            expect(screens).to_have_count(3)
            expect(tabs).to_have_count(3)
            expect(tabs.first).to_have_attribute('aria-selected', 'true')
            viewer = page.locator('.module-viewer')
            height = viewer.bounding_box()['height']
            for index, screen in enumerate(screens.all()):
                tab = tabs.nth(index)
                expect(tab).to_have_accessible_name(screen.locator('h3').text_content())
                tab.click()
                expect(tab).to_have_attribute('aria-selected', 'true')
                expect(page.get_by_role('tabpanel')).to_have_count(1)
                expect(screen).to_be_visible()
                assert abs(viewer.bounding_box()['height'] - height) < 1
                img = screen.locator('img')
                img.scroll_into_view_if_needed()
                img.evaluate('image => image.decode()')
                assert img.evaluate('image => image.naturalWidth >= 1000 && image.width <= innerWidth')
                expect(screen.locator('a')).to_have_attribute('href',img.get_attribute('src'))
            tabs.last.press('ArrowRight')
            expect(tabs.first).to_be_focused()
            expect(screens.first).to_be_visible()
            tabs.first.press('End')
            expect(tabs.last).to_be_focused()
            expect(screens.last).to_be_visible()
            expect(page.locator('#formats')).to_contain_text('40 000–90 000 ₽')
            expect(page.locator('#process .invitation [data-cta=audit]')).to_have_text('Получить экспресс-аудит')
            expect(page.locator('#onsite li')).to_have_count(4)
            page.locator('#onsite summary').click()
            expect(page.locator('#onsite details p')).to_be_visible()
            page.locator('#process [data-cta=consulting]').click()
            expect(page.locator('dialog #contact')).to_be_focused()
            page.keyboard.press('Escape')
            questions = page.locator('#faq details')
            expect(questions).to_have_count(12)
            for question in questions.all():
                question.locator('summary').press('Enter')
                expect(question.locator('p')).to_be_visible()
                assert check_overflow(page)
                question.locator('summary').press('Enter')
                expect(question.locator('p')).to_be_hidden()
            page.locator('.final [data-cta]').click()
            expect(page.locator('dialog #contact')).to_be_focused()
            page.keyboard.press('Escape')
        page.locator('[data-cta=audit]').click()
        expect(page.locator('dialog #contact')).to_be_focused()
        expect(page.locator('textarea#message')).to_be_editable()
        expect(page.locator('#audit-hint')).to_be_visible()
        expect(page.locator('input[type=file]')).to_have_count(0)
        assert page.url==BASE+'/?utm_medium=test&secret=value'
        page.keyboard.press('Escape')
        page.goto(BASE+'/audit/?utm_medium=test#request')
        page.wait_for_url(BASE+'/?utm_medium=test#audit')
        expect(page.locator('dialog #audit-hint')).to_be_visible()
        assert page.evaluate("events.map(e=>e[2])")==['audit_form_view']
    passed('Layout, keyboard, optional comment and legacy links')
    page.set_viewport_size(dict(width=1440,height=900))
    page.goto(BASE+'/contact/?utm_medium=test')
    page.wait_for_url(BASE+'/?utm_medium=test#contacts')
    expect(page.locator('#contacts a[data-contact]')).to_have_count(2)
    expect(page.locator('#contacts')).to_be_in_viewport()
    page.goto(BASE+'/brandbook/',wait_until='domcontentloaded')
    assert page.locator('h1').count() == 1
    expect(page.locator('section')).to_have_count(10)
    assert 'noindex' in page.locator('meta[name=robots]').get_attribute('content')
    passed('Contacts and brandbook load')
    assert not errors, errors

    # No JS and missing handler: no enabled controls, GET leakage or fake success.
    nojs = browser.new_context(java_script_enabled=False, viewport={'width':390,'height':844})
    nj = nojs.new_page();nj.goto(BASE)
    expect(nj.locator('#example .purchase-screen:visible')).to_have_count(3)
    expect(nj.locator('#channels')).to_be_visible()
    nj.goto(BASE)
    expect(nj.locator('[name=contact]')).to_be_disabled()
    expect(nj.locator('.form-fallback')).to_be_visible()
    assert nj.locator('a[href^="mailto:"]').count() > 0
    nojs.close()
    ctx.route('**/lead-config.js*',lambda route:route.abort())
    page.goto(BASE)
    page.locator('[data-cta=hero]').click()
    expect(page.locator('dialog [type=submit]')).to_be_hidden()
    expect(page.locator('dialog [data-contact=max]')).to_be_visible()
    ctx.unroute('**/lead-config.js*')
    webhook = 'https://n8n.iirest.ru/webhook/website-lead-max'
    deliveries = []
    def capture_max(route):
        request = route.request
        deliveries.append(request.post_data_json if 'application/json' in request.headers['content-type'] else request.post_data_buffer)
        route.fulfill(status=200,content_type='application/json',body=reply)
    ctx.route(webhook,capture_max)
    question = 'У нас два ресторана.\nМожно обсудить условия после 14:00?'
    for mode,topic,comment,reply in [
        ('hero','Сотрудничество по закупкам',question,'{"message":"Workflow was started"}'),
        ('outsourcing','Сотрудничество по закупкам','  ',''),
        ('header','Консультация по закупкам','','ok'),
        ('consulting','Стоимость сопровождения закупок','Как рассчитывается цена для сети?',''),
        ('audit','Бесплатный экспресс-аудит','',''),
        ('audit','Бесплатный экспресс-аудит','Какие документы нужны?\n'+'Я'*970,'{"ok":true}')
    ]:
        page.goto(BASE+'/?utm_source=test&case='+str(len(deliveries)))
        page.locator('[data-cta='+mode+']').click()
        expect(page.locator('dialog [data-contact=max]')).to_have_attribute('href',re.compile('^https://max[.]ru/u/'))
        contact = 'buyer@example.org' if mode=='consulting' else '+7 (900) 123-45-67'
        page.fill('#contact',contact)
        page.check('[name=consent]')
        page.fill('#message',comment)
        expect(page.locator('input[type=file]')).to_have_count(0)
        page.locator('[type=submit]').click()
        expect(page.locator('.form-status.success')).to_contain_text('отправлена')
        prefix='audit' if mode=='audit' else 'consultation'
        goals=page.evaluate('events.map(e=>e[2])')
        for suffix in ['cta_click','form_view','submit_attempt','submit_success']:
            assert goals.count(prefix+'_'+suffix)==1, goals
        assert goals.count('audit_form_view')+goals.count('consultation_form_view')==1
        sent=deliveries[-1]
        expected = {'source':'iirest.ru', 'form':topic, 'contact':contact}
        if comment.strip(): expected['message'] = comment.strip()
        assert sent == expected, sent
        events=page.evaluate('events')
        assert all(e[3]['cta_source']==mode for e in events if e[2].startswith(prefix+'_'))
        analytics = json.dumps(events, ensure_ascii=False)
        assert contact not in analytics
        if comment.strip(): assert comment.splitlines()[0] not in analytics
        expect(page.locator('.form-status')).not_to_contain_text('в указанное время')
    page.goto(BASE+'/?utm_source=test#audit')
    expect(page.locator('dialog #audit-hint')).to_be_visible()
    page.fill('#contact','buyer@example.org')
    page.fill('#message', 'Я'*1001)
    expect(page.locator('#message')).to_have_value('Я'*1000)
    count=len(deliveries)
    page.locator('[type=submit]').click()
    expect(page.locator('#consent-error')).not_to_be_empty()
    assert len(deliveries)==count
    page.check('[name=consent]')
    reply='{"ok":false}'
    page.locator('[type=submit]').click()
    expect(page.locator('.form-status.error')).to_be_visible()
    expect(page.locator('#message')).to_have_value('Я'*1000)
    reply='{"ok":true}'
    page.locator('[type=submit]').click()
    expect(page.locator('.form-status.success')).to_be_visible()
    assert len(deliveries)==count+2
    assert deliveries[-1]==deliveries[-2]=={
        'source':'iirest.ru','form':'Бесплатный экспресс-аудит',
        'contact':'buyer@example.org','message':'Я'*1000
    }
    passed('Direct audit link, comment limit, required consent and MAX retry')
    ctx.unroute(webhook,capture_max)
    passed('MAX requests contain only topic, source, one contact and an optional comment')
    ctx.route('**/lead-config.js*', lambda route: route.fulfill(status=200,content_type='application/javascript',body=CONFIG))
    ctx.route('**/lead-form.js*',lambda route:route.abort())
    page.goto(BASE,wait_until='load')
    expect(page.locator('[name=contact]')).to_be_disabled()
    ctx.unroute('**/lead-form.js*')
    passed('No JS or failed handler: disabled form with direct contact fallback')

    requests = []
    response = {'status':200,'body':json.dumps({'accepted':True,'lead_id':'mock-1'})}
    def receiver(route):
        requests.append(route.request.post_data_json)
        if response.get('abort'):
            route.abort('failed')
        else:
            route.fulfill(status=response['status'],content_type='application/json',body=response['body'])
    ctx.route(ENDPOINT,receiver)
    def fresh():
        page.goto(BASE+'/?utm_source=test&unexpected=private&utm_campaign='+('x'*230),wait_until='load')
        page.locator('[data-cta=hero]').click()
        expect(page.locator('[name=contact]')).to_be_enabled()
    def fill(contact='test+audit@example.org'):
        page.locator('[name="contact"]').fill(contact)
        page.locator('#message').fill(question)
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
        assert payload['message']==question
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

    fresh();fill()
    # Simulate a stalled connection without leaving an intercepted route open.
    page.evaluate("""() => {
        const send = window.fetch;
        window.pendingBodies = [];
        window.fetch = (url, options) => {
            window.pendingBodies.push(JSON.parse(options.body));
            return new Promise((resolve, reject) => {
                options.signal.addEventListener('abort', () => {
                    window.fetch = send;
                    reject(options.signal.reason);
                });
            });
        };
    }""")
    submit()
    expect(page.locator('[type=submit]')).to_have_text('Отправляем…')
    page.evaluate("document.querySelector('form').requestSubmit()")
    assert page.evaluate('pendingBodies.length') == 1
    expect(page.locator('.form-status')).to_contain_text('Не удалось подтвердить', timeout=20000)
    timeout_id=page.evaluate('pendingBodies[0].request_id')
    response.update(status=202,body='{"accepted":true,"lead_id":"recovered"}')
    submit();expect(page.locator('.form-status')).to_contain_text('Заявка принята')
    assert requests[-1]['request_id']==timeout_id
    passed('Pending blocks double-submit; 15s timeout and retry reuse the same ID')

    for path,flow,source,version in [('/', 'consultation','consulting','procurement-v2'),('/','audit','audit','procurement-v2')]:
        page.set_viewport_size({'width':390,'height':844})
        page.goto(BASE+path)
        cta=page.locator('[data-cta='+source+']')
        cta.click()
        expect(page.locator('#contact')).to_be_focused()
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
        assert previous['message']==question
        assert previous['cta_source']==source and previous['form']=='procurement-'+flow
        assert previous['landing_version']==version and previous['page']=='https://iirest.ru'+path
        page.keyboard.press('Escape')
        cta.click()
        expect(page.locator('.form-status')).to_be_focused()
        form.screenshot(path=str(OUT/f'{flow}-success.png'))
        goals=page.evaluate("events.map(e=>e[2])")
        for goal in ['cta_click','form_view','form_start','submit_attempt','submit_error','submit_success']:
            assert flow+'_'+goal in goals, goals
        assert goals.count(flow+'_submit_success')==1
    passed('Both lead types, retry, focus, events and confirmation')
    page.keyboard.press('Escape')
    page.locator('[data-cta=hero]').click()
    expect(page.locator('#message')).to_be_visible()
    expect(page.locator('#audit-hint')).to_be_hidden()
    passed('Consultation fields restored after audit')
    assert not errors, errors
    axe_candidates=list((Path.home()/'AppData/Local/npm-cache/_npx').glob('*/node_modules/axe-core/axe.min.js'))
    if axe_candidates:
        for path, name in [('/', 'procurement')]:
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
