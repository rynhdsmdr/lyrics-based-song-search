import re
from pathlib import Path

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

from preprocess import preprocess

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
TOP_K = 10

# =============================
# LOAD DISPLAY & SEARCH DATASET
# =============================
df_display = pd.read_csv(DATASET_DIR / "clean.csv")            # artist,title,lyrics,image_url,genius_url
df_search = pd.read_csv(DATASET_DIR / "search_dataset.csv")    # artist,title,lyrics_clean,image_url,genius_url

for col in ("lyrics", "image_url", "genius_url"):
    df_display[col] = df_display[col].fillna("")
df_search["lyrics_clean"] = df_search["lyrics_clean"].fillna("")

# Kedua CSV harus sejajar baris per baris (indeks yang sama = lagu yang sama).
if len(df_display) != len(df_search) or not (
    df_display["title"].values == df_search["title"].values
).all():
    raise RuntimeError(
        "dataset/clean.csv dan dataset/search_dataset.csv tidak sejajar. "
        "Jalankan ulang preprocess_display_dataset.py dan run_preprocess.py."
    )

# =============================
# INDEX
# =============================
# lyrics_clean SUDAH di-preprocess oleh run_preprocess.py, jadi tidak diproses
# ulang di sini. Query tetap melewati preprocess() yang sama.
processed_corpus = df_search["lyrics_clean"].astype(str).tolist()

# BM25
tokenized_corpus = [doc.split() for doc in processed_corpus]
bm25 = BM25Okapi(tokenized_corpus)

# TF-IDF
tfidf_vectorizer = TfidfVectorizer()
tfidf_matrix = tfidf_vectorizer.fit_transform(processed_corpus)


# =============================
# JUDUL: NORMALISASI & VERSI LAGU
# =============================
def normalize_title(text):
    """'Hati-Hati di Jalan' dan 'hati hati di jalan' dianggap sama."""
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


# "Gajah - Live", "Sewindu (Rhodes Version)", "Camkan [Original Version]", ...
_VARIANT_SUFFIX = re.compile(
    r"\s*(?:-\s*(?:live|remix|demo)\b.*"
    r"|[(\[][^)\]]*\b(?:live|remix|version|versi|demo|akustik|acoustic|accoustic)\b[^)\]]*[)\]])\s*$",
    re.IGNORECASE,
)


def base_title(title):
    return _VARIANT_SUFFIX.sub("", str(title)).strip()


_titles_norm = df_display["title"].map(normalize_title).to_numpy()
_artists_norm = df_display["artist"].map(normalize_title).to_numpy()
_is_variant = np.array([base_title(t) != str(t).strip() for t in df_display["title"]])

# (artis, judul dasar) -> indeks versi asli, untuk lagu yang punya versi live/remix.
_original_of = {}
for i, title in enumerate(df_display["title"]):
    if not _is_variant[i]:
        _original_of.setdefault((_artists_norm[i], normalize_title(title)), i)

_variant_original = np.full(len(df_display), -1)
for i in np.flatnonzero(_is_variant):
    key = (_artists_norm[i], normalize_title(base_title(df_display["title"].iat[i])))
    _variant_original[i] = _original_of.get(key, -1)


# ==================================================
#  STATISTIK KATALOG (untuk halaman depan)
# ==================================================
def catalog_stats(top_n=12):
    counts = df_display["artist"].value_counts()
    return {
        "songs": len(df_display),
        "artists": int(counts.size),
        "top_artists": [(name, int(n)) for name, n in counts.head(top_n).items()],
    }


# ==================================================
#  HELPER
# ==================================================
def _to_result(idx, score, exact_title=False):
    raw = df_display.iloc[idx]
    return {
        "artist": raw["artist"],
        "title": raw["title"],
        "lyrics": raw["lyrics"],
        "image_url": raw["image_url"],
        "genius_url": raw["genius_url"],
        "score": float(score),
        "exact_title": exact_title,
    }


def _rank(query, scores):
    """Susun 10 hasil teratas dari skor BM25 / TF-IDF.

    1. Lagu yang judulnya sama dengan query (abaikan huruf besar & tanda baca)
       selalu di atas.
    2. Sisanya urut skor. Dokumen dengan skor 0 tidak dianggap relevan.
    3. Kalau versi live/remix muncul lebih dulu daripada versi aslinya, versi
       asli ditaruh tepat di atasnya (asal skornya juga > 0).
    """
    q = normalize_title(query)
    results = []
    used = set()

    def add(idx, exact=False):
        if idx in used or len(results) >= TOP_K:
            return
        used.add(idx)
        results.append(_to_result(idx, scores[idx], exact_title=exact))

    if q:
        for idx in np.flatnonzero(_titles_norm == q):
            add(int(idx), exact=True)

    # argsort stabil (mergesort) supaya hasil seri urutannya konsisten
    for idx in np.argsort(-scores, kind="mergesort"):
        if len(results) >= TOP_K or scores[idx] <= 0:
            break
        idx = int(idx)
        orig = int(_variant_original[idx])
        if orig >= 0 and scores[orig] > 0:
            add(orig)
        add(idx)

    return results


# ==================================================
#  SEARCH BM25 (DENGAN PRIORITAS CARI JUDUL)
# ==================================================
def search_bm25(query):
    tokens = preprocess(query).split()
    scores = np.asarray(bm25.get_scores(tokens), dtype=float)
    return _rank(query, scores)


# ==================================================
#  SEARCH TF-IDF (DENGAN PRIORITAS CARI JUDUL)
# ==================================================
def search_tfidf(query):
    query_vec = tfidf_vectorizer.transform([preprocess(query)])
    scores = (tfidf_matrix @ query_vec.T).toarray().ravel()
    return _rank(query, scores)


SEARCHERS = {
    "bm25": search_bm25,
    "tfidf": search_tfidf,
}
