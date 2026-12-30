"""Generate original dry strikes with replayable recipes and per-file metadata."""

from pathlib import Path

import faces
import numpy as np
import soundfile as sf
from metal import AUX, PATCHES, SR, STROKES, project, strike
from scales import label, midi

ONCE = faces.SPECIAL | set(AUX)


def integer(x, lo, hi, field):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError(f"{field} must be an integer from {lo} to {hi}")
    return x


def selection(value, recipe):
    """Resolve command shortcuts without changing the input dictionary."""
    data = dict(recipe)
    if value == "full":
        data.update(strokes=list(STROKES))
    elif value == "kit":
        data.update(
            strokes=[s for s in STROKES if s in ONCE or s in ("rim", "slap")],
            fields=[0],
        )
    elif value in STROKES:
        data.update(strokes=[value])
    elif ":" in value:
        tech, address = value.split(":", 1)
        if tech not in STROKES or tech in ONCE:
            raise ValueError(
                "Choose a pitched stroke and field, or use gu, guing or shell alone"
            )
        if not recipe and ":" not in address:
            midi(address)
            data["notes"] = [address]
        data.update(strokes=[tech], fields=[address])
        data.setdefault("velocities", [90])
    else:
        raise ValueError(
            "Choose a recipe JSON, full, kit, tones, stroke or stroke:note"
        )
    return data


def export(data, dest, patch, save):
    recipe = dict(data)
    levels = recipe.pop("velocities", [40, 82, 120])
    rounds = integer(recipe.pop("roundRobin", 1), 1, 16, "roundRobin")
    seed = integer(recipe.pop("seed", 29), 0, 2**32 - 1, "seed")
    chosen = recipe.pop("fields", None)
    styles = recipe.pop("strokes", None)
    if any(
        k in recipe
        for k in (
            "bank",
            "bars",
            "accessories",
            "pan",
            "gain",
            "pickup",
            "send",
            "bottomGain",
        )
    ):
        raise ValueError(
            "Use a dry synth recipe. Apply mix settings and attachments on playback."
        )
    t = patch(recipe, 440)
    if styles is None:
        styles = [t["stroke"]]
    if (
        not isinstance(styles, list)
        or not styles
        or any(s not in STROKES for s in styles)
        or len(set(styles)) != len(styles)
    ):
        raise ValueError("Use a nonempty list of distinct strokes")
    if not isinstance(levels, list) or not levels:
        raise ValueError("Provide at least one velocity")
    levels = [integer(k, 1, 127, "velocity") for k in levels]
    if len(set(levels)) != len(levels):
        raise ValueError("Use roundRobin for repeated velocities")
    if chosen is None:
        ids = list(range(len(t["hz"])))
    else:
        if not isinstance(chosen, list) or not chosen:
            raise ValueError("fields needs one or more field addresses")
        ids = [faces.resolve(t, x) for x in chosen]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate field selection")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    manifest = []
    hits = []
    for tech in styles:
        for i in [0] if tech in ONCE else ids:
            address = tech if tech in faces.SPECIAL else t["positions"][i]
            hits.append([address, 0.64, tech])
            for v in levels:
                for take in range(1, rounds + 1):
                    rng = np.random.default_rng([seed, STROKES.index(tech), i, v, take])
                    y = strike(t["hz"][i], t["hz"][0], v / 127, tech, i, t, rng)
                    y = project(y, t, i, tech) * 0.22
                    if not np.isfinite(y).all() or not np.any(y):
                        raise ValueError(f"Unusable sample at field {i}, {tech}")
                    suffix = f"-rr{take:02}" if rounds > 1 else ""
                    filename = f"{i}-{tech}{suffix}-{v}.wav"
                    sf.write(dest / filename, y, SR, subtype="FLOAT")
                    manifest.append(
                        {
                            "file": filename,
                            "field": i,
                            "position": faces.position(t, i, tech),
                            "note": None
                            if tech in AUX + ("shell", "rim", "slap")
                            else label(faces.note(t, i, tech)),
                            "stroke": tech,
                            "velocity": v,
                            "take": take,
                            "frames": len(y),
                            "channels": y.ndim,
                            "peak": round(float(np.max(abs(y))), 7),
                        }
                    )
    settings = {
        **recipe,
        "fields": ids,
        "strokes": styles,
        "velocities": levels,
        "roundRobin": rounds,
        "seed": seed,
    }
    save(dest / "recipe.json", settings)
    save(
        dest / "bank.json",
        {
            "recipe": recipe,
            "hz": t["hz"],
            "fields": list(map(label, t["fields"])),
            "bottomFields": t["bottomFields"],
            "sharedStrokes": sorted(ONCE.intersection(styles)),
            "guHz": t.get("guHz", max(50, min(136, t["hz"][0] * 0.52))),
            "source": "native synthesis",
            "sampleRate": SR,
            "files": manifest,
        },
    )
    # A short phrase uses only the generated fields and gestures.
    demo = hits[:16]
    bars = [
        [[j * 0.75, *item] for j, item in enumerate(demo[k : k + 4])]
        for k in range(0, len(demo), 4)
    ]
    track = {**recipe, "bank": "my", "stroke": styles[0], "bars": bars}
    # Stereo width is already present in the exported dry waveform.
    track.pop("spread", None)
    track.pop("profile", None)
    if "guHz" in t:
        track["guHz"] = t["guHz"]
    save(dest / "example.json", {"bpm": 80, "reverb": "dry", "tracks": [track]})
    print(len(manifest), "native samples in", dest)


def generate(value, path, dest, read, patch, save):
    if value == "tones":
        if path:
            raise ValueError("tones uses each family's default layout and stroke")
        dest.mkdir(parents=True, exist_ok=False)
        for family, tones in PATCHES.items():
            for tone in tones:
                export(
                    {"instrument": family, "tone": tone},
                    dest / f"{family}-{tone}",
                    patch,
                    save,
                )
        return
    if value.lower().endswith(".json"):
        if path:
            raise ValueError("Pass the recipe once")
        data = read(value)
    else:
        data = selection(value, read(path) if path else {})
    export(data, dest, patch, save)
