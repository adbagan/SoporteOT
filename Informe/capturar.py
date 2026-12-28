# Prueba la aplicación en un navegador y toma las capturas del informe.
import json, os, subprocess, time, urllib.request, csv, io
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(AQUI, 'capturas')
URL = 'http://localhost:3100'

try:
    urllib.request.urlopen(URL, timeout=3); hijo = None
except OSError:
    hijo = subprocess.Popen(['node', os.path.join(AQUI, '..', 'servidor.js')], stdout=subprocess.DEVNULL)
    time.sleep(2)

res = {}
try:
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch()
        except Exception:
            nav = p.chromium.launch(channel='msedge')
        pg = nav.new_page(viewport={'width': 1366, 'height': 900}, locale='es-CL', accept_downloads=True, reduced_motion='reduce')
        errores = []
        pg.on('pageerror', lambda e: errores.append(str(e)))
        pg.on('console', lambda m: m.type == 'error' and errores.append(m.text))
        def listo(): pg.wait_for_selector('#filas tr')
        def foto(n, **k): pg.screenshot(path=os.path.join(CAP, n + '.png'), **k)
        def filas(): return pg.locator('#filas tr').count()
        def col(i): return [r.locator('td').nth(i).inner_text() for r in pg.locator('#filas tr').all()]

        pg.goto(URL); pg.wait_for_selector('#destacados .destacado')
        res['primera_pestana'] = pg.locator('[role=tab]').first.inner_text() + ':' + pg.locator('[role=tab]').first.get_attribute('aria-selected')
        pg.click('#tab-solicitudes'); listo()
        res['alertas'] = pg.locator('.globo').all_inner_texts()
        if res['alertas']:
            foto('13_alerta')
            pg.locator('.globo .cerrar').last.click() if pg.locator('.globo').count() == 1 else pg.click('#cerrar-todas')
        res['primera_fila'] = [pg.locator('#filas tr').first.get_attribute('class'), pg.locator('#filas tr').first.inner_text()[:40]]
        res['pagina1'] = [filas(), pg.inner_text('#pagina')]; res['total'] = pg.inner_text('#estado')
        foto('1_listado', full_page=True)
        pg.select_option('#por-pagina', '5')
        if pg.locator('#siguiente').is_enabled(): pg.click('#siguiente')  # con 5 o menos solicitudes no hay otra página
        res['pagina2'] = [filas(), pg.inner_text('#pagina')]
        pg.select_option('#por-pagina', '10')
        res['orden_secciones'] = pg.evaluate("['resumen','g-prioridad','filas'].map(i=>document.getElementById(i).getBoundingClientRect().top)")
        res['graficos'] = pg.locator('.barra-fila:visible').count()
        # Consistencia: cada gráfico debe sumar lo mismo que las tarjetas.
        datos = json.loads(urllib.request.urlopen(URL + '/api/tickets').read())
        def suma(i): return pg.evaluate("i=>[...document.querySelectorAll('#'+i+' [data-valor]')].reduce((a,e)=>a+Number(e.dataset.valor),0)", i)
        def cuadra(ids, esperado): return {i: (suma(i), esperado) for i in ids if suma(i) != esperado}
        total = len(datos); con_sla = sum(1 for t in datos if t['sla'])
        res['descuadres'] = cuadra(['g-prioridad', 'g-estado', 'g-organizacion', 'g-tema'], total)
        pg.select_option('[data-filtro=status]', 'closed')
        res['descuadres'].update(cuadra(['g-prioridad', 'g-estado', 'g-organizacion'], sum(1 for t in datos if t['status'] == 'closed')))
        pg.click('#limpiar')
        pg.click('#tab-sla'); res['descuadres'].update(cuadra(['g-sla', 'g-sla-prioridad', 'g-sla-tema'], con_sla))
        pg.click('#tab-general'); pg.wait_for_timeout(900)
        res['descuadres'].update(cuadra(['g-dias', 'g-gen-estado', 'g-gen-prioridad', 'g-gen-organizacion', 'g-gen-tema', 'g-gen-severidad', 'g-gen-asignado'], total))
        res['asignados'] = pg.locator('#g-gen-asignado .barra-fila').all_inner_texts()
        res['donas'] = pg.evaluate("""[...document.querySelectorAll('.dona svg')].flatMap(s => {
            const a = [...s.querySelectorAll('circle[data-valor]')], t = a.reduce((x, c) => x + Number(c.dataset.valor), 0);
            let ini = 0;
            return a.filter(c => { const l = c.dataset.valor * 100 / t, d = parseFloat(c.getAttribute('stroke-dasharray').split(' ')[0]),
              o = Number(c.getAttribute('stroke-dashoffset')), mal = Math.abs(l - d) > .8 || Math.abs(((125 - ini) % 100) - o) > .01
                || Math.abs(c.getAttribute('stroke-dasharray').split(' ').reduce((x, y) => x + Number(y), 0) - 100) > .01; ini += l; return mal; })
              .map(c => c.dataset.valor); }).length""")
        cerradas = sum(1 for t in datos if t['status'] == 'closed')
        res['tarjetas'] = [int(x) for x in pg.locator('#resumen .tarjeta strong').all_text_contents()]
        res['tarjetas_cuadran'] = res['tarjetas'][0] == total and sum(res['tarjetas'][1:]) == total
        res['avance'] = [int(x) for x in pg.locator('#g-avance li b').all_text_contents()]
        res['avance_cuadra'] = res['avance'] == [cerradas, total - cerradas] and suma('g-avance') == total and suma('g-avance-organizacion') == total
        res['columnas'] = {t: pg.evaluate("t => { document.querySelector('#tab-'+t).click(); return [...document.querySelectorAll('#panel-'+t+' .rejilla')].map(r => getComputedStyle(r).gridTemplateColumns.split(' ').length + ':' + r.children.length) }", t) for t in ['solicitudes','sla','general']}
        pg.click('#tab-general')
        pg.click('#tab-solicitudes')
        res['org_defecto'] = [pg.locator(s).evaluate("e=>e.selectedOptions[0].text") for s in ['#org-solicitudes', '#sla-organizacion']]
        malas = {}
        for org in sorted({t['organization'] for t in datos}) + ['']:
            esperado = sum(1 for t in datos if not org or t['organization'] == org)
            sla_esperado = sum(1 for t in datos if t['sla'] and (not org or t['organization'] == org))
            pg.select_option('#org-solicitudes', org)
            malas.update(cuadra(['g-prioridad', 'g-estado', 'g-organizacion', 'g-tema'], esperado))
            if pg.locator('#resumen .tarjeta strong').first.inner_text() != str(esperado) or f'{esperado} de {total}' not in pg.inner_text('#estado'): malas[org or 'Todas'] = 'solicitudes'
            pg.click('#tab-sla')
            malas.update(cuadra(['g-sla', 'g-sla-prioridad', 'g-sla-tema'], sla_esperado))
            horas = pg.evaluate("[...document.querySelectorAll('#g-horas-tema .tramo')].reduce((a,e)=>a+ +e.dataset.horas,0)")
            if abs(horas - sum(t.get('loggedHours') or 0 for t in datos if not org or t['organization'] == org)) > 0.001: malas[org or 'Todas'] = 'horas'
            if pg.input_value('#sla-organizacion') != org or pg.locator('#sla-resumen .tarjeta strong').first.inner_text() != str(sla_esperado): malas[org or 'Todas'] = 'sla'
            pg.click('#tab-solicitudes')
        res['por_organizacion'] = malas
        pg.select_option('#org-solicitudes', 'Alaya'); foto('16_organizacion')
        pg.click('#limpiar')
        pg.click('#tab-general')
        res['destacados'] = pg.locator('#destacados').inner_text().split('\n')
        foto('12_general', full_page=True)
        pg.click('#tab-sla'); pg.wait_for_timeout(900); res['sla'] = pg.locator('#sla-filas tr').count(); foto('10_sla', full_page=True)
        res['graficos_sla'] = pg.locator('.barra-fila:visible').count()
        pg.select_option('#sla-situacion', 'vencido'); res['sla_vencidas'] = pg.locator('#sla-filas tr').count()
        with pg.expect_download() as ds:
            pg.click('#exportar')
        res['csv_sla'] = len(list(csv.reader(io.StringIO(open(ds.value.path(), encoding='utf-8-sig', newline='').read()), delimiter=';'))) - 1
        pg.click('#sla-limpiar')
        pg.click('#tab-solicitudes')
        pg.locator('#filas tr').nth(1).hover(); pg.wait_for_timeout(500); foto('11_cursor')
        pg.click('#cabecera button:has-text("Creado")')
        f = [r.locator('td').nth(8).inner_text() for r in pg.locator('#filas tr:not(.critica)').all()]; res['orden'] = f == sorted(f, key=lambda x: x.split('-')[::-1]); foto('2_orden')
        pg.click('#limpiar')
        pg.fill('#buscar', 'evaluacion'); res['busqueda'] = filas(); foto('3_busqueda')
        pg.click('#limpiar')
        baja = next(t['priority'] for t in datos if t['status'] == 'closed')  # una combinación que exista en los datos
        pg.select_option('[data-filtro=status]', 'closed'); pg.select_option('[data-filtro=priority]', baja)
        res['filtro_prioridad'] = pg.locator('[data-filtro=priority]').evaluate('e=>e.selectedOptions[0].text')
        res['filtro'] = filas(); res['filtro_ok'] = set(col(5)) == {'Terminada'} and set(col(6)) == {res['filtro_prioridad']}
        foto('4_filtros')
        res['resumen'] = pg.locator('#resumen').inner_text().split('\n')
        with pg.expect_download() as d:
            pg.click('#exportar')
        texto = open(d.value.path(), encoding='utf-8-sig', newline='').read()
        tabla = list(csv.reader(io.StringIO(texto), delimiter=';'))
        res['csv_filas'] = len(tabla) - 1
        res['csv_columnas'] = len(tabla[0])
        res['csv_parejo'] = all(len(x) == len(tabla[0]) for x in tabla)
        pg.click('#limpiar')
        pg.locator('#filas tr', has_text='INT-1').click()
        res['detalle'] = pg.locator('#detalle').is_visible()
        foto('5_detalle')
        pg.keyboard.press('Escape'); res['cierra'] = not pg.locator('#detalle').is_visible()
        pg.route('**/api/tickets', lambda r: r.fulfill(status=502, content_type='application/json',
                 body=json.dumps({'error': 'No hay conexión con la API o tardó demasiado'})))
        errores_antes = list(errores)
        pg.click('#actualizar'); pg.wait_for_selector('#estado:has-text("No se pudieron")')
        res['error'] = pg.inner_text('#estado'); foto('6_error', clip={'x': 0, 'y': 0, 'width': 1366, 'height': 520})
        pg.unroute('**/api/tickets')
        pg.click('#actualizar'); listo(); res['reintento'] = pg.inner_text('#estado')
        pg.set_viewport_size({'width': 390, 'height': 800})
        res['movil_sin_desborde'] = pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        foto('7_movil')
        pg.set_viewport_size({'width': 1366, 'height': 900})
        pg.click('nav a:has-text("Configuración")'); pg.wait_for_selector('#config-endpoints tr')
        res['config'] = pg.locator('#vista-configuracion').is_visible() and not pg.locator('#vista-dashboard').is_visible()
        for b in pg.locator('#arbol-alertas .rama .expandir').all()[0:2]: b.click()
        for c in pg.locator('#arbol-alertas input[data-tipo=nuevas]:visible').all(): c.check()
        pg.wait_for_timeout(500); res['globos_config'] = pg.locator('.globo').count()
        foto('8_configuracion', full_page=True)
        if pg.locator('#cerrar-todas').count(): pg.click('#cerrar-todas')
        pg.click('nav a:has-text("Informe")')
        pg.wait_for_selector('#vista-informe', state='visible')
        res['informe_tablas'] = pg.locator('#informe-tablas .panel:visible').count()
        foto('9_informe', full_page=True)
        pg.click('#tab-generar')
        res['orgs_informe'] = pg.locator('#informe-org option').all_inner_texts()
        res['informes'] = {}
        pg.click('#informe-tipos summary')
        casillas = pg.locator('#informe-tipos input')
        for nombre, marcas in (('solicitudes', (True, False)), ('sla', (False, True)), ('ambos', (True, True))):
            for i, m in enumerate(marcas): casillas.nth(i).set_checked(m)
            res['informes'][nombre] = [pg.locator('#informe-documento .hoja').count(), pg.locator('#informe-documento section').count()]
        # Informe contra los datos de la API: gráficos, críticas y altas y horas, por organización.
        api = pg.evaluate("fetch('/api/tickets').then(r => r.json())")
        api = api if isinstance(api, list) else api['data']
        num = lambda x: float(x.replace('h', '').replace('.', '').replace(',', '.'))
        res['informe_descuadres'] = {}
        NOMBRES = {'critical': 'Crítica', 'high': 'Alta', 'medium': 'Media', 'low': 'Baja'}
        def informe_periodo(lista):
            doc = '#informe-documento '
            horas = lambda l: round(sum(t.get('loggedHours') or 0 for t in l), 2)
            vistos, esperado = {}, {}
            filas = [f.locator('td').all_inner_texts() for f in pg.locator(doc + '.semana tr:has(td):not(.total)').all()]
            vistos['solicitudes'] = {c[0]: (c[2], num(c[4])) for c in filas}
            esperado['solicitudes'] = {t['code']: (NOMBRES.get(t['priority'], t['priority']), t.get('loggedHours') or 0) for t in lista}
            if lista:
                vistos['total_destacado'] = num(pg.locator(doc + '.total-horas strong').inner_text())
                vistos['total_tabla'] = num(pg.locator(doc + '.semana tr.total td').last.inner_text())
                esperado['total_destacado'] = esperado['total_tabla'] = horas(lista)
            temas = {}
            for t in lista: temas[t.get('type') or '—'] = temas.get(t.get('type') or '—', 0) + 1
            dona = pg.locator(doc + 'section:has(h3:has-text("Solicitudes por tema")) .dona li')
            vistos['temas'] = sorted(int(x) for x in dona.locator('b').all_inner_texts()); esperado['temas'] = sorted(temas.values())
            quien = {(t['assignee'] or {}).get('name') or (t['assignee'] or {}).get('email') or 'Sin asignar' if t.get('assignee') else 'Sin asignar' for t in lista}
            seccion = pg.locator(doc + 'section:has(h3:has-text("Horas consumidas por asignado"))')
            vistos['asignados'] = seccion.locator('.barra-fila').count(); esperado['asignados'] = len(quien)
            vistos['horas_asignados'] = num(seccion.locator('[id$=-total]').inner_text().split(':')[1].strip().rstrip('.'))
            esperado['horas_asignados'] = horas(lista)
            tabla = pg.locator(doc + 'table.vencidas tr:has(td)')
            if tabla.count() or pg.locator(doc + 'h2:has-text("Solicitudes vencidas")').count():
                vistos['vencidas'] = sorted(f.locator('td').first.inner_text() for f in tabla.all())
                esperado['vencidas'] = sorted(t['code'] for t in lista if (t.get('sla') or {}).get('overdue'))
            return vistos, esperado
        for org in [''] + sorted({t['organization'] for t in api if t.get('organization')}):
            pg.select_option('#informe-org', org)
            lista = [t for t in api if not org or t['organization'] == org]
            v = informe_periodo(lista)
            vistos, esperado = v
            ultimos = {}
            for t in lista:
                e = sorted([x for x in t.get('timeEntries') or [] if (x.get('detail') or '').strip()], key=lambda x: x['createdAt'])
                ultimos[t['code']] = e[-1]['detail'].strip()[:150] if e else 'Sin comentarios'
            vistos['comentarios'] = {c[0]: (c[2], c[3].rstrip('…')) for c in (f.locator('td').all_inner_texts() for f in pg.locator('#informe-documento .comentarios:not(.vencidas) tr').all()[1:])}
            esperado['comentarios'] = {t['code']: (NOMBRES.get(t['priority'], t['priority']), ultimos[t['code']]) for t in lista}
            total_sla = pg.locator('#informe-documento section:has(h3:has-text("Horas consumidas por tema")) [id$=-total]').inner_text()
            vistos['horas_sla'] = num(total_sla.split(':')[1].strip().rstrip('.'))
            esperado['horas_sla'] = sum(t.get('loggedHours') or 0 for t in lista)
            mal = {k: [vistos[k], esperado[k]] for k in esperado if vistos[k] != esperado[k]}
            if mal: res['informe_descuadres'][org or 'Todas'] = mal
        pg.select_option('#informe-org', '')
        pg.evaluate("document.getElementById('alertas').hidden = true")
        pg.locator('#informe-documento .comentarios').first.locator('xpath=..').screenshot(path=os.path.join(CAP, '23_comentarios.png'))
        pg.evaluate("document.getElementById('alertas').hidden = false")
        # La lista de organizaciones manda también en Datos y suma sola las nuevas.
        res['datos_descuadres'] = {}
        pg.click('#tab-datos')
        for org in [''] + sorted({t['organization'] for t in api if t.get('organization')}):
            pg.select_option('#informe-org', org)
            n = sum(1 for t in api if not org or t['organization'] == org)
            sumas = [sum(int(x) for x in p.locator('td:last-child').all_inner_texts()) for p in pg.locator('#informe-tablas .panel').all()]
            if sumas != [n] * 6: res['datos_descuadres'][org or 'Todas'] = [sumas, n]
        pg.select_option('#informe-org', '')
        res['org_nueva'] = pg.evaluate("""() => {
          tickets.push({ ...tickets[0], id: 'nueva', organization: 'Organización nueva' });
          mostrarInforme();
          const esta = [...document.getElementById('informe-org').options].some(o => o.value === 'Organización nueva');
          tickets.pop(); mostrarInforme();
          return esta;
        }""")
        # Filtros año, mes y semana: solo días hábiles, contra los datos de la API.
        from datetime import date, datetime, timedelta
        res['fechas_descuadres'] = {}
        libres = pg.evaluate('[...FERIADOS]')
        dia = lambda t: datetime.fromisoformat(t['createdAt'].replace('Z', '+00:00')).astimezone().date()
        lunes = lambda d: (d - timedelta(days=d.weekday())).isoformat()
        habil = lambda d: d.weekday() < 5 and d.isoformat() not in libres
        valores = lambda i: pg.eval_on_selector_all(f'#informe-{i} option', 'o => o.map(x => x.value).filter(Boolean)')
        res['anios'] = valores('anio')
        def comprobar(cumple, nombre):
            n = sum(1 for t in api if habil(dia(t)) and cumple(dia(t)))
            sumas = [sum(int(x) for x in p.locator('td:last-child').all_inner_texts()) for p in pg.locator('#informe-tablas .panel').all()]
            enc = pg.locator('#informe-documento .informe-cabecera .datos').first.text_content()
            v, e = informe_periodo([t for t in api if habil(dia(t)) and cumple(dia(t))])
            if v != e: res['fechas_descuadres'][nombre + ' informe'] = [v, e]
            if (n and sumas != [n] * 6) or f'· {n} solicitud' not in enc: res['fechas_descuadres'][nombre] = [sumas, n, enc]
        pg.select_option('#informe-anio', '2026'); comprobar(lambda d: d.year == 2026, '2026')
        for mes in valores('mes'):
            pg.select_option('#informe-mes', mes)
            comprobar(lambda d: d.strftime('%Y-%m') == f'2026-{mes}', mes)
            for sem in valores('semana'):
                pg.select_option('#informe-semana', sem)
                comprobar(lambda d: d.strftime('%Y-%m') == f'2026-{mes}' and lunes(d) == sem, sem + '/' + mes)
            pg.select_option('#informe-semana', '')
        pg.select_option('#informe-mes', '11'); res['semanas_noviembre'] = pg.locator('#informe-semana option').all_inner_texts()
        pg.select_option('#informe-mes', '12'); res['semanas_diciembre'] = pg.locator('#informe-semana option').all_inner_texts()
        if pg.locator('#cerrar-todas').count() and pg.locator('#cerrar-todas').is_visible(): pg.click('#cerrar-todas')
        foto('22_periodo')
        pg.click('#tab-generar')
        pg.evaluate("document.getElementById('alertas').hidden = true")
        pg.locator('#informe-documento .semana').first.locator('xpath=..').screenshot(path=os.path.join(CAP, '24_semana.png'))
        pg.locator('#informe-documento table.vencidas').first.locator('xpath=..').screenshot(path=os.path.join(CAP, '25_vencidas.png'))
        pg.evaluate("document.getElementById('alertas').hidden = false")
        pg.select_option('#informe-anio', '')
        foto('20_generar')
        pg.keyboard.press('Escape'); res['lista_cierra'] = not casillas.first.is_visible()
        pg.click('#tab-datos')
        pg.click('nav a:has-text("Dashboard")'); res['vuelve'] = pg.inner_text('#estado')
        pg.click('nav a:has-text("Informe")'); pg.reload(); pg.wait_for_function('tickets.length > 0')
        res['al_actualizar'] = [pg.inner_text('#titulo'), pg.locator('#vista-dashboard').is_visible(), pg.inner_text('#version')]
        res['errores_js'] = errores_antes
        nav.close()
finally:
    if hijo: hijo.kill()
json.dump(res, open(os.path.join(AQUI, 'resultados.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=True, indent=1))
