import pandas as pd
import re
import os

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== EXTRAYENDO FEATURES DE DESCRIPCIONES ===')
print('Propiedades:', len(df))

# Show some descriptions to understand format
print('\n=== MUESTRA DE DESCRIPCIONES ===')
for i, d in enumerate(df['descripcion'].head(5)):
    text = str(d)
    # Remove the navigation menu junk
    if 'Publish Ad' in text:
        idx = text.find('Publish Ad')
        text = text[idx+12:]
    print(str(i) + ': ' + text[:200])
    print()

# 1. PISO DEL EDIFICIO
def extraer_piso(desc):
    desc = str(desc).lower()
    patterns = [
        r'piso\s+(\d{1,2})',
        r'floor\s+(\d{1,2})',
        r'(\d{1,2})(?:st|nd|rd|th)\s+floor',
        r'planta\s+(\d{1,2})',
        r'nivel\s+(\d{1,2})',
        r'piso\s+#?\s*(\d{1,2})',
        r'(\d{1,2})\s*(?:er|do|to|vo|no)?\s*piso',
    ]
    for p in patterns:
        match = re.search(p, desc)
        if match:
            val = int(match.group(1))
            if 0 < val < 80:
                return val
    return None

df['piso'] = df['descripcion'].apply(extraer_piso)

# 2. AMENIDADES
def tiene_amenidad(desc, keywords):
    desc = str(desc).lower()
    for k in keywords:
        if k in desc:
            return 1
    return 0

df['tiene_piscina'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['piscina', 'pool', 'swimming'])
)
df['tiene_gym'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['gym', 'gimnasio', 'fitness'])
)
df['tiene_seguridad'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['seguridad', 'security', 'portero', 'lobby',
                                  'vigilancia', 'guardia', 'cctv', 'camara'])
)
df['tiene_balcon'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['balcon', 'balcony', 'terraza', 'terrace'])
)
df['tiene_vista_mar'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['vista al mar', 'ocean view', 'sea view',
                                  'frente al mar', 'beach front', 'beachfront'])
)
df['tiene_jardin'] = df['descripcion'].apply(
    lambda d: tiene_amenidad(d, ['jardin', 'garden', 'patio'])
)

# Total amenidades
df['total_amenidades'] = (
    df['tiene_piscina'] + df['tiene_gym'] + df['tiene_seguridad'] +
    df['tiene_balcon'] + df['tiene_vista_mar'] + df['tiene_jardin']
)

# 3. ESTADO DEL INMUEBLE
def extraer_estado(desc):
    desc = str(desc).lower()
    if any(w in desc for w in ['nuevo', 'new', 'estrenar', 'brand new', 'nueva']):
        return 'Nuevo'
    if any(w in desc for w in ['remodelado', 'renovado', 'remodeled', 'renovated', 'actualizado']):
        return 'Remodelado'
    if any(w in desc for w in ['pre-construccion', 'preconstruccion', 'pre construction',
                                'en construccion', 'under construction', 'off plan']):
        return 'Pre-construccion'
    return 'No especificado'

df['estado'] = df['descripcion'].apply(extraer_estado)

# 4. AÑO DE CONSTRUCCION
def extraer_ano(desc):
    desc = str(desc)
    patterns = [
        r'construid[oa]\s+en\s+(\d{4})',
        r'built\s+in\s+(\d{4})',
        r'ano\s+(\d{4})',
        r'year\s+(\d{4})',
        r'entrega\s+(\d{4})',
        r'delivery\s+(\d{4})',
    ]
    for p in patterns:
        match = re.search(p, desc, re.IGNORECASE)
        if match:
            val = int(match.group(1))
            if 1950 < val < 2030:
                return val
    return None

df['ano_construccion'] = df['descripcion'].apply(extraer_ano)

# RESULTS
print('\n=== RESULTADOS ===')
print('\nPiso del edificio:')
print('  Encontrado:', df['piso'].notna().sum(), '(' + str(df['piso'].notna().sum()*100//len(df)) + '%)')
if df['piso'].notna().sum() > 0:
    print('  Rango:', int(df['piso'].min()), '-', int(df['piso'].max()))

print('\nAmenidades:')
print('  Piscina:', df['tiene_piscina'].sum())
print('  Gym:', df['tiene_gym'].sum())
print('  Seguridad:', df['tiene_seguridad'].sum())
print('  Balcon:', df['tiene_balcon'].sum())
print('  Vista al mar:', df['tiene_vista_mar'].sum())
print('  Jardin:', df['tiene_jardin'].sum())
print('  Distribucion amenidades:')
print(df['total_amenidades'].value_counts().sort_index().to_string())

print('\nEstado:')
print(df['estado'].value_counts().to_string())

print('\nAno construccion:')
print('  Encontrado:', df['ano_construccion'].notna().sum())

# SAVE
df.to_csv('data/enriched/propiedades_enriquecidas.csv', index=False)
print('\nGuardado en data/enriched/propiedades_enriquecidas.csv')
print('Nuevas columnas:', ['piso', 'tiene_piscina', 'tiene_gym',
    'tiene_seguridad', 'tiene_balcon', 'tiene_vista_mar',
    'tiene_jardin', 'total_amenidades', 'estado', 'ano_construccion'])
