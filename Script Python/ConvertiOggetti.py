import json
import os
from datetime import datetime, timezone

# --------------------------------------------------------
# CONFIGURAZIONE UTENTE
# --------------------------------------------------------
# Inserisci qui il nome del tuo JSON (quello degli oggetti: volante/leva)
json_file = "objects_trajectory_20251128_151828.json"

# La cartella nella quale verrà salvato il file di punti
output_folder = "catia_points"
# --------------------------------------------------------


def parse_iso_utc(ts: str):
    """
    Parsea timestamp tipo '2025-11-28T15:18:25.1414550Z'
    (il JSON ha il suffisso Z e può avere 7 cifre di frazioni).
    """
    if not ts:
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1]

    # Riduci/normalizza le frazioni a microsecondi (max 6 cifre) per datetime
    if "." in s:
        head, frac = s.split(".", 1)
        frac = "".join([c for c in frac if c.isdigit()])
        frac = (frac + "000000")[:6]
        s = f"{head}.{frac}"
        fmt = "%Y-%m-%dT%H:%M:%S.%f"
    else:
        fmt = "%Y-%m-%dT%H:%M:%S"

    dt = datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
    return dt


# 1. Carica il JSON
print(f"Carico il file JSON: {json_file}")

with open(json_file, "r", encoding="utf-8") as f:
    data = json.load(f)

samples = data["samples"]

# dt: prova a leggerlo se esiste, altrimenti lo ricostruisce dai timestamp
dt = data.get("sampleIntervalSeconds", None)

if dt is None:
    # ricostruzione da timestampUtcIso (se presente nei sample)
    times = []
    for s in samples:
        ts = s.get("timestampUtcIso", None)
        d = parse_iso_utc(ts) if isinstance(ts, str) else None
        if d is not None:
            times.append(d)

    if len(times) >= 2:
        # median delle differenze tra campioni (robusto)
        deltas = []
        for i in range(1, len(times)):
            deltas.append((times[i] - times[i - 1]).total_seconds())
        deltas_sorted = sorted(deltas)
        mid = len(deltas_sorted) // 2
        dt = deltas_sorted[mid] if len(deltas_sorted) % 2 == 1 else 0.5 * (deltas_sorted[mid - 1] + deltas_sorted[mid])
    else:
        dt = None

# Oggetti che vogliamo estrarre (QUI: solo volante)
objects = [
    ("steeringWheel", "steeringWheel_points.txt"),
]

# Crea la cartella di output se non esiste
os.makedirs(output_folder, exist_ok=True)

# 2. Estrazione punti per ogni oggetto
for obj_key, filename in objects:
    out_path = os.path.join(output_folder, filename)

    with open(out_path, "w", encoding="utf-8") as out:
        # FORMATO identico al tuo esempio
        out.write("index;time_s;X_mm;Y_mm;Z_mm\n")

        for i, sample in enumerate(samples):
            obj_data = sample.get(obj_key, None)

            # Nel JSON oggetti: uso transformAvailable + position
            if not obj_data or not obj_data.get("transformAvailable", False):
                continue

            pos = obj_data.get("position", None)
            if not isinstance(pos, dict) or not all(k in pos for k in ("x", "y", "z")):
                continue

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
