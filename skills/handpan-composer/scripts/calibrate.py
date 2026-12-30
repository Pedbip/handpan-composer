"""Build local CC0 banks and measured synth profiles from the documented releases."""

import argparse
import csv
import json
import re
import struct
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from scales import midi, name
from scipy.signal import butter, sosfilt

AMALIE = {
    "Natural Tongue Drum": ("natural", "rubber"),
    "Studio Mallets": ("studio", "rubber"),
    "Stereo Tongue Drum": ("stereo", "rubber"),
    "Tank Drum Mallets": ("tank", "rubber"),
    "Hand Played": ("hand", "finger"),
}


def write(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def trim(y, sr):
    if y.ndim == 2:
        y = y.mean(axis=1)
    if not len(y) or not np.isfinite(y).all() or np.max(abs(y)) < 0.0001:
        raise ValueError("Invalid or silent reference")
    start = max(0, int(np.argmax(abs(y) > 0.04 * np.max(abs(y)))) - round(0.003 * sr))
    return y[start:], start / sr


def measure(y, sr, nominal):
    """Measure the same fixed windows on references and independently rendered notes."""
    f = 440 * 2 ** ((nominal - 69) / 12)
    y, _ = trim(y, sr)
    chunk = y[round(0.018 * sr) : round(0.218 * sr)]
    if len(chunk) < 0.17 * sr:
        raise ValueError("Too short for the early spectrum")
    spec = abs(np.fft.rfft(chunk * np.hanning(len(chunk)), sr * 2))

    def peak(mult):
        lo = round(2 * f * mult * 0.968)
        hi = round(2 * f * mult * 1.032)
        j = lo + int(np.argmax(spec[lo:hi]))
        return j / 2, spec[j]

    hz, h1 = peak(1)

    def db(r):
        return float(20 * np.log10(max(1e-6, r)))

    attack = y[: int(0.04 * sr)]
    hi = sosfilt(butter(2, 2500, "highpass", fs=sr, output="sos"), attack)
    n = round(sr / 100)
    levels = np.sqrt(np.mean(y[: len(y) // n * n].reshape(-1, n) ** 2, axis=1))
    ix = int(np.argmax(levels[:25]))
    below = levels[ix:] < levels[ix] * 0.1
    starts = np.flatnonzero(
        np.convolve(below.astype(int), np.ones(12), mode="valid") == 12
    )
    return {
        "hz": hz,
        "cents2": round(float(1200 * np.log2(peak(2)[0] / (2 * hz))), 2),
        "cents3": round(float(1200 * np.log2(peak(3)[0] / (3 * hz))), 2),
        "h2": round(db(peak(2)[1] / h1), 3),
        "h3": round(db(peak(3)[1] / h1), 3),
        "attack": round(db(np.linalg.norm(hi) / np.linalg.norm(attack)), 3),
        "decay": round(float(starts[0]) * n / sr, 3) if len(starts) else None,
    }


def amalie(path):
    # Amalie 1.0.0 publishes five sets of recorded notes. Ignore its processed patches.
    base = "Amalie Tongue Drum/"
    with zipfile.ZipFile(path) as z:
        refs = {
            r["recording_id"]: r
            for r in csv.DictReader(
                z.read(base + "SOURCE_RECORDINGS.csv").decode("utf-8-sig").splitlines()
            )
            if r["status"] == "adopted"
        }
        used = set()
        for patch, (code, stroke) in AMALIE.items():
            data = z.read(base + "Instruments/" + patch + ".fmsi")
            if data[:12] != b"FMSINST1\x04\x00\x00\x00":
                raise ValueError(
                    "Expected uncompressed Fantasia v4 PCM from Amalie 1.0.0"
                )
            zones = list(
                re.finditer(rb"Amalie_([0-9_]+)_midi(\d+)_v1_rr1_sus\.wav", data)
            )
            for j, m in enumerate(zones):
                rid = m[1].decode()
                ref = refs[rid]
                pitch = int(m[2])
                if (
                    rid in used
                    or ref["license"] != "CC0-1.0"
                    or ref["patch"] != patch
                    or int(ref["root_midi"]) != pitch
                ):
                    raise ValueError("Mismatch with source recording manifest")
                used.add(rid)
                frames = struct.unpack_from("<I", data, m.start() - 4)[0]
                end = zones[j + 1].start() - 22 if j + 1 < len(zones) else len(data) - 4
                if m.end() + 8 * frames != end or frames > 44100 * 40:
                    raise ValueError("Unexpected stereo zone size")
                data2 = (
                    np.frombuffer(data, dtype="<f4", count=2 * frames, offset=m.end())
                    .reshape(2, frames)
                    .T
                )
                yield code, stroke, pitch, rid, data2, 44100, ref["source_url"]
        if len(used) != 50 or used != set(refs):
            raise ValueError("Incomplete Amalie library")


def recordings(src):
    for f in sorted(src.glob("Hang*/samples/*.flac")):
        y, sr = sf.read(f)
        yield (
            "freepats",
            "open",
            midi(f.stem.split("_")[0]),
            f.stem,
            y,
            sr,
            "https://freepats.zenvoid.org/ChromaticPercussion/hang.html",
        )
    yield from amalie(src / "Amalie.zip")
    # This is a scale test with overlapping tails. Analyze short attack windows only.
    y, sr = sf.read(src / "Shaktipan-493864-hq.mp3")
    for p, t in zip(
        [49, 56, 59, 61, 63, 64, 66, 68],
        [0.004, 0.676, 0.997, 1.304, 1.604, 1.924, 2.205, 2.534],
    ):
        yield (
            "shaktipan",
            "open",
            p,
            f"493864-{p}",
            y[round((t - 0.004) * sr) : round((t + 0.252) * sr)],
            sr,
            "https://freesound.org/people/GeorgeNaimeh/sounds/493864/",
        )


def build(src, dest):
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(dest)
    dest.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(lambda: defaultdict(list))
    rows = []
    for code, stroke, pitch, rid, raw, sr, url in recordings(src):
        y, off = trim(raw, sr)
        m = measure(y, sr, pitch)
        if code == "shaktipan":
            m["decay"] = None
        rows.append(
            dict(
                group=code,
                take=rid,
                pitch=name(pitch),
                midi=pitch,
                trim_ms=round(1000 * off, 2),
                **m,
                source=url,
            )
        )
        # Analyze mono for comparable spectra but retain stereo for playback.
        audio = raw[round(off * sr) :] if raw.ndim == 2 and raw.shape[1] == 2 else y
        groups[code][pitch].append((rows[-1], audio, sr, stroke))
    profiles = {}
    for code, g in groups.items():
        kind = {"freepats": "hang", "shaktipan": "handpan"}.get(code, "tongue")
        notes = sorted(g)
        target = dest / code
        target.mkdir()
        profile = {"instrument": kind, "fields": {}}
        for idx, p in enumerate(notes):
            takes = g[p]
            for k, (row, y, sr, stroke) in enumerate(takes):
                row["split"] = (
                    "test"
                    if (code == "freepats" and k == len(takes) - 1)
                    or (kind == "tongue" and idx % 5 == 2)
                    else "fit"
                )
                if code == "shaktipan":
                    continue
                y = y.copy()
                audio = y.reshape(len(y), -1)
                audio[:20] *= np.linspace(0, 1, 20)[:, None]
                audio[-128:] *= np.linspace(1, 0, 128)[:, None]
                # Round robin suffixes preserve alternatives at one velocity.
                sf.write(
                    target / f"{idx}-{stroke}-rr{k + 1:02}-90.flac",
                    y,
                    sr,
                    subtype="PCM_24",
                )
            fit = [x[0] for x in takes if x[0]["split"] == "fit"]
            if not fit:
                continue
            field = {}
            cols = ("h2", "h3", "attack", "decay")
            if code == "freepats":
                cols += ("cents2", "cents3")
            for col in cols:
                vals = [r[col] for r in fit if r[col] is not None]
                if vals:
                    field[col] = round(float(np.median(vals)), 3)
            profile["fields"][str(p)] = field
        if code != "shaktipan":
            recipe = {
                "instrument": kind,
                "notes": list(map(name, notes)),
                "stroke": g[notes[0]][0][-1],
                "bank": code,
            }
            write(
                target / "bank.json",
                {
                    "recipe": recipe,
                    "hz": [440 * 2 ** ((p - 69) / 12) for p in notes],
                    "fields": recipe["notes"],
                    "bottomFields": [],
                    "license": "CC0-1.0",
                    "source": sorted({a["source"] for a in rows if a["group"] == code}),
                },
            )
            recipe["bars"] = [
                [[i * 0.75, k + i, 0.65] for i in range(min(4, len(notes) - k))]
                for k in range(0, len(notes), 4)
            ]
            write(target / "example.json", {"bpm": 80, "tracks": [recipe]})
        profiles[code] = profile
    if sum(len(g) for g in groups["freepats"].values()) != 51:
        raise ValueError("Expected 51 FreePats recordings")
    with (dest / "measurements.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write(dest / "profiles.json", profiles)
    print(
        len(rows), "observations, including eight overlapping Shaktipan attack windows"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.sources, args.out)
