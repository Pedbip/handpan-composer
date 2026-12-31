"""Adapters for installed Composer skills. Scores cannot select executable paths."""

import json
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from math import gcd
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from metal import SR
from scales import ROOT, midi, name, number
from scipy.signal import resample_poly
from tempo import PPQ, meter_beats

EXTRA = {
    "liven-ambient": "liven.py",
    "kaossilator": "kaossilator.py",
    "chiptune": "chip.cjs",
    "handmusic": "handmusic.py",
    "seaboard": "seaboard.py",
    "theremin": "theremin.py",
}
PLAYERS = {"omnichord": "omni.py", "stylophone": "stylo.py", **EXTRA}
SYNTHS = {"pad", "arp", "sub", "saw", "pluck", "blip", "cross"}


def locate(player, folder):
    skill = player + "-composer"
    home = Path.home()
    codex = Path(os.environ.get("CODEX_HOME", home / ".codex"))
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude"))
    if folder:
        roots = [folder.expanduser()]
    else:
        roots = [
            ROOT.parent / skill,
            codex / "skills" / skill,
            claude / "skills" / skill,
            home / ".agents/skills" / skill,
        ]
        market = "pedbip-" + ("liven" if player == "liven-ambient" else player)
        for cache in (codex / "plugins/cache", claude / "plugins/cache"):
            installed = cache / market / skill
            if installed.is_dir():
                roots.extend(
                    sorted(
                        installed.iterdir(),
                        key=lambda p: p.stat().st_mtime,
                        reverse=True,
                    )
                )
        links = home / ".config" / "handpan-composer" / "players.json"
        if links.is_file():
            path = json.loads(links.read_text(encoding="utf-8-sig")).get(player)
            if path:
                local = Path(path).expanduser()
                if not local.is_absolute():
                    raise ValueError("Use absolute paths in players.json")
                roots.append(local)
    for root in roots:
        for base in (root, root / "skills" / skill):
            cli = base / "scripts" / PLAYERS[player]
            if cli.is_file():
                return cli.resolve()
    raise FileNotFoundError(
        f"Install {skill} or pass --{player}-dir PATH to its checkout or skill"
    )


def native_grid(key, data, hp, clock):
    if not isinstance(data, dict):
        raise TypeError(f"{key} needs its own native score object")

    def shared(field, value):
        if field in data and data[field] != value:
            raise ValueError(f"Conflicting {key} {field}")
        data[field] = value

    changes = [[pos, rate] for pos, rate in zip(clock.positions, clock.rates)]
    if key in ("seaboard", "theremin"):
        shared("a4", hp["a4"])
        if key == "seaboard":
            shared("tempoMap", changes)
            if "bpm" in data:
                shared("bpm", hp["bpm"])
        else:
            shared("bpm", clock.rates[0])
            if len(changes) > 1 or "tempoMap" in data:
                shared("tempoMap", changes[1:])
        for track in data.get("tracks", []):
            for field in ("a4", "bpm", "tempoMap"):
                if field in track and track[field] != data.get(field, hp.get(field)):
                    raise ValueError(f"Conflicting {key} track {field}")
        return
    if len(changes) > 1 or "tempoMap" in data:
        raise ValueError(
            f"{key} needs a constant tempo. Render separate sections for tempo changes."
        )
    shared("bpm", clock.rates[0])
    if key == "liven-ambient":
        shared("tuning", hp["a4"])
    if key in ("chiptune", "handmusic"):
        shared("beats", meter_beats(hp))
    if key in ("chiptune", "kaossilator") and hp["a4"] != 440:
        raise ValueError(f"Use A4 440 with {key}")
    if key == "chiptune" and data.get("speed", 1) != 1:
        raise ValueError("Chiptune speed must be 1 in a joint score")


def produce(key, cli, data, folder, save):
    work = folder / key
    work.mkdir()
    score = folder / (key + ".json")
    save(score, data)
    dest = work / "part"
    if key == "chiptune":
        node = shutil.which("node")
        if not node:
            raise FileNotFoundError("Chiptune needs Node.js 18 or newer")
        cmd = [node, cli, "render", score, dest]
        wav, mid = dest / "mix.wav", dest / "notas.mid"
    else:
        cmd = [
            sys.executable,
            "-B",
            cli,
            "--score",
            score,
            "--out",
            dest,
            "--rate",
            "48000",
        ]
        wav, mid = dest.with_suffix(".wav"), dest.with_suffix(".mid")
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        raise ValueError(
            f"{key} rejected its score. Check the preceding error."
        ) from exc
    shutil.copyfile(mid, folder / (key + ".mid"))
    for file in work.glob("part*.csv"):
        shutil.copyfile(file, folder / (key + file.name[4:]))
    for file in work.glob("part-*.mid"):
        shutil.copyfile(file, folder / (key + file.name[4:]))
    return wav


