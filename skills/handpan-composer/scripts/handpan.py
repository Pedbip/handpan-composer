"""Handpan Composer. Local synthesis, sample banks, tempo-synced exports and tabs."""

import argparse
import csv
import json
import math
from pathlib import Path

import faces
import harmony
import mido
import numpy as np
import players
import pyloudnorm as pyln
import soundfile as sf
from metal import (
    AUX,
    PATCHES,
    PROFILES,
    ROOMS,
    SR,
    STROKES,
    filt,
    noise_hit,
    project,
    room,
    space,
    strike,
)
from scales import (
    ALIASES,
    CATALOG,
    MODES,
    ROOT,
    key,
    label,
    mapping,
    number,
    table,
)
from scipy.signal import resample_poly
from tempo import PPQ, TempoMap, meter_beats


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def save(p, data):
    Path(p).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def check(d, keys):
    extra = set(d) - set(keys.split())
    if extra:
        raise ValueError(f"Unknown fields {sorted(extra)}")


def patch(data, a4):
    check(
        data,
        "instrument name tone scale root mode count notes intervals extra cents transpose a4 bars pan gain sustain brightness coupling damper plug guHz pickup send stroke accessories bank bottomFields bottomGain bottomBrightness profile bloom spread",
    )
    p = dict(data)
    family = key(p.get("instrument", "handpan"))
    p["instrument"] = {
        "hang-drum": "hang",
        "hangdrum": "hang",
        "tongue-drum": "tongue",
        "steel-tongue-drum": "tongue",
    }.get(family, family)
    tones = PATCHES[p["instrument"]]
    p.setdefault("tone", next(iter(tones)))
    if p["tone"] not in tones:
        raise ValueError(f"Choose a tone from {list(tones)}")
    for k, v, lo, hi in [
        ("gain", 1, 0, 3),
        ("bottomGain", 1, 0, 3),
        ("bottomBrightness", 0.85, 0.1, 3),
        ("pan", 0, -1, 1),
        ("sustain", 1, 0.12, 3),
        ("brightness", 1, 0.1, 3),
        ("coupling", 1, 0, 3),
        ("bloom", 0 if p["instrument"] == "tongue" else 1, 0, 1),
        ("spread", 1, 0, 1.5),
        ("damper", 0, 0, 1),
        ("send", 1, 0, 2),
        ("a4", a4, 380, 490),
        ("pickup", 0, 0, 1),
    ]:
        number(p.setdefault(k, v), lo, hi, k)
    if "guHz" in p:
        number(p["guHz"], 32, 320, "guHz")
    if type(p.get("plug", False)) != bool:
        raise ValueError("plug is a boolean")
    if not isinstance(p.get("accessories", {}), dict):
        raise TypeError("accessories must map names to levels")
    for k, v in p.get("accessories", {}).items():
        if k not in AUX:
            raise ValueError(f"Choose from {AUX}")
        number(v, 0, 1, k)
    p.setdefault("stroke", "rubber" if p["instrument"] == "tongue" else "open")
    if p["stroke"] not in STROKES:
        raise ValueError("Unknown stroke")
    if "profile" in p and (
        "bank" in p or PROFILES[p["profile"]]["instrument"] != p["instrument"]
    ):
        raise ValueError(
            "Choose a synth profile for this family or play a recording bank"
        )
    if "profile" in p and "gu" in PROFILES[p["profile"]]:
        p.setdefault("guHz", PROFILES[p["profile"]]["gu"]["hz"])
    p["fields"] = mapping(p)
    faces.assign(p)
    p["hz"] = [p["a4"] * 2 ** ((n - 69) / 12) for n in p["fields"]]
    p.setdefault("name", p["instrument"] + " " + p["tone"])
    return p


field = faces.resolve


