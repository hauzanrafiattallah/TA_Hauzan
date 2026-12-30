"""Baca Excel atau CSV dan unduh hasil analisis dalam format Excel."""

import csv
from io import BytesIO
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import ParseError

import pandas as pd
import streamlit as st

from src.loading import indikator
from src.model import ASPEK, HOME, LABEL, prediksi
from src.tampilan import colors
from src.teks import bersihkan_teks

MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# Hindari teks yang dibaca sebagai rumus saat hasil dibuka di Excel.
def aman(teks):
    if teks.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + teks
    return teks


# Susun satu baris hasil per aspek agar pasangan mudah diperiksa.
def buat_tabel(teks, hasil):
    baris = []
    for nomor, (tweet, pasangan) in enumerate(zip(teks, hasil), 1):
        for aspek, skor in zip(ASPEK, pasangan):
            baris.append(
                {
                    "No. tweet": nomor,
                    "Teks": aman(tweet),
                    "Aspek": aspek.capitalize(),
                    "Prediksi": LABEL[int(skor.argmax())],
                    **dict(zip(LABEL, skor.tolist())),
                }
            )
    return pd.DataFrame(baris)


# Simpan skor asli untuk pengguna yang ingin memeriksa hasilnya.
def unduh(frame, key):
    data = BytesIO()
    frame.to_excel(data, index=False, engine="openpyxl", sheet_name="Hasil MBG")
    st.download_button(
        "Unduh hasil Excel (.xlsx)",
        data.getvalue(),
        "hasil_mbg.xlsx",
        MIME_XLSX,
        icon=":material/download:",
        on_click="ignore",
        key=key,
    )


# Batasi jumlah tweet agar aplikasi tetap nyaman digunakan di laptop.
def baca_berkas(file):
    if file.size > 2_000_000:
        raise ValueError("Ukuran file melebihi 2 MB.")
    isi = file.getvalue()
    opsi = dict(dtype=str, keep_default_na=False, nrows=501)
    if file.name.lower().endswith(".xlsx"):
        with ZipFile(BytesIO(isi)) as arsip:
            if sum(item.file_size for item in arsip.infolist()) > 32_000_000:
                raise ValueError("Isi Excel terlalu besar.")
        df = pd.read_excel(BytesIO(isi), engine="openpyxl", **opsi)
    else:
        pemisah = ";" if b";" in isi.split(b"\n")[0] else ","
        df = pd.read_csv(BytesIO(isi), sep=pemisah, **opsi)
    if not 0 < len(df) <= 500:
        raise ValueError("Gunakan 1 sampai 500 baris.")
    return df


# Proses delapan tweet sekaligus untuk membatasi pemakaian memori.
def analisis_berkas(model, teks, bersih):
    bar = st.empty()
    hasil = []
    total = len(teks)
    try:
        for awal in range(0, total, 8):
            indikator(bar, "Menganalisis tweet", f"{awal} dari {total} tweet selesai", awal, total)
            hasil.extend(prediksi(model, bersih[awal : awal + 8]))
        indikator(bar, "Menyiapkan hasil", f"{total} tweet selesai", total, total)
        tabel = buat_tabel(teks, hasil)
    finally:
        bar.empty()
    jumlah = pd.crosstab(tabel.Aspek, tabel.Prediksi).reindex(columns=LABEL, fill_value=0)
    st.markdown("**Jumlah tweet menurut sentimen**")
    st.bar_chart(jumlah, color=colors, horizontal=True, stack=True, height=190)
    for aspek, nilai in jumlah.iterrows():
        rincian = " · ".join(f"{nilai[k]} {k.lower()}" for k in LABEL)
        st.write(f"**{aspek}** — {rincian}")
    unduh(tabel, "unduh_banyak")


# Terima file dan minta pengguna memilih kolom yang berisi tweet.
def halaman_berkas(model):
    st.subheader("Baca beberapa tweet sekaligus")
    st.write(
        "Siapkan satu tweet per baris dengan nama kolom di baris pertama. "
        "Untuk Excel, gunakan lembar pertama. Maksimal 500 tweet dan 2 MB."
    )
    st.download_button(
        "Unduh contoh Excel (.xlsx)",
        (HOME / "data" / "contoh_mbg.xlsx").read_bytes(),
        "contoh_mbg.xlsx",
        MIME_XLSX,
        on_click="ignore",
    )
    st.caption("Contoh dipilih dari data uji untuk demonstrasi. Gunakan data uji lengkap untuk menilai akurasi.")
    file = st.file_uploader("Pilih file Excel atau CSV", type=["xlsx", "csv"])
    if not file:
        return
    try:
        df = baca_berkas(file)
    except (ValueError, csv.Error, BadZipFile, KeyError, OSError, ParseError, RuntimeError):
        st.error("Gunakan Excel (.xlsx) atau CSV UTF-8 berisi 1–500 tweet dengan ukuran maksimal 2 MB.")
        return
    awal = list(df.columns).index("raw_text") if "raw_text" in df else 0
    kolom = st.selectbox("Kolom berisi tweet", df.columns, index=awal)
    teks = df[kolom].tolist()
    bersih = [bersihkan_teks(t) for t in teks]
    salah = [str(i + 1) for i, t in enumerate(bersih) if not t or len(teks[i]) > 1000]
    if salah:
        st.warning(
            "Teks kosong atau melebihi 1.000 karakter pada nomor data " + ", ".join(salah[:10])
        )
        return
    st.caption(
        f"{len(teks)} tweet · {2 * len(teks)} hasil. Tweet yang terlalu panjang dapat terpotong."
    )
    if st.button("Analisis file", type="primary"):
        analisis_berkas(model, teks, bersih)
