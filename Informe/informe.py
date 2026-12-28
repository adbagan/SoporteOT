# Arma el informe Word a partir de las capturas de capturar.py
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

AQUI = os.path.dirname(os.path.abspath(__file__))
d = Document()
s = d.sections[0]
s.page_height, s.page_width = Cm(27.94), Cm(21.59)
s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
for n, t in (('Normal', 10), ('Title', 18), ('Heading 1', 13), ('Heading 2', 11), ('Caption', 9), ('List Number', 10), ('List Bullet', 10)):
    st = d.styles[n]
    st.font.name = 'Arial'; st.font.size = Pt(t)
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        rf.attrib.pop(qn(a), None)
    st.paragraph_format.space_after = Pt(10 if n.startswith(('Heading', 'Title')) else 6)

def campo(p, codigo):
    f = OxmlElement('w:fldSimple'); f.set(qn('w:instr'), codigo); p._p.append(f)

h = s.header.paragraphs[0]; h.text = 'Uso Interno'; h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
pie = s.footer.paragraphs[0]; pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
pie.add_run('Página '); campo(pie, 'PAGE'); pie.add_run(' de '); campo(pie, 'NUMPAGES')

tablas = figuras = 0
def tabla(titulo, filas, anchos):
    global tablas
    tablas += 1
    d.add_paragraph(f'Tabla {tablas}. {titulo}', style='Caption').paragraph_format.keep_with_next = True
    t = d.add_table(rows=0, cols=len(filas[0])); t.style = 'Table Grid'
    for i, f in enumerate(filas):
        celdas = t.add_row().cells
        for j, v in enumerate(f):
            celdas[j].width = Cm(anchos[j]); celdas[j].text = v
            if i == 0: celdas[j].paragraphs[0].runs[0].bold = True
    d.add_paragraph()

def figura(archivo, titulo, ancho=17):
    global figuras
    figuras += 1
    d.add_picture(os.path.join(AQUI, 'capturas', archivo), width=Cm(ancho))
    d.paragraphs[-1].paragraph_format.keep_with_next = True
    d.add_paragraph(f'Figura {figuras}. {titulo}', style='Caption')

def paso(titulo, pasos, archivo, leyenda, **k):
    d.add_heading(titulo, 2)
    for i, x in enumerate(pasos, 1):
        if i == len(pasos): x += f' (ver Figura {figuras + 1}).'
        else: x += '.'
        p = d.add_paragraph(f'{i}. {x}'); p.paragraph_format.keep_with_next = True
    figura(archivo, leyenda, **k)

d.add_paragraph('Aplicación de tickets – Informe final', style='Title')
d.add_paragraph('Fecha: 28-12-2026')

d.add_heading('1. Resumen', 1)
d.add_paragraph('Se construyó una aplicación web local que consulta la API de la ticketera y muestra los tickets de forma ordenada, '
    'con un dashboard de tres pestañas (General, Solicitudes y SLA), gráficos, consulta por organización, búsqueda, filtros, detalle, '
    'alertas flotantes configurables, informes en PDF y exportación a Excel. Los cinco sprints están terminados. '
    'Al momento de las pruebas la API entregó 5 solicitudes.')
tabla('Sprints', [['Sprint', 'Lo construido', 'Estado'],
    ['1', 'Conexión a la API, recorrido de páginas y listado', 'Terminado'],
    ['2', 'Orden por columna, búsqueda y filtros', 'Terminado'],
    ['3', 'Detalle del ticket con campos personalizados', 'Terminado'],
    ['4', 'Tarjetas de resumen y exportación a Excel (archivo CSV)', 'Terminado'],
    ['5', 'Manejo de errores, diseño, pruebas e instructivo', 'Terminado']], [2, 12, 3])

d.add_heading('2. Cómo está hecha', 1)
d.add_paragraph('Un servidor local en Node.js guarda la clave y consulta la API; el navegador solo habla con ese servidor, '
    'que atiende únicamente en este equipo (localhost). No usa librerías externas para funcionar.')
tabla('Archivos de la carpeta C:\\cloude\\app-tickets', [['Archivo', 'Función'],
    ['servidor.js', 'Consulta la API con la clave y entrega la página'],
    ['index.html', 'Pantalla: dashboard, gráficos, tablas, alertas, configuración e informe'],
    ['.env', 'Dirección y clave de la API (no compartir)'],
    ['endpoints.js', 'Lista de endpoints de la API; aquí se agregan los nuevos'],
    ['iniciar.bat', 'Enciende la aplicación y abre el navegador'],
    ['pruebas.js', 'Pruebas automáticas del servidor']], [4, 13])

