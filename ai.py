import json
import re
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"   # ganti ke qwen2.5:7b kalau laptop kuat


def cari_glosarium(pg, kalimat):
    from normalisasi import normalisasi
    ditemukan, tidak_ada = [], []
    cur = pg.cursor()
    for kata in kalimat.split():
        bersih = kata.strip(".,?!")
        if not bersih:
            continue
        q = normalisasi(bersih)
        cur.execute("SELECT aceh, indonesia FROM kamus WHERE aceh_norm = %s LIMIT 1", (q,))
        row = cur.fetchone()
        jenis = "pasti"
        if not row:
            batas = 1 if len(q) <= 4 else 2
            cur.execute("""SELECT aceh, indonesia FROM kamus
                           WHERE levenshtein(aceh_norm, %s) <= %s
                           ORDER BY levenshtein(aceh_norm, %s) LIMIT 1""", (q, batas, q))
            row = cur.fetchone()
            jenis = "mirip"
        if row:
            ditemukan.append({"kata_input": bersih, "aceh": row[0],
                              "indonesia": row[1], "jenis": jenis})
        else:
            tidak_ada.append(bersih)
    return ditemukan, tidak_ada


def terjemah_ai(pg, kalimat):
    ditemukan, tidak_ada = cari_glosarium(pg, kalimat)
    glosarium = "\n".join(
        f"- {d['kata_input']} = {d['indonesia']}"
        + (" (ejaan mirip, kurang pasti)" if d["jenis"] == "mirip" else "")
        for d in ditemukan
    ) or "(kosong)"

    prompt = f"""Kamu penerjemah bahasa Aceh ke bahasa Indonesia.
Kalimat Aceh: {kalimat}

KAMUS RESMI (patokan utama, jangan diubah artinya):
{glosarium}

KATA YANG TIDAK ADA DI KAMUS: {", ".join(tidak_ada) if tidak_ada else "(tidak ada)"}

Aturan:
1. Pakai arti dari kamus resmi.
2. Susun menjadi satu kalimat Indonesia yang natural dan benar.
3. Untuk kata yang tidak ada di kamus, tebak artinya dari konteks kalimat supaya kalimat tetap lengkap.
4. Jawab HANYA JSON, tanpa teks lain:
{{"terjemahan": "...", "kata_baru": [{{"aceh": "...", "saran_arti": "..."}}]}}
Isi saran_arti hanya kalau cukup yakin, kalau ragu isi "". """

    r = requests.post(OLLAMA_URL, json={
        "model": MODEL, "prompt": prompt, "stream": False, "format": "json",
        "options": {"temperature": 0.2},
    }, timeout=180)
    r.raise_for_status()
    teks = r.json()["response"]
    teks = re.sub(r"^```(?:json)?|```$", "", teks.strip(), flags=re.MULTILINE).strip()
    try:
        data = json.loads(teks)
    except json.JSONDecodeError:
        data = {"terjemahan": teks, "kata_baru": []}
    return data, ditemukan, tidak_ada