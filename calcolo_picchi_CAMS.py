'''
Calcoliamo i piacchi dei dati normalizzati e combinati CAMS
Calcolati su tutte le griglie a partire dal 90esimo percentile con un incremento di 1
'''
import os
import pandas as pd

# 1. Percorsi dei file
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti/dati_uniti_normalizzati.csv"
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi"

# Creiamo la cartella di output se non esiste
os.makedirs(output_dir, exist_ok=True)

output_path_peaks = os.path.join(output_dir, "Picchi_CAMS_tutti_percentili.csv")
output_path_totals = os.path.join(
    output_dir, "Totali_picchi_CAMS_per_percentile.csv"
)

# 2. Caricamento dati
print("Caricamento dataset CAMS...")
data = pd.read_csv(input_path)

# Pulizia di eventuali spazi nei nomi delle colonne
data.columns = data.columns.str.strip()

# Definizione dei nomi colonna esatti presenti nel CSV
NOME_CELLA = "LMB3A_IDcu"
COLONNA_TEMPO = "DATA"

required_columns = [
    NOME_CELLA,
    COLONNA_TEMPO,
    "sum_normalized",
    "temperatura",
    "ozono",
]

# Verifica di sicurezza
missing = [col for col in required_columns if col not in data.columns]
if missing:
    raise ValueError(f"Mancano ancora queste colonne nel file CSV: {missing}")

# 3. Calcolo dei picchi (Percentile fisso per cella, senza rolling window)
results_list = []
percentiles = list(range(90, 100))  # Dal 90° al 99° percentile

print("Calcolo dei picchi CAMS per griglia...")
groups = data.groupby(NOME_CELLA)

for p in percentiles:
    for grid_id, group in groups:
        # Soglia percentile fisso calcolato sull'intera serie della cella
        threshold = group["sum_normalized"].quantile(p / 100.0)

        # Filtro i giorni di picco
        peaks = group[group["sum_normalized"] > threshold].copy()

        if not peaks.empty:
            peaks["percentile"] = p
            # Rinominiamo la colonna LMB3A_IDcu in id_cella nell'output per uniformarla ad AREU
            peaks = peaks.rename(columns={NOME_CELLA: "id_cella"})

            # Manteniamo le colonne principali per le analisi successive
            colonne_output = [
                COLONNA_TEMPO,
                "id_cella",
                "percentile",
                "sum_normalized",
                "temperatura",
                "ozono",
            ]

            # Se presenti, aggiungiamo anche le coordinate geografiche
            for coord in ["latitude", "longitude"]:
                if coord in peaks.columns:
                    colonne_output.append(coord)

            results_list.append(peaks[colonne_output])

# 4. Creazione DataFrame unico e salvataggio dei file
peaks_df = pd.concat(
    results_list,
    ignore_index=True
)
peaks_df = peaks_df.sort_values(
    by=["percentile", "id_cella", COLONNA_TEMPO]
).reset_index(drop=True)
# Conteggio totale picchi divisi per percentile
totals_per_percentile = (
    peaks_df.groupby("percentile").size().reset_index(name="total_peaks")
)

# Salvataggio su disco
peaks_df.to_csv(output_path_peaks, index=False)
totals_per_percentile.to_csv(output_path_totals, index=False)

print("\n" + "=" * 50)
print("ELABORAZIONE CAMS COMPLETATA CON SUCCESSO!")
print(f"Totale picchi estratti: {len(peaks_df)}")
print("\nPicchi trovati per percentile:")
print(totals_per_percentile)
print(f"Dati picchi salvati in: {output_path_peaks}")
print(f"Totali per percentile in: {output_path_totals}")
print("=" * 50)