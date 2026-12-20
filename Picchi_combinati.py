# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 3: "Peaks Calculator"
# Identifica i giorni di picco nelle serie giornaliere di emergenze AREU per
# ciascuna cella della griglia, confrontando i casi con un percentile mobile
# centrato su una finestra di 30 giorni.
#
# INPUT:
#   • dati_AREU_adattati_griglia.csv
#
# OUTPUT:
#   • AREU_completo_<p>percentile.csv
#   • Picchi_AREU_tutti_percentili.csv (tutti i giorni di picco su tutti i P)
#   • Grafico_cella_<id_cella>_P<p>.png (serie temporale, soglia e picchi)
# ==============================================================================

'''
iniziamo a calcolare i picchi combinati
    - picchi AREU calcolati dal 75esimo al 90esimo con incremento 5 e dal 90esimo al 99esimo percentile con incremento di 1
    - picchi CAMS calcolati dal 90esimo al 99esimo percentile con incremento di 1

si tiene conto di un delay che va da 0 a 4 giorni
ripetiamo l'operazione per i picchi calcolati per ogni percentile

salvo un file per ogni giorno di delay, con tutte le informazioni necessarie
'''

import os
from datetime import timedelta
import pandas as pd

# 1. Percorsi di input e output
input_AREU = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
input_CAMS = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi/Picchi_CAMS_tutti_percentili.csv"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/04. Picchi combinati"

os.makedirs(output_path, exist_ok=True)

# 2. Caricamento unico dei dataset
print("Caricamento dataset dei picchi AREU e CAMS...")
areu_all = pd.read_csv(input_AREU)
cams_all = pd.read_csv(input_CAMS)

# Convertiamo i campi data in formato datetime
areu_all["DATA"] = pd.to_datetime(areu_all["DATA"])
cams_all["DATA"] = pd.to_datetime(cams_all["DATA"])

# 3. Definizione della griglia di percentili
# AREU: 75, 80, 85, 90 + 91..99
percentili_areu = [75, 80, 85, 90] + list(range(91, 100))
# CAMS: 90..99
percentili_cams = list(range(90, 100))
delays = range(0, 5)  # Delay da 0 a 4 giorni

print("Avvio incroci combinati AREU-CAMS...")

# 4. Elaborazione distinta per ogni delay
summary_list = []

for delay in delays:
    print(f"\n--> Elaborazione per Ritardo (Delay) = {delay} giorni")
    combined_delay_list = []

    # Creiamo una copia con la data traslata per il lag/delay temporale
    # Se delay = 2, cerchiamo picco CAMS al giorno T e picco AREU al giorno T + 2 (quindi AREU_DATA - 2 == CAMS_DATA)
    areu_work = areu_all.copy()
    areu_work["DATA_CAMS_target"] = areu_work["DATA"] - timedelta(days=delay)

    for p_areu in percentili_areu:
        areu_sub = areu_work[areu_work["percentile"] == p_areu]

        for p_cams in percentili_cams:
            cams_sub = cams_all[cams_all["percentile"] == p_cams]

            # Merge spazio-temporale per id_cella e data traslata
            merged = pd.merge(
                cams_sub,
                areu_sub,
                left_on=["DATA", "id_cella"],
                right_on=["DATA_CAMS_target", "id_cella"],
                how="inner",
                suffixes=("_CAMS", "_AREU"),
            )

            if not merged.empty:
                merged["percentile_AREU"] = p_areu
                merged["percentile_CAMS"] = p_cams
                merged["ritardo_giorni"] = delay

                # Selezioniamo e rinominiamo le colonne per chiarezza
                cols_to_keep = {
                    "DATA_CAMS": "data_CAMS",
                    "DATA_AREU": "data_AREU",
                    "id_cella": "zona_geografica",
                    "percentile_AREU": "percentile_AREU",
                    "percentile_CAMS": "percentile_CAMS",
                    "ritardo_giorni": "ritardo_giorni",
                    "ozono": "dato_ozono",
                    "temperatura": "dato_temperatura",
                    "casi": "numero_casi",
                }

                # Filtriamo solo le colonne presenti
                available_cols = [
                    c for c in cols_to_keep.keys() if c in merged.columns
                ]
                merged_clean = merged[available_cols].rename(
                    columns=cols_to_keep
                )

                combined_delay_list.append(merged_clean)
                num_coincidenze = len(merged_clean)
            else:
                num_coincidenze = 0

            # Registriamo il riepilogo
            summary_list.append(
                {
                    "percentile_AREU": p_areu,
                    "percentile_CAMS": p_cams,
                    "ritardo_giorni": delay,
                    "numero_picchi_coincidenti": num_coincidenze,
                }
            )

    # Concateniamo e salviamo tutti i dati per il delay corrente
    if combined_delay_list:
        df_delay_final = pd.concat(combined_delay_list, ignore_index=True)
        delay_output_file = os.path.join(
            output_path, f"Combinazioni_AREU_CAMS_delay_{delay}.csv"
        )
        df_delay_final.to_csv(delay_output_file, index=False)
        print(
            f"   Salvato file combinazioni delay {delay}: {len(df_delay_final)} righe totali."
        )

# 5. Salvataggio del file di riepilogo generale di tutti i delay e percentili
summary_df = pd.DataFrame(summary_list)
summary_output_file = os.path.join(
    output_path, "Riepilogo_totale_combinazioni_delay.csv"
)
summary_df.to_csv(summary_output_file, index=False)

print("\n" + "=" * 60)
print("ELABORAZIONE COMBINATA COMPLETATA!")
print(f"Riepilogo globale salvato in: {summary_output_file}")
print("=" * 60)