def align(path, frames):
    y, r = sf.read(path, always_2d=True)
    if r != SR:
        divisor = gcd(r, SR)
        y = resample_poly(y, SR // divisor, r // divisor, axis=0)
    if y.shape[1] not in (1, 2) or not np.isfinite(y).all() or not np.any(y):
        raise ValueError(f"Unusable audio from {path.name}")
    if len(y) > frames:
        if len(y) - frames > 2 and np.max(abs(y[frames:])) > 0.0001:
            raise ValueError(
                f"{path.parent.name} exceeds the session. Extend bars, tail or seconds"
            )
        y = y[:frames]
    if len(y) < frames:
        y = np.pad(y, ((0, frames - len(y)), (0, 0)))
    return y


def read_notes(path):
    mid = mido.MidiFile(path, charset="latin1")
    for track in mid.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "note_on" and msg.velocity:
                yield (
                    round(tick * PPQ / mid.ticks_per_beat),
                    msg.note,
                    msg.velocity / 127,
                )


def follow(st, hp, folder, arrange, available):
    """Turn native triggers into editable Stylophone synth events on the common grid."""
    size = meter_beats(hp) * PPQ
    end = len(hp["bars"]) * size
    for track in st.get("tracks", [st]):
        key = track.get("follow")
        if key not in ("handpan", *EXTRA):
            continue
        if key not in available:
            raise ValueError(f"Missing source for follow {key}")
        if track.get("voice") not in SYNTHS or "bars" in track:
            raise ValueError("Use follow on a synth voice without written bars")
        track.pop("follow")
        fixed = track.pop("triggerNote", None)
        if key == "handmusic" and fixed is None:
            raise ValueError("HandMusic rhythms need triggerNote on the synth")
        shift = track.pop("shift", 0)
        if type(shift) is not int or not -48 <= shift <= 48:
            raise ValueError("shift must be an integer within ±48")
        gate = round(
            number(track.pop("followGate", 0.42), 1 / PPQ, 16, "followGate") * PPQ
        )
        if key == "handpan":
            rows = []
            for t in arrange(hp)[0]:
                for at, i, v, tech, _ in t["events"]:
                    if tech in (
                        "open",
                        "soft",
                        "finger",
                        "thumb",
                        "mute",
                        "felt",
                        "rubber",
                        "mallet",
                        "harmonic",
                        "fifth",
                        "octave",
                    ):
                        rows.append((at, round(t["fields"][i]), v))
        else:
            rows = read_notes(folder / (key + ".mid"))
        hits = defaultdict(dict)
        for at, n, v in rows:
            if at >= end:
                raise ValueError(f"Extend the grid to cover {key} triggers")
            if fixed is not None:
                n = fixed if type(fixed) is int else midi(fixed)
            pitch = n + shift
            if not 24 <= pitch <= 96:
                raise ValueError(
                    f"{key} synth follow outside C1 to C7. Adjust shift or triggerNote"
                )
            hits[at][pitch] = max(v, hits[at].get(pitch, 0))
        if not hits:
            raise ValueError(
                f"No pitched triggers from {key}. Supply explicit synth bars"
            )
        bars = [[] for _ in hp["bars"]]
        starts = sorted(hits)
        for tick, stop in zip(starts, starts[1:] + [end]):
            bar, at = divmod(tick, size)
            notes = [name(n) for n in sorted(hits[tick])]
            bars[bar].append(
                [
                    at / PPQ,
                    notes if len(notes) > 1 else notes[0],
                    min(gate, stop - tick) / PPQ,
                    max(hits[tick].values()),
                ]
            )
        track["bars"] = bars


def append_ports(master, folder, keys):
    """Rescale absolute PPQ ticks, keep MPE channels and allocate independent MIDI ports."""
    port = 1
    for key in keys:
        part = mido.MidiFile(folder / (key + ".mid"))
        ports = {}
        for source in part.tracks:
            if not any(hasattr(m, "channel") for m in source):
                continue
            t = master.add_track(key + " / " + (source.name or "Part"))
            pos = prev = 0
            original = 0
            current = None
            for m in source:
                pos += m.time
                if m.type == "midi_port":
                    original = m.port
                    continue
                if m.is_meta:
                    continue
                if original not in ports:
                    if port > 127:
                        raise ValueError("Too many MIDI ports")
                    ports[original] = port
                    port += 1
                tick = round(pos * PPQ / part.ticks_per_beat)
                if current != original:
                    t.append(
                        mido.MetaMessage(
                            "midi_port", port=ports[original], time=tick - prev
                        )
                    )
                    prev = tick
                    current = original
                t.append(m.copy(time=tick - prev))
                prev = tick