def arrange(s):
    check(s, "title seed a4 bpm meter tempoMap bars reverb tracks seconds tail fade")
    if not 1 <= len(s["tracks"]) <= 15:
        raise ValueError("Use 1 to 15 tracks")
    tracks = [patch(t, s.get("a4", 440)) for t in s["tracks"]]
    count = max([len(t["bars"]) for t in tracks] + [len(s.get("bars", []))])
    if not count:
        raise ValueError("Include bars")
    bars = list(s.get("bars", []))
    for b in bars:
        check(b, "bpm endBpm")
    clock = TempoMap(
        {"bpm": 76, **s, "bars": bars + [{} for _ in range(count - len(bars))]}
    )
    beats = meter_beats(s)
    rev = room(s.get("reverb", "air"))
    last = 0
    for t in tracks:
        events = []
        for bar, hits in enumerate(t["bars"]):
            for hit in harmony.expand(t, hits, beats):
                if not isinstance(hit, list) or not 2 <= len(hit) <= 5:
                    raise ValueError(
                        f"Expected [beat, field, velocity?, stroke?, gate?], got {hit}"
                    )
                pos = round(number(hit[0], 0, beats, "beat") * PPQ)
                if pos >= beats * PPQ:
                    raise ValueError(f"Beat outside bar {bar}")
                tick = bar * beats * PPQ + pos
                vel = number(hit[2] if len(hit) > 2 else 0.7, 0.001, 1, "velocity")
                tech = hit[3] if len(hit) > 3 else t["stroke"]
                if tech not in STROKES:
                    raise ValueError(f"Unknown stroke {tech}")
                gate = number(hit[4], 0.001, 128, "gate") if len(hit) > 4 else None
                start = clock.at(tick / PPQ)
                last = max(last, start)
                for x in hit[1] if isinstance(hit[1], list) else [hit[1]]:
                    if (
                        isinstance(x, str)
                        and x.startswith("bottom:")
                        and x[7:] in faces.SPECIAL
                    ):
                        x = x[7:]
                    if isinstance(x, str) and x in faces.SPECIAL:
                        if len(hit) > 3 and tech != x:
                            raise ValueError("Conflicting underside stroke")
                        events.append((tick, 0, vel, x, gate))
                    else:
                        if (
                            isinstance(x, str)
                            and x.startswith("top:")
                            and tech in faces.SPECIAL
                        ):
                            raise ValueError("The selected stroke is on the underside")
                        events.append((tick, field(t, x), vel, tech, gate))
        t["events"] = sorted(events, key=lambda e: e[0])
    default_tail = max(3.8, rev[1] if rev[0] else 0)
    duration = number(
        s.get(
            "seconds",
            clock.at(count * beats)
            + number(s.get("tail", default_tail), 0, 60, "tail"),
        ),
        0.5,
        3600,
        "seconds",
    )
    if last + 0.008 >= duration:
        raise ValueError(
            "A strike falls beyond the end. Extend seconds or shorten the score"
        )
    if not any(t["events"] for t in tracks):
        raise ValueError("Empty score")
    return tracks, clock, duration, rev


def bank_export(recipe, dest):
    import banks

    banks.export(recipe, dest, patch, save)


