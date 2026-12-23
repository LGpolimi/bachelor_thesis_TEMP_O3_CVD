# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 7: "Odds Ratio con fattori ambientali separati"
#
# ANALISI:
#   1. Temperatura - Emergenze AREU
#   2. Ozono - Emergenze AREU
#
# CONVENZIONE TABELLA 2x2:
#
#                  EVENTO AREU
#                  SI       NO
# ESPOSIZIONE SI    A        B
# ESPOSIZIONE NO    C        D
#
# A = Picco ambientale seguito da picco AREU
# B = Picco ambientale senza successivo picco AREU
# C = Assenza di picco ambientale con picco AREU
# D = Assenza di entrambi i picchi
#
# INPUT:
#   • dati_AREU_adattati_griglia.csv
#   • Picchi_AREU_tutti_percentili.csv
#   • dati_ozono_adattati_griglia.csv
#   • dati_temperatura_adattati_griglia.csv
#
# OUTPUT:
#   • Risultati_Odds_Ratio_Scorporati.csv
# ==============================================================================

import os
import math
import numpy as np
import pandas as pd
from datetime import datetime

def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

# ==============================================================================
# 1. PERCORSI DEI FILE
# ==============================================================================

input_AREU = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/01.AREU adattati alla grigllia/dati_AREU_adattati_griglia.csv"
)

input_picchi_AREU = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/03. AREU picchi/Picchi_AREU_tutti_percentili.csv"
)

input_ozono = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/01.CAMS adattati alla griglia/dati_ozono_adattati_griglia.csv"
)

input_temperatura = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/01.CAMS adattati alla griglia/dati_temperatura_adattati_griglia.csv"
)

output_dir = (
    "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano-LorenzoGianquintieri-2425-AnalisiEpidemiologica/Dati/Dati aggiornati/06. Odds ratio scorporati"
)

os.makedirs(output_dir, exist_ok=True)

output_file = os.path.join(
    output_dir,
    "Risultati_Odds_Ratio_Scorporati.csv"
)

# ==============================================================================
# 2. PARAMETRI DELL'ANALISI
# ==============================================================================

COLONNA_TEMPO = "DATA"

COLONNA_CELLA_AMBIENTALE = "LMB3A_IDcu"
COLONNA_CELLA_AREU = "id_cella"

COLONNA_OZONO = "mean_pollution"
COLONNA_TEMPERATURA = "mean_t2m"

percentili_AREU = [75, 80, 85, 90] + list(range(91, 100))

percentili_ambientali = list(range(90, 100))

delays = range(0, 5)


# ==============================================================================
# 3. CARICAMENTO DEI DATASET
# ==============================================================================

print("\n1. CARICAMENTO DEI DATASET...")

df_areu = pd.read_csv(input_AREU)
df_picchi_areu = pd.read_csv(input_picchi_AREU)

df_ozono = pd.read_csv(input_ozono)
df_temperatura = pd.read_csv(input_temperatura)

# Rimozione eventuali spazi nei nomi delle colonne

for df in [
    df_areu,
    df_picchi_areu,
    df_ozono,
    df_temperatura
]:
    df.columns = df.columns.str.strip()

# ==============================================================================
# 4. CONTROLLO E PREPARAZIONE DEI DATI
# ==============================================================================

print("2. PREPARAZIONE DEI DATASET...")

def prepara_dataset(df, colonna_cella):

    df = df.copy()

    df[COLONNA_TEMPO] = pd.to_datetime(
        df[COLONNA_TEMPO],
        errors="coerce"
    ).dt.normalize()

    df[colonna_cella] = (
        df[colonna_cella].astype("string").str.strip()
    )

    df = df.dropna(
        subset=[COLONNA_TEMPO, colonna_cella]
    )

    return df

df_areu = prepara_dataset(
    df_areu, COLONNA_CELLA_AREU
)

df_picchi_areu = prepara_dataset(
    df_picchi_areu, COLONNA_CELLA_AREU
)

df_ozono = prepara_dataset(
    df_ozono, COLONNA_CELLA_AMBIENTALE
)

df_temperatura = prepara_dataset(
    df_temperatura, COLONNA_CELLA_AMBIENTALE
)

# Uniformazione del nome della cella geografica

df_ozono = df_ozono.rename(
    columns={COLONNA_CELLA_AMBIENTALE: "id_cella"}
)

df_temperatura = df_temperatura.rename(
    columns={COLONNA_CELLA_AMBIENTALE: "id_cella"}
)

