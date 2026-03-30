import json
import os

# --------------------------------------------------------
# CONFIGURAZIONE UTENTE
# --------------------------------------------------------
# Inserisci qui il nome del tuo JSON
json_file = "pose_trajectory_20251203_094629.json"

# La cartella nella quale verranno salvati i 5 file di punti
output_folder = "catia_points"
# --------------------------------------------------------


# 1. Carica il JSON
print(f"Carico il file JSON: {json_file}")

with open(json_file, "r") as f:
    data = json.load(f)

samples = data["samples"]
dt = data.get("sampleIntervalSeconds", None)

# 5 oggetti che vogliamo estrarre
objects = [
    ("head", "head_points.txt"),
    ("leftController", "leftController_points.txt"),
    ("rightController", "rightController_points.txt"),
    ("leftEye", "leftEye_points.txt"),
    ("rightEye", "rightEye_points.txt"),
]

# Crea la cartella di output se non esiste
os.makedirs(output_folder, exist_ok=True)

# 2. Estrazione punti per ogni oggetto
for obj_key, filename in objects:
    out_path = os.path.join(output_folder, filename)

    with open(out_path, "w") as out:
        out.write("index;time_s;X_mm;Y_mm;Z_mm\n")

        for i, sample in enumerate(samples):
            obj_data = sample.get(obj_key, None)
            if not obj_data or not obj_data.get("available", False):
                continue

            pos = obj_data["position"]

            # Convertiamo Unity (metri) → CATIA (millimetri)
            x_mm = pos["x"] * 1000.0
            y_mm = pos["y"] * 1000.0
            z_mm = pos["z"] * 1000.0

            # Tempo
            if dt is not None:
                t = i * dt
            else:
                t = float(i)

            out.write(f"{i};{t:.6f};{x_mm:.3f};{y_mm:.3f};{z_mm:.3f}\n")

    print(f"✔ Creato il file: {out_path}")

print("\nTutto fatto! I file sono nella cartella:", output_folder)
