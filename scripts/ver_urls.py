import pandas as pd

df = pd.read_csv('data/processed/propiedades_limpias.csv')
print('=== PRIMERAS 10 URLs ===')
for i, url in enumerate(df['url'].head(10)):
    print(i, url)
print()
print('=== UBICACIONES (campo original) ===')
for i, ub in enumerate(df['ubicacion'].head(10)):
    print(i, str(ub)[:100])
print()
print('=== DESCRIPCIONES (primeros 100 chars) ===')
for i, d in enumerate(df['descripcion'].head(5)):
    print(i, str(d)[:150])
