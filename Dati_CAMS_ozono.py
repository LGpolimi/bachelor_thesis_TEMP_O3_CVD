# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 1: "Extract, Transform and Load (ETL)"
# Download, filtro e preparazione dei dati CAMS sull'ozono.
#
# INPUT:
#   - File NetCDF (.nc) forniti da CAMS
#
# OUTPUT:
#   - dati_CAMS_ozono_elaborati.csv
#
# ==============================================================================

import os
import xarray as xr
import pandas as pd

# ============================================================
# ANNI DA ESCLUDERE DALL'ANALISI
#
# Gli anni 2020, 2021 e 2022 vengono esclusi poiché
# influenzati dalla pandemia COVID-19.
# ============================================================

anni_da_escludere = {2020, 2021, 2022}

#Percorsi delle cartelle di input e output
input_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS"
output_folder = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.Ozono"

dataframes = []

# ============================================================
# LETTURA DEI FILE CAMS
#
# Tutti i file NetCDF (.nc) presenti nella cartella vengono
# letti automaticamente. Ogni file rappresenta un mese di
# osservazione delle concentrazioni di ozono.
# ============================================================

controllo_stampato = False

for file in os.listdir(input_folder):
    if file.endswith('.nc'):
        file_path = os.path.join(input_folder, file)

        try:

            ds = xr.open_dataset(file_path)

            if not controllo_stampato:
                print("\n==============================")
                print(f"File: {file}")
                print("==============================")
                print(ds)
                print()
                print(ds["time"])
                print()
                print(ds["time"].attrs)
                print("==============================")

            # ============================================================
            # CONTROLLO DELLE VARIABILI PRESENTI
            #
            # Stampa il nome della variabile contenente l'ozono
            # e le relative unità di misura.
            # Serve per verificare se sarà necessaria una conversione
            # nelle fasi successive dell'analisi.
            # ============================================================

            if not controllo_stampato:
                o3_var = list(ds.data_vars)[0]

                print(f"\nVariabile trovata: {o3_var}")
                print(f"Unità di misura: {ds[o3_var].attrs.get('units', 'Non specificata')}")
                print(ds[o3_var].attrs)

                controllo_stampato = True

            df = ds.to_dataframe().reset_index()

            if len(dataframes) == 0:
                print("\n========== CONTROLLO OZONO ==========")

                print(df[o3_var].head())

                print(df[o3_var].describe())

            # Uniformo il nome delle coordinate geografiche
            df.rename(
                columns={
                    "lat": "latitude",
                    "lon": "longitude"
                },
                inplace=True
            )

            #controllo che ci siano le colonne necessarie
            if (
                    "latitude" in df.columns
                    and "longitude" in df.columns
                    and "time" in df.columns
            ):
                # ============================================================
                # CONVERSIONE DELLA DATA
                #
                # Nei file CAMS la variabile "time" è salvata come intero
                # nel formato AAAAMMGG (es. 20200801).
                # Viene convertita in un oggetto datetime per consentire
                # le successive operazioni temporali.
                # ============================================================

                df["time"] = pd.to_datetime(
                    df["time"].astype(str),
                    format="%Y%m%d"
                )

                # ============================================================
                # ESCLUSIONE DEL PERIODO COVID
                #
                # Vengono eliminate le osservazioni appartenenti
                # agli anni 2020, 2021 e 2022.
                # ============================================================

                df = df[
                    ~df["time"].dt.year.isin(anni_da_escludere)
                ]

                # ============================================================
                # ORDINAMENTO DELLA SERIE TEMPORALE
                #
                # I dati vengono ordinati per coordinate geografiche e tempo,
                # mantenendo l'intera serie temporale.
                # Non viene effettuata alcuna riduzione delle osservazioni,
                # così da preservare tutte le misure disponibili.
                # ============================================================

                df_filtered = df.sort_values(
                    by=["latitude", "longitude", "time"]
                )

                #aggiungo il dataFrame filtrato alla lista
                dataframes.append(df_filtered)
            else:
                print(f"Il file {file} non contiene le colonne richieste ('lat', 'lon', 'time').")
        except Exception as e:
            print(f"Errore durante l'elaborazione del file {file}: {e}")

#unisco tutti i dataFrame filtrati in un unico DataFrame
if dataframes:
    combined_df = pd.concat(dataframes, ignore_index=True)

    # ============================================================
    # ELIMINAZIONE DI EVENTUALI DUPLICATI
    #
    # Rimuove eventuali osservazioni duplicate aventi
    # la stessa coordinata geografica e lo stesso istante
    # temporale.
    # ============================================================

    combined_df = combined_df.drop_duplicates(
        subset=[
            "latitude",
            "longitude",
            "time"
        ]
    )

    #rinomino le colonne 'lat' e 'lon' in 'latitude' e 'longitude'
    combined_df.rename(columns={'lat': 'latitude', 'lon': 'longitude'}, inplace=True)

    # ============================================================
    # SALVATAGGIO
    #
    # Il dataset finale, comprendente tutte le osservazioni
    # disponibili delle concentrazioni di ozono, viene salvato
    # in formato CSV nella cartella di output.
    # ============================================================

    combined_csv_path = os.path.join(output_folder, "dati_CAMS_ozono.csv")

    # ===========================
    # CONTROLLI DI QUALITÀ
    # ===========================

    print("\n========== CONTROLLO DATI ==========")

    print(f"Numero totale record: {len(combined_df)}")

    print(f"Prima data: {combined_df['time'].min()}")

    print(f"Ultima data: {combined_df['time'].max()}")

    print()

    print("Anni presenti:")

    print(sorted(
        combined_df["time"].dt.year.unique()
    ))

    combined_df.to_csv(combined_csv_path, index=False)

    print(f"Elaborazione completata. File combinato salvato in: {combined_csv_path}")
else:
    print("Non ci sono dati validi da combinare.")