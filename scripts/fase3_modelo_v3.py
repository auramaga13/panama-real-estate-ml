import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.ensemble import GradientBoostingRegressor
import os
import joblib

df = pd.read_csv('data/enriched/propiedades_enriquecidas.csv')
print('=== FASE 3 v3: MODELO CON NUEVAS FEATURES ===')

# Apartamentos
df_apt = df[df['tipo_propiedad'] == 'Apartamento'].copy()
print('Apartamentos:', len(df_apt))

df_apt = df_apt[df_apt['precio'].notna() & df_apt['metros_cuadrados'].notna()]
df_apt = df_apt[(df_apt['precio'] > 30000) & (df_apt['precio'] < 3000000)]
df_apt = df_apt[(df_apt['metros_cuadrados'] > 20) & (df_apt['metros_cuadrados'] < 1000)]
print('Despues de limpiar:', len(df_apt))

# Feature engineering (same as before)
global_mean = df_apt['precio_m2'].median()
barrio_stats = df_apt.groupby('barrio').agg(
    precio_m2_barrio=('precio_m2', 'median'),
    precio_mediano_barrio=('precio', 'median'),
    count_barrio=('precio', 'count'),
).reset_index()
barrio_stats.loc[barrio_stats['count_barrio'] < 5, 'precio_m2_barrio'] = global_mean
barrio_stats.loc[barrio_stats['count_barrio'] < 5, 'precio_mediano_barrio'] = df_apt['precio'].median()

df_apt = df_apt.merge(barrio_stats, on='barrio', how='left')
df_apt['precio_m2_barrio'] = df_apt['precio_m2_barrio'].fillna(global_mean)
df_apt['precio_mediano_barrio'] = df_apt['precio_mediano_barrio'].fillna(df_apt['precio'].median())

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

# Encode estado
estado_map = {'Nuevo': 2, 'Remodelado': 1, 'Pre-construccion': 3, '': 0}
df_apt['estado_num'] = df_apt['estado'].map(estado_map).fillna(0)

# Encode vista
df_apt['tiene_vista_mar'] = df_apt['vista'].apply(
    lambda v: 1 if 'mar' in str(v).lower() else 0
)
df_apt['tiene_vista_ciudad'] = df_apt['vista'].apply(
    lambda v: 1 if 'ciudad' in str(v).lower() else 0
)

# Fill NaN in new features
for col in ['tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
            'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
            'total_amenidades', 'tiene_vista', 'piso',
            'tiene_vista_mar', 'tiene_vista_ciudad', 'estado_num']:
    df_apt[col] = df_apt[col].fillna(0)

# OLD features (v2 model)
features_old = [
    'metros_cuadrados', 'log_metros', 'habitaciones', 'banos',
    'estacionamientos', 'latitud', 'longitud', 'dist_metro_km',
    'precio_m2_barrio', 'precio_mediano_barrio', 'count_barrio',
    'm2_vs_barrio', 'es_grande', 'muchos_banos', 'tiene_parking',
    'valor_barrio_estimado',
]

# NEW features
features_new = features_old + [
    'tiene_piscina', 'tiene_gym', 'tiene_seguridad', 'tiene_balcon',
    'tiene_area_social', 'tiene_ascensor', 'tiene_aire',
    'total_amenidades', 'tiene_vista_mar', 'tiene_vista_ciudad',
    'piso', 'estado_num',
]

target = 'precio'

# Train OLD model for comparison
print('\n=== MODELO ANTERIOR (v2, 16 features) ===')
df_m = df_apt[features_old + [target]].fillna(-1)
X_old = df_m[features_old]
y = df_m[target]
X_train, X_test, y_train, y_test = train_test_split(X_old, y, test_size=0.2, random_state=42)

modelo_old = GradientBoostingRegressor(
    n_estimators=500, max_depth=4, learning_rate=0.05,
    min_samples_leaf=10, subsample=0.8, random_state=42,
)
modelo_old.fit(X_train, y_train)
pred_old = modelo_old.predict(X_test)
r2_old = r2_score(y_test, pred_old)
mae_old = mean_absolute_error(y_test, pred_old)
print('R2: ' + str(round(r2_old, 3)))
print('MAE: $' + str(int(mae_old)))

# Train NEW model
print('\n=== MODELO NUEVO (v3, ' + str(len(features_new)) + ' features) ===')
df_m2 = df_apt[features_new + [target]].fillna(-1)
X_new = df_m2[features_new]
X_train2, X_test2, y_train2, y_test2 = train_test_split(X_new, y, test_size=0.2, random_state=42)

modelo_new = GradientBoostingRegressor(
    n_estimators=500, max_depth=4, learning_rate=0.05,
    min_samples_leaf=10, subsample=0.8, random_state=42,
)
cv_scores = cross_val_score(modelo_new, X_new, y, cv=5, scoring='r2')
print('R2 validacion cruzada: ' + str(round(cv_scores.mean(), 3))
      + ' (+/- ' + str(round(cv_scores.std(), 3)) + ')')

modelo_new.fit(X_train2, y_train2)
pred_new = modelo_new.predict(X_test2)
r2_new = r2_score(y_test2, pred_new)
mae_new = mean_absolute_error(y_test2, pred_new)
print('R2: ' + str(round(r2_new, 3)))
print('MAE: $' + str(int(mae_new)))

# Comparison
print('\n=== COMPARACION ===')
print('          R2 antes -> R2 ahora: ' + str(round(r2_old, 3)) + ' -> ' + str(round(r2_new, 3)))
print('         MAE antes -> MAE ahora: $' + str(int(mae_old)) + ' -> $' + str(int(mae_new)))
mejora = (r2_new - r2_old) / r2_old * 100
print('         Mejora en R2: ' + str(round(mejora, 1)) + '%')

# Feature importance
print('\n=== TOP FEATURES (modelo nuevo) ===')
imp = pd.DataFrame({
    'feature': features_new,
    'importancia': modelo_new.feature_importances_
}).sort_values('importancia', ascending=False)
for _, row in imp.iterrows():
    bar = '#' * int(row['importancia'] * 50)
    print('  ' + row['feature'].ljust(25) + str(round(row['importancia'], 3)).ljust(8) + bar)

# Save new model
os.makedirs('models', exist_ok=True)
joblib.dump(modelo_new, 'models/modelo_apartamento_v3.pkl')
joblib.dump(barrio_stats, 'models/barrio_stats_apartamento.pkl')
print('\nModelo guardado: models/modelo_apartamento_v3.pkl')
