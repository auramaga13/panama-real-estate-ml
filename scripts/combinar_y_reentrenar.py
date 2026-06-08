import pandas as pd
import os

# 1. Load existing enriched data
df_old = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('Datos existentes:', len(df_old))

# 2. Load new scraped data
df_new = pd.read_csv('data/raw/encuentra24.csv')
print('Nuevas casas scrapeadas:', len(df_new))

# 3. Remove duplicates (same URL)
urls_existentes = set(df_old['url'].tolist())
df_nuevas = df_new[~df_new['url'].isin(urls_existentes)]
print('Casas realmente nuevas:', len(df_nuevas))

# 4. Clean new data (same as limpiar_datos.py)
df_nuevas = df_nuevas[df_nuevas['precio'].notna()]
df_nuevas['tipo_propiedad'] = 'Casa'

# 5. Add barrio from ubicacion
barrios_conocidos = [
    'Bella Vista', 'San Francisco', 'Juan Diaz', 'Betania',
    'Parque Lefevre', 'Boquete', 'La Chorrera', 'Condado del Rey',
    'Rio Abajo', 'Costa del Este', 'Punta Pacifica', 'El Cangrejo',
    'Obarrio', 'Clayton', 'Albrook', 'Coco del Mar', 'Panama Pacifico',
    'Coronado', 'Arraijan', 'Calidonia', 'Pedregal', 'Santa Maria',
    'Punta Paitilla', 'Avenida Balboa', 'Marbella', 'San Carlos',
    'Chame', 'Capira', 'David', 'Bugaba', 'Volcan', 'Dolega',
    'San Miguelito', 'Tocumen', 'Las Cumbres', 'Chilibre',
    'Vista Hermosa', 'Pueblo Nuevo', 'Chanis',
]

def limpiar_ubicacion(ub):
    ub = str(ub).strip()
    if 'Properties for' in ub or 'Vacation' in ub or 'CarsUsed' in ub:
        return ''
    if 'Contact agent' in ub or 'Area Expert' in ub:
        return ''
    if len(ub) > 60:
        return ''
    for barrio in barrios_conocidos:
        if barrio.lower() in ub.lower():
            return barrio
    return ub

df_nuevas['barrio'] = df_nuevas['ubicacion'].apply(limpiar_ubicacion)
df_nuevas['provincia'] = 'Panama'

# 6. Add coordinates
coords_barrios = {
    'Bella Vista': (8.9824, -79.5280), 'San Francisco': (8.9920, -79.5050),
    'Juan Diaz': (9.0170, -79.4650), 'Betania': (8.9750, -79.5410),
    'La Chorrera': (8.8786, -79.7825), 'Boquete': (8.7804, -82.4412),
    'Parque Lefevre': (9.0110, -79.4940), 'Condado del Rey': (9.0350, -79.4900),
    'Rio Abajo': (9.0050, -79.5000), 'Pedregal': (9.0200, -79.5100),
    'Calidonia': (8.9680, -79.5370), 'Coronado': (8.5840, -79.9120),
    'Punta Pacifica': (8.9800, -79.5170), 'Obarrio': (8.9850, -79.5240),
    'Clayton': (8.9930, -79.5650), 'El Cangrejo': (8.9870, -79.5270),
    'Costa del Este': (9.0100, -79.4550), 'Albrook': (8.9690, -79.5610),
    'Arraijan': (8.9450, -79.6440), 'San Carlos': (8.4950, -79.9430),
    'Chame': (8.5700, -79.8800), 'David': (8.4270, -82.4310),
    'San Miguelito': (9.0330, -79.4710), 'Tocumen': (9.0600, -79.3850),
}

df_nuevas['latitud'] = df_nuevas['barrio'].map(lambda b: coords_barrios.get(b, (None, None))[0])
df_nuevas['longitud'] = df_nuevas['barrio'].map(lambda b: coords_barrios.get(b, (None, None))[1])

# 7. Distance to metro
import numpy as np
metro_stations = {
    'Albrook': (8.9690, -79.5610), '5 de Mayo': (8.9590, -79.5360),
    'Via Argentina': (8.9840, -79.5290), 'San Miguelito': (9.0330, -79.4710),
    'Los Andes': (9.0560, -79.4650), 'Corredor Sur': (8.9940, -79.4880),
}

def dist_metro(lat, lon):
    if pd.isna(lat) or pd.isna(lon):
        return None
    min_d = 999
    for name, (mlat, mlon) in metro_stations.items():
        d = np.sqrt((lat - mlat)**2 + (lon - mlon)**2) * 111
        if d < min_d:
            min_d = d
    return round(min_d, 2)

df_nuevas['dist_metro_km'] = df_nuevas.apply(
    lambda r: dist_metro(r['latitud'], r['longitud']), axis=1
)

# 8. Precio por m2
df_nuevas['precio_m2'] = df_nuevas['precio'] / df_nuevas['metros_cuadrados']

# 9. Combine
df_combined = pd.concat([df_old, df_nuevas], ignore_index=True)
df_combined = df_combined.drop_duplicates(subset=['url'], keep='last')
print('\nDataset combinado:', len(df_combined))
print('Por tipo:')
print(df_combined['tipo_propiedad'].value_counts().to_string())
print('\nCasas por barrio:')
casas = df_combined[df_combined['tipo_propiedad'] == 'Casa']
print(casas['barrio'].value_counts().head(15).to_string())

# Save
df_combined.to_csv('data/enriched/propiedades_enriquecidas.csv', index=False)
print('\nGuardado en data/enriched/propiedades_enriquecidas.csv')
print('Ahora ejecuta: python3 scripts/fase3_modelo_v4.py')
