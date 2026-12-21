# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 6: "Odds Ratio"
# Viene valutato se il fattore di esposizione ambientale abbia un impatto
# in termini di aumento del rischio di output patologico.
#
# Convenzione tabella 2x2 (caso di studio):
#   • a = esposizione sì, evento sì (coincidenze CAMS in T -> AREU in T + delay)
#   • b = esposizione sì, evento no (picco CAMS senza picco AREU a T + delay)
#   • c = esposizione no, evento sì (picco AREU senza precedente picco CAMS)
#   • d = esposizione no, evento no (nessun picco)
#
# INPUT:
#   • Picchi_AREU_tutti_percentili.csv
#   • Picchi_CAMS_tutti_percentili.csv
#   • Riepilogo_totale_combinazioni_delay.csv
#   • dati_ambientali_normalizzati.csv
#   • dati_AREU_adattati_griglia.csv
# OUTPUT:
#   • Risultati_Odds_Ratio_completi.csv
# ==============================================================================

import math
import os
from pathlib import Path
import numpy as np
import pandas as pd

# ============================================================
# 1. PERCORSI
# ============================================================

input_AREU = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
input_CAMS = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. CAMS picchi/Picchi_CAMS_tutti_percentili.csv"
input_riepilogo = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/04. Picchi combinati/Riepilogo_totale_combinazioni_delay.csv"
input_AREU_full = Path(
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.AREU adattati alla grigllia/dati_AREU_adattati_griglia.csv"
)
input_CAMS_full = Path(
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti/dati_ambientali_normalizzati.csv"
)
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/05. Odds ratio"
os.makedirs(output_dir, exist_ok=True)

# ============================================================
# 2. CARICAMENTO DATASET
# ============================================================

print("Caricamento dei dataset...")

df_riepilogo = pd.read_csv(input_riepilogo)

df_areu = pd.read_csv(
    input_AREU,
    dtype={"id_cella": "string"}
)

df_cams = pd.read_csv(
    input_CAMS,
    dtype={"id_cella": "string"}
)

cams_full = pd.read_csv(
    input_CAMS_full,
    usecols=["LMB3A_IDcu", "DATA"],
    dtype={"LMB3A_IDcu": "string"}
).rename(columns={"LMB3A_IDcu": "id_cella"})

areu_full = pd.read_csv(
    input_AREU_full,
    usecols=["id_cella", "DATA"],
    dtype={"id_cella": "string"}
)

# ============================================================
# 3. NORMALIZZAZIONE DEI DATI
# ============================================================

def prepara_dataset(df, contiene_percentile=False):

    df = df.copy()

    df["id_cella"] = df["id_cella"].astype("string").str.strip()

    df["DATA"] = pd.to_datetime(
        df["DATA"], errors="coerce"
    ).dt.normalize()

    if contiene_percentile:
        df["percentile"] = pd.to_numeric(
            df["percentile"], errors="coerce"
        )

        df = df.dropna(
            subset=["id_cella", "DATA", "percentile"]
        )

        df["percentile"] = df["percentile"].astype(int)

    else:
        df = df.dropna(subset=["id_cella", "DATA"])

    return df.drop_duplicates()


df_areu = prepara_dataset(df_areu, True)
df_cams = prepara_dataset(df_cams, True)

cams_full = prepara_dataset(cams_full)
areu_full = prepara_dataset(areu_full)

# ============================================================
# 4. CREAZIONE DEGLI UNIVERSI DI OSSERVAZIONE
# ============================================================

# Coppie disponibili nei dataset completi

coppie_cams = set(
    zip(cams_full["id_cella"], cams_full["DATA"])
)

coppie_areu = set(
    zip(areu_full["id_cella"], areu_full["DATA"])
)

# ============================================================
# 5. CALCOLO DEGLI ODDS RATIO
# ============================================================

results_or = []

print("Calcolo degli Odds Ratio e degli IC 95%...")

