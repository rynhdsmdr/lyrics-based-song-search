import hashlib
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

from preprocess import preprocess

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
CACHE_DIR = BASE_DIR / ".cache"
TOP_K = 10

# =============================
# LOAD DISPLAY & SEARCH DATASET
# =============================
df_display = pd.read_csv(DATASET_DIR / "clean.csv")            # artist,title,lyrics,image_url,genius_url
df_search = pd.read_csv(DATASET_DIR / "search_dataset.csv")    # artist,title,lyrics_clean,image_url,genius_url

df_search["lyrics_clean"] = df_search["lyrics_clean"].fillna("")
df_display["lyrics"] = df_display["lyrics"].fillna("")
df_display["image_url"] = df_display["image_url"].fillna("")
df_display["genius_url"] = df_display["genius_url"].fillna("")

corpus_clean = df_search["lyrics_clean"].astype(str).tolist()


# =============================
# PREPROCESS CORPUS (DENGAN CACHE)
# =============================
# Stemming Sastrawi untuk seluruh korpus butuh ~2 menit. Hasilnya disimpan
# di .cache/ dan otomatis dibuat ulang kalau isi search_dataset.csv berubah.
def _load_processed_corpus(texts):
    digest = hashlib.sha256("\x1f".join(texts).encode("utf-8")).hexdigest()[:16]
    cache_file = CACHE_DIR / f"corpus-{digest}.pkl"

    if cache_file.exists():
        with cache_file.open("rb") as f:
            return pickle.load(f)

    print(f"[search_engine] Memproses {len(texts)} lirik (sekali saja, lalu di-cache)...")
    processed = [preprocess(text) for text in texts]

    CACHE_DIR.mkdir(exist_ok=True)
    for old in CACHE_DIR.glob("corpus-*.pkl"):
        old.unlink()
    with cache_file.open("wb") as f:
        pickle.dump(processed, f)
    return processed


processed_corpus = _load_processed_corpus(corpus_clean)

# BM25
tokenized_corpus = [doc.split() for doc in processed_corpus]
bm25 = BM25Okapi(tokenized_corpus)

# TF-IDF
tfidf_vectorizer = TfidfVectorizer()
tfidf_matrix = tfidf_vectorizer.fit_transform(processed_corpus)

_titles_lower = df_display["title"].astype(str).str.strip().str.lower()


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
    """Gabungkan exact match judul (selalu di atas) dengan ranking skor.

    Dokumen dengan skor 0 tidak dianggap relevan sehingga tidak ditampilkan.
    """
    q = query.strip().lower()
    results = []
    used = set()

    # Semua lagu yang judulnya persis sama dengan query (bisa lebih dari satu
    # artis) ditaruh paling atas.
    for idx in np.flatnonzero(_titles_lower.to_numpy() == q)[:TOP_K]:
        results.append(_to_result(int(idx), scores[idx], exact_title=True))
        used.add(int(idx))

    # argsort stabil (mergesort) supaya urutan sama dengan sort_values versi lama
    for idx in np.argsort(-scores, kind="mergesort"):
        if len(results) >= TOP_K or scores[idx] <= 0:
            break
        if int(idx) in used:
            continue
        results.append(_to_result(int(idx), scores[idx]))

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
