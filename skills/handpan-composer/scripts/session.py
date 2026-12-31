"""Render a common score with the installed Composer engines, one clock and one MIDI conductor."""

import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mido
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from metal import SR
from players import EXTRA, align, append_ports, follow, locate, native_grid, produce
from scales import number
from tempo import PPQ, TempoMap, meter_beats


def share(target, key, value):
    if key in target and target[key] != value:
        raise ValueError(f"Conflicting {key} in joint score")
    target[key] = value


def import_clock(score, stylo, grid):
    """Restore the true clock of a companion export before merging settings."""
    if set(grid) - {"bpm", "meter", "seconds", "bars", "tempoMap"}:
        raise ValueError("Unexpected tempo sidecar fields")
    bars = score.setdefault("bars", [])
    bars.extend({} for _ in range(len(grid["bars"]) - len(bars)))
    for timing, bar in zip(grid["bars"], bars):
        for k, v in timing.items():
            if k not in ("bpm", "endBpm"):
                raise ValueError("Invalid timing bar")
            share(bar, k, v)
    for k in ("bpm", "meter", "seconds", "tempoMap"):
        if k in grid:
            stylo[k] = grid[k]


def prepare(score, arrange, extra=None):
    hp = copy.deepcopy(score)
    hp.setdefault("tracks", [])
    om = hp.pop("omnichord", None)
    st = hp.pop("stylophone", None)
    settings = hp.pop("mix", {})
    if not isinstance(settings, dict) or set(settings) - {
        "handpanDb",
        "omnichordDb",
        "stylophoneDb",
        "lufs",
        *(key + "Db" for key in EXTRA),
    }:
        raise ValueError("Use a player ID followed by Db, or lufs")
    if om is not None:
        if (
            not isinstance(om, dict)
            or not isinstance(om.get("bars"), list)
            or not om["bars"]
        ):
            raise ValueError("omnichord needs bars")
        if om.get("preset", 0) != 0:
            raise ValueError("Use preset 0 for combined MIDI")
        if "stylophone" in om:
            if st is not None:
                raise ValueError("Duplicate stylophone part")
            st = om.pop("stylophone")
    if st is not None and not isinstance(st, dict):
        raise ValueError("stylophone must be a score")
    if (
        st is not None
        and om is None
        and any(
            "follow" in t and t["follow"] not in ("handpan", *EXTRA)
            for t in st.get("tracks", [st])
        )
    ):
        raise ValueError(
            "follow needs an Omnichord score. Otherwise supply written bars."
        )
    if st is not None:
        for track in st.get("tracks", [st]):
            if "followPart" in track:
                key = track.pop("followPart")
                if key not in ("handpan", *EXTRA) or "follow" in track:
                    raise ValueError(
                        "Choose one player ID for followPart or use follow for Omnichord"
                    )
                track["follow"] = key
                if "followGate" not in track:
                    track.setdefault("triggerGate", 0.32)
            if "triggerGate" in track:
                if (
                    track.get("follow") not in ("handpan", *EXTRA)
                    or "followGate" in track
                ):
                    raise ValueError("Use one triggerGate on a player follower")
                track["followGate"] = track.pop("triggerGate")
    if om is None and st is None and not extra:
        raise ValueError("Missing companion score")
    for part in (om, st):
        if part is None:
            continue
        for key in ("bpm", "meter", "a4", "seconds", "tail", "tempoMap"):
            if key in part:
                value = part.pop(key)
                if (
                    key == "meter"
                    and part is st
                    and value == 3
                    and hp.get("meter") == "6/8"
                ):
                    continue
                share(hp, key, value)
    hp.setdefault("bpm", 76)
    hp.setdefault("meter", 4)
    hp.setdefault("a4", 440)
    for t in hp["tracks"]:
        if t.get("a4", hp["a4"]) != hp["a4"]:
            raise ValueError("Conflicting track a4")
    grid = hp.setdefault("bars", [])
    n = max([len(grid)] + [len(t["bars"]) for t in hp["tracks"]])
    if st is not None:
        n = max([n] + [len(t.get("bars", [])) for t in st.get("tracks", [st])])
    if om is not None:
        if n > len(om["bars"]):
            raise ValueError(
                "Pad the Omnichord score with explicit rests to cover all parts"
            )
        n = len(om["bars"])
    grid.extend({} for _ in range(n - len(grid)))
    if om is not None:
        for a, b in zip(grid, om["bars"]):
            for key in ("bpm", "endBpm"):
                if key in b:
                    share(a, key, b[key])
                if key in a:
                    share(b, key, a[key])
    if hp["tracks"]:
        _, clock, duration, _ = arrange(hp)
    else:
        if not n:
            raise ValueError("Set the session length with bars, such as [{},{}]")
        if set(hp) - {
            "title",
            "seed",
            "a4",
            "bpm",
            "meter",
            "bars",
            "seconds",
            "tail",
            "tempoMap",
            "tracks",
        }:
            raise ValueError(
                "Unexpected global option for a session without handpan tracks"
            )
        clock = TempoMap(hp)
        duration = hp.get(
            "seconds",
            clock.at(n * meter_beats(hp)) + number(hp.get("tail", 4), 0, 60, "tail"),
        )
    number(duration, 1, 600, "session seconds")
    hp["seconds"] = duration
    if om is not None:
        for key in ("bpm", "meter", "a4", "seconds", "tail", "tempoMap"):
            if key in hp:
                om[key] = hp[key]
        if st is not None:
            om["stylophone"] = st
    elif st is not None:
        st.update(meter=meter_beats(hp), a4=hp["a4"], bpm=max(clock.rates))
        # Compile on a temporary uniform beat grid. Retiming maps each stroke,
        # gate and slide point through the shared tempo curve before synthesis.
        st["seconds"] = min(600, clock.beats(duration) * 60 / st["bpm"])
    return hp, om, st, settings


