import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import math

# =============================================================================
# CONFIGURAZIONE INIZIALE
# =============================================================================
CONFIG = {

    # Numero operatori
    "num_operators": 6,

    # Cartelle dati operatori
    "operator_folders": [
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 1",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 2",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 3",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 4",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 5",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\3_Inclinazione ROT.X\Operatore 6"
    ],

    # Coordinata da analizzare
    # ATTENZIONE: qui rotation.x indica che vogliamo l'angolo di Eulero X [°]
    # ricavato dal quaternione presente nel JSON.
    "coordinate": "rotation.x",

    # Titolo e nomi assi
    "plot_title": "Inclinazione Volante",
    "x_label": "Operatori",
    "y_label": "Rotazione X Volante [°]",

    # Salvataggio grafico
    "save_plot": True,
    "output_filename": "Plot Inclinazione Volante.png",

    # Per la rotazione in gradi non serve conversione metri -> millimetri
    "convert_to_mm": False,
    "unit_scale_factor": 1.0,

    # =============================================================================
    # TRASLAZIONE SISTEMA DI RIFERIMENTO
    # =============================================================================
    # Per la rotazione, questi offset vengono applicati DOPO la conversione
    # del quaternione in angoli di Eulero, quindi sono da intendersi in gradi.
    "translation": {
        "position.x": 0.0,
        "position.y": 1.33,
        "position.z": 0.0,
        "rotation.x": 0.0,
        "rotation.y": 0.0,
        "rotation.z": 0.0
    },

    # =============================================================================
    # ORDINAMENTO FILE E MAPPING SEQUENZA
    # =============================================================================
    "sort_files_alphabetically": True,

    "sequence_mapping": {
        0: "Incl. Negativa",
        1: "Incl. Comfort",
        2: "Incl. Positiva"
    },

    "ignore_incomplete_final_sequence": False,

    # =============================================================================
    # STILE GRAFICO
    # =============================================================================
    "marker_style": "o",
    "marker_size": 8,

    # Colori marker
    "comfort_marker_color": "blue",
    "positive_marker_color": "red",
    "negative_marker_color": "green",

    # Colori dei marker delle medie
    "positive_mean_marker_color": "darkred",
    "comfort_mean_marker_color": "blue",
    "negative_mean_marker_color": "darkgreen",

    # Colori degli estremi
    "positive_extreme_line_color": "red",
    "negative_extreme_line_color": "green",

    # Linea continua che unisce le tre medie
    "mean_connection_line_color": "black",
    "mean_connection_line_width": 1.8,
    "mean_connection_line_style": "-",

    # Linee principali
    "line_color": "black",
    "line_width": 2.0,
    "highlight_line_width": 2.2,
    "cap_width": 0.10,

    # Margine asse Y
    "y_margin_ratio": 0.15,

    # Griglia
    "show_grid": True,
    "grid_linestyle": "--",
    "grid_alpha": 0.5,

    # =============================================================================
    # VISIBILITA' ELEMENTI GRAFICI
    # =============================================================================
    "show_positive_mean_marker": True,
    "show_comfort_mean_marker": True,
    "show_negative_mean_marker": True,

    # Estremi: niente pallino, solo linea/cap orizzontale
    "show_positive_extreme_marker": False,
    "show_negative_extreme_marker": False,

    "show_comfort_interval": True,
    "show_comfort_caps": True,

    "show_positive_sigma_segment": True,
    "show_negative_sigma_segment": True,

    "show_mean_connection_line": True,
    "show_legend": True,

    # =============================================================================
    # ETICHETTE NUMERICHE ACCANTO AI MARKER
    # =============================================================================
    "show_mean_value_labels": True,
    "mean_value_label_x_offset": 0.04,
    "mean_value_label_fontsize": 9
}


# =============================================================================
# FUNZIONI DI SUPPORTO
# =============================================================================

