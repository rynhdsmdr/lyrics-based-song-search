"""Buat dataset/search_dataset.csv dari lirik mentah hasil crawling.

Kolom lyrics_clean berisi lirik yang sudah dibersihkan dan di-stem/lemmatize.
search_engine.py memakai kolom ini langsung (tanpa preprocessing ulang),
jadi setiap kali preprocess.py diubah, jalankan ulang script ini:

    python run_preprocess.py
"""
import csv
import time

from preprocess import preprocess, strip_genius_header

input_file = "dataset/lyrics_dataset.csv"       # CSV asli hasil crawling
output_file = "dataset/search_dataset.csv"      # CSV hasil preprocessing

fieldnames = ["artist", "title", "lyrics_clean", "image_url", "genius_url"]

with open(input_file, "r", encoding="utf-8") as f_in:
    rows = list(csv.DictReader(f_in))

started = time.perf_counter()
with open(output_file, "w", encoding="utf-8", newline="") as f_out:
    writer = csv.DictWriter(f_out, fieldnames=fieldnames)
    writer.writeheader()

    for i, row in enumerate(rows, start=1):
        writer.writerow({
            "artist": row["artist"],
            "title": row["title"],
            "lyrics_clean": preprocess(strip_genius_header(row["lyrics"])),
            "image_url": row["image_url"],
            "genius_url": row["genius_url"],
        })
        if i % 50 == 0 or i == len(rows):
            print(f"  {i}/{len(rows)} lagu ({time.perf_counter() - started:.0f} detik)")

print("CSV berhasil diproses →", output_file)
