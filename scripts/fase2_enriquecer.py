import pandas as pd
import re
import os

df = pd.read_csv('data/enriched/propiedades_con_ubicacion.csv')
print('=== FASE 2.2: GEOCODIFICACION ===')
print('Propiedades:', len(df))

# Coordenadas conocidas de barrios de Panama
# (latitud, longitud)
coords_barrios = {
    'Bella Vista': (8.9824, -79.5280),
    'San Francisco': (8.9920, -79.5050),
    'Juan Diaz': (9.0170, -79.4650),
    'Betania': (8.9750, -79.5410),
    'La Chorrera': (8.8786, -79.7825),
    'Boquete': (8.7804, -82.4412),
    'Parque Lefevre': (9.0110, -79.4940),
    'Condado del Rey': (9.0350, -79.4900),
    'Rio Abajo': (9.0050, -79.5000),
    'Pedregal': (9.0200, -79.5100),
    'Calidonia': (8.9680, -79.5370),
    'Coronado': (8.5840, -79.9120),
    'Punta Pacifica': (8.9800, -79.5170),
    'Obarrio': (8.9850, -79.5240),
    'Clayton': (8.9930, -79.5650),
    'El Cangrejo': (8.9870, -79.5270),
    'Costa del Este': (9.0100, -79.4550),
    'Albrook': (8.9690, -79.5610),
    'Coco del Mar': (8.9950, -79.4980),
    'Panama Pacifico': (8.9280, -79.6060),
    'Arraijan': (8.9450, -79.6440),
    'San Carlos': (8.4950, -79.9430),
    'Chame': (8.5700, -79.8800),
    'Capira': (8.7550, -79.8820),
    'David': (8.4270, -82.4310),
    'Bugaba': (8.4930, -82.6190),
    'Volcan': (8.7700, -82.6350),
    'Dolega': (8.5610, -82.4050),
    'San Miguelito': (9.0330, -79.4710),
    'Tocumen': (9.0600, -79.3850),
    'Las Cumbres': (9.0850, -79.5200),
    'Chilibre': (9.1550, -79.6200),
    'Ancon': (8.9580, -79.5530),
    'Punta Paitilla': (8.9790, -79.5200),
    'Avenida Balboa': (8.9710, -79.5290),
    'Marbella': (8.9780, -79.5220),
    'Santa Maria': (9.0050, -79.4750),
    'Vista Hermosa': (9.0320, -79.4850),
}

# Assign coordinates
df['latitud'] = df['barrio'].map(lambda b: coords_barrios.get(b, (None, None))[0])
df['longitud'] = df['barrio'].map(lambda b: coords_barrios.get(b, (None, None))[1])

has_coords = df['latitud'].notna().sum()
print('Con coordenadas:', has_coords, '(' + str(has_coords * 100 // len(df)) + '%)')
print('Sin coordenadas:', df['latitud'].isna().sum())

# Show barrios without coordinates
sin_coords = df[df['latitud'].isna()]['barrio'].value_counts()
print('\nBarrios sin coordenadas:')
print(sin_coords[sin_coords.index != ''].head(10).to_string())

# Metro stations coordinates (Line 1 and Line 2)
metro_stations = {
    'Albrook': (8.9690, -79.5610),
    '5 de Mayo': (8.9590, -79.5360),
    'Loteria': (8.9640, -79.5340),
    'Santo Tomas': (8.9680, -79.5300),
    'Via Argentina': (8.9840, -79.5290),
    'Iglesia del Carmen': (8.9820, -79.5340),
    'El Ingenio': (8.9900, -79.5200),
    'Fernandez de Cordoba': (8.9960, -79.5130),
    'Pueblo Nuevo': (9.0010, -79.5050),
    'San Miguelito': (9.0330, -79.4710),
    'Pan de Azucar': (9.0430, -79.4710),
    'Los Andes': (9.0560, -79.4650),
    'Corredor Sur': (8.9940, -79.4880),
    'Cincuentenario': (9.0020, -79.4770),
    'San Isidro': (9.0200, -79.4600),
    'Pedregal Metro': (9.0250, -79.4500),
    'Nuevo Tocumen': (9.0800, -79.3600),
}

import numpy as np

def dist_metro_cercano(lat, lon):
    if pd.isna(lat) or pd.isna(lon):
        return None
    min_dist = 999
    for name, (mlat, mlon) in metro_stations.items():
        dist = np.sqrt((lat - mlat)**2 + (lon - mlon)**2) * 111
        if dist < min_dist:
            min_dist = dist
    return round(min_dist, 2)

df['dist_metro_km'] = df.apply(
    lambda r: dist_metro_cercano(r['latitud'], r['longitud']), axis=1
)

# Price per m2
df['precio_m2'] = df['precio'] / df['metros_cuadrados']

# Summary
print('\n=== RESUMEN ENRIQUECIDO ===')
print('Con coordenadas:', df['latitud'].notna().sum())
print('Con dist metro:', df['dist_metro_km'].notna().sum())
print('Con precio/m2:', df['precio_m2'].notna().sum())
print('\nDistancia promedio al metro:', round(df['dist_metro_km'].mean(), 1), 'km')
print('\nPrecio/m2 por barrio:')
precio_barrio = df.groupby('barrio')['precio_m2'].median().sort_values(ascending=False)
print(precio_barrio[precio_barrio.index != ''].head(15).to_string())

# Save
df.to_csv('data/enriched/propiedades_enriquecidas.csv', index=False)
print('\nGuardado en data/enriched/propiedades_enriquecidas.csv')
