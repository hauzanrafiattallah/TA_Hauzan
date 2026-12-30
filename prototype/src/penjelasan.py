"""Ukur perubahan peluang kelas awal setelah satu atau dua kata dihapus."""

from src.model import ASPEK, LABEL, prediksi


# Uji tiap posisi secara terpisah, termasuk ketika kata yang sama muncul lagi.
def variasi(kata):
    for panjang in (1, 2):
        if panjang >= len(kata):
            continue
        for i in range(len(kata) - panjang + 1):
            akhir = i + panjang
            yield " ".join(kata[i:akhir]), " ".join(kata[:i] + kata[akhir:])


# Pilih potongan yang paling menurunkan skor kelas positif atau negatif.
def uji_frasa(model, bersih, hasil):
    petunjuk = [None] * len(ASPEK)
    aktif = [
        (i, k)
        for i, k in enumerate(hasil.argmax(axis=1))
        if LABEL[k] != "Netral"
        and len(model.tokenizer(bersih, ASPEK[i], verbose=False)["input_ids"]) <= 128
    ]
    if not aktif:
        return petunjuk

    terbesar = [0.0] * len(ASPEK)
    daftar = list(variasi(bersih.split()))
    for awal in range(0, len(daftar), 8):
        kelompok = daftar[awal : awal + 8]
        skor = prediksi(model, [sisa for _, sisa in kelompok])
        for (frasa, _), baru in zip(kelompok, skor):
            for i, k in aktif:
                turun = float(hasil[i, k]) - float(baru[i, k])
                if turun > terbesar[i] and round(100 * turun, 2) > 0:
                    terbesar[i] = turun
                    petunjuk[i] = frasa
    return petunjuk
