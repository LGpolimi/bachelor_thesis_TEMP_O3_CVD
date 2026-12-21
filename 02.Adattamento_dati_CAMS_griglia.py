# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 2: "Preprocessing"
# I dati ambientali CAMS vengono intersecati con la griglia geografica,
# raggruppati nelle zone corrispondenti e sottoposti a riduzione del
# rumore, per ottenere una time-series in funzione del tempo più
# rappresentativa.
#
# INPUT:
#   • dati_CAMS_ozono_elaborati.csv
#   • dati_CAMS_temperatura_elaborati.csv
#   • LMB3A.shp (shapefile della griglia geografica)
#
# OUTPUT:
#   • dati_ozono_adattati_griglia.cpg
#   • dati_ozono_adattati_griglia.csv
#   • dati_ozono_adattati_griglia.dbf
#   • dati_ozono_adattati_griglia.prj
#   • dati_ozono_adattati_griglia.shp
#   • dati_ozono_adattati_griglia.shx
#
#   • dati_temperatura_adattati_griglia.cpg
#   • dati_temperatura_adattati_griglia.csv
#   • dati_temperatura_adattati_griglia.dbf
#   • dati_temperatura_adattati_griglia.prj
#   • dati_temperatura_adattati_griglia.shp
#   • dati_temperatura_adattati_griglia.shx
# ==============================================================================

import geopandas as gpd
import pandas as pd
import os

def processa_dati(input_csv, input_griglia, output_path, output_name, colonna_valore, colonna_tempo):

    # Carico la griglia geografica di riferimento
    griglia = gpd.read_file(input_griglia)

    # Verifico che la griglia contenga la colonna 'LMB3A_IDcu' (identificativo univoco di cella)
    if 'LMB3A_IDcu' not in griglia.columns:
        raise KeyError("La griglia caricata non contiene una colonna 'LMB3A_IDcu'. Controlla i dati della griglia.")

    # Carico il file CSV dei dati ambientali e rimuovo le righe con coordinate, tempo o valore mancanti
    dati = pd.read_csv(input_csv)
    dati = dati.dropna(
        subset=[
            "latitude",
            "longitude",
            colonna_tempo,
            colonna_valore
        ]
    )

    # Verifico che il file CSV contenga colonne attese: 'latitude', 'longitude', e `colonna_tempo`
    if 'latitude' not in dati.columns or 'longitude' not in dati.columns:
        raise ValueError("Il CSV deve contenere colonne 'latitude' e 'longitude' per le coordinate.")
    if colonna_tempo not in dati.columns:
        raise ValueError(f"Il CSV deve contenere una colonna '{colonna_tempo}' che rappresenti il tempo.")

    # Converto la colonna temporale in datetime ed estraggo il giorno
    dati[colonna_tempo] = pd.to_datetime(
        dati[colonna_tempo],
        errors="coerce"
    )
    dati["DATA"] = dati[colonna_tempo].dt.floor("D")
    print(f"Primi valori nella colonna '{colonna_tempo}':\n{dati[colonna_tempo].head()}")

    # Converto il CSV in un GeoDataFrame di punti (longitude, latitude) in sistema WGS84 (EPSG:4326)
    geometry = gpd.points_from_xy(
        dati["longitude"],
        dati["latitude"]
    )
    gdf_dati = gpd.GeoDataFrame(dati, geometry=geometry, crs="EPSG:4326")

    # Riporto i punti nello stesso sistema di riferimento (CRS) della griglia, per il confronto spaziale
    if gdf_dati.crs != griglia.crs:
        gdf_dati = gdf_dati.to_crs(griglia.crs)

    # Mantengo solo i punti che ricadono all'interno di una cella della griglia
    dati_uniti = gpd.sjoin(gdf_dati, griglia, how="inner", predicate="within")

    # Verifico che l'unione spaziale abbia prodotto dati e interrompo l'esecuzione se nessun punto cade dentro la griglia
    if dati_uniti.empty:
        raise ValueError("L'unione spaziale non ha prodotto risultati. Verifica che le geometrie e i CRS siano corretti.")

    # Controllo che 'colonna_valore' sia nei dati uniti
    if colonna_valore not in dati_uniti.columns:
        raise KeyError(f"La colonna '{colonna_valore}' non è presente nei dati uniti. Controlla il CSV.")

    # Calcolo la media giornaliera della variabile ambientale per ciascuna cella e data
    statistiche = (
        dati_uniti.groupby(["LMB3A_IDcu", "DATA"])[colonna_valore]
        .mean()
        .reset_index()
        .rename(columns={colonna_valore: f"mean_{colonna_valore}"})
    )

    # Controllo i risultati del raggruppamento
    print(f"Primi risultati raggruppati:\n{statistiche.head()}")

    # Calcolo latitudine e longitudine medie dei punti associati a ciascuna cella geografica
    coordinate_medie = (
        dati_uniti.groupby("LMB3A_IDcu")[["latitude", "longitude"]]
        .mean()
        .reset_index()
    )

    # Unisco le coordinate medie ai risultati aggregati
    risultati = statistiche.merge(coordinate_medie, on="LMB3A_IDcu", how="left")

    # Definisco i percorsi di uscita per il CSV giornaliero e per lo shapefile
    output_csv = os.path.join(output_path, f"{output_name}.csv")
    output_shp = os.path.join(output_path, f"{output_name}.shp")

    # Salvo la serie spazio-temporale giornaliera in formato CSV
    risultati.to_csv(output_csv, index=False)

    # Calcolo la media complessiva sull'intero periodo per cella per rappresentarla nello shapefile
    media_periodo = (
        risultati
        .groupby("LMB3A_IDcu")[f"mean_{colonna_valore}"]
        .mean()
        .reset_index()
    )

    # Collego la media di periodo ai poligoni della griglia e salvo lo shapefile
    griglia_output = griglia.merge(
        media_periodo,
        on="LMB3A_IDcu",
        how="left"
    )
    griglia_output.to_file(output_shp)

    print(f"Elaborazione completata per {output_name}. File salvati in:\n- {output_csv}\n- {output_shp}")

    # Stampo metriche di controllo sul numero di punti associati e sulle righe del CSV finale
    print(f"Numero punti: {len(gdf_dati)}")
    print(f"Celle griglia: {len(griglia)}")
    print(f"Punti associati: {len(dati_uniti)}")
    print(risultati.head())
    print()
    print("Numero righe finali:", len(risultati))
    print(risultati.describe(include="all"))

# Percorsi dei CSV elaborati nella Fase 1, della griglia geografica e della cartella di output
input_temperature = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.Temperature/dati_CAMS_temperatura_elaborati.csv"
input_ozono = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.Ozono/dati_CAMS_ozono_elaborati.csv"
input_griglia = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/GriglieGeografiche/LMB3A.shp"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.CAMS adattati alla griglia"

# Creo la cartella di output se non preesiste
os.makedirs(output_path, exist_ok=True)

# Eseguo il preprocessing su temperatura a 2 metri (t2m) e ozono (pollution)
processa_dati(input_temperature, input_griglia, output_path, "dati_temperatura_adattati_griglia", colonna_valore="t2m", colonna_tempo="time")
processa_dati(input_ozono, input_griglia, output_path, "dati_ozono_adattati_griglia", colonna_valore="pollution", colonna_tempo="time")