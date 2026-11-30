"""Buat dataset/clean.csv (lirik untuk ditampilkan) dari lirik mentah.

Hanya header Genius dan tag [Verse]/[Chorus] yang dibuang; huruf besar,
tanda baca, dan baris lirik tetap seperti aslinya.

    python preprocess_display_dataset.py
"""
import csv

from preprocess import strip_genius_header

input_csv = "dataset/lyrics_dataset.csv"
output_csv = "dataset/clean.csv"

with open(input_csv, "r", encoding="utf-8") as f_in, \
     open(output_csv, "w", encoding="utf-8", newline="") as f_out:

    reader = csv.DictReader(f_in)
    fieldnames = ["artist", "title", "lyrics", "image_url", "genius_url"]
    writer = csv.DictWriter(f_out, fieldnames=fieldnames)
    writer.writeheader()

    for row in reader:
        row["lyrics"] = strip_genius_header(row["lyrics"])
        writer.writerow(row)

print("✔ Semua lirik sudah dibersihkan dan disimpan ke", output_csv)