# Conversione dei valori ambientali

df_ozono[COLONNA_OZONO] = pd.to_numeric(
    df_ozono[COLONNA_OZONO],
    errors="coerce"
)

df_temperatura[COLONNA_TEMPERATURA] = pd.to_numeric(
    df_temperatura[COLONNA_TEMPERATURA],
    errors="coerce"
)

df_picchi_areu["percentile"] = pd.to_numeric(
    df_picchi_areu["percentile"],
    errors="coerce"
)


# ==============================================================================
# 5. CONTROLLO DELLA STRUTTURA SPAZIO-TEMPORALE
# ==============================================================================

print("3. CONTROLLO DELLE OSSERVAZIONI...")

def controlla_unicita(df, nome):

    duplicati = df.duplicated(
        subset=[COLONNA_TEMPO, "id_cella"]
    )

    if duplicati.any():

        raise ValueError(
            f"{nome}: trovate {duplicati.sum()} "
            "osservazioni duplicate per cella-giorno. "
            "Verificare il dataset prima di procedere."
        )

# Uniformiamo anche il nome della cella AREU

df_areu = df_areu.rename(
    columns={COLONNA_CELLA_AREU: "id_cella"}
)

controlla_unicita(df_areu, "AREU")

controlla_unicita(df_ozono, "OZONO")

controlla_unicita(df_temperatura, "TEMPERATURA")

log(
    f"Righe dopo pulizia -> AREU: {len(df_areu)}, "
    f"OZONO: {len(df_ozono)}, TEMP: {len(df_temperatura)}"
)

print("Controllo unicità completato.")

# Controllo della disponibilità delle celle comuni

celle_areu = set(df_areu["id_cella"].dropna())

celle_ozono = set(df_ozono["id_cella"].dropna())

celle_temp = set(df_temperatura["id_cella"].dropna())

print("Celle AREU:", len(celle_areu))
print("Celle OZONO:", len(celle_ozono))
print("Celle TEMPERATURA:", len(celle_temp))

print(
    "Celle comuni AREU-OZONO:",
    len(celle_areu.intersection(celle_ozono))
)

print(
    "Celle comuni AREU-TEMPERATURA:",
    len(celle_areu.intersection(celle_temp))
)


# ==============================================================================
# 6. ESTRAZIONE DEI PICCHI AMBIENTALI
# ==============================================================================

print("\n4. ESTRAZIONE DEI PICCHI AMBIENTALI...")


def estrai_picchi_ambientali(
    df,
    colonna_valore,
    nome_componente
):

    risultati = []

    df_valido = df.dropna(
        subset=[colonna_valore]
    ).copy()

    groups = df_valido.groupby(
        "id_cella",
        sort=False
    )

    for p in percentili_ambientali:

        q_frac = p / 100.0

        for grid_id, group in groups:

            soglia = group[colonna_valore].quantile(
                q_frac
            )

            picchi = group[
                group[colonna_valore] > soglia
            ][
                [COLONNA_TEMPO, "id_cella"]
            ].copy()

            if not picchi.empty:

                picchi["percentile"] = p

                risultati.append(picchi)

        print(
            f"{nome_componente}: percentile P{p} completato."
        )

    if not risultati:

        raise ValueError(
            f"Nessun picco individuato per {nome_componente}."
        )

    return pd.concat(
        risultati,
        ignore_index=True
    )

# Picchi di OZONO

df_picchi_ozono = estrai_picchi_ambientali(
    df_ozono,
    COLONNA_OZONO,
    "OZONO"
)

# Picchi di TEMPERATURA

df_picchi_temperatura = estrai_picchi_ambientali(
    df_temperatura,
    COLONNA_TEMPERATURA,
    "TEMPERATURA"
)


# ==============================================================================
# 7. PREPARAZIONE DEI PICCHI AREU
# ==============================================================================

print("\n5. PREPARAZIONE DEI PICCHI AREU...")

df_picchi_areu = df_picchi_areu[
    df_picchi_areu["percentile"].isin(percentili_AREU)
].copy()

df_picchi_areu = df_picchi_areu[
    [COLONNA_TEMPO, "id_cella", "percentile"]
].drop_duplicates()

print(
    "Numero di record nei picchi AREU:",
    len(df_picchi_areu)
)


# ==============================================================================
# 8. FUNZIONE DI CALCOLO ODDS RATIO
# ==============================================================================

