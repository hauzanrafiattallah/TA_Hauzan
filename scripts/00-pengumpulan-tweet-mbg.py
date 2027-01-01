# Pengumpulan tweet dan balasan tentang Program Makan Bergizi Gratis (MBG) di X
# Playwright mengumpulkan kandidat tahun 2025 untuk diperiksa secara manual.
# Ekspor menyimpan teks asli di raw_text. Notebook 00c menambahkan clean_text saat praproses.

import argparse
import csv
import hashlib
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit

# 1. Lokasi hasil dan kata kunci pencarian
# Arsip kandidat memuat informasi untuk seleksi. Dataset tanpa label menjadi masukan EDA.
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pengumpulan_mbg"
DATASET = ROOT / "final_dataset" / "absa_raw_unlabeled.csv"

# Pilih satu kata kunci per sesi melalui --indeks. Nomor di kanan menunjukkan indeksnya.
# Kelompok kata kunci membantu pencarian. Anotator tetap menilai sentimen dari konteks tweet.
KEYWORDS = [
    # Istilah umum untuk program MBG
    "mbg",                               #  0
    "makan bergizi gratis",              #  1
    "program makan bergizi",             #  2
    "makan gratis sekolah",              #  3
    "makan bergizi",                     #  4

    # Dapur, operasional, dan distribusi makanan
    "dapur mbg",                         #  5
    "dapur makan bergizi",               #  6
    "sppg mbg",                          #  7
    "dapur satuan pelayanan",            #  8
    "kopdes mbg",                        #  9
    "distribusi mbg",                    # 10

    # Kualitas pangan dan keluhan terkait program
    "keracunan mbg",                     # 11
    "mbg keracunan",                     # 12
    "mbg basi",                          # 13
    "kualitas mbg",                      # 14
    "mbg bermasalah",                    # 15
    "mbg gagal",                         # 16

    # Anggaran dan kebijakan pemerintah
    "anggaran mbg",                      # 17
    "dana mbg",                          # 18
    "korupsi mbg",                       # 19
    "efisiensi mbg",                     # 20
    "kebijakan mbg",                     # 21
    "program gizi prabowo",              # 22

    # Kelompok penerima manfaat
    "mbg sekolah",                       # 23
    "mbg siswa",                         # 24
    "mbg balita",                        # 25
    "mbg ibu hamil",                     # 26
    "mbg anak",                          # 27
    "gizi anak sekolah",                 # 28

    # Dukungan dan kritik terhadap program
    "mbg prabowo",                       # 29
    "kawal mbg",                         # 30
    "tolak mbg",                         # 31
    "dukung mbg",                        # 32
    "kritik mbg",                        # 33

    # Stunting dan gizi buruk
    "stunting mbg",                      # 34
    "mbg stunting",                      # 35
    "stunting makan bergizi",            # 36
    "gizi buruk mbg",                    # 37
    "mbg gizi buruk",                    # 38
    "cegah stunting mbg",                # 39
    "atasi stunting prabowo",            # 40

    # Manfaat dan apresiasi terhadap program
    "manfaat mbg",                       # 41
    "mbg bermanfaat",                    # 42
    "mbg berhasil",                      # 43
    "dampak positif mbg",                # 44
    "mbg sukses",                        # 45
    "mbg bagus",                         # 46
    "mbg investasi",                     # 47
    "mbg generasi emas",                 # 48
    "mbg program bagus",                 # 49
    "bangga mbg",                        # 50
    "mbg membantu",                      # 51
    "apresiasi mbg",                     # 52
    "mbg positif",                       # 53
    "mbg prestasi",                      # 54
    "mbg pencapaian",                    # 55
    "mbg program berhasil",              # 56
]

# 2. Batas pengumpulan dan struktur CSV
KEYWORD_INDEX = 56         # Tanpa --indeks, pencarian memakai "mbg program berhasil".
TARGET_TWEETS = 500        # Batas tweet utama baru per sesi, di luar balasan.
MAX_REPLY_DEPTH = 1        # 0 hanya tweet utama, 1 termasuk balasan langsung, dan seterusnya.
MAX_REPLIES_PER_TWEET = 5  # Batas balasan langsung untuk setiap induk.

# Arsip menyimpan konteks percakapan dan interaksi. CSV baru juga memuat kolom keputusan.
CSV_FIELDS = [
    "tweet_id", "parent_id", "root_id", "depth", "type", "author", "author_id",
    "text", "created_at", "lang", "like_count", "retweet_count", "reply_count",
    "quote_count", "keyword",
]

