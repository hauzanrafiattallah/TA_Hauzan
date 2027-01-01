"""Pengumpulan tweet MBG tahun 2025 dengan Playwright dan Chromium.

1. Pasang Playwright dengan python3 -m pip install playwright.
2. Pasang browser dengan python3 -m playwright install chromium.
3. Jalankan skrip dengan argumen ambil, lalu masuk ke X di jendela Chromium.
4. Periksa kandidat di output/pengumpulan_mbg. Isi kolom keputusan dengan simpan,
   akun_pemerintah, spam, duplikat, atau tidak_relevan. Pertahankan ID sebagai teks.
5. Jalankan skrip dengan argumen ekspor dan lokasi CSV yang sudah diperiksa.
"""

import argparse
import csv
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pengumpulan_mbg"
PENCARIAN = "https://x.com/search"
UTAMA = '(MBG OR "makan bergizi gratis")'
PENDUKUNG = "(makanan OR menu OR distribusi OR penyaluran)"
# Sertakan ungkapan yang lebih pendek hanya bila ada kata pendukung.
KUERI = f'({UTAMA} OR ("makan gratis" {PENDUKUNG})) lang:id -filter:retweets'
KOLOM = ["id", "tweet_id", "created_at", "raw_text"]
KEPUTUSAN = {"simpan", "akun_pemerintah", "spam", "duplikat", "tidak_relevan"}


# Pisahkan rentang per bulan agar pencarian mencakup seluruh tahun 2025.
def periode():
    for bulan in range(1, 13):
        awal = datetime(2025, bulan, 1, tzinfo=timezone.utc)
        akhir = datetime(2025 + bulan // 12, bulan % 12 + 1, 1, tzinfo=timezone.utc)
        yield awal.date().isoformat(), akhir.date().isoformat()


# Batasi hasil pada tweet berbahasa Indonesia dalam satu bulan kalender.
def url_bulan(awal, akhir):
    kueri = f"{KUERI} since:{awal} until:{akhir}"
    return PENCARIAN + "?" + urlencode({"q": kueri, "src": "typed_query", "f": "live"})


# Baca satu tampilan sekaligus sebelum X mengganti elemen saat halaman digulir.
def baca_tampilan(page):
    return page.locator('article[data-testid="tweet"]').evaluate_all("""
        cards => cards.map(card => {
            const time = card.querySelector('time[datetime]');
            const text = card.querySelector('[data-testid="tweetText"]');
            if (!time || !text || text.closest('[data-testid="quoteTweet"]')) return null;
            const link = time.closest('a[href]')?.href;
            if (!link) return null;
            const copy = text.cloneNode(true);
            copy.querySelectorAll('img[alt]').forEach(img => img.replaceWith(img.alt));
            copy.querySelectorAll('br').forEach(br => br.replaceWith('\\n'));
            return [link, time.dateTime, copy.textContent];
        }).filter(Boolean)
    """)


# Gulir sampai batas tercapai atau beberapa tampilan berturut-turut tidak menambah ID.
def kumpulkan_bulan(page, awal, akhir, batas, tulis, ids, teks):
    page.goto(url_bulan(awal, akhir), wait_until="domcontentloaded")
    kartu = 'article[data-testid="tweet"]'
    kosong = '[data-testid="emptyState"]'
    page.locator(f"{kartu}, {kosong}").first.wait_for(timeout=30000)
    if not page.locator(kartu).count():
        pesan = page.locator(kosong).first.inner_text()
        if not re.search(r"no results|tidak ada hasil|hasil tidak ditemukan", pesan, re.I):
            raise SystemExit(f"Periksa halaman pencarian X untuk {awal[:7]}: {pesan[:150]}")
        return 0

    jumlah = stagnan = 0
    terlihat = set()
    while stagnan < 5:
        sebelum = len(terlihat)
        for link, waktu, isi in baca_tampilan(page):
            cocok = re.fullmatch(r"/(\w+)/status/(\d+)/?", urlsplit(link).path)
            if not cocok or not awal <= waktu[:10] < akhir or not isi.strip():
                continue
            akun, identitas = cocok.groups()
            terlihat.add(identitas)
            if identitas in ids or isi in teks:
                continue
            tulis.writerow([identitas, waktu, akun, isi, ""])
            ids.add(identitas)
            teks.add(isi)
            jumlah += 1
            if jumlah >= batas:
                return jumlah
        stagnan = stagnan + 1 if len(terlihat) == sebelum else 0
        if stagnan < 5:
            page.mouse.wheel(0, 600)
            page.wait_for_timeout(1800)
    if not terlihat:
        raise SystemExit(f"Teks atau tautan tweet {awal[:7]} tidak terbaca. Periksa tampilan X.")
    print("Tidak ada ID baru setelah lima guliran. Hasil bulan ini mungkin belum lengkap.")
    return jumlah


# Gunakan sesi sementara agar kata sandi dan cookie tidak disimpan dalam proyek.
def ambil(batas):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise SystemExit("Pasang Playwright dengan python3 -m pip install playwright.") from None

    waktu = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    tujuan = OUTPUT / f"kandidat_{waktu}.csv"
    ids, teks = set(), set()
    try:
        with sync_playwright() as pw:
            if not Path(pw.chromium.executable_path).is_file():
                raise SystemExit("Jalankan python3 -m playwright install chromium terlebih dahulu.")
            browser = pw.chromium.launch(headless=False)
            page = browser.new_page(timezone_id="UTC", viewport={"width": 1280, "height": 960})
            page.goto("https://x.com/i/flow/login", wait_until="domcontentloaded")
            input("Masuk ke X di Chromium. Setelah beranda terbuka, tekan Enter di terminal. ")
            OUTPUT.mkdir(parents=True, exist_ok=True)
            print(f"Lokasi kandidat: {tujuan}")
            with tujuan.open("x", encoding="utf-8", newline="") as f:
                tulis = csv.writer(f)
                tulis.writerow(["tweet_id", "created_at", "akun", "raw_text", "keputusan"])
                for awal, akhir in periode():
                    jumlah = kumpulkan_bulan(page, awal, akhir, batas, tulis, ids, teks)
                    f.flush()
                    print(f"{awal[:7]} UTC — {jumlah} kandidat")
            browser.close()
    except Error as exc:
        raise SystemExit(f"Pencarian terhenti. Periksa sesi X dan tampilan halaman. {exc}") from None
    print(f"Total {len(ids)} tweet unik sebelum pemeriksaan manual.")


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
            isi = baris["raw_text"]
            if identitas and not identitas.isdigit():
                raise SystemExit(f"Periksa format ID pada baris {baca.line_num}.")
            if not isi or isi.isspace() or isi in teks or (identitas and identitas in ids):
                continue
            ids.add(identitas)
            teks.add(isi)
            hasil.append([len(hasil), identitas, baris["created_at"], isi])
    if not hasil:
        raise SystemExit("Belum ada tweet yang lolos pemeriksaan.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    tujuan = OUTPUT / f"{sumber.stem}_unlabeled.csv"
    with tujuan.open("x", encoding="utf-8", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(KOLOM)
        tulis.writerows(hasil)
    print(f"{len(hasil)} tweet lolos pemeriksaan. Hasil tersimpan di {tujuan}.")


# Pisahkan pengambilan lewat browser dari ekspor agar pemeriksaan CSV dapat dilakukan secara lokal.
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
