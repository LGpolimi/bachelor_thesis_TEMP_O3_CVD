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
import sys

print(sys.executable)
print(sys.version)
import os
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler

#percorsi dei file di input/output
input_ozono = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.CAMS adattati alla griglia/output_ozono.csv"
input_temperature = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.CAMS adattati alla griglia/output_temperatura.csv"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/02.CAMS uniti"

# Funzione per la conversione della colonna DATA in formato datetime.
# Eventuali valori non validi vengono convertiti in NaT e rimossi.

def preprocess_time_column(df, time_column="DATA"):
    df = df.copy()

    df[time_column] = pd.to_datetime(
        df[time_column],
        errors="coerce"
    )

    df = df.dropna(subset=[time_column])

    return df

#leggo i dati
ozono_data = pd.read_csv(input_ozono)
temperature_data = pd.read_csv(input_temperature)

#pre-elaborazione della colonna 'time'
ozono_data = preprocess_time_column(
    ozono_data,
    time_column="DATA"
)
temperature_data = preprocess_time_column(
    temperature_data,
    time_column="DATA"
)

ozono_data = ozono_data.rename(
    columns={"mean_pollution": "ozono"}
)

temperature_data = temperature_data.rename(
    columns={"mean_t2m": "temperatura"}
)

# Unione dei dataset di ozono e temperatura.
# Il merge viene effettuato sulla data e sull'identificativo della cella geografica.
merged_data = pd.merge(
    ozono_data[['LMB3A_IDcu', 'DATA', 'ozono', 'latitude', 'longitude']],
    temperature_data[['LMB3A_IDcu', 'DATA', 'temperatura']],
    on=['LMB3A_IDcu', 'DATA'],
    how='inner'
)

for col in ["ozono", "temperatura"]:

    q_inf = merged_data[col].quantile(0.005)
    q_sup = merged_data[col].quantile(0.995)

    merged_data[col] = merged_data[col].clip(
        lower=q_inf,
        upper=q_sup
    )

# Attenuazione dei valori estremi senza eliminare osservazioni.
# I valori oltre i percentili 0.5% e 99.5% vengono limitati
# per preservare la continuità temporale del dataset.
print("Outliers attenuati con clipping.")

# Normalizzazione delle variabili nell'intervallo [0,1]
# mediante Min-Max Scaling.
scaler = MinMaxScaler()
merged_data[['ozono_normalized', 'temperatura_normalized']] = scaler.fit_transform(merged_data[['ozono', 'temperatura']])

# Calcolo di un indice sintetico ottenuto come somma
# delle due variabili normalizzate.
merged_data['sum_normalized'] = merged_data['ozono_normalized'] + merged_data['temperatura_normalized']

# Esportazione del dataset finale normalizzato.
os.makedirs(output_path, exist_ok=True)
output_file = os.path.join(output_path, 'dati_uniti_normalizzati.csv')
merged_data.to_csv(output_file, index=False)

print(f"File esportato con successo in: {output_file}")

# Funzione per la generazione dei grafici temporali.
# Per ogni data viene rappresentata la media regionale
# calcolata su tutte le celle della griglia.
def save_plot(df, x_col, y_col, title, output_folder, filename):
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

#salvo i grafici separati per ozono e temperatura
save_plot(merged_data, 'DATA', 'ozono_normalized', 'Normalized Ozone Over Time', output_path, 'ozono_normalized_plot.png')
save_plot(merged_data, 'DATA', 'temperatura_normalized', 'Normalized Temperature Over Time', output_path, 'temperatura_normalized_plot.png')