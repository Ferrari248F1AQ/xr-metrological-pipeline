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
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 1",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 2",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 3",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 4",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 5",
        r"D:\Andrea\Risultati Acquisizione Dati\Esecutivi\2_Escrusione Profondità Z\Operatore 6"
    ],

    # Coordinata da analizzare
    "coordinate": "position.z",

    # Titolo e nomi assi
    "plot_title": "Profondità Volante",
    "x_label": "Operatori",
    "y_label": "Profondità Volante [mm]",

    # Salvataggio grafico
    "save_plot": True,
    "output_filename": "Plot Profondità Volante.png",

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
        0: "Near",
        1: "Medium",
        2: "Far"
    },

    "ignore_incomplete_final_sequence": False,

    # =============================================================================
    # STILE GRAFICO
    # =============================================================================
    "marker_style": "o",
    "marker_size": 8,

    # Colori marker
    "medium_marker_color": "blue",
    "near_marker_color": "green",
    "far_marker_color": "red",

    # Colori dei marker delle medie
    "near_mean_marker_color": "darkgreen",
    "medium_mean_marker_color": "blue",
    "far_mean_marker_color": "darkred",

    # Colori degli estremi
    "near_extreme_line_color": "green",
    "far_extreme_line_color": "red",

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
    "show_near_mean_marker": True,
    "show_medium_mean_marker": True,
    "show_far_mean_marker": True,

    # Estremi: niente pallino, solo linea/cap orizzontale
    "show_near_extreme_marker": False,
    "show_far_extreme_marker": False,

    "show_medium_interval": True,
    "show_medium_caps": True,

    "show_near_sigma_segment": True,
    "show_far_sigma_segment": True,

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
    Suddivide i file nelle categorie Near / Medium / Far in base alla loro posizione
    nella sequenza ordinata alfabeticamente.

    Regola:
        indice 0,3,6,... -> Near
        indice 1,4,7,... -> Medium
        indice 2,5,8,... -> Far
    """
    categorized = {
        "Near": [],
        "Medium": [],
        "Far": []
    }

    files_to_process = sorted_json_data

    if ignore_incomplete_final_sequence:
        complete_triplets_count = (len(sorted_json_data) // 3) * 3
        ignored_count = len(sorted_json_data) - complete_triplets_count

        if ignored_count > 0:
            print(
                f"Nota: trovati {len(sorted_json_data)} file. "
                f"Gli ultimi {ignored_count} file non completano una tripletta Near/Medium/Far "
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
    Aggrega tutti i valori validi di una categoria (Near / Medium / Far)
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


def compute_operator_results(near_values, medium_values, far_values):
    """
    Calcola tutte le statistiche richieste per il singolo operatore.
    """
    near_stats = compute_category_results(near_values)
    medium_stats = compute_category_results(medium_values)
    far_stats = compute_category_results(far_values)

    results = {
        "Near": near_stats,
        "Medium": medium_stats,
        "Far": far_stats,
        "Near_extreme": None,
        "Medium_upper": None,
        "Medium_lower": None,
        "Far_extreme": None
    }

    if near_stats["mean"] is not None and near_stats["std"] is not None:
        results["Near_extreme"] = near_stats["mean"] - 2.0 * near_stats["std"]

    if medium_stats["mean"] is not None and medium_stats["std"] is not None:
        results["Medium_upper"] = medium_stats["mean"] + 2.0 * medium_stats["std"]
        results["Medium_lower"] = medium_stats["mean"] - 2.0 * medium_stats["std"]

    if far_stats["mean"] is not None and far_stats["std"] is not None:
        results["Far_extreme"] = far_stats["mean"] + 2.0 * far_stats["std"]

    return results


def print_operator_results(operator_index, operator_results):
    """
    Stampa i risultati statistici del singolo operatore nel formato richiesto.
    """
    near = operator_results["Near"]
    medium = operator_results["Medium"]
    far = operator_results["Far"]

    print(f"Operatore {operator_index}")

    print(f"Campioni acquisiti Near: {near['count']}")
    if near["mean"] is not None:
        print(f"Media Near: {near['mean']:.6f} mm")
        print(f"Deviazione standard Near: {near['std']:.6f} mm")
        print(f"Near -2σ: {operator_results['Near_extreme']:.6f} mm")
    else:
        print("Media Near: N/D")
        print("Deviazione standard Near: N/D")
        print("Near -2σ: N/D")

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

    print(f"Campioni acquisiti Far: {far['count']}")
    if far["mean"] is not None:
        print(f"Media Far: {far['mean']:.6f} mm")
        print(f"Deviazione standard Far: {far['std']:.6f} mm")
        print(f"Far +2σ: {operator_results['Far_extreme']:.6f} mm")
    else:
        print("Media Far: N/D")
        print("Deviazione standard Far: N/D")
        print("Far +2σ: N/D")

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

        for category in ["Near", "Medium", "Far"]:
            mean_val = operator_results[category]["mean"]
            std_val = operator_results[category]["std"]

            if mean_val is not None:
                values_for_limits.append(mean_val)

            if mean_val is not None and std_val is not None:
                values_for_limits.append(mean_val + 2.0 * std_val)
                values_for_limits.append(mean_val - 2.0 * std_val)

        for key in ["Near_extreme", "Medium_upper", "Medium_lower", "Far_extreme"]:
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
    - media Near
    - Near_extreme = media_near - 2σ_near (solo linea orizzontale all'estremo)
    - media Medium
    - intervallo Medium ± 2σ con cap
    - media Far
    - Far_extreme = media_far + 2σ_far (solo linea orizzontale all'estremo)
    - linea verticale continua che unisce le medie Near, Medium e Far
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

        near_mean = operator_results["Near"]["mean"]
        medium_mean = operator_results["Medium"]["mean"]
        far_mean = operator_results["Far"]["mean"]

        near_extreme = operator_results["Near_extreme"]
        medium_upper = operator_results["Medium_upper"]
        medium_lower = operator_results["Medium_lower"]
        far_extreme = operator_results["Far_extreme"]

        # -------------------------------------------------
        # LINEA CONTINUA CHE UNISCE LE MEDIE
        # -------------------------------------------------
        mean_values = []
        if near_mean is not None:
            mean_values.append(near_mean)
        if medium_mean is not None:
            mean_values.append(medium_mean)
        if far_mean is not None:
            mean_values.append(far_mean)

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
        # NEAR: tratto dal -2σ alla media e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_near_sigma_segment"]
            and near_mean is not None
            and near_extreme is not None
        ):
            ax.vlines(
                x,
                near_extreme,
                near_mean,
                color=config["near_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                near_extreme,
                x - cap,
                x + cap,
                color=config["near_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # FAR: tratto dalla media al +2σ e sola linea orizzontale all'estremo
        # -------------------------------------------------
        if (
            config["show_far_sigma_segment"]
            and far_mean is not None
            and far_extreme is not None
        ):
            ax.vlines(
                x,
                far_mean,
                far_extreme,
                color=config["far_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )
            ax.hlines(
                far_extreme,
                x - cap,
                x + cap,
                color=config["far_extreme_line_color"],
                linewidth=config["highlight_line_width"]
            )

        # -------------------------------------------------
        # MARKER MEDIE + VALORI NUMERICI
        # -------------------------------------------------
        x_offset = config["mean_value_label_x_offset"]

        if config["show_near_mean_marker"] and near_mean is not None:
            ax.plot(
                x,
                near_mean,
                marker=config["marker_style"],
                color=config["near_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    near_mean,
                    f"{near_mean:.2f}",
                    color=config["near_mean_marker_color"],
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

        if config["show_far_mean_marker"] and far_mean is not None:
            ax.plot(
                x,
                far_mean,
                marker=config["marker_style"],
                color=config["far_mean_marker_color"],
                markersize=config["marker_size"],
                linestyle="None"
            )

            if config["show_mean_value_labels"]:
                ax.text(
                    x + x_offset,
                    far_mean,
                    f"{far_mean:.2f}",
                    color=config["far_mean_marker_color"],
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
            color=config["near_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Near -2σ"
        ),
        Line2D(
            [0], [0],
            marker=config["marker_style"],
            color="none",
            markerfacecolor=config["near_mean_marker_color"],
            markeredgecolor=config["near_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Near"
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
            markerfacecolor=config["far_mean_marker_color"],
            markeredgecolor=config["far_mean_marker_color"],
            markersize=config["marker_size"],
            label="Media Far"
        ),
        Line2D(
            [0], [0],
            color=config["far_extreme_line_color"],
            linewidth=config["highlight_line_width"],
            label="Far +2σ"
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

        near_values = aggregate_category_values(
            categorized_files["Near"],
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

        far_values = aggregate_category_values(
            categorized_files["Far"],
            config["coordinate"],
            config["translation"],
            convert_to_mm=config["convert_to_mm"],
            unit_scale_factor=config["unit_scale_factor"]
        )

        operator_results = compute_operator_results(
            near_values,
            medium_values,
            far_values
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
            operator_results["Near"]["count"]
            + operator_results["Medium"]["count"]
            + operator_results["Far"]["count"]
        )

    if total_valid_samples == 0:
        print("Nessun dato valido da plottare.")
        return

    plot_multi_operator(all_operator_results, config)


if __name__ == "__main__":
    main(CONFIG)