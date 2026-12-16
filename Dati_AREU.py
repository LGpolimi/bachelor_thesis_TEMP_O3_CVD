# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 1: "Extract, Transform and Load (ETL)"
# Download, filtro e preparazione dei dati sanitari AREU.
#
# INPUT:
#   - File .tab forniti da AREU
#
# OUTPUT:
#   - dati_AREU_elaborati.csv
#
# ==============================================================================

import os
import pandas as pd

# Mappa dei mesi abbreviati al loro valore numerico
mesi_map = {
    'GEN': '01', 'FEB': '02', 'MAR': '03', 'APR': '04', 'MAG': '05', 'GIU': '06',
    'LUG': '07', 'AGO': '08', 'SET': '09', 'OTT': '10', 'NOV': '11', 'DIC': '12',
    'JAN': '01', 'FEB': '02', 'MAR': '03', 'APR': '04', 'MAY': '05', 'JUN': '06',
    'JUL': '07', 'AUG': '08', 'SEP': '09', 'OCT': '10', 'NOV': '11', 'DEC': '12'
}

# =================================================================================
# LETTURA DEI FILE AREU
#
# Tutti i file .tab presenti nella cartella vengono letti automaticamente.
# Ogni file rappresenta un anno di osservazione.
# =================================================================================

# Definisco la cartella da cui prendere i dataframe e la cartella in cui salvare il df finale
input_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-Raccoltecondivise-PolitecnicodiMilano/Lorenzo Gianquintieri - 2425 - Analisi Epidemiologica/Dati/AREU"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/00.AREU"

# ============================================================
# ANNI DA ESCLUDERE DALL'ANALISI
#
# Gli anni 2020, 2021 e 2022 vengono esclusi, poiché
# influenzati dalla pandemia COVID-19.
# ============================================================

anni_da_escludere = {"2020", "2021", "2022"}

# ================================================================================
# FILTRO SOLO LE INFORMAZIONI DI INTERESSE
#
# I dati AREU sono molto dettagliati e presentano un gran numero di
# caratteristiche, molte delle quali superflue per l'indagine condotta.
# Per ciascuna richiesta di soccorso, vengono, quindi, mantenute
# esclusivamente le colonne contenenti le informazioni di interesse per
# lo studio.
# ================================================================================

# Indico le colonne di interesse
columns_to_keep = [
    'SOREU', 'AAT', 'ZONA', 'COMUNE', 'PROV', 'ID_PZ', 'ID_SOCC',
    'DATA', 'ORA', 'MOTIVO', 'MOTIVO_DTL', 'GEN', 'ETA', 'ESITO_PZ',
    'LUOGO', 'LONG', 'LAT', 'DT_NUE', 'DT_118', 'INVIO_MSA1',
    'INVIO_MSA2', 'ASSISTENZA_MAX', 'CD_TRA'
]

# ================================================================================
# FILTRO DELLE PATOLOGIE
#
# Vengono mantenute esclusivamente le richieste di soccorso
# riconducibili a patologie cardiocircolatorie o respiratorie,
# coerentemente con gli obiettivi dello studio.
# ================================================================================

# Indico le parole chiave da cercare nella colonna 'MOTIVO_DTL'
keywords = ['CARDIOCIRCOLATORIA', 'RESPIRATORIA']
dataframes = []

# ============================================================
# LETTURA DEI FILE AREU
#
# Vengono letti tutti i file .tab presenti nella cartella,
# ad eccezione degli anni esclusi.
# ============================================================

for file_name in sorted(os.listdir(input_path)):

    # Considera solamente i file .tab
    if not file_name.endswith(".tab"):
        continue

    # Estrae l'anno dal nome del file
    anno_file = os.path.splitext(file_name)[0].split("_")[-1]

    # Esclude gli anni della pandemia
    if anno_file in anni_da_escludere:
        print(f"⏭ Escluso: {file_name}")
        continue

    print(f"✓ Elaborazione: {file_name}")

    file_path = os.path.join(input_path, file_name)

    df = pd.read_csv(
        file_path,
        low_memory=False,
        encoding='ISO-8859-1',
        on_bad_lines='skip',
        sep='\t'
    )
    # Applico filtro sulla colonna 'MOTIVO_DTL'
    if "MOTIVO_DTL" in df.columns:
        # Rimuove spazi extra e converte in minuscolo
        df["MOTIVO_DTL"] = (
            df["MOTIVO_DTL"]
            .astype(str)
            .str.strip()
            .str.lower()
        )

        # Filtro le righe che contengono le parole chiave
        df = df[
            df["MOTIVO_DTL"].apply(
                lambda x: any(k.lower() in x for k in keywords)
            )
        ]

        # Seleziono solo le colonne necessarie
        df = df[[c for c in columns_to_keep if c in df.columns]]

        # Aggiungo il dataframe filtrato alla lista
        dataframes.append(df)

