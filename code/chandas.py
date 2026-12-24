"""
chandas.py - Sanskrit metrical scanner and meter matcher.

Pipeline: text (Devanagari or IAST) -> IAST -> syllables -> L/G string
          -> edit distance to a meter's pattern -> valid / near_miss / invalid

Scansion rules (state these in the paper):
  * GURU (G): long vowel (a-bar, i-bar, u-bar, r-bar, e, ai, o, au), or a short
    vowel followed by anusvara/visarga, or by 2+ consonants (the cluster may
    span a word boundary). Otherwise LAGHU (L).
  * mcl_light flag: if True, stop + r/l ("muta cum liquida") counts as ONE
    consonant, so the preceding short vowel stays light. Default False.
  * free_final flag: last syllable of each pada is free (anceps). Default True.
  * The verse is scanned as one continuous string; padas are recovered by position.
  * Anushtubh 'strict' = pathya: syllables 5=L, 6=G, 7=G (padas 1,3) / L (padas 2,4).
    'relaxed' leaves syllable 7 free (allows vipula variants).
"""
import re
import unicodedata

_DEV_VOWELS = {"अ": "a", "आ": "ā", "इ": "i", "ई": "ī", "उ": "u", "ऊ": "ū",
               "ऋ": "ṛ", "ॠ": "ṝ", "ऌ": "ḷ", "ॡ": "ḹ", "ए": "e", "ऐ": "ai",
               "ओ": "o", "औ": "au"}
_DEV_MATRAS = {"ा": "ā", "ि": "i", "ी": "ī", "ु": "u", "ू": "ū", "ृ": "ṛ",
               "ॄ": "ṝ", "ॢ": "ḷ", "ॣ": "ḹ", "े": "e", "ै": "ai", "ो": "o",
               "ौ": "au"}
_DEV_CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ṅ", "च": "c",
             "छ": "ch", "ज": "j", "झ": "jh", "ञ": "ñ", "ट": "ṭ", "ठ": "ṭh",
             "ड": "ḍ", "ढ": "ḍh", "ण": "ṇ", "त": "t", "थ": "th", "द": "d",
             "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
             "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "ś",
             "ष": "ṣ", "स": "s", "ह": "h", "ळ": "ḷ"}
_DEV_MARKS = {"ं": "ṃ", "ँ": "ṃ", "ः": "ḥ"}
_VIRAMA, _NUKTA = "्", "़"


def has_devanagari(text):
    return any("\u0900" <= ch <= "\u097F" for ch in text)


def devanagari_to_iast(text):
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
        elif ch in _DEV_CONS:
            out.append(_DEV_CONS[ch])
            j = i + 1
            if j < n and text[j] == _NUKTA:
                j += 1
            if j < n and text[j] in _DEV_MATRAS:
                out.append(_DEV_MATRAS[text[j]])
                j += 1
            elif j < n and text[j] == _VIRAMA:
                j += 1
            else:
                out.append("a")
            i = j
            continue
        elif ch in _DEV_MARKS:
            out.append(_DEV_MARKS[ch])
        else:                      # avagraha, danda, digits, punctuation, spaces
            out.append(" ")
        i += 1
    return "".join(out)


def to_iast(text):
    text = unicodedata.normalize("NFC", text)
    if has_devanagari(text):
        text = devanagari_to_iast(text)
    text = text.lower()
    text = (text.replace("r\u0325\u0304", "ṝ").replace("r\u0325", "ṛ")
                .replace("l\u0325", "ḷ").replace("ṁ", "ṃ"))
    return unicodedata.normalize("NFC", text)


_TOKEN = re.compile(
    r"(?P<v>ai|au|ā|ī|ū|ṝ|ḹ|ṛ|ḷ|a|i|u|e|o)"
    r"|(?P<c>kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|k|g|ṅ|c|j|ñ|ṭ|ḍ|ṇ|t|d|n|p|b|m|y|r|l|v|ś|ṣ|s|h)"
    r"|(?P<m>ṃ|ḥ)"
)
_LONG = {"ā", "ī", "ū", "ṝ", "ḹ", "e", "ai", "o", "au"}
_STOPS = {"k", "kh", "g", "gh", "c", "ch", "j", "jh", "ṭ", "ṭh", "ḍ", "ḍh",
          "t", "th", "d", "dh", "p", "ph", "b", "bh"}
