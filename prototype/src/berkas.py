"""Baca dan unduh hasil analisis CSV."""

import csv
from io import BytesIO

import pandas as pd
import streamlit as st

from src.loading import indikator
from src.model import ASPEK, LABEL, prediksi
from src.tampilan import colors
from src.teks import CONTOH, bersihkan_teks


# Hindari teks yang dibaca sebagai rumus saat CSV dibuka di Excel.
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
    data = frame.to_csv(index=False, quoting=csv.QUOTE_ALL).encode("utf-8-sig")
    st.download_button(
        "Unduh hasil CSV",
        data,
        "hasil_mbg.csv",
        "text/csv",
        icon=":material/download:",
        on_click="ignore",
        key=key,
    )


# Batasi jumlah tweet agar aplikasi tetap nyaman digunakan di laptop.
def baca_csv(file):
    if file.size > 2_000_000:
        raise ValueError("Ukuran file melebihi 2 MB.")
    isi = file.getvalue()
    pemisah = ";" if b";" in isi.split(b"\n")[0] else ","
    df = pd.read_csv(BytesIO(isi), dtype=str, keep_default_na=False, nrows=501, sep=pemisah)
    if not 0 < len(df) <= 500:
        raise ValueError("Gunakan 1 sampai 500 baris.")
    return df


# Proses delapan tweet sekaligus untuk membatasi pemakaian memori.
def analisis_csv(model, teks, bersih):
    bar = st.empty()
    hasil = []
    total = len(teks)
    try:
        for awal in range(0, total, 8):
            indikator(bar, "Menganalisis CSV", f"{awal} dari {total} tweet selesai", awal, total)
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
def halaman_csv(model):
    st.subheader("Baca beberapa tweet sekaligus")
    st.write(
        "Siapkan satu tweet per baris. Coba file contoh dulu untuk melihat formatnya. Maksimal 500 tweet dan 2 MB."
    )
    contoh = pd.DataFrame({"raw_text": list(CONTOH.values())})
    st.download_button(
        "Unduh contoh CSV",
        contoh.to_csv(index=False).encode("utf-8-sig"),
        "contoh_mbg.csv",
        "text/csv",
        on_click="ignore",
    )
    file = st.file_uploader("Pilih file CSV", type=["csv"])
    if not file:
        return
    try:
        df = baca_csv(file)
    except (ValueError, csv.Error):
        st.error("Gunakan CSV UTF-8 berisi 1–500 tweet dengan ukuran maksimal 2 MB.")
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
    if st.button("Analisis CSV", type="primary"):
        analisis_csv(model, teks, bersih)
