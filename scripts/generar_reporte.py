import pandas as pd
import numpy as np
import joblib
import os

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== GENERANDO REPORTE CON MODELO v3 ===')
print('Propiedades:', len(df))

# ============================================
# APARTAMENTOS con modelo v3
# ============================================
modelo_apt = joblib.load('models/modelo_apartamento_v3.pkl')
barrio_stats = joblib.load('models/barrio_stats_apartamento.pkl')

df_apt = df[df['tipo_propiedad'] == 'Apartamento'].copy()
df_apt = df_apt[df_apt['precio'].notna() & df_apt['metros_cuadrados'].notna()]
df_apt = df_apt[(df_apt['precio'] > 30000) & (df_apt['precio'] < 3000000)]
df_apt = df_apt[(df_apt['metros_cuadrados'] > 20) & (df_apt['metros_cuadrados'] < 1000)]

# Recreate all features
df_apt = df_apt.drop(columns=['precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio'], errors='ignore')
df_apt = df_apt.merge(barrio_stats, on='barrio', how='left')
global_mean = df_apt['precio_m2'].median()
df_apt['precio_m2_barrio'] = df_apt['precio_m2_barrio'].fillna(global_mean)
df_apt['precio_mediano_barrio'] = df_apt['precio_mediano_barrio'].fillna(df_apt['precio'].median())
df_apt['count_barrio'] = df_apt['count_barrio'].fillna(1)

barrio_m2 = df_apt.groupby('barrio')['metros_cuadrados'].median()
df_apt['m2_vs_barrio'] = df_apt.apply(
    lambda r: r['metros_cuadrados'] / barrio_m2.get(r['barrio'], r['metros_cuadrados']),
    axis=1
)
df_apt['log_metros'] = np.log1p(df_apt['metros_cuadrados'])
df_apt['valor_barrio_estimado'] = df_apt['precio_m2_barrio'] * df_apt['metros_cuadrados']
df_apt['es_grande'] = (df_apt['metros_cuadrados'] > 200).astype(int)
df_apt['muchos_banos'] = (df_apt['banos'] > 2).astype(int)
df_apt['tiene_parking'] = (df_apt['estacionamientos'] > 0).astype(int)

estado_map = {'Nuevo': 2, 'Remodelado': 1, 'Pre-construccion': 3, '': 0}
df_apt['estado_num'] = df_apt['estado'].map(estado_map).fillna(0)
df_apt['tiene_vista_mar'] = df_apt['vista'].apply(lambda v: 1 if 'mar' in str(v).lower() else 0)
df_apt['tiene_vista_ciudad'] = df_apt['vista'].apply(lambda v: 1 if 'ciudad' in str(v).lower() else 0)

for col in ['tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
            'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
            'total_amenidades', 'tiene_vista', 'piso',
            'tiene_vista_mar', 'tiene_vista_ciudad', 'estado_num']:
    df_apt[col] = df_apt[col].fillna(0)

features = [
    'metros_cuadrados', 'log_metros', 'habitaciones', 'banos',
    'estacionamientos', 'latitud', 'longitud', 'dist_metro_km',
    'precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio',
    'm2_vs_barrio', 'es_grande', 'muchos_banos', 'tiene_parking',
    'valor_barrio_estimado',
    'tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
    'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
    'total_amenidades', 'tiene_vista_mar', 'tiene_vista_ciudad',
    'piso', 'estado_num',
]

df_apt['valor_estimado'] = modelo_apt.predict(df_apt[features].fillna(-1).values)
df_apt['descuento_pct'] = (
    (df_apt['valor_estimado'] - df_apt['precio']) / df_apt['valor_estimado'] * 100
)
df_apt['ahorro'] = df_apt['valor_estimado'] - df_apt['precio']

ofertas_apt = df_apt[
    (df_apt['descuento_pct'] > 15) &
    (df_apt['valor_estimado'] > 50000) &
    (df_apt['descuento_pct'] < 80)
].sort_values('descuento_pct', ascending=False)
print('Ofertas apartamentos:', len(ofertas_apt))

# ============================================
# CASAS con modelo v2
# ============================================
modelo_casa = joblib.load('models/modelo_casa_v2.pkl')
barrio_stats_casa = joblib.load('models/barrio_stats_casa.pkl')

df_casa = df[df['tipo_propiedad'] == 'Casa'].copy()
df_casa = df_casa[df_casa['precio'].notna() & df_casa['metros_cuadrados'].notna()]
df_casa = df_casa[(df_casa['precio'] > 30000) & (df_casa['precio'] < 4000000)]
df_casa = df_casa[(df_casa['metros_cuadrados'] > 40) & (df_casa['metros_cuadrados'] < 2000)]

df_casa = df_casa.drop(columns=['precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio'], errors='ignore')
df_casa = df_casa.merge(barrio_stats_casa, on='barrio', how='left')
global_mean_c = df_casa['precio_m2'].median()
df_casa['precio_m2_barrio'] = df_casa['precio_m2_barrio'].fillna(global_mean_c)
df_casa['precio_mediano_barrio'] = df_casa['precio_mediano_barrio'].fillna(df_casa['precio'].median())
df_casa['count_barrio'] = df_casa['count_barrio'].fillna(1)

