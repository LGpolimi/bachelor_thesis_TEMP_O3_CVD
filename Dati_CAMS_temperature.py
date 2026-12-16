# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 1: "Extract, Transform and Load (ETL)"
# Download, filtro e preparazione dei dati CAMS sulle temperature.
#
# INPUT:
#   - File NetCDF (.nc) forniti da CAMS
#
# OUTPUT:
#   - dati_CAMS_temperature_elaborati.csv
#
# ==============================================================================

import os
import pandas as pd

#percorso della cartella contenente i dataframe da combinare
input_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS_Temperature"

#percorso della cartella di output
output_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.Temperature"
output_filtered_file = os.path.join(output_folder, "dati_CAMS_temperatura_filtrato.csv")

# ============================================================
# ANNI DA ESCLUDERE DALL'ANALISI
#
# Gli anni 2020, 2021 e 2022 vengono esclusi poiché
# influenzati dalla pandemia COVID-19.
# ============================================================

anni_da_escludere = {2020, 2021, 2022}

# elenco di tutti i file .nc nella cartella
nc_files = [f for f in os.listdir(input_folder) if f.endswith(".nc")]

#creo la cartella di output se non esiste
os.makedirs(output_folder, exist_ok=True)

df_list = []

import xarray as xr

for file in nc_files:
    file_path = os.path.join(input_folder, file)

    ds = xr.open_dataset(file_path)

    # conversione in DataFrame
    df = ds.to_dataframe().reset_index()

    # stampa di controllo solo per il primo file
    if len(df_list) == 0:
        print("\n========== CONTROLLO TEMPERATURA ==========")
        print(df["t2m"].head())
        print(df["t2m"].describe())

    # conversione della data
    df["time"] = pd.to_datetime(
        df["time"].astype(str),
        format="%Y%m%d"
    )

    # esclusione degli anni COVID
    df = df[
        ~df["time"].dt.year.isin(anni_da_escludere)
    ]

    # ordinamento
    df = df.sort_values(
        by=["latitude", "longitude", "time"]
    )

    # manteniamo solo le colonne utili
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

final_df = final_df.drop_duplicates(
    subset=["latitude", "longitude", "time"]
)

# ============================================================
# CONTROLLI DI QUALITÀ
# ============================================================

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

final_df.to_csv(output_filtered_file, index=False)

print(f"\nFile filtrato salvato con successo in: {output_filtered_file}")