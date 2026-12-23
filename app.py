import streamlit as st
import pandas as pd
import psycopg2
from ai import terjemah_ai
from normalisasi import normalisasi
from tema import pasang_tema
from auth import (daftar, login, ubah_nama, ganti_password,
                  simpan_riwayat, ambil_riwayat, jumlah_per_hari, total_riwayat,
                  simpan_kata)

st.set_page_config(page_title="Aceh Translate", page_icon="🕌")
pasang_tema()

WAJIB_LOGIN = False


@st.cache_resource
def koneksi():
    return psycopg2.connect(host="localhost", port=5433, dbname="kamus_aceh",
                            user="postgres", password="aceh12345")


pg = koneksi()


def cari_kata(kata):
    """Aceh -> Indonesia. Return (arti, pasti)."""
    q = normalisasi(kata)
    cur = pg.cursor()
    cur.execute("SELECT indonesia FROM kamus WHERE aceh_norm = %s LIMIT 1", (q,))
    row = cur.fetchone()
    if row:
        return row[0], True
    batas = 1 if len(q) <= 4 else 2
    cur.execute("""SELECT indonesia FROM kamus
                   WHERE levenshtein(aceh_norm, %s) <= %s
                   ORDER BY levenshtein(aceh_norm, %s) LIMIT 1""", (q, batas, q))
    row = cur.fetchone()
    if row:
        return row[0], False
    return None, False


def cari_kata_balik(kata):
    """Indonesia -> Aceh. Return (kata_aceh, pasti)."""
    q = kata.strip().lower()
    cur = pg.cursor()
    cur.execute("""SELECT DISTINCT aceh FROM (
                       SELECT aceh, unnest(string_to_array(lower(indonesia), ' / ')) AS arti FROM kamus
                   ) t WHERE arti = %s LIMIT 3""", (q,))
    rows = cur.fetchall()
    if rows:
        return " / ".join(r[0] for r in rows), True
    batas = 1 if len(q) <= 4 else 2
    cur.execute("""SELECT aceh FROM (
                       SELECT aceh, unnest(string_to_array(lower(indonesia), ' / ')) AS arti FROM kamus
                   ) t WHERE levenshtein(arti, %s) <= %s
                   ORDER BY levenshtein(arti, %s) LIMIT 1""", (q, batas, q))
    row = cur.fetchone()
    if row:
        return row[0], False
    return None, False


def form_login():
    t_login, t_daftar = st.tabs(["Login", "Daftar Akun"])
    with t_login:
        u = st.text_input("Username", key="login_u")
        p = st.text_input("Password", type="password", key="login_p")
        if st.button("Masuk", key="btn_masuk"):
            hasil_login = login(u, p)
            if hasil_login:
                st.session_state.user = hasil_login
                st.rerun()
            else:
                st.error("Username atau password salah.")
    with t_daftar:
        nama = st.text_input("Nama lengkap")
        u2 = st.text_input("Username baru", key="daftar_u")
        p2 = st.text_input("Password baru", type="password", key="daftar_p")
        if st.button("Buat Akun", key="btn_daftar"):
            ok, pesan = daftar(u2, nama, p2)
            (st.success if ok else st.error)(pesan)


# ---------- Status login ----------
if "user" not in st.session_state:
    st.session_state.user = None

if WAJIB_LOGIN and st.session_state.user is None:
    form_login()
    st.stop()

user = st.session_state.user

# ---------- Sidebar ----------
if user:
    st.sidebar.write(f"Halo, **{user['nama']}**")
else:
    st.sidebar.write("Halo, **Tamu**")

daftar_menu = ["🔤 Terjemahkan", "🤖 Terjemahan AI", "📚 Lihat Isi Kamus", "➕ Tambah/Update Kata"]
if user:
    daftar_menu += ["⚙️ Pengaturan Akun", "📊 Dashboard"]
else:
    daftar_menu += ["🔐 Login (opsional)"]

menu = st.sidebar.radio("Menu", daftar_menu)

if user:
    st.sidebar.divider()
    if st.sidebar.button("🚪 Teubit"):
        st.session_state.user = None
        st.rerun()

st.sidebar.divider()
st.sidebar.caption("Dibuat oleh Kelompok 08 | Mata Kuliah Pengembangan Aplikasi AI")


