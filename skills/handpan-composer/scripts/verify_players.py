"""Optional integration suite. Requires all eight companions and Node.js."""

import argparse
from pathlib import Path
from types import SimpleNamespace

import mido
import numpy as np
import soundfile as sf
from handpan import ROOT, SR, arrange, read, render, save
from players import PLAYERS
from session import perform


def verify(base, names):
    master, rate = sf.read(str(base) + ".wav")
    assert rate == SR and master.shape[1] == 2 and np.max(abs(master)) <= 0.821
    mix = np.zeros_like(master)
    for key in names:
        stem, r = sf.read(f"{base}.{key}.wav")
        assert r == rate and stem.shape == mix.shape and np.max(abs(stem)) > 0.0001, key
        mix += stem
    assert np.max(abs(mix - master)) < 2e-6
    mid = mido.MidiFile(str(base) + ".mid", charset="utf-8")
    assert abs(mid.length - len(master) / rate) < 0.003, (
        mid.length,
        len(master) / rate,
    )
    print(base.name, "verified", len(master), "frames")


def test(args):
    source = read(ROOT / "assets/constellation.json")
    cases = {
        "handpan": {
            "tracks": [
                {
                    "scale": "D Kurd",
                    "bars": [
                        [[0, {"chord": "Dm", "roll": 0.20}, 0.45], [1.61, "A3", 0.41]]
                    ],
                }
            ]
        },
        "omnichord": {
            "model": "om84",
            "mode": "manual",
            "bars": [{"chord": "Dm", "sweeps": [[0, 0, 4, 0.27, 0.6]]}],
        },
        "kaossilator": {
            "key": "D4",
            "scale": "MIP",
            "tracks": [
                {
                    "program": "L.00",
                    "events": [{"at": 0, "dur": 1, "x": 0.1, "y": 0.44}],
                }
            ],
        },
        "chiptune": {
            "bars": 1,
            "tracks": [
                {"id": "chip:glass", "notes": [[0, 0.44, "A4"], [1, 0.5, "D4"]]}
            ],
        },
        "handmusic": {
            "body_only": True,
            "tracks": [{"name": "Body", "bars": [[[0, "@peito"], [1, "@estalo"]]]}],
        },
        "theremin": {"tone": "veludo", "phrases": [[0, "D4", 1.4, 0.48]]},
        "seaboard": {"model": "rise-2", "tone": "silk", "notes": [[0, "A4", 1.5, 0.6]]},
        "liven-ambient": {
            "steps": 4,
            "step": 1,
            "tail": 1.3,
            "layers": {"pad": {"notes": [[1, "D4", 2, 0.56]]}},
        },
    }
    args.out.mkdir(parents=True, exist_ok=False)
    for key, data in cases.items():
        track = {"voice": "cross", "follow": "plate" if key == "omnichord" else key}
        if key == "handmusic":
            track.update(
                followPart=track.pop("follow"), triggerNote=38, triggerGate=0.21
            )
        score = {
            "bpm": 100,
            "tail": 4,
            "bars": [{}],
            "stylophone": {"output": "studio", "tracks": [track]},
        }
        if key == "handpan":
            score.update(data)
        else:
            score[key] = data
        base = args.out / key
        perform(
            score,
            SimpleNamespace(
                **{**vars(args), "out": base, "mp3": False, "stems": False}
            ),
            {},
            arrange,
            render,
            save,
        )
        verify(base, [key, "stylophone"])
    base = args.out / "all"
    perform(
        source,
        SimpleNamespace(**{**vars(args), "out": base, "mp3": True, "stems": True}),
        {},
        arrange,
        render,
        save,
    )
    verify(base, ["handpan", *PLAYERS])
    print("Eight synth pairings and full ensemble passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    for key in PLAYERS:
        parser.add_argument("--" + key + "-dir", type=Path)
    test(parser.parse_args())
