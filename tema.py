import base64
from pathlib import Path

import streamlit as st

# ===== TULISAN BANNER =====
JUDUL = "🕌 Aceh Translate"
SUBJUDUL = "Penerjemah Bahasa Aceh ➡️ Bahasa Indonesia"
# ==========================

# ===== PENGATURAN WALLPAPER =====
NAMA_FOTO = "rumah_aceh.jpg.jpeg"
GELAP_LATAR = 0.15     # 0 = foto asli, 1 = hitam. Makin kecil makin jelas
GELAP_PANEL = 0.60     # kegelapan panel isi. Makin kecil foto makin tembus
# ================================


def _css_wallpaper():
    foto = Path(__file__).with_name(NAMA_FOTO)
    if not foto.exists():
        st.sidebar.warning(f"Foto {NAMA_FOTO} tidak ditemukan di folder app.py")
        return ""
    b64 = base64.b64encode(foto.read_bytes()).decode()
    return f"""
    .stApp {{
        background-image: linear-gradient(
            rgba(15, 15, 15, {GELAP_LATAR}),
            rgba(15, 15, 15, {GELAP_LATAR})
        ), url("data:image/jpeg;base64,{b64}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }}
    """


def pasang_tema():
    css = Path(__file__).with_name("tema.css").read_text(encoding="utf-8")
    css = css.replace("rgba(10, 18, 13, 0.85)", f"rgba(10, 18, 13, {GELAP_PANEL})")
    st.markdown(f"<style>{css}\n{_css_wallpaper()}</style>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="banner"><h1>{JUDUL}</h1><p>{SUBJUDUL}</p></div>',
        unsafe_allow_html=True,
    )