from playwright.sync_api import sync_playwright
import pymupdf, json, urllib.request
datos = json.loads(urllib.request.urlopen('http://localhost:3100/api/tickets').read())
with sync_playwright() as p:
    nav = p.chromium.launch(); pg = nav.new_page(viewport={'width':1366,'height':900}); err=[]
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://localhost:3100/#informe'); pg.wait_for_selector('#informe-documento .hoja', state='attached')
    pg.click('#tab-generar')
    pg.evaluate("document.getElementById('alertas').hidden=true")
    print('orgs:', pg.locator('#informe-org option').all_inner_texts(), '| tipos:', pg.locator('#informe-tipo option').all_inner_texts())
    pg.screenshot(path='Informe/capturas/20_generar.png')
    for tipo, org in (('solicitudes',''), ('sla',''), ('solicitudes','Alaya')):
        pg.select_option('#informe-tipo', tipo); pg.select_option('#informe-org', org)
        ruta = f'Informe/capturas/ejemplo_{tipo}_{org or "todas"}.pdf'
        pg.pdf(path=ruta, prefer_css_page_size=True, print_background=True)
        d = pymupdf.open(ruta)
        print(tipo, org or 'todas', 'hojas:', len(d), [ (round(h.rect.width), round(h.rect.height)) for h in d])
        imgs = [h.get_pixmap(dpi=60) for h in d]
        junto = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, sum(i.width for i in imgs) + 10*(len(imgs)-1), imgs[0].height))
        junto.clear_with(90); x = 0
        for i in imgs: i.set_origin(x, 0); junto.copy(i, i.irect); x += i.width + 10
        junto.save(f'Informe/capturas/ejemplo_{tipo}_{org or "todas"}.png')
    print('tablas Datos:', pg.locator('#informe-tablas .panel').count(), '| errores:', err)
    pg.click('nav a[href="#dashboard"]'); pg.click('#tab-sla'); print('pestaña SLA sigue:', pg.locator('#panel-sla').is_visible())
    nav.close()
