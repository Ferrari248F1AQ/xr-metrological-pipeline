import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# =============================================================================
# CONFIGURAZIONE INIZIALE
# =============================================================================
CONFIG = {

    # Numero operatori
    "num_operators": 6,

    # Cartelle dati operatori
    "operator_folders": [
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 1",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 2",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 3",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 4",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 5",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\1_Escrusione Altezza Y\Operatore 6"
    ],

    # Coordinata da analizzare
    "coordinate": "position.y",

    # Titolo e nomi assi
    "plot_title": "Altezza Volante",
    "x_label": "Operatori",
    "y_label": "Altezza Volante [mm]",

    # Salvataggio grafico
    "save_plot": True,
    "output_filename": "Plot Altezza Volante.png",

    # Conversione unità: valori nei JSON in metri -> output in millimetri
    "convert_to_mm": True,
    "unit_scale_factor": 1000.0,

    # =============================================================================
    # TRASLAZIONE SISTEMA DI RIFERIMENTO
    # =============================================================================
    "translation": {
        "position.x": 0.0,
        "position.y": 1.33,
        "position.z": 0.0,
        "rotation.x": 8.0,
        "rotation.y": 0.0,
        "rotation.z": 0.0
    },

    # =============================================================================
    # ORDINAMENTO FILE E MAPPING SEQUENZA
    # =============================================================================
    "sort_files_alphabetically": True,

    "sequence_mapping": {
        0: "Top",
        1: "Medium",
        2: "Low"
    },

    "ignore_incomplete_final_sequence": False,

    # =============================================================================
    # STILE GRAFICO
    # =============================================================================
    "marker_style": "o",
    "marker_size": 8,

    # Colori marker
    "medium_marker_color": "blue",
    "top_marker_color": "red",
    "low_marker_color": "green",

    # Colori dei marker delle medie
    "top_mean_marker_color": "darkred",
    "medium_mean_marker_color": "blue",
    "low_mean_marker_color": "darkgreen",

    # Colori degli estremi
    "top_extreme_line_color": "red",
    "low_extreme_line_color": "green",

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
    "show_top_mean_marker": True,
    "show_medium_mean_marker": True,
    "show_low_mean_marker": True,

    # Estremi: niente pallino, solo linea/cap orizzontale
    "show_top_extreme_marker": False,
    "show_low_extreme_marker": False,

    "show_medium_interval": True,
    "show_medium_caps": True,

    "show_top_sigma_segment": True,
    "show_low_sigma_segment": True,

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
    Suddivide i file nelle categorie Top / Medium / Low in base alla loro posizione
    nella sequenza ordinata alfabeticamente.

    Regola:
        indice 0,3,6,... -> Top
        indice 1,4,7,... -> Medium
        indice 2,5,8,... -> Low
    """
    categorized = {
        "Top": [],
        "Medium": [],
        "Low": []
    }

    files_to_process = sorted_json_data

    if ignore_incomplete_final_sequence:
        complete_triplets_count = (len(sorted_json_data) // 3) * 3
        ignored_count = len(sorted_json_data) - complete_triplets_count

        if ignored_count > 0:
            print(
                f"Nota: trovati {len(sorted_json_data)} file. "
                f"Gli ultimi {ignored_count} file non completano una tripletta Top/Medium/Low "
                f"e verranno ignorati."
            )

        files_to_process = sorted_json_data[:complete_triplets_count]

    for index, item in enumerate(files_to_process):
        category = sequence_mapping[index % 3]
        categorized[category].append(item)

    return categorized


def extract_values_from_file(json_data, coordinate, translation, convert_to_mm=False, unit_scale_factor=1000.0):
    """
    Estrae i valori della coordinata desiderata da un singolo JSON,
    applica la traslazione se specificata e converte l'unità se richiesto.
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

        subdict = sw.get(key1, {})
        if not isinstance(subdict, dict):
            continue

        value = subdict.get(key2, None)

        if value is None:
            continue

        try:
            corrected_value = float(value) + offset

            if convert_to_mm:
                corrected_value *= unit_scale_factor

            values.append(corrected_value)

        except (TypeError, ValueError):
            continue

    return np.array(values, dtype=float)


def aggregate_category_values(file_list, coordinate, translation, convert_to_mm=False, unit_scale_factor=1000.0):
    """
    Aggrega tutti i valori validi di una categoria (Top / Medium / Low)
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


def compute_operator_results(top_values, medium_values, low_values):
    """
    Calcola tutte le statistiche richieste per il singolo operatore.
    """
    top_stats = compute_category_results(top_values)
    medium_stats = compute_category_results(medium_values)
    low_stats = compute_category_results(low_values)

    results = {
        "Top": top_stats,
        "Medium": medium_stats,
        "Low": low_stats,
        "Top_extreme": None,
        "Medium_upper": None,
        "Medium_lower": None,
        "Low_extreme": None
    }

    if top_stats["mean"] is not None and top_stats["std"] is not None:
        results["Top_extreme"] = top_stats["mean"] + 2.0 * top_stats["std"]

    if medium_stats["mean"] is not None and medium_stats["std"] is not None:
        results["Medium_upper"] = medium_stats["mean"] + 2.0 * medium_stats["std"]
        results["Medium_lower"] = medium_stats["mean"] - 2.0 * medium_stats["std"]

    if low_stats["mean"] is not None and low_stats["std"] is not None:
        results["Low_extreme"] = low_stats["mean"] - 2.0 * low_stats["std"]

    return results


def print_operator_results(operator_index, operator_results):
    """
    Stampa i risultati statistici del singolo operatore nel formato richiesto.
    """
    top = operator_results["Top"]
    medium = operator_results["Medium"]
    low = operator_results["Low"]

    print(f"Operatore {operator_index}")

    print(f"Campioni acquisiti Top: {top['count']}")
    if top["mean"] is not None:
        print(f"Media Top: {top['mean']:.6f} mm")
        print(f"Deviazione standard Top: {top['std']:.6f} mm")
        print(f"Top +2σ: {operator_results['Top_extreme']:.6f} mm")
    else:
        print("Media Top: N/D")
        print("Deviazione standard Top: N/D")
        print("Top +2σ: N/D")

    print()

    print(f"Campioni acquisiti Medium: {medium['count']}")
    if medium["mean"] is not None:
        print(f"Media Medium: {medium['mean']:.6f} mm")
        print(f"Deviazione standard Medium: {medium['std']:.6f} mm")
        print(f"Medium +2σ: {operator_results['Medium_upper']:.6f} mm")
        print(f"Medium -2σ: {operator_results['Medium_lower']:.6f} mm")
    else:
        print("Media Medium: N/D")
        print("Deviazione standard Medium: N/D")
        print("Medium +2σ: N/D")
        print("Medium -2σ: N/D")

    print()

    print(f"Campioni acquisiti Low: {low['count']}")
    if low["mean"] is not None:
        print(f"Media Low: {low['mean']:.6f} mm")
        print(f"Deviazione standard Low: {low['std']:.6f} mm")
        print(f"Low -2σ: {operator_results['Low_extreme']:.6f} mm")
    else:
        print("Media Low: N/D")
        print("Deviazione standard Low: N/D")
        print("Low -2σ: N/D")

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

        for category in ["Top", "Medium", "Low"]:
            mean_val = operator_results[category]["mean"]
            std_val = operator_results[category]["std"]

            if mean_val is not None:
                values_for_limits.append(mean_val)

            if mean_val is not None and std_val is not None:
                values_for_limits.append(mean_val + 2.0 * std_val)
                values_for_limits.append(mean_val - 2.0 * std_val)

        for key in ["Top_extreme", "Medium_upper", "Medium_lower", "Low_extreme"]:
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
    - media Top
    - Top_extreme = media_top + 2σ_top (solo linea orizzontale all'estremo)
    - media Medium
    - intervallo Medium ± 2σ con cap
    - media Low
    - Low_extreme = media_low - 2σ_low (solo linea orizzontale all'estremo)
    - linea verticale continua che unisce le medie Top, Medium e Low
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

        top_mean = operator_results["Top"]["mean"]
        medium_mean = operator_results["Medium"]["mean"]
        low_mean = operator_results["Low"]["mean"]

        top_extreme = operator_results["Top_extreme"]
        medium_upper = operator_results["Medium_upper"]
        medium_lower = operator_results["Medium_lower"]
        low_extreme = operator_results["Low_extreme"]

        # -------------------------------------------------
        # LINEA CONTINUA CHE UNISCE LE MEDIE
        # -------------------------------------------------
        mean_values = []
        if top_mean is not None:
            mean_values.append(top_mean)
        if medium_mean is not None:
            mean_values.append(medium_mean)
        if low_mean is not None:
            mean_values.append(low_mean)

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
        # MEDIUM ± 2σ
        # -------------------------------------------------
        if (
            config["show_medium_interval"]
            and medium_upper is not None
            and medium_lower is not None
        ):
            ax.vlines(
                x,
                medium_lower,
                medium_upper,
                color=config["line_color"],
                linewidth=config["line_width"]
            )

        if (
            config["show_medium_caps"]
            and medium_upper is not None
            and medium_lower is not None
        ):
            ax.hlines(
                [medium_lower, medium_upper],
                x - cap,
                x + cap,
                color=config["line_color"],
                linewidth=config["line_width"]
            )

        # -------------------------------------------------
        # TOP: tratto dalla media al +2σ e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_top_sigma_segment"]
            and top_mean is not None
            and top_extreme is not None
        ):
            ax.vlines(
                x,
                top_mean,
                top_extreme,
                color=config["top_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                top_extreme,
                x - cap,
                x + cap,
                color=config["top_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # LOW: tratto dal -2σ alla media e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_low_sigma_segment"]
            and low_mean is not None
            and low_extreme is not None
        ):
            ax.vlines(
                x,
                low_extreme,
                low_mean,
                color=config["low_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                low_extreme,
                x - cap,
                x + cap,
                color=config["low_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # MARKER MEDIE + VALORI NUMERICI
        # -------------------------------------------------
        x_offset = config["mean_value_label_x_offset"]

        if config["show_top_mean_marker"] and top_mean is not None:
            ax.plot(
                x,
                top_mean,
                marker=config["marker_style"],
                color=config["top_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    top_mean,
                    f"{top_mean:.2f}",
                    color=config["top_mean_marker_color"],
                    fontsize=config["mean_value_label_fontsize"],
                    va="center",
                    ha="left"
                )

        if config["show_medium_mean_marker"] and medium_mean is not None:
            ax.plot(
                x,
                medium_mean,
                marker=config["marker_style"],
                color=config["medium_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    medium_mean,
                    f"{medium_mean:.2f}",
                    color=config["medium_mean_marker_color"],
                    fontsize=config["mean_value_label_fontsize"],
                    va="center",
                    ha="left"
                )

        if config["show_low_mean_marker"] and low_mean is not None:
            ax.plot(
                x,
                low_mean,
                marker=config["marker_style"],
                color=config["low_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    low_mean,
                    f"{low_mean:.2f}",
                    color=config["low_mean_marker_color"],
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
            color=config["top_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Top +2σ"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["top_mean_marker_color"],
            markeredgecolor=config["top_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Top"
        ),
        Line2D(
            [0], [0],
            color=config["line_color"],
            linewidth=config["line_width"],
            label="Medium ±2σ"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["medium_mean_marker_color"],
            markeredgecolor=config["medium_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Medium"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["low_mean_marker_color"],
            markeredgecolor=config["low_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Low"
        ),
        Line2D(
            [0], [0],
            color=config["low_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Low -2σ"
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

        top_values = aggregate_category_values(
            categorized_files["Top"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        medium_values = aggregate_category_values(
            categorized_files["Medium"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        low_values = aggregate_category_values(
            categorized_files["Low"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        operator_results = compute_operator_results(
            top_values,
            medium_values,
            low_values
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
            operator_results["Top"]["count"]
            + operator_results["Medium"]["count"]
            + operator_results["Low"]["count"]
        )

    if total_valid_samples == 0:
        print("Nessun dato valido da plottare.")
        return

    plot_multi_operator(all_operator_results, config)


if __name__ == "__main__":
    main(CONFIG)