import base64
from html import escape

import streamlit as st
import streamlit.components.v1 as komponen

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


# Kaitkan frasa dengan prediksi untuk tweet ini, bukan label kata secara terpisah.
def catatan_skor(utama, petunjuk):
    sentimen = LABEL[utama].lower()
    if sentimen == "netral":
        return "Model tidak menemukan pujian atau keluhan yang jelas untuk aspek ini."
    if petunjuk:
        frasa = escape(petunjuk[0])
        return f"Dalam tweet ini, <mark>“{frasa}”</mark> mendukung prediksi {sentimen}."
    return f"Model menilai sentimen terhadap aspek ini {sentimen}."


# Tampilkan hasil per aspek dengan skala probabilitas yang sama.
def kartu(i, probs, petunjuk):
    arti = [
        "Waktu pembagian, pemerataan, dan siapa yang menerima.",
        "Rasa, kesegaran, kebersihan, dan keamanan makanan.",
    ]
    utama = int(probs.argmax())
    baris = ""
    for k in [2, 1, 0]:
        sorotan = "terpilih" if k == utama else ""
        baris += f"""
            <div class="row {sorotan}">
                <span>{LABEL[k]}</span>
                <div class="bar">
                    <div style="width:{100 * probs[k]}%;background:{colors[k]}"></div>
                </div>
                <b>{pct(probs[k])}</b>
            </div>"""

    st.html(f"""
        <div class="card {LABEL[utama].lower()}">
            <div class="aspect">
                <div class="pict {"food" if i else ""}">{icon(i)}</div>
                <div>{ASPEK[i].capitalize()}<small>{arti[i]}</small></div>
            </div>
            <div class="value">
                <span>{LABEL[utama]}</span>
                <strong>{pct(probs[utama])}</strong>
            </div>
            <div class="alasan">{catatan_skor(utama, petunjuk)}</div>
            {baris}
        </div>
    """)


# Simpan pilihan dari tombol menu tanpa kolom pencarian.
def ganti_model(nama):
    st.session_state.nama_model = nama


# Muat ilustrasi dan gaya halaman dari folder lokal.
def kepala(pilihan):
    aset = HOME / "assets"
    gambar = base64.b64encode((aset / "bekal.svg").read_bytes()).decode()
    css = (aset / "style.css").read_text().replace("ART", gambar)
    st.html(f"<style>{css}</style>")
    # Popover Streamlit berada di luar area gulir. Tutup saat halaman bergeser.
    with st.container(key="perilaku_menu"):
        skrip = (aset / "menu.js").read_text()
        komponen.html(f"<script>{skrip}</script>", height=0)
    with st.container(key="navigasi"):
        merek, pemilih = st.columns([2, 1], vertical_alignment="center")
        merek.html(
            f'<div class="brand"><div class="logo">{icon(2)}</div><span>Rasa<em>MBG</em></span></div>'
        )
        nama = st.session_state.get("nama_model")
        if nama not in pilihan:
            nama = next(iter(pilihan))
        with pemilih.container(key=f"menu_model_{list(pilihan).index(nama)}"):
            st.html('<div class="label-model">Pilih model</div>')
            # Ganti posisi blok agar menu menutup setelah pengguna memilih model.
            menu = [st.empty() for _ in pilihan][list(pilihan).index(nama)]
            with menu.popover(nama, width="stretch"):
                for opsi in pilihan:
                    st.button(
                        opsi,
                        key=f"pilih_{opsi}",
                        on_click=ganti_model,
                        args=(opsi,),
                        icon=":material/check:" if opsi == nama else None,
                        disabled=opsi == nama,
                        width="stretch",
                    )
    st.html("""
        <div class="hero">
          <div class="kicker">Program Makan Bergizi Gratis</div>
          <strong>Satu tweet, dua aspek.</strong>
          <div class="desc">Apa kata orang tentang pembagian dan kualitas makanan MBG?
          Coba satu tweet untuk melihat penilaian keduanya.</div>
        </div>
    """)
    return pilihan[nama]


# Perlihatkan potongan teks yang benar-benar dihasilkan tokenizer.
def potongan_teks(tokenizer, bersih):
    token = tokenizer.tokenize(bersih)
    contoh = "".join(f"<span>{escape(t.removeprefix('##'))}</span>" for t in token[:12])
    if len(token) > 12:
        contoh += "<span>…</span>"
    return contoh


