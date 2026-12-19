# ==============================================================================
# PROGETTO DI TESI
#
# Analisi della relazione tra alte temperature, elevate concentrazioni
# di ozono ed emergenze cardiovascolari in Lombardia.
#
# FASE 3: "Peaks Calculator"
# Identifica i giorni di picco nelle serie giornaliere di emergenze AREU per
# ciascuna cella della griglia, confrontando i casi con un percentile mobile
# centrato su una finestra di 30 giorni.
#
# INPUT:
#   • dati_AREU_adattati_griglia.csv
#
# OUTPUT:
#   • AREU_completo_<p>percentile.csv
#   • Picchi_AREU_tutti_percentili.csv (tutti i giorni di picco su tutti i P)
#   • Grafico_cella_<id_cella>_P<p>.png (serie temporale, soglia e picchi)
# ==============================================================================

# Importo le librerie necessarie
import pandas as pd # Per la gestione dei dati in formato tabellare
import matplotlib.pyplot as plt # Per la creazione dei grafici
import matplotlib.dates as mdates # Per la personalizzazione degli assi temporali nei grafici
import os # Per la gestione dei percorsi dei file

# Definizione dei percorsi dei file in input e output
input_dati ="/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/01.AREU adattati alla grigllia/dati_AREU_adattati_griglia.csv"
output_path = "/Users/lucavergani/Library/CloudStorage/OneDrive-PolitecnicodiMilano/Pycharm/03. AREU picchi"

# Leggo i dati dal file CSV
global_data = pd.read_csv(input_dati)

# Converto la colonna 'DATA' in formato datetime per poterla usare come variabile temporale
global_data['DATA'] = pd.to_datetime(global_data['DATA'])

# Inizializzo una lista vuota per memorizzare i dati dei giorni di picco per ogni zona
picchi_locali = []
dati_completi = []

# Indico le soglie percentili di interesse per l'analisi: 75, 80, 85 e poi ogni intero da 90 a 99
percentili = [75, 80, 85, 90] + list(range(91, 100))
tutti_picchi = []
# Nel progetto si sono studiati i percentili dal 90° al 99°, procedendo con passo 1
# Nel progetto si sono studiati i percentili dal 75° al 90°, procedendo con passo 5

for p in percentili:
    # Raccolgo picchi e serie complete di tutte le celle per il percentile corrente p
    picchi_locali = []
    dati_completi = []
    # Raggruppo i dati in base a 'id_cella', ovvero per zona della griglia
    for id_cella, zona_data in global_data.groupby('id_cella'):
        # Ordino i dati cronologicamente per ogni zona per applicare la finestra mobile
        zona_data = zona_data.sort_values(by='DATA').reset_index(drop=True)
        # Calcolo il valore del percentile specificato dall'utente per una finestra mobile
        # di 30 giorni, per adattare la soglia alla stagionalità locale della cella.
        zona_data['percentile_p'] = zona_data['casi'].rolling(window=30, center=True, min_periods=7).quantile(p / 100)
        # Identifico i giorni in cui il numero di casi supera strettamente il valore della soglia mobile
        zona_data['picco'] = zona_data['casi'] > zona_data['percentile_p']
        # Aggiungo alla lista solo i giorni in cui si è verificato un picco
        picchi_locali.append(zona_data[zona_data['picco']])
        dati_completi.append(zona_data)
        # Creo un grafico per visualizzare, nel tempo, il numero di casi e il percentile per ogni zona
        plt.figure(figsize=(12, 6)) # Imposto la dimensione della figura
        # Traccio la serie temporale delle emergenze e del percentile
        plt.plot(zona_data['DATA'], zona_data['casi'], label=f'Segnale sanitario', linewidth=1)
        plt.plot(zona_data['DATA'], zona_data['percentile_p'], label=f'{p}° percentile', linestyle='--', color='orange')
        plt.scatter(
            zona_data['DATA'][zona_data['picco']], # Date dei picchi
            zona_data['casi'][zona_data['picco']], # Valori corrispondenti ai picchi
            color='red', label='Picchi', zorder=5 # Evidenzio i picchi in rosso
        )
        # Personalizzo l'asse x temporale con etichette trimestrali ruotate, per mostrare le date in formato leggibile

        ax = plt.gca() # Ottengo l'asse corrente
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m')) # Mostro anno e mese (es. "2015-01")
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)) # Etichette ogni 3 mesi
        plt.xticks(rotation=45, ha='right') # Ruoto le etichette di 45° per maggiore leggibilità

        # Aggiungo il titolo, le etichette e la legenda al grafico

        plt.title(f'Andamento temporale dei casi per la zona {id_cella}')
        plt.xlabel('Tempo')
        plt.ylabel('Numero di emergenze')
        plt.legend()
        plt.grid()
        plt.tight_layout() # Ottimizza lo spazio nel grafico
        nome_file = os.path.join(
            output_path,
            f"Grafico_cella_{id_cella}_P{p}.png"
        )
        plt.savefig(nome_file)
        plt.close()

    # Unisco i dati dei picchi di tutte le zone in un unico DataFrame
    picchi_locali = pd.concat(picchi_locali, ignore_index=True)
    picchi_locali["percentile"] = p
    tutti_picchi.append(picchi_locali)
    print(f"Percentile {p}: trovati {len(picchi_locali)} picchi")
    # Salvo la serie completa per il percentile p
    dati_completi = pd.concat(
        dati_completi,
        ignore_index=True
    )
    output_csv_completo = os.path.join(
        output_path,
        f"AREU_completo_{p}percentile.csv"
    )
    dati_completi.to_csv(
        output_csv_completo,
        index=False
    )
# Concateno tutti i picchi rilevati su tutti i percentili ed esporto il CSV riepilogativo
tutti_picchi = pd.concat(
    tutti_picchi,
    ignore_index=True
)
# Salvo i dati dei picchi in un file CSV, aggiungendo il percentile nel nome del file
output_csv = os.path.join(
    output_path,
    "Picchi_AREU_tutti_percentili.csv"
)
tutti_picchi.to_csv(
    output_csv,
    index=False
)

print(f"\nFile CSV salvato con successo in: {output_csv}")
# Calcolo e stampo il numero totale di picchi trovati

num_picchi = len(tutti_picchi)
print(f"\nNumero totale di picchi salvati: {num_picchi}")
