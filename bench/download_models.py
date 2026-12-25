"""Download the free models used in the stage 1 speed test into runtime/models.

Run once during setup (the only step that needs the internet).
Usage: python bench/download_models.py [name ...]
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "runtime" / "models"
os.environ.setdefault("HF_HOME", str(ROOT / "runtime" / "cache" / "hf"))
# use the login saved by `hf auth login` (needed for the gated AI4Bharat model)
os.environ.setdefault("HF_TOKEN_PATH", str(Path.home() / ".cache" / "huggingface" / "token"))

from huggingface_hub import hf_hub_download, snapshot_download  # noqa: E402

# name -> (repo, files or None for whole repo, license)
CATALOG = {
    "whisper-small": ("Systran/faster-whisper-small", None, "MIT"),
    "whisper-medium": ("Systran/faster-whisper-medium", None, "MIT"),
    "whisper-large-v3-turbo": ("dropbox-dash/faster-whisper-large-v3-turbo", None, "MIT"),
    "qwen3-4b-instruct-q4km": (
        "unsloth/Qwen3-4B-Instruct-2507-GGUF",
        ["Qwen3-4B-Instruct-2507-Q4_K_M.gguf"],
        "Apache-2.0",
    ),
    # Gated: needs the terms accepted on huggingface.co and a local token.
    "indic-conformer-600m": ("ai4bharat/indic-conformer-600m-multilingual", None, "MIT"),
}


def download(name: str) -> Path:
    repo, files, _license = CATALOG[name]
    target = MODELS / name
    target.mkdir(parents=True, exist_ok=True)
    if files is None:
        snapshot_download(repo_id=repo, local_dir=target)
    else:
        for f in files:
            hf_hub_download(repo_id=repo, filename=f, local_dir=target)
    print(f"OK {name} -> {target}", flush=True)
    return target


def main(argv: list[str]) -> int:
    names = argv or [n for n in CATALOG if n != "indic-conformer-600m"]
    failed = []
    for n in names:
        try:
            download(n)
        except Exception as exc:  # report and continue with the rest
            print(f"FAILED {n}: {type(exc).__name__}: {exc}", flush=True)
            failed.append(n)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
