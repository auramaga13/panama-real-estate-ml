import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

top = pd.read_csv('outputs/top_oportunidades.csv')
apt = pd.read_csv('outputs/ofertas_apartamento.csv')
casa = pd.read_csv('outputs/ofertas_casa.csv')
rank = pd.read_csv('outputs/ranking_plusvalia.csv')
print('Top:', len(top), '| Apt:', len(apt), '| Casa:', len(casa), '| Zonas:', len(rank))

wb = Workbook()
header_fill = PatternFill('solid', fgColor='1B4F72')
header_font = Font(bold=True, color='FFFFFF', size=11, name='Arial')
title_font = Font(bold=True, size=14, name='Arial', color='1B4F72')
normal_font = Font(size=10, name='Arial')
money_font = Font(size=10, name='Arial', color='2E7D32')
deal_font = Font(size=10, name='Arial', color='C62828', bold=True)
link_font = Font(size=10, name='Arial', color='1565C0', underline='single')
excelente_fill = PatternFill('solid', fgColor='C8E6C9')
buena_fill = PatternFill('solid', fgColor='FFF9C4')
moderada_fill = PatternFill('solid', fgColor='FFE0B2')
alta_fill = PatternFill('solid', fgColor='A5D6A7')
media_fill = PatternFill('solid', fgColor='FFF59D')
baja_fill = PatternFill('solid', fgColor='EF9A9A')
alt_fill = PatternFill('solid', fgColor='F5F5F5')
thin_border = Border(
    left=Side(style='thin', color='BDBDBD'),
    right=Side(style='thin', color='BDBDBD'),
    top=Side(style='thin', color='BDBDBD'),
    bottom=Side(style='thin', color='BDBDBD'),
)

