import re

normalisasi = {
    "yg": "yang",
    "ga": "tidak",
    "gak": "tidak",
    "gk": "tidak",
    "nggak": "tidak",
    "tdk": "tidak",
    "tak": "tidak",
    "aja": "saja",
    "utk": "untuk",
    "tp": "tapi",
    "dr": "dari",
    "bgt": "banget",
    "krn": "karena",
    "dgn": "dengan",
    "duit": "uang",
    "jd": "jadi",
    "pake": "pakai",
    "blm": "belum",
    "org": "orang",
    "dlm": "dalam",
    "jgn": "jangan",
    "sm": "sama",
    "bkn": "bukan",
}


# Bersihkan satu tweet dan ganti bentuk informal pada tingkat token.
def bersihkan_teks(teks):
    teks = re.sub(r"https?://\S+", " ", teks.lower())
    teks = teks.encode("ascii", errors="ignore").decode("ascii").replace("#", "")
    token = re.findall("[a-z0-9]+", teks)
    return " ".join(normalisasi.get(kata, kata) for kata in token)


# Contoh dari data uji v2. Nomor pasangan memudahkan penelusuran hasil asli.
# Prediksi dihitung ulang saat pengguna memilih contoh.
CONTOH = {
    # pair_007113 dan pair_007114
    "Di luar kedua aspek": "MBG di Tangsel, Tujuh Sekolah Hasilkan Sampah Organik 50 Kilogram",
    # pair_004939 dan pair_004940
    "Distribusi saja": "Target MBG kali ini tepat sasaran.",
    # pair_000723 dan pair_000724
    "Makanan saja": "SDN di Malang Kembalikan Menu MBG Diduga Basi",
    # pair_000425 dan pair_000426
    "Dukungan": "Dukungan datang dari BEM Soloraya untuk program MBG. Fokus mereka jelas: bukan menyalahkan, tapi memastikan program makan bergizi ini benar-benar tepat sasaran dan aman bagi anak-anak Indonesia. 🍛✨",
    # pair_002695 dan pair_002696
    "Kritik": "Penrad Siagian Soroti Masalah Serius Program MBG: Dari Keracunan hingga Ketidaktepatan Sasaran",
}