def sampled(folder, t, i, tech, v):
    if "bankFiles" not in t:
        info = read(folder / "bank.json")
        if info.get("match") == "pitch":
            # Explicitly pitch-only libraries make no claim about the side of capture.
            if info.get("bottomFields") or len(set(info["hz"])) != len(info["hz"]):
                raise ValueError("Pitch-only banks need unique pitches and no side map")
            t["bankHz"] = info["hz"]
            t["bankGu"] = info.get("guHz")
        else:
            if len(info["hz"]) != len(t["hz"]) or not np.allclose(
                info["hz"], t["hz"], rtol=0.0001
            ):
                raise ValueError("Sample bank layout or tuning does not match")
            if "bottomFields" in info and info["bottomFields"] != t["bottomFields"]:
                raise ValueError("Bank and instrument face maps differ")
        t["sharedStrokes"] = info.get("sharedStrokes", [])
        if "gu" in t["sharedStrokes"]:
            if "guHz" in t and not math.isclose(
                t["guHz"], info["guHz"], rel_tol=0.0001
            ):
                raise ValueError("Gu tuning does not match the bank")
            t["guHz"] = info["guHz"]
        t["takeCounters"] = {}
        t["bankFiles"] = list(folder.glob("*.wav")) + list(folder.glob("*.flac"))
    if tech in t["sharedStrokes"]:
        i = 0
    if "bankHz" in t:
        if tech in faces.SPECIAL:
            if (
                tech != "gu"
                or not t["bankGu"]
                or not math.isclose(
                    t.get("guHz", t["bankGu"]), t["bankGu"], rel_tol=0.0001
                )
            ):
                raise ValueError(f"No matching {tech} recording")
            t["guHz"] = t["bankGu"]
            i = 0
        else:
            hits = np.flatnonzero(np.isclose(t["bankHz"], t["hz"][i], rtol=0.0001))
            if len(hits) != 1:
                raise ValueError(
                    f"No exact sample for {label(t['fields'][i])} at this tuning"
                )
            i = int(hits[0])
    opts = [
        (int(f.stem.split("-")[-1]), f)
        for f in t["bankFiles"]
        if f.name.startswith(f"{i}-{tech}-")
    ]
    if not opts:
        raise ValueError(f"Missing sample for field {i} {tech} in {folder}")
    level = min({a[0] for a in opts}, key=lambda a: (abs(a - 127 * v), a))
    paths = sorted(path for lv, path in opts if lv == level)
    key = (i, tech, level)
    count = t["takeCounters"].get(key, 0)
    t["takeCounters"][key] = count + 1
    path = paths[count % len(paths)]
    number(level, 1, 127, "sample velocity")
    y, sr = sf.read(path, always_2d=True)
    if y.shape[1] != 2:
        y = y.mean(axis=1)
    elif t["spread"] != 1:
        mid = y.mean(axis=1, keepdims=True)
        y = mid + t["spread"] * (y - mid)
    if sr != SR:
        d = math.gcd(sr, SR)
        y = resample_poly(y, SR // d, sr // d)
    return y * (v * 127 / level) ** 1.3


def layer(t, j, n, clock, seed, banks):
    rng = np.random.default_rng([seed, j])
    fxrng = np.random.default_rng([seed, j, 17])
    dry = np.zeros((n, 2), np.float32)
    for tick, i, v, tech, gate in t["events"]:
        pos = round(SR * clock.at(tick / PPQ))
        if "bank" in t:
            y = sampled(banks[t["bank"]], t, i, tech, v)
        else:
            y = strike(t["hz"][i], t["hz"][0], v, tech, i, t, rng)
            y = project(y, t, i, tech)
        stereo = y.ndim == 2
        if not stereo:
            y = y[:, None]
        bottom = tech in faces.SPECIAL or i in t["bottomFields"]
        if bottom:
            y *= t["bottomGain"]
        if gate is not None:
            limit = round(SR * clock.gate(tick / PPQ, gate))
            if limit < len(y):
                y = y[:limit]
                m = min(len(y), round(0.035 * SR))
                y[-m:] *= np.linspace(1, 0, m)[:, None]
        for style, g in t.get("accessories", {}).items():
            z = noise_hit(fxrng, style)
            m = min(len(y), len(z))
            y[:m] += v * g * z[:m, None]
        y = y[: n - pos]
        pan = t["pan"] + (
            0.13 * (-1 if i % 2 else 1) * (1 - abs(t["pan"]))
            if i and tech not in faces.SPECIAL and not stereo
            else 0
        )
        angle = (1 + pan) * np.pi / 4
        dry[pos : pos + len(y)] += (
            y * np.array([np.cos(angle), np.sin(angle)]) * t["gain"]
        )
    if t["pickup"]:
        contact = filt(filt(dry, 145, "highpass"), 5400)
        dry += t["pickup"] * (1.1 * contact - dry)
    return dry


def notation(s, tracks, clock, dur, base):
    mid = mido.MidiFile(ticks_per_beat=PPQ, charset="utf-8")
    end = round(clock.beats(dur) * PPQ)

    def add(name, items):
        tr = mid.add_track(name)
        prev = 0
        for tick, _, msg in sorted(items, key=lambda x: x[:2]):
            if tick <= end:
                tr.append(msg.copy(time=tick - prev))
                prev = tick
        tr.append(mido.MetaMessage("end_of_track", time=end - prev))

    num, den = (6, 8) if s.get("meter") == "6/8" else (meter_beats(s), 4)
    add(
        "Clock",
        [(0, 0, mido.MetaMessage("time_signature", numerator=num, denominator=den))]
        + [
            (tick, 1, mido.MetaMessage("set_tempo", tempo=tempo))
            for tick, tempo in clock.midi_changes(dur)
        ],
    )
    with open(str(base) + ".tabs.txt", "w", encoding="utf-8") as fp:
        for j, t in enumerate(tracks):
            ch = j + (j >= 9)
            rows = [
                (
                    0,
                    0,
                    mido.Message(
                        "program_change",
                        channel=ch,
                        program=114 if t["instrument"] != "tongue" else 14,
                    ),
                )
            ]
            print(f"\n{j + 1}. {t['name']} | A4 = {t['a4']} Hz", file=fp)
            print(
                "  ".join(
                    f"{i}={label(x)}({t['positions'][i]})"
                    for i, x in enumerate(t["fields"])
                ),
                file=fp,
            )
            print(
                "seconds\tbar\tbeat\tfield\tnote\tHz\tvelocity\tstroke\tgate\tposition",
                file=fp,
            )
            next_on = {}
            for tick, i, v, tech, gate in reversed(t["events"]):
                pitch = round(faces.note(t, i, tech))
                stop = min(
                    end,
                    next_on.get(pitch, end),
                    tick
                    + max(
                        1,
                        round(
                            PPQ
                            * (
                                gate
                                or (
                                    0.18
                                    if tech in AUX + ("mute", "rim", "slap")
                                    else 1.5
                                )
                            )
                        ),
                    ),
                )
                if stop > tick:
                    for q, kind in [(tick, "note_on"), (stop, "note_off")]:
                        rows.append(
                            (
                                q,
                                2 if kind == "note_on" else 1,
                                mido.Message(
                                    kind,
                                    channel=ch,
                                    note=pitch,
                                    velocity=max(1, round(127 * v))
                                    if kind == "note_on"
                                    else 0,
                                ),
                            )
                        )
                next_on[pitch] = tick
            for tick, i, v, tech, gate in t["events"]:
                pos = faces.position(t, i, tech)
                rows.append((tick, 1, mido.MetaMessage("marker", text=pos)))
                x = faces.note(t, i, tech)
                pitched = tech != "shell"
                pitch_label = label(x) if pitched else "-"
                freq = f"{t['a4'] * 2 ** ((x - 69) / 12):.3f}" if pitched else "-"
                index = i if tech not in faces.SPECIAL else "-"
                bar, bt = divmod(tick, PPQ * meter_beats(s))
                print(
                    f"{clock.at(tick / PPQ):.5f}\t{bar}\t{bt / PPQ:g}\t{index}\t{pitch_label}\t{freq}\t{v:g}\t{tech}\t{gate or '-'}\t{pos}",
                    file=fp,
                )
            add(t["name"], rows)
    mid.save(str(base) + ".mid")


def render(s, base, mp3=False, stems=False, banks=None):
    tracks, clock, dur, rev = arrange(s)
    base = Path(base)
    base.parent.mkdir(parents=True, exist_ok=True)
    n = round(dur * SR)
    mix = np.zeros((n, 2), np.float32)
    send = np.zeros(n, np.float32)
    parts = {}
    for j, t in enumerate(tracks):
        dry = layer(t, j, n, clock, s.get("seed", 51), banks or {})
        mix += dry
        send += dry.mean(axis=1) * t["send"]
        if stems:
            parts[f".{j + 1:02d}-{t['instrument']}"] = dry
    wet = space(send, rev)
    mix += wet
    if stems:
        parts[".reverb"] = wet
    fade = round(number(s.get("fade", min(0.42, dur * 0.15)), 0.001, dur, "fade") * SR)
    curve = np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    mix[-fade:] *= curve[:, None]
    peak = float(np.abs(mix).max())
    if not math.isfinite(peak) or peak < 1e-7:
        raise ValueError("No usable audio in mix")
    loud = pyln.Meter(SR).integrated_loudness(mix)
    gain = min(0.83 / peak, 10 ** ((-17 - loud) / 20))
    mix *= gain
    prefix = str(base)
    notation(s, tracks, clock, dur, base)
    sf.write(prefix + ".wav", mix, SR, subtype="PCM_24")
    if mp3:
        sf.write(prefix + ".mp3", mix, SR, compression_level=0.12)
    for suffix, a in parts.items():
        a[-fade:] *= curve[:, None]
        sf.write(prefix + suffix + ".wav", a * gain, SR, subtype="FLOAT")
    save(prefix + ".score.json", s)
    print(
        f"{base.name} | {n / SR:.4f} s | {len(tracks)} tracks | peak {gain * peak:.4f} | {loud + 20 * np.log10(gain):.1f} LUFS"
    )
    return mix


def audition(code, inst, tone, side="both"):
    if not inst:
        item = CATALOG.get(ALIASES.get(key(code), key(code)), {})
        inst = item.get("family", "handpan")
        if (
            tone is None
            and inst == "hang"
            and item.get("source") == "archive"
            and not key(code).startswith("hang-gen2")
        ):
            tone = "low" if key(code).endswith("-low") else "first"
        if tone is None and item.get("source") == "rav":
            tone = "overtone"
    t = {"instrument": inst, "scale": code}
    if tone:
        t["tone"] = tone
    prepared = patch(t, 440)
    order = (
        list(range(len(prepared["fields"])))
        if side == "both"
        else prepared[side + "Fields"]
    )
    if not order:
        raise ValueError(
            f"No pitched {side} fields in {code}. Use a score for Gu or shell."
        )
    count = len(order)
    notes = [*order, order[0]]
    t["bars"] = [
        [[k * 0.5, i, 0.73 if i == 0 else 0.57] for k, i in enumerate(notes[j : j + 8])]
        for j in range(0, len(notes), 8)
    ]
    return {
        "title": code,
        "bpm": 82,
        "tracks": [t],
        "seconds": (count * 0.5) * 60 / 82 + 6.5,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    choice = cli.add_mutually_exclusive_group(required=True)
    for name in ("demo", "models", "tables", "accessories"):
        choice.add_argument("--" + name, action="store_true")
    choice.add_argument("--players", "--companions", action="store_true")
    cli.add_argument("--composer-dir", action="append", default=[], metavar="NAME=PATH")
    choice.add_argument("--scales", nargs="?", const="", metavar="SEARCH")
    choice.add_argument("--score", type=Path)
    choice.add_argument("--audition", metavar="SCALE")
    choice.add_argument("--make-bank", metavar="RECIPE_OR_SOUND")
    cli.add_argument("--recipe", type=Path)
    for player in players.PLAYERS:
        cli.add_argument("--" + player + "-dir", type=Path)
        cli.add_argument("--" + player + "-score", type=Path)
    choice.add_argument("--layout", metavar="SCALE")
    choice.add_argument("--chords", metavar="SCALE")
    cli.add_argument("--chord", metavar="SYMBOL")
    cli.add_argument("--side", choices=["top", "bottom", "both"], default="both")
    cli.add_argument("--profile", choices=PROFILES)
    cli.add_argument("--instrument")
    cli.add_argument("--tone")
    cli.add_argument("--samples", action="append", default=[], metavar="ID=PATH")
    cli.add_argument("--reverb", choices=ROOMS)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--mp3", action="store_true")
    cli.add_argument("--stems", action="store_true")
    a = cli.parse_args()
    if a.make_bank and (
        a.samples or a.instrument or a.tone or a.reverb or a.mp3 or a.stems
    ):
        cli.error("Set sample design in --recipe and apply mix options on playback")
    if a.recipe and not a.make_bank:
        cli.error("--recipe modifies a --make-bank selection")
    paths = {
        key: getattr(a, key.replace("-", "_") + "_score") for key in players.PLAYERS
    }
    dirs = {key: getattr(a, key.replace("-", "_") + "_dir") for key in players.PLAYERS}
    for spec in a.composer_dir:
        player, sep, path = spec.partition("=")
        if player not in dirs or not sep or not path or dirs[player]:
            cli.error("Use --composer-dir NAME=PATH once per companion")
        dirs[player] = Path(path)
        setattr(a, player.replace("-", "_") + "_dir", dirs[player])
    if any(paths.values()) and not a.score:
        cli.error("Import companion scores with --score")
    if any(dirs.values()) and not (a.score or a.players):
        cli.error("Use companion paths with --score or --players")
    if a.chord and not a.chords:
        cli.error("Use --chord with --chords SCALE")
    try:
        if a.players:
            report = {}
            for player, folder in dirs.items():
                try:
                    report[player] = str(players.locate(player, folder))
                except FileNotFoundError:
                    report[player] = None
            print(json.dumps(report, indent=2))
            return
        if not a.audition and (a.side != "both" and not a.chords or a.profile):
            cli.error(
                "Use --side with --chords or --audition. Use --profile with --audition"
            )
        if a.chords:
            t = patch({"scale": a.chords}, 440)
            if a.chord:
                ids = harmony.voicing(t, a.chord, a.side)
                data = {
                    "chord": a.chord,
                    "notes": [label(t["fields"][i]) for i in ids],
                    "positions": [t["positions"][i] for i in ids],
                    "fields": ids,
                }
            else:
                data = harmony.catalog(t, a.side)
            print(json.dumps(data, indent=2))
            return
        if a.layout:
            print(json.dumps(faces.layout(patch({"scale": a.layout}, 440)), indent=2))
            return
        if a.models:
            print(
                json.dumps(
                    {
                        "instruments": {k: list(v) for k, v in PATCHES.items()},
                        "modes": list(MODES),
                        "chords": harmony.SHAPES,
                        "partners": list(players.PLAYERS),
                        "profiles": {k: v["instrument"] for k, v in PROFILES.items()},
                        "strokes": STROKES,
                        "reverb": list(ROOMS),
                    },
                    indent=2,
                )
            )
            return
        if a.accessories:
            print((ROOT / "references/accessories.md").read_text(encoding="utf-8-sig"))
            return
        if a.scales is not None:
            items = list(table(a.scales))
            if not items:
                cli.error(
                    "No matching catalog entry. Supply notes, mode or intervals for a custom layout"
                )
            print("\n".join(items))
            return
        if not a.out:
            cli.error("--out is required")
        if a.tables:
            a.out.mkdir(exist_ok=True, parents=True)
            with (a.out / "chords.csv").open("w", encoding="utf-8", newline="") as fp:
                w = csv.writer(fp)
                w.writerow(["layout", "chord", "notes", "positions"])
                for code in CATALOG:
                    for result in harmony.catalog(patch({"scale": code}, 440)):
                        w.writerow(
                            [
                                code,
                                result["chord"],
                                " ".join(result["notes"]),
                                " ".join(result["positions"]),
                            ]
                        )
            with (a.out / "fields.csv").open("w", encoding="utf-8", newline="") as fp:
                writer = csv.writer(fp)
                writer.writerow(
                    [
                        "family",
                        "id",
                        "source",
                        "field",
                        "note",
                        "Hz_440",
                        "Hz_432",
                        "position",
                    ]
                )
                for code, r in CATALOG.items():
                    mapped = patch({"scale": code}, 440)
                    for i, x in enumerate(mapped["fields"]):
                        writer.writerow(
                            [
                                r["family"],
                                code,
                                r["source"],
                                i,
                                label(x),
                                *[
                                    round(hz * 2 ** ((x - 69) / 12), 4)
                                    for hz in (440, 432)
                                ],
                                mapped["positions"][i],
                            ]
                        )
            return
        if a.make_bank:
            from banks import generate

            generate(a.make_bank, a.recipe, a.out, read, patch, save)
            return
        if (a.instrument or a.tone) and not a.audition:
            cli.error("Use instrument and tone inside tracks for scores")
        if a.audition:
            s = audition(a.audition, a.instrument, a.tone, a.side)
            if a.samples:
                if len(a.samples) != 1 or a.profile or a.tone:
                    cli.error("Audition one bank without a profile or tone")
                s["tracks"][0]["bank"] = a.samples[0].split("=", 1)[0]
            elif a.profile:
                s["tracks"][0]["profile"] = a.profile
        else:
            s = read(ROOT / "assets/three-metals.json" if a.demo else a.score)
        if a.reverb:
            s["reverb"] = a.reverb
        banks = {k: Path(v) for k, v in (pair.split("=", 1) for pair in a.samples)}
        for player, path in paths.items():
            if path:
                if player in s:
                    cli.error(f"Duplicate {player} score")
                s[player] = read(path)
                if player == "stylophone" and path.with_suffix(".tempo.json").is_file():
                    from session import import_clock

                    import_clock(s, s[player], read(path.with_suffix(".tempo.json")))
        if any(key in s for key in players.PLAYERS):
            from session import perform

            perform(s, a, banks, arrange, render, save)
        elif any(dirs.values()):
            cli.error("Include a companion part or pass its score on the command line")
        else:
            render(s, a.out, a.mp3, a.stems, banks)
    except (
        TypeError,
        ValueError,
        KeyError,
        IndexError,
        OSError,
        sf.LibsndfileError,
    ) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
