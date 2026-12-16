# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 2: "Preprocessing"
# I dati sanitari AREU vengono intersecati con la griglia geografica,
# raggruppati nelle zone corrispondenti e sottoposti a riduzione del
# rumore, per ottenere una time-series in funzione del tempo più
# rappresentativa.
#
# INPUT:
#
#
# OUTPUT:
#
#
# ==============================================================================

import pandas as pd
import geopandas as gpd
import os

#percorsi dei dati in input e output
input_dati = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.AREU/dati_AREU_elaborati.csv"
input_griglia = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/GriglieGeografiche/LMB3A.shp"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.AREU adattati alla grigllia"
os.makedirs(output_path, exist_ok=True)

#Leggo il dataset AREU
data = pd.read_csv(input_dati)

#Convertire la colonna DATA in formato datetime
if 'DATA' in data.columns:
    data['DATA'] = pd.to_datetime(data['DATA'], errors='coerce')  # Converte e gestisce eventuali errori
    data = data.dropna(subset=["DATA", "LAT", "LONG"])
else:
    raise ValueError("La colonna 'DATA' non è presente nel dataset.")

#Verifico se ci sono valori non convertiti (NaT)
if data['DATA'].isnull().sum() > 0:
    print("Attenzione: alcuni valori in 'DATA' non sono validi datetime e saranno ignorati.")

#Creo un GeoDataFrame da LAT e LONG
if 'LAT' not in data.columns or 'LONG' not in data.columns:
    raise ValueError("Il dataset deve contenere le colonne 'LAT' e 'LONG'.")

#Creo geometrie dai campi LAT e LONG
data_gdf = gpd.GeoDataFrame(
    data,
    geometry=gpd.points_from_xy(data['LONG'], data['LAT']),
    crs="EPSG:4326"  # Sistema di riferimento spaziale WGS84
)

#Leggo la griglia geografica
grids = gpd.read_file(input_griglia)
print(grids.columns)
print(grids.head())

data_gdf = data_gdf.to_crs(grids.crs)

# ============================================================
# IDENTIFICATIVO DELLE CELLE DELLA GRIGLIA
#
# Utilizziamo l'identificativo originale della griglia
# geografica (LMB3A_IDcu) come chiave univoca per le
# successive operazioni di aggregazione e merge.
# ============================================================

if "id_cella" not in grids.columns:
    grids["id_cella"] = grids["LMB3A_IDcu"]

#Unisco i dati con la griglia
#Associa ogni punto a una cella della griglia utilizzando un spatial join
data_with_grid = gpd.sjoin(data_gdf, grids, how="left", predicate="intersects")

#Aggiungo una colonna per contare i casi
data_with_grid['casi'] = 1

#Sommo i casi totali per giorno e cella
result = (
    data_with_grid.groupby(['DATA', 'id_cella'])
    .agg({
        'casi': 'sum'  # Somma i casi
    })
    .reset_index()
)

# ============================================================
# CREAZIONE DEL CALENDARIO COMPLETO
# ============================================================

tutte_le_date = pd.date_range(
    start=result["DATA"].min(),
    end=result["DATA"].max(),
    freq="D"
)

tutte_le_celle = grids["id_cella"].unique()

indice_completo = pd.MultiIndex.from_product(
    [tutte_le_date, tutte_le_celle],
    names=["DATA", "id_cella"]
)

# Trasformo il MultiIndex in DataFrame
df_completo = indice_completo.to_frame(index=False)

# Unisco il calendario completo con i casi osservati
result = df_completo.merge(
    result,
    on=["DATA","id_cella"],
    how="left"
)
# I giorni senza casi diventano esplicitamente 0
result["casi"] = (
    result["casi"]
    .fillna(0)
    .astype(int)
)

# Unisco il risultato con la geometria della griglia per ottenere geometrie per cella
result = result.merge(grids[['id_cella', 'geometry']], on='id_cella', how='left')

result_gdf = gpd.GeoDataFrame(result, geometry='geometry', crs=grids.crs)

#Forzo la colonna 'DATA' nel formato 'date' per shapefile
#la conversione a 'date' (senza l'ora) per evitare l'avviso
result_gdf['DATA'] = result_gdf['DATA'].dt.date  # Converte a solo data (senza ora)

#Salvo l'output come shapefile
output_shapefile = os.path.join(output_path, "dati_AREU_griglie.shp")
result_gdf.to_file(output_shapefile)
print(f"File shapefile salvato con successo in {output_shapefile}")

#Salvo anche come CSV
output_csv = os.path.join(output_path, "dati_AREU_griglie.csv")
result_gdf.drop(columns='geometry').to_csv(output_csv, index=False)
print(f"File CSV salvato con successo in {output_csv}")