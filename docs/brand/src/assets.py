from pathlib import Path
from base64 import b64encode
from zipfile import ZipFile, ZIP_DEFLATED
import json, re, shutil, struct, subprocess
from fontTools.ttLib import TTFont, woff2
from playwright.sync_api import sync_playwright

S=Path(__file__).resolve().parent
B=S.parent
ROOT=B.parents[1]
KIT=B/'iiRest-Fold'
F=ROOT/'assets/fonts'
L=KIT/'01-logo'
APP=KIT/'02-digital'
FONT=KIT/'03-fonts'
T=KIT/'04-templates'
WEB=KIT/'05-web'
QA=B/'proof'
def read(p):return p.read_text(encoding='utf8')
def write(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s,encoding='utf8')
def uri(p):return 'data:'+{'woff2':'font/woff2','png':'image/png','svg':'image/svg+xml'}[p.suffix[1:]]+';base64,'+b64encode(p.read_bytes()).decode()
def css_fonts(embed=True):
    s=''
    for file,name,low in [('golos-text','Golos Text',400),('geologica','Geologica',100)]:
        path=uri(F/(file+'.woff2')) if embed else '../03-fonts/'+file+'.woff2'
        s+="@font-face{font-family:'"+name+"';src:url('"+path+"') format('woff2');font-weight:"+str(low)+" 900;font-display:swap}\n"
    return s
def logo(kind='logo',variant='navy'):return read(L/'svg'/f'{kind}-{variant}.svg')
versions=['navy','reverse','mono','white']
def bgsky():return '#F6F4EF'
def setpage(p,html,w,h):
    p.set_viewport_size({'width':w,'height':h})
    p.set_content('<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0}svg{display:block}</style>'+html)
    p.evaluate('document.fonts.ready')
    p.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
def draw(p,svg,w,h,dest):
    setpage(p,f'<style>body>svg{{width:100%;height:100vh}}</style>'+svg,w,h)
    p.screenshot(path=dest,omit_background=True)
def printpdf(p,path,**kwargs):p.pdf(path=path,print_background=True,prefer_css_page_size=True,**kwargs)
def word_fonts():
    if not woff2.haveBrotli:
        class Decoder:
            @staticmethod
            def decompress(raw):
                return subprocess.check_output(['node','-e',"process.stdout.write(require('node:zlib').brotliDecompressSync(require('node:fs').readFileSync(0)))"],input=raw)
        woff2.brotli=Decoder
        woff2.haveBrotli=True
    for name in ['geologica','golos-text']:
        for suf in ['.woff2','-OFL.txt']:shutil.copyfile(F/(name+suf),FONT/(name+suf))
        face=TTFont(F/(name+'.woff2'))
        face.flavor=None
        face.save(FONT/(name+'-variable.ttf'))
        test=TTFont(FONT/(name+'-variable.ttf'))
        assert set(map(ord,'РесторанЁёЗаказ₽123iiRest')).issubset(test.getBestCmap())
    write(FONT/'README.txt','Для макетов на компьютере установите два файла TTF. Для сайта нужны только WOFF2. Это переменные шрифты из проекта iiRest с кириллицей, латиницей и знаком рубля. Набор символов ограничен. Сохраните обе лицензии OFL при передаче шрифтов.')
