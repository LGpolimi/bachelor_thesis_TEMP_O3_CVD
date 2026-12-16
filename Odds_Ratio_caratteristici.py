import os
import pandas as pd

# Percorso del file risultati
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/05. Odds ratio/Risultati_Odds_Ratio_completi.csv"

if os.path.exists(input_path):
    df = pd.read_csv(input_path)

    # Rimuoviamo eventuali valori NaN per una scansione corretta
    df_clean = df.dropna(subset=["Odds_Ratio"]).copy()

    # 1. Caso Guida (P90 AREU, P96 CAMS, Lag 0)
    caso_guida = df_clean[
        (df_clean["percentile_AREU"] == 90)
        & (df_clean["percentile_CAMS"] == 96)
        & (df_clean["ritardo_giorni"] == 0)
    ]

    # 2. Combinazione con Odds Ratio MASSIMO
    idx_max = df_clean["Odds_Ratio"].idxmax()
    caso_max = df_clean.loc[[idx_max]]

    # 3. Combinazione con Odds Ratio MINIMO
    idx_min = df_clean["Odds_Ratio"].idxmin()
    caso_min = df_clean.loc[[idx_min]]

    print("=" * 75)
    print("1. CASO GUIDA SELEZIONATO (P90 AREU, P96 CAMS, Lag 0):")
    print("=" * 75)
    print(caso_guida.to_string(index=False))

    print("\n" + "=" * 75)
    print("2. COMBINAZIONE CON ODDS RATIO MASSIMO:")
    print("=" * 75)
    print(caso_max.to_string(index=False))

    print("\n" + "=" * 75)
    print("3. COMBINAZIONE CON ODDS RATIO MINIMO:")
    print("=" * 75)
    print(caso_min.to_string(index=False))
    print("=" * 75)

else:
    print(f"File non trovato in: {input_path}")