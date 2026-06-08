import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.ensemble import GradientBoostingRegressor
import os
import joblib

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== FASE 3: MODELOS MEJORADOS ===')
print('Total propiedades:', len(df))
print()

configs = {
    'Apartamento': {
        'min_precio': 30000, 'max_precio': 3000000,
        'min_m2': 20, 'max_m2': 1000,
        'features_extra': ['habitaciones', 'banos', 'estacionamientos'],
    },
    'Casa': {
        'min_precio': 30000, 'max_precio': 4000000,
        'min_m2': 40, 'max_m2': 2000,
        'features_extra': ['habitaciones', 'banos', 'estacionamientos'],
    },
    'Terreno': {
        'min_precio': 10000, 'max_precio': 5000000,
        'min_m2': 50, 'max_m2': 50000,
        'features_extra': [],
    },
}

resultados = []

for tipo, cfg in configs.items():
    df_tipo = df[df['tipo_propiedad'] == tipo].copy()
    print('=' * 50)
    print(tipo.upper() + ' (' + str(len(df_tipo)) + ' propiedades)')
    print('=' * 50)

    if len(df_tipo) < 50:
        print('Muy pocas propiedades. Saltando.\n')
        continue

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
    print('Despues de limpiar:', len(df_tipo))

    if len(df_tipo) < 30:
        print('Muy pocos datos. Saltando.\n')
        continue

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

    if 'banos' in cfg['features_extra']:
        df_tipo['muchos_banos'] = (df_tipo['banos'] > 2).astype(int)
        df_tipo['tiene_parking'] = (df_tipo['estacionamientos'] > 0).astype(int)

    # Build features list
    features = [
        'metros_cuadrados', 'log_metros', 'latitud', 'longitud',
        'dist_metro_km', 'precio_m2_barrio', 'precio_mediano_barrio',
        'count_barrio', 'm2_vs_barrio', 'es_grande', 'valor_barrio_estimado',
    ]
    for f in cfg['features_extra']:
        features.append(f)
    if 'banos' in cfg['features_extra']:
        features.append('muchos_banos')
        features.append('tiene_parking')

    target = 'precio'
    df_m = df_tipo[features + [target]].fillna(-1)
    X = df_m[features]
    y = df_m[target]

    # Cross validation
    modelo = GradientBoostingRegressor(
        n_estimators=500,
        max_depth=4,
        learning_rate=0.05,
        min_samples_leaf=10,
        subsample=0.8,
        random_state=42,
    )
    cv_scores = cross_val_score(modelo, X, y, cv=5, scoring='r2')
    print('R2 validacion cruzada: ' + str(round(cv_scores.mean(), 3))
          + ' (+/- ' + str(round(cv_scores.std(), 3)) + ')')

    # Train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    modelo.fit(X_train, y_train)
    pred = modelo.predict(X_test)

    mae = mean_absolute_error(y_test, pred)
    r2 = r2_score(y_test, pred)

    print('MAE: $' + str(int(mae)))
    print('R2: ' + str(round(r2, 3)))
    if r2 > 0.85:
        print('EXCELENTE!')
    elif r2 > 0.75:
        print('BUEN modelo!')
    elif r2 > 0.60:
        print('ACEPTABLE.')
    else:
        print('BAJO.')

    resultados.append({'tipo': tipo, 'r2': round(r2, 3), 'mae': int(mae), 'n': len(df_m)})

    # Top features
    imp = pd.DataFrame({
        'feature': features,
        'importancia': modelo.feature_importances_
    }).sort_values('importancia', ascending=False)
    print('Top 5 features:')
    for _, row in imp.head(5).iterrows():
        bar = '#' * int(row['importancia'] * 40)
        print('  ' + row['feature'].ljust(25) + str(round(row['importancia'], 3)).ljust(8) + bar)

    # Save model
    os.makedirs('models', exist_ok=True)
    nombre = 'models/modelo_' + tipo.lower() + '_v2.pkl'
    joblib.dump(modelo, nombre)
    joblib.dump(barrio_stats, 'models/barrio_stats_' + tipo.lower() + '.pkl')
    print('Modelo guardado: ' + nombre)

    # Find deals
    df_tipo['valor_estimado'] = modelo.predict(df_tipo[features].fillna(-1))
    df_tipo['descuento_pct'] = (
        (df_tipo['valor_estimado'] - df_tipo['precio'])
        / df_tipo['valor_estimado'] * 100
    )
    ofertas = df_tipo[
        (df_tipo['descuento_pct'] > 15) &
        (df_tipo['valor_estimado'] > 0) &
        (df_tipo['descuento_pct'] < 80)
    ].sort_values('descuento_pct', ascending=False)

    print('Ofertas (>15% descuento): ' + str(len(ofertas)))
    if len(ofertas) > 0:
        for _, o in ofertas.head(5).iterrows():
            print('  ' + str(o.get('barrio', '')).ljust(18)
                  + str(int(o['metros_cuadrados'])).rjust(6) + 'm2'
                  + ' | Lista: $' + str(int(o['precio']))
                  + ' | Estimado: $' + str(int(o['valor_estimado']))
                  + ' | -' + str(round(o['descuento_pct'], 1)) + '%')
        os.makedirs('outputs', exist_ok=True)
        ofertas.to_csv('outputs/ofertas_' + tipo.lower() + '.csv', index=False)
    print()

# Final summary
print('=' * 50)
print('RESUMEN FINAL')
print('=' * 50)
for r in resultados:
    print('  ' + r['tipo'].ljust(15) + 'R2: ' + str(r['r2']).ljust(8)
          + 'MAE: $' + str(r['mae']).ljust(10) + 'N: ' + str(r['n']))
