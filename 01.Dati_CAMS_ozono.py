# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 1: "Extract, Transform and Load (ETL)"
# I dati ambientali CAMS riguardanti l'ozono vengono estratti dai
# database, convertiti in un formato che li renda interoperabili,
# filtrati e, infine, caricati nell’ambiente di programmazione, per
# l’elaborazione successiva.
#
# INPUT:
#   • File NetCDF (.nc) forniti da CAMS
#
# OUTPUT:
#   • dati_CAMS_ozono_elaborati.csv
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

            # Apro il file NetCDF (.nc) come Dataset multidimensionale xarray
            ds = xr.open_dataset(file_path)

            # ============================================================
            # CONTROLLO DELLE VARIABILI PRESENTI
            #
            # Viene stampato il nome della variabile contenente l'ozono
            # e le relative unità di misura.
            # Questo passaggio serve per verificare se sarà necessaria
            # una conversione nelle fasi successive dell'analisi.
            # ============================================================

            # Stampo la struttura completa e gli attributi temporali solo al primo file elaborato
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

            # Leggo il nome della prima variabile dati e la relativa unità di misura
            if not controllo_stampato:
                o3_var = list(ds.data_vars)[0]

                print(f"\nVariabile trovata: {o3_var}")
                print(f"Unità di misura: {ds[o3_var].attrs.get('units', 'Non specificata')}")
                print(ds[o3_var].attrs)

                controllo_stampato = True

            # Converto il Dataset NetCDF in DataFrame tabellare, portando dimensioni e coordinate come colonne
            df = ds.to_dataframe().reset_index()

            # Stampo statistiche descrittive della variabile ozono sul primo blocco caricato
            if len(dataframes) == 0:
                print("\n========== CONTROLLO OZONO ==========")
                print(df[o3_var].head())
                print(df[o3_var].describe())

            # Uniformo il nome delle coordinate geografiche ('lat'/'lon' -> 'latitude'/'longitude')
            df.rename(
                columns={
                    "lat": "latitude",
                    "lon": "longitude"
                },
                inplace=True
            )

            # Controllo che ci siano le colonne necessarie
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
                # I dati vengono ordinati per coordinate geografiche e data,
                # mantenendo l'intera serie temporale ordinata per cella.
                # ============================================================

                df_filtered = df.sort_values(
                    by=["latitude", "longitude", "time"]
                )

                # Salvo il DataFrame filtrato alla lista per l'unione finale
                dataframes.append(df_filtered)
            else:
                print(f"Il file {file} non contiene le colonne richieste ('lat', 'lon', 'time').")
        except Exception as e:
            print(f"Errore durante l'elaborazione del file {file}: {e}")

# Unisco tutti i DataFrame filtrati in un unico dataset
if dataframes:
    combined_df = pd.concat(dataframes, ignore_index=True)

    # ============================================================
    # ELIMINAZIONE DI EVENTUALI DUPLICATI
    #
    # Vengono rimosse eventuali osservazioni duplicate aventi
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

    # Ribadisco la rinomina delle colonne 'lat' e 'lon' in 'latitude' e 'longitude'
    combined_df.rename(columns={'lat': 'latitude', 'lon': 'longitude'}, inplace=True)

    # ============================================================
    # SALVATAGGIO
    #
    # Il dataset finale, comprendente tutte le osservazioni
    # disponibili delle concentrazioni di ozono, viene salvato
    # in formato CSV nella cartella di output.
    # ============================================================

    # Definisco il percorso completo del file CSV finale da esportare
    combined_csv_path = os.path.join(output_folder, "dati_CAMS_ozono_elaborati.csv")

    # ========================================
    # CONTROLLI DI QUALITÀ
    #
    # Viene stampato il riepilogo finale
    # per verificare numero di righe,
    # copertura temporale e anni inclusi.
    # ========================================

    print("\n========== CONTROLLO DATI ==========")
    print(f"Numero totale record: {len(combined_df)}")
    print(f"Prima data: {combined_df['time'].min()}")
    print(f"Ultima data: {combined_df['time'].max()}")
    print()
    print("Anni presenti:")
    print(sorted(
        combined_df["time"].dt.year.unique()
    ))

    # Esporto il dataset combinato in formato CSV senza colonna indice aggiuntiva
    combined_df.to_csv(combined_csv_path, index=False)

    print(f"Elaborazione completata. File combinato salvato in: {combined_csv_path}")
else:
    print("Non ci sono dati validi da combinare.")