# Unione dei dataframe filtrati
if dataframes:

    final_dataframe = pd.concat(dataframes, ignore_index=True)

    if "DATA" in final_dataframe.columns:
        # Isolo solo la parte della data prima dei due punti
        final_dataframe["DATA"] = (
            final_dataframe["DATA"]
            .astype(str)
            .str.upper()
            .str.split(":")
            .str[0]
        )
        print("\nPrime 10 date originali:")
        print(final_dataframe["DATA"].head(10))
        # Sostituisco i mesi abbreviati con il formato numerico
        for mese, numero in mesi_map.items():

            final_dataframe["DATA"] = final_dataframe["DATA"].str.replace(
                mese,
                numero,
                regex=True
            )
        # Converto la colonna DATA in formato datetime
        final_dataframe["DATA"] = pd.to_datetime(
            final_dataframe["DATA"],
            format="%d%m%Y",
            errors="coerce"   # Ignora valori non validi e li imposta come NaT
        )
        print(f"Date non convertite (NaT): {final_dataframe['DATA'].isna().sum()}")

    # =========================================================================
    # ELIMINAZIONE DEI DUPLICATI
    #
    # Se lo stesso paziente effettua più chiamate nella stessa giornata,
    # tali richieste vengono considerate un unico episodio clinico,
    # evitando di sovrastimare il numero di emergenze.
    # =========================================================================

    print(f"ID_PZ mancanti: {final_dataframe['ID_PZ'].isna().sum()}")
    if {"ID_PZ", "DATA"}.issubset(final_dataframe.columns):

        final_dataframe = final_dataframe.drop_duplicates(
            subset=["ID_PZ", "DATA"]
        )

    # ========================================================================
    # IMPUTAZIONE ETÀ
    #
    # Riempie i valori mancanti nella colonna 'ETA' con la media delle età
    # ========================================================================

    if "ETA" in final_dataframe.columns:
        # Converte la colonna ETA in numerico per calcolare la media
        final_dataframe["ETA"] = pd.to_numeric(
            final_dataframe["ETA"],
            errors="coerce"
        )
        mediana_eta = final_dataframe["ETA"].median(skipna=True)
        final_dataframe["ETA"] = final_dataframe["ETA"].fillna(mediana_eta)
        print(f"Età mediana utilizzata per imputazione: {mediana_eta:.2f}")

    # ===========================
    # CONTROLLI DI QUALITÀ
    # ===========================

    print("\n========== CONTROLLO DATI ==========")
    print(f"Numero totale record: {len(final_dataframe)}")

    if "DATA" in final_dataframe.columns:
        print(f"Prima data: {final_dataframe['DATA'].min()}")
        print(f"Ultima data: {final_dataframe['DATA'].max()}")
        print("\nStatistiche interventi giornalieri:")
        print(final_dataframe.groupby("DATA").size().describe())

    if "ID_PZ" in final_dataframe.columns:
        print(f"\nPazienti unici: {final_dataframe['ID_PZ'].nunique()}")

    if "MOTIVO_DTL" in final_dataframe.columns:
        print("\nDistribuzione motivi:")
        print(final_dataframe["MOTIVO_DTL"].value_counts())

    # ==========================================================================
    # SALVATAGGIO
    #
    # Salvo il dataframe finale in formato .csv nella cartella di output
    # ==========================================================================

    os.makedirs(output_path, exist_ok=True)
    final_output_path = os.path.join(output_path, "dati_AREU_elaborati.csv")
    final_dataframe.to_csv(final_output_path, index=False)
    print(f"\nFile salvato in:\n{final_output_path}")

else:

    print("Nessuna riga trovata con i criteri specificati.")
