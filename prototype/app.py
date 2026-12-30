"""RasaMBG — alur utama analisis satu tweet."""

import streamlit as st

from src.loading import awal, indikator


# Isi kotak teks saat pengguna memilih contoh.
def pilih_contoh(teks):
    st.session_state.tweet = teks
    st.session_state.contoh_baru = True


# Terima tweet yang diketik pengguna atau dipilih dari contoh.
def masukan_tweet():
    from src.teks import CONTOH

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
            placeholder=CONTOH["Makanan saja"],
            label_visibility="collapsed",
        )
        st.caption(
            "Contoh diambil dari tweet data uji. Pilih Dukungan atau Kritik untuk melihat kedua aspek dalam satu tweet."
        )
        kirim = st.button(
            "Analisis tweet", type="primary", icon=":material/analytics:", use_container_width=True
        )

    contoh_baru = st.session_state.pop("contoh_baru", False)
    return teks, kirim or contoh_baru


# Tampilkan satu kartu per aspek dan diagram berdasarkan tweet yang sama.
def tampilkan_hasil(teks, bersih, rincian, tokenizer, petunjuk):
    from src.berkas import buat_tabel, unduh
    from src.tampilan import diagram, kartu

    hasil = rincian.mean(axis=0)
    st.html('<div class="title">Hasil analisis</div>')
    for i, kolom in enumerate(st.columns(2)):
        with kolom:
            kartu(i, hasil[i], petunjuk[i])

    unduh(buat_tabel([teks], [hasil]), "unduh_satu")
    with st.container(key="penjelasan"):
        st.html('<div class="title">Bagaimana model menentukan sentimen?</div>')
        diagram(teks, bersih, rincian, tokenizer)


# Setelah tombol ditekan, bersihkan teks dan jalankan model di perangkat ini.
def analisis_tweet(model, identitas):
    from src.model import ASPEK, skor_per_model
    from src.penjelasan import uji_frasa
    from src.teks import bersihkan_teks

    teks, kirim = masukan_tweet()
    panel = st.empty()
    bersih = bersihkan_teks(teks)
    if not bersih:
        st.info("Tulis beberapa kata tentang MBG atau pilih salah satu contoh.")
        return

    # Simpan hasil hanya untuk teks dan bobot yang sama.
    sesi = st.session_state
    identitas = (identitas, "sorotan-polaritas")
    if kirim or (
        sesi.get("sumber_hasil", (None,))[0] == teks and sesi.sumber_hasil != (teks, identitas)
    ):
        indikator(panel, "Menganalisis tweet", "Menilai distribusi dan kualitas pangan…")
        try:
            hasil = skor_per_model(model, [bersih])[:, 0]
            sesi.petunjuk = uji_frasa(model, bersih, hasil.mean(axis=0))
            sesi.hasil = hasil
            sesi.sumber_hasil = (teks, identitas)
        finally:
            panel.empty()

    if sesi.get("sumber_hasil") != (teks, identitas):
        st.info("Tekan Analisis tweet untuk membaca teks yang baru.")
        return

    tokenizer = model.tokenizer
    if len(tokenizer(bersih, ASPEK[1], verbose=False)["input_ids"]) > 128:
        st.warning("Tweet ini terlalu panjang. Sebagian teks di akhir mungkin tidak terbaca.")
    with panel.container():
        tampilkan_hasil(teks, bersih, sesi.hasil, tokenizer, sesi.petunjuk)


# Muat model sekali, lalu gunakan bersama untuk tweet dan unggahan.
def main():
    st.set_page_config(page_title="RasaMBG · Analisis sentimen", page_icon="🍱", layout="wide")
    pembuka = awal()
    from src.berkas import halaman_berkas
    from src.model import daftar_model, identitas_model, muat_model
    from src.tampilan import kepala, panduan

    try:
        pilihan = daftar_model()
        if not pilihan:
            raise FileNotFoundError("Tidak menemukan ensemble.json atau indobert_baseline/indobert_mbg.pt di repositori model.")
        folder = kepala(pilihan)
        identitas = identitas_model(folder)
        if st.session_state.get("siap") not in (None, identitas):
            indikator(pembuka, "Menyiapkan RasaMBG", "Memuat model baru…")
        model = muat_model(folder, identitas)
        st.session_state.siap = identitas
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"Gagal memuat model: {exc}", flush=True)
        st.error("Aplikasi belum bisa membaca tweet. Periksa kelengkapan berkas model.")
        return

    finally:
        pembuka.empty()

    tunggal, kumpulan, bantuan = st.tabs(["Satu tweet", "Excel atau CSV", "Cara kerja"])
    with tunggal:
        analisis_tweet(model, identitas)
    with kumpulan, st.container(key="bulk"):
        halaman_berkas(model)
    with bantuan:
        panduan()


if __name__ == "__main__":
    main()