d.add_heading('3. Pruebas', 1)
d.add_heading('3.1. Servidor, con una API simulada', 2)
tabla('Pruebas del servidor', [['Prueba', 'Resultado'],
    ['Recorre varias páginas y envía la clave', 'Aprobada'],
    ['Clave rechazada: muestra un aviso claro', 'Aprobada'],
    ['Error de la API', 'Aprobada'],
    ['Respuesta con formato inesperado', 'Aprobada'],
    ['Página repetida: no queda en ciclo', 'Aprobada'],
    ['La página no contiene la clave y el archivo .env no es accesible', 'Aprobada']], [13, 4])
d.add_heading('3.2. Aplicación en el navegador, con los datos reales', 2)
tabla('Pruebas de la pantalla', [['Prueba', 'Resultado'],
    ['Listado completo (5 solicitudes)', 'Aprobada'],
    ['Orden por la columna Creado', 'Aprobada'],
    ['Búsqueda «evaluacion», sin tilde (1 ticket)', 'Aprobada'],
    ['Filtros Terminada y Media (1 solicitud)', 'Aprobada'],
    ['Selector de filas por página, gráficos y pestaña SLA', 'Aprobada'],
    ['Exportación: 1 fila filtrada y 19 columnas', 'Aprobada'],
    ['Abrir y cerrar el detalle', 'Aprobada'],
    ['Aviso de error y reintento', 'Aprobada'],
    ['Una solicitud nueva aparece sola, sin perder los filtros', 'Aprobada'],
    ['Prioridad crítica y estado nuevo incluidos en tarjetas y gráficos', 'Aprobada'],
    ['Las sumas de todos los gráficos coinciden con los totales', 'Aprobada'],
    ['Informes en PDF: hoja vertical con dos gráficos por fila', 'Aprobada'],
    ['Último comentario de cada solicitud igual al de la API', 'Aprobada'],
    ['Consulta por organización: tarjetas y gráficos cuadran en cada una', 'Aprobada'],
    ['Horas por tema iguales a las registradas en la API', 'Aprobada'],
    ['Alertas por organización; críticas y nuevas separadas (datos simulados)', 'Aprobada'],
    ['Una organización nueva se agrega sola a las alertas (datos simulados)', 'Aprobada'],
    ['Pantalla angosta (celular) sin desbordes de página', 'Aprobada']], [13, 4])
d.add_paragraph('Alcance: el recorrido de varias páginas se probó con la API simulada, porque la real entrega una sola. '
    'El archivo exportado se verificó leyendo su contenido; no se abrió en Excel.')

d.add_heading('4. Instructivo de uso', 1)
paso('4.1. Abrir la aplicación', ['Abre la carpeta C:\\cloude\\app-tickets',
    'Haz doble clic en iniciar.bat y deja abierta la ventana negra',
    'Se abre el navegador en http://localhost:3100; no abras index.html como archivo'], '1_listado.png', 'Pestaña Solicitudes: resumen, gráficos y listado', ancho=14)
paso('4.1.1. Consultar una organización', ['En las pestañas Solicitudes o SLA busca Organización a consultar, arriba',
    'Deja Todas o elige una: cambian las tarjetas, los gráficos y la tabla de ambas pestañas'], '16_organizacion.png', 'Consulta de una organización', ancho=14)
paso('4.2. Ordenar', ['Haz clic en el título de una columna', 'Haz clic otra vez para invertir el orden',
    'Pulsa Limpiar para volver al orden inicial: estado, prioridad y fecha'], '2_orden.png', 'Orden por fecha de creación')
paso('4.3. Buscar', ['Escribe en Buscar un código, un título o una palabra de la descripción',
    'No importan las mayúsculas ni las tildes'], '3_busqueda.png', 'Resultado de una búsqueda')
paso('4.4. Filtrar', ['Elige valores en Estado, Prioridad, Tipo o Proyecto; la organización se elige arriba de la pestaña',
    'Los filtros se suman y las tarjetas de resumen cuentan solo lo que se ve'], '4_filtros.png', 'Filtros combinados')
paso('4.5. Ver el detalle', ['Haz clic en una fila o en el código del ticket', 'Cierra con el botón Cerrar o la tecla Esc'],
    '5_detalle.png', 'Detalle de un ticket')
d.add_heading('4.6. Exportar a Excel', 2)
for x in ['1. Aplica los filtros que necesites.', '2. Pulsa Exportar a Excel.',
          '3. Abre el archivo tickets_AAAA-MM-DD.csv de tu carpeta de descargas. Contiene solo los tickets visibles, con su detalle.']:
    d.add_paragraph(x)
paso('4.7. Actualizar y errores', ['La aplicación se actualiza sola cada 30 segundos; también puedes pulsar Actualizar',
    'Si aparece un aviso de error, revisa tu conexión o el archivo .env y pulsa Actualizar de nuevo'], '6_error.png', 'Aviso de error')
paso('4.8. Pantalla angosta', ['En una ventana angosta los filtros se acomodan y la tabla se desliza hacia los lados'],
    '7_movil.png', 'Vista angosta', ancho=6)
