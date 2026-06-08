from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== RE-SCRAPING DESCRIPCIONES + DETALLES ===')
print('Total URLs:', len(df))

options = webdriver.ChromeOptions()
options.add_argument('--window-size=1920,1080')
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_experimental_option('excludeSwitches', ['enable-automation'])
options.add_experimental_option('useAutomationExtension', False)
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=options)
driver.execute_script(
    "Object.defineProperty(navigator, 'webdriver', "
    "{get: function(){return false}})"
)
driver.set_page_load_timeout(20)
print('Chrome abierto. NO LO CIERRES.\n')

def dismiss_popups():
    try:
        for txt in ['Stay in Panama', 'Block', 'No thanks', 'Accept']:
            btns = driver.find_elements(By.XPATH, "//*[contains(text(),'" + txt + "')]")
            for btn in btns:
                try:
                    if btn.is_displayed():
                        btn.click()
                        time.sleep(0.3)
                except:
                    pass
    except:
        pass

def extraer_descripcion_real(soup):
    best = ''
    for div in soup.find_all(['div', 'p', 'section']):
        text = div.get_text(strip=True)
        if 'CarsUsed' in text or 'Publish Ad' in text:
            continue
        if 'Job Offers' in text or 'Motorcycles' in text:
            continue
        if 50 < len(text) < 3000:
            lower = text.lower()
            score = 0
            for kw in ['apartamento', 'apartment', 'casa', 'house', 'terreno',
                        'dormitorio', 'bedroom', 'bano', 'bathroom', 'cocina',
                        'kitchen', 'sala', 'living', 'piscina', 'pool',
                        'estacionamiento', 'parking', 'vista', 'view',
                        'balcon', 'balcony', 'piso', 'floor', 'gym',
                        'seguridad', 'security', 'area social',
                        'metros', 'recamara', 'closet', 'lobby',
                        'remodelado', 'nuevo', 'construccion']:
                if kw in lower:
                    score += 1
            if score > 0 and len(text) > len(best):
                best = text
    return best if best else ''

def extraer_detalles(soup, desc):
    """Extract all extra details from the property page"""
    page_text = soup.get_text().lower()
    all_text = desc.lower() + ' ' + page_text
    data = {}

    # VISTA
    vista_keywords = {
        'mar': ['vista al mar', 'ocean view', 'sea view', 'frente al mar',
                 'beachfront', 'beach front', 'vista oceano'],
        'ciudad': ['vista a la ciudad', 'city view', 'vista ciudad',
                    'vista urbana', 'skyline'],
        'montaña': ['vista a la montana', 'mountain view', 'vista montaña',
                     'vista al volcan', 'volcano view'],
        'parque': ['vista al parque', 'park view', 'garden view',
                    'vista al jardin'],
        'cinta costera': ['cinta costera', 'vista a la cinta'],
        'canal': ['vista al canal', 'canal view', 'panama canal'],
    }
    vistas = []
    for tipo_vista, keywords in vista_keywords.items():
        for kw in keywords:
            if kw in all_text:
                vistas.append(tipo_vista)
                break
    data['vista'] = ', '.join(vistas) if vistas else ''
    data['tiene_vista'] = 1 if vistas else 0

    # PISO
    piso_patterns = [
        r'piso\s+(\d{1,2})', r'floor\s+(\d{1,2})',
        r'(\d{1,2})(?:st|nd|rd|th)\s+floor',
        r'planta\s+(\d{1,2})', r'nivel\s+(\d{1,2})',
        r'(\d{1,2})\s*(?:er|do|to|vo|no)\s*piso',
    ]
    for p in piso_patterns:
        match = re.search(p, all_text)
        if match:
            val = int(match.group(1))
            if 0 < val < 80:
                data['piso'] = val
                break

    # AMENIDADES
    amenidades = {
        'tiene_piscina': ['piscina', 'pool', 'swimming'],
        'tiene_gym': ['gym', 'gimnasio', 'fitness', 'exercise'],
        'tiene_seguridad': ['seguridad', 'security', 'portero', 'lobby',
                             'vigilancia', 'guardia', 'cctv', 'camara', '24 hora'],
        'tiene_balcon': ['balcon', 'balcony', 'terraza', 'terrace'],
        'tiene_jardin': ['jardin', 'garden', 'patio', 'area verde'],
        'tiene_area_social': ['area social', 'social area', 'salon de fiesta',
                               'party room', 'bbq', 'barbecue', 'rooftop'],
        'tiene_ascensor': ['ascensor', 'elevator', 'elevador'],
        'tiene_aire': ['aire acondicionado', 'air conditioning', 'a/c', 'ac central',
                        'minisplit', 'mini split'],
    }
    total_am = 0
    for key, keywords in amenidades.items():
        found = 0
        for kw in keywords:
            if kw in all_text:
                found = 1
                break
        data[key] = found
        total_am += found
    data['total_amenidades'] = total_am

    # ESTADO
    if any(w in all_text for w in ['pre-construccion', 'preconstruccion',
                                     'pre construction', 'en construccion',
                                     'under construction', 'off plan', 'off-plan']):
        data['estado'] = 'Pre-construccion'
    elif any(w in all_text for w in ['remodelado', 'renovado', 'remodeled',
                                       'renovated', 'actualizado', 'updated']):
        data['estado'] = 'Remodelado'
    elif any(w in all_text for w in ['estrenar', 'brand new', 'nueva entrega',
                                       'listo para mudarse', 'move in ready',
                                       'recien terminado']):
        data['estado'] = 'Nuevo'
    else:
        data['estado'] = ''

    # AÑO DE CONSTRUCCION
    ano_patterns = [
        r'construid[oa]\s+en\s+(\d{4})', r'built\s+in\s+(\d{4})',
        r'ano\s+(\d{4})', r'year\s+(\d{4})',
        r'entrega\s+(\d{4})', r'delivery\s+(\d{4})',
        r'completado\s+en\s+(\d{4})', r'completed\s+in\s+(\d{4})',
    ]
    for p in ano_patterns:
        match = re.search(p, all_text)
        if match:
            val = int(match.group(1))
            if 1950 < val < 2030:
                data['ano_construccion'] = val
                break

    return data

