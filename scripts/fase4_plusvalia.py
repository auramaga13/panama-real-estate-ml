import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import cross_val_score
import os
import joblib

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== FASE 4: MODELO DE PLUSVALIA ===')
print('Total propiedades:', len(df))

# Build zone-level dataset (one row per barrio)
zonas = df[df['barrio'] != ''].groupby('barrio').agg(
    precio_m2_mediana=('precio_m2', 'median'),
    precio_m2_promedio=('precio_m2', 'mean'),
    precio_mediano=('precio', 'median'),
    num_propiedades=('precio', 'count'),
    m2_promedio=('metros_cuadrados', 'mean'),
    dist_metro_promedio=('dist_metro_km', 'mean'),
    latitud=('latitud', 'mean'),
    longitud=('longitud', 'mean'),
).reset_index()

print('Zonas con datos:', len(zonas))
print()

# === INDICATORS OF FUTURE APPRECIATION ===

# 1. Proximity to metro (closer = more appreciation potential)
#    Zones 0-3km from metro historically appreciate most
zonas['cerca_metro'] = (zonas['dist_metro_promedio'] < 3).astype(int)
zonas['metro_score'] = np.clip(1 - (zonas['dist_metro_promedio'] / 30), 0, 1)

# 2. Price relative to city average (cheaper zones have more room to grow)
city_median = zonas['precio_m2_mediana'].median()
zonas['precio_vs_ciudad'] = zonas['precio_m2_mediana'] / city_median
zonas['precio_bajo'] = (zonas['precio_vs_ciudad'] < 0.8).astype(int)

# 3. Market activity (more listings = more interest = potential growth)
zonas['actividad_alta'] = (zonas['num_propiedades'] > zonas['num_propiedades'].median()).astype(int)

# 4. Urban density proxy (based on average apartment size)
#    Smaller average m2 = more urban/dense = typically higher appreciation
zonas['zona_urbana'] = (zonas['m2_promedio'] < zonas['m2_promedio'].median()).astype(int)

# 5. Price dispersion (high dispersion = zone in transition = potential)
precio_std = df[df['barrio'] != ''].groupby('barrio')['precio_m2'].std().reset_index()
precio_std.columns = ['barrio', 'precio_m2_std']
zonas = zonas.merge(precio_std, on='barrio', how='left')
zonas['precio_m2_std'] = zonas['precio_m2_std'].fillna(0)
zonas['alta_dispersion'] = (zonas['precio_m2_std'] > zonas['precio_m2_std'].median()).astype(int)

# === PLUSVALIA SCORE (rule-based since we lack historical data) ===
# This combines known indicators of appreciation in Panama
zonas['plusvalia_score'] = (
    zonas['metro_score'] * 30 +           # Metro proximity (max 30 pts)
    zonas['precio_bajo'] * 20 +           # Below average price (20 pts)
    zonas['actividad_alta'] * 15 +        # High market activity (15 pts)
    zonas['zona_urbana'] * 15 +           # Urban zone (15 pts)
    zonas['alta_dispersion'] * 10 +       # Price dispersion (10 pts)
    (1 - zonas['precio_vs_ciudad'].clip(0, 2) / 2) * 10  # Room to grow (max 10 pts)
)

# Classify zones
def clasificar_plusvalia(score):
    if score >= 60:
        return 'ALTA'
    elif score >= 40:
        return 'MEDIA'
    else:
        return 'BAJA'

zonas['categoria_plusvalia'] = zonas['plusvalia_score'].apply(clasificar_plusvalia)

# === RANKING ===
ranking = zonas.sort_values('plusvalia_score', ascending=False)
ranking = ranking[ranking['precio_m2_mediana'].notna()]

print('=== TOP ZONAS CON MAYOR POTENCIAL DE PLUSVALIA ===')
print()
for _, z in ranking.iterrows():
    print('  ' + str(z['barrio']).ljust(20)
          + 'Score: ' + str(round(z['plusvalia_score'], 1)).ljust(8)
          + '| ' + str(z['categoria_plusvalia']).ljust(6)
          + '| Precio/m2: $' + str(int(z['precio_m2_mediana'])).ljust(8)
          + '| Metro: ' + str(round(z['dist_metro_promedio'], 1)) + 'km'
          + ' | Props: ' + str(int(z['num_propiedades'])))

print()
print('=== DISTRIBUCION ===')
print(zonas['categoria_plusvalia'].value_counts().to_string())

# === COMBINE WITH PROPERTY DATA ===
# For each property, add its zone's plusvalia score
df_final = df.merge(
    zonas[['barrio', 'plusvalia_score', 'categoria_plusvalia',
           'precio_m2_mediana', 'metro_score']],
    on='barrio', how='left'
)

