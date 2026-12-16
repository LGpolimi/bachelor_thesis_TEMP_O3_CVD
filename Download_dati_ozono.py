import cdsapi
import xarray as xr
import os
import pandas as pd
import zipfile

c = cdsapi.Client()

download_dir = '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Ozono'
os.makedirs(download_dir, exist_ok=True)

lombardia_bbox = [46.9, 8.4, 44.7, 11.65]

years = ['2021', '2022', '2023', '2024', '2025']
months = [f"{m:02d}" for m in range(1, 13)]

for year in years:
    for month in months:
        output_filename = os.path.join(download_dir, f"daily_O3_{year}_{month}.nc")
        temp_zip = os.path.join(download_dir, f"temp_{year}_{month}.zip")
        extract_folder = os.path.join(download_dir, f"extracted_{year}_{month}")

        # Salta se il file mensile finale esiste già
        if os.path.exists(output_filename):
            print(f"File {output_filename} già presente, salto...")
            continue

        print(f"\n--- Elaborazione per il mese: {year}-{month} ---")

        try:
            # 1. Scarica l'archivio ZIP da CAMS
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

            # 2. Estrae il file .nc contenuto nello ZIP
            with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                zip_ref.extractall(extract_folder)

            # Cerca il file .nc estratto nella cartella
            extracted_files = [f for f in os.listdir(extract_folder) if f.endswith('.nc')]
            if not extracted_files:
                raise FileNotFoundError("Nessun file .nc trovato nell'archivio scaricato.")

            nc_file_path = os.path.join(extract_folder, extracted_files[0])

            # 3. Apre il file NetCDF estratto con xarray
            ds = xr.open_dataset(nc_file_path, engine='netcdf4')
            var_name = list(ds.data_vars.keys())[0]

            # 4. Calcola la media giornaliera
            ds_daily = ds[[var_name]].resample(time='1D').mean()

            # 5. Rinomina la variabile in 'pollution'
            ds_daily = ds_daily.rename({var_name: 'pollution'})

            # 6. Formatta la colonna time in int YYYYMMDD
            time_dt = pd.to_datetime(ds_daily.time.values)
            time_int = time_dt.strftime('%Y%m%d').astype('int32')
            ds_daily['time'] = time_int

            # 7. Salva il file finale
            ds_daily.to_netcdf(output_filename)

            # Chiudi i dataset
            ds.close()
            ds_daily.close()

            # Pulisci i file e le cartelle temporanee
            if os.path.exists(temp_zip):
                os.remove(temp_zip)
            for f in os.listdir(extract_folder):
                os.remove(os.path.join(extract_folder, f))
            os.rmdir(extract_folder)

            print(f"Completato con successo: {output_filename}")

        except Exception as e:
            print(f"Errore durante l'elaborazione del mese {year}-{month}: {e}")