import pandas as pd
import re
import os

df = pd.read_csv('data/raw/encuentra24.csv')
print('=== ANALISIS DEL DATASET ===')
print('Total filas:', len(df))
print('URLs unicas:', df['url'].nunique())
print()

# Ver cuantas veces se repite cada URL
url_counts = df['url'].value_counts()
print('Repeticiones de URLs:')
print('  1 vez:', (url_counts == 1).sum())
print('  2-5 veces:', ((url_counts > 1) & (url_counts <= 5)).sum())
print('  6-10 veces:', ((url_counts > 5) & (url_counts <= 10)).sum())
print('  10+ veces:', (url_counts > 10).sum())
print()

# Eliminar duplicados pero CONSERVAR la primera ocurrencia
df = df.drop_duplicates(subset=['url'], keep='first')
print('Despues de eliminar duplicados:', len(df))

# Ver titulos mas comunes
print()
print('Titulos mas comunes:')
print(df['titulo'].value_counts().head(10).to_string())

# Eliminar filas que son paginas de navegacion, no propiedades
bad_titles = ['Publish Ads', 'Apartments', 'Houses', 'Commercial', 'Land',
              'Offices', 'Farms', 'Buildings', 'Beachfront', '']
df_props = df[~df['titulo'].isin(bad_titles)].copy()
print()
print('Despues de eliminar titulos malos:', len(df_props))

# Eliminar filas sin precio
df_props = df_props[df_props['precio'].notna()]
print('Despues de eliminar sin precio:', len(df_props))

# Extraer m2 de la descripcion donde falta
def extraer_m2(row):
    if pd.notna(row.get('metros_cuadrados')):
        return row['metros_cuadrados']
    desc = str(row.get('descripcion', ''))
    patterns = [
        r'(\d[\d,.]*)\s*m[2\u00b2]',
        r'(\d[\d,.]*)\s*sqm',
        r'(\d[\d,.]*)\s*sq\s*m',
        r'(\d[\d,.]*)\s*metros',
    ]
    for p in patterns:
        match = re.search(p, desc, re.IGNORECASE)
        if match:
            n = match.group(1).replace(',', '')
            # Manejar punto como separador de miles vs decimales
            if '.' in n:
                parts = n.split('.')
                if len(parts[-1]) == 3:
                    n = n.replace('.', '')
                else:
                    n = parts[0]
            try:
                val = int(n)
                if 10 < val < 50000:
                    return val
            except:
                pass
    return None

df_props['metros_cuadrados'] = df_props.apply(extraer_m2, axis=1)

# Extraer tipo de propiedad de la URL
def extraer_tipo(url):
    url = str(url).lower()
    if 'apartment' in url:
        return 'Apartamento'
    if 'house' in url or 'home' in url:
        return 'Casa'
    if 'commercial' in url or 'local' in url:
        return 'Comercial'
    if 'lot' in url or 'land' in url:
        return 'Terreno'
    if 'office' in url:
        return 'Oficina'
    return 'Otro'

df_props['tipo_propiedad'] = df_props['url'].apply(extraer_tipo)

# Resumen final
print()
print('=== RESUMEN FINAL ===')
print('Total propiedades:', len(df_props))
print()
m2_count = df_props['metros_cuadrados'].notna().sum()
print('Con metros cuadrados:', m2_count, '(' + str(m2_count * 100 // max(len(df_props), 1)) + '%)')
print('Con precio:', df_props['precio'].notna().sum())
print('Con habitaciones:', df_props['habitaciones'].notna().sum())
print('Con banos:', df_props['banos'].notna().sum())
print()
print('Tipo de propiedad:')
print(df_props['tipo_propiedad'].value_counts().to_string())
print()
print('Rango de precios:')
print('  Min: $' + str(int(df_props['precio'].min())))
print('  Max: $' + str(int(df_props['precio'].max())))
print('  Mediana: $' + str(int(df_props['precio'].median())))
print()
print('Ejemplo de 5 propiedades:')
cols = ['titulo', 'precio', 'metros_cuadrados', 'habitaciones', 'tipo_propiedad']
available_cols = [c for c in cols if c in df_props.columns]
print(df_props[available_cols].head().to_string())

# Guardar
os.makedirs('data/processed', exist_ok=True)
df_props.to_csv('data/processed/propiedades_limpias.csv', index=False)
print()
print('Guardado en data/processed/propiedades_limpias.csv')
