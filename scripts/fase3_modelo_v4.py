import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.ensemble import GradientBoostingRegressor
import os
import joblib

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== FASE 3 v4: MODELOS CON LIMITES REALISTAS ===')
print('Total propiedades:', len(df))

# ============================================
# FUNCION: entrenar modelo con limites por barrio
# ============================================
def entrenar_modelo(df_tipo, tipo_nombre, cfg):
    print('\n' + '=' * 50)
    print(tipo_nombre.upper() + ' (' + str(len(df_tipo)) + ' propiedades)')
    print('=' * 50)

    # Clean
    df_tipo = df_tipo[df_tipo['precio'].notna() & df_tipo['metros_cuadrados'].notna()]
    df_tipo = df_tipo[
        (df_tipo['precio'] > cfg['min_precio']) &
        (df_tipo['precio'] < cfg['max_precio'])
    ]
    df_tipo = df_tipo[
        (df_tipo['metros_cuadrados'] > cfg['min_m2']) &
        (df_tipo['metros_cuadrados'] < cfg['max_m2'])
    ]

    # Remove outliers per barrio (prices outside 2 std devs)
    precio_mean = df_tipo.groupby('barrio')['precio'].transform('mean')
    precio_std = df_tipo.groupby('barrio')['precio'].transform('std')
    count = df_tipo.groupby('barrio')['precio'].transform('count')
    mask = (
        (count < 5) |
        (
            (df_tipo['precio'] > precio_mean - 2 * precio_std) &
            (df_tipo['precio'] < precio_mean + 2 * precio_std)
        )
    )
    df_tipo = df_tipo[mask].copy().reset_index(drop=True)
    print('Despues de limpiar outliers:', len(df_tipo))

    if len(df_tipo) < 30:
        print('Muy pocos datos.')
        return None, None, None

    # Calculate barrio price limits (for capping predictions later)
    barrio_limits = df_tipo.groupby('barrio').agg(
        precio_min=('precio', 'min'),
        precio_max=('precio', 'max'),
        precio_p25=('precio', lambda x: x.quantile(0.25)),
        precio_p75=('precio', lambda x: x.quantile(0.75)),
        precio_mediana=('precio', 'median'),
        count=('precio', 'count'),
    ).reset_index()

    # IQR-based limits: max = p75 + 1.5 * IQR
    barrio_limits['iqr'] = barrio_limits['precio_p75'] - barrio_limits['precio_p25']
    barrio_limits['limite_superior'] = barrio_limits['precio_p75'] + 1.5 * barrio_limits['iqr']
    barrio_limits['limite_inferior'] = barrio_limits['precio_p25'] - 0.5 * barrio_limits['iqr']
    barrio_limits['limite_inferior'] = barrio_limits['limite_inferior'].clip(lower=cfg['min_precio'])

    print('\nLimites por barrio:')
    for _, bl in barrio_limits.iterrows():
        print('  ' + str(bl['barrio']).ljust(18)
              + 'Min: $' + str(int(bl['limite_inferior'])).ljust(10)
              + 'Max: $' + str(int(bl['limite_superior'])).ljust(10)
              + 'Mediana: $' + str(int(bl['precio_mediana'])).ljust(10)
              + 'N: ' + str(int(bl['count'])))

    # Feature engineering
    global_mean = df_tipo['precio_m2'].median()
    barrio_stats = df_tipo.groupby('barrio').agg(
        precio_m2_barrio=('precio_m2', 'median'),
        precio_mediano_barrio=('precio', 'median'),
        count_barrio=('precio', 'count'),
    ).reset_index()
    barrio_stats.loc[barrio_stats['count_barrio'] < 5, 'precio_m2_barrio'] = global_mean
    barrio_stats.loc[barrio_stats['count_barrio'] < 5, 'precio_mediano_barrio'] = df_tipo['precio'].median()

    df_tipo = df_tipo.merge(barrio_stats, on='barrio', how='left')
    df_tipo['precio_m2_barrio'] = df_tipo['precio_m2_barrio'].fillna(global_mean)
    df_tipo['precio_mediano_barrio'] = df_tipo['precio_mediano_barrio'].fillna(df_tipo['precio'].median())

    barrio_m2 = df_tipo.groupby('barrio')['metros_cuadrados'].median()
    df_tipo['m2_vs_barrio'] = df_tipo.apply(
        lambda r: r['metros_cuadrados'] / barrio_m2.get(r['barrio'], r['metros_cuadrados']),
        axis=1
    )
    df_tipo['log_metros'] = np.log1p(df_tipo['metros_cuadrados'])
    df_tipo['valor_barrio_estimado'] = df_tipo['precio_m2_barrio'] * df_tipo['metros_cuadrados']
    df_tipo['es_grande'] = (df_tipo['metros_cuadrados'] > df_tipo['metros_cuadrados'].quantile(0.75)).astype(int)

    if 'habitaciones' in cfg['features_extra']:
        df_tipo['muchos_banos'] = (df_tipo['banos'] > 2).astype(int)
        df_tipo['tiene_parking'] = (df_tipo['estacionamientos'] > 0).astype(int)

    features = [
        'metros_cuadrados', 'log_metros', 'latitud', 'longitud',
        'dist_metro_km', 'precio_m2_barrio', 'precio_mediano_barrio',
        'count_barrio', 'm2_vs_barrio', 'es_grande', 'valor_barrio_estimado',
    ]
    for f in cfg['features_extra']:
        features.append(f)
    if 'habitaciones' in cfg['features_extra']:
        features.extend(['muchos_banos', 'tiene_parking'])

    # Add amenity features for apartments
    if tipo_nombre == 'Apartamento':
        estado_map = {'Nuevo': 2, 'Remodelado': 1, 'Pre-construccion': 3, '': 0}
        df_tipo['estado_num'] = df_tipo['estado'].map(estado_map).fillna(0)
        df_tipo['tiene_vista_mar'] = df_tipo['vista'].apply(
            lambda v: 1 if 'mar' in str(v).lower() else 0
        )
        df_tipo['tiene_vista_ciudad'] = df_tipo['vista'].apply(
            lambda v: 1 if 'ciudad' in str(v).lower() else 0
        )
        for col in ['tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
                    'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
                    'total_amenidades', 'piso', 'tiene_vista_mar',
                    'tiene_vista_ciudad', 'estado_num']:
            df_tipo[col] = df_tipo[col].fillna(0)
        features.extend([
            'tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
            'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
            'total_amenidades', 'tiene_vista_mar', 'tiene_vista_ciudad',
            'piso', 'estado_num',
        ])

    target = 'precio'
    df_m = df_tipo[features + [target]].fillna(-1)
    X = df_m[features]
    y = df_m[target]

    # Train
    modelo = GradientBoostingRegressor(
        n_estimators=500, max_depth=4, learning_rate=0.05,
        min_samples_leaf=10, subsample=0.8, random_state=42,
    )
    cv = cross_val_score(modelo, X, y, cv=5, scoring='r2')
    print('\nR2 validacion cruzada: ' + str(round(cv.mean(), 3))
          + ' (+/- ' + str(round(cv.std(), 3)) + ')')

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    modelo.fit(X_train, y_train)
    pred = modelo.predict(X_test)
    r2 = r2_score(y_test, pred)
    mae = mean_absolute_error(y_test, pred)
    print('R2: ' + str(round(r2, 3)) + ' | MAE: $' + str(int(mae)))

    # PREDICT ALL with barrio limits
    df_tipo['valor_estimado_raw'] = modelo.predict(df_tipo[features].fillna(-1).values)

    # CAP predictions to barrio limits
    def cap_prediccion(row):
        raw = row['valor_estimado_raw']
        barrio = row['barrio']
        bl = barrio_limits[barrio_limits['barrio'] == barrio]
        if len(bl) > 0:
            bl = bl.iloc[0]
            raw = max(raw, bl['limite_inferior'])
            raw = min(raw, bl['limite_superior'])
        return raw

    df_tipo['valor_estimado'] = df_tipo.apply(cap_prediccion, axis=1)

    # Calculate deals
    df_tipo['descuento_pct'] = (
        (df_tipo['valor_estimado'] - df_tipo['precio'])
        / df_tipo['valor_estimado'] * 100
    )
    df_tipo['ahorro'] = df_tipo['valor_estimado'] - df_tipo['precio']

    # Only keep realistic deals (15-40% discount)
    ofertas = df_tipo[
        (df_tipo['descuento_pct'] > 10) &
        (df_tipo['descuento_pct'] < 40) &
        (df_tipo['valor_estimado'] > 0) &
        (df_tipo['ahorro'] > 5000)
    ].sort_values('descuento_pct', ascending=False)

    print('\nOfertas realistas (10-40% descuento): ' + str(len(ofertas)))
    if len(ofertas) > 0:
        for _, o in ofertas.head(10).iterrows():
            print('  ' + str(o.get('barrio', '')).ljust(18)
                  + str(int(o['metros_cuadrados'])).rjust(5) + 'm2'
                  + ' | Lista: $' + str(int(o['precio']))
                  + ' | Estimado: $' + str(int(o['valor_estimado']))
                  + ' | -' + str(round(o['descuento_pct'], 1)) + '%')

    # Save
    os.makedirs('models', exist_ok=True)
    os.makedirs('outputs', exist_ok=True)
    nombre = 'models/modelo_' + tipo_nombre.lower() + '_v4.pkl'
    joblib.dump(modelo, nombre)
    joblib.dump(barrio_stats, 'models/barrio_stats_' + tipo_nombre.lower() + '.pkl')
    joblib.dump(barrio_limits, 'models/barrio_limits_' + tipo_nombre.lower() + '.pkl')
    ofertas.to_csv('outputs/ofertas_' + tipo_nombre.lower() + '.csv', index=False)
    print('Modelo: ' + nombre)

    return modelo, barrio_stats, barrio_limits


# ============================================
# ENTRENAR APARTAMENTOS
# ============================================
df_apt = df[df['tipo_propiedad'] == 'Apartamento'].copy()
modelo_apt, bs_apt, bl_apt = entrenar_modelo(df_apt, 'Apartamento', {
    'min_precio': 30000, 'max_precio': 3000000,
    'min_m2': 20, 'max_m2': 1000,
    'features_extra': ['habitaciones', 'banos', 'estacionamientos'],
})

# ============================================
# ENTRENAR CASAS
# ============================================
df_casa = df[df['tipo_propiedad'] == 'Casa'].copy()
modelo_casa, bs_casa, bl_casa = entrenar_modelo(df_casa, 'Casa', {
    'min_precio': 30000, 'max_precio': 4000000,
    'min_m2': 40, 'max_m2': 2000,
    'features_extra': ['habitaciones', 'banos', 'estacionamientos'],
})

print('\n' + '=' * 50)
print('COMPLETADO')
print('=' * 50)
