from assets import *
def template(name,kind,content,script=''):
    html='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>iiRest · '''+kind+'''</title><style>'''+css_fonts()+'''
    *{box-sizing:border-box}body{background:#e8ecf0;font:16px/1.5 "Golos Text";margin:0;color:#182e46;font-variant-numeric:tabular-nums}
    nav,main{width:210mm;margin:auto}nav{padding:20px 0;display:flex;justify-content:space-between;align-items:center;font-size:14px}
    button{background:#204973;color:white;border:0;border-radius:6px;padding:12px 18px;font:500 15px "Golos Text";cursor:pointer}
    main{background:#fff;min-height:296mm;display:flex;flex-direction:column;padding:15mm 16mm 12mm;margin-bottom:24px}
    header,footer,.pair{display:flex;align-items:center;justify-content:space-between}
    header{border-bottom:1px solid #d6dde3;padding-bottom:22px;margin-bottom:33px;color:#516273;font-size:14px}
    header svg{width:148px;height:auto}footer{margin-top:auto;font-size:14px;color:#1e476a;padding-top:18px;border-top:1px solid #d6dde3}
    h1,h2,b{font-family:Geologica;font-weight:530;letter-spacing:-.04em;line-height:1.15}
    h1{font-size:39px;margin:13px 0 17px}h2{font-size:23px;margin:24px 0 8px}
    label{display:block;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.12em;color:#1e476a}
    label:before{content:"";display:inline-block;background:#d48b30;width:28px;height:3px;margin:0 11px 3px 0}
    p{margin:0 0 18px}small{color:#516273;font-size:14px;display:block}
    section{display:flex;justify-content:space-between;background:#f6f4ef;padding:19px;border-left:4px solid #d48b30;margin-top:22px}
    b{font-size:29px;display:block;margin-top:6px}table{border-collapse:collapse;width:100%;font-size:16px;margin:12px 0 18px}
    td,th{text-align:right;padding:10px 6px 10px 0;border-bottom:1px solid #d6dde3}
    th{font-weight:500;color:#516273;font-size:14px}td:first-child,th:first-child{text-align:left;width:31%}
    tfoot td{font-weight:600}article{font-size:18px;line-height:1.6;padding:35px 0}
    @page{size:A4;margin:0}@media screen{[contenteditable]:hover,[contenteditable]:focus{background:#ffefd8;outline:1px dashed #d48b30}[aria-invalid=true]{outline:2px solid #a33221}}
    @media print{body{background:white}nav{display:none}main{margin:0}*{print-color-adjust:exact}}
    </style><nav><span>Нажмите на текст или число, чтобы изменить. Печать на А4.</span><button onclick="print()">Печать / PDF</button></nav>
    <main><header>'''+logo()+'''<div edit>Управление закупками для ресторанов</div></header>'''+content+'''
    <footer><span edit>iirest.ru</span><span edit>+7 (905) 517-33-91</span><span edit>dkruglov@outlook.com</span></footer></main>'''+script+'''</html>'''
    write(T/(name+'.html'),html.replace(' edit>',' contenteditable="plaintext-only">'))
