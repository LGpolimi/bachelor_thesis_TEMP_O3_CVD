# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 0: "Download dei dati aggiuntivi sull'ozono"
# Scarica automaticamente da Copernicus/CAMS (tramite API CDS) i dati orari/
# sub-giornalieri di ozono sull'area della Lombardia, li aggrega in medie
# giornaliere e li salva come file NetCDF (.nc) mensili pronti per l'ETL.
#
# INPUT:
#   • Richiesta API al dataset CAMS 'cams-europe-air-quality-reanalyses'
#     (configurata tramite credenziali CDS locali)
#
# OUTPUT:
#   • File NetCDF (.nc) giornalieri per mese (daily_O3_YYYY_MM.nc) forniti da CAMS
# ==============================================================================

import cdsapi
import xarray as xr
import os
import pandas as pd
import zipfile

# Inizializzo il client API per interrogare il Climate/Atmosphere Data Store (leggo le credenziali locali)
c = cdsapi.Client()

# Cartella in cui salvare i file NetCDF giornalieri finali
download_dir = '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Ozono'
os.makedirs(download_dir, exist_ok=True)

# Bounding box geografico attorno alla Lombardia nel formato [Nord, Ovest, Sud, Est] in gradi (WGS84)
lombardia_bbox = [46.9, 8.4, 44.7, 11.65]

# Intervallo di anni e mesi da scaricare ed elaborare
years = ['2021', '2022', '2023', '2024', '2025']
months = [f"{m:02d}" for m in range(1, 13)]

for year in years:
    for month in months:
        # Percorsi del file .nc finale e degli elementi temporanei usati per estrazione
        output_filename = os.path.join(download_dir, f"daily_O3_{year}_{month}.nc")
        temp_zip = os.path.join(download_dir, f"temp_{year}_{month}.zip")
        extract_folder = os.path.join(download_dir, f"extracted_{year}_{month}")

        # Salto il download se il file mensile finale esiste già
        if os.path.exists(output_filename):
            print(f"File {output_filename} già presente, salto...")
            continue

        print(f"\n--- Elaborazione per il mese: {year}-{month} ---")

        try:
            # Scarico l'archivio ZIP da CAMS con i dati di ozono al suolo (level '0', modello ensemble)
            c.retrieve(
                'cams-europe-air-quality-reanalyses',
                {
                    'variable': 'ozone',
                    'model': 'ensemble',
                    'level': '0',
                    'type': 'interim_reanalysis',
                    'year': year,
                    'month': month,
                    'area': lombardia_bbox,
                    'format': 'zip',
                },
                temp_zip
            )

            # Estraggo il file .nc contenuto nello ZIP
            with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                zip_ref.extractall(extract_folder)

            # Individuo il file NetCDF (.nc) estratto dall'archivio
            extracted_files = [f for f in os.listdir(extract_folder) if f.endswith('.nc')]
            if not extracted_files:
                raise FileNotFoundError("Nessun file .nc trovato nell'archivio scaricato.")

            nc_file_path = os.path.join(extract_folder, extracted_files[0])

            # Apro il file NetCDF grezzo estratto con xarray e recupero il nome della variabile ozono
            ds = xr.open_dataset(nc_file_path, engine='netcdf4')
            var_name = list(ds.data_vars.keys())[0]

            # Calcolo la media giornaliera
            ds_daily = ds[[var_name]].resample(time='1D').mean()

            # Rinomino la variabile in 'pollution' per allinearlo agli script successivi
            ds_daily = ds_daily.rename({var_name: 'pollution'})

            # Converto l'asse temporale in intero YYYYMMDD, per uniformità con gli altri file
            time_dt = pd.to_datetime(ds_daily.time.values)
            time_int = time_dt.strftime('%Y%m%d').astype('int32')
            ds_daily['time'] = time_int

            # Salvo il file finale in formato NetCDF
            ds_daily.to_netcdf(output_filename)

            # Chiudo i dataset
            ds.close()
            ds_daily.close()

            # Rimuovo i file e le cartelle temporanee
            if os.path.exists(temp_zip):
                os.remove(temp_zip)
            for f in os.listdir(extract_folder):
                os.remove(os.path.join(extract_folder, f))
            os.rmdir(extract_folder)

            print(f"Completato con successo: {output_filename}")

        except Exception as e:
            print(f"Errore durante l'elaborazione del mese {year}-{month}: {e}")