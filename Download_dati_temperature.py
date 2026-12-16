import os
import zipfile
import pandas as pd
import xarray as xr
import cdsapi

c = cdsapi.Client()

download_dir = '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Temperature'
os.makedirs(download_dir, exist_ok=True)

# File del docente usato come riferimento per copiare la griglia esatta (x, y, lat, lon)
file_prof_ref = '/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS_Temperature/Temp_2015_01_lomb.nc'

# Carichiamo la griglia del prof
ds_prof = xr.open_dataset(file_prof_ref, engine='netcdf4')

# Bounding box leggermente più ampie per coprire la griglia prof durante l'interpolazione
lombardia_bbox = [47.2, 8.2, 44.3, 12.0]  # North, West, South, East

years = ['2021', '2022', '2023', '2024', '2025']
months = [f"{m:02d}" for m in range(1, 13)]

for year in years:
    for month in months:
        output_filename = os.path.join(
            download_dir, f"Temp_{year}_{month}_lomb.nc"
        )
        temp_zip = os.path.join(download_dir, "temp_download.zip")
        extracted_nc = os.path.join(download_dir, "temp_extracted.nc")

        if os.path.exists(output_filename):
            print(f"File {output_filename} già presente, salto...")
            continue

        print(f"\n--- Download & Elaborazione Temperatura: {year}-{month} ---")

        try:
            # 1. Download dati ERA5-Land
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

            # 2. Estrazione dallo ZIP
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

            # 3. Apertura dataset
            ds = xr.open_dataset(extracted_nc, engine='netcdf4')

            time_var = 'valid_time' if 'valid_time' in ds.coords else 'time'
            main_var = 't2m' if 't2m' in ds.data_vars else list(ds.data_vars.keys())[0]

            # 4. Media giornaliera
            ds_daily = ds[[main_var]].resample({time_var: '1D'}).mean()
            if time_var != 'time':
                ds_daily = ds_daily.rename({time_var: 'time'})

            # 5. Interpolazione sulla griglia del professore (stessa lat/lon e dimensioni x/y)
            lat_src = 'latitude' if 'latitude' in ds_daily.coords else 'lat'
            lon_src = 'longitude' if 'longitude' in ds_daily.coords else 'lon'

            # Re-indicizzazione/Interpolazione 2D per matchare la griglia prof
            ds_aligned = ds_daily.interp(
                {lat_src: ds_prof.latitude, lon_src: ds_prof.longitude},
                method='linear',
            )

            # 6. Ricostruzione struttura esattamente come quella del professore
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

            # 7. Salvataggio finale
            ds_final.to_netcdf(output_filename)

            ds.close()
            ds_daily.close()
            ds_aligned.close()
            ds_final.close()

            if os.path.exists(extracted_nc):
                os.remove(extracted_nc)

            print(f"✅ Salvato ed allineato con successo: Temp_{year}_{month}_lomb.nc")

        except Exception as e:
            print(f"❌ Errore durante il mese {year}-{month}: {e}")
            for tmp in [temp_zip, extracted_nc]:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

ds_prof.close()