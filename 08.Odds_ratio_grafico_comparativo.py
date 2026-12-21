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
import matplotlib.pyplot as plt
import pandas as pd

# Percorsi file
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Risultati_Odds_Ratio_Scorporati.csv"
output_plot_guida = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Grafico_Confronto_OR_Lag_CasoGuida.png"
output_plot_medio = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/06. Odds ratio scorporati/Grafico_Confronto_OR_Lag_Medio.png"

if os.path.exists(input_path):
    df = pd.read_csv(input_path)

    # -------------------------------------------------------------------------
    # 1. GRAFICO SUL CASO GUIDA (P90 AREU, P96 CAMS)
    # -------------------------------------------------------------------------
    df_guida = df[
        (df["percentile_AREU"] == 90) & (df["percentile_CAMS"] == 96)
    ].sort_values("ritardo_giorni")

    plt.figure(figsize=(9, 5.5))
    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Combinato"],
        marker="o",
        linewidth=2.5,
        color="#1f77b4",
        label="OR Indice Combinato",
    )
    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Ozono"],
        marker="s",
        linewidth=2.5,
        color="#d62728",
        label="OR Solo Ozono",
    )
    plt.plot(
        df_guida["ritardo_giorni"],
        df_guida["OR_Temperatura"],
        marker="^",
        linewidth=2.5,
        color="#ff7f0e",
        label="OR Sola Temperatura",
    )

    # Linea di riferimento Rischio Neutro (OR = 1.0)
    plt.axhline(
        1.0,
        color="gray",
        linestyle="--",
        linewidth=1.2,
        label="Rischio Neutro (OR = 1.0)",
    )

    plt.title(
        "Confronto Odds Ratio per Lag (Caso Guida: P90 AREU, P96 CAMS)",
        fontsize=13,
        fontweight="bold",
        pad=15,
    )
    plt.xlabel("Ritardo Temporale / Lag (Giorni)", fontsize=11, labelpad=10)
    plt.ylabel("Odds Ratio (OR)", fontsize=11, labelpad=10)
    plt.xticks(df_guida["ritardo_giorni"])
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(fontsize=10, loc="upper right")
    plt.tight_layout()
    plt.savefig(output_plot_guida, dpi=300)
    plt.close()

    print(f"[INFO] Grafico Caso Guida salvato in:\n{output_plot_guida}")

    # -------------------------------------------------------------------------
    # 2. GRAFICO MEDIO SU TUTTI I PERCENTILI
    # -------------------------------------------------------------------------
    df_medio = (
        df.groupby("ritardo_giorni")[
            ["OR_Combinato", "OR_Ozono", "OR_Temperatura"]
        ]
        .mean()
        .reset_index()
    )

    plt.figure(figsize=(9, 5.5))
    plt.plot(
        df_medio["ritardo_giorni"],
        df_medio["OR_Combinato"],
        marker="o",
        linewidth=2.5,
        color="#1f77b4",
        label="OR Medio Combinato",
    )
    plt.plot(
        df_medio["ritardo_giorni"],
        df_medio["OR_Ozono"],
        marker="s",
        linewidth=2.5,
        color="#d62728",
        label="OR Medio Ozono",
    )
    plt.plot(
        df_medio["ritardo_giorni"],
        df_medio["OR_Temperatura"],
        marker="^",
        linewidth=2.5,
        color="#ff7f0e",
        label="OR Media Temperatura",
    )

    plt.axhline(
        1.0,
        color="gray",
        linestyle="--",
        linewidth=1.2,
        label="Rischio Neutro (OR = 1.0)",
    )

    plt.title(
        "Andamento Medio degli Odds Ratio sui Diversi Lag (0-4 Giorni)",
        fontsize=13,
        fontweight="bold",
        pad=15,
    )
    plt.xlabel("Ritardo Temporale / Lag (Giorni)", fontsize=11, labelpad=10)
    plt.ylabel("Odds Ratio Medio (OR)", fontsize=11, labelpad=10)
    plt.xticks(df_medio["ritardo_giorni"])
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend(fontsize=10, loc="upper right")
    plt.tight_layout()
    plt.savefig(output_plot_medio, dpi=300)
    plt.close()

    print(f"[INFO] Grafico Medio salvato in:\n{output_plot_medio}")

else:
    print(f"File non trovato in: {input_path}")