def load_sorted_json_files(folder_path, sort_alphabetically=True):
    """
    Legge tutti i file JSON dalla cartella, li ordina e ritorna una lista di tuple:
    [(path_file, json_data), ...]
    """
    folder = Path(folder_path)

    if not folder.exists():
        print(f"ATTENZIONE: cartella non trovata -> {folder}")
        return []

    json_files = list(folder.glob("*.json"))

    if sort_alphabetically:
        json_files = sorted(json_files, key=lambda p: p.name)

    all_data = []

    for file_path in json_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                all_data.append((file_path, data))
        except Exception as e:
            print(f"ATTENZIONE: impossibile leggere il file {file_path.name}: {e}")

    return all_data


def split_files_by_category(sorted_json_data, sequence_mapping, ignore_incomplete_final_sequence=False):
    """
    Suddivide i file nelle categorie Incl. Negativa / Incl. Comfort / Incl. Positiva
    in base alla loro posizione nella sequenza ordinata alfabeticamente.

    Regola:
        indice 0,3,6,... -> Incl. Negativa
        indice 1,4,7,... -> Incl. Comfort
        indice 2,5,8,... -> Incl. Positiva
    """
    categorized = {
        "Incl. Negativa": [],
        "Incl. Comfort": [],
        "Incl. Positiva": []
    }

    files_to_process = sorted_json_data

    if ignore_incomplete_final_sequence:
        complete_triplets_count = (len(sorted_json_data) // 3) * 3
        ignored_count = len(sorted_json_data) - complete_triplets_count

        if ignored_count > 0:
            print(
                f"Nota: trovati {len(sorted_json_data)} file. "
                f"Gli ultimi {ignored_count} file non completano una tripletta "
                f"Incl. Negativa/Incl. Comfort/Incl. Positiva e verranno ignorati."
            )

        files_to_process = sorted_json_data[:complete_triplets_count]

    for index, item in enumerate(files_to_process):
        category = sequence_mapping[index % 3]
        categorized[category].append(item)

    return categorized


def quaternion_to_euler_degrees(x, y, z, w):
    """
    Converte un quaternione in angoli di Eulero [°].

    Restituisce:
        {
            "x": ...,
            "y": ...,
            "z": ...
        }

    Nota:
    questa conversione usa le formule standard roll-pitch-yaw.
    Per rotazioni principalmente attorno all'asse X, il valore di x
    rappresenta correttamente l'angolo cercato in gradi.
    """
    # Rotazione asse X
    sinr_cosp = 2.0 * (w * x + y * z)
    cosr_cosp = 1.0 - 2.0 * (x * x + y * y)
    euler_x = math.degrees(math.atan2(sinr_cosp, cosr_cosp))

    # Rotazione asse Y
    sinp = 2.0 * (w * y - z * x)
    if abs(sinp) >= 1.0:
        euler_y = math.degrees(math.copysign(math.pi / 2.0, sinp))
    else:
        euler_y = math.degrees(math.asin(sinp))

    # Rotazione asse Z
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    euler_z = math.degrees(math.atan2(siny_cosp, cosy_cosp))

    return {
        "x": euler_x,
        "y": euler_y,
        "z": euler_z
    }


def extract_values_from_file(json_data, coordinate, translation, convert_to_mm=False, unit_scale_factor=1000.0):
    """
    Estrae i valori della coordinata desiderata da un singolo JSON,
    applica la traslazione se specificata e converte l'unità se richiesto.

    CASI GESTITI:
    - position.x / y / z -> lettura diretta
    - rotation.x / y / z -> conversione del quaternione in angoli di Eulero [°]
    """
    values = []

    try:
        key1, key2 = coordinate.split(".")
    except ValueError:
        print(f"ERRORE: coordinata non valida -> {coordinate}")
        return np.array(values, dtype=float)

    offset = translation.get(coordinate, 0.0)

    for sample in json_data.get("samples", []):
        sw = sample.get("steeringWheel", {})

        if not sw.get("transformAvailable", False):
            continue

        try:
            # -------------------------------------------------
            # CASO POSITION
            # -------------------------------------------------
            if key1 == "position":
                subdict = sw.get("position", {})
                if not isinstance(subdict, dict):
                    continue

                value = subdict.get(key2, None)
                if value is None:
                    continue

                corrected_value = float(value) + offset

                if convert_to_mm:
                    corrected_value *= unit_scale_factor

                values.append(corrected_value)

            # -------------------------------------------------
            # CASO ROTATION: il JSON contiene un quaternione
            # -------------------------------------------------
            elif key1 == "rotation":
                quat = sw.get("rotation", {})
                if not isinstance(quat, dict):
                    continue

                qx = quat.get("x", None)
                qy = quat.get("y", None)
                qz = quat.get("z", None)
                qw = quat.get("w", None)

                if None in (qx, qy, qz, qw):
                    continue

                qx = float(qx)
                qy = float(qy)
                qz = float(qz)
                qw = float(qw)

                euler_deg = quaternion_to_euler_degrees(qx, qy, qz, qw)

                if key2 not in euler_deg:
                    continue

                corrected_value = float(euler_deg[key2]) + offset

                if convert_to_mm:
                    corrected_value *= unit_scale_factor

                values.append(corrected_value)

            else:
                continue

        except (TypeError, ValueError):
            continue

    return np.array(values, dtype=float)


def aggregate_category_values(file_list, coordinate, translation, convert_to_mm=False, unit_scale_factor=1000.0):
    """
    Aggrega tutti i valori validi di una categoria
    provenienti da tutti i file assegnati a quella categoria.
    """
    aggregated_values = []

    for file_path, json_data in file_list:
        file_values = extract_values_from_file(
            json_data,
            coordinate,
            translation,
            convert_to_mm=convert_to_mm,
            unit_scale_factor=unit_scale_factor
        )

        if len(file_values) > 0:
            aggregated_values.extend(file_values.tolist())

    return np.array(aggregated_values, dtype=float)


def compute_statistics(values):
    """Calcola media e deviazione standard."""
    if len(values) == 0:
        return None, None

    mean_val = float(np.mean(values))
    std_val = float(np.std(values))
    return mean_val, std_val


def compute_category_results(values):
    """
    Calcola statistiche base per una categoria.
    """
    mean_val, std_val = compute_statistics(values)

    return {
        "count": len(values),
        "mean": mean_val,
        "std": std_val
    }


def compute_operator_results(negative_values, comfort_values, positive_values):
    """
    Calcola tutte le statistiche richieste per il singolo operatore.
    """
    negative_stats = compute_category_results(negative_values)
    comfort_stats = compute_category_results(comfort_values)
    positive_stats = compute_category_results(positive_values)

    results = {
        "Incl. Negativa": negative_stats,
        "Incl. Comfort": comfort_stats,
        "Incl. Positiva": positive_stats,
        "Negative_extreme": None,
        "Comfort_upper": None,
        "Comfort_lower": None,
        "Positive_extreme": None
    }

    if negative_stats["mean"] is not None and negative_stats["std"] is not None:
        results["Negative_extreme"] = negative_stats["mean"] - 2.0 * negative_stats["std"]

    if comfort_stats["mean"] is not None and comfort_stats["std"] is not None:
        results["Comfort_upper"] = comfort_stats["mean"] + 2.0 * comfort_stats["std"]
        results["Comfort_lower"] = comfort_stats["mean"] - 2.0 * comfort_stats["std"]

    if positive_stats["mean"] is not None and positive_stats["std"] is not None:
        results["Positive_extreme"] = positive_stats["mean"] + 2.0 * positive_stats["std"]

    return results


def print_operator_results(operator_index, operator_results):
    """
    Stampa i risultati statistici del singolo operatore nel formato richiesto.
    """
    negative = operator_results["Incl. Negativa"]
    comfort = operator_results["Incl. Comfort"]
    positive = operator_results["Incl. Positiva"]

    print(f"Operatore {operator_index}")

    print(f"Campioni acquisiti Incl. Negativa: {negative['count']}")
    if negative["mean"] is not None:
        print(f"Media Incl. Negativa: {negative['mean']:.6f} °")
        print(f"Deviazione standard Incl. Negativa: {negative['std']:.6f} °")
        print(f"Incl. Negativa -2σ: {operator_results['Negative_extreme']:.6f} °")
    else:
        print("Media Incl. Negativa: N/D")
        print("Deviazione standard Incl. Negativa: N/D")
        print("Incl. Negativa -2σ: N/D")

    print()

    print(f"Campioni acquisiti Incl. Comfort: {comfort['count']}")
    if comfort["mean"] is not None:
        print(f"Media Incl. Comfort: {comfort['mean']:.6f} °")
        print(f"Deviazione standard Incl. Comfort: {comfort['std']:.6f} °")
        print(f"Incl. Comfort +2σ: {operator_results['Comfort_upper']:.6f} °")
        print(f"Incl. Comfort -2σ: {operator_results['Comfort_lower']:.6f} °")
    else:
        print("Media Incl. Comfort: N/D")
        print("Deviazione standard Incl. Comfort: N/D")
        print("Incl. Comfort +2σ: N/D")
        print("Incl. Comfort -2σ: N/D")

    print()

    print(f"Campioni acquisiti Incl. Positiva: {positive['count']}")
    if positive["mean"] is not None:
        print(f"Media Incl. Positiva: {positive['mean']:.6f} °")
        print(f"Deviazione standard Incl. Positiva: {positive['std']:.6f} °")
        print(f"Incl. Positiva +2σ: {operator_results['Positive_extreme']:.6f} °")
    else:
        print("Media Incl. Positiva: N/D")
        print("Deviazione standard Incl. Positiva: N/D")
        print("Incl. Positiva +2σ: N/D")

    print("-" * 60)


def compute_global_plot_limits(all_operator_results, config):
    """
    Calcola i limiti globali dell'asse Y usando tutti i valori significativi
    di tutti gli operatori.
    """
    values_for_limits = []

    for operator_results in all_operator_results:
        if operator_results is None:
            continue

        for category in ["Incl. Negativa", "Incl. Comfort", "Incl. Positiva"]:
            mean_val = operator_results[category]["mean"]
            std_val = operator_results[category]["std"]

            if mean_val is not None:
                values_for_limits.append(mean_val)

            if mean_val is not None and std_val is not None:
                values_for_limits.append(mean_val + 2.0 * std_val)
                values_for_limits.append(mean_val - 2.0 * std_val)

        for key in ["Negative_extreme", "Comfort_upper", "Comfort_lower", "Positive_extreme"]:
            value = operator_results.get(key)
            if value is not None:
                values_for_limits.append(value)

    if not values_for_limits:
        return -1.0, 1.0

    y_min = min(values_for_limits)
    y_max = max(values_for_limits)

    y_range = y_max - y_min
    margin = config["y_margin_ratio"] * y_range if y_range > 0 else 1.0

    return y_min - margin, y_max + margin


# =============================================================================
# GRAFICO MULTI-OPERATORE
# =============================================================================

def plot_multi_operator(all_operator_results, config):
    """
    Genera un unico grafico contenente tutti gli operatori.

    Per ciascun operatore mostra:
    - media Incl. Negativa
    - Negative_extreme = media_negativa - 2σ_negativa (solo linea orizzontale all'estremo)
    - media Incl. Comfort
    - intervallo Incl. Comfort ± 2σ con cap
    - media Incl. Positiva
    - Positive_extreme = media_positiva + 2σ_positiva (solo linea orizzontale all'estremo)
    - linea verticale continua che unisce le medie
    """
    valid_results = [res for res in all_operator_results if res is not None]

    if not valid_results:
        print("Nessun dato valido da plottare.")
        return

    fig, ax = plt.subplots(figsize=(10, 8))

    y_min, y_max = compute_global_plot_limits(all_operator_results, config)
    ax.set_ylim(y_min, y_max)

    cap = config["cap_width"]

    x_positions = []
    x_labels = []

    for i, operator_results in enumerate(all_operator_results):
        if operator_results is None:
            continue

        x = i + 1
        x_positions.append(x)
        x_labels.append(f"Operatore {i+1}")

        negative_mean = operator_results["Incl. Negativa"]["mean"]
        comfort_mean = operator_results["Incl. Comfort"]["mean"]
        positive_mean = operator_results["Incl. Positiva"]["mean"]

        negative_extreme = operator_results["Negative_extreme"]
        comfort_upper = operator_results["Comfort_upper"]
        comfort_lower = operator_results["Comfort_lower"]
        positive_extreme = operator_results["Positive_extreme"]

        # -------------------------------------------------
        # LINEA CONTINUA CHE UNISCE LE MEDIE
        # -------------------------------------------------
        mean_values = []
        if negative_mean is not None:
            mean_values.append(negative_mean)
        if comfort_mean is not None:
            mean_values.append(comfort_mean)
        if positive_mean is not None:
            mean_values.append(positive_mean)

        if config["show_mean_connection_line"] and len(mean_values) >= 2:
            ax.vlines(
                x,
                min(mean_values),
                max(mean_values),
                color=config["mean_connection_line_color"],
                linewidth=config["mean_connection_line_width"],
                linestyles=config["mean_connection_line_style"]
            )

        # -------------------------------------------------
        # COMFORT ± 2σ
        # -------------------------------------------------
        if (
            config["show_comfort_interval"]
            and comfort_upper is not None
            and comfort_lower is not None
        ):
            ax.vlines(
                x,
                comfort_lower,
                comfort_upper,
                color=config["line_color"],
                linewidth=config["line_width"]
            )

        if (
            config["show_comfort_caps"]
            and comfort_upper is not None
            and comfort_lower is not None
        ):
            ax.hlines(
                [comfort_lower, comfort_upper],
                x - cap,
                x + cap,
                color=config["line_color"],
                linewidth=config["line_width"]
            )

        # -------------------------------------------------
        # INCL. POSITIVA: tratto dalla media al +2σ e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_positive_sigma_segment"]
            and positive_mean is not None
            and positive_extreme is not None
        ):
            ax.vlines(
                x,
                positive_mean,
                positive_extreme,
                color=config["positive_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                positive_extreme,
                x - cap,
                x + cap,
                color=config["positive_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # INCL. NEGATIVA: tratto dal -2σ alla media e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_negative_sigma_segment"]
            and negative_mean is not None
            and negative_extreme is not None
        ):
            ax.vlines(
                x,
                negative_extreme,
                negative_mean,
                color=config["negative_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                negative_extreme,
                x - cap,
                x + cap,
                color=config["negative_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # MARKER MEDIE + VALORI NUMERICI
        # -------------------------------------------------
        x_offset = config["mean_value_label_x_offset"]

        if config["show_negative_mean_marker"] and negative_mean is not None:
            ax.plot(
                x,
                negative_mean,
                marker=config["marker_style"],
                color=config["negative_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    negative_mean,
                    f"{negative_mean:.2f}",
                    color=config["negative_mean_marker_color"],
                    fontsize=config["mean_value_label_fontsize"],
                    va="center",
                    ha="left"
                )

        if config["show_comfort_mean_marker"] and comfort_mean is not None:
            ax.plot(
                x,
                comfort_mean,
                marker=config["marker_style"],
                color=config["comfort_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    comfort_mean,
                    f"{comfort_mean:.2f}",
                    color=config["comfort_mean_marker_color"],
                    fontsize=config["mean_value_label_fontsize"],
                    va="center",
                    ha="left"
                )

        if config["show_positive_mean_marker"] and positive_mean is not None:
            ax.plot(
                x,
                positive_mean,
                marker=config["marker_style"],
                color=config["positive_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    positive_mean,
                    f"{positive_mean:.2f}",
                    color=config["positive_mean_marker_color"],
                    fontsize=config["mean_value_label_fontsize"],
                    va="center",
                    ha="left"
                )

    # -------------------------------------------------
    # LEGENDA STILE GENERALE
    # -------------------------------------------------
    style_handles = [
        Line2D(
            [0], [0],
            color=config["negative_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Incl. Negativa -2σ"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["negative_mean_marker_color"],
            markeredgecolor=config["negative_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Incl. Negativa"
        ),
        Line2D(
            [0], [0],
            color=config["line_color"],
            linewidth=config["line_width"],
            label="Incl. Comfort ±2σ"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["comfort_mean_marker_color"],
            markeredgecolor=config["comfort_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Incl. Comfort"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["positive_mean_marker_color"],
            markeredgecolor=config["positive_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Incl. Positiva"
        ),
        Line2D(
            [0], [0],
            color=config["positive_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Incl. Positiva +2σ"
        )
    ]

    # -------------------------------------------------
    # ASSE X
    # -------------------------------------------------
    ax.set_xticks(x_positions)
    ax.set_xticklabels(x_labels)

    # -------------------------------------------------
    # TITOLI
    # -------------------------------------------------
    ax.set_xlabel(config["x_label"])
    ax.set_ylabel(config["y_label"])
    ax.set_title(config["plot_title"])

    if config["show_grid"]:
        ax.grid(True, linestyle=config["grid_linestyle"], alpha=config["grid_alpha"])

    # -------------------------------------------------
    # LEGENDA
    # -------------------------------------------------
    if config["show_legend"]:
        ax.legend(
            handles=style_handles,
            loc="upper left",
            bbox_to_anchor=(1.02, 1.0),
            borderaxespad=0.0,
            title="Elementi grafico"
        )

    plt.tight_layout()

    # -------------------------------------------------
    # SALVATAGGIO
    # -------------------------------------------------
    if config["save_plot"]:
        save_path = Path.cwd() / config["output_filename"]
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        print(f"Grafico salvato in: {save_path}")

    plt.show()


# =============================================================================
# MAIN
# =============================================================================

def main(config):
    num_ops = config["num_operators"]
    folders = config["operator_folders"]

    # -------------------------------------------------
    # CONTROLLO COERENZA CONFIG
    # -------------------------------------------------
    if len(folders) != num_ops:
        print("ERRORE: numero cartelle operatori diverso da num_operators")
        return

    print("\n================ RISULTATI STATISTICI ================\n")

    all_operator_results = []

    # -------------------------------------------------
    # ELABORAZIONE OPERATORI
    # -------------------------------------------------
    for i in range(num_ops):
        operator_index = i + 1
        folder = folders[i]

        sorted_json_data = load_sorted_json_files(
            folder,
            sort_alphabetically=config["sort_files_alphabetically"]
        )

        if not sorted_json_data:
            print(f"ATTENZIONE: nessun JSON valido trovato per Operatore {operator_index}")
            print("-" * 60)
            all_operator_results.append(None)
            continue

        categorized_files = split_files_by_category(
            sorted_json_data,
            config["sequence_mapping"],
            ignore_incomplete_final_sequence=config["ignore_incomplete_final_sequence"]
        )

        negative_values = aggregate_category_values(
            categorized_files["Incl. Negativa"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        comfort_values = aggregate_category_values(
            categorized_files["Incl. Comfort"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        positive_values = aggregate_category_values(
            categorized_files["Incl. Positiva"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        operator_results = compute_operator_results(
            negative_values,
            comfort_values,
            positive_values
        )

        print_operator_results(operator_index, operator_results)
        all_operator_results.append(operator_results)

    print("======================================================\n")

    # -------------------------------------------------
    # PLOT UNICO CON TUTTI GLI OPERATORI
    # -------------------------------------------------
    total_valid_samples = 0
    for operator_results in all_operator_results:
        if operator_results is None:
            continue

        total_valid_samples += (
            operator_results["Incl. Negativa"]["count"]
            + operator_results["Incl. Comfort"]["count"]
            + operator_results["Incl. Positiva"]["count"]
        )

    if total_valid_samples == 0:
        print("Nessun dato valido da plottare.")
        return

    plot_multi_operator(all_operator_results, config)


if __name__ == "__main__":
    main(CONFIG)