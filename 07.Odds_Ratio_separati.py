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

import math
import os
from datetime import timedelta
import numpy as np
import pandas as pd

# ==============================================================================
# 1. PERCORSI DEI FILE DI INPUT E OUTPUT
# ==============================================================================
input_AREU = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
input_CAMS_uniti = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti/dati_uniti_normalizzati.csv"
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati"

os.makedirs(output_dir, exist_ok=True)

print("1. Caricamento dati AREU e CAMS uniti...")
df_areu = pd.read_csv(input_AREU)
df_cams = pd.read_csv(input_CAMS_uniti)

# Conversione date
df_areu["DATA"] = pd.to_datetime(df_areu["DATA"])
df_cams["DATA"] = pd.to_datetime(df_cams["DATA"])
df_cams.columns = df_cams.columns.str.strip()

NOME_CELLA = "LMB3A_IDcu"
COLONNA_TEMPO = "DATA"

# ==============================================================================
# 2. CALCOLO DEI PICCHI CAMS (COMBINATO, OZONO SEPARATO, TEMPERATURA SEPARATA)
# ==============================================================================
print("2. Estrazione picchi CAMS (Combinato, Ozono e Temperatura)...")

percentili_cams = list(range(90, 100))
groups = df_cams.groupby(NOME_CELLA)

picchi_cams_combinato = []
picchi_cams_ozono = []
picchi_cams_temp = []

for p in percentili_cams:
    q_frac = p / 100.0
    for grid_id, group in groups:
        # Soglie per la singola cella
        th_sum = group["sum_normalized"].quantile(q_frac)
        th_ozono = group["ozono"].quantile(q_frac)
        th_temp = group["temperatura"].quantile(q_frac)

        # Estrazione righe di picco
        p_sum = group[group["sum_normalized"] > th_sum][
            [COLONNA_TEMPO, NOME_CELLA]
        ].copy()
        p_ozono = group[group["ozono"] > th_ozono][
            [COLONNA_TEMPO, NOME_CELLA]
        ].copy()
        p_temp = group[group["temperatura"] > th_temp][
            [COLONNA_TEMPO, NOME_CELLA]
        ].copy()

        p_sum["percentile"] = p
        p_ozono["percentile"] = p
        p_temp["percentile"] = p

        p_sum = p_sum.rename(columns={NOME_CELLA: "id_cella"})
        p_ozono = p_ozono.rename(columns={NOME_CELLA: "id_cella"})
        p_temp = p_temp.rename(columns={NOME_CELLA: "id_cella"})

        picchi_cams_combinato.append(p_sum)
        picchi_cams_ozono.append(p_ozono)
        picchi_cams_temp.append(p_temp)

df_picchi_comb = pd.concat(picchi_cams_combinato, ignore_index=True)
df_picchi_ozono = pd.concat(picchi_cams_ozono, ignore_index=True)
df_picchi_temp = pd.concat(picchi_cams_temp, ignore_index=True)

# ==============================================================================
# 3. FUNZIONE AUXILIAR PER IL CALCOLO DELL'ODDS RATIO
# ==============================================================================
def calcola_stats_or(df_cams_picchi, df_areu_picchi, p_areu, p_cams, delay, N_tot):
    """Calcola la tabella 2x2, Odds Ratio e Intervallo di Confidenza 95%."""
    # Filtra per percentile
    areu_sub = df_areu_picchi[df_areu_picchi["percentile"] == p_areu].copy()
    cams_sub = df_cams_picchi[df_cams_picchi["percentile"] == p_cams].copy()

    # Traslazione temporale per il Lag
    areu_sub["DATA_target"] = areu_sub["DATA"] - timedelta(days=delay)

    # Coincidenze (A)
    merged = pd.merge(
        cams_sub,
        areu_sub,
        left_on=["DATA", "id_cella"],
        right_on=["DATA_target", "id_cella"],
        how="inner",
    )
    A = len(merged)

    tot_areu = len(areu_sub)
    tot_cams = len(cams_sub)

    C = max(0, tot_areu - A)
    B = max(0, tot_cams - A)
    D = max(0, N_tot - (A + B + C))

    if B * C == 0 or A == 0:
        return A, np.nan, np.nan, np.nan

    or_val = (A * D) / (B * C)
    se_log_or = math.sqrt((1 / A) + (1 / B) + (1 / C) + (1 / D))
    log_or = math.log(or_val)

    ci_lower = math.exp(log_or - 1.96 * se_log_or)
    ci_upper = math.exp(log_or + 1.96 * se_log_or)

    return A, round(or_val, 4), round(ci_lower, 4), round(ci_upper, 4)

