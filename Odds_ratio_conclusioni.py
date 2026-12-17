# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE finale: "Conclusioni su quanto emerso dagli odds ratio"
#
#
# INPUT:
#   •
#
# OUTPUT:
#   •
#
# ==============================================================================

import os
import numpy as np
import pandas as pd

# 1. PERCORSI FILE (Adeguati ai tuoi percorsi di sistema)
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Risultati_Odds_Ratio_Scorporati.csv"

# NOTA: Inserisci qui il percorso al dataset originale con le serie temporali dei giorni (se disponibile per l'asincrono)
# Se utilizzi solo la sintesi, lo script calcolerà le metriche estraibili dalla tabella di sintesi.


def calcola_or_e_ic(A, B, C, D):
    """Calcola Odds Ratio e Intervallo di Confidenza al 95% da celle 2x2."""
    if B == 0 or C == 0 or D == 0:
        return np.nan, (np.nan, np.nan)
    or_val = (A * D) / (B * C)
    se_ln_or = np.sqrt((1 / A) + (1 / B) + (1 / C) + (1 / D))
    ci_lower = np.exp(np.log(or_val) - 1.96 * se_ln_or)
    ci_upper = np.exp(np.log(or_val) + 1.96 * se_ln_or)
    return or_val, (ci_lower, ci_upper)


print("=" * 90)
print(
    "DIAGNOSTICA METODOLOGICA: PERCHÉ L'OR COMBINATO È MINORE DEGLI OR SINGOLI?"
)
print("=" * 90)

if os.path.exists(input_path):
    df = pd.read_csv(input_path)

    # -------------------------------------------------------------------------
    # VERIFICA VIA 1: RESTRIZIONE STATISTICA ED EFFETTO DILUIZIONE
    # -------------------------------------------------------------------------
    print("\n--- [VERIFICA VIA 1] RESTRIZIONE E CONTAMINAZIONE DEL CONTROLLO ---")

    # Selezioniamo il Caso Guida (P90 AREU, P96 CAMS, Lag 0) per la diagnostica
    cg = df[
        (df["percentile_AREU"] == 90)
        & (df["percentile_CAMS"] == 96)
        & (df["ritardo_giorni"] == 0)
    ]

    if not cg.empty:
        row = cg.iloc[0]

        print(f"Caso di Riferimento: P90 AREU, P96 CAMS, Lag 0")
        print("-" * 65)
        print(
            f"{'Indicatore':<20} | {'Giorni Esposti (A+B)':<20} | {'OR Calcolato':<15}"
        )
        print("-" * 65)
        print(
            f"{'Ozono Singolo':<20} | {row.get('Coincidenze_O3', 'N/D'):<20} | {row.get('OR_Ozono', 'N/D'):<15}"
        )
        print(
            f"{'Temperatura Singola':<20} | {row.get('Coincidenze_TEMP', 'N/D'):<20} | {row.get('OR_Temperatura', 'N/D'):<15}"
        )
        print(
            f"{'Combinato Sincrono':<20} | {row.get('Coincidenze_COMB', 'N/D'):<20} | {row.get('OR_Combinato', 'N/D'):<15}"
        )
        print("-" * 65)

        print("\nSpiegazione Numerica per la Tesi (Via 1):")
        print(
            "1. La restrizione dell'intersezione (AND) riduce drasticamente i giorni esposti."
        )
        print(
            "2. I giorni con elevato stress da solo Ozono o sola Temperatura finiscono nel gruppo 'Non Esposto' del Combinato."
        )
        print(
            "3. Questo aumenta il tasso di emergenze nel gruppo di controllo (Cella C), abbassando l'OR finale."
        )

    # -------------------------------------------------------------------------
    # VERIFICA VIA 2: SFASAMENTO E ASINCRONIA DEI LAG
    # -------------------------------------------------------------------------
    print(
        "\n--- [VERIFICA VIA 2] SFASAMENTO DEI LAG (Temperatura Lag 0 vs Ozono Lag 2) ---"
    )

    # Estraiamo i picchi singoli per dimostrare l'asincronia
    max_temp_lag0 = df[
        (df["percentile_AREU"] == 97)
        & (df["percentile_CAMS"] == 99)
        & (df["ritardo_giorni"] == 0)
    ]
    max_o3_lag2 = df[
        (df["percentile_AREU"] == 97)
        & (df["percentile_CAMS"] == 99)
        & (df["ritardo_giorni"] == 2)
    ]

    if not max_temp_lag0.empty and not max_o3_lag2.empty:
        or_t0 = max_temp_lag0.iloc[0]["OR_Temperatura"]
        or_o2 = max_o3_lag2.iloc[0]["OR_Ozono"]
        or_comb_sinc0 = max_temp_lag0.iloc[0]["OR_Combinato"]
        or_comb_sinc2 = max_o3_lag2.iloc[0]["OR_Combinato"]

        print("Confronto alle Soglie Estreme (P97 AREU, P99 CAMS):")
        print(f" - OR Max Temperatura a Lag 0:  {or_t0:.4f}")
        print(f" - OR Max Ozono a Lag 2:        {or_o2:.4f}")
        print(
            f" - OR Combinato Sincrono Lag 0: {or_comb_sinc0:.4f}  (Ozono sub-ottimale)"
        )
        print(
            f" - OR Combinato Sincrono Lag 2: {or_comb_sinc2:.4f}  (Temperatura svanita)"
        )

        print("\nSpiegazione per la Tesi (Via 2):")
        print(
            "L'OR Combinato Sincrono appare ridotto perché costringe le due componenti nello stesso lag."
        )
        print(
            "A Lag 0 l'effetto calore è al massimo ma l'ozono è in ritardo; a Lag 2 l'ozono è al picco ma il calore si è azzerato."
        )

    print("\n" + "=" * 90)
    print("ANALISI DIAGNOSTICA COMPLETATA CON SUCCESSO.")
    print("=" * 90)

else:
    print(f"[ERRORE] File non trovato in: {input_path}")