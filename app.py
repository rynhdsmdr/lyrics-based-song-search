import os
import re
import time

from flask import Flask, redirect, render_template, request, url_for
from markupsafe import Markup, escape

from search_engine import SEARCHERS, catalog_stats

app = Flask(__name__)

APP_NAME = "LyricFinder"
MAX_QUERY_LEN = 300

ALGORITHMS = {
    "bm25": {
        "label": "BM25",
        "endpoint": "bm25_page",
        "score_fmt": "{:.2f}",
        "about": "Okapi BM25 memberi bobot pada kata yang jarang muncul di katalog, "
                 "dengan efek jenuh: kata yang diulang-ulang tidak menaikkan skor tanpa batas, "
                 "dan lirik panjang dinormalisasi.",
    },
    "tfidf": {
        "label": "TF-IDF",
        "endpoint": "tfidf_page",
        "score_fmt": "{:.3f}",
        "about": "TF-IDF mengubah query dan setiap lirik menjadi vektor bobot kata, "
                 "lalu mengurutkannya berdasarkan cosine similarity (0 sampai 1).",
    },
}

# Contoh query yang diambil dari lirik asli di dataset.
EXAMPLE_QUERIES = [
    "lembaran foto hitam putih",
    "tempat ibadah terbakar lagi",
    "dari sekian bintang cakrawala",
    "jaga dulu jarak kita",
    "langit lagi bagus-bagusnya",
    "kapan terakhir kali kamu dapat tertidur tenang",
]

_CATALOG = catalog_stats()

# Sisa header dari Genius yang ikut ter-crawl di awal lirik.
_GENIUS_NOISE = {"translations", "english", "indonesia", "bahasa indonesia", "español", "português"}


# ==================================================
#  QUERY TOKENS & HIGHLIGHT
# ==================================================
def query_tokens(query):
    seen, tokens = set(), []
    for tok in re.findall(r"\w+", query.lower()):
        if len(tok) >= 2 and tok not in seen:
            seen.add(tok)
            tokens.append(tok)
    return tokens


def _token_pattern(tokens):
    if not tokens:
        return None
    # Awal kata harus cocok; akhiran boleh lanjut (mis. "foto" -> "fotoku").
    # Kata cocok yang berurutan digabung jadi satu <mark>.
    alts = "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))
    word = rf"\b(?:{alts})\w*"
    return re.compile(rf"{word}(?:[\s,]+{word})*", re.IGNORECASE)


def highlight(text, pattern):
    """Escape teks lalu bungkus kata yang cocok dengan <mark>. Aman untuk |safe."""
    if not text:
        return Markup("")
    if pattern is None:
        return escape(text)
    out, last = [], 0
    for m in pattern.finditer(text):
        out.append(escape(text[last:m.start()]))
        out.append(Markup("<mark>") + escape(m.group(0)) + Markup("</mark>"))
        last = m.end()
    out.append(escape(text[last:]))
    return Markup("").join(out)


# ==================================================
#  LIRIK: BERSIHKAN, SNIPPET, FULL
# ==================================================
def lyric_lines(lyrics):
    lines = [ln.strip() for ln in str(lyrics or "").splitlines()]
    while lines and (not lines[0] or lines[0].lower() in _GENIUS_NOISE):
        lines.pop(0)
    return lines


def _is_section(line):
    return line.startswith("[") and line.endswith("]")


def make_snippet(lines, query, tokens, pattern, size=2):
    """Ambil `size` baris lirik yang paling banyak memuat kata dari query."""
    body = [ln for ln in lines if ln and not _is_section(ln)]
    if not body:
        return Markup("")

    phrase = query.strip().lower()
    best_i, best_score = 0, 0
    for i in range(len(body)):
        window = " ".join(body[i:i + size]).lower()
        score = sum(1 for t in tokens if re.search(rf"\b{re.escape(t)}", window))
        if phrase and phrase in window:
            score += len(tokens) + 1
        if score > best_score:
            best_i, best_score = i, score

    chosen = body[best_i:best_i + size]
    text = " / ".join(chosen)
    prefix = "… " if best_i > 0 else ""
    suffix = " …" if best_i + size < len(body) else ""
    return Markup(prefix) + highlight(text, pattern) + Markup(suffix)


def make_full_lyrics(lines, pattern):
    """Kelompokkan lirik per bait untuk ditampilkan utuh."""
    stanzas, current = [], []
    for ln in lines:
        if not ln:
            if current:
                stanzas.append(current)
                current = []
            continue
        current.append({
            "section": _is_section(ln),
            "html": escape(ln) if _is_section(ln) else highlight(ln, pattern),
        })
    if current:
        stanzas.append(current)
    return stanzas


# ==================================================
#  ROUTES
# ==================================================
def render_search(algo):
    query = (request.args.get("q") or "").strip()[:MAX_QUERY_LEN]
    results, elapsed_ms = [], None

    if query:
        started = time.perf_counter()
        results = SEARCHERS[algo](query)
        elapsed_ms = (time.perf_counter() - started) * 1000

        tokens = query_tokens(query)
        pattern = _token_pattern(tokens)
        fmt = ALGORITHMS[algo]["score_fmt"]
        for rank, r in enumerate(results, start=1):
            lines = lyric_lines(r.get("lyrics", ""))
            r["rank"] = rank
            r["snippet"] = make_snippet(lines, query, tokens, pattern)
            r["stanzas"] = make_full_lyrics(lines, pattern)
            r["score_display"] = fmt.format(r["score"])

    return render_template(
        "index.html",
        app_name=APP_NAME,
        algo=algo,
        algorithms=ALGORITHMS,
        query=query,
        results=results,
        elapsed_ms=elapsed_ms,
        catalog=_CATALOG,
        examples=EXAMPLE_QUERIES,
    )


@app.route("/", methods=["GET", "POST"])
def bm25_page():
    if request.method == "POST":  # kompatibel dengan form lama
        return redirect(url_for("bm25_page", q=request.form.get("query", "")))
    return render_search("bm25")


@app.route("/tfidf", methods=["GET", "POST"])
def tfidf_page():
    if request.method == "POST":
        return redirect(url_for("tfidf_page", q=request.form.get("query", "")))
    return render_search("tfidf")


if __name__ == "__main__":
    # Debugger Werkzeug bisa menjalankan kode di server, jadi hanya aktif kalau
    # diminta eksplisit:  FLASK_DEBUG=1 python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