def run(*args):
    try:
        subprocess.run([sys.executable, "-B", *map(str, args)], check=True)
    except subprocess.CalledProcessError as exc:
        raise ValueError(
            "Companion render failed. Check the instrument error above."
        ) from exc


def expand_cross(cli, folder):
    """Ask the installed panel for its actual events and give Cross written notes."""
    sys.path.insert(0, str(cli.parent))
    import duet
    import omni

    path = folder / "omnichord.json"
    score = json.loads(path.read_text(encoding="utf-8"))
    events, _ = omni.arrange(score)
    st = score["stylophone"]
    for track in st.get("tracks", [st]):
        if track.get("voice") == "cross" and "follow" in track:
            if "bars" in track:
                raise ValueError("Choose follow or written Cross bars")
            request = {
                "voice": "pluck",
                "follow": track.pop("follow"),
                "shift": track.pop("shift", 0),
            }
            duet.follow(request, events, len(score["bars"]), meter_beats(score))
            track["bars"] = request["bars"]
    path.write_text(
        json.dumps(score, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def stylo_worker(cli, folder):
    sys.path.insert(0, str(cli.parent))
    import stylo

    data = json.loads((folder / "stylophone.json").read_text(encoding="utf-8"))
    hp = json.loads((folder / "handpan.score.json").read_text(encoding="utf-8"))
    stylo.bright_pink(data)
    stylo.render(data, folder / "partner", clock=TempoMap(hp), seconds=hp["seconds"])
    if hp.get("meter") == "6/8":
        tabs = folder / "partner.tabs.txt"
        if tabs.exists():
            tabs.write_text(
                tabs.read_text(encoding="utf-8").replace("3/4", "6/8", 1),
                encoding="utf-8",
            )
        mid = mido.MidiFile(folder / "partner.mid")
        mid.tracks[0] = mido.MidiFile(folder / "handpan.mid", charset="utf-8").tracks[0]
        mid.save(folder / "partner.mid")


def combine(folder, out, keys=()):
    hp = mido.MidiFile(folder / "handpan.mid", charset="utf-8")
    if not (folder / "partner.mid").exists():
        append_ports(hp, folder, keys)
        hp.save(out)
        return
    partner = mido.MidiFile(folder / "partner.mid")

    def clock(mid):
        at = 0
        timeline = []
        for msg in mid.tracks[0]:
            at += msg.time
            if msg.type == "set_tempo":
                timeline.append((at, msg.tempo))
        return timeline

    if (
        hp.ticks_per_beat != PPQ
        or partner.ticks_per_beat != PPQ
        or clock(hp) != clock(partner)
    ):
        raise ValueError("Different MIDI clocks. Check the companion versions.")
    used = {
        msg.channel
        for track in partner.tracks
        for msg in track
        if hasattr(msg, "channel")
    }
    free = [ch for ch in range(16) if ch != 9 and ch not in used]
    if len(hp.tracks) - 1 > len(free):
        raise ValueError("Too many parts for a single 16-channel MIDI file")
    for ch, track in zip(free, hp.tracks[1:]):
        track.name = "Handpan / " + track.name
        for msg in track:
            if hasattr(msg, "channel"):
                msg.channel = ch
    hp.tracks.extend(partner.tracks[1:])
    append_ports(hp, folder, keys)
    hp.save(out)


def perform(score, args, banks, arrange, render, save):
    extra = {key: copy.deepcopy(score[key]) for key in EXTRA if key in score}
    hp, om, st, mix = prepare(
        {k: v for k, v in score.items() if k not in extra}, arrange, extra
    )
    clock = TempoMap(hp)
    programs = {}
    for key, data in extra.items():
        native_grid(key, data, hp, clock)
        programs[key] = locate(key, getattr(args, key.replace("-", "_") + "_dir"))
    dest = args.out
    dest.parent.mkdir(parents=True, exist_ok=True)
    if any(f.name.startswith(dest.name + ".") for f in dest.parent.iterdir()):
        raise FileExistsError("Use a fresh session output prefix")
    omni = locate("omnichord", args.omnichord_dir) if om is not None else None
    stylo = locate("stylophone", args.stylophone_dir) if st is not None else None
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        out = folder / "mix"
        files = {}
        if hp["tracks"]:
            render(hp, folder / "handpan", stems=args.stems, banks=banks)
            files["handpan"] = "handpan"
        else:
            from handpan import notation

            save(folder / "handpan.score.json", hp)
            notation(hp, [], clock, hp["seconds"], folder / "handpan")
        paths = {
            key: produce(key, programs[key], data, folder, save)
            for key, data in extra.items()
        }
        if st is not None:
            follow(st, hp, folder, arrange, set(files) | set(extra))
        if omni:
            save(folder / "omnichord.json", om)
            if st and any(
                t.get("voice") == "cross" and "follow" in t
                for t in st.get("tracks", [st])
            ):
                run(Path(__file__).resolve(), "cross", omni, folder)
            stylo_args = ["--stylophone-dir", stylo.parents[1]] if stylo else []
            run(
                omni,
                "--score",
                folder / "omnichord.json",
                "--out",
                folder / "partner",
                *stylo_args,
            )
            if stylo:
                files.update(
                    omnichord="partner.omnichord", stylophone="partner.stylophone"
                )
            else:
                files["omnichord"] = "partner"
        elif stylo:
            save(folder / "stylophone.json", st)
            save(
                folder / "stylophone.tempo.json",
                {
                    k: hp[k]
                    for k in ("bpm", "meter", "seconds", "bars", "tempoMap")
                    if k in hp
                },
            )
            run(Path(__file__).resolve(), stylo, folder)
            files["stylophone"] = "partner"
        combine(folder, out.with_suffix(".mid"), extra)
        layers = {}
        for key, path in paths.items():
            y = align(path, round(hp["seconds"] * SR))
            if y.shape[1] == 1:
                y = np.repeat(y, 2, axis=1) / np.sqrt(2)
            layers[key] = y * 10 ** (
                number(mix.get(key + "Db", 0), -60, 12, key + "Db") / 20
            )
        for name, file in files.items():
            y, sr = sf.read(folder / (file + ".wav"), always_2d=True)
            if (
                sr != SR
                or len(y) != round(hp["seconds"] * SR)
                or y.shape[1] not in (1, 2)
            ):
                raise ValueError(f"Unexpected audio length or format for {name}")
            if y.shape[1] == 1:
                y = np.repeat(y, 2, axis=1) / np.sqrt(2)
            db = number(mix.get(name + "Db", 0), -60, 12, name + "Db")
            layers[name] = y * 10 ** (db / 20)
        total = sum(layers.values())
        loud = pyln.Meter(SR).integrated_loudness(total)
        if not np.isfinite(loud):
            raise ValueError("Silent session")
        gain = min(
            0.82 / max(np.max(abs(y)) for y in [total, *layers.values()]),
            10 ** ((number(mix.get("lufs", -17), -35, -8, "lufs") - loud) / 20),
        )
        sf.write(folder / "mix.wav", total * gain, SR, subtype="PCM_24")
        if args.mp3:
            sf.write(folder / "mix.mp3", total * gain, SR, compression_level=0.12)
        for name, y in layers.items():
            sf.write(folder / f"mix.{name}.wav", y * gain, SR, subtype="FLOAT")
        save(folder / "mix.score.json", score)
        if args.stems:
            for p in folder.glob("handpan.*.wav"):
                y, sr = sf.read(p)
                sf.write(
                    folder / ("mix." + p.name),
                    y * gain * 10 ** (mix.get("handpanDb", 0) / 20),
                    sr,
                    subtype="FLOAT",
                )
        for f in folder.iterdir():
            if not hp["tracks"] and f.name.startswith("handpan."):
                continue
            if f.name.startswith("mix."):
                suffix = f.name[3:]
            elif f.suffix in (".json", ".mid", ".txt", ".csv"):
                label = (
                    "omnichord"
                    if omni and not stylo
                    else "stylophone"
                    if not omni
                    else "partners"
                )
                suffix = "." + f.name.replace("partner.", label + ".", 1)
                if f.name.startswith("partner.stylophone.") or f.name.startswith(
                    "partner.omnichord."
                ):
                    suffix = "." + f.name[len("partner.") :]
            else:
                continue
            with f.open("rb") as source, Path(str(dest) + suffix).open("xb") as target:
                shutil.copyfileobj(source, target)
        print(
            f"{dest} | {len(total) / SR:.3f} seconds | {len(layers)} players | {loud + 20 * np.log10(gain):.1f} LUFS"
        )


if __name__ == "__main__":
    if sys.argv[1] == "cross":
        expand_cross(*map(Path, sys.argv[2:]))
    else:
        stylo_worker(*map(Path, sys.argv[1:]))
