import json
import os

# ====== CARTELLA INPUT ======
input_folder = r"D:\Andrea\Risultati Acquisizione Dati\Caratterizzazione\Posa\Slitta con Manico\Campagna 1"

# ====== CARTELLA OUTPUT ======
output_folder = "output_txt"

# crea la cartella output se non esiste
os.makedirs(output_folder, exist_ok=True)

# ====== CICLO SU TUTTI I FILE JSON ======
for filename in os.listdir(input_folder):

    if filename.endswith(".json"):

        json_path = os.path.join(input_folder, filename)

        txt_name = os.path.splitext(filename)[0] + ".txt"
        txt_path = os.path.join(output_folder, txt_name)

        # ====== LETTURA JSON ======
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        samples = data["samples"]
        dt = data["sampleIntervalSeconds"]

        # ====== SCRITTURA TXT ======
        with open(txt_path, "w", encoding="utf-8") as f:

            # HEADER (prima riga richiesta)
            f.write("index:time_s;X_mm;Y_mm;Z_mm\n")

            for i, sample in enumerate(samples):

                time_s = i * dt

                pos = sample["rightController"]["position"]

                x_mm = pos["x"] * 1000
                y_mm = pos["y"] * 1000
                z_mm = pos["z"] * 1000

                line = f"{i}:{time_s:.3f};{x_mm:.3f};{y_mm:.3f};{z_mm:.3f}\n"

                f.write(line)

        print("Creato:", txt_path)

print("Conversione completata.")