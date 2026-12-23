# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 8: "Grafici comparativi degli Odds Ratio"
# Si fa una comparazione tra gli Odds ratio e gli Odds ratio separati.
#
# INPUT:
#   • Risultati_Odds_Ratio_completi.csv
#   • Risultati_Odds_Ratio_Scorporati.csv
# OUTPUT:
#   • Dataset_Confronto_OR.csv
#   • Grafico_Confronto_OR_Caso_Guida.png
#   • Grafico_Confronto_OR_Medi_per_Lag.png
#   • Grafico_Differenze_OR_per_Lag.png
#   • Tabella_Medie_e_Differenze_OR.csv
# ==============================================================================

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ============================================================
# 1. PERCORSI DEI FILE
# ============================================================

input_completo = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/05. Odds ratio/Risultati_Odds_Ratio_completi.csv"
)

input_scorporato = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/06. Odds ratio scorporati/Risultati_Odds_Ratio_Scorporati.csv"
)

cartella_output = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/07. Confronto tra Odds Ratio"
)

os.makedirs(cartella_output, exist_ok=True)

def annota_valori_lag(df_plot, col_x, serie_offset, fmt="{:.2f}"):
    """
    Scrive il valore numerico su ciascun lag.
    serie_offset: lista di tuple (nome_colonna, dx_pt, dy_pt, va)
    """
    for _, r in df_plot.iterrows():
        x = r[col_x]
        for col, dx, dy, va in serie_offset:
            val = r[col]
            if pd.notna(val):
                plt.annotate(
                    fmt.format(val),
                    (x, val),
                    textcoords="offset points",
                    xytext=(dx, dy),
                    ha="center",
                    va=va,
                    fontsize=8.5,
                    bbox=dict(
                        boxstyle="round,pad=0.15",
                        facecolor="white",
                        edgecolor="none",
                        alpha=0.75,
                    ),
                )

# ============================================================
# 2. CONTROLLO E CARICAMENTO DEI FILE
# ============================================================

for percorso in [input_completo, input_scorporato]:
    if not os.path.exists(percorso):
        raise FileNotFoundError(
            f"File non trovato: {percorso}"
        )

df_completo = pd.read_csv(input_completo)
df_scorporato = pd.read_csv(input_scorporato)

print("\nColonne file OR combinato:")
print(df_completo.columns.tolist())

print("\nColonne file OR separati:")
print(df_scorporato.columns.tolist())

# ============================================================
# 3. UNIFORMITÀ DEI NOMI DELLE COLONNE
# ============================================================

df_completo = df_completo.rename(columns={
    "percentile_CAMS": "percentile_Ambientale",
    "delay": "ritardo_giorni",
    "Odds_Ratio": "OR_Combinato"
})

chiavi = [
    "percentile_AREU",
    "percentile_Ambientale",
    "ritardo_giorni"
]

colonne_completo = chiavi + ["OR_Combinato"]
colonne_scorporato = chiavi + [
    "OR_Ozono",
    "OR_Temperatura"
]

# Verifica delle colonne necessarie
for col in colonne_completo:
    if col not in df_completo.columns:
        raise ValueError(
            f"Colonna '{col}' assente nel file completo."
        )

for col in colonne_scorporato:
    if col not in df_scorporato.columns:
        raise ValueError(
            f"Colonna '{col}' assente nel file scorporato."
        )

df_completo = df_completo[colonne_completo].copy()
df_scorporato = df_scorporato[colonne_scorporato].copy()

# ============================================================
# 4. CONVERSIONE DEI DATI NUMERICI
# ============================================================

for col in chiavi + ["OR_Combinato"]:
    df_completo[col] = pd.to_numeric(
        df_completo[col], errors="coerce"
    )

for col in chiavi + ["OR_Ozono", "OR_Temperatura"]:
    df_scorporato[col] = pd.to_numeric(
        df_scorporato[col], errors="coerce"
    )

# Rimozione di righe senza chiavi o OR validi
df_completo = df_completo.dropna(
    subset=chiavi + ["OR_Combinato"]
)

df_scorporato = df_scorporato.dropna(
    subset=chiavi + ["OR_Ozono", "OR_Temperatura"]
)

