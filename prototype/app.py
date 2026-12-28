"""RasaMBG — alur utama analisis satu tweet."""

import streamlit as st

from src.berkas import buat_tabel, halaman_csv, unduh
from src.model import ASPEK, BASE, muat_model, pilih_model, skor_per_model
from src.tampilan import diagram, kartu, kepala, panduan
from src.teks import CONTOH, bersihkan_teks


# Isi kotak teks saat pengguna memilih contoh.
def pilih_contoh(teks):
    st.session_state.tweet = teks
    st.session_state.contoh_baru = True


# Terima tweet yang diketik pengguna atau dipilih dari contoh.
def masukan_tweet():
    if "tweet" not in st.session_state:
        pilih_contoh(CONTOH["Distribusi saja"])

    with st.container(key="composer"):
        st.html('<div class="title">Tulis tweet atau pilih contoh</div>')
        with st.container(key="actions"):
            for kolom, (judul, isi) in zip(st.columns([1.25, 1, 1, 0.9, 1.1]), CONTOH.items()):
                kolom.button(
                    judul, help=isi, on_click=pilih_contoh, args=(isi,), use_container_width=True
                )

        teks = st.text_area(
            "Teks tweet",
            key="tweet",
            height=100,
            max_chars=1000,
            placeholder="Misalnya, pembagian MBG lancar, tapi nasinya sudah dingin.",
            label_visibility="collapsed",
        )
        kirim = st.button(
            "Analisis tweet", type="primary", icon=":material/analytics:", use_container_width=True
        )

    contoh_baru = st.session_state.pop("contoh_baru", False)
    return teks, kirim or contoh_baru


# Tampilkan satu kartu per aspek dan diagram berdasarkan tweet yang sama.
def tampilkan_hasil(teks, bersih, rincian):
    hasil = rincian.mean(axis=0)
    st.html('<div class="title">Hasil analisis</div>')
    for i, kolom in enumerate(st.columns(2)):
        with kolom:
            kartu(i, hasil[i])

    st.caption(
        "Netral bisa berarti aspek tersebut tidak dibahas atau tidak mendapat pujian maupun keluhan. Skor tinggi pun bisa keliru."
    )
    with st.expander("Bagaimana tweet ini dibaca?", expanded=True):
        diagram(teks, bersih, rincian)
    unduh(buat_tabel([teks], [hasil]), "unduh_satu")


# Setelah tombol ditekan, bersihkan teks dan jalankan model di perangkat ini.
def analisis_tweet(model, identitas):
    teks, kirim = masukan_tweet()
    bersih = bersihkan_teks(teks)
    if not bersih:
        st.info("Tulis beberapa kata tentang MBG atau pilih salah satu contoh.")
        return

    # Simpan hasil hanya untuk teks dan bobot yang sama.
    sesi = st.session_state
    if kirim:
        with st.spinner("Membaca opini tentang pembagian dan makanan…"):
            sesi.hasil = skor_per_model(model, [bersih])[:, 0]
            sesi.sumber_hasil = (teks, identitas)

    if sesi.get("sumber_hasil") != (teks, identitas):
        st.info("Tekan Analisis tweet untuk membaca teks yang baru.")
        return

    tokenizer = model.tokenizer
    if len(tokenizer(bersih, ASPEK[1], verbose=False)["input_ids"]) > 128:
        st.warning("Tweet ini terlalu panjang. Sebagian teks di akhir mungkin tidak terbaca.")
    tampilkan_hasil(teks, bersih, sesi.hasil)


# Muat model lokal sekali, lalu gunakan bersama untuk tweet dan CSV.
def main():
    st.set_page_config(page_title="RasaMBG · Analisis sentimen", page_icon="🍱", layout="wide")
    try:
        folder, identitas = pilih_model()
        with st.spinner("Menyiapkan aplikasi…"):
            model = muat_model(folder, identitas)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"Gagal memuat model: {exc}")
        st.error("Aplikasi belum bisa membaca tweet. Periksa kelengkapan berkas model.")
        return

    kepala(supcon=folder != BASE)
    tunggal, kumpulan, bantuan = st.tabs(["Satu tweet", "File CSV", "Cara kerja"])
    with tunggal:
        analisis_tweet(model, identitas)
    with kumpulan, st.container(key="bulk"):
        halaman_csv(model)
    with bantuan:
        panduan()


if __name__ == "__main__":
    main()