barrio_m2_c = df_casa.groupby('barrio')['metros_cuadrados'].median()
df_casa['m2_vs_barrio'] = df_casa.apply(
    lambda r: r['metros_cuadrados'] / barrio_m2_c.get(r['barrio'], r['metros_cuadrados']),
    axis=1
)
df_casa['log_metros'] = np.log1p(df_casa['metros_cuadrados'])
df_casa['valor_barrio_estimado'] = df_casa['precio_m2_barrio'] * df_casa['metros_cuadrados']
df_casa['es_grande'] = (df_casa['metros_cuadrados'] > df_casa['metros_cuadrados'].quantile(0.75)).astype(int)
df_casa['muchos_banos'] = (df_casa['banos'] > 2).astype(int)
df_casa['tiene_parking'] = (df_casa['estacionamientos'] > 0).astype(int)

features_casa = [
    'metros_cuadrados', 'log_metros', 'habitaciones', 'banos',
    'estacionamientos', 'latitud', 'longitud', 'dist_metro_km',
    'precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio',
    'm2_vs_barrio', 'es_grande', 'muchos_banos', 'tiene_parking',
    'valor_barrio_estimado',
]

df_casa['valor_estimado'] = modelo_casa.predict(df_casa[features_casa].fillna(-1).values)
df_casa['descuento_pct'] = (
    (df_casa['valor_estimado'] - df_casa['precio']) / df_casa['valor_estimado'] * 100
)
df_casa['ahorro'] = df_casa['valor_estimado'] - df_casa['precio']

ofertas_casa = df_casa[
    (df_casa['descuento_pct'] > 15) &
    (df_casa['valor_estimado'] > 0) &
    (df_casa['descuento_pct'] < 80)
].sort_values('descuento_pct', ascending=False)
print('Ofertas casas:', len(ofertas_casa))

# Save CSVs
os.makedirs('outputs', exist_ok=True)
ofertas_apt.to_csv('outputs/ofertas_apartamento.csv', index=False)
ofertas_casa.to_csv('outputs/ofertas_casa.csv', index=False)

# ============================================
# PLUSVALIA RANKING
# ============================================
zonas = df[df['barrio'] != ''].groupby('barrio').agg(
    precio_m2_mediana=('precio_m2', 'median'),
    precio_mediano=('precio', 'median'),
    num_propiedades=('precio', 'count'),
    dist_metro_promedio=('dist_metro_km', 'mean'),
).reset_index()

city_median = zonas['precio_m2_mediana'].median()
zonas['metro_score'] = np.clip(1 - (zonas['dist_metro_promedio'] / 30), 0, 1)
zonas['precio_vs_ciudad'] = zonas['precio_m2_mediana'] / city_median
zonas['precio_bajo'] = (zonas['precio_vs_ciudad'] < 0.8).astype(int)
zonas['actividad_alta'] = (zonas['num_propiedades'] > zonas['num_propiedades'].median()).astype(int)

zonas['plusvalia_score'] = (
    zonas['metro_score'] * 30 +
    zonas['precio_bajo'] * 20 +
    zonas['actividad_alta'] * 15 +
    (1 - zonas['precio_vs_ciudad'].clip(0, 2) / 2) * 10
)

def cat_plusvalia(score):
    if score >= 60: return 'ALTA'
    elif score >= 40: return 'MEDIA'
    return 'BAJA'

zonas['categoria'] = zonas['plusvalia_score'].apply(cat_plusvalia)
zonas = zonas[zonas['precio_m2_mediana'].notna()].sort_values('plusvalia_score', ascending=False)
zonas.to_csv('outputs/ranking_plusvalia.csv', index=False)

# ============================================
# TOP OPORTUNIDADES (price + plusvalia combined)
# ============================================
df_apt_plus = df_apt.merge(
    zonas[['barrio', 'plusvalia_score', 'categoria']],
    on='barrio', how='left'
)
df_apt_plus['plusvalia_score'] = df_apt_plus['plusvalia_score'].fillna(0)
df_apt_plus['score_precio'] = df_apt_plus['descuento_pct'].clip(0, 60) / 60 * 100
df_apt_plus['score_plusvalia'] = df_apt_plus['plusvalia_score'].clip(0, 80) / 80 * 100
df_apt_plus['opportunity_score'] = (
    df_apt_plus['score_precio'] * 0.5 + df_apt_plus['score_plusvalia'] * 0.5
)

def recomendar(score):
    if score >= 75: return 'EXCELENTE OPORTUNIDAD'
    elif score >= 55: return 'BUENA OPORTUNIDAD'
    elif score >= 35: return 'OPORTUNIDAD MODERADA'
    return 'NO RECOMENDADA'

df_apt_plus['recomendacion'] = df_apt_plus['opportunity_score'].apply(recomendar)
top_ops = df_apt_plus[
    (df_apt_plus['valor_estimado'] > 50000) &
    (df_apt_plus['opportunity_score'] > 30)
].sort_values('opportunity_score', ascending=False)
top_ops.to_csv('outputs/top_oportunidades.csv', index=False)
print('Top oportunidades:', len(top_ops))

print('\nCSVs guardados en outputs/')
print('Ahora generando Excel...')
print('DONE')
