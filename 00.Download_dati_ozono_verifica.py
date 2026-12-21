# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# CONTROLLO DI COMPATIBILITÀ STRUTTURALE
# Confronta un file NetCDF (.nc) scaricato tramite API con un file di
# riferimento fornito dal docente per verificare compatibilità di variabili,
# dimensioni, coordinate e copertura spaziale (latitudine/longitudine).
#
# INPUT:
#   • daily_O3_2021_01.nc (file generato dal download)
#   • daily_O3_2015_01.nc (file di riferimento del docente)
#
# OUTPUT:
#   • Report diagnostico stampato su console (nessun file salvato su disco)
# ==============================================================================

from pathlib import Path
import xarray as xr

# --- PERCORSI DEI DUE FILE ---
# File prodotto dal download mensile di ozono
file_tuo = Path(
    '/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/Download Ozono/daily_O3_2021_01.nc'
)
# File di riferimento del docente per verificare che la struttura sia coerente
file_prof = Path(
    '/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/CAMS/daily_O3_2015_01.nc'
)

# Confronto struttura, dimensioni e coordinate spaziali di due dataset NetCDF
def confronta_file_nc(path_1, path_2):
    print("=== VERIFICA STRUTTURA FILE NETCDF ===\n")

    # Apro entrambi i file NetCDF con xarray per ispezionarne metadati, assi e coordinate
    ds_tuo = xr.open_dataset(path_1)
    ds_prof = xr.open_dataset(path_2)

    # Confronto le variabili dei dati (es. nome della variabile di concentrazione dell'ozono)
    vars_tue = set(ds_tuo.data_vars)
    vars_prof = set(ds_prof.data_vars)

    print("--- 1. VARIABILI ---")
    if vars_tue == vars_prof:
        print("✅ Le variabili coincidono esattamente:", list(vars_tue))
    else:
        print("⚠️ DIVERGENZA NELLE VARIABILI:")
        print("   Presenti nel tuo file ma non in quello del prof:", vars_tue - vars_prof)
        print("   Presenti nel prof ma non nel tuo:", vars_prof - vars_tue)

    # Confronto dimensioni del dataset (usa .sizes al posto di .dims per evitare FutureWarning)
    dims_tue = dict(ds_tuo.sizes)
    dims_prof = dict(ds_prof.sizes)

    print("\n--- 2. DIMENSIONI ---")
    if dims_tue == dims_prof:
        print("✅ Le dimensioni coincidono perfettamente:", dims_tue)
    else:
        print("⚠️ DIVERGENZA NELLE DIMENSIONI:")
        print("   Tuo file:", dims_tue)
        print("   File Prof:", dims_prof)

    # Confronto coordinate associate al dataset (es. lat, lon, time)
    coords_tue = set(ds_tuo.coords)
    coords_prof = set(ds_prof.coords)

    print("\n--- 3. COORDINATE ---")
    if coords_tue == coords_prof:
        print("✅ Le coordinate coincidono:", list(coords_tue))
    else:
        print("⚠️ DIVERGENZA NELLE COORDINATE:")
        print("   Tuo file:", coords_tue)
        print("   File Prof:", coords_prof)

    # Verifico che il dominio spaziale scaricato copra la stessa area/griglia del file di riferimento
    # Guardo nel dettaglio estremi e valori puntuali di latitudine e longitudine
    print("\n--- 4. CONFRONTO COORDINATE ESTESE ---")
    print("Latitudini tue min/max:", float(ds_tuo.lat.min()), float(ds_tuo.lat.max()))
    print("Latitudini prof min/max:", float(ds_prof.lat.min()), float(ds_prof.lat.max()))

    print("\nLongitudini tue min/max:", float(ds_tuo.lon.min()), float(ds_tuo.lon.max()))
    print("Longitudini prof min/max:", float(ds_prof.lon.min()), float(ds_prof.lon.max()))

    # Confronto l'insieme esatto dei valori di longitudine per individuare eventuali celle mancanti o extra
    set_lon_tue = set(ds_tuo.lon.values)
    set_lon_prof = set(ds_prof.lon.values)

    diff_prof = set_lon_prof - set_lon_tue
    diff_tuo = set_lon_tue - set_lon_prof

    if diff_prof:
        print("\n⚠️ Valori di longitudine presenti nel PROF ma NON nel TUO:", sorted(list(diff_prof)))
    if diff_tuo:
        print("\n⚠️ Valori di longitudine presenti nel TUO ma NON nel PROF:", sorted(list(diff_tuo)))

    # Chiudo esplicitamente i dataset per liberare i file aperti
    ds_tuo.close()
    ds_prof.close()

# Eseguo il confronto solo se lo script viene lanciato direttamente (e non importato come modulo)
if __name__ == "__main__":
    confronta_file_nc(file_tuo, file_prof)