_LIQUIDS = {"r", "l"}


def tokenize(iast):
    return [(m.lastgroup, m.group()) for m in _TOKEN.finditer(iast)]


def scan(text, mcl_light=False):
    """Return a string of 'L'/'G', one char per syllable."""
    toks = tokenize(to_iast(text))
    vidx = [i for i, (k, _) in enumerate(toks) if k == "v"]
    out = []
    for n, vi in enumerate(vidx):
        vowel = toks[vi][1]
        end = vidx[n + 1] if n + 1 < len(vidx) else len(toks)
        following = toks[vi + 1:end]
        if vowel in _LONG or any(k == "m" for k, _ in following):
            out.append("G")
            continue
        cons = [v for k, v in following if k == "c"]
        if len(cons) >= 2:
            if mcl_light and len(cons) == 2 and cons[0] in _STOPS and cons[1] in _LIQUIDS:
                out.append("L")
            else:
                out.append("G")
        else:
            out.append("L")
    return "".join(out)


# Traditional gana notation: y=LGG m=GGG t=GGL r=GLG j=LGL bh=GLL n=LLL s=LLG l=L g=G
_GANA = {"y": "LGG", "m": "GGG", "t": "GGL", "r": "GLG", "j": "LGL",
         "bh": "GLL", "n": "LLL", "s": "LLG", "l": "L", "g": "G"}


def _from_ganas(seq):
    return "".join(_GANA[g] for g in seq.split())


_VARNA = {   # one pada each
    "indravajra":        _from_ganas("t t j g g"),
    "upendravajra":      _from_ganas("j t j g g"),
    "upajati":           "x" + _from_ganas("t t j g g")[1:],   # 1st syllable free
    "vasantatilaka":     _from_ganas("t bh j j g g"),
    "malini":            _from_ganas("n n m y y"),
    "mandakranta":       _from_ganas("m bh n t t g g"),
    "shardulavikridita": _from_ganas("m s j s t t g"),
}


def expected_pattern(meter, free_final=True, anushtubh_mode="strict"):
    """Whole-verse (4 pada) pattern over {L,G,x}; x = free position."""
    if meter == "anushtubh":
        odd7 = "G" if anushtubh_mode == "strict" else "x"
        even7 = "L" if anushtubh_mode == "strict" else "x"
        odd, even = "xxxxLG" + odd7 + "x", "xxxxLG" + even7 + "x"
        return odd + even + odd + even
    if meter not in _VARNA:
        raise ValueError(f"unknown meter {meter!r}")
    pada = _VARNA[meter]
    if free_final:
        pada = pada[:-1] + "x"
    return pada * 4


def pattern_distance(observed, pattern):
    """Levenshtein distance between an L/G string and a pattern with wildcards."""
    n, m = len(observed), len(pattern)
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        cur = [i] + [0] * m
        for j in range(1, m + 1):
            ok = pattern[j - 1] == "x" or pattern[j - 1] == observed[i - 1]
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if ok else 1))
        prev = cur
    return prev[m]


def check(text, meter, mcl_light=False, free_final=True, anushtubh_mode="strict"):
    """status: valid (distance 0) | near_miss (distance 1) | invalid (>=2)."""
    lg = scan(text, mcl_light=mcl_light)
    pat = expected_pattern(meter, free_final=free_final, anushtubh_mode=anushtubh_mode)
    d = pattern_distance(lg, pat)
    return {"lg": lg, "n_syllables": len(lg), "expected_syllables": len(pat), "distance": d,
            "status": "valid" if d == 0 else "near_miss" if d == 1 else "invalid"}


def identify(text, mcl_light=False, free_final=True):
    """All implemented meters matched exactly (Anushtubh in relaxed mode)."""
    return [m for m in ["anushtubh", *_VARNA]
            if check(text, m, mcl_light, free_final, "relaxed")["status"] == "valid"]