# ============================================================
# 5. CONTROLLO DEI DUPLICATI
# ============================================================

if df_completo.duplicated(subset=chiavi).any():
    raise ValueError(
        "Sono presenti combinazioni duplicate nel file completo."
    )

if df_scorporato.duplicated(subset=chiavi).any():
    raise ValueError(
        "Sono presenti combinazioni duplicate nel file scorporato."
    )

# ============================================================
# 6. UNIONE DEI DUE DATASET
# ============================================================

df = pd.merge(
    df_completo,
    df_scorporato,
    on=chiavi,
    how="inner",
    validate="one_to_one"
)

if df.empty:
    raise ValueError(
        "Non sono state trovate combinazioni comuni tra i due file."
    )

df = df.sort_values(chiavi).reset_index(drop=True)

print("\n==========================================")
print("CONTROLLO DEL DATASET UNITO")
print("==========================================")

print("Combinazioni nel file completo:", len(df_completo))
print("Combinazioni nel file scorporato:", len(df_scorporato))
print("Combinazioni comuni:", len(df))

print(
    "Combinazioni non abbinate nel file completo:",
    len(df_completo) - len(df)
)

print(
    "Combinazioni non abbinate nel file scorporato:",
    len(df_scorporato) - len(df)
)

out_dataset = os.path.join(cartella_output, "Dataset_Confronto_OR.csv")
df.to_csv(out_dataset, index=False)

# ============================================================
# 7. GRAFICO 1 - CASO GUIDA P90 AREU, P96 AMBIENTALE
# ============================================================

df_guida = df[
    (df["percentile_AREU"] == 90) &
    (df["percentile_Ambientale"] == 96)
].sort_values("ritardo_giorni")

if df_guida.empty:
    print(
        "\nATTENZIONE: caso guida P90-P96 non disponibile."
    )
else:
    plt.figure(figsize=(10, 6))

    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Combinato"],
        marker="o",
        linewidth=2,
        label="OR combinato CAMS"
    )

    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Ozono"],
        marker="s",
        linewidth=2,
        label="OR ozono"
    )

    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Temperatura"],
        marker="^",
        linewidth=2,
        label="OR temperatura"
    )

    plt.axhline(
        y=1,
        linestyle="--",
        linewidth=1,
        label="OR = 1"
    )

    plt.xlabel("Lag (giorni)")
    plt.ylabel("Odds Ratio")
    plt.title(
        "Confronto degli Odds Ratio - "
        "P90 AREU e P96 ambientale"
    )

    plt.xticks([0, 1, 2, 3, 4])
    plt.grid(True, which="major", alpha=0.35)
    plt.gca().yaxis.set_major_locator(
        MultipleLocator(0.02)
    )
    plt.tick_params(axis="y", labelsize=9)
    plt.margins(y=0.15)
    plt.legend()

    annota_valori_lag(
        df_guida,
        "ritardo_giorni",
        [
            ("OR_Combinato", 0, 10, "bottom"),
            ("OR_Ozono", 0, 10, "bottom"),
            ("OR_Temperatura", 0, -14, "top"),
        ],
        fmt="{:.2f}",
    )

    plt.tight_layout()
    plt.savefig(
        os.path.join(
            cartella_output,
            "Grafico_Confronto_OR_Caso_Guida.png"
        ),
        dpi=200
    )
    plt.show()
    plt.close()

# ============================================================
# 8. GRAFICO 2 - MEDIA ARITMETICA DEGLI OR PER LAG
# ============================================================

medie = (
    df.groupby("ritardo_giorni")[
        ["OR_Combinato", "OR_Ozono", "OR_Temperatura"]
    ]
    .mean()
    .reset_index()
)

print("\n==========================================")
print("MEDIA ARITMETICA DEGLI OR PER LAG")
print("==========================================")

print(medie.to_string(index=False))

plt.figure(figsize=(10, 6))

plt.plot(
    medie["ritardo_giorni"],
    medie["OR_Combinato"],
    marker="o",
    linewidth=2,
    label="OR combinato CAMS"
)

plt.plot(
    medie["ritardo_giorni"],
    medie["OR_Ozono"],
    marker="s",
    linewidth=2,
    label="OR ozono"
)