def build():
    rows=''.join('<tr><td edit>'+n+'</td>'+''.join('<td data-num edit>'+str(i)+'</td>' for i in nums)+'<td></td></tr>' for n,*nums in [('Томаты',100,250,220),('Моцарелла',40,750,700),('Картофель',200,45,45)])
    template('report','Сравнение закупочных цен','''
    <label edit>Условный пример</label><h1 edit>Сравнение закупочных цен</h1>
    <div class="pair"><span edit>Ресторан «Пример»</span><span edit>1–15 декабря 2026</span></div>
    <section><div><small>Сейчас</small><b></b></div><div><small>По выбору закупщика</small><b></b></div><div><small>Возможная экономия</small><b></b></div></section>
    <h2>Сравнение по позициям</h2>
    <table><thead><tr><th>Продукт</th><th>Объём, кг</th><th>Факт, ₽/кг</th><th>Цена Б, ₽/кг</th><th>Выгода, ₽</th></tr></thead>
    <tbody>'''+rows+'''</tbody><tfoot><tr><td colspan="4">Возможная экономия, ₽</td><td id="total"></td></tr></tfoot></table>
    <small>Для каждой позиции берём меньшую из двух цен и умножаем на объём. Доставку, скидки и минимальную сумму заказа считаем отдельно.</small>
    <h2 edit>Рекомендация закупщика</h2><p edit>У поставщика Б выгоднее взять томаты и моцареллу. По картофелю цены совпадают. Оставим его у текущего поставщика.</p>
    <h2 edit>Перед заказом</h2><p edit>Сверим сорт томатов и фасовку сыра с шефом. Уточним у поставщика Б стоимость доставки и время приёмки.</p>''',r'''
    <script>
    const fmt=n=>(n/100).toLocaleString('ru-RU',{maximumFractionDigits:2})
    function recalc(){
      let sum=0,save=0,ok=true
      for(let row of document.querySelectorAll('tbody tr')){
        const [kg,current,offer]=Array.from(row.querySelectorAll('[data-num]'),el=>{
          const s=el.textContent.replace(/\s/g,'').replace(',','.')
          const valid=/^\d{1,7}([.]\d{1,2})?$/.test(s)
          el.setAttribute('aria-invalid',String(!valid))
          return valid?+s:NaN
        })
        const a=Math.round(kg*current*100),b=Math.round(kg*offer*100),d=Math.max(0,a-b)
        row.lastElementChild.textContent=isFinite(d)?fmt(d):'—'
        sum+=a; save+=d;ok=ok&&isFinite(d)
      }
      document.querySelectorAll('b').forEach((b,i)=>b.textContent=ok?fmt([sum,sum-save,save][i])+' ₽':'—')
      document.getElementById('total').textContent=ok?fmt(save):'Проверьте числа'
      document.querySelector('button').disabled=!ok
    }
    document.addEventListener('input',recalc);recalc()
    </script>''')
    template('letter','Письмо поставщику','''
    <div class="pair"><label edit>Запрос поставщику</label><span edit>15 декабря 2026</span></div>
    <h1 edit>Условия поставки на неделю</h1>
    <article contenteditable="true"><p>Добрый день!</p><p>Готовим заказ для ресторана «Пример» на следующую неделю. Просим подтвердить наличие и цену за килограмм по трём позициям.</p>
    <p>Томаты сливовидные — 100 кг<br>Моцарелла для пиццы — 40 кг<br>Картофель мытый — 200 кг</p>
    <p>Укажите, пожалуйста, страну происхождения, фасовку и срок годности на момент отгрузки. Отдельно укажите условия оплаты, стоимость доставки и минимальную сумму заказа.</p>
    <p>Сможете привезти продукты в понедельник до 10:00? Ждём ответ до 16:00 в четверг, чтобы согласовать заказ с шефом.</p><br>
    <p>С уважением,<br>команда закупок iiRest</p></article>''')
    write(T/'signature.html','''<!doctype html><meta charset="utf-8"><title>Подпись iiRest</title>
    <p style="font:14px Arial;color:#516273;margin:30px 0">Скопируйте блок ниже в настройки подписи. После вставки проверьте логотип и контакты.</p>
    <table role="presentation" cellpadding="0" cellspacing="0" style="font:15px/1.6 Arial,sans-serif;color:#182E46"><tr><td style="padding-right:24px"><a href="https://iirest.ru/"><img src="../01-logo/png/logo-navy-510.png" width="136" alt="iiRest"></a></td>
    <td style="border-left:3px solid #D48B30;padding-left:20px"><strong>Служба закупок для ресторанов</strong><br><a href="tel:+79055173391" style="color:#1E476A">+7 (905) 517-33-91</a> · <a href="https://t.me/tabascoden" style="color:#1E476A">Telegram</a><br>
    <a href="mailto:dkruglov@outlook.com" style="color:#1E476A">dkruglov@outlook.com</a> · <a href="https://iirest.ru/" style="color:#1E476A">iirest.ru</a></td></tr></table>''')
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        p=b.new_page()
        for name in ['report','letter']:
            p.goto((T/(name+'.html')).as_uri())
            p.evaluate('document.fonts.ready')
            printpdf(p,T/(name+'.pdf'))
            subprocess.run(['pdftoppm','-png','-singlefile','-scale-to','960',str(T/(name+'.pdf')),str(QA/name)],check=True)
            if name=='report':
                print(p.locator('section b').all_text_contents())
                assert p.locator('#total').inner_text().replace('\xa0','')=='5000'
                p.locator('[data-num]').nth(2).fill('280')
                assert p.locator('#total').inner_text().replace('\xa0','')=='2000'
                p.locator('[data-num]').nth(2).fill('')
                assert p.locator('button').is_disabled()
        b.close()
if __name__=='__main__':build()


