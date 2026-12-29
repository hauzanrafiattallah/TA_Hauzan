"""Rekonstruksi pengumpulan tweet MBG berdasarkan metode dalam naskah TA.

Periode dan kata kunci mengikuti naskah. API, susunan kueri, serta batas kandidat
per bulan adalah pilihan implementasi ulang. Hasil pencarian dapat berubah.
Dokumentasi https://docs.x.com/x-api/posts/search-all-posts

1. Siapkan X_BEARER_TOKEN dengan akses pencarian arsip X.
2. Jalankan dengan argumen ambil untuk menyimpan kandidat di output/pengumpulan_mbg.
3. Periksa teks dan akun. Isi kolom keputusan dengan simpan, akun_pemerintah,
   spam, duplikat, atau tidak_relevan. Pertahankan ID sebagai teks.
4. Jalankan dengan argumen ekspor dan lokasi CSV yang sudah diperiksa.
"""

import argparse
import csv
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pengumpulan_mbg"
API = "https://api.x.com/2/tweets/search/all"
UTAMA = '(MBG OR "makan bergizi gratis")'
PENDUKUNG = "(makanan OR menu OR distribusi OR penyaluran)"
# Sertakan ungkapan yang lebih pendek hanya bila ada kata pendukung.
KUERI = f'({UTAMA} OR ("makan gratis" {PENDUKUNG})) lang:id -is:retweet'
KOLOM = ["id", "tweet_group_id", "tweet_id", "created_at", "raw_text", "clean_text"]
KEPUTUSAN = {"simpan", "akun_pemerintah", "spam", "duplikat", "tidak_relevan"}


# Pisahkan rentang per bulan agar pencarian mencakup seluruh tahun 2025.
def periode():
    for bulan in range(1, 13):
        awal = datetime(2025, bulan, 1, tzinfo=timezone.utc)
        akhir = datetime(2025 + bulan // 12, bulan % 12 + 1, 1, tzinfo=timezone.utc)
        yield awal.strftime("%Y-%m-%dT%H:%M:%SZ"), akhir.strftime("%Y-%m-%dT%H:%M:%SZ")


# Ambil satu halaman beserta nama akun untuk pemeriksaan sumber.
def halaman(token, parameter):
    permintaan = Request(
        f"{API}?{urlencode(parameter)}", headers={"Authorization": f"Bearer {token}"}
    )
    try:
        with urlopen(permintaan, timeout=60) as respons:
            data = json.load(respons)
    except HTTPError as exc:
        raise SystemExit(f"X API mengembalikan HTTP {exc.code}. Periksa akses dan kuota.") from exc
    if data.get("errors"):
        raise SystemExit(f"Pencarian tidak lengkap. Periksa respons X API: {data['errors']}")
    return data


# Tulis kandidat per halaman tanpa menyimpan salinan ID atau teks yang sama.
def ambil(batas):
    token = os.getenv("X_BEARER_TOKEN")
    if not token:
        raise SystemExit("X_BEARER_TOKEN belum diatur.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    waktu = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    tujuan = OUTPUT / f"kandidat_{waktu}.csv"
    print(f"Lokasi kandidat: {tujuan}")
    ids, teks = set(), set()
    with tujuan.open("x", encoding="utf-8", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(["tweet_id", "created_at", "akun", "raw_text", "keputusan"])
        for awal, akhir in periode():
            parameter = {
                "query": KUERI,
                "start_time": awal,
                "end_time": akhir,
                "tweet.fields": "created_at,author_id,note_tweet",
                "expansions": "author_id",
                "user.fields": "username",
                "max_results": 100,
            }
            jumlah = 0
            while jumlah < batas:
                data = halaman(token, parameter)
                akun = {u["id"]: u["username"] for u in data.get("includes", {}).get("users", [])}
                for tweet in data.get("data", []):
                    identitas = str(tweet["id"])
                    isi = (tweet.get("note_tweet", {}).get("text") or tweet["text"]).strip()
                    if not isi or isi in teks or identitas in ids:
                        continue
                    ids.add(identitas)
                    teks.add(isi)
                    nama = akun.get(tweet.get("author_id"), "")
                    tulis.writerow([identitas, tweet["created_at"], nama, isi, ""])
                    jumlah += 1
                    if jumlah == batas:
                        break
                f.flush()
                lanjut = data.get("meta", {}).get("next_token")
                if not lanjut or lanjut == parameter.get("next_token"):
                    break
                parameter["next_token"] = lanjut
            print(f"{awal[:7]} UTC — {jumlah} kandidat")
    print(f"Total {len(ids)} tweet unik sebelum pemeriksaan manual.")


# Gunakan aturan normalisasi yang sama dengan notebook preprocessing proyek.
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


# Bentuk ID kelompok dengan pola yang dipakai di CSV lokal.
def kelompok(identitas, isi):
    dasar = identitas or isi
    awalan = "tweet_id" if identitas else "raw_text"
    sidik = hashlib.md5(dasar.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
    return f"{awalan}_{sidik}"


# Ekspor hanya tweet yang lolos pemeriksaan tanpa mengubah data acuan.
def ekspor(sumber):
    hasil = []
    ids, teks = set(), set()
    with sumber.open(encoding="utf-8-sig", newline="") as f:
        baca = csv.DictReader(f)
        wajib = {"tweet_id", "created_at", "raw_text", "keputusan"}
        if not wajib.issubset(baca.fieldnames or []):
            raise SystemExit("Kolom kandidat tidak lengkap.")
        for baris in baca:
            keputusan = (baris["keputusan"] or "").strip().lower()
            if keputusan not in KEPUTUSAN:
                raise SystemExit(f"Periksa keputusan pada baris {baca.line_num}.")
            if keputusan != "simpan":
                continue
            identitas = baris["tweet_id"].strip()
            isi = baris["raw_text"].strip()
            if identitas and not identitas.isdigit():
                raise SystemExit(f"Periksa format ID pada baris {baca.line_num}.")
            if not isi or isi in teks or (identitas and identitas in ids):
                continue
            ids.add(identitas)
            teks.add(isi)
            hasil.append(
                [
                    len(hasil),
                    kelompok(identitas, isi),
                    identitas,
                    baris["created_at"],
                    isi,
                    bersihkan_teks(isi),
                ]
            )
    if not hasil:
        raise SystemExit("Belum ada tweet yang lolos pemeriksaan.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    tujuan = OUTPUT / f"{sumber.stem}_unlabeled.csv"
    with tujuan.open("x", encoding="utf-8", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(KOLOM)
        tulis.writerows(hasil)
    print(f"{len(hasil)} tweet lolos pemeriksaan. Hasil tersimpan di {tujuan}.")


# Pisahkan akses API dari ekspor agar pemeriksaan CSV dapat dilakukan secara lokal.
def main():
    parser = argparse.ArgumentParser(description="Pengumpulan tweet MBG tahun 2025")
    tahap = parser.add_subparsers(dest="tahap", required=True)
    pencarian = tahap.add_parser("ambil")
    pencarian.add_argument("--per-bulan", type=int, default=500, help="Batas kandidat tiap bulan")
    tahap.add_parser("ekspor").add_argument("csv", type=Path)
    args = parser.parse_args()
    if args.tahap == "ekspor":
        ekspor(args.csv)
    elif args.per_bulan > 0:
        ambil(args.per_bulan)
    else:
        parser.error("--per-bulan harus positif.")


if __name__ == "__main__":
    main()
