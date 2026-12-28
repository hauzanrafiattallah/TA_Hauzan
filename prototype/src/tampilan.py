import base64
from html import escape

import streamlit as st

from src.model import ASPEK, HOME, LABEL

colors = ["#d05647", "#527295", "#078162"]
icons = [
    '<path d="M2 6h12v12H9m-5 0H2V6m12 4h4l4 5v3h-2m-4 0h-2"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="18" cy="18" r="2.5"/>',
    '<path d="M12 8c-9-5-12 5-5 13 2 2 3 0 5 0s3 2 5 0c7-8 4-18-5-13ZM12 8c0-4 2-6 6-6q0 5-6 6Z"/>',
    '<path d="M2 11h20q-2 9-10 9T2 11ZM8 21h8M7 8q0-5 5 0m0 0q1-5 5 0M12 6Q8 1 5 3q1 4 7 3Zm0 0q1-5 7-4-2 5-7 4Z"/>',
]


# Gambar ikon garis untuk setiap aspek dan identitas aplikasi.
def icon(i):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{["#286299", "#b0641c", "#ffffff"][i]}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">{icons[i]}</svg>'
    data = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{data}" width="24" height="24" alt="">'


# Ubah persentase ke format angka Indonesia.
def pct(value):
    return f"{100 * value:.2f}%".replace(".", ",")


# Tampilkan hasil per aspek dengan skala probabilitas yang sama.
def kartu(i, probs):
    j = int(probs.argmax())
    rows = ""
    for k in [2, 1, 0]:
        rows += f'<div class="row"><span>{LABEL[k]}</span><div class="bar"><div style="width:{100 * probs[k]}%;background:{colors[k]}"></div></div><b>{pct(probs[k])}</b></div>'
    st.html(f"""<div class="card"><div class="aspect"><div class="pict {"food" if i else ""}">{icon(i)}</div>{ASPEK[i].capitalize()}</div>
    <div class="value" style="color:{colors[j]}">{LABEL[j]} <small>Skor {pct(probs[j])}</small></div>{rows}</div>""")


# Muat ilustrasi dan gaya halaman dari folder lokal.
def kepala(supcon):
    aset = HOME / "assets"
    gambar = base64.b64encode((aset / "bekal.svg").read_bytes()).decode()
    css = (aset / "style.css").read_text().replace("ART", gambar)
    st.html(f"<style>{css}</style>")
    status = "IndoBERT + SupCon" if supcon else "Analisis lokal"
    st.html(f"""
        <div class="top">
          <div class="brand"><div class="logo">{icon(2)}</div><span>Rasa<em>MBG</em></span></div>
          <div class="model"><div class="dot"></div>{status}</div>
        </div>
        <div style="height:20px"></div>
        <div class="hero">
          <div class="kicker">Program Makan Bergizi Gratis</div>
          <strong>Satu tweet, dua aspek.</strong>
          <div class="desc">Apa kata orang tentang pembagian dan kualitas makanan MBG?
          Coba satu tweet untuk melihat penilaian keduanya.</div>
        </div>
    """)


# Gunakan isi tweet dan prediksi yang sama dengan kartu hasil.
def diagram(teks, bersih, hasil):
    cabang = ""
    pertanyaan = ["Bagaimana pembagiannya?", "Bagaimana makanannya?"]
    for i, skor in enumerate(hasil):
        j = int(skor.argmax())
        cabang += f"""
            <div class="sisi">
              <div class="pict {"food" if i else ""}">{icon(i)}</div>
              <strong>{ASPEK[i].capitalize()}</strong>
              <span>{pertanyaan[i]}</span>
              <b style="color:{colors[j]}">↓ &nbsp; {LABEL[j]}</b>
            </div>"""
    st.html(f"""
        <div class="alur">
          <div class="langkah"><b>Tweet asli</b>{escape(teks)}</div>
          <div class="panah">↓</div>
          <div class="langkah"><b>Teks setelah dirapikan</b>{escape(bersih)}</div>
          <div class="panah">↓</div>
          <div class="pusat">Satu tweet dibaca dua kali</div>
          <div class="garis"></div>
          <div class="cabang">{cabang}</div>
        </div>
    """)
    st.caption(
        "Aplikasi menghapus tautan dan tanda baca serta merapikan singkatan. Misalnya, “gak” menjadi “tidak”. Setiap aspek mendapat penilaian sendiri."
    )


# Jelaskan arti hasil dengan contoh yang dekat dengan pengalaman pengguna.
def panduan():
    with st.container(key="research"):
        st.subheader("Apa yang dinilai?")
        st.write(
            "**Distribusi** mencakup kapan makanan sampai, siapa yang menerima, dan bagaimana pembagiannya. **Kualitas pangan** mencakup rasa, kesegaran, kebersihan, dan kondisi makanan."
        )
        st.markdown("#### Contoh membaca hasil")
        st.info("“Pembagian MBG di sekolah kami sangat tertib dan merata.”")
        st.write(
            "Kata **tertib dan merata** memuji pembagian, jadi sentimen distribusinya positif. Tidak ada komentar tentang makanannya, jadi kualitas pangan masuk kategori netral."
        )
        st.write(
            "Netral juga bisa berarti topiknya disebut tanpa pujian atau keluhan. Misalnya, “Menu hari ini nasi dan ayam.”"
        )
        st.markdown("#### Kapan perlu membaca ulang?")
        st.markdown("""
- **Sindiran.** “Hebat, makan siang baru sampai sore.” Kata *hebat* bisa terbaca sebagai pujian.
- **Opini campuran.** “Pembagiannya lancar, tapi nasinya basi.” Pujian dan keluhan bisa tertukar atau terbaca sebagai satu penilaian.
- **Topik lain.** Keluhan soal anggaran bisa mendapat dua hasil netral karena aplikasi hanya menilai pembagian dan makanan.
        """)
        st.caption(
            "Skor tinggi berarti model lebih condong ke satu jawaban. Model tetap bisa keliru, jadi cocokkan hasil dengan isi tweet."
        )
