import re
from langdetect import DetectorFactory, LangDetectException, detect
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from nltk.stem import WordNetLemmatizer
from nltk.corpus import wordnet
from nltk import pos_tag, word_tokenize

# ============================================================
# SETUP
# ============================================================
def _ensure_nltk_data():
    """Unduh data NLTK yang dibutuhkan kalau belum ada (sekali saja)."""
    import nltk

    needed = {
        "tokenizers/punkt_tab": "punkt_tab",
        "taggers/averaged_perceptron_tagger_eng": "averaged_perceptron_tagger_eng",
        "corpora/wordnet": "wordnet",
    }
    for path, package in needed.items():
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(package, quiet=True)


_ensure_nltk_data()

factory = StemmerFactory()
stem_id = factory.create_stemmer()
lemma_en = WordNetLemmatizer()

# ============================================================
# KATA YANG WAJIB DIHAPUS
# ============================================================
remove_words = {
    "contributors", "contributor", "lirik", "lyrics", "lyric",
    "penulis", "verse", "chorus", "bridge",
    "produced", "written", "copyright",
    "translated", "song", "refrain", "translations"
}

def remove_custom_words(text):
    pattern = r"\b(" + "|".join(remove_words) + r")\b"
    return re.sub(pattern, " ", text)


# ============================================================
# HAPUS HEADER GENIUS
# ============================================================
# Lirik mentah hasil crawling Genius diawali header, misalnya:
#
#   11 Contributors
#   Translations            (opsional)
#   English                 (opsional)
#   Monokrom Lyrics
#   <deskripsi lagu> Read More   (opsional)
#   [Verse 1]
#
# Yang dibuang hanya header di awal dan tag [..] per baris. Judul dan nama
# artis di DALAM lirik tetap dipertahankan, karena sering muncul di reff.
_SECTION_LINE = re.compile(r"^\[.*\]$")


def strip_genius_header(raw_text):
    """Kembalikan lirik tanpa header Genius dan tanpa tag [Verse]/[Chorus]."""
    if not isinstance(raw_text, str):
        return ""
    lines = [ln.strip() for ln in raw_text.splitlines()]

    # Header selesai di baris "<judul> Lyrics" (selalu di beberapa baris awal).
    for i, ln in enumerate(lines[:6]):
        if ln.lower().endswith("lyrics"):
            lines = lines[i + 1:]
            break

    # Deskripsi lagu opsional yang diakhiri "Read More".
    for i, ln in enumerate(lines[:6]):
        if ln.lower() == "read more":
            lines = lines[i + 1:]
            break

    lines = [ln.replace("\xa0", " ").strip() for ln in lines]
    return "\n".join(ln for ln in lines if ln and not _SECTION_LINE.match(ln))


# ============================================================
# NORMALISASI SLANG (lebih aman)
# ============================================================
slang_map = {
    r"\bgak\b": "tidak",
    r"\bga\b": "tidak",
    r"\bgk\b": "tidak",
    r"\bngga\b": "tidak",
    r"\bnggak\b": "tidak",
    r"\btdk\b": "tidak"
}

def normalize_slang(text):
    for slang, correct in slang_map.items():
        text = re.sub(slang, correct, text)
    return text


# ============================================================
# POS TAG MAP
# ============================================================
def get_wordnet_pos(tag):
    if tag.startswith('J'):
        return wordnet.ADJ
    if tag.startswith('V'):
        return wordnet.VERB
    if tag.startswith('N'):
        return wordnet.NOUN
    if tag.startswith('R'):
        return wordnet.ADV
    return wordnet.NOUN


# ============================================================
# CLEAN BASE
# ============================================================
def clean_text(text):
    if not isinstance(text, str):
        return ""

    text = text.lower()

    # hapus kata-kata tertentu
    text = remove_custom_words(text)

    # normalisasi slang
    text = normalize_slang(text)

    # hapus angka
    text = re.sub(r"\b\d+\b", " ", text)

    # hapus simbol
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)

    # rapikan spasi
    text = re.sub(r"\s+", " ", text).strip()

    return text


# ============================================================
# ENGLISH LEMMA
# ============================================================
def lemmatize_english(text):
    tokens = word_tokenize(text)
    tags = pos_tag(tokens)
    return " ".join([lemma_en.lemmatize(w, get_wordnet_pos(t)) for w, t in tags])


# ============================================================
# DETEKSI BAHASA
# ============================================================
# Katalognya lagu Indonesia, jadi defaultnya bahasa Indonesia. Teks baru
# diperlakukan sebagai bahasa Inggris kalau langdetect yakin "en" dan tidak ada
# kata Indonesia yang umum. (Sebelumnya hasil "ms", "tl", dll. ikut diproses
# sebagai bahasa Inggris, sehingga query pendek sering tidak di-stem.)
DetectorFactory.seed = 0   # langdetect acak tanpa seed: hasil bisa beda tiap run

indo_keywords = {"aku", "engkau", "kau", "kamu", "tidak", "lagi", "yang", "ini", "itu",
                 "dan", "di", "ke", "ku", "mu", "tak", "kita", "cinta", "hati"}


def detect_language(text):
    try:
        lang = detect(text)
    except LangDetectException:
        return "id"
    if lang == "en" and not indo_keywords.intersection(text.split()):
        return "en"
    return "id"


# ============================================================
# FINAL PREPROCESS
# ============================================================
def preprocess(text):
    """Dipakai untuk lirik (setelah strip_genius_header) maupun query."""
    text = clean_text(text)

    if not text.strip():
        return ""

    if detect_language(text) == "id":
        return stem_id.stem(text)
    return lemmatize_english(text)