# === OPPORTUNITY SCORE (combines price deal + plusvalia) ===
# Load apartment model to get price predictions
try:
    modelo_apt = joblib.load('models/modelo_apartamento_v2.pkl')
    barrio_stats = joblib.load('models/barrio_stats_apartamento.pkl')
    print('=== OPPORTUNITY SCORE (Apartamentos) ===')

    df_apt = df_final[df_final['tipo_propiedad'] == 'Apartamento'].copy()

    # Recreate features needed for prediction
    df_apt = df_apt.drop(columns=['precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio'], errors='ignore')
    df_apt = df_apt.merge(barrio_stats, on='barrio', how='left')
    global_mean = df_apt['precio_m2'].median()
    df_apt['precio_m2_barrio'] = df_apt['precio_m2_barrio'].fillna(global_mean)
    df_apt['precio_mediano_barrio'] = df_apt['precio_mediano_barrio'].fillna(df_apt['precio'].median())
    df_apt['count_barrio'] = df_apt['count_barrio'].fillna(1)

    barrio_m2 = df_apt.groupby('barrio')['metros_cuadrados'].median()
    df_apt['m2_vs_barrio'] = df_apt.apply(
        lambda r: r['metros_cuadrados'] / barrio_m2.get(r['barrio'], r['metros_cuadrados'])
        if pd.notna(r['metros_cuadrados']) else 1, axis=1
    )
    df_apt['log_metros'] = np.log1p(df_apt['metros_cuadrados'])
    df_apt['valor_barrio_estimado'] = df_apt['precio_m2_barrio'] * df_apt['metros_cuadrados']
    df_apt['es_grande'] = (df_apt['metros_cuadrados'] > 200).astype(int)
    df_apt['muchos_banos'] = (df_apt['banos'] > 2).astype(int)
    df_apt['tiene_parking'] = (df_apt['estacionamientos'] > 0).astype(int)

    pred_features = [
        'metros_cuadrados', 'log_metros', 'habitaciones', 'banos',
        'estacionamientos', 'latitud', 'longitud', 'dist_metro_km',
        'precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio',
        'm2_vs_barrio', 'es_grande', 'muchos_banos', 'tiene_parking',
        'valor_barrio_estimado',
    ]

    mask = df_apt[pred_features].notna().all(axis=1)
    if mask.sum() > 0:
        df_apt.loc[mask, 'valor_estimado'] = modelo_apt.predict(
            df_apt.loc[mask, pred_features].fillna(-1).values
        )
        df_apt['descuento_pct'] = (
            (df_apt['valor_estimado'] - df_apt['precio'])
            / df_apt['valor_estimado'] * 100
        ).clip(-50, 80)

        # Normalize scores to 0-100
        df_apt['score_precio'] = df_apt['descuento_pct'].clip(0, 60) / 60 * 100
        df_apt['score_plusvalia'] = df_apt['plusvalia_score'].clip(0, 80) / 80 * 100

        # Combined opportunity score (50% price, 50% plusvalia)
        df_apt['opportunity_score'] = (
            df_apt['score_precio'] * 0.5 + df_apt['score_plusvalia'] * 0.5
        )

        def recomendar(score):
            if score >= 75:
                return 'EXCELENTE OPORTUNIDAD'
            elif score >= 55:
                return 'BUENA OPORTUNIDAD'
            elif score >= 35:
                return 'OPORTUNIDAD MODERADA'
            return 'NO RECOMENDADA'

        df_apt['recomendacion'] = df_apt['opportunity_score'].apply(recomendar)

        # Top opportunities
        top = df_apt[
            (df_apt['valor_estimado'] > 0) &
            (df_apt['opportunity_score'] > 30)
        ].sort_values('opportunity_score', ascending=False)

        print()
        print('TOP 15 OPORTUNIDADES DE INVERSION:')
        print()
        for _, o in top.head(15).iterrows():
            print('  ' + str(o.get('barrio', '')).ljust(18)
                  + str(int(o.get('metros_cuadrados', 0))).rjust(5) + 'm2'
                  + ' | $' + str(int(o['precio']))
                  + ' -> $' + str(int(o['valor_estimado']))
                  + ' | Score: ' + str(round(o['opportunity_score'], 1))
                  + ' | ' + str(o['recomendacion']))

        os.makedirs('outputs', exist_ok=True)
        top.to_csv('outputs/top_oportunidades.csv', index=False)
        print('\nGuardado en outputs/top_oportunidades.csv')

except Exception as e:
    print('No se pudo cargar modelo de apartamentos: ' + str(e))

# Save zone ranking
os.makedirs('outputs', exist_ok=True)
ranking.to_csv('outputs/ranking_plusvalia.csv', index=False)
print('\nRanking de zonas guardado en outputs/ranking_plusvalia.csv')
print('\n=== FASE 4 COMPLETADA ===')
