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
#   • dati_AREU_elaborati.csv
#   • LMB3A.shp (shapefile della griglia geografica)
#
# OUTPUT:
#   • dati_AREU_adattati_griglia.cpg
#   • dati_AREU_adattati_griglia.csv
#   • dati_AREU_adattati_griglia.dbf
#   • dati_AREU_adattati_griglia.prj
#   • dati_AREU_adattati_griglia.shp
#   • dati_AREU_adattati_griglia.shx
#
# ==============================================================================

import pandas as pd
import geopandas as gpd
import os

# Indico i percorsi dei dati in input (dataset AREU elaborato e griglia geografica) e della cartella di output
input_dati = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.AREU/dati_AREU_elaborati.csv"
input_griglia = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/GriglieGeografiche/LMB3A.shp"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.AREU adattati alla grigllia"
os.makedirs(output_path, exist_ok=True)

#Leggo il dataset sanitario AREU elaborato nella Fase 1
data = pd.read_csv(input_dati)

# Converto la colonna DATA in formato datetime e rimuovo le righe prive di data o coordinate valide
if 'DATA' in data.columns:
    data['DATA'] = pd.to_datetime(data['DATA'], errors='coerce')  # Converte e gestisce eventuali errori
    data = data.dropna(subset=["DATA", "LAT", "LONG"])
else:
    raise ValueError("La colonna 'DATA' non è presente nel dataset.")

# Verifico se ci sono valori non convertibili (NaT)
if data['DATA'].isnull().sum() > 0:
    print("Attenzione: alcuni valori in 'DATA' non sono validi datetime e saranno ignorati.")

# Verifico la presenza delle colonne di coordinate LAT e LONG
if 'LAT' not in data.columns or 'LONG' not in data.columns:
    raise ValueError("Il dataset deve contenere le colonne 'LAT' e 'LONG'.")

# Creo un GeoDataFrame da LAT e LONG, assumendo sistema di riferimento WGS84 (EPSG:4326)
data_gdf = gpd.GeoDataFrame(
    data,
    geometry=gpd.points_from_xy(data['LONG'], data['LAT']),
    crs="EPSG:4326"  # Sistema di riferimento spaziale WGS84
)

# Leggo lo shapefile della griglia geografica di riferimento
grids = gpd.read_file(input_griglia)
print(grids.columns)
print(grids.head())

# Riporto i punti AREU nello stesso sistema di riferimento (CRS) della griglia per il confronto spaziale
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

# Associo ogni evento sanitario AREU alla cella della griglia geografica che lo contiene o interseca
data_with_grid = gpd.sjoin(data_gdf, grids, how="left", predicate="intersects")

# Aggiungo una colonna per contare i casi
data_with_grid['casi'] = 1

# Sommo i casi totali per giorno e cella
result = (
    data_with_grid.groupby(['DATA', 'id_cella'])
    .agg({
        'casi': 'sum'  # Somma i casi
    })
    .reset_index()
)

# ============================================================
# CREAZIONE DEL CALENDARIO COMPLETO
#
# Viene costruita la griglia spazio-temporale completa
# (tutte le date giornaliere dall'inizio alla fine del
# periodo x tutte le celle), così da rendere espliciti
# i giorni senza eventi con casi = 0.
# ============================================================

# Genero la sequenza continua di giorni tra la prima e l'ultima data osservata
tutte_le_date = pd.date_range(
    start=result["DATA"].min(),
    end=result["DATA"].max(),
    freq="D"
)

# Estraggo l'elenco univoco di tutte le celle della griglia
tutte_le_celle = grids["id_cella"].unique()

# Creo il prodotto cartesiano tra tutte le date e tutte le celle
indice_completo = pd.MultiIndex.from_product(
    [tutte_le_date, tutte_le_celle],
    names=["DATA", "id_cella"]
)

# Converto il MultiIndex in DataFrame tabellare con colonne DATA e id_cella
df_completo = indice_completo.to_frame(index=False)

# Unisco il calendario completo con i casi osservati
result = df_completo.merge(
    result,
    on=["DATA","id_cella"],
    how="left"
)
# I giorni senza casi assumono valore 0
result["casi"] = (
    result["casi"]
    .fillna(0)
    .astype(int)
)

# Unisco il risultato con la geometria della griglia per ottenere geometrie per cella
result = result.merge(grids[['id_cella', 'geometry']], on='id_cella', how='left')

# Converto il DataFrame aggregato in GeoDataFrame, usando la geometria della cella e il CRS della griglia
result_gdf = gpd.GeoDataFrame(result, geometry='geometry', crs=grids.crs)

# Converto la colonna 'DATA' nel formato date (presenta solo la data, senza l'orario) per compatibilità con il formato shapefile
result_gdf['DATA'] = result_gdf['DATA'].dt.date

# Esporto il GeoDataFrame finale in formato shapefile (.shp e file associati)
output_shapefile = os.path.join(output_path, "dati_AREU_adattati_griglia.shp")
result_gdf.to_file(output_shapefile)
print(f"File shapefile salvato con successo in {output_shapefile}")

# Esporto la tabella senza geometria in formato CSV per le analisi tabulari successive
output_csv = os.path.join(output_path, "dati_AREU_adattati_griglia.csv")
result_gdf.drop(columns='geometry').to_csv(output_csv, index=False)
print(f"File CSV salvato con successo in {output_csv}")