paso('4.9. Menú: Configuración', ['En el menú lateral elige Configuración',
    'En Alertas flotantes abre una organización del árbol con ▸',
    'Marca sus tipos de aviso; cada organización tiene su propia configuración',
    'Cuando llega una organización nueva, su nombre se agrega solo a la lista, activado y con Criticidad',
    'Se ven hasta 3 una bajo otra; las siguientes quedan encima',
    'Más abajo puedes consultar la dirección de la API y los endpoints'], '8_configuracion.png', 'Vista Configuración')
d.add_paragraph('Versión de la aplicación: 1.3 (se ve bajo el menú lateral). En el menú, bajo AlayIA Tickets, se lee Soporte OneTrust. Al abrir o actualizar la página siempre se muestra el Dashboard.')
paso('4.10. Menú: Informe, pestaña Datos', ['En el menú lateral elige Informe', 'Arriba elige la Organización (por defecto Todas); la elección vale para Datos y Generar informe, y las organizaciones nuevas se agregan solas',
    'Si quieres acotar el período, junto a Organización elige Año (desde 2026), luego Mes y luego Semana; cada semana muestra sus días hábiles y se consideran solo las solicitudes creadas en ellos, sin sábados, domingos ni feriados de Chile; con Todos entran todas',
    'En la pestaña Datos revisa los totales de lo elegido',
    'Pulsa Imprimir o guardar PDF para conservarlo'], '9_informe.png', 'Vista Informe')
paso('4.10.1. Generar un informe en PDF', ['En Informe abre la pestaña Generar informe',
    'Elige la organización (o Todas); las organizaciones nuevas aparecen solas en la lista',
    'Despliega la lista Tipo de informe y marca uno o varios: Resumen de solicitudes y Cumplimiento de SLA y horas; cada uno empieza en hoja nueva',
    'Revisa la vista previa: hoja vertical con dos gráficos por fila, una hoja por cada tipo marcado',
    'En Resumen de solicitudes, bajo los dos primeros gráficos revisa la sección de solicitudes (su título indica la semana elegida): todas las solicitudes del período, sin importar la criticidad, con quién la tiene, horas y el total de horas destacado',
    'En la hoja siguiente están Solicitudes por tema (solo los temas con al menos una solicitud), Solicitudes por asignado',
    'En Cumplimiento de SLA y horas revisa el cumplimiento, el SLA por prioridad, las horas por tema y por asignado; en la hoja siguiente está la tabla completa de Solicitudes vencidas, con criticidad, quién la tiene, fecha de vencimiento y horas',
    'Después de ese resumen viene la hoja Último comentario por solicitud: código, título, criticidad, el detalle más reciente registrado en las horas, con su autor y fecha; si no hay, dice Sin comentarios',
    'Pulsa Descargar PDF, elige Guardar como PDF como destino y pulsa Guardar'], '20_generar.png', 'Pestaña Generar informe', ancho=15)
figura('24_semana.png', 'Solicitudes de la semana con el total de horas', ancho=15)
figura('25_vencidas.png', 'Tabla de solicitudes vencidas', ancho=15)
figura('23_comentarios.png', 'Hoja Último comentario por solicitud', ancho=15)
paso('4.11. Cambiar de página', ['Debajo de la tabla elige cuántas filas ver por página',
    'Usa Anterior y Siguiente; la fila bajo el cursor queda marcada'], '11_cursor.png', 'Fila marcada y tabla paginada')
paso('4.12. Revisar los SLA', ['En el Dashboard elige la pestaña SLA', 'Revisa el resumen y los gráficos de cumplimiento, prioridad, tema y Horas consumidas por tema', 'Filtra por situación o tema; las vencidas aparecen primero'],
    '10_sla.png', 'Pestaña SLA', ancho=15)
paso('4.13. Revisar los gráficos generales', ['El Dashboard se abre en la pestaña General, que es la primera',
    'Revisa lo destacado, el ingreso por día, las terminadas y pendientes (total y por organización) y la distribución por estado, severidad, organización, tema y persona asignada'],
    '12_general.png', 'Pestaña General', ancho=14)
paso('4.14. Atender las críticas nuevas', ['Las solicitudes críticas quedan arriba del listado y en rojo',
    'Si hay una crítica nueva, aparece una alerta a la derecha: usa Ver detalle o ciérrala con la ×',
    'Las alertas aparecen cada vez que entras o actualizas la página',
    'Las críticas y las nuevas van en grupos separados; una solicitud nueva y crítica aparece en los dos',
    'El botón Alertas, arriba, vuelve a mostrar las cerradas; en General hay una tabla con todas las críticas'], '13_alerta.png', 'Alerta de solicitud crítica nueva')
d.save(os.path.join(AQUI, 'Informe_Aplicacion_Tickets.docx'))
print('ok')
