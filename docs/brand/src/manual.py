from assets import *
import fitz
def lock(w,v='navy',k='logo'):return f'<div style="width:{w}px">'+logo(k,v)+'</div>'
def pic(path,w,style='',alt=''):return f'<img src="{uri(path)}" alt="{alt}" style="width:{w}px;{style}">'
def textblock(title,text):return f'<div><h4>{title}</h4><p>{text}</p></div>'
def contrast(a,b):
    def lum(x):
        s=[int(x[k:k+2],16)/255 for k in (1,3,5)]
        return sum(c*(u/12.92 if u<.04045 else ((u+.055)/1.055)**2.4) for c,u in zip((.2126,.7152,.0722),s))
    return ('%.1f'%((lum(a)+.05)/(lum(b)+.05))).replace('.',',')
def make():
    pages=[]
    def page(name,title,content,theme='',foot='iiRest   /   Сгиб'):
        n=len(pages)+1
        head=f'<header><span>{name}</span><span>iiRest</span></header><h2>{title}</h2>' if name else ''
        pages.append(f'<section class="{theme}" id="p{n}">'+head+content+f'<footer><span>{foot}</span><span>{n:02d} &nbsp; / &nbsp; 10</span></footer></section>')
    page('','',f'''
    <div style="margin-top:16px">{lock(236,"reverse")}</div>
    <div class="abs" style="top:277px"><div class="cap">07 &nbsp; Сгиб</div>
    <h1 style="margin:24px 0 30px">Фирменный<br>стиль</h1>
    <p style="font-size:27px">Служба закупок для ресторанов</p></div>
    <div class="abs" style="right:-233px;top:7px">{lock(761,"reverse","icon")}</div>''','navy','Руководство &nbsp; / &nbsp; Версия 1.0 &nbsp; · &nbsp; Декабрь 2026')
    page('Позиционирование','Кто отвечает за заказ',f'''
    <div style="width:556px;font-size:20px;gap:23px" class="stack">
    <p class="display" style="font-size:33px;line-height:1.2;margin-bottom:8px">Ресторан знает своего закупщика и понимает, почему он выбрал именно эту поставку.</p>
    {textblock("Закупщик принимает решение","Он знает требования кухни, проверяет условия поставки и согласует замену с шефом.")}
    {textblock("Платформа помогает сравнить","Показываем цену за одну и ту же единицу, объём и стоимость корзины. По этим данным можно проверить рекомендацию.")}
    {textblock("ИИ помогает с рутиной","Если упоминаем ИИ, называем его задачу, например разбор прайса. Итоговую рекомендацию даёт специалист.")}</div>
    {pic(WEB/"buyer.png",494,"position:absolute;right:68px;top:114px;height:567px;object-fit:cover;object-position:58% center","Иллюстративный портрет закупщика в ресторане")}
    <small class="abs" style="left:718px;top:694px">Портрет создан с помощью ИИ для макета.</small>''','ivory')
    page('Логотип','Две плоскости, один сгиб',f'''
    <div class="row" style="align-items:start">
    <div><div class="ivory center" style="width:696px;height:358px">
    <div style="position:relative;border:1.5px dashed #8a9bab;padding:36px;background:#fff">
    <div style="outline:1px dashed #d48b30">{lock(510)}</div>
    <small class="abs" style="right:41px;top:6px">¼ H</small>
    <small class="abs" style="left:10px;top:95px">H</small></div></div>
    <div class="row" style="margin:28px 0 13px;justify-content:start;gap:38px">{lock(142)}{lock(96)}{lock(32,"navy","icon")}{lock(16,"navy","icon")}</div>
    <small>Шапка сайта, минимальная версия и знак в 32 и 16 px</small></div>
    <div class="stack" style="width:399px;gap:24px;font-size:20px">
    {textblock("Образ","Верхняя грань напоминает лист заказа, нижняя — короб поставки. Просвет между ними задаёт сгиб.")}
    {textblock("Охранное поле","H — высота SVG. Оставляйте со всех сторон от ¼ H. При высоте 40 px это 10 px свободного места.")}
    {textblock("Размеры","Пропорция логотипа 255 × 72. Рекомендуем ширину от 96 px на экране и от 25 мм в печати. Для знака отдельно — от 16 px или 5 мм.")}
    <small>Используйте готовые контуры. В тексте сохраняйте регистр iiRest.</small></div></div>''')
    versions_info=[('navy','Белый или молочный фон','#fff','#182e46'),('reverse','Морской синий','#193856','white'),('mono','Одноцветная печать','#fff','#101a22'),('white','Тёмная однотонная подложка','#101a22','white')]
    fields=''.join(f'''<div style="background:{bg};color:{fg};padding:29px 33px"><div class="center" style="height:105px">{lock(267,v)}</div>
    <div class="row" style="font-size:17px;margin-top:12px"><span>{txt}</span><span>logo-{v}.svg</span></div></div>''' for v,txt,bg,fg in versions_info)
    page('Версии логотипа','Выбор по фону',f'''<div class="col" style="gap:13px">{fields}</div>
    <p style="max-width:100%;margin-top:24px">Сохраняйте пропорции, цвета и просвет между гранями. Не добавляйте тени и обводку.<br>На фотографии отведите под логотип свободное однотонное поле.</p>''','ivory')
    colors=json.loads(read(WEB/'tokens.json'))['color']
    palette=''
    for i,(key,label,desc) in enumerate([('navy','Морской синий','Знак, обложки'),('amber','Янтарный','Грань, маркеры'),('ink','Чернильный','Надпись, текст'),('ivory','Молочный','Фон, итоги')]):
        v=colors[key]
        rgb=' · '.join(str(int(v[k:k+2],16)) for k in (1,3,5))
        palette+=f'''<div style="width:25%;height:237px;padding:25px 22px;background:{v};color:{'#101a22' if i%2 else 'white'}"><h4>{label}</h4><div class="mini">{desc}</div><div style="margin-top:50px;font-size:27px;font-weight:520">{v}</div><div style="font-size:17px">RGB &nbsp; {rgb}</div></div>'''
    extra=''.join(f'''<div class="row mini"><span class="row" style="gap:13px"><i style="background:{colors[k]};display:block;width:24px;height:24px;border:1px solid #19385622"></i>{label}</span><span>{colors[k]}</span></div>''' for k,label in zip(['action','link','secondary','line','white','mono'],['Кнопки','Ссылки','Пояснения','Линии','Основной фон','Монохром']))
    page('Палитра','Морской синий и янтарь',f'''<div class="row">{palette}</div>
    <div class="col" style="margin-top:32px;gap:91px;font-size:20px"><div style="display:grid;gap:8px">{extra}</div>
    <div><h4>Роль акцента</h4><p>Янтарём выделяем одну деталь — грань знака, короткую линию или край блока с итогом. Для текста на светлом фоне используем тёмные цвета.</p>
    <div class="line mini" style="margin-top:22px;padding-top:15px">Чернильный текст на молочном фоне &nbsp; <b>{contrast(colors['ivory'],colors['ink'])} : 1</b><br>Белый текст на синей кнопке &nbsp; <b>{contrast('#ffffff',colors['action'])} : 1</b></div></div></div>''')
    page('Типографика','Geologica и Golos Text',f'''
    <div class="row" style="align-items:start"><div style="width:700px">
    <div class="cap" style="margin:8px 0 23px">Управление закупками</div>
    <div class="display" style="font-size:69px;line-height:1.03;font-weight:540">Персональный<br>закупщик<br>для ресторана</div>
    <p style="margin:24px 0 28px;width:522px;font-size:21px">Сравним цены, проверим фасовку и согласуем с&nbsp;шефом замену, если поставка задержится.</p>
    <div class="display" style="font-size:48px">59 000 ₽ <span style="font:400 20px 'Golos Text';letter-spacing:0">за корзину</span></div>
    <div style="margin-top:22px;display:inline-block;background:#204973;color:white;border-radius:6px;padding:16px 24px;font:520 16px 'Golos Text'">Обсудить закупки &nbsp; →</div></div>
    <div class="stack mini" style="width:415px;gap:24px">
    {textblock('Geologica','Заголовок первого экрана — 540, 36–75 px, интервал 1,04. Второй уровень — 510, 30–48 px. В заголовках слегка сближаем буквы.')}
    {textblock('Golos Text','Текст — 400, 17 px с интервалом 1,55. Вводный абзац — до 21 px. Подписи — 14 px. Кнопки — 520, 16 px.')}
    {textblock('Суммы и таблицы','Разряды и знак рубля отделяем неразрывным пробелом. Суммы выравниваем вправо, единицы выносим в заголовок.')}
    <small class="line">В комплекте переменные TTF для макетов, WOFF2 для сайта и лицензии OFL.</small></div></div>''','ivory')
    page('Редакционные правила','Как говорит закупщик',f'''
    <div class="col" style="gap:67px;font-size:20px"><div class="stack">
    <div class="cap">Сообщение шефу</div>
    <div class="quote">«Наш поставщик опаздывает. Второй привезёт тот же сорт томатов к 10:00 по 220 ₽ за кг. Согласуете замену до 9:00?»</div>
    <div class="cap">Фрагмент отчёта</div>
    <div class="quote">«На томатах и моцарелле можно сэкономить 5 000 ₽. До заказа проверим, сколько стоит доставка второй партии».</div>
    </div><div class="stack">
    {textblock('Сначала решение','Пишем от лица команды и обращаемся на «вы». Называем продукт, действие и срок. Если нужен ответ, задаём один точный вопрос.')}
    {textblock('У цифр есть основание','Указываем период, объём и базу сравнения. Потенциальную экономию отделяем от фактической. Условные расчёты помечаем как пример.')}
    {textblock('Фотография показывает работу','Снимаем специалиста в ресторане за сверкой заказа или приёмкой. В кадре — человек, документы и детали кухни. Свет естественный, фон спокойный.')}
    </div></div>''','ivory','iiRest &nbsp; / &nbsp; Условные примеры')
    page('Сайт','От задачи ресторана к действию',f'''
    <div class="row" style="align-items:start"><div>{pic(QA/'home-1440.png',740,"box-shadow:0 10px 40px #0002","Первый экран сайта iiRest")}</div>
    {pic(QA/'home-390.png',229,'margin-right:57px;box-shadow:0 10px 40px #0002','Мобильный макет')}</div>
    <small class="abs" style="top:693px">На телефоне сначала показываем предложение и кнопку, затем портрет и расчёт.</small>''','navy')
    page('Документы','Отчёт и письмо поставщику',f'''
    <div class="row" style="align-items:start">{pic(QA/'report.png',366,'box-shadow:0 8px 30px #19385620','Отчёт о закупках')}{pic(QA/'letter.png',366,'box-shadow:0 8px 30px #19385620','Письмо поставщику')}
    <div class="stack mini" style="width:314px;gap:24px">
    {textblock('Отчёт','Сначала итог по корзине, затем расчёт по позициям. В конце — рекомендация и условия, которые ещё нужно проверить.')}
    {textblock('Письмо','В теме называем задачу. В тексте перечисляем продукты, требования кухни и срок ответа.')}
    {textblock('Как использовать','Откройте HTML в браузере. Нажмите на текст или число, внесите правки и сохраните результат через «Печать / PDF».')}
    <small>04-templates &nbsp; / &nbsp; А4</small></div></div>''','ivory')
    page('Цифровые носители','Знак в работе',f'''
    <div class="col" style="grid-template-columns:722px 1fr;gap:54px"><div>
    {pic(APP/'og-home.png',722,'','Карточка главной страницы')}<p class="mini" style="margin-top:23px">На обложке ссылки сохраняем крупный заголовок, логотип и один сюжет. Для главной и аудита подготовлены отдельные PNG 1200 × 630 px.</p></div>
    <div>
    <div class="row" style="justify-content:start;gap:22px">{pic(APP/'avatar-navy.png',137,'border-radius:50%','Круглая аватарка')}{pic(APP/'avatar-ivory.png',137,'','Квадратная аватарка')}</div>
    <h4 style="margin-top:30px">Аватар и иконка сайта</h4><p class="mini">В квадрате и круге оставляем только знак. Сохраняем отступы, заложенные в файле аватара.</p>
    <div class="row" style="margin:26px 0;justify-content:start;gap:18px">{pic(APP/'favicon-32.png',32)}{pic(APP/'favicon-16.png',16)}<small>32 и 16 px</small></div>
    <div class="line mini">Для вкладки браузера используйте адаптивный SVG и запасной ICO. Для мобильных устройств — готовые PNG из папки 02-digital.</div></div></div>''')
    html='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="robots" content="noindex, follow"><meta name="viewport" content="width=device-width, initial-scale=1"><title>iiRest · Сгиб — руководство по фирменному стилю</title><style>'''+css_fonts()+read(S/'book.css').lstrip('\ufeff')+'''</style><nav><button onclick="print()">Печать / PDF</button></nav><main>'''+''.join(pages)+'''</main><script>function scale(){document.documentElement.style.setProperty('--scale',Math.min(1.25,document.documentElement.clientWidth/1280))}scale();addEventListener('resize',scale)</script></html>'''
    html += '\n'
    write(KIT/'index.html',html)
    write(ROOT/'brandbook/index.html',html)
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        p=b.new_page(viewport={'width':1280,'height':800})
        p.goto((KIT/'index.html').as_uri())
        p.emulate_media(media='print')
        p.evaluate('document.fonts.ready')
        p.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
        print(p.evaluate("""Array.from(document.querySelectorAll('section'),s=>Math.round(s.querySelector('footer').getBoundingClientRect().top-Math.max(...Array.from(s.children).slice(0,-1).map(i=>i.getBoundingClientRect().bottom))))"""))
        pdf=KIT/'iiRest-Brandbook.pdf'
        printpdf(p,pdf)
        doc=fitz.open(pdf)
        assert len(doc)==10
        for i,page in enumerate(doc):
            page.get_pixmap(matrix=fitz.Matrix(.52,.52)).save(QA/f'page-{i+1}.png')
        imgs=''.join(pic(QA/f'page-{i+1}.png',500) for i in range(10))
        setpage(p,'<style>body{display:grid;grid-template-columns:500px 500px;gap:7px;background:#ccc}img{display:block}</style>'+imgs,1007,1594)
        p.screenshot(path=QA/'check.png',full_page=True)
        b.close()
if __name__=='__main__':make()
