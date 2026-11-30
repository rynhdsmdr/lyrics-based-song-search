"""Evaluasi akurasi pencarian LyricFinder.

Dari setiap lagu diambil satu baris lirik acak sebagai query, lalu dicek di
peringkat berapa lagu aslinya muncul. Ada tiga jenis query:

- baris   : satu baris lirik persis
- setengah: hanya setengah pertama baris itu
- typo    : baris yang sama dengan satu salah ketik

Jalankan:  python evaluate.py            (seed default 42)
           python evaluate.py --seed 7
"""
import argparse
import random
import re
import time

import pandas as pd

from search_engine import search_bm25, search_tfidf

SEARCHERS = {"BM25": search_bm25, "TF-IDF": search_tfidf}
MIN_WORDS = 3


def usable_lines(lyrics):
    lines = []
    for ln in str(lyrics or "").splitlines():
        ln = ln.strip()
        if not ln or (ln.startswith("[") and ln.endswith("]")):
            continue
        if len(re.findall(r"\w+", ln)) >= MIN_WORDS:
            lines.append(ln)
    return lines


def make_typo(line, rng):
    words = line.split()
    candidates = [i for i, w in enumerate(words) if len(re.sub(r"\W", "", w)) >= 4]
    if not candidates:
        return line
    i = rng.choice(candidates)
    w = words[i]
    letters = [j for j, ch in enumerate(w) if ch.isalpha()]
    j = rng.choice(letters[:-1]) if len(letters) > 1 else letters[0]
    op = rng.choice(["swap", "delete", "replace"])
    if op == "swap" and j + 1 < len(w):
        w = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    elif op == "delete":
        w = w[:j] + w[j + 1:]
    else:
        w = w[:j] + rng.choice("aiueokmnrst".replace(w[j].lower(), "")) + w[j + 1:]
    words[i] = w
    return " ".join(words)


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def build_queries(seed):
    df = pd.read_csv("dataset/clean.csv")
    rng = random.Random(seed)
    queries = []
    for _, row in df.iterrows():
        lines = usable_lines(row["lyrics"])
        if not lines:
            continue
        line = rng.choice(lines)
        words = line.split()
        half = " ".join(words[: max(2, len(words) // 2)])
        target = (row["artist"], row["title"])
        has_title = norm(row["title"]) in norm(line)
        queries.append({"target": target, "has_title": has_title, "baris": line,
                        "setengah": half, "typo": make_typo(line, rng)})
    return queries


def rank_of(results, target):
    for i, r in enumerate(results, start=1):
        if (r["artist"], r["title"]) == target:
            return i
    return None


def pct(n, total):
    return f"{100 * n / total:5.1f}%" if total else "   -  "


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    queries = build_queries(args.seed)
    kinds = ["baris", "setengah", "typo"]
    print(f"{len(queries)} lagu, seed={args.seed}\n")
    print(f"{'Jenis query':<22}" + "".join(f"{n + ' @1':>12}{n + ' @10':>13}" for n in SEARCHERS))

    rows = [(k, k, lambda q: True) for k in kinds]
    rows.append(("baris memuat judul", "baris", lambda q: q["has_title"]))

    timings = {n: [] for n in SEARCHERS}
    for label, kind, keep in rows:
        subset = [q for q in queries if keep(q)]
        line = f"{label + f' (n={len(subset)})':<22}"
        for name, fn in SEARCHERS.items():
            top1 = top10 = 0
            for q in subset:
                t = time.perf_counter()
                res = fn(q[kind])
                timings[name].append((time.perf_counter() - t) * 1000)
                r = rank_of(res, q["target"])
                top1 += r == 1
                top10 += r is not None
            line += f"{pct(top1, len(subset)):>12}{pct(top10, len(subset)):>13}"
        print(line)

    print()
    for name, ts in timings.items():
        ts.sort()
        print(f"{name}: median {ts[len(ts) // 2]:.1f} ms, p95 {ts[int(len(ts) * .95)]:.1f} ms")


if __name__ == "__main__":
    main()