# id menunjukkan urutan baris. tweet_id berasal dari X dan tweet_group_id dipakai saat pembagian data.
KOLOM = ["id", "tweet_group_id", "tweet_id", "created_at", "raw_text"]
KEPUTUSAN = {"simpan", "akun_pemerintah", "spam", "duplikat", "tidak_relevan"}

# Dua penanda pada halaman X membedakan tweet yang tampil dari hasil pencarian kosong.
KARTU = 'article[data-testid="tweet"]'
KOSONG = '[data-testid="emptyState"]'


# 3. Periode dan kueri pencarian

# Tanggal awal termasuk dalam pencarian, sedangkan tanggal akhir masuk ke bulan berikutnya.
def periode():
    for bulan in range(1, 13):
        awal = datetime(2025, bulan, 1, tzinfo=timezone.utc)
        akhir = datetime(2025 + bulan // 12, bulan % 12 + 1, 1, tzinfo=timezone.utc)
        yield awal.date().isoformat(), akhir.date().isoformat()


# Cari tweet berbahasa Indonesia tanpa retweet dan balasan. Balasan diambil dari utasnya.
def url_pencarian(keyword, awal, akhir, terbaru=True):
    kueri = f"{keyword} lang:id -filter:retweets -filter:replies since:{awal} until:{akhir}"
    params = {"q": kueri, "src": "typed_query"}
    if terbaru:
        params["f"] = "live"
    return "https://x.com/search?" + urlencode(params)


# 4. Pencocokan teks dan metadata tweet

# Telusuri respons bertingkat dari X dan kelompokkan metadata berdasarkan ID tweet.
def catat_metadata(data, metadata):
    if isinstance(data, list):
        for item in data:
            catat_metadata(item, metadata)
    elif isinstance(data, dict):
        info = data.get("legacy")
        if isinstance(info, dict) and "full_text" in info:
            identitas = str(info.get("id_str") or data.get("rest_id") or "")
            if identitas.isdigit():
                metadata[identitas] = {
                    "parent_id": str(info.get("in_reply_to_status_id_str") or ""),
                    "author_id": str(info.get("user_id_str") or ""),
                    "like_count": info.get("favorite_count", ""),
                    "retweet_count": info.get("retweet_count", ""),
                    "reply_count": info.get("reply_count", ""),
                    "quote_count": info.get("quote_count", ""),
                }
        for item in data.values():
            if isinstance(item, (dict, list)):
                catat_metadata(item, metadata)


# Perbarui metadata setiap kali Chromium selesai memuat hasil pencarian atau percakapan.
def pantau(page):
    from playwright.sync_api import Error

    metadata = {}

    # Abaikan respons yang tidak memuat hasil pencarian atau detail percakapan.
    def selesai(request):
        url = urlsplit(request.url)
        if url.hostname not in {"x.com", "api.x.com", "www.x.com"}:
            return
        if url.path.split("/")[-1] not in {"SearchTimeline", "TweetDetail", "TweetResultByRestId"}:
            return
        try:
            respons = request.response()
            if respons and respons.ok:
                catat_metadata(respons.json(), metadata)
        except (Error, ValueError):
            print("Sebagian metadata tweet tidak terbaca.")

    page.on("requestfinished", selesai)
    return metadata


# Salin teks, emoji, bahasa, dan angka interaksi yang terlihat sebelum halaman bergulir.
def baca_tampilan(page, metadata, keyword):
    # Salin elemen teks agar emoji dan pergantian baris tetap terbaca tanpa mengubah halaman.
    kartu = page.locator(KARTU).evaluate_all(r"""
        cards => cards.map(card => {
            const time = card.querySelector('time[datetime]');
            const text = card.querySelector('[data-testid="tweetText"]');
            const link = time?.closest('a[href]')?.href;
            if (!link || !text || text.closest('[data-testid="quoteTweet"]')) return null;
            const copy = text.cloneNode(true);
            copy.querySelectorAll('img[alt]').forEach(img => img.replaceWith(img.alt));
            copy.querySelectorAll('br').forEach(br => br.replaceWith('\n'));
            const stats = {};
            for (const key of ['like','retweet','reply','quote']) {
                const el = card.querySelector('[data-testid="'+key+'"], [data-testid="un'+key+'"]');
                const label = el?.getAttribute('aria-label') || el?.innerText || '';
                const count = label.match(/^\s*(\d+)(?:\s|$)/);
                if (count) stats[key+'_count'] = Number(count[1]);
            }
            return [link, time.dateTime, copy.textContent, text.lang, stats];
        }).filter(Boolean)
    """)
    for link, waktu, isi, bahasa, stats in kartu:
        cocok = re.fullmatch(r"/(\w+)/status/(\d+)/?", urlsplit(link).path)
        if not cocok or not isi.strip():
            continue
        akun, identitas = cocok.groups()
        row = dict(tweet_id=identitas, author=akun, text=isi, created_at=waktu,
                   lang=bahasa, keyword=keyword, **stats)
        # Utamakan angka dari metadata karena tampilan X dapat menyingkat jumlah interaksi.
        row.update({k: v for k, v in metadata.get(identitas, {}).items() if v != ""})
        yield row


# Tunggu kartu pertama dan bedakan hasil kosong dari masalah akses.
def buka(page, url):
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    page.goto(url, wait_until="domcontentloaded")
    try:
        page.locator(f"{KARTU}, {KOSONG}").first.wait_for(timeout=20000)
    except PlaywrightTimeout:
        if "login" in page.url or "/i/flow/" in page.url:
            raise SystemExit("Sesi X tidak aktif. Masuk kembali melalui Chromium.") from None
        return False
    if page.locator(KARTU).count():
        return True
    pesan = page.locator(KOSONG).first.inner_text()
    if not re.search(r"no results|tidak ada hasil|hasil tidak ditemukan", pesan, re.I):
        raise SystemExit(f"Periksa halaman X. {pesan[:150]}")
    return False


# 5. Pemeriksaan duplikat antarsesi

# Abaikan perbedaan huruf kapital dan spasi saat membandingkan teks. Isi CSV tetap asli.
def kunci(teks):
    return " ".join(teks.casefold().split())


# Muat ID dan teks dari arsip agar tweet yang sama tidak tersimpan lagi lewat kata kunci lain.
def baca_arsip(path):
    ids, teks = set(), set()
    if path.exists() and path.stat().st_size:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames not in (CSV_FIELDS, CSV_FIELDS + ["keputusan"]):
                raise SystemExit("Kolom arsip berbeda. Gunakan --baru untuk berkas terpisah.")
            for row in reader:
                ids.add(row["tweet_id"])
                teks.add(kunci(row["text"]))
            return ids, teks, reader.fieldnames
    return ids, teks, CSV_FIELDS + ["keputusan"]


# 6. Pengumpulan tweet utama dan balasan bertingkat

# Buka hasil pencarian untuk tweet utama atau halaman percakapan untuk balasan langsung.
def kumpulkan(page, meta, keyword, awal, akhir, batas, simpan, induk=None):
    parent = induk["tweet_id"] if induk else ""
    if induk:
        url = f"https://x.com/{induk['author']}/status/{parent}"
        if not buka(page, url):
            print(f"Utas {parent} tidak dapat dibaca.")
            return []
    # Coba tab Top jika tab Terbaru tidak menampilkan tweet.
    elif not any(buka(page, url_pencarian(keyword, awal, akhir, tab)) for tab in (True, False)):
        print(f"{awal} hingga {akhir} tidak menampilkan tweet pada kedua tab.")
        return []

    hasil, terlihat = [], set()
    stagnan = 0
    # Baca tampilan awal, lalu gulir maksimal 3 kali pada utas atau 20 kali pada pencarian.
    for putaran in range(4 if induk else 21):
        sebelum = len(terlihat)
        for row in baca_tampilan(page, meta, keyword):
            identitas = row["tweet_id"]
            terlihat.add(identitas)
            if not awal <= row["created_at"][:10] < akhir or row["lang"] not in ("", "id", "in"):
                continue
            # Cocokkan ID induk agar rekomendasi di bawah utas tidak terhitung sebagai balasan.
            if row.get("parent_id", "") != parent or identitas == parent:
                continue
            # parent_id menunjuk tweet yang dibalas. root_id tetap sama di seluruh utas.
            row.update(parent_id=parent, root_id=induk["root_id"] if induk else identitas,
                       depth=induk["depth"] + 1 if induk else 0, type="reply" if induk else "tweet")
            if simpan(row):
                hasil.append(row)
                if len(hasil) >= batas:
                    break
        # Hentikan pencarian setelah lima guliran berturut-turut tanpa ID baru.
        stagnan = stagnan + 1 if len(terlihat) == sebelum else 0
        if len(hasil) >= batas or stagnan >= 5 or putaran == (3 if induk else 20):
            break
        page.mouse.wheel(0, 650)
        page.wait_for_timeout(2500)
    if induk and not hasil and not any(i in meta for i in terlihat - {parent}):
        print(f"Tidak ada balasan yang dapat diverifikasi untuk {parent}.")
    return hasil


# Kumpulkan tweet utama dahulu, lalu telusuri balasan langsung sebelum balasan tingkat kedua.
def telusuri(page, meta, args, keyword, simpan):
    # Opsi --per-bulan menerapkan batas terpisah untuk tiap bulan selama 2025.
    periode_cari = periode() if args.per_bulan else [("2025-01-01", "2026-01-01")]
    utama = []
    for awal, akhir in periode_cari:
        utama.extend(kumpulkan(page, meta, keyword, awal, akhir,
                               args.per_bulan or args.target, simpan))
    print(f"{len(utama)} tweet utama baru untuk {keyword!r}.")
    tingkat = utama
    for _ in range(args.kedalaman):
        anak = []
        for row in tingkat:
            if row.get("reply_count") == 0 or not args.balasan:
                continue
            page.wait_for_timeout(3000)
            # Balasan dapat terbit pada bulan berbeda dari induknya, selama masih pada 2025.
            anak.extend(kumpulkan(page, meta, keyword, "2025-01-01", "2026-01-01",
                                   args.balasan, simpan, row))
        tingkat = anak
        if not tingkat:
            break


# 7. Sesi Chromium dan penyimpanan hasil

# Pengguna masuk langsung di Chromium. Skrip tidak menyimpan kata sandi atau cookie di proyek.
def ambil(args):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise SystemExit("Pasang Playwright dengan python3 -m pip install playwright.") from None

    keyword = KEYWORDS[args.indeks]
    waktu = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    # Secara bawaan, hasil ditambahkan ke arsip yang sama. Opsi --baru membuat CSV terpisah.
    tujuan = OUTPUT / (f"kandidat_{waktu}.csv" if args.baru else "mbg_dataset.csv")
    ids, teks, kolom = baca_arsip(tujuan)
    awal = len(ids)
    print(f"Kata kunci {args.indeks} — {keyword}. Tujuan {tujuan}")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=False)
            page = browser.new_page(timezone_id="UTC", locale="id-ID",
                                    viewport={"width": 1280, "height": 960})
            page.goto("https://x.com/i/flow/login", wait_until="domcontentloaded")
            input("Masuk ke X di Chromium. Setelah beranda terbuka, tekan Enter di terminal. ")
            meta = pantau(page)
            OUTPUT.mkdir(parents=True, exist_ok=True)
            with tujuan.open("x" if args.baru else "a", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=kolom)
                if not f.tell():
                    writer.writeheader()

                # Simpan segera agar baris yang sudah terkumpul bertahan bila sesi terputus.
                def simpan(row):
                    identitas, isi = row["tweet_id"], kunci(row["text"])
                    if identitas in ids or isi in teks:
                        return False
                    writer.writerow(row)
                    f.flush()
                    ids.add(identitas)
                    teks.add(isi)
                    return True

                telusuri(page, meta, args, keyword, simpan)
            browser.close()
    except Error as exc:
        raise SystemExit(f"Pencarian terhenti. Periksa Chromium dan sesi X. {exc}") from None
    print(f"{len(ids)-awal} baris baru termasuk balasan. Total {len(ids)} ID unik.")


