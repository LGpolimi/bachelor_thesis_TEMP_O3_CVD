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

import os
import pandas as pd

# Percorsi file
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Risultati_Odds_Ratio_Scorporati.csv"
output_csv_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Sintesi_Casi_Chiave_Odds_Ratio_Scorporati.csv"

if os.path.exists(input_path):
    df = pd.read_csv(input_path)
    df_clean = df.dropna(
        subset=["OR_Combinato", "OR_Ozono", "OR_Temperatura"]
    ).copy()

    # 1. Caso Guida (P90 AREU, P96 CAMS, Lag 0)
    caso_guida = df_clean[
        (df_clean["percentile_AREU"] == 90)
        & (df_clean["percentile_CAMS"] == 96)
        & (df_clean["ritardo_giorni"] == 0)
    ].copy()
    caso_guida["Tipo_Caso"] = "Caso Guida (P90, P96, Lag 0)"

    # --- CASI MASSIMI ---
    # 2. OR Combinato MASSIMO
    idx_max_comb = df_clean["OR_Combinato"].idxmax()
    caso_max_comb = df_clean.loc[[idx_max_comb]].copy()
    caso_max_comb["Tipo_Caso"] = "OR Combinato MASSIMO"

    # 3. OR Ozono MASSIMO
    idx_max_o3 = df_clean["OR_Ozono"].idxmax()
    caso_max_o3 = df_clean.loc[[idx_max_o3]].copy()
    caso_max_o3["Tipo_Caso"] = "OR Ozono MASSIMO"

    # 4. OR Temperatura MASSIMO
    idx_max_temp = df_clean["OR_Temperatura"].idxmax()
    caso_max_temp = df_clean.loc[[idx_max_temp]].copy()
    caso_max_temp["Tipo_Caso"] = "OR Temperatura MASSIMO"

    # --- CASI MINIMI ---
    # 5. OR Combinato MINIMO
    idx_min_comb = df_clean["OR_Combinato"].idxmin()
    caso_min_comb = df_clean.loc[[idx_min_comb]].copy()
    caso_min_comb["Tipo_Caso"] = "OR Combinato MINIMO"

    # 6. OR Ozono MINIMO
    idx_min_o3 = df_clean["OR_Ozono"].idxmin()
    caso_min_o3 = df_clean.loc[[idx_min_o3]].copy()
    caso_min_o3["Tipo_Caso"] = "OR Ozono MINIMO"

    # 7. OR Temperatura MINIMO
    idx_min_temp = df_clean["OR_Temperatura"].idxmin()
    caso_min_temp = df_clean.loc[[idx_min_temp]].copy()
    caso_min_temp["Tipo_Caso"] = "OR Temperatura MINIMO"

    # Unione delle 7 righe
    sintesi_df = pd.concat(
        [
            caso_guida,
            caso_max_comb,
            caso_max_o3,
            caso_max_temp,
            caso_min_comb,
            caso_min_o3,
            caso_min_temp,
        ],
        ignore_index=True,
    )

    # Reordine colonne (Tipo_Caso come prima colonna)
    cols = ["Tipo_Caso"] + [c for c in sintesi_df.columns if c != "Tipo_Caso"]
    sintesi_df = sintesi_df[cols]

    # Stampa a schermo
    print("=" * 110)
    print("SINTESI CASI CHIAVE ODDS RATIO SCORPORATI (MASSIMI E MINIMI):")
    print("=" * 110)
    print(sintesi_df.to_string(index=False))
    print("=" * 110)

    # Salvataggio CSV formattato per Excel italiano (separatore ';' e decimali ',')
    sintesi_df.to_csv(output_csv_path, index=False, decimal=",", sep=";")
    print(
        f"\n[INFO] Sintesi salvata con successo in CSV:\n{output_csv_path}"
    )

else:
    print(f"File non trovato in: {input_path}")