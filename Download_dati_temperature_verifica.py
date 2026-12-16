from pathlib import Path
import xarray as xr

# Percorso del tuo nuovo file generato vs percorso del file del docente per la temperatura
file_tuo = Path(
    '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Temperature/Temp_2021_01_lomb.nc'
)
file_prof = Path(
    '/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS_Temperature/Temp_2015_01_lomb.nc'
)


def confronta_file_nc(path_1, path_2):
    print("=== VERIFICA STRUTTURA FILE NETCDF TEMPERATURA ===\n")

    ds_tuo = xr.open_dataset(path_1)
    ds_prof = xr.open_dataset(path_2)

    # 1. Variabili
    vars_tue = set(ds_tuo.data_vars)
    vars_prof = set(ds_prof.data_vars)

    print("--- 1. VARIABILI ---")
    if vars_tue == vars_prof:
        print("✅ Le variabili coincidono esattamente:", list(vars_tue))
    else:
        print("⚠️ DIVERGENZA NELLE VARIABILI:")
        print(
            "   Presenti nel tuo file ma non in quello del prof:",
            vars_tue - vars_prof,
        )
        print("   Presenti nel prof ma non nel tuo:", vars_prof - vars_tue)

    # 2. Dimensioni
    dims_tue = dict(ds_tuo.sizes)
    dims_prof = dict(ds_prof.sizes)

    print("\n--- 2. DIMENSIONI ---")
    if dims_tue == dims_prof:
        print("✅ Le dimensioni coincidono perfettamente:", dims_tue)
    else:
        print("⚠️ DIVERGENZA NELLE DIMENSIONI:")
        print("   Tuo file:", dims_tue)
        print("   File Prof:", dims_prof)

    # 3. Coordinate
    coords_tue = set(ds_tuo.coords)
    coords_prof = set(ds_prof.coords)

    print("\n--- 3. COORDINATE ---")
    if coords_tue == coords_prof:
        print("✅ Le coordinate coincidono:", list(coords_tue))
    else:
        print("⚠️ DIVERGENZA NELLE COORDINATE:")
        print("   Tuo file:", coords_tue)
        print("   File Prof:", coords_prof)

    # 4. Lat/Lon Min e Max
    print("\n--- 4. CONFRONTO COORDINATE ESTESE ---")
    lat_name = 'lat' if 'lat' in ds_tuo.coords else 'latitude'
    lon_name = 'lon' if 'lon' in ds_tuo.coords else 'longitude'

    print(
        "Latitudini tue min/max:",
        float(ds_tuo[lat_name].min()),
        float(ds_tuo[lat_name].max()),
    )
    print(
        "Latitudini prof min/max:",
        float(ds_prof[lat_name].min()),
        float(ds_prof[lat_name].max()),
    )

    print(
        "Longitudini tue min/max:",
        float(ds_tuo[lon_name].min()),
        float(ds_tuo[lon_name].max()),
    )
    print(
        "Longitudini prof min/max:",
        float(ds_prof[lon_name].min()),
        float(ds_prof[lon_name].max()),
    )

    ds_tuo.close()
    ds_prof.close()


if __name__ == '__main__':
    confronta_file_nc(file_tuo, file_prof)