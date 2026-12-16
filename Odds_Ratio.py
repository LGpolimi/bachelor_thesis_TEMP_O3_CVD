import math
import os
import numpy as np
import pandas as pd

# 1. Percorsi dei file
input_AREU = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
input_CAMS = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi/Picchi_CAMS_tutti_percentili.csv"
input_riepilogo = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/04. Picchi combinati/Riepilogo_totale_combinazioni_delay.csv"
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/05. Odds ratio"

os.makedirs(output_dir, exist_ok=True)

print("Caricamento dataset dei picchi e del riepilogo...")
df_riepilogo = pd.read_csv(input_riepilogo)
df_areu = pd.read_csv(input_AREU)
df_cams = pd.read_csv(input_CAMS)

# Stima del numero totale di osservazioni spazio-temporali (N)
# Numero celle uniche * numero giorni unici
n_celle = max(df_areu["id_cella"].nunique(), df_cams["id_cella"].nunique())
n_giorni = max(df_areu["DATA"].nunique(), df_cams["DATA"].nunique())
N_TOTALE = n_celle * n_giorni

print(
    f"Dimensione universo osservazioni (Celle x Giorni): ~{N_TOTALE} eventi"
)

# Conteggio picchi totali estratti per ciascun percentile
totali_areu = df_areu.groupby("percentile").size().to_dict()
totali_cams = df_cams.groupby("percentile").size().to_dict()

results_or = []

print("Calcolo degli Odds Ratio, IC 95% e P-value...")

for _, row in df_riepilogo.iterrows():
    p_areu = int(row["percentile_AREU"])
    p_cams = int(row["percentile_CAMS"])
    delay = int(row["ritardo_giorni"])
    A = int(row["numero_picchi_coincidenti"])  # Entrambi picco

    # Totale picchi nei rispettivi dataset per quel percentile
    tot_areu = totali_areu.get(p_areu, 0)
    tot_cams = totali_cams.get(p_cams, 0)

    # Calcolo delle componenti B, C, D
    C = max(0, tot_areu - A)  # Solo AREU picco
    B = max(0, tot_cams - A)  # Solo CAMS picco
    D = max(0, N_TOTALE - (A + B + C))  # Nessun picco

    # Calcolo Odds Ratio e Intervallo di Confidenza al 95%
    if B * C == 0 or A == 0:
        or_val = np.nan
        ci_lower = np.nan
        ci_upper = np.nan
    else:
        or_val = (A * D) / (B * C)
        # Errore Standard del log(OR)
        se_log_or = math.sqrt((1 / A) + (1 / B) + (1 / C) + (1 / D))
        log_or = math.log(or_val)

        ci_lower = math.exp(log_or - 1.96 * se_log_or)
        ci_upper = math.exp(log_or + 1.96 * se_log_or)

    results_or.append(
        {
            "percentile_AREU": p_areu,
            "percentile_CAMS": p_cams,
            "ritardo_giorni": delay,
            "A_coincidenze": A,
            "B_solo_CAMS": B,
            "C_solo_AREU": C,
            "D_nessun_picco": D,
            "Odds_Ratio": round(or_val, 4) if not np.isnan(or_val) else np.nan,
            "IC_95_inf": round(ci_lower, 4)
            if not np.isnan(ci_lower)
            else np.nan,
            "IC_95_sup": round(ci_upper, 4)
            if not np.isnan(ci_upper)
            else np.nan,
        }
    )

# 4. Salvataggio del file finale dei risultati
df_or_final = pd.DataFrame(results_or)
output_file = os.path.join(output_dir, "Risultati_Odds_Ratio_completi.csv")
df_or_final.to_csv(output_file, index=False)

print("\n" + "=" * 60)
print("CALCOLO ODDS RATIO COMPLETATO CON SUCCESSO!")
print(f"File di output salvato in: {output_file}")
print("=" * 60)

# Mostra un'anteprima dei primi 5 risultati
print("\nAnteprima primi 5 risultati Odds Ratio:")
print(
    df_or_final[
        [
            "percentile_AREU",
            "percentile_CAMS",
            "ritardo_giorni",
            "A_coincidenze",
            "Odds_Ratio",
            "IC_95_inf",
            "IC_95_sup",
        ]
    ].head()
)