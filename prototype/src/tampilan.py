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


# Tampilkan asal skor tertinggi menggunakan angka dari prediksi saat ini.
def cabang_aspek(i, rincian):
    skor = rincian.mean(axis=0)
    pilihan = int(skor.argmax())
    pertanyaan = ["Bagaimana pembagiannya?", "Bagaimana makanannya?"]
    angka = ""
    if len(rincian) == 3:
        nilai = " · ".join(pct(p) for p in rincian[:, pilihan])
        angka = f"""<div class="tiga">Tiga skor untuk kelas {LABEL[pilihan].lower()}
                     <strong>{nilai}</strong>Rata-rata</div>"""
    return f"""
        <div class="sisi">
          <div class="pict {"food" if i else ""}">{icon(i)}</div>
          <strong>{ASPEK[i].capitalize()}</strong>
          <span>{pertanyaan[i]}</span>
          {angka}
          <b style="color:{colors[pilihan]}">{LABEL[pilihan]} · {pct(skor[pilihan])}</b>
        </div>"""


# Diagram selalu mengikuti teks yang baru dianalisis.
def diagram(teks, bersih, rincian):
    cabang = "".join(cabang_aspek(i, rincian[:, i]) for i in range(2))
    gabungan = len(rincian) == 3
    penjelasan = (
        "Tiga model memberi skor untuk negatif, netral, dan positif. "
        "Aplikasi menghitung rata-rata tiap pilihan. Pilihan dengan rata-rata tertinggi menjadi hasilnya."
        if gabungan
        else "Model memberi skor untuk negatif, netral, dan positif. Pilihan dengan skor tertinggi menjadi hasilnya."
    )
    st.html(f"""
        <div class="alur">
          <div class="langkah"><b>1 · Tweet yang kamu masukkan</b>{escape(teks)}</div>
          <div class="panah">↓</div>
          <div class="langkah"><b>2 · Teks dirapikan</b>{escape(bersih)}
            <small>Tautan dan tanda baca dihapus. Singkatan seperti “gak” diubah menjadi “tidak”.</small>
          </div>
          <div class="panah">↓</div>
          <div class="pusat">3 · Satu tweet, dua pertanyaan</div>
          <div class="keterangan">{penjelasan}</div>
          <div class="garis"></div>
          <div class="cabang">{cabang}</div>
        </div>
    """)
    st.caption(
        "Skor menunjukkan seberapa kuat model memilih suatu jawaban. Skor 90% tidak berarti 90% orang berpendapat sama."
    )


# Gunakan angka ilustrasi agar penjelasan tetap terpisah dari hasil prediksi.
def panduan():
    with st.container(key="research"):
        st.subheader("Dari tweet ke hasil")
        st.write("Coba baca kalimat ini dari dua sudut pandang.")
        st.html("""
          <div class="alur">
            <div class="langkah"><b>Contoh tweet</b>“MBG dibagikan tepat waktu, tapi lauknya sudah basi.”</div>
            <div class="garis"></div>
            <div class="cabang">
              <div class="sisi"><strong>Distribusi</strong><span>“tepat waktu”</span>
                <b style="color:#08765e">Pujian</b></div>
              <div class="sisi"><strong>Kualitas pangan</strong><span>“lauknya sudah basi”</span>
                <b style="color:#b94735">Keluhan</b></div>
            </div>
          </div>""")
        st.caption(
            "Ini contoh cara orang membaca kalimat. Hasil model bisa berbeda. Coba tombol Opini campuran di tab Satu tweet."
        )
        st.markdown("#### Apa yang dipelajari IndoBERT dan SupCon?")
        st.write(
            "IndoBERT membaca kata bersama kata di sekitarnya. Misalnya, “enak” dan “tidak enak” punya arti berbeda. Saat membaca tweet tadi, model juga diberi tahu apakah yang sedang dinilai pembagian atau makanannya."
        )
        st.write(
            "SupCon membantu saat latihan. Model belajar mengenali kemiripan pendapat meski kata-katanya berbeda. Contohnya, untuk pembagian makanan, dua keluhan ini menyampaikan hal yang sama."
        )
        st.html("""
          <div class="latihan">
            <div><b>Keluhan</b>“Paketnya telat.”<br>“Jam makan sudah lewat, paket belum sampai.”</div>
            <div><b>Pujian</b>“Paketnya selalu datang tepat waktu.”</div>
          </div>""")
        st.write(
            "Saat latihan, SupCon membantu model mendekatkan contoh dengan sentimen yang sama dan membedakannya dari sentimen lain. Saat kamu memasukkan tweet, model memakai pola yang sudah dipelajari."
        )
        st.markdown("#### Dari mana angka persentasenya?")
        st.write(
            "Pada versi IndoBERT + SupCon, tiga model yang dilatih terpisah membaca tweet yang sama. Masing-masing memberi tiga skor untuk setiap aspek."
        )
        st.html("""
          <div class="hitung">
            <b>Contoh hitungan untuk kualitas pangan</b>
            <span>Skor negatif dari tiga model</span>
            <strong>90% &nbsp; + &nbsp; 75% &nbsp; + &nbsp; 75%</strong>
            <span>Jumlahnya 240%. Dibagi tiga menjadi <b>80%</b>.</span>
            <div class="pita"><div></div><div></div><div></div></div>
            <span>Negatif 80% &nbsp; · &nbsp; Netral 15% &nbsp; · &nbsp; Positif 5%</span>
          </div>""")
        st.write(
            "Skor netral dan positif juga dirata-ratakan. Dalam contoh ini, negatif mendapat skor tertinggi, jadi hasilnya **Negatif**. Pembagian makanan dinilai secara terpisah."
        )
        st.caption(
            "Angka di atas hanya contoh. Skor yang sebenarnya muncul di bawah tweet yang kamu analisis."
        )
        st.divider()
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