# ==============================================================================
# 4. INCROCIO COMPLETO E COMPARAZIONE ODDS RATIO
# ==============================================================================
print("3. Calcolo comparativo degli Odds Ratio per ogni Lag e Percentile...")

n_celle = max(df_areu["id_cella"].nunique(), df_cams[NOME_CELLA].nunique())
n_giorni = max(df_areu["DATA"].nunique(), df_cams["DATA"].nunique())
N_TOTALE = n_celle * n_giorni

percentili_areu = [75, 80, 85, 90] + list(range(91, 100))
delays = range(0, 5)

risultati_comparati = []

for delay in delays:
    for p_areu in percentili_areu:
        for p_cams in percentili_cams:

            # 1. OR Combinato
            A_comb, or_comb, inf_comb, sup_comb = calcola_stats_or(
                df_picchi_comb, df_areu, p_areu, p_cams, delay, N_TOTALE
            )
            # 2. OR Ozono
            A_ozono, or_ozono, inf_ozono, sup_ozono = calcola_stats_or(
                df_picchi_ozono, df_areu, p_areu, p_cams, delay, N_TOTALE
            )
            # 3. OR Temperatura
            A_temp, or_temp, inf_temp, sup_temp = calcola_stats_or(
                df_picchi_temp, df_areu, p_areu, p_cams, delay, N_TOTALE
            )

            # Determinazione del fattore dominante
            dominante = "N.D."
            if not np.isnan(or_ozono) and not np.isnan(or_temp):
                if or_ozono > or_temp:
                    dominante = "Ozono"
                elif or_temp > or_ozono:
                    dominante = "Temperatura"
                else:
                    dominante = "Equivalenti"

            risultati_comparati.append(
                {
                    "percentile_AREU": p_areu,
                    "percentile_CAMS": p_cams,
                    "ritardo_giorni": delay,
                    # --- COMBINATO ---
                    "Coincidenze_COMB": A_comb,
                    "OR_Combinato": or_comb,
                    "IC95_COMB": f"[{inf_comb} - {sup_comb}]" if not np.isnan(or_comb) else "N.D.",
                    # --- OZONO ---
                    "Coincidenze_O3": A_ozono,
                    "OR_Ozono": or_ozono,
                    "IC95_O3": f"[{inf_ozono} - {sup_ozono}]" if not np.isnan(or_ozono) else "N.D.",
                    # --- TEMPERATURA ---
                    "Coincidenze_TEMP": A_temp,
                    "OR_Temperatura": or_temp,
                    "IC95_TEMP": f"[{inf_temp} - {sup_temp}]" if not np.isnan(or_temp) else "N.D.",
                    # --- IMPATTO PREVALENTE ---
                    "Componente_Prevalente": dominante,
                }
            )

# ==============================================================================
# 5. SALVATAGGIO DEI RISULTATI
# ==============================================================================
df_finale = pd.DataFrame(risultati_comparati)
output_file = os.path.join(output_dir, "Risultati_Odds_Ratio_Scorporati.csv")
df_finale.to_csv(output_file, index=False)

print("\n" + "=" * 80)
print("ELABORAZIONE SCORPORATA COMPLETATA CON SUCCESSO!")
print(f"File salvato in: {output_file}")
print("=" * 80)

# Anteprima del Caso Guida (P90 AREU, P96 CAMS, Lag 0)
caso_guida = df_finale[
    (df_finale["percentile_AREU"] == 90)
    & (df_finale["percentile_CAMS"] == 96)
    & (df_finale["ritardo_giorni"] == 0)
]

print("\nANTEPRIMA CASO GUIDA (P90 AREU, P96 CAMS, Lag 0):")
print(caso_guida.to_string(index=False))