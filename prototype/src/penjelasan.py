"""Uji perubahan skor dengan menghapus satu frasa dari teks bersih."""

import re

from src.model import ASPEK, LABEL, prediksi

# Kandidat penjelasan harus sesuai aspek dan arah prediksi model.
# Nama program, kata benda umum, dan "bergizi" saja tidak menjadi petunjuk.
FRASA = {
    "distribusi": {
        "Positif": r"tepat sasaran|tepat waktu|terbagi merata|dibagikan merata|distribusi lancar|pembagian tertib|pembagiannya lancar",
        "Negatif": r"ketidaktepatan sasaran|salah sasaran|tidak tepat sasaran|tidak tepat waktu|tidak merata|tidak kebagian|belum sampai|datang terlambat|terlambat|telat",
    },
    "kualitas pangan": {
        "Positif": r"gizi seimbang|bergizi seimbang|aman dikonsumsi|layak dikonsumsi|masih segar|sangat enak|enak|lezat|higienis|segar",
        "Negatif": r"diduga basi|diduga keracunan|keracunan|basi|busuk|berulat|berjamur|bau menyengat|kurang matang|masih mentah|terlalu asin|hambar|gosong|tidak enak|kurang enak|tidak segar|tidak higienis|tidak layak dikonsumsi|tidak aman dikonsumsi",
    },
}


# Hindari potongan yang membalik makna, misalnya "enak" dalam "tidak enak".
def kandidat(teks, aspek, label):
    pola = FRASA[aspek].get(label)
    if not pola:
        return []
    pilihan = []
    for cocok in re.finditer(rf"\b(?:{pola})\b", teks):
        sebelum = teks[: cocok.start()]
        if re.search(
            r"\b(?:tidak|belum|bukan|kurang|tanpa|jangan|cegah|mencegah|hindari|menghindari|bebas dari|agar)(?: \w+){0,2} $",
            sebelum,
        ):
            continue
        frasa = cocok.group()
        if len(re.findall(rf"\b{re.escape(frasa)}\b", teks)) == 1:
            pilihan.append(frasa)
    return pilihan[:5]


# Ulangi inferensi tanpa frasa terkait, terpisah dari prediksi utama.
def uji_frasa(model, bersih, hasil):
    petunjuk = [None, None]
    percobaan = []
    for i, aspek in enumerate(ASPEK):
        if len(model.tokenizer(bersih, aspek, verbose=False)["input_ids"]) > 128:
            continue
        label = LABEL[int(hasil[i].argmax())]
        for frasa in kandidat(bersih, aspek, label):
            sisa = re.sub(rf"\b{re.escape(frasa)}\b", "", bersih, count=1)
            if sisa.strip():
                percobaan.append((i, frasa, " ".join(sisa.split())))

    if not percobaan:
        return petunjuk

    # Tampilkan hanya penurunan minimal lima poin persentase pada kelas terpilih.
    skor_baru = prediksi(model, [teks for _, _, teks in percobaan])
    for (i, frasa, _), skor in zip(percobaan, skor_baru):
        kelas = int(hasil[i].argmax())
        sesudah = float(skor[i, kelas])
        if hasil[i, kelas] - sesudah < 0.05:
            continue
        if petunjuk[i] is None or sesudah < petunjuk[i][1]:
            petunjuk[i] = (frasa, sesudah)
    return petunjuk
