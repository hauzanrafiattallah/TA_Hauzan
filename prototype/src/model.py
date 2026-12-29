"""Pemuatan model dan penggabungan prediksi RasaMBG."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
import torch
from safetensors import safe_open
from transformers import BertConfig, BertModel, PreTrainedTokenizerFast

HOME = Path(__file__).resolve().parents[1]
BASELINE = "indobert_baseline"
ASPEK = ["distribusi", "kualitas pangan"]
LABEL = ["Negatif", "Netral", "Positif"]
SEEDS = [42, 123, 2024]


@dataclass
class Paket:
    anggota: list
    tokenizer: PreTrainedTokenizerFast
    pakai_segmen: bool = True


# Periksa isi berkas sebelum memuatnya ke memori.
def periksa(path, acuan):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for bagian in iter(lambda: f.read(4194304), b""):
            sha.update(bagian)
    if sha.hexdigest() != acuan:
        raise ValueError(f"Berkas {path.name} tidak sesuai konfigurasi.")


# Tawarkan paket SupCon terbaru lebih dulu, lalu model tunggal.
def cari_model(root):
    baseline = root / BASELINE
    tersedia = {}
    arsip = sorted(root.rglob("ensemble.json"), key=lambda p: p.parent.name)
    if arsip:
        tersedia["IndoBERT + SupCon"] = arsip[-1].parent
    if (baseline / "indobert_mbg.pt").is_file():
        tersedia["IndoBERT Baseline"] = baseline
    return tersedia


# Mengunduh hanya berkas inferensi dan memakai kembali salinan lokal antarsesi.
@st.cache_resource(show_spinner=False)
def unduh_model(repo):
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import HfHubHTTPError
    from requests.exceptions import RequestException

    try:
        path = snapshot_download(
            repo_id=repo,
            token=st.secrets.get("HF_TOKEN") or False,
            allow_patterns=["*.json", "*.safetensors", "indobert_baseline/indobert_mbg.pt",
                            "models/indobert_baseline/indobert_mbg.pt"],
            max_workers=1,
        )
    except (HfHubHTTPError, RequestException, OSError, ValueError) as exc:
        raise RuntimeError(f"Unduhan model gagal ({type(exc).__name__}). Periksa HF_REPO_ID dan akses baca HF_TOKEN.") from exc
    root = Path(path)
    return root / "models" if (root / "models").is_dir() else root


# Mengutamakan berkas lokal agar demo tetap berjalan tanpa internet.
def daftar_model():
    lokal = cari_model(HOME / "models")
    if lokal:
        return lokal
    try:
        repo = st.secrets.get("HF_REPO_ID")
    except FileNotFoundError:
        repo = None
    if not repo:
        raise FileNotFoundError("Model lokal tidak tersedia. Atur HF_REPO_ID di Streamlit Secrets.")
    return cari_model(unduh_model(repo))


# Periksa perubahan berkas hanya untuk model yang dipilih pengguna.
def identitas_model(folder):
    if folder.name != BASELINE:
        files = [folder / "ensemble.json", folder / "tokenizer.json"]
        files += [folder / f"model_{s}.safetensors" for s in SEEDS]
    else:
        files = [
            folder / name
            for name in ("indobert_mbg.pt", "metadata.json", "config.json", "tokenizer.json")
        ]
    return str(folder), tuple((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in files)


# Muat hanya pembaca teks dan penentu kelas, tanpa bagian khusus pelatihan.
def susun_model(config, state):
    encoder = BertModel(BertConfig.from_dict(config), add_pooling_layer=False)
    classifier = torch.nn.Linear(encoder.config.hidden_size, len(LABEL))
    for prefix, layer in [("bert.", encoder), ("classifier.", classifier)]:
        bobot = {
            k[len(prefix) :]: v
            for k, v in state.items()
            if k.startswith(prefix) and not k.startswith("bert.pooler.")
        }
        layer.load_state_dict(bobot, strict=True)
        layer.eval()
    return encoder, classifier


# Memuat baseline dari folder lokal atau cache Hugging Face.
def model_baseline(folder):
    meta = folder / "metadata.json"
    info = json.loads(meta.read_text())
    path = folder / "indobert_mbg.pt"
    periksa(folder / "tokenizer.json", info["tokenizer_sha256"])
    periksa(path, info["checkpoint_sha256"])
    data = torch.load(path, map_location="cpu", weights_only=True)
    config = json.loads((folder / "config.json").read_text())
    return [susun_model(config, data["state_dict"])], folder / "tokenizer.json"


# Jangan menggabungkan hasil jika ada model hilang, rusak, atau tertukar.
def muat_supcon(folder):
    cfg = json.loads((folder / "ensemble.json").read_text())
    if (
        cfg["format"] != "mbg-supcon-v1"
        or cfg["seeds"] != SEEDS
        or cfg["labels"] != LABEL
        or cfg["aspects"] != ASPEK
        or cfg["max_length"] != 128
        or cfg["alpha"] != 0.7
    ):
        raise ValueError("Gunakan paket tiga model dari notebook 06.")
    tok = folder / "tokenizer.json"
    periksa(tok, cfg["tokenizer_sha256"])
    anggota = []
    for seed in SEEDS:
        path = folder / f"model_{seed}.safetensors"
        periksa(path, cfg["sha256"][str(seed)])
        with safe_open(str(path), framework="pt", device="cpu") as f:
            if (f.metadata() or {}).get("seed") != str(seed):
                raise ValueError("Identitas model tidak sesuai.")
            nama_tensor = f.keys()
            state = {k: f.get_tensor(k) for k in nama_tensor}
            anggota.append(susun_model(cfg["encoder"], state))
            del state
    return anggota, tok


# Bagikan bobot model antarsesi untuk menghemat memori.
@st.cache_resource(max_entries=1, show_spinner=False)
def muat_bobot(folder, identitas):
    torch.set_num_threads(min(4, torch.get_num_threads()))
    return model_baseline(folder) if folder.name == BASELINE else muat_supcon(folder)


# Tokenizer mengubah pengaturan saat bekerja, jadi tiap sesi memakai salinan sendiri.
def muat_model(folder, identitas):
    anggota, path = muat_bobot(folder, identitas)
    if st.session_state.get("id_tokenizer") == identitas:
        return Paket(anggota, st.session_state.tokenizer_lokal, st.session_state.segmen)

    tokenizer = PreTrainedTokenizerFast(
        tokenizer_file=str(path),
        pad_token="[PAD]",
        cls_token="[CLS]",
        sep_token="[SEP]",
        unk_token="[UNK]",
        mask_token="[MASK]",
    )
    # Gunakan pengaturan yang sudah diverifikasi pada saat ekspor di Kaggle.
    cfg = {} if folder.name == BASELINE else json.loads((folder / "ensemble.json").read_text())
    tokenizer.padding_side = cfg.get("padding_side", "right")
    tokenizer.truncation_side = cfg.get("truncation_side", "right")
    st.session_state.tokenizer_lokal = tokenizer
    st.session_state.segmen = cfg.get("token_type_ids", True)
    st.session_state.id_tokenizer = identitas
    return Paket(anggota, tokenizer, st.session_state.segmen)


# Tiap model menerima pasangan teks dan aspek yang sama.
@torch.inference_mode()
def skor_per_model(model, daftar_bersih):
    teks = [tweet for tweet in daftar_bersih for _ in ASPEK]
    aspek = ASPEK * len(daftar_bersih)
    batch = model.tokenizer(
        teks,
        aspek,
        max_length=128,
        padding="max_length",
        truncation=True,
        return_token_type_ids=model.pakai_segmen,
        return_attention_mask=True,
        return_tensors="pt",
    )
    hasil = []
    for encoder, classifier in model.anggota:
        representasi = encoder(**batch).last_hidden_state[:, 0]
        peluang = classifier(representasi).softmax(dim=1)
        hasil.append(peluang.reshape(len(daftar_bersih), len(ASPEK), len(LABEL)))
    return torch.stack(hasil).numpy()


# Gabungkan skor setiap kelas secara terpisah untuk tiap tweet dan aspek.
def prediksi(model, daftar_bersih):
    return skor_per_model(model, daftar_bersih).mean(axis=0)
