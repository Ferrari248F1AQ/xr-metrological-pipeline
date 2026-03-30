import os

# ---------------- CONFIG ----------------
input_txt = "steeringWheel_points.txt"   # il tuo file
output_txt = "steeringWheel_points_unique.txt"
# Se vuoi considerare "uguali" anche punti quasi uguali (rumore), aumenta tolleranza:
tolleranza_mm = 0.0  # 0.0 = identici perfetti
# ----------------------------------------


def parse_line(line: str):
    # atteso: index;time_s;X_mm;Y_mm;Z_mm
    parts = [p.strip() for p in line.strip().split(";")]
    if len(parts) < 5:
        return None
    try:
        idx = parts[0]
        t = parts[1]
        x = float(parts[2].replace(",", "."))
        y = float(parts[3].replace(",", "."))
        z = float(parts[4].replace(",", "."))
        return idx, t, x, y, z, parts
    except Exception:
        return None


def same_point(a, b, tol):
    # a,b = (x,y,z)
    return (abs(a[0] - b[0]) <= tol and
            abs(a[1] - b[1]) <= tol and
            abs(a[2] - b[2]) <= tol)


if not os.path.isfile(input_txt):
    raise FileNotFoundError(f"Non trovo '{input_txt}' nella cartella corrente.")

with open(input_txt, "r", encoding="utf-8") as f:
    lines = f.readlines()

if not lines:
    raise ValueError("File vuoto.")

header = lines[0].rstrip("\n")
data_lines = lines[1:]

kept = []
prev_xyz = None

for line in data_lines:
    if not line.strip():
        continue

    parsed = parse_line(line)
    if parsed is None:
        # se trovi righe strane, le saltiamo
        continue

    idx, t, x, y, z, parts = parsed
    xyz = (x, y, z)

    if prev_xyz is None or not same_point(xyz, prev_xyz, tolleranza_mm):
        kept.append(line.rstrip("\n"))
        prev_xyz = xyz
    # else: duplicato consecutivo -> scartato

with open(output_txt, "w", encoding="utf-8") as f:
    f.write(header + "\n")
    for row in kept:
        f.write(row + "\n")

print(f"Fatto. Righe originali: {len(data_lines)} | Righe tenute: {len(kept)}")
print("Creato:", output_txt)
