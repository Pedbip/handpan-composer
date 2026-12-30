"""Measure local, isolated Shellopan and Spacedrum sounds. No network or pitch shifting."""

import argparse
import csv
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf
from calibrate import measure, trim, write
from scales import midi, name

SOURCES = {
    "shellopan": (
        "https://github.com/Robhub/handpaner/tree/1b9df7cc108e1892ac077b576e620b08d74db804/static",
        "Matthieu (Shellopan), Handpaner by Robin Bergère. Repository MIT. No separate sample license identified. Local study only.",
    ),
    "spacedrum": (
        "https://github.com/dfourer/eHandPan/tree/932b11cc041af45b36998c9688fa94b10bf1fe6b/AudioSamples/Samples%20Spacedrum",
        "Samples Spacedrum, DIY e-HandPan by Benoît Collin, Dominique Fourer and Eric Genotelle. CC BY 4.0 https://creativecommons.org/licenses/by/4.0/",
    ),
}


def files(src, code):
    if code == "shellopan":
        for f in sorted((src / "Shellopan").glob("*.flac")):
            gu = f.name == "Gu-D2.flac"
            yield (
                midi(f.stem.removeprefix("Gu-").replace("s", "#")),
                "gu" if gu else "open",
                f,
            )
    else:
        for f in sorted((src / "Spacedrum").glob("*_Spacedrum_*.wav")):
            # This set labels middle C as C3. The measured fundamental is near 262 Hz.
            yield midi(f.stem.split("_")[-1]) + 12, "open", f


def build(src, out):
    out.mkdir(parents=True, exist_ok=False)
    profiles = {}
    rows = []
    for code, (url, credit) in SOURCES.items():
        bank = out / code
        bank.mkdir()
        entries = sorted(files(src, code))
        notes = [n for n, tech, _ in entries if tech == "open"]
        expected = list(range(36, 92)) if code == "shellopan" else list(range(57, 71))
        if notes != expected or len(entries) != len(expected) + int(
            code == "shellopan"
        ):
            raise ValueError(f"Incomplete {code} folder")
        profile = {"instrument": "handpan", "fields": {}}
        recipe = {
            "instrument": "handpan",
            "notes": list(map(name, notes)),
            "bank": code,
        }
        info = {
            "recipe": recipe,
            "match": "pitch",
            "hz": [440 * 2 ** ((p - 69) / 12) for p in notes],
            "fields": recipe["notes"],
            "source": [url],
            "credit": credit,
            "changes": "Trim and edge fades, FLAC encoding. Pitch labels in scientific notation. Face unknown for pitched hits.",
        }
        for p, tech, f in entries:
            raw, sr = sf.read(f, always_2d=True)
            mono, offset = trim(raw, sr)
            audio = raw[round(offset * sr) :].copy()
            m = measure(mono, sr, p)
            target = 440 * 2 ** ((p - 69) / 12)
            if abs(m["hz"] / target - 1) > 0.025 or m["decay"] is None:
                raise ValueError(f"Check pitch or duration of {f}")
            rows.append(
                {
                    "group": code,
                    "file": f.name,
                    "note": name(p),
                    "stroke": tech,
                    "sr": sr,
                    "channels": raw.shape[1],
                    **m,
                }
            )
            if tech == "gu":
                index = 0
                profile["gu"] = {**m, "hz": round(target, 4)}
                info["guHz"] = recipe["guHz"] = profile["gu"]["hz"]
            else:
                index = notes.index(p)
                profile["fields"][str(p)] = {
                    k: m[k] for k in ("h2", "h3", "attack", "decay", "cents2", "cents3")
                }
            audio[:20] *= np.linspace(0, 1, 20)[:, None]
            audio[-128:] *= np.linspace(1, 0, 128)[:, None]
            sf.write(bank / f"{index}-{tech}-90.flac", audio, sr, subtype="PCM_24")
        profiles[code] = profile
        write(bank / "bank.json", info)
        shutil.copyfile(src / code.capitalize() / "LICENSE", bank / "LICENSE")
        (bank / "CREDITS.txt").write_text(
            credit + "\n" + url + "\n" + info["changes"] + "\n", encoding="utf-8"
        )
        if code == "shellopan":
            recipe.pop("notes")
            recipe["scale"] = "E Amara 20"
            recipe["bars"] = [
                [[i, "bottom:" + str(i), 0.63] for i in range(4)],
                [[i, "bottom:" + str(i + 4), 0.63] for i in range(3)]
                + [[3, "gu", 0.64]],
            ]
        else:
            recipe["bars"] = [
                [[i, i + j, 0.6] for i in range(min(4, len(notes) - j))]
                for j in range(0, len(notes), 4)
            ]
        write(bank / "example.json", {"bpm": 72, "tracks": [recipe]})
    write(out / "profiles.json", profiles)
    with (out / "measurements.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "isolated samples, including one Gu")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.sources, args.out)