plt.plot(
    medie["ritardo_giorni"],
    medie["OR_Temperatura"],
    marker="^",
    linewidth=2,
    label="OR temperatura"
)

plt.axhline(
    y=1,
    linestyle="--",
    linewidth=1,
    label="OR = 1"
)

plt.xlabel("Lag (giorni)")
plt.ylabel("Media aritmetica degli Odds Ratio")
plt.title(
    "Confronto delle medie degli Odds Ratio "
    "per ritardo temporale"
)

plt.xticks([0, 1, 2, 3, 4])
plt.grid(True, which="major", alpha=0.35)
plt.gca().yaxis.set_major_locator(
    MultipleLocator(0.025)
)
plt.tick_params(axis="y", labelsize=9)
plt.margins(y=0.15)
plt.legend()

annota_valori_lag(
    medie,
    "ritardo_giorni",
    [
        ("OR_Combinato", 0, 10, "bottom"),
        ("OR_Ozono", 0, 10, "bottom"),
        ("OR_Temperatura", 0, -14, "top"),
    ],
    fmt="{:.2f}",
)
plt.tight_layout()
plt.savefig(
    os.path.join(
        cartella_output,
        "Grafico_Confronto_OR_Medi_per_Lag.png"
    ),
    dpi=200
)
plt.show()
plt.close()

# ============================================================
# 9. GRAFICO 3 - DIFFERENZA TRA OR SEPARATI E COMBINATI
# ============================================================

medie["Differenza_Ozono"] = (
    medie["OR_Ozono"] - medie["OR_Combinato"]
)

medie["Differenza_Temperatura"] = (
    medie["OR_Temperatura"] - medie["OR_Combinato"]
)

plt.figure(figsize=(10, 6))

plt.plot(
    medie["ritardo_giorni"],
    medie["Differenza_Ozono"],
    marker="s",
    linewidth=2,
    label="Ozono - combinato"
)

plt.plot(
    medie["ritardo_giorni"],
    medie["Differenza_Temperatura"],
    marker="^",
    linewidth=2,
    label="Temperatura - combinato"
)

plt.axhline(
    y=0,
    linestyle="--",
    linewidth=1,
    label="Differenza = 0"
)

plt.xlabel("Lag (giorni)")
plt.ylabel("Differenza tra Odds Ratio")
plt.title(
    "Differenza tra OR separati e OR combinato"
)

plt.xticks([0, 1, 2, 3, 4])
plt.grid(True, which="major", alpha=0.35)
plt.gca().yaxis.set_major_locator(
    MultipleLocator(0.02)
)
plt.tick_params(axis="y", labelsize=9)
plt.margins(y=0.15)
plt.legend()

annota_valori_lag(
    medie,
    "ritardo_giorni",
    [
        ("Differenza_Ozono", 0, 10, "bottom"),
        ("Differenza_Temperatura", 0, -14, "top"),
    ],
    fmt="{:+.2f}",
)

plt.tight_layout()
plt.savefig(
    os.path.join(
        cartella_output,
        "Grafico_Differenze_OR_per_Lag.png"
    ),
    dpi=200
)
plt.show()
plt.close()

# ============================================================
# 10. SALVATAGGIO DELLA TABELLA DELLE MEDIE
# ============================================================

out_medie = os.path.join(
    cartella_output,
    "Tabella_Medie_e_Differenze_OR.csv"
)
medie.to_csv(out_medie, index=False)

print("\n==========================================")
print("VERIFICA FILE IN OUTPUT")
print("==========================================")

for nome_file in [
    "Dataset_Confronto_OR.csv",
    "Grafico_Confronto_OR_Caso_Guida.png",
    "Grafico_Confronto_OR_Medi_per_Lag.png",
    "Grafico_Differenze_OR_per_Lag.png",
    "Tabella_Medie_e_Differenze_OR.csv",
]:
    percorso_out = os.path.join(cartella_output, nome_file)
    if os.path.exists(percorso_out):
        print(f"OK: {os.path.abspath(percorso_out)} ({os.path.getsize(percorso_out)} byte)")
    else:
        print(f"MANCANTE: {os.path.abspath(percorso_out)}")

print("\n==========================================")
print("ANALISI COMPLETATA")
print("==========================================")

