import bcrypt
import psycopg2
import streamlit as st


@st.cache_resource
def koneksi():
    return psycopg2.connect(host="localhost", port=5433, dbname="kamus_aceh",
                            user="postgres", password="aceh12345")


def daftar(username, nama, password):
    """Return (berhasil, pesan)."""
    username = username.strip().lower()
    if not username or not password:
        return False, "Username dan password tidak boleh kosong."
    hash_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    pg = koneksi()
    cur = pg.cursor()
    try:
        cur.execute(
            "INSERT INTO pengguna (username, password_hash, nama) VALUES (%s, %s, %s)",
            (username, hash_pw, nama.strip()),
        )
        pg.commit()
        return True, "Akun berhasil dibuat. Silakan login."
    except psycopg2.errors.UniqueViolation:
        pg.rollback()
        return False, "Username sudah dipakai."


def login(username, password):
    """Return dict pengguna kalau benar, None kalau salah."""
    pg = koneksi()
    cur = pg.cursor()
    cur.execute(
        "SELECT id, username, nama, peran, password_hash FROM pengguna WHERE username = %s",
        (username.strip().lower(),),
    )
    row = cur.fetchone()
    if row and bcrypt.checkpw(password.encode(), row[4].encode()):
        return {"id": row[0], "username": row[1], "nama": row[2], "peran": row[3]}
    return None


def ubah_nama(user_id, nama_baru):
    if not nama_baru.strip():
        return False, "Nama tidak boleh kosong."
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("UPDATE pengguna SET nama = %s WHERE id = %s", (nama_baru.strip(), user_id))
    pg.commit()
    return True, "Nama berhasil diubah."


def ganti_password(user_id, password_lama, password_baru):
    if not password_baru:
        return False, "Password baru tidak boleh kosong."
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("SELECT password_hash FROM pengguna WHERE id = %s", (user_id,))
    row = cur.fetchone()
    if not row or not bcrypt.checkpw(password_lama.encode(), row[0].encode()):
        return False, "Password lama salah."
    hash_baru = bcrypt.hashpw(password_baru.encode(), bcrypt.gensalt()).decode()
    cur.execute("UPDATE pengguna SET password_hash = %s WHERE id = %s", (hash_baru, user_id))
    pg.commit()
    return True, "Password berhasil diganti."


def simpan_riwayat(user_id, teks_aceh, hasil):
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("INSERT INTO riwayat (user_id, teks_aceh, hasil) VALUES (%s, %s, %s)",
                (user_id, teks_aceh, hasil))
    pg.commit()


def ambil_riwayat(user_id, batas=20):
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("""SELECT waktu, teks_aceh, hasil FROM riwayat
                   WHERE user_id = %s ORDER BY waktu DESC LIMIT %s""",
                (user_id, batas))
    return cur.fetchall()


def jumlah_per_hari(user_id):
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("""SELECT DATE(waktu) AS hari, COUNT(*) FROM riwayat
                   WHERE user_id = %s GROUP BY hari ORDER BY hari""", (user_id,))
    return cur.fetchall()


def total_riwayat(user_id):
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("SELECT COUNT(*) FROM riwayat WHERE user_id = %s", (user_id,))
    return cur.fetchone()[0]


def simpan_kata(aceh, indonesia):
    """Tambah kata baru, atau perbarui artinya kalau kata sudah ada. Return (berhasil, pesan)."""
    from normalisasi import normalisasi
    aceh, indonesia = aceh.strip(), indonesia.strip()
    if not aceh or not indonesia:
        return False, "Kata Aceh dan artinya tidak boleh kosong."
    pg = koneksi()
    cur = pg.cursor()
    cur.execute("SELECT 1 FROM kamus WHERE aceh = %s", (aceh,))
    ada = cur.fetchone() is not None
    cur.execute("""INSERT INTO kamus (aceh, aceh_norm, indonesia)
                   VALUES (%s, %s, %s)
                   ON CONFLICT (aceh) DO UPDATE SET indonesia = EXCLUDED.indonesia""",
                (aceh, normalisasi(aceh), indonesia))
    pg.commit()
    return True, ("Arti kata berhasil diperbarui." if ada else "Kata baru berhasil ditambahkan.")