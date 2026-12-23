
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ============================================================
# 1. PERCORSI
# ============================================================

input_cams = (
    "/Users/lucavergani/Library/CloudStorage/"
    "OneDrive-PolitecnicodiMilano/Pycharm/"
    "02.CAMS uniti/dati_ambientali_normalizzati.csv"
)

output_path = (
    "/Users/lucavergani/Library/CloudStorage/"
    "OneDrive-PolitecnicodiMilano/Pycharm/"
    "08. Analisi composizione CAMS"
)

os.makedirs(output_path, exist_ok=True)

# ============================================================
# 2. CARICAMENTO E CONTROLLO DATI
# ============================================================

df = pd.read_csv(input_cams)

df["DATA"] = pd.to_datetime(df["DATA"], errors="coerce")

colonne = [
    "LMB3A_IDcu",
    "DATA",
    "ozono_normalized",
    "temperatura_normalized",
    "sum_normalized"
]

df = df.dropna(subset=colonne).copy()

# Controllo dei valori normalizzati
for col in ["ozono_normalized", "temperatura_normalized"]:
    if not df[col].between(0, 1).all():
        raise ValueError(
            f"La colonna {col} contiene valori fuori da [0,1]."
        )

# Verifica della ricostruzione dell'indice CAMS
df["sum_ricalcolata"] = (
    df["ozono_normalized"] +
    df["temperatura_normalized"]
)

df["errore_CAMS"] = (
    df["sum_normalized"] - df["sum_ricalcolata"]
)

print("Numero osservazioni:", len(df))
print("Numero celle:", df["LMB3A_IDcu"].nunique())
print("Errore massimo ricostruzione CAMS:",
      df["errore_CAMS"].abs().max())

# ============================================================
# 3. QUOTE DELLE COMPONENTI
# ============================================================

somma = df["sum_normalized"].replace(0, np.nan)

df["quota_ozono"] = (
    df["ozono_normalized"] / somma
)

df["quota_temperatura"] = (
    df["temperatura_normalized"] / somma
)

# ============================================================
# 4. CLASSIFICAZIONE DEL PROFILO AMBIENTALE
# ============================================================

df["profilo_ambientale"] = np.select(
    [
        df["quota_ozono"] > 0.60,
        df["quota_temperatura"] > 0.60
    ],
    [
        "Ozono prevalente",
        "Temperatura prevalente"
    ],
    default="Contributi bilanciati"
)

# ============================================================
# 5. ANALISI DEI PICCHI CAMS P90-P99
# ============================================================

risultati = []
picchi_completi = []

for percentile in range(90, 100):

    soglia = df["sum_normalized"].quantile(
        percentile / 100
    )

    picchi = df[
        df["sum_normalized"] >= soglia
    ].copy()

    picchi["percentile_CAMS"] = percentile
    picchi["soglia_CAMS"] = soglia

    picchi_completi.append(picchi)

    distribuzione = (
        picchi["profilo_ambientale"]
        .value_counts(normalize=True) * 100
    )

    risultati.append({
        "Percentile_CAMS": percentile,
        "Soglia_CAMS": soglia,
        "Numero_picchi": len(picchi),
        "Ozono_medio": picchi["ozono_normalized"].mean(),
        "Temperatura_media": picchi["temperatura_normalized"].mean(),
        "Quota_ozono_media": picchi["quota_ozono"].mean(),
        "Quota_temperatura_media": picchi["quota_temperatura"].mean(),
        "Percentuale_ozono_prevalente":
            distribuzione.get("Ozono prevalente", 0),
        "Percentuale_temperatura_prevalente":
            distribuzione.get("Temperatura prevalente", 0),
        "Percentuale_bilanciati":
            distribuzione.get("Contributi bilanciati", 0)
    })

risultati_df = pd.DataFrame(risultati)

risultati_df.to_csv(
    os.path.join(output_path, "Composizione_picchi_CAMS.csv"),
    index=False
)

picchi_df = pd.concat(picchi_completi, ignore_index=True)

picchi_df.to_csv(
    os.path.join(output_path, "Dettaglio_picchi_CAMS.csv"),
    index=False
)

# ============================================================
# 6. GRAFICO COMPOSIZIONE DEI PICCHI
# ============================================================

fig, ax = plt.subplots(figsize=(11, 6))

x = risultati_df["Percentile_CAMS"]

ax.plot(
    x,
    risultati_df["Percentuale_ozono_prevalente"],
    marker="o",
    label="Ozono prevalente"
)

ax.plot(
    x,
    risultati_df["Percentuale_temperatura_prevalente"],
    marker="o",
    label="Temperatura prevalente"
)

ax.plot(
    x,
    risultati_df["Percentuale_bilanciati"],
    marker="o",
    label="Contributi bilanciati"
)

ax.set_xlabel("Percentile CAMS")
ax.set_ylabel("Percentuale dei picchi (%)")
ax.set_title("Composizione dei picchi ambientali CAMS")
ax.set_xticks(range(90, 100))
ax.grid(alpha=0.3)
ax.legend()

plt.tight_layout()

plt.savefig(
    os.path.join(output_path, "Composizione_picchi_CAMS.png"),
    dpi=300
)

plt.close()

# ============================================================
# 7. ESPORTAZIONE RIEPILOGO
# ============================================================

print("\nANALISI COMPLETATA")
print(risultati_df.to_string(index=False))
print("\nFile salvati in:", output_path)
