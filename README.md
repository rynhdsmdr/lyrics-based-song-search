🎵 Ambatusing

Project Tugas Akhir Mata Kuliah Penelusuran Informasi

📘 Deskripsi

Ambatusing adalah sebuah aplikasi web yang memungkinkan pengguna untuk meng-input lirik lagu, kemudian sistem akan melakukan pencarian judul lagu yang paling relevan berdasarkan input tersebut.
Setelah proses pencarian selesai, aplikasi akan menampilkan 10 hasil teratas, lengkap dengan cover lagu.
Pengguna juga dapat melihat lirik lengkap melalui tombol "Lihat Lirik".

👥 Anggota Kelompok

Proyek ini dikerjakan secara berkelompok, dengan anggota sebagai berikut:

Riyan Hadi Samudra (2308107010068)

Muhammad Reky (2308107010069)

Farhan Mujiburrahman (230810700078)

🚀 Fitur Utama

Input lirik lagu dari pengguna

Pencarian judul lagu berdasarkan kemiripan lirik

Menampilkan 10 rekomendasi lagu teratas

Menampilkan cover lagu

Fitur "Lihat Lirik" untuk melihat lirik penuh

🛠️ Teknologi yang Digunakan

HTML – struktur halaman web

CSS – tampilan dan styling

Python – logika pemrosesan

Flask – backend dan routing aplikasi

📦 Instalasi & Cara Menjalankan

Clone repository:

git clone https://github.com/rynhdsmdr/lyrics-based-song-search.git
cd lyrics-based-song-search


Install dependencies (disarankan pakai virtualenv):

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

Data NLTK (punkt_tab, tagger, wordnet) akan diunduh otomatis saat pertama kali dijalankan.
Start pertama juga butuh sekitar 2 menit untuk memproses korpus. Hasilnya di-cache di folder .cache/,
jadi start berikutnya hanya beberapa detik.


Jalankan aplikasi:

python app.py


Buka di browser:

http://localhost:5000

Halaman /tfidf menjalankan pencarian yang sama dengan TF-IDF. Tombol BM25 / TF-IDF di pojok kanan atas
berpindah algoritma tanpa kehilangan query, jadi hasil keduanya mudah dibandingkan.
