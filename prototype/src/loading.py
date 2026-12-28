"""Indikator proses tanpa memuat pustaka model."""

from pathlib import Path

import streamlit as st

GAYA = (Path(__file__).resolve().parents[1] / "assets/loading.css").read_text()


# Untuk CSV, tampilkan jumlah tweet yang benar-benar selesai diproses.
def indikator(tempat, judul, keterangan, selesai=None, total=None):
    persen = "" if selesai is None else f"{100 * selesai / total:.0f}%"
    mode = "berjalan" if selesai is None else "terukur"
    tempat.html(f"""
        <style>{GAYA}</style>
        <div class="proses-mbg {mode}" role="status" aria-live="polite">
          <div class="gelombang" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>
          <div class="kabar"><strong>{judul}</strong><span>{keterangan}</span></div>
          <b>{persen}</b>
          <div class="lintasan"><div style="width:{persen or "35%"}"></div></div>
        </div>
    """)


# Beri umpan balik sejak sebelum PyTorch dan tokenizer siap digunakan.
def awal():
    tempat = st.empty()
    if "siap" not in st.session_state:
        indikator(tempat, "Menyiapkan RasaMBG", "Memuat model di perangkat ini…")
    return tempat