# ---------- Halaman: Terjemahkan ----------
def halaman_terjemah():
    if "aceh_ke_indo" not in st.session_state:
        st.session_state.aceh_ke_indo = True
    if "hasil_terjemah" not in st.session_state:
        st.session_state.hasil_terjemah = ""

    def tukar_arah():
        hasil_lama = st.session_state.hasil_terjemah.replace("*", "")
        st.session_state.teks_input = "" if "[" in hasil_lama else hasil_lama
        st.session_state.aceh_ke_indo = not st.session_state.aceh_ke_indo
        st.session_state.hasil_terjemah = ""

    aceh_ke_indo = st.session_state.aceh_ke_indo
    asal = "Bahasa Aceh" if aceh_ke_indo else "Bahasa Indonesia"
    tujuan = "Bahasa Indonesia" if aceh_ke_indo else "Bahasa Aceh"
    arah = f"{asal} ➡️ {tujuan}"

    h1, h2, h3 = st.columns([5, 1, 5])
    with h1:
        st.markdown(f'<div class="kotak-bahasa">{asal}</div>', unsafe_allow_html=True)
    with h2:
        st.button("⇄", on_click=tukar_arah, use_container_width=True,
                  help="Tukar arah terjemahan")
    with h3:
        st.markdown(f'<div class="kotak-bahasa">{tujuan}</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([6, 5])
    with col1:
        teks_input = st.text_area("Ketik di sini...", height=150, key="teks_input")
    with col2:
        if st.button("Translate ➡️", use_container_width=True):
            hasil = []
            for kata in teks_input.split():
                kata_bersih = kata.strip(".,?!")
                if not kata_bersih:
                    continue
                if aceh_ke_indo:
                    arti, pasti = cari_kata(kata_bersih)
                else:
                    arti, pasti = cari_kata_balik(kata_bersih)
                if arti is None:
                    hasil.append(f"[{kata_bersih}?]")
                elif pasti:
                    hasil.append(arti)
                else:
                    hasil.append(f"{arti}*")
            st.session_state.hasil_terjemah = " ".join(hasil)
            if user:
                simpan_riwayat(user["id"], f"[{arah}] {teks_input}",
                               st.session_state.hasil_terjemah)

        st.text_area("Hasil:",
                     st.session_state.hasil_terjemah or "Hasil akan muncul di sini...",
                     height=150, disabled=not st.session_state.hasil_terjemah)

        if st.session_state.hasil_terjemah:
            st.caption("Tanda * = tebakan karena ejaan mirip. Tanda [ ? ] = belum ada di kamus. "
                       "Tanda / = ada beberapa padanan kata. "
                       "Kata yang belum ada bisa ditambahkan di menu Tambah/Update Kata.")


# ---------- Halaman: Lihat Isi Kamus ----------
def halaman_kamus():
    cur = pg.cursor()
    cur.execute("SELECT aceh, indonesia FROM kamus ORDER BY aceh")
    df = pd.DataFrame(cur.fetchall(), columns=["Aceh", "Indonesia"])
    st.subheader("Isi Kamus")
    cari = st.text_input("🔎 Cari kata (Aceh atau Indonesia)")
    if cari:
        df = df[df["Aceh"].str.contains(cari, case=False) |
                df["Indonesia"].str.contains(cari, case=False)]
    st.write("Jumlah kata:", len(df))
    st.dataframe(df, use_container_width=True, hide_index=True)


# ---------- Halaman: Tambah/Update Kata ----------
def halaman_tambah():
    st.subheader("Tambah atau Perbarui Kosakata")
    st.caption("Kata baru akan ditambahkan. Kalau kata Aceh sudah ada, artinya diperbarui. "
               "Kata tidak bisa dihapus dari sini.")

    k_aceh = st.text_input("Kata bahasa Aceh", key="k_aceh").strip()

    arti_lama = ""
    if k_aceh:
        cur = pg.cursor()
        cur.execute("SELECT indonesia FROM kamus WHERE aceh = %s", (k_aceh,))
        row = cur.fetchone()
        if row:
            arti_lama = row[0]
            st.info(f"Kata ini sudah ada. Arti sekarang: **{arti_lama}**. "
                    "Isi kolom di bawah untuk memperbarui.")
        else:
            st.caption("Kata ini belum ada di kamus, akan ditambahkan sebagai kata baru.")

    k_indo = st.text_input("Arti dalam bahasa Indonesia", value=arti_lama,
                           key=f"k_indo_{k_aceh}")

    if st.button("💾 Simpan"):
        ok, pesan = simpan_kata(k_aceh, k_indo)
        if ok:
            st.success(pesan)
        else:
            st.error(pesan)


# ---------- Halaman: Login ----------
def halaman_login():
    st.subheader("Login")
    st.caption("Tidak wajib. Login dipakai untuk mencatat riwayat, dashboard, dan pengaturan akun.")
    form_login()


# ---------- Halaman: Pengaturan Akun ----------
def halaman_pengaturan():
    st.subheader("Informasi Akun")
    st.write(f"**Username:** {user['username']}")
    st.write(f"**Peran:** {user['peran']}")

    st.divider()
    st.subheader("Ubah Nama")
    nama_baru = st.text_input("Nama baru", value=user["nama"], key="nama_baru")
    if st.button("Simpan Nama"):
        ok, pesan = ubah_nama(user["id"], nama_baru)
        if ok:
            st.session_state.user["nama"] = nama_baru.strip()
            st.success(pesan)
        else:
            st.error(pesan)

    st.divider()
    st.subheader("Ganti Password")
    p_lama = st.text_input("Password lama", type="password", key="p_lama")
    p_baru = st.text_input("Password baru", type="password", key="p_baru")
    if st.button("Ganti Password"):
        ok, pesan = ganti_password(user["id"], p_lama, p_baru)
        (st.success if ok else st.error)(pesan)


# ---------- Halaman: Dashboard ----------
def halaman_dashboard():
    st.subheader(f"Dashboard {user['nama']}")
    c1, c2 = st.columns(2)
    c1.metric("🔁 Terjemahan Saya", total_riwayat(user["id"]))
    cur = pg.cursor()
    cur.execute("SELECT COUNT(*) FROM kamus")
    c2.metric("📚 Total Kata di Kamus", cur.fetchone()[0])

    st.subheader("Aktivitas per hari")
    data_hari = jumlah_per_hari(user["id"])
    if data_hari:
        df_hari = pd.DataFrame(data_hari, columns=["Hari", "Jumlah"]).set_index("Hari")
        st.bar_chart(df_hari)
    else:
        st.info("Belum ada terjemahan. Coba terjemahkan sesuatu dulu.")

    st.subheader("Riwayat terjemahan terakhir")
    data_riwayat = ambil_riwayat(user["id"])
    if data_riwayat:
        st.dataframe(pd.DataFrame(data_riwayat, columns=["Waktu", "Bahasa Aceh", "Hasil"]),
                     use_container_width=True, hide_index=True)


def halaman_ai():
    st.subheader("🤖 Terjemahan AI berbasis Kamus (RAG)")
   # st.caption("AI lokal (Ollama) menyusun kalimat natural, arti kata tetap berpatokan "
    #           "pada database. Kata baru dari AI masuk database setelah kamu setujui.")

    arah_ai = st.radio("Arah", ["Aceh ➡️ Indonesia"], horizontal=True)
    teks = st.text_area("Kalimat bahasa Aceh", height=120, key="teks_ai")

    if st.button("🤖 Terjemahkan dengan AI", use_container_width=True, key="btn_ai"):
        if not teks.strip():
            st.warning("Isi kalimatnya dulu.")
        else:
            with st.spinner("AI sedang menerjemahkan..."):
                try:
                    st.session_state.hasil_ai = terjemah_ai(pg, teks)
                except Exception as e:
                    st.session_state.hasil_ai = None
                    st.error(f"AI belum bisa dipanggil. Pastikan Ollama berjalan. ({e})")

    if st.session_state.get("hasil_ai"):
        data, ditemukan, tidak_ada = st.session_state.hasil_ai
        st.success(data.get("terjemahan", ""))

        with st.expander("📖 Kamus yang dipakai sebagai patokan (dari database)"):
            if ditemukan:
                st.dataframe(pd.DataFrame(ditemukan)[["kata_input", "aceh", "indonesia", "jenis"]],
                             use_container_width=True, hide_index=True)
            else:
                st.write("Tidak ada kata yang cocok di kamus. AI menebak dari konteks.")

        saran = [s for s in data.get("kata_baru", []) if s.get("saran_arti")]
        if saran:
            st.subheader("💡 Saran kata baru dari AI")
            st.caption("Periksa dulu. Kalau benar, klik Setujui supaya masuk database.")
            for i, s in enumerate(saran):
                c1, c2, c3 = st.columns([2, 3, 1])
                c1.write(f"**{s['aceh']}**")
                arti_edit = c2.text_input("Arti", value=s["saran_arti"], key=f"saran_{i}",
                                          label_visibility="collapsed")
                if c3.button("Setujui", key=f"ok_{i}"):
                    ok, pesan = simpan_kata(s["aceh"], arti_edit)
                    (st.success if ok else st.error)(pesan)


# ---------- Pilih halaman ----------
if menu == "🔤 Terjemahkan":
    halaman_terjemah()
elif menu == "📚 Lihat Isi Kamus":
    halaman_kamus()
elif menu == "➕ Tambah/Update Kata":
    halaman_tambah()
elif menu == "🔐 Login (opsional)":
    halaman_login()
elif menu == "⚙️ Pengaturan Akun" and user:
    halaman_pengaturan()
elif menu == "📊 Dashboard" and user:
    halaman_dashboard()
elif menu == "🤖 Terjemahan AI":
    halaman_ai()    