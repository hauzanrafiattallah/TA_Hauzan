"""Inferensi lokal untuk dua aspek MBG."""

import hashlib
import json
from pathlib import Path

import streamlit as st
import torch
from transformers import BertConfig, BertModel, PreTrainedTokenizerFast

HOME = Path(__file__).resolve().parents[1]
RESULTS = HOME.parent / "output/v2/output code"
BASE = RESULTS / "01_baseline_indobert_ce"
ASPEK = ["distribusi", "kualitas pangan"]
LABEL = ["Negatif", "Netral", "Positif"]


# Baca metadata tanpa mengeksekusi kode dari arsip pelatihan.
def baca(path):
    return json.loads(path.read_text(encoding="utf-8"))


# Identifikasi satu checkpoint lengkap beserta konfigurasi yang menyertainya.
def sumber(folder):
    if folder == BASE:
        info = baca(folder / "checkpoints/alpha_NA_warmup_NA_seed_2024/metadata.json")
        return folder / info["checkpoint_path"], HOME / "assets/indobert.json", info
    cfg = baca(folder / "inference.json")
    info = baca(folder / "metrics.json")
    if (
        cfg["labels"] != LABEL
        or cfg["aspects"] != ASPEK
        or cfg["max_length"] != 128
        or info["seed"] != 123
        or info["alpha"] != 0.7
        or info["support"] != 1000
    ):
        raise ValueError("Konfigurasi berbeda dari notebook prototipe 05.")
    path = (folder / cfg["checkpoint"]).resolve()
    if folder.resolve() not in path.parents:
        raise ValueError("Lokasi bobot di luar folder model.")
    return path, folder / "encoder/config.json", info


# Verifikasi bobot dan muat hanya komponen yang diperlukan saat klasifikasi.
@st.cache_resource(max_entries=1, show_spinner=False)
def muat_model(folder, identitas):
    path, config, info = sumber(folder)
    # Periksa kecocokan bobot dengan catatan pelatihan.
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4194304), b""):
            sha.update(block)
    if sha.hexdigest() != info["checkpoint_sha256"]:
        raise ValueError("Checksum bobot tidak cocok. Periksa hasil ekstraksi ZIP.")
    data = torch.load(path, map_location="cpu", weights_only=True)
    if (
        data["seed"] != info["seed"]
        or data["epoch"] != info["best_epoch"]
        or data["config"]["label_names"] != LABEL
        or data["config"]["max_length"] != 128
        or data["config"]["use_supcon"] != (folder != BASE)
        or data["alpha"] != info.get("alpha", 0.0)
        or data["warmup_ratio"] is not None
    ):
        raise ValueError("Identitas checkpoint tidak sesuai.")
    torch.set_num_threads(min(4, torch.get_num_threads()))
    # Muat bagian pembaca teks dan penentu kelas sentimen.
    encoder = BertModel(BertConfig.from_json_file(str(config)))
    head = torch.nn.Linear(encoder.config.hidden_size, 3)
    for prefix, layer in [("bert.", encoder), ("classifier.", head)]:
        layer.load_state_dict(
            {k[len(prefix) :]: v for k, v in data["state_dict"].items() if k.startswith(prefix)},
            strict=True,
        )
        layer.eval()
    # Gunakan kosakata yang sama dengan saat pelatihan.
    tokenizer = PreTrainedTokenizerFast(
        tokenizer_file=str(folder / "tokenizer_shared/tokenizer.json"),
        pad_token="[PAD]",
        cls_token="[CLS]",
        sep_token="[SEP]",
        unk_token="[UNK]",
        mask_token="[MASK]",
    )
    return encoder, head, tokenizer


# Utamakan hasil pelatihan terbaru dari notebook 05.
def pilih_model():
    arsip = sorted((HOME / "models").rglob("inference.json"))
    folder = arsip[-1].parent if arsip else BASE
    bobot, _, info = sumber(folder)
    identitas = (info["checkpoint_sha256"], bobot.stat().st_mtime_ns)
    return folder, identitas


# Baca tweet yang sama dua kali, masing-masing dengan satu aspek.
@torch.inference_mode()
def prediksi(model, daftar_bersih):
    encoder, classifier, tokenizer = model
    teks = [tweet for tweet in daftar_bersih for _ in ASPEK]
    aspek = ASPEK * len(daftar_bersih)

    # Tokenizer menyusun pasangan teks dan aspek menjadi masukan IndoBERT.
    batch = tokenizer(
        teks, aspek, max_length=128, padding=True, truncation=True, return_tensors="pt"
    )

    # Vektor pertama ([CLS]) mewakili pasangan tweet dan aspek.
    representasi = encoder(**batch).last_hidden_state[:, 0]
    skor = classifier(representasi).softmax(dim=1).numpy()

    # Tiap tweet memiliki dua baris hasil dengan tiga skor sentimen.
    return skor.reshape(len(daftar_bersih), len(ASPEK), len(LABEL))