def core(p):
    for d in [L/'svg',L/'png',L/'pdf',APP,FONT,T,WEB,QA]:d.mkdir(exist_ok=True,parents=True)
    word_fonts()
    for variant in versions:
        for kind,ratio in [('logo',255/72),('icon',1)]:
            pic=logo(kind,variant)
            for w in ([510,2040] if kind=='logo' else [64,256,1024]):
                draw(p,pic,w,round(w/ratio),L/'png'/f'{kind}-{variant}-{w}.png')
            if variant in ['navy','mono']:
                wid=255 if kind=='logo' else 72
                setpage(p,'<style>@page{size:'+str(wid)+'mm 72mm;margin:0}svg{width:100%;height:100vh}</style>'+pic,round(wid*96/25.4),272)
                printpdf(p,L/'pdf'/f'{kind}-{variant}.pdf')
    def tile(back,rev=False,safe=14):
        inner=logo('icon','reverse' if rev else 'navy')
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><rect width="100" height="100" fill="{back}"/>'+inner.replace('width="72" height="72"',f'x="{safe}" y="{safe}" width="{100-safe*2}" height="{100-safe*2}"')+'</svg>'
    for name,col,rev in [('navy','#193856',True),('ivory','#F6F4EF',False)]:
        art=tile(col,rev,18)
        write(APP/f'avatar-{name}.svg',art)
        draw(p,art,1024,1024,APP/f'avatar-{name}.png')
    for n,filename in [(180,'apple-touch-icon'),(192,'app-192'),(512,'app-512')]:
        draw(p,tile('#193856',True,16),n,n,APP/(filename+'.png'))
    fav=logo('icon').replace('fill="#193856"','class="base" fill="#193856"').replace('</svg>','<style>@media(prefers-color-scheme:dark){.base{fill:#fff}}</style></svg>')
    write(APP/'favicon.svg',fav)
    images=[]
    for n in [16,32,48]:
        target=APP/f'favicon-{n}.png'
        draw(p,tile('#193856',True,6),n,n,target)
        images.append((n,target.read_bytes()))
    offset=6+len(images)*16
    ico=struct.pack('<HHH',0,1,len(images))
    for n,raw in images:
        ico+=struct.pack('<BBBBHHII',n,n,0,0,1,32,len(raw),offset)
        offset+=len(raw)
    (APP/'favicon.ico').write_bytes(ico+b''.join(raw for _,raw in images))
    colors=dict(navy='#193856',amber='#D48B30',ink='#182E46',ivory='#F6F4EF',action='#204973',link='#1E476A',white='#FFFFFF',mono='#101A22',secondary='#516273',line='#D6DDE3')
    tokens={'color':colors,'font':{'display':'Geologica','text':'Golos Text'},'radius':{'button':'6px','sheet':'3px'},'spacing':['4px','8px','12px','16px','24px','32px','48px','64px'],'logo':{'widthRatio':'255/72','clearSpace':'25% of SVG height','minWidthPx':96,'iconMinPx':16}}
    write(WEB/'tokens.json',json.dumps(tokens,indent=2))
    write(WEB/'iirest.css',css_fonts(False)+':root{\n'+''.join(f'  --ii-{k}: {v};\n' for k,v in colors.items())+'''
  --ii-heading: "Geologica", sans-serif;
  --ii-text: "Golos Text", sans-serif;
  --ii-button-radius: 6px;
  --ii-panel-radius: 3px;
}
.ii-heading{font:540 clamp(2.25rem,4.8vw,4.5rem)/1.04 var(--ii-heading);letter-spacing:-.047em;color:var(--ii-ink)}
.ii-text{font:400 1.0625rem/1.55 var(--ii-text);color:var(--ii-ink)}
.ii-button{display:inline-flex;align-items:center;justify-content:center;padding:16px 24px;background:var(--ii-action);border:0;border-radius:var(--ii-button-radius);color:#fff;font:520 1rem/1.3 var(--ii-text);text-decoration:none;cursor:pointer}
.ii-button:hover{background:var(--ii-ink)}
.ii-button:focus-visible{outline:3px solid var(--ii-amber);outline-offset:4px}
.ii-data{font-variant-numeric:tabular-nums;text-align:right}
.ii-logo{height:40px;width:auto;display:block}
@media(max-width:700px){.ii-logo{height:31px}}
''')
    write(WEB/'head.html','''<!-- Пути от корня комплекта. При публикации укажите пути вашего сайта. -->
<link rel="icon" href="02-digital/favicon.ico" sizes="any">
<link rel="icon" href="02-digital/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="02-digital/apple-touch-icon.png">
<meta name="theme-color" content="#193856">
<link rel="stylesheet" href="05-web/iirest.css">
''')
    # The approved SVGs and standalone design studies are versioned in the kit.
    for name in ['home.html','audit.html','buyer.png']:
        if not (WEB/name).is_file():raise FileNotFoundError(WEB/name)
    for w,h in [(1440,900),(390,844)]:
        p.set_viewport_size({'width':w,'height':h})
        p.goto((WEB/'home.html').as_uri())
        p.evaluate('document.fonts.ready')
        p.evaluate("document.querySelector('img').decode()")
        p.screenshot(path=QA/f'home-{w}.png')
    for audit in [False,True]:
        name='audit' if audit else 'home'
        title='Экспресс-аудит<br>закупок ресторана' if audit else 'Персональный<br>закупщик для<br>ресторана'
        note='Сравним цены и оценим возможную экономию' if audit else 'Опыт команды и собственная платформа'
        setpage(p,'<style>'+css_fonts()+'''
        body{font:23px "Golos Text";background:#193856;color:white;position:relative;height:630px}
        .logo{width:204px}.logo svg{width:100%;height:auto}
        h1{font:540 68px/1.06 Geologica;letter-spacing:-.05em;margin:98px 0 29px}
        main{padding:58px 0 0 62px}img{position:absolute;right:0;top:0;height:630px;width:509px;object-fit:cover;object-position:58% center}
        p{border-left:4px solid #D48B30;padding-left:14px;font-size:22px}
        small{position:absolute;bottom:46px;left:64px;font-size:21px;color:#f6f4ef}
        </style><main><div class="logo">'''+logo('logo','reverse')+'</div><h1>'+title+'</h1><p>'+note+'</p><small>iirest.ru'+('/audit/' if audit else '')+'</small></main><img src="'+uri(WEB/'buyer.png')+'">',1200,630)
        p.screenshot(path=APP/('og-'+name+'.png'))
    print('Master files, icons, social covers and site examples rendered')
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        core(b.new_page(reduced_motion='reduce'))
        b.close()
