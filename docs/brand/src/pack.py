from assets import *
import fitz
from PIL import Image
import xml.etree.ElementTree as ET
def pack():
    write(KIT/'README.md',read(S/'README.md').lstrip('\ufeff'))
    for f in KIT.rglob('*.svg'):ET.parse(f)
    for f in KIT.rglob('*.pdf'):
        doc=fitz.open(f)
        assert len(doc)==(10 if f.name.startswith('iiRest') else 1),f
        if f.parent==L/'pdf':assert doc[0].get_drawings()
    for f in (L/'png').glob('*.png'):
        im=Image.open(f)
        assert im.mode=='RGBA' and im.getextrema()[3]==(0,255), f
    assert len(Image.open(APP/'favicon.ico').ico.sizes())==3
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        p=b.new_page()
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)[:120]))
        for f in [KIT/'index.html',WEB/'audit.html',WEB/'home.html',T/'signature.html']:
            for w in [390,1440] if f.parent!=T else [1440]:
                p.set_viewport_size({'width':w,'height':844})
                p.goto(f.as_uri())
                p.evaluate('document.fonts.ready')
                p.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
                print(f.name,w,p.evaluate('document.documentElement.scrollWidth'))
                if f.name=='audit.html' and w==390:p.screenshot(path=QA/'audit.png')
        assert not errors,errors
        b.close()
    zpath=B/'iiRest-Fold.zip'
    with ZipFile(zpath,'w',ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(KIT.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(B).as_posix())
    with ZipFile(zpath) as z:
        assert z.testzip()==None
        print(len(z.namelist()),'files',zpath.stat().st_size, 'bytes')
if __name__=='__main__':pack()
