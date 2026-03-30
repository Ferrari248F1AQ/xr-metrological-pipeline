import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

# =============================================================================
# CONFIGURAZIONE INIZIALE
# =============================================================================
CONFIG = {
    # Cartella dei file JSON
    "data_folder": r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 3",
    
    # Coordinata da analizzare: position.x/y/z o rotation.x/y/z/w
    "coordinate": "position.y",
    
    # Numero di operatori
    "num_operators": 1,
    
    # Titolo e nomi assi
    "plot_title": "Altezza Volante",
    "x_label": "Operatori",
    "y_label": "Altezza Volante [m]",
    
    # Colori e simboli
    "mean_marker": "o",
    "mean_color": "red",
    "std_line_color": "black",
    
    # Salvataggio grafico
    "save_plot": True,
    
    # =============================================================================
    # TRASLAZIONE SISTEMA DI RIFERIMENTO
    # =============================================================================
    # Se vuoi traslare tutti i valori, imposta qui gli offset per X, Y, Z
    "translation": {
        "position.x": 0.0,
        "position.y": 1.35,
        "position.z": 10.0
    },  

    #lunghezza delle linee orizzontali agli estremi della deviazione standard
    "line_cap_width": 0.008,
    "y_margin_ratio": 0.2
}

# =============================================================================
# FUNZIONI DI SUPPORTO
# =============================================================================

def load_json_files(folder_path):
    """Legge tutti i file JSON dalla cartella e ritorna i dati in una lista"""
    folder = Path(folder_path)
    json_files = folder.glob("*.json")
    all_data = []
    for file in json_files:
        with open(file, 'r') as f:
            data = json.load(f)
            all_data.append(data)
    return all_data

def extract_coordinate(json_data, coordinate, translation):
    """
    Estrae i valori della coordinata desiderata da una lista di JSON
    e applica la traslazione se specificata.
    """
    coord_values = []
    key1, key2 = coordinate.split('.')  # Es. "position", "y"
    
    offset = translation.get(coordinate, 0.0)  # Traslazione selezionata
    
    for file_data in json_data:
        for sample in file_data.get("samples", []):
            sw = sample.get("steeringWheel", {})
            if sw.get("transformAvailable", False):
                value = sw.get(key1, {}).get(key2, None)
                if value is not None:
                    coord_values.append(value + offset)
    
    return np.array(coord_values)

def compute_statistics(values):
    """Calcola media e deviazione standard"""
    mean_val = np.mean(values)
    std_val = np.std(values)
    return mean_val, std_val

def plot_simple(values, stats, config):
    """
    Grafico con media e deviazione standard
    """
    mean_val, std_val = stats
    fig, ax = plt.subplots(figsize=(6,8))
    
    # Range Y più ampio con margini
    y_min, y_max = np.min(values), np.max(values)
    y_range = y_max - y_min
    margin = config['y_margin_ratio'] * y_range if y_range > 0 else 1
    ax.set_ylim(y_min - margin, y_max + margin)
    
    # Media
    ax.plot(1, mean_val, config['mean_marker'], color=config['mean_color'], markersize=10, label=f"Media = {mean_val:.4f}")
    
    # Deviazione standard (linea verticale corta) con legenda
    ax.vlines(1, mean_val-std_val, mean_val+std_val, color=config['std_line_color'], linewidth=2, label=f"Dev. Std. = {std_val:.4f}")
    
    # Piccole linee orizzontali agli estremi della deviazione standard
    cap_width = config['line_cap_width']
    ax.hlines([mean_val-std_val, mean_val+std_val], 1-cap_width, 1+cap_width, color=config['std_line_color'], linewidth=2)
        
    # Personalizzazione assi e titolo
    ax.set_xticks([1])
    ax.set_xticklabels([f"Operatore 1"])
    ax.set_xlabel(config['x_label'])
    ax.set_ylabel(config['y_label'])
    ax.set_title(config['plot_title'])
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.5)
    
    # Salvataggio
    if config['save_plot']:
        folder = Path(config['data_folder'])
        save_path = folder / f"plot_{config['coordinate'].replace('.', '_')}.png"
        plt.savefig(save_path)
        print(f"Grafico salvato in: {save_path}")
    
    plt.show()

# =============================================================================
# MAIN
# =============================================================================

def main(config):
    json_data = load_json_files(config['data_folder'])
    if not json_data:
        print("Nessun file JSON trovato nella cartella specificata.")
        return
    
    values = extract_coordinate(json_data, config['coordinate'], config['translation'])
    if len(values) == 0:
        print(f"Nessun valore trovato per la coordinata {config['coordinate']}.")
        return
    
    stats = compute_statistics(values)
    plot_simple(values, stats, config)

if __name__ == "__main__":
    main(CONFIG)