# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 4: "Matcher"
# Vengono individuate le corrispondenze tra i picchi calcolati nella fase
# precedente, con l’obiettivo di identificare una possibile consequenzialità
# tra esposizione a condizioni ambientali estreme ed emergenze sanitarie.
#
# INPUT:
#   • Picchi_AREU_tutti_percentili.csv
#   • Picchi_CAMS_tutti_percentili.csv
# OUTPUT:
#   • Riepilogo_totale_combinazioni_delay.csv
#   • Combinazioni_AREU_CAMS_delay_0.csv
#   • Combinazioni_AREU_CAMS_delay_1.csv
#   • Combinazioni_AREU_CAMS_delay_2.csv
#   • Combinazioni_AREU_CAMS_delay_3.csv
#   • Combinazioni_AREU_CAMS_delay_4.csv
# ==============================================================================

'''
Incrocio i picchi ambientali CAMS con i picchi sanitari AREU a parità di
cella geografica e con un ritardo temporale (delay), per calcolare i picchi
combinati:
    - picchi AREU calcolati dal 75esimo al 90esimo con incremento 5 e dal 90esimo al 99esimo percentile con incremento di 1
    - picchi CAMS calcolati dal 90esimo al 99esimo percentile con incremento di 1
    - delay (lag): da 0 a 4 giorni (tra il picco ambientale e quello sanitario)
L'operazione si ripete per i picchi calcolati per ogni percentile.
Salvo un file per ogni giorno di delay, con tutte le informazioni necessarie.
'''

import os
from datetime import timedelta
import pandas as pd

# Percorsi di input e output
input_AREU = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
input_CAMS = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi/Picchi_CAMS_tutti_percentili.csv"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/04. Picchi combinati"

os.makedirs(output_path, exist_ok=True)

# Carico i due cataloghi di picchi per riutilizzarli su tutti i delay
print("Caricamento dataset dei picchi AREU e CAMS...")
areu_all = pd.read_csv(input_AREU)
cams_all = pd.read_csv(input_CAMS)

# Converto la colonna DATA in formato datetime per poter applicare traslazioni temporali
areu_all["DATA"] = pd.to_datetime(areu_all["DATA"])
cams_all["DATA"] = pd.to_datetime(cams_all["DATA"])

# Definisco la griglia di percentili e ritardi (in giorni) da incrociare
# AREU: 75, 80, 85, 90 + 91..99
percentili_areu = [75, 80, 85, 90] + list(range(91, 100))
# CAMS: 90..99
percentili_cams = list(range(90, 100))
delays = range(0, 5)  # Delay da 0 a 4 giorni

print("Avvio incroci combinati AREU-CAMS...")

# Calcolo le coincidenze separatamente per ciascun valore di delay e accumulo il riepilogo
summary_list = []

for delay in delays:
    print(f"\n--> Elaborazione per Ritardo (Delay) = {delay} giorni")
    combined_delay_list = []

    # Traslo all'indietro la data AREU di 'delay' giorni, per allinearla al giorno T del picco CAMS:
    # se CAMS ha un picco in T e AREU in T + delay, allora AREU_DATA - delay == CAMS_DATA
    areu_work = areu_all.copy()
    areu_work["DATA_CAMS_target"] = areu_work["DATA"] - timedelta(days=delay)

    for p_areu in percentili_areu:
        areu_sub = areu_work[areu_work["percentile"] == p_areu]

        for p_cams in percentili_cams:
            cams_sub = cams_all[cams_all["percentile"] == p_cams]

            # Mantengo solo le corrispondenze per cella geografica e data allineate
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

                # Seleziono e rinomino le colonne per chiarezza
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

                # Filtro solo le colonne presenti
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

            # Registriamo il riepilogo delle corrispondenze
            summary_list.append(
                {
                    "percentile_AREU": p_areu,
                    "percentile_CAMS": p_cams,
                    "ritardo_giorni": delay,
                    "numero_picchi_coincidenti": num_coincidenze,
                }
            )

    # Concateno e salvo tutti i dati per il delay corrente ed esporto il CSV dedicato
    if combined_delay_list:
        df_delay_final = pd.concat(combined_delay_list, ignore_index=True)
        delay_output_file = os.path.join(
            output_path, f"Combinazioni_AREU_CAMS_delay_{delay}.csv"
        )
        df_delay_final.to_csv(delay_output_file, index=False)
        print(
            f"   Salvato file combinazioni delay {delay}: {len(df_delay_final)} righe totali."
        )

# Salvo il riepilogo globale di tutti i delay e le combinazioni di percentili in un unico CSV
summary_df = pd.DataFrame(summary_list)
summary_output_file = os.path.join(
    output_path, "Riepilogo_totale_combinazioni_delay.csv"
)
summary_df.to_csv(summary_output_file, index=False)

print("\n" + "=" * 60)
print("ELABORAZIONE COMBINATA COMPLETATA!")
print(f"Riepilogo globale salvato in: {summary_output_file}")
print("=" * 60)