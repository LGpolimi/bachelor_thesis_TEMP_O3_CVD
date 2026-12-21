# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 1: "Extract, Transform and Load (ETL)"
# I dati ambientali CAMS riguardanti le temperature vengono estratti
# dai database, convertiti in un formato che li renda interoperabili,
# filtrati e, infine, caricati nell’ambiente di programmazione, per
# l’elaborazione successiva.
#
# INPUT:
#   • File NetCDF (.nc) forniti da CAMS
#
# OUTPUT:
#   • dati_CAMS_temperatura_elaborati.csv
#
# ==============================================================================

import os
import pandas as pd
import xarray as xr

# Inserisco il percorso alla cartella contenente i dataframe da combinare in input (file .nc grezzi)
input_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS_Temperature"

# Inserisco il percorso alla cartella di output
output_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.Temperature"
output_filtered_file = os.path.join(output_folder, "dati_CAMS_temperatura_elaborati.csv")

# ============================================================
# ANNI DA ESCLUDERE DALL'ANALISI
#
# Gli anni 2020, 2021 e 2022 vengono esclusi poiché
# influenzati dalla pandemia COVID-19.
# ============================================================

anni_da_escludere = {2020, 2021, 2022}

# Eseguo un elenco dei soli file .nc nella cartella di input
nc_files = [f for f in os.listdir(input_folder) if f.endswith(".nc")]

# Creo la cartella di output, se non preesiste
os.makedirs(output_folder, exist_ok=True)

# Creo la lista che raccoglierà i DataFrame filtrati di ciascun file prima dell'unione
df_list = []

# ============================================================
# LETTURA, PULIZIA E FILTRAGGIO DEI FILE NETCDF
# ============================================================

for file in nc_files:
    file_path = os.path.join(input_folder, file)

    # Apro il file NetCDF come dataset multidimensionale
    ds = xr.open_dataset(file_path)

    # Converto in DataFrame
    df = ds.to_dataframe().reset_index()

    # Eseguo una stampa di controllo su anteprima e statistiche di t2m solo sul primo file elaborato.
    if len(df_list) == 0:
        print("\n========== CONTROLLO TEMPERATURA ==========")
        print(df["t2m"].head())
        print(df["t2m"].describe())

    # Converto la colonna temporale in formato datetime
    df["time"] = pd.to_datetime(
        df["time"].astype(str),
        format="%Y%m%d"
    )

    # Rimuovo le osservazioni relative agli anni COVID
    df = df[
        ~df["time"].dt.year.isin(anni_da_escludere)
    ]

    # Ordino la serie per punto geografico (latitudine, longitudine) e istante temporale
    df = df.sort_values(
        by=["latitude", "longitude", "time"]
    )

    # Mantengo solo le coordinate spaziali, il tempo e la temperatura a 2 metri (t2m)
    df = df[
        ["latitude", "longitude", "time", "t2m"]
    ]

    df_list.append(df)

# ============================================================
# UNIONE DEI DATAFRAME
# ============================================================

final_df = pd.concat(df_list, ignore_index=True)

# ============================================================
# ELIMINAZIONE DI EVENTUALI DUPLICATI
# ============================================================

# Elimino eventuali righe duplicate per stessa cella (latitude, longitude) e stesso istante temporale (time)
final_df = final_df.drop_duplicates(
    subset=["latitude", "longitude", "time"]
)

# ============================================================
# CONTROLLI DI QUALITÀ
# ============================================================

# Verifico volume dei dati, intervallo temporale, anni inclusi e distribuzione di t2m
print("\n========== CONTROLLO DATI ==========")

print(f"Numero totale record: {len(final_df)}")
print(f"Prima data: {final_df['time'].min()}")
print(f"Ultima data: {final_df['time'].max()}")

print("\nAnni presenti:")
print(sorted(final_df["time"].dt.year.unique()))

print("\nStatistiche temperatura:")
print(final_df["t2m"].describe())

# ============================================================
# SALVATAGGIO
# ============================================================

# Esporto il dataset finale in CSV senza includere la colonna dell'indice
final_df.to_csv(output_filtered_file, index=False)

print(f"\nFile filtrato salvato con successo in: {output_filtered_file}")