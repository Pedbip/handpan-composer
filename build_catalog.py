"""Build the downloadable offline listening guide with the same Python renderer."""

import base64
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(
    0, str(Path(__file__).resolve().parent / "skills/handpan-composer/scripts")
)
import numpy as np
import soundfile as sf
from handpan import audition, patch, render
from harmony import catalog
from scales import CATALOG, label, mapping
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "output/catalog"


def clip(code):
    row = CATALOG[code]
    family = row["family"]
    tone = {"tongue": "classic", "hang": "first", "handpan": "stainless"}[family]
    if family == "hang" and (code.startswith("hang-gen2") or code == "integral"):
        tone = "integral"
    if family == "hang" and code.endswith("-low"):
        tone = "low"
    if code.startswith("nitrided-"):
        tone = "nitrided"
    if code.startswith("e-amara"):
        tone = "ember"
    if row["source"] == "rav":
        tone = "overtone"
    if code.startswith(("octave-", "mini-")):
        tone = "octave"
    score = audition(code, family, tone)
    mp3 = CACHE / (code + ".mp3")
    if not mp3.exists():
        with TemporaryDirectory() as out, redirect_stdout(StringIO()):
            x = render(score, Path(out) / code)
        sf.write(mp3, resample_poly(x, 1, 2, axis=0), 24000, compression_level=0.67)
    audio, sr = sf.read(mp3)
    assert (
        sr == 24000
        and abs(len(audio) / sr - score["seconds"]) < 0.08
        and audio.ndim == 2
    )
    assert 0.02 < np.abs(audio).max() < 1 and np.isfinite(audio).all()
    return {
        "id": code,
        "family": family,
        "tone": tone,
        "source": row["source"],
        "notes": list(map(label, mapping({"scale": code}))),
        "chords": {
            c["chord"]: "   ·   ".join(
                f"{n} ({pos})" for n, pos in zip(c["notes"], c["positions"])
            )
            for c in catalog(patch({"scale": code}, 440))
        },
        "audio": base64.b64encode(mp3.read_bytes()).decode(),
    }


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(max_workers=min(5, os.cpu_count() or 1)) as pool:
        items = list(pool.map(clip, CATALOG))
    template = (ROOT / "docs/player.html.in").read_text(encoding="utf-8-sig")
    (ROOT / "Handpan.html").write_text(
        template.replace("__DATA__", json.dumps(items, separators=(",", ":"))),
        encoding="utf-8",
    )
    print(len(items), "clips checked and packed")