# Bandingkan dua skor tertinggi tanpa menebak kata yang memicu keputusan.
def keputusan(i, rincian):
    skor = rincian.mean(axis=0)
    utama = int(skor.argmax())
    kedua = max((k for k in range(3) if k != utama), key=lambda k: skor[k])
    detail = ""
    if len(rincian) == 3:
        nilai = " + ".join(pct(p) for p in rincian[:, utama])
        detail = f"<small>Rata-rata {LABEL[utama].lower()} · ({nilai}) ÷ 3</small>"
    return f"""
        <div class="ringkas {LABEL[utama].lower()}">
          <span>{ASPEK[i].capitalize()}</span>
          <div>{LABEL[utama]} <span>{pct(skor[utama])}</span></div>
          {detail}
          <small>Urutan kedua · {LABEL[kedua]} {pct(skor[kedua])}</small>
        </div>"""


# Susun langkah sesuai proses yang dipakai model aktif.
def diagram(teks, bersih, rincian, tokenizer):
    gabungan = len(rincian) == 3
    hasil = "".join(keputusan(i, rincian[:, i]) for i in range(2))
    latihan = ""
    pemilihan = "Label dengan skor tertinggi menjadi hasil untuk aspek itu."
    if gabungan:
        latihan = """<div class="catatan-model">Saat latihan, SupCon membantu ketiga model
        mengenali pendapat yang sejenis. Misalnya, “paketnya telat” dan “sudah siang,
        makanannya belum sampai” sama-sama menyampaikan keluhan.</div>"""
        pemilihan = (
            "Aplikasi merata-ratakan skor dari tiga model untuk setiap pilihan. "
            "Label dengan rata-rata tertinggi menjadi hasil untuk aspek itu."
        )

    st.html(f"""
      <ol class="proses-tweet">
        <li>
          <h4>Aplikasi merapikan tweet</h4>
          <p>Huruf diubah menjadi huruf kecil, tautan dan tanda baca dihapus. Beberapa singkatan juga dirapikan, misalnya “gak” menjadi “tidak”.</p>
          <div class="sejajar">
            <div class="kutipan"><small>Tweet asli</small>{escape(teks)}</div>
            <div class="kutipan"><small>Setelah dirapikan</small>{escape(bersih)}</div>
          </div>
        </li>
        <li>
          <h4>Tweet yang sama dinilai dari dua sisi</h4>
          <p>Aplikasi memasangkan tweet dengan dua topik. Masing-masing mendapat penilaian sendiri.</p>
          <div class="sejajar">
            <div class="topik"><div class="pict">{icon(0)}</div>
              <div>Distribusi<small>Bagaimana pembagiannya?</small></div></div>
            <div class="topik"><div class="pict food">{icon(1)}</div>
              <div>Kualitas pangan<small>Bagaimana makanannya?</small></div></div>
          </div>
        </li>
        <li>
          <h4>Teks dipecah menjadi bagian kecil</h4>
          <p>Aplikasi memecah tweet dan nama topik menjadi kata atau bagian kata. Setiap potongan punya kode angka yang dikenali IndoBERT. Misalnya, “mbg” bisa terbagi menjadi “mb” dan “g”.</p>
          <div class="keping">{potongan_teks(tokenizer, bersih)}</div>
        </li>
        <li>
          <h4>IndoBERT menilai makna kata dalam kalimat</h4>
          <p>Model menghubungkan setiap kata dengan kata di sekitarnya dan topik yang dinilai. Misalnya, “tidak enak” punya arti berbeda dari “enak” meski keduanya memuat kata yang sama.</p>
          {latihan}
        </li>
        <li>
          <h4>Skor menentukan hasil tiap aspek</h4>
          <p>Dari konteks tadi, model menilai seberapa cocok setiap pilihan, yaitu positif, netral, dan negatif. Aplikasi mengubah ketiga nilai itu menjadi persentase dengan total 100% sebelum pembulatan. {pemilihan}</p>
          <div class="sejajar">{hasil}</div>
        </li>
      </ol>
    """)
    st.caption(
        "Skor menunjukkan seberapa kuat model memilih suatu label. Skor 90% tidak berarti 90% orang berpendapat sama."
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
            "Ini contoh cara orang membaca kalimat. Hasil model bisa berbeda. Ketik kalimat di atas di tab Satu tweet untuk mencobanya."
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