def style_header(ws, row, cols):
    for col in range(1, cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        cell.border = thin_border

def style_row(ws, row, cols, alt=False):
    for col in range(1, cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = normal_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        if alt:
            cell.fill = alt_fill

def safe_int(val):
    try:
        if pd.notna(val):
            return int(val)
    except:
        pass
    return ''

# SHEET 1: TOP OPORTUNIDADES
ws1 = wb.active
ws1.title = 'Top Oportunidades'
ws1.merge_cells('A1:M1')
ws1['A1'] = 'TOP OPORTUNIDADES DE INVERSION - PANAMA (Modelo v3, R2=0.83)'
ws1['A1'].font = title_font
ws1['A1'].alignment = Alignment(horizontal='center')
ws1.merge_cells('A2:M2')
ws1['A2'] = 'Apartamentos con precio bajo + zona con plusvalia. Score = 50% precio + 50% plusvalia.'
ws1['A2'].font = Font(size=10, name='Arial', italic=True, color='666666')
ws1['A2'].alignment = Alignment(horizontal='center')

h = ['Barrio', 'M2', 'Hab', 'Banos', 'Piso', 'Vista', 'Amenidades',
     'Precio Lista', 'Valor Estimado', 'Ahorro', 'Score', 'Recomendacion', 'Link']
for i, t in enumerate(h):
    ws1.cell(row=4, column=i+1, value=t)
style_header(ws1, 4, len(h))

tc = top[(top.get('valor_estimado', 0) > 50000)].sort_values('opportunity_score', ascending=False)
for idx, (_, r) in enumerate(tc.head(50).iterrows()):
    row = 5 + idx
    ahorro = safe_int(r.get('valor_estimado', 0) - r.get('precio', 0))
    rec = str(r.get('recomendacion', ''))
    vals = [
        str(r.get('barrio', '')), safe_int(r.get('metros_cuadrados')),
        safe_int(r.get('habitaciones')), safe_int(r.get('banos')),
        safe_int(r.get('piso')),
        str(r.get('vista', '')) if pd.notna(r.get('vista')) else '',
        safe_int(r.get('total_amenidades')),
        safe_int(r.get('precio')), safe_int(r.get('valor_estimado')),
        ahorro, round(r.get('opportunity_score', 0), 1),
        rec, str(r.get('url', '')),
    ]
    for c, v in enumerate(vals):
        ws1.cell(row=row, column=c+1, value=v)
    ws1.cell(row=row, column=8).number_format = '$#,##0'
    ws1.cell(row=row, column=9).number_format = '$#,##0'
    ws1.cell(row=row, column=9).font = money_font
    ws1.cell(row=row, column=10).number_format = '$#,##0'
    ws1.cell(row=row, column=10).font = deal_font
    ws1.cell(row=row, column=13).font = link_font
    style_row(ws1, row, len(h), alt=(idx % 2 == 1))
    if 'EXCELENTE' in rec:
        ws1.cell(row=row, column=12).fill = excelente_fill
    elif 'BUENA' in rec:
        ws1.cell(row=row, column=12).fill = buena_fill
    elif 'MODERADA' in rec:
        ws1.cell(row=row, column=12).fill = moderada_fill

for c, w in zip(range(1, 14), [16, 6, 5, 6, 5, 20, 10, 14, 16, 14, 8, 24, 45]):
    ws1.column_dimensions[get_column_letter(c)].width = w

# SHEET 2: OFERTAS APARTAMENTOS
ws2 = wb.create_sheet('Ofertas Apartamentos')
ws2.merge_cells('A1:L1')
ws2['A1'] = 'APARTAMENTOS SUBVALUADOS (Modelo v3, R2=0.83)'
ws2['A1'].font = title_font
ws2['A1'].alignment = Alignment(horizontal='center')
ws2.merge_cells('A2:L2')
ws2['A2'] = 'El modelo estima que valen mas de lo que piden. Verificar siempre en campo.'
ws2['A2'].font = Font(size=10, name='Arial', italic=True, color='666666')
ws2['A2'].alignment = Alignment(horizontal='center')

h2 = ['Barrio', 'M2', 'Hab', 'Banos', 'Piso', 'Vista', 'Amenidades',
      'Precio Lista', 'Valor Estimado', 'Ahorro', 'Descuento %', 'Link']
for i, t in enumerate(h2):
    ws2.cell(row=4, column=i+1, value=t)
style_header(ws2, 4, len(h2))

ac = apt[(apt.get('valor_estimado', 0) > 50000) & (apt.get('descuento_pct', 0) < 80)].sort_values('descuento_pct', ascending=False)
for idx, (_, r) in enumerate(ac.head(60).iterrows()):
    row = 5 + idx
    ahorro = safe_int(r.get('valor_estimado', 0) - r.get('precio', 0))
    vals = [
        str(r.get('barrio', '')), safe_int(r.get('metros_cuadrados')),
        safe_int(r.get('habitaciones')), safe_int(r.get('banos')),
        safe_int(r.get('piso')),
        str(r.get('vista', '')) if pd.notna(r.get('vista')) else '',
        safe_int(r.get('total_amenidades')),
        safe_int(r.get('precio')), safe_int(r.get('valor_estimado')),
        ahorro, str(round(r.get('descuento_pct', 0), 1)) + '%',
        str(r.get('url', '')),
    ]
    for c, v in enumerate(vals):
        ws2.cell(row=row, column=c+1, value=v)
    ws2.cell(row=row, column=8).number_format = '$#,##0'
    ws2.cell(row=row, column=9).number_format = '$#,##0'
    ws2.cell(row=row, column=9).font = money_font
    ws2.cell(row=row, column=10).number_format = '$#,##0'
    ws2.cell(row=row, column=10).font = deal_font
    ws2.cell(row=row, column=12).font = link_font
    style_row(ws2, row, len(h2), alt=(idx % 2 == 1))

for c, w in zip(range(1, 13), [16, 6, 5, 6, 5, 20, 10, 14, 16, 14, 11, 45]):
    ws2.column_dimensions[get_column_letter(c)].width = w

# SHEET 3: OFERTAS CASAS
ws3 = wb.create_sheet('Ofertas Casas')
ws3.merge_cells('A1:I1')
ws3['A1'] = 'CASAS SUBVALUADAS (Modelo v2, R2=0.72)'
ws3['A1'].font = title_font
ws3['A1'].alignment = Alignment(horizontal='center')
ws3.merge_cells('A2:I2')
ws3['A2'] = 'Verificar siempre en campo antes de invertir.'
ws3['A2'].font = Font(size=10, name='Arial', italic=True, color='666666')
ws3['A2'].alignment = Alignment(horizontal='center')

h3 = ['Barrio', 'M2', 'Hab', 'Banos', 'Precio Lista', 'Valor Estimado',
      'Ahorro', 'Descuento %', 'Link']
for i, t in enumerate(h3):
    ws3.cell(row=4, column=i+1, value=t)
style_header(ws3, 4, len(h3))

cc = casa[(casa.get('valor_estimado', 0) > 0) & (casa.get('descuento_pct', 0) < 80)].sort_values('descuento_pct', ascending=False)
for idx, (_, r) in enumerate(cc.head(60).iterrows()):
    row = 5 + idx
    ahorro = safe_int(r.get('valor_estimado', 0) - r.get('precio', 0))
    vals = [
        str(r.get('barrio', '')), safe_int(r.get('metros_cuadrados')),
        safe_int(r.get('habitaciones')), safe_int(r.get('banos')),
        safe_int(r.get('precio')), safe_int(r.get('valor_estimado')),
        ahorro, str(round(r.get('descuento_pct', 0), 1)) + '%',
        str(r.get('url', '')),
    ]
    for c, v in enumerate(vals):
        ws3.cell(row=row, column=c+1, value=v)
    ws3.cell(row=row, column=5).number_format = '$#,##0'
    ws3.cell(row=row, column=6).number_format = '$#,##0'
    ws3.cell(row=row, column=6).font = money_font
    ws3.cell(row=row, column=7).number_format = '$#,##0'
    ws3.cell(row=row, column=7).font = deal_font
    ws3.cell(row=row, column=9).font = link_font
    style_row(ws3, row, len(h3), alt=(idx % 2 == 1))

for c, w in zip(range(1, 10), [16, 6, 5, 6, 14, 16, 14, 11, 45]):
    ws3.column_dimensions[get_column_letter(c)].width = w

# SHEET 4: RANKING PLUSVALIA
ws4 = wb.create_sheet('Ranking Plusvalia')
ws4.merge_cells('A1:G1')
ws4['A1'] = 'RANKING DE ZONAS POR POTENCIAL DE PLUSVALIA'
ws4['A1'].font = title_font
ws4['A1'].alignment = Alignment(horizontal='center')

h4 = ['#', 'Zona', 'Score', 'Categoria', 'Precio/m2', 'Dist. Metro', 'Propiedades']
for i, t in enumerate(h4):
    ws4.cell(row=3, column=i+1, value=t)
style_header(ws4, 3, len(h4))

rc = rank[rank['precio_m2_mediana'].notna()].sort_values('plusvalia_score', ascending=False)
for idx, (_, r) in enumerate(rc.iterrows()):
    row = 4 + idx
    cat = str(r.get('categoria', r.get('categoria_plusvalia', '')))
    vals = [
        idx + 1, str(r['barrio']), round(r['plusvalia_score'], 1), cat,
        safe_int(r['precio_m2_mediana']),
        str(round(r['dist_metro_promedio'], 1)) + ' km',
        safe_int(r['num_propiedades']),
    ]
    for c, v in enumerate(vals):
        ws4.cell(row=row, column=c+1, value=v)
    ws4.cell(row=row, column=5).number_format = '$#,##0'
    style_row(ws4, row, len(h4), alt=(idx % 2 == 1))
    if cat == 'ALTA':
        ws4.cell(row=row, column=4).fill = alta_fill
    elif cat == 'MEDIA':
        ws4.cell(row=row, column=4).fill = media_fill
    else:
        ws4.cell(row=row, column=4).fill = baja_fill

for c, w in zip(range(1, 8), [5, 20, 8, 12, 12, 12, 13]):
    ws4.column_dimensions[get_column_letter(c)].width = w

# SHEET 5: GLOSARIO
ws5 = wb.create_sheet('Glosario')
ws5.merge_cells('A1:B1')
ws5['A1'] = 'QUE SIGNIFICA CADA COLUMNA?'
ws5['A1'].font = title_font
glosario = [
    ('Barrio', 'Zona donde esta la propiedad'),
    ('M2', 'Tamano en metros cuadrados'),
    ('Hab', 'Numero de habitaciones'),
    ('Banos', 'Numero de banos'),
    ('Piso', 'Piso del edificio (si se encontro)'),
    ('Vista', 'Tipo de vista: mar, ciudad, montana, cinta costera, canal'),
    ('Amenidades', 'Cantidad: piscina, gym, seguridad, balcon, area social, ascensor, A/C, jardin'),
    ('Precio Lista', 'Lo que pide el vendedor (USD)'),
    ('Valor Estimado', 'Lo que el modelo calcula que vale, comparando con propiedades similares'),
    ('Ahorro', 'Diferencia entre valor estimado y precio. Cuanto "ganarias" comprando bajo valor'),
    ('Descuento %', 'Que % mas barata esta vs valor estimado. Mayor = mejor oferta'),
    ('Score', 'Puntuacion 0-100: esta barata? (50%) + la zona sube? (50%)'),
    ('Recomendacion', 'EXCELENTE (75+) | BUENA (55-74) | MODERADA (35-54) | NO RECOMENDADA (<35)'),
    ('Plusvalia Score', 'Potencial de la zona de subir de precio'),
    ('Categoria', 'ALTA = mucho potencial | MEDIA = moderado | BAJA = poco'),
    ('Precio/m2', 'Precio tipico por metro cuadrado en esa zona'),
    ('Dist. Metro', 'Km a la estacion de metro mas cercana'),
    ('Propiedades', 'Cuantas propiedades se analizaron. Mas = mas confiable'),
    ('Link', 'Enlace directo a Encuentra24'),
    ('', ''),
    ('IMPORTANTE', 'Este modelo es una herramienta de filtrado, NO un oraculo. Siempre verifica en persona. R2=0.83 significa que explica el 83% de la variacion, el 17% restante no lo captura.'),
]
ws5.cell(row=3, column=1, value='Columna')
ws5.cell(row=3, column=2, value='Que significa')
style_header(ws5, 3, 2)
for i, (col_name, desc) in enumerate(glosario):
    row = 4 + i
    ws5.cell(row=row, column=1, value=col_name)
    ws5.cell(row=row, column=1).font = Font(bold=True, name='Arial', size=10)
    ws5.cell(row=row, column=2, value=desc)
    ws5.cell(row=row, column=2).font = normal_font
    ws5.cell(row=row, column=2).alignment = Alignment(wrap_text=True)
    for c in range(1, 3):
        ws5.cell(row=row, column=c).border = thin_border

ws5.column_dimensions['A'].width = 20
ws5.column_dimensions['B'].width = 80

wb.save('outputs/Reporte_Inversiones_Panama_v3.xlsx')
print('Reporte guardado en outputs/Reporte_Inversiones_Panama_v3.xlsx')
