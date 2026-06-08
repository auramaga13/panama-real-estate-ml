import re
import os

print('=== Archivos debug disponibles ===')
debug_files = []
for f in os.listdir('data/raw'):
    if f.startswith('debug'):
        debug_files.append(f)
        print(' ', f)

if not debug_files:
    print('No hay archivos debug.')
    exit()

debug_file = 'data/raw/' + debug_files[0]
print('\nAnalizando:', debug_file)

with open(debug_file, 'r') as f:
    html = f.read()

print('\n=== Palabras clave de paginacion ===')
for word in ['next', 'Next', 'page', 'pagin', 'Siguiente', 'arrow']:
    count = html.lower().count(word.lower())
    print('  "' + word + '":', count, 'veces')

print('\n=== Clases CSS con "page" o "next" ===')
matches = re.findall(r'class="[^"]*(?:page|pagi|next)[^"]*"', html, re.IGNORECASE)
for m in list(set(matches))[:20]:
    print(' ', m)

print('\n=== Links con "page" en href ===')
page_links = re.findall(r'href="([^"]*page[^"]*)"', html, re.IGNORECASE)
for link in list(set(page_links))[:20]:
    print(' ', link)

print('\n=== Elementos con texto Next/Siguiente ===')
next_els = re.findall(r'<[^>]*>(?:[^<]*(?:Next|Siguiente)[^<]*)</[^>]*>', html, re.IGNORECASE)
for el in next_els[:10]:
    if len(el) < 200:
        print(' ', el)

print('\n=== Numeros de pagina en links ===')
page_nums = re.findall(r'>\s*(\d{1,3})\s*</a>', html)
if page_nums:
    print('  Numeros:', page_nums[:20])
else:
    print('  No se encontraron')