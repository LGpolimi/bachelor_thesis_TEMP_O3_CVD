# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 3: "Peaks Calculator"
# Identifica i giorni di picco nelle serie combinate ambientali per
# ciascuna cella della griglia, usando soglie fisse di percentile
# calcolate sull'intera serie della singola cella.
#
# INPUT:
#   • dati_ambientali_normalizzati.csv
#
# OUTPUT:
#   • Picchi_CAMS_tutti_percentili.csv (tutti i giorni di picco per percentile e cella)
#   • Totali_picchi_CAMS_per_percentile.csv (conteggio aggregato dei picchi per P)
# ==============================================================================

# Calcolo i piacchi dei dati normalizzati e combinati CAMS su tutte le celle
# della griglia, a partire dal 90° al 99° percentile, con un incremento di 1.

import os
import pandas as pd

# Percorsi del dataset ambientale normalizzato e della cartella di output
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti/dati_ambientali_normalizzati.csv"
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi"

# Creo la cartella di output se non esiste
os.makedirs(output_dir, exist_ok=True)

# Percorsi dei due file CSV generati: dettaglio dei picchi e riepilogo per percentile
output_path_peaks = os.path.join(output_dir, "Picchi_CAMS_tutti_percentili.csv")
output_path_totals = os.path.join(
    output_dir, "Totali_picchi_CAMS_per_percentile.csv"
)

# Carico i dati
print("Caricamento dataset CAMS...")
data = pd.read_csv(input_path)

# Eseguo un'azione di pulizia di eventuali spazi nei nomi delle colonne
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

# Verifica di sicurezza: interrompo l'esecuzione se mancano colonne indispensabili
missing = [col for col in required_columns if col not in data.columns]
if missing:
    raise ValueError(f"Mancano ancora queste colonne nel file CSV: {missing}")

# Calcolo dei picchi, con percentile fisso per cella
results_list = []
percentiles = list(range(90, 100))  # Dal 90° al 99° percentile

print("Calcolo dei picchi CAMS per griglia...")
groups = data.groupby(NOME_CELLA)

for p in percentiles:
    for grid_id, group in groups:
        # Calcolo la soglia fissa del percentile p sull'intera serie temporale della cella
        threshold = group["sum_normalized"].quantile(p / 100.0)

        # Filtro i giorni di picco, selezionando i giorni in cui l'indice combinato
        # supera strettamente la soglia
        peaks = group[group["sum_normalized"] > threshold].copy()

        if not peaks.empty:
            peaks["percentile"] = p
            # Rinomino la colonna LMB3A_IDcu in id_cella nell'output per uniformarla ad AREU
            peaks = peaks.rename(columns={NOME_CELLA: "id_cella"})

            # Mantengo le colonne principali per le analisi successive
            colonne_output = [
                COLONNA_TEMPO,
                "id_cella",
                "percentile",
                "sum_normalized",
                "temperatura",
                "ozono",
            ]

            # Se presenti, aggiungo anche le coordinate geografiche
            for coord in ["latitude", "longitude"]:
                if coord in peaks.columns:
                    colonne_output.append(coord)

            results_list.append(peaks[colonne_output])

# Creo DataFrame unico e salvo i file
peaks_df = pd.concat(
    results_list,
    ignore_index=True
)
peaks_df = peaks_df.sort_values(
    by=["percentile", "id_cella", COLONNA_TEMPO]
).reset_index(drop=True)
# Calcolo il numero totale di giorni di picco rilevati per ciascun percentile
totals_per_percentile = (
    peaks_df.groupby("percentile").size().reset_index(name="total_peaks")
)

# Salvo entrambi i file csv in output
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