def calcola_stats_or(
    df_ambientale_completo,
    df_picchi_ambientali,
    df_picchi_areu,
    df_areu_completo,
    p_areu,
    p_ambientale,
    delay
):

    """
    Calcola la tabella 2x2, Odds Ratio e IC 95%.

    L'unità statistica è la coppia cella-giorno.

    Un'esposizione al giorno T viene associata
    all'eventuale evento AREU al giorno T + delay.

    Vengono considerate solo le coppie per cui
    esistono entrambe le osservazioni.
    """

    # ------------------------------------------------------------------
    # A. SELEZIONE DEI PICCHI AMBIENTALI
    # ------------------------------------------------------------------

    esposizioni = df_picchi_ambientali[
        df_picchi_ambientali["percentile"]
        == p_ambientale
    ][
        [COLONNA_TEMPO, "id_cella"]
    ].drop_duplicates()

    esposizioni["Esposizione"] = 1

    # ------------------------------------------------------------------
    # B. SELEZIONE DEI PICCHI AREU
    # ------------------------------------------------------------------

    eventi = df_picchi_areu[
        df_picchi_areu["percentile"]
        == p_areu
    ][
        [COLONNA_TEMPO, "id_cella"]
    ].drop_duplicates()

    eventi = eventi.rename(
        columns={
            COLONNA_TEMPO: "DATA_target"
        }
    )

    eventi["Evento"] = 1

    # ------------------------------------------------------------------
    # C. COSTRUZIONE DEL DOMINIO DELLE OSSERVAZIONI
    # ------------------------------------------------------------------

    base = df_ambientale_completo[
        [COLONNA_TEMPO, "id_cella"]
    ].dropna().drop_duplicates().copy()

    # Il dato ambientale è osservato al tempo T

    # L'evento AREU viene ricercato al tempo T + delay

    base["DATA_target"] = (
        base[COLONNA_TEMPO]
        + pd.to_timedelta(delay, unit="D")
    )

    # ------------------------------------------------------------------
    # D. CONTROLLO DELLA DISPONIBILITA' AREU
    # ------------------------------------------------------------------

    areu_disponibile = df_areu_completo[
        [COLONNA_TEMPO, "id_cella"]
    ].drop_duplicates()

    areu_disponibile = areu_disponibile.rename(
        columns={
            COLONNA_TEMPO: "DATA_target"
        }
    )

    base = base.merge(
        areu_disponibile,
        on=["DATA_target", "id_cella"],
        how="inner",
        validate="one_to_one"
    )

    # ------------------------------------------------------------------
    # E. IDENTIFICAZIONE DELL'ESPOSIZIONE
    # ------------------------------------------------------------------

    base = base.merge(
        esposizioni,
        on=[COLONNA_TEMPO, "id_cella"],
        how="left",
        validate="one_to_one"
    )

    base["Esposizione"] = (
        base["Esposizione"]
        .fillna(0)
        .astype(int)
    )

    # ------------------------------------------------------------------
    # F. IDENTIFICAZIONE DELL'EVENTO AREU
    # ------------------------------------------------------------------

    base = base.merge(
        eventi,
        on=["DATA_target", "id_cella"],
        how="left",
        validate="one_to_one"
    )

    base["Evento"] = (
        base["Evento"]
        .fillna(0)
        .astype(int)
    )

    # ------------------------------------------------------------------
    # G. COSTRUZIONE DELLA TABELLA 2x2
    # ------------------------------------------------------------------

    A = int(
        (
            (base["Esposizione"] == 1)
            & (base["Evento"] == 1)
        ).sum()
    )

    B = int(
        (
            (base["Esposizione"] == 1)
            & (base["Evento"] == 0)
        ).sum()
    )

    C = int(
        (
            (base["Esposizione"] == 0)
            & (base["Evento"] == 1)
        ).sum()
    )

    D = int(
        (
            (base["Esposizione"] == 0)
            & (base["Evento"] == 0)
        ).sum()
    )

    N = A + B + C + D

    # ------------------------------------------------------------------
    # H. CALCOLO ODDS RATIO E INTERVALLO DI CONFIDENZA
    # ------------------------------------------------------------------

    # Se una cella è nulla, non calcoliamo l'IC Wald.
    # Manteniamo comunque i conteggi osservati.

    if N == 0 or min(A, B, C, D) == 0:

        return (
            A, B, C, D, N,
            np.nan, np.nan, np.nan
        )

    or_val = (A * D) / (B * C)

    se_log_or = math.sqrt(
        (1 / A)
        + (1 / B)
        + (1 / C)
        + (1 / D)
    )

    log_or = math.log(or_val)

    ci_lower = math.exp(
        log_or - 1.96 * se_log_or
    )

    ci_upper = math.exp(
        log_or + 1.96 * se_log_or
    )

    return (
        A, B, C, D, N,
        round(or_val, 4),
        round(ci_lower, 4),
        round(ci_upper, 4)
    )


# ==============================================================================
# 9. CALCOLO COMPARATIVO DEGLI ODDS RATIO
# ==============================================================================

print("\n6. CALCOLO DEGLI ODDS RATIO...")

risultati = []

for delay in delays:

    for p_areu in percentili_AREU:
        log(f"delay={delay} | P_AREU={p_areu} | righe finora={len(risultati)}")
        for p_ambientale in percentili_ambientali:

            # ==========================================================
            # A. ANALISI OZONO
            # ==========================================================

            (
                A_o, B_o, C_o, D_o, N_o,
                OR_o, inf_o, sup_o
            ) = calcola_stats_or(
                df_ozono,
                df_picchi_ozono,
                df_picchi_areu,
                df_areu,
                p_areu,
                p_ambientale,
                delay
            )

            # ==========================================================
            # B. ANALISI TEMPERATURA
            # ==========================================================

            (
                A_t, B_t, C_t, D_t, N_t,
                OR_t, inf_t, sup_t
            ) = calcola_stats_or(
                df_temperatura,
                df_picchi_temperatura,
                df_picchi_areu,
                df_areu,
                p_areu,
                p_ambientale,
                delay
            )

            # ==========================================================
            # C. COMPONENTE CON OR MAGGIORE
            # ==========================================================

            dominante = "N.D."

            if not np.isnan(OR_o) and not np.isnan(OR_t):

                if OR_o > OR_t:
                    dominante = "Ozono"

                elif OR_t > OR_o:
                    dominante = "Temperatura"

                else:
                    dominante = "Equivalenti"

            # ==========================================================
            # D. SALVATAGGIO RISULTATI
            # ==========================================================

            risultati.append({

                "percentile_AREU": p_areu,

                "percentile_Ambientale": p_ambientale,

                "ritardo_giorni": delay,

                # ---------------- OZONO ----------------

                "A_Ozono": A_o,
                "B_Ozono": B_o,
                "C_Ozono": C_o,
                "D_Ozono": D_o,
                "N_Ozono": N_o,

                "OR_Ozono": OR_o,

                "IC95_inf_Ozono": inf_o,
                "IC95_sup_Ozono": sup_o,

                # ---------------- TEMPERATURA ----------------

                "A_Temperatura": A_t,
                "B_Temperatura": B_t,
                "C_Temperatura": C_t,
                "D_Temperatura": D_t,
                "N_Temperatura": N_t,

                "OR_Temperatura": OR_t,

                "IC95_inf_Temperatura": inf_t,
                "IC95_sup_Temperatura": sup_t,

                # ---------------- CONFRONTO ----------------

                "Componente_Prevalente": dominante

            })

    print(
        f"Completato ritardo temporale: {delay} giorni"
    )


# ==============================================================================
# 10. SALVATAGGIO DEI RISULTATI
# ==============================================================================

print("\n7. ESPORTAZIONE DEI RISULTATI...")

df_finale = pd.DataFrame(risultati)
log(f"Colonne df_finale: {list(df_finale.columns)}")
try:
    df_finale.to_csv(
    output_file,
    index=False)
    log(f"Salvato: {output_file} ({os.path.getsize(output_file)} byte)")
except Exception as e:
    log(f"ERRORE salvataggio CSV: {type(e).__name__}: {e}")
    raise


# ==============================================================================
# 11. RIEPILOGO E CASO GUIDA
# ==============================================================================

print("\n" + "=" * 80)

print("ELABORAZIONE COMPLETATA")

print("=" * 80)

print("\nNumero di combinazioni analizzate:")

print(len(df_finale))

print("\nRisultati salvati in:")

print(output_file)


# Caso guida: P90 AREU, P96 ambientale, Lag 0

caso_guida = df_finale[
    (df_finale["percentile_AREU"] == 90)
    &
    (df_finale["percentile_Ambientale"] == 96)
    &
    (df_finale["ritardo_giorni"] == 0)
]

print("\nCASO GUIDA (P90 AREU, P96 AMBIENTALE, LAG 0):")

print(
    caso_guida.to_string(index=False)
)

print("\n" + "=" * 80)

print("FINE ELABORAZIONE")
print("=" * 80)
