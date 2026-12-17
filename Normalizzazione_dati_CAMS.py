'''
Operazioni eseguite dallo script:

- lettura dei dataset CAMS di temperatura e ozono;
- conversione della colonna DATA in formato datetime;
- unione dei due dataset sulla base della data e della cella geografica;
- attenuazione dei valori estremi (outlier) mediante clipping;
- normalizzazione delle variabili tramite Min-Max Scaling;
- calcolo di un indice sintetico come somma delle variabili normalizzate;
- esportazione del dataset finale;
- produzione dei grafici temporali delle variabili normalizzate.
'''
# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 2.5: "Merge"
# I segnali ambientali, relativi all’ozono e alla temperatura, vengono
# normalizzati e combinati, così da ottenere un unico segnale unificato
# in uscita.
#
# INPUT:
#   • dati_ozono_adattati_griglia.csv
#   • dati_temperatura_adattati_griglia.csv
#
# OUTPUT:
#   • dati_ambientali_normalizzati.csv
#   • ozono_normalizzato_grafico.png
#   • temperatura_normalizzata_grafico.png
# ==============================================================================

# Stampo percorso dell'interprete Python e versione attiva per tracciare l'ambiente di esecuzione
import sys
print(sys.executable)
print(sys.version)

import os
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler

# Percorsi dei file di input (serie giornaliere su griglia) e della cartella di output
input_ozono = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.CAMS adattati alla griglia/dati_ozono_adattati_griglia.csv"
input_temperature = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.CAMS adattati alla griglia/dati_temperatura_adattati_griglia.csv"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti"

def preprocess_time_column(df, time_column="DATA"):
    df = df.copy()

    # Converto la colonna temporale in datetime e rimuovo eventuali righe con date non valide.
    df[time_column] = pd.to_datetime(
        df[time_column],
        errors="coerce"
    )

    # Elimino i record privi di una data valida per evitare disallineamenti nel merge
    df = df.dropna(subset=[time_column])

    return df

# Leggo i dataset giornalieri su griglia per ozono e temperatura
ozono_data = pd.read_csv(input_ozono)
temperature_data = pd.read_csv(input_temperature)

# Standardizzo la colonna DATA in formato datetime su entrambi i dataset
ozono_data = preprocess_time_column(
    ozono_data,
    time_column="DATA"
)
temperature_data = preprocess_time_column(
    temperature_data,
    time_column="DATA"
)

# Rinomino le colonne delle medie giornaliere in nomi leggibili e uniformi
ozono_data = ozono_data.rename(
    columns={"mean_pollution": "ozono"}
)
temperature_data = temperature_data.rename(
    columns={"mean_t2m": "temperatura"}
)

# Unisco i dataset di ozono e temperatura.
# Il merge viene effettuato sulla data e sull'identificativo della cella geografica.
merged_data = pd.merge(
    ozono_data[['LMB3A_IDcu', 'DATA', 'ozono', 'latitude', 'longitude']],
    temperature_data[['LMB3A_IDcu', 'DATA', 'temperatura']],
    on=['LMB3A_IDcu', 'DATA'],
    how='inner'
)

# Limito ciascuna variabile ai percentili 0.5% e 99.5%, per attenuare i valori estremi,
# senza eliminare osservazioni e preservando la continuità della serie temporale.
for col in ["ozono", "temperatura"]:
    q_inf = merged_data[col].quantile(0.005)
    q_sup = merged_data[col].quantile(0.995)

    merged_data[col] = merged_data[col].clip(
        lower=q_inf,
        upper=q_sup
    )
print("Outliers attenuati.")

# Normalizzo le variabili ozono e temperatura nell'intervallo comune [0, 1],
# per renderle confrontabili e sommabili nonostante le diverse unità di misura
scaler = MinMaxScaler()
merged_data[['ozono_normalized', 'temperatura_normalized']] = scaler.fit_transform(
    merged_data[['ozono', 'temperatura']]
)

# Calcolo un indice sintetico cumulativo ottenuto come somma delle due variabili
# ambientali normalizzate (range teorico [0, 2]).
merged_data['sum_normalized'] = merged_data['ozono_normalized'] + merged_data['temperatura_normalized']

# Esporto il dataset finale unificato e normalizzato.
os.makedirs(output_path, exist_ok=True)
output_file = os.path.join(output_path, 'dati_ambientali_normalizzati.csv')
merged_data.to_csv(output_file, index=False)

print(f"File esportato con successo in: {output_file}")

# Aggrego la media giornaliera su tutte le celle e salvo la serie temporale su file PNG.
def save_plot(df, x_col, y_col, title, output_folder, filename):
    # Calcolo la media spaziale giornaliera su tutte le celle della griglia
    df_media = (
        df.groupby(x_col)[y_col]
        .mean()
        .reset_index()
    )
    plt.figure(figsize=(10, 6))
    plt.plot(
        df_media[x_col],
        df_media[y_col],
        label=y_col,
        color="blue"
    )
    plt.xlabel("Data")
    plt.ylabel("Valore normalizzato")
    plt.title(title)
    plt.legend()
    plt.grid()

    output_file = os.path.join(output_folder, filename)
    plt.savefig(output_file)
    print(f"Grafico salvato in: {output_file}")
    plt.close()

# Esporto i grafici temporali separati della media giornaliera normalizzata per ozono e temperatura
save_plot(merged_data, 'DATA', 'ozono_normalized', 'Ozono normalizzato nel tempo', output_path, 'ozono_normalizzato_grafico.png')
save_plot(merged_data, 'DATA', 'temperatura_normalized', 'Temperatura normalizzata nel tempo', output_path, 'temperatura_normalizzata_grafico.png')