# Initialize new columns
new_cols = ['vista', 'tiene_vista', 'piso', 'tiene_piscina', 'tiene_gym',
            'tiene_seguridad', 'tiene_balcon', 'tiene_jardin',
            'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
            'total_amenidades', 'estado', 'ano_construccion']
for col in new_cols:
    if col not in df.columns:
        df[col] = None

total = len(df)
desc_count = 0
detail_count = 0

for i, row in df.iterrows():
    url = row['url']
    if not isinstance(url, str) or not url.startswith('http'):
        continue

    try:
        driver.get(url)
        time.sleep(1.5)
        if i < 3:
            dismiss_popups()

        soup = BeautifulSoup(driver.page_source, 'html.parser')

        # Get real description
        desc = extraer_descripcion_real(soup)
        if desc:
            df.at[i, 'descripcion'] = desc
            desc_count += 1

        # Get all extra details
        detalles = extraer_detalles(soup, desc)
        for key, val in detalles.items():
            if val or val == 0:
                df.at[i, key] = val
        if detalles.get('total_amenidades', 0) > 0 or detalles.get('vista', ''):
            detail_count += 1

        # Progress every 10
        if (i + 1) % 10 == 0:
            pct = (i + 1) * 100 // total
            vista_info = detalles.get('vista', '')
            am = detalles.get('total_amenidades', 0)
            sample = desc[:50] if desc else 'sin desc'
            print('[' + str(i + 1) + '/' + str(total) + '] '
                  + str(pct) + '% | Desc: ' + str(desc_count)
                  + ' | Detalles: ' + str(detail_count)
                  + ' | Vista: ' + (vista_info if vista_info else '-')
                  + ' | Amenidades: ' + str(am))

        # Save every 100
        if (i + 1) % 100 == 0:
            df.to_csv('data/enriched/propiedades_enriquecidas.csv', index=False)
            print('  --- Guardado parcial ---')

        time.sleep(random.uniform(0.5, 1.5))

    except Exception as e:
        print('[' + str(i + 1) + '] Error: ' + str(e)[:60])
        continue

driver.quit()
df.to_csv('data/enriched/propiedades_enriquecidas.csv', index=False)

print('\n=== COMPLETADO ===')
print('Descripciones reales:', desc_count, 'de', total)
print('Con detalles extra:', detail_count)
print()
print('Vista:', df['tiene_vista'].sum(), 'propiedades')
if df['tiene_vista'].sum() > 0:
    print('  Tipos:', df[df['vista'] != '']['vista'].value_counts().head().to_string())
print('Piscina:', df['tiene_piscina'].sum())
print('Gym:', df['tiene_gym'].sum())
print('Seguridad:', df['tiene_seguridad'].sum())
print('Balcon:', df['tiene_balcon'].sum())
print('Area social:', df['tiene_area_social'].sum())
print('Ascensor:', df['tiene_ascensor'].sum())
print('Aire acondicionado:', df['tiene_aire'].sum())
print('Piso encontrado:', df['piso'].notna().sum())
print('Estado:', df[df['estado'] != '']['estado'].value_counts().to_string() if (df['estado'] != '').sum() > 0 else 'ninguno')
print('Ano construccion:', df['ano_construccion'].notna().sum())
