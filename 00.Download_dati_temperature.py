# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 0: "Download dei dati aggiuntivi sulle temperature"
# Scarica automaticamente da Copernicus/CAMS (tramite API CDS) i dati orari
# di temperatura a 2 metri ('2m_temperature' da ERA5-Land) sull'area della
# Lombardia, li aggrega in medie giornaliere, li interpola sulla griglia di
# riferimento e li salva come file NetCDF (.nc) mensili, pronti per l'ETL.
#
# INPUT:
#   • Richiesta API CDS al dataset 'reanalysis-era5-land'
#   • Temp_2015_01_lomb.nc (file di riferimento per griglia e coordinate)
#
# OUTPUT:
#   • File NetCDF (.nc) giornalieri per mese (daily_O3_YYYY_MM.nc) forniti da CAMS
# ==============================================================================

import os
import zipfile
import pandas as pd
import xarray as xr
import cdsapi

# Inizializzo il client API CDS per scaricare i dati da Copernicus/CDS
c = cdsapi.Client()

# Cartella in cui salvare i file NetCDF finali (e i file temporanei di estrazione)
download_dir = '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Temperature'
os.makedirs(download_dir, exist_ok=True)

# File del docente usato come riferimento per struttura, coordinate e griglia esatta (x, y, lat, lon)
file_prof_ref = '/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS_Temperature/Temp_2015_01_lomb.nc'

# Apro il dataset di riferimento per leggere coordinate (latitudine/longitudine) e dimensioni (y, x)
ds_prof = xr.open_dataset(file_prof_ref, engine='netcdf4')

# Bounding box leggermente più ampio della Lombardia [Nord, Ovest, Sud, Est] per evitare
# valori mancanti (NaN) ai bordi durante l'interpolazione sulla griglia di riferimento
lombardia_bbox = [47.2, 8.2, 44.3, 12.0]

# Anni e mesi da scaricare ed elaborare
years = ['2021', '2022', '2023', '2024', '2025']
months = [f"{m:02d}" for m in range(1, 13)]

for year in years:
    for month in months:
        # Percorsi del file mensile finale e dei file temporanei usati nel ciclo
        output_filename = os.path.join(
            download_dir, f"Temp_{year}_{month}_lomb.nc"
        )
        temp_zip = os.path.join(download_dir, "temp_download.zip")
        extracted_nc = os.path.join(download_dir, "temp_extracted.nc")

        # Salto il mese se il file finale esiste già (consente di riprendere l'esecuzione senza riscaricare)
        if os.path.exists(output_filename):
            print(f"File {output_filename} già presente, salto...")
            continue

        print(f"\n--- Download & Elaborazione Temperatura: {year}-{month} ---")

        try:
            # Scarico da CDS i dati orari di temperatura a 2 metri da ERA5-Land
            c.retrieve(
                'reanalysis-era5-land',
                {
                    'variable': '2m_temperature',
                    'year': year,
                    'month': month,
                    'day': [f"{d:02d}" for d in range(1, 32)],
                    'time': [f"{h:02d}:00" for h in range(0, 24)],
                    'area': lombardia_bbox,
                    'format': 'netcdf',
                },
                temp_zip,
            )

            # Estraggo il file .nc se CDS ha restituito un archivio ZIP, oppure lo rinomino se è già un .nc
            if zipfile.is_zipfile(temp_zip):
                with zipfile.ZipFile(temp_zip, 'r') as zip_ref:
                    nc_files = [
                        f for f in zip_ref.namelist() if f.endswith('.nc')
                    ]
                    if nc_files:
                        zip_ref.extract(nc_files[0], download_dir)
                        extracted_file_path = os.path.join(
                            download_dir, nc_files[0]
                        )
                        if os.path.exists(extracted_nc):
                            os.remove(extracted_nc)
                        os.rename(extracted_file_path, extracted_nc)
                    else:
                        raise ValueError(
                            "Nessun file .nc trovato all'interno dello ZIP"
                        )
                os.remove(temp_zip)
            else:
                if os.path.exists(extracted_nc):
                    os.remove(extracted_nc)
                os.rename(temp_zip, extracted_nc)

            # Apro il dataset NetCDF estratto e identifico il nome dell'asse temporale e della variabile
            ds = xr.open_dataset(extracted_nc, engine='netcdf4')

            time_var = 'valid_time' if 'valid_time' in ds.coords else 'time'
            main_var = 't2m' if 't2m' in ds.data_vars else list(ds.data_vars.keys())[0]

            # Calcolo la media giornaliera a partire dai valori orari e uniforma il nome a 'time'
            ds_daily = ds[[main_var]].resample({time_var: '1D'}).mean()
            if time_var != 'time':
                ds_daily = ds_daily.rename({time_var: 'time'})

            # Interpolo linearmente i valori giornalieri sulle coordinate del dataset del docente
            lat_src = 'latitude' if 'latitude' in ds_daily.coords else 'lat'
            lon_src = 'longitude' if 'longitude' in ds_daily.coords else 'lon'

            ds_aligned = ds_daily.interp(
                {lat_src: ds_prof.latitude, lon_src: ds_prof.longitude},
                method='linear',
            )

            # Ricostruisco un nuovo Dataset con dimensioni ('time', 'y', 'x') e coordinate coerenti
            # con il file del docente, formattando 'time' come intero YYYYMMDD
            ds_final = xr.Dataset(
                data_vars={
                    't2m': (('time', 'y', 'x'), ds_aligned[main_var].values)
                },
                coords={
                    'time': pd.to_datetime(ds_daily.time.values).strftime('%Y%m%d').astype('int32'),
                    'step': ds_prof.step if 'step' in ds_prof.coords else 0,
                    'heightAboveGround': ds_prof.heightAboveGround if 'heightAboveGround' in ds_prof.coords else 2,
                    'latitude': (('y', 'x'), ds_prof.latitude.values),
                    'longitude': (('y', 'x'), ds_prof.longitude.values),
                },
            )

            # Salvo il dataset finale allineato in formato NetCDF
            ds_final.to_netcdf(output_filename)

            # Chiudo i dataset aperti per liberare le risorse di file
            ds.close()
            ds_daily.close()
            ds_aligned.close()
            ds_final.close()

            # Rimuovo il file NetCDF temporaneo estratto
            if os.path.exists(extracted_nc):
                os.remove(extracted_nc)

            print(f"✅ Salvato ed allineato con successo: Temp_{year}_{month}_lomb.nc")

        except Exception as e:
            print(f"❌ Errore durante il mese {year}-{month}: {e}")
            # In caso di errore, ripulisco i file temporanei residui se presenti
            for tmp in [temp_zip, extracted_nc]:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

# Chiudo il dataset di riferimento aperto a inizio script
ds_prof.close()