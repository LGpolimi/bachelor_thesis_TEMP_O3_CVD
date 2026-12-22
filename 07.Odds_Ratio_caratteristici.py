# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 6.5: "Odds Ratio caratteristici"
# Estrae, stampa a schermo ed esporta tre casi rappresentativi dal dataset
# completo degli Odds Ratio: un caso guida (P90 AREU, P96 CAMS, ritardo 0),
# il valore massimo e il valore minimo di Odds Ratio.
#
# INPUT:
#   • Risultati_Odds_Ratio_completi.csv
# OUTPUT:
#   • Odds_Ratio_caratteristici.csv
# ==============================================================================

import os
import pandas as pd

# Percorso del file in input
input_path ="/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/05. Odds ratio/Risultati_Odds_Ratio_completi.csv"

# Cartella di destinazione scelta per l'esportazione (modifica questo percorso se serve)
output_dir = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/05. Odds ratio"
output_filename = "Odds_Ratio_caratteristici.csv"

colonne_output = [
    "Tipo_Caso",
    "percentile_AREU",
    "percentile_CAMS",
    "delay",
    "A",
    "B",
    "C",
    "D",
    "Odds Ratio",
    "IC_95_inf",
    "IC_95_sup",
]

def formatta_riga_caso(riga: pd.Series, tipo_caso: str) -> dict:
    # Rimappo una riga del CSV completo sulle 11 colonne richieste per la sintesi
    return {
        "Tipo_Caso": tipo_caso,
        "percentile_AREU": riga["percentile_AREU"],
        "percentile_CAMS": riga["percentile_CAMS"],
        "delay": riga["delay"],
        "A": riga["A_coincidenze"],
        "B": riga["B_solo_CAMS"],
        "C": riga["C_solo_AREU"],
        "D": riga["D_nessun_picco"],
        "Odds Ratio": riga["Odds_Ratio"],
        "IC_95_inf": riga["IC_95_inf"],
        "IC_95_sup": riga["IC_95_sup"],
    }

if os.path.exists(input_path):
    df = pd.read_csv(input_path)

    # Scarto le righe con Odds_Ratio mancante (NaN), per evitare errori in idxmax/idxmin
    df_clean = df.dropna(subset=["Odds_Ratio"]).copy()

    # Caso Guida (P90 AREU, P96 CAMS, delay 0)
    caso_guida = df_clean[
        (df_clean["percentile_AREU"] == 90)
        & (df_clean["percentile_CAMS"] == 96)
        & (df_clean["delay"] == 0)
    ]
    riga_guida = caso_guida.iloc[0]

    # Combinazione con Odds Ratio MASSIMO
    idx_max = df_clean["Odds_Ratio"].idxmax()
    riga_max = df_clean.loc[idx_max]
    caso_max = df_clean.loc[[idx_max]]

    # Combinazione con Odds Ratio MINIMO
    idx_min = df_clean["Odds_Ratio"].idxmin()
    riga_min = df_clean.loc[idx_min]
    caso_min = df_clean.loc[[idx_min]]

    # Costruisco la tabella finale esattamente con 3 righe e 11 colonne
    righe_sintesi = [
        formatta_riga_caso(riga_guida, "Caso_Guida"),
        formatta_riga_caso(riga_max, "OR_Massimo"),
        formatta_riga_caso(riga_min, "OR_Minimo"),
    ]
    df_sintesi = pd.DataFrame(righe_sintesi, columns=colonne_output)

    # Stampa riepilogativa a schermo dei tre casi selezionati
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

    # Esporto il CSV nella cartella indicata
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, output_filename)
    df_sintesi.to_csv(output_path, index=False)

    print(f"\nFile di sintesi salvato in: {output_path}")

else:
    print(f"File non trovato in: {input_path}")