# 8. Penyiapan kolom absa_raw_unlabeled.csv

# Gunakan ID tweet sebagai dasar grup. Jika ID kosong, gunakan teks asli sebagai pengganti.
def kelompok(identitas, isi):
    dasar = identitas or isi
    awalan = "tweet_id" if identitas else "raw_text"
    sidik = hashlib.md5(dasar.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]
    return f"{awalan}_{sidik}"


# Samakan waktu publikasi dengan format UTC di dataset. Biarkan kosong jika tidak tersedia.
def waktu_utc(nilai):
    nilai = nilai.strip()
    if not nilai:
        return ""
    try:
        waktu = datetime.fromisoformat(nilai.replace("Z", "+00:00"))
    except ValueError:
        waktu = parsedate_to_datetime(nilai)
    if waktu.tzinfo is None:
        raise ValueError("Zona waktu tidak tersedia.")
    waktu = waktu.astimezone(timezone.utc)
    hari = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[waktu.weekday()]
    bulan = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[waktu.month - 1]
    return f"{hari} {bulan} {waktu:%d %H:%M:%S %z %Y}"


# 9. Seleksi manual dan ekspor dataset tanpa label

# Periksa keputusan pada setiap baris dan ekspor hanya baris yang ditandai "simpan".
def ekspor(sumber):
    hasil = []
    ids, teks = set(), set()
    with sumber.open(encoding="utf-8-sig", newline="") as f:
        baca = csv.DictReader(f)
        # CSV lama memakai raw_text, sedangkan arsip pengumpulan baru memakai text.
        kolom = "raw_text" if "raw_text" in (baca.fieldnames or []) else "text"
        wajib = {"tweet_id", "created_at", kolom, "keputusan"}
        if not wajib.issubset(baca.fieldnames or []):
            raise SystemExit("Kolom kandidat tidak lengkap.")
        for baris in baca:
            keputusan = (baris["keputusan"] or "").strip().lower()
            if keputusan not in KEPUTUSAN:
                raise SystemExit(f"Periksa keputusan pada baris {baca.line_num}.")
            if keputusan != "simpan":
                continue
            identitas = baris["tweet_id"].strip()
            isi = baris[kolom]
            # Tolak ID dalam notasi ilmiah karena digit asli dapat hilang saat CSV diedit.
            if identitas and not identitas.isdigit():
                raise SystemExit(f"Periksa format ID pada baris {baca.line_num}.")
            if not isi or isi.isspace() or isi in teks or (identitas and identitas in ids):
                continue
            ids.add(identitas)
            teks.add(isi)
            try:
                waktu = waktu_utc(baris["created_at"] or "")
            except (ValueError, OverflowError) as exc:
                raise SystemExit(f"Periksa created_at pada baris {baca.line_num}.") from exc

            # Satu tweet tetap satu baris. Pasangan aspek dibentuk pada tahap anotasi.
            hasil.append([len(hasil), kelompok(identitas, isi), identitas, waktu, isi])
    if not hasil:
        raise SystemExit("Belum ada tweet yang lolos pemeriksaan.")
    # Simpan ekspor berikutnya terpisah agar ID baris yang terhubung ke anotasi tidak berubah.
    tujuan = DATASET
    if tujuan.exists():
        sesi = datetime.now(timezone.utc).strftime("pengumpulan_%Y%m%d_%H%M%S_%f")
        tujuan = DATASET.parent / sesi / DATASET.name
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    with tujuan.open("x", encoding="utf-8", newline="") as f:
        tulis = csv.writer(f, lineterminator="\n")
        tulis.writerow(KOLOM)
        tulis.writerows(hasil)
    print(f"{len(hasil)} tweet lolos pemeriksaan. Hasil tersimpan di {tujuan}.")


# 10. Pilihan perintah di terminal

# Hanya perintah ambil yang membuka Chromium. Daftar kata kunci dan ekspor berjalan lokal.
def main():
    parser = argparse.ArgumentParser(description="Pengumpulan tweet dan balasan MBG tahun 2025")
    tahap = parser.add_subparsers(dest="tahap", required=True)
    tahap.add_parser("kata-kunci")
    cari = tahap.add_parser("ambil")
    cari.add_argument("--indeks", type=int, default=KEYWORD_INDEX, help="Indeks kata kunci 0–56")
    jumlah = cari.add_mutually_exclusive_group()
    jumlah.add_argument("--target", type=int, default=TARGET_TWEETS, help="Batas tweet utama per sesi")
    jumlah.add_argument("--per-bulan", type=int, help="Cari tiap bulan dengan batas tersendiri")
    cari.add_argument("--kedalaman", type=int, default=MAX_REPLY_DEPTH, help="0 untuk tweet utama saja")
    cari.add_argument("--balasan", type=int, default=MAX_REPLIES_PER_TWEET, help="Batas per induk")
    cari.add_argument("--baru", action="store_true", help="Buat CSV terpisah")
    tahap.add_parser("ekspor").add_argument("csv", type=Path)
    args = parser.parse_args()
    if args.tahap == "kata-kunci":
        for nomor, kata in enumerate(KEYWORDS):
            print(f"{nomor:2}  {kata}")
    elif args.tahap == "ekspor":
        ekspor(args.csv)
    else:
        if not 0 <= args.indeks < len(KEYWORDS):
            parser.error("Indeks di luar daftar kata kunci.")
        if args.target <= 0 or (args.per_bulan is not None and args.per_bulan <= 0):
            parser.error("Target tweet harus positif.")
        if args.kedalaman < 0 or args.balasan < 0:
            parser.error("Batas balasan dan kedalaman tidak boleh negatif.")
        ambil(args)


if __name__ == "__main__":
    main()
