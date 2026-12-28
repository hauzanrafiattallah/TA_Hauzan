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


# Contoh hanya mengisi kotak teks. Label dihitung saat aplikasi berjalan.
CONTOH = {
    "Di luar kedua aspek": "Besok ada rapat orang tua untuk membahas anggaran MBG.",
    "Distribusi saja": "Pembagian MBG di sekolah kami sangat tertib dan merata.",
    "Makanan saja": "Lauk MBG hari ini sudah basi dan baunya menyengat.",
    "Dua aspek": "Pembagian MBG tertib dan merata. Sayur dan buahnya juga segar!",
    "Opini campuran": "MBG dibagikan tepat waktu, tapi lauknya sudah basi.",
}