for _, row in df_riepilogo.iterrows():

    p_areu = int(row["percentile_AREU"])
    p_cams = int(row["percentile_CAMS"])
    delay = int(row["ritardo_giorni"])

    # --------------------------------------------------------
    # 5.1. Universo delle osservazioni per il delay
    # --------------------------------------------------------

    # Riporto le date AREU al giorno T di riferimento.
    # In questo modo T corrisponde a CAMS e T+delay ad AREU.

    coppie_areu_shifted = {
        (id_cella, data - pd.Timedelta(days=delay))
        for id_cella, data in coppie_areu
    }

    # Solo coppie cella-giorno osservabili in entrambi i dataset

    universo = coppie_cams & coppie_areu_shifted

    N_TOTALE = len(universo)

    # --------------------------------------------------------
    # 5.2. Identificazione dei picchi CAMS al giorno T
    # --------------------------------------------------------

    picchi_cams = df_cams[
        df_cams["percentile"] == p_cams
    ]

    set_picchi_cams = set(
        zip(picchi_cams["id_cella"], picchi_cams["DATA"])
    )

    # --------------------------------------------------------
    # 5.3. Identificazione dei picchi AREU al giorno T+delay
    # --------------------------------------------------------

    picchi_areu = df_areu[
        df_areu["percentile"] == p_areu
    ]

    # Riporto anche i picchi AREU al giorno T di riferimento

    set_picchi_areu_shifted = {
        (id_cella, data - pd.Timedelta(days=delay))
        for id_cella, data in zip(
            picchi_areu["id_cella"],
            picchi_areu["DATA"]
        )
    }

    # --------------------------------------------------------
    # 5.4. Costruzione della tabella 2x2
    # --------------------------------------------------------

    esposizione = universo & set_picchi_cams

    evento = universo & set_picchi_areu_shifted

    # A = CAMS picco e AREU picco
    A = len(esposizione & evento)

    # B = CAMS picco e AREU senza picco
    B = len(esposizione - evento)

    # C = CAMS senza picco e AREU picco
    C = len(evento - esposizione)

    # D = CAMS senza picco e AREU senza picco
    D = len(universo - esposizione - evento)

    # --------------------------------------------------------
    # 5.5. Controllo della coerenza dei conteggi
    # --------------------------------------------------------

    assert A + B + C + D == N_TOTALE, (
        "Errore: la somma delle celle 2x2 non coincide con N."
    )

    # --------------------------------------------------------
    # 5.6. Odds Ratio
    # --------------------------------------------------------

    if B * C > 0:

        or_val = (A * D) / (B * C)

    else:

        or_val = np.nan

    # --------------------------------------------------------
    # 5.7. Intervallo di confidenza al 95%
    # --------------------------------------------------------

    if A > 0 and B > 0 and C > 0 and D > 0:

        se_log_or = math.sqrt(
            (1 / A) + (1 / B) + (1 / C) + (1 / D)
        )

        log_or = math.log(or_val)

        ci_lower = math.exp(
            log_or - 1.96 * se_log_or
        )

        ci_upper = math.exp(
            log_or + 1.96 * se_log_or
        )

    else:

        ci_lower = np.nan
        ci_upper = np.nan

    # --------------------------------------------------------
    # 5.8. Confronto con il riepilogo originale
    # --------------------------------------------------------

    A_riepilogo = int(row["numero_picchi_coincidenti"])

    # --------------------------------------------------------
    # 5.9. Salvataggio dei risultati
    # --------------------------------------------------------

    results_or.append({

        "percentile_AREU": p_areu,
        "percentile_CAMS": p_cams,
        "ritardo_giorni": delay,

        "N_TOTALE": N_TOTALE,

        "A_coincidenze": A,
        "B_solo_CAMS": B,
        "C_solo_AREU": C,
        "D_nessun_picco": D,

        "A_riepilogo_originale": A_riepilogo,
        "differenza_A": A - A_riepilogo,

        "Odds_Ratio": (
            round(or_val, 4)
            if not np.isnan(or_val)
            else np.nan
        ),

        "IC_95_inf": (
            round(ci_lower, 4)
            if not np.isnan(ci_lower)
            else np.nan
        ),

        "IC_95_sup": (
            round(ci_upper, 4)
            if not np.isnan(ci_upper)
            else np.nan
        )

    })

# ============================================================
# 6. ESPORTAZIONE DEI RISULTATI
# ============================================================

df_or_final = pd.DataFrame(results_or)

output_file = os.path.join(
    output_dir,
    "Risultati_Odds_Ratio_completi.csv"
)

df_or_final.to_csv(output_file, index=False)

print("\n" + "=" * 65)
print("CALCOLO ODDS RATIO COMPLETATO!")
print("=" * 65)

print(f"File salvato in: {output_file}")

print("\nAnteprima risultati:")

print(
    df_or_final[
        [
            "percentile_AREU",
            "percentile_CAMS",
            "ritardo_giorni",
            "N_TOTALE",
            "A_coincidenze",
            "B_solo_CAMS",
            "C_solo_AREU",
            "D_nessun_picco",
            "Odds_Ratio",
            "IC_95_inf",
            "IC_95_sup"
        ]
    ].head()
)

# ============================================================
# 7. CONTROLLO DELLE DIFFERENZE CON IL RIEPILOGO
# ============================================================

print("\nControllo coincidenze rispetto al riepilogo originale:")

print(
    df_or_final[
        [
            "percentile_AREU",
            "percentile_CAMS",
            "ritardo_giorni",
            "A_coincidenze",
            "A_riepilogo_originale",
            "differenza_A"
        ]
    ].head(10)
)

print("\nElaborazione terminata.")
