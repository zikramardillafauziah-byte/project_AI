import re, unicodedata

def normalisasi(teks):
    teks = str(teks).lower().strip()
    teks = unicodedata.normalize("NFD", teks)
    teks = "".join(c for c in teks if unicodedata.category(c) != "Mn")
    teks = re.sub(r"(.)\1+", r"\1", teks)
    return teks