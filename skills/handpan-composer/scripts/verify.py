"""Behavioral checks for tuning, performance, the reverb bus, sample playback and exports."""

import sys
import tempfile
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from handpan import arrange, audition, bank_export, patch, read, render
from metal import PATCHES, SR, STROKES, room, space, strike
from scales import CATALOG, MODES, ROOT, mapping, table


def check():
    for row in CATALOG.values():
        s = audition(row["id"], None, None)
        t, _clock, _dur, _rev = arrange(s)
        assert t[0]["instrument"] == row["family"]
        assert len(t[0]["events"]) == len(t[0]["hz"]) + 1
        assert len(set(t[0]["hz"])) == len(t[0]["hz"])
    for mode in MODES:
        pitches = mapping({"mode": mode, "root": "C3", "count": 15})
        assert len(pitches) == 15 and pitches == sorted(pitches)
    assert mapping({"scale": "E La Siena"}) == [52, 55, 59, 61, 62, 64, 66, 67, 71]
    assert mapping({"scale": "E Amara 20"})[13:] == [48, 50, 54, 55, 57, 60, 72]
    assert list(table("E Amara")) and all(
        "octave-amara" not in s for s in table("E Amara")
    )
    assert mapping({"scale": "D Kurd"}) == [50, 57, 58, 60, 62, 64, 65, 67, 69]
    assert mapping({"scale": "F# Kurd"}) == mapping({"scale": "D Kurd", "transpose": 4})
    assert mapping({"scale": "hang-bayati"})[2] == 63.5
    assert mapping({"notes": ["D3", "Db3"], "cents": [50, -30]}) == [50.5, 48.7]
    assert mapping({"root": "A4", "intervals": [0, 175]}) == [69, 70.75]
    for bad in (
        {"scale": "missing"},
        {"notes": []},
        {"scale": "D Kurd", "mode": "minor"},
        {"cents": [0]},
    ):
        try:
            mapping(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    for family, tones in PATCHES.items():
        for tone in tones:
            p = patch({"instrument": family, "tone": tone, "notes": ["A3"]}, 432)
            assert p["hz"] == [216]
            y = strike(216, 216, 0.7, "open", 0, p, np.random.default_rng(5))
            spectrum = abs(np.fft.rfft(y, n=SR * 3))
            assert abs(spectrum.argmax() / 3 - 216) < 1.1, (tone, spectrum.argmax() / 3)
        for tech in STROKES:
            y = strike(216, 216, 0.7, tech, 0, p, np.random.default_rng(5))
            assert np.isfinite(y).all() and abs(y).max() > 0.01
    impulse = np.zeros(SR * 9, np.float32)
    impulse[0] = 1
    ir = space(impulse, room("air"))
    assert np.all(ir[: round(0.042 * SR)] == 0)
    assert np.std(ir[SR * 4 : SR * 5]) > 1e-6
    assert np.std(ir[SR * 7 :]) < np.std(ir[SR : SR * 2]) * 0.01
    assert abs(np.corrcoef(ir.T)[0, 1]) < 0.5
    assert not space(impulse, room("dry")).any()
    print(
        f"{len(CATALOG)} catalog entries, {len(MODES)} modes, {sum(map(len, PATCHES.values()))} patches, {len(STROKES)} strokes and stereo decay passed"
    )


def exports(folder):
    base = Path(folder) / "timing"
    score = {
        "meter": "6/8",
        "bpm": 80,
        "bars": [{"endBpm": 95}, {}],
        "tempoMap": [[1, 1.5, 88]],
        "tail": 6,
        "tracks": [
            {
                "scale": "e amara 20",
                "bars": [[[0, 13, 0.85], [1.5, [0, 1], 0.6, "soft", 0.4]], []],
            },
            {
                "instrument": "tongue drum",
                "scale": "E La Siena",
                "bars": [[], [[1.5, "C#4", 0.73]]],
            },
        ],
    }
    x = render(score, base, True, True)
    mid = mido.MidiFile(str(base) + ".mid")
    assert abs(mid.length - len(x) / SR) < 0.001
    assert sum(m.type == "note_on" for m in mid) == 4
    assert "C3" in Path(str(base) + ".tabs.txt").read_text(encoding="utf-8")
    assert abs(sf.info(str(base) + ".mp3").duration - len(x) / SR) < 0.05
    stems = [
        sf.read(str(base) + post + ".wav")[0]
        for post in [".01-handpan", ".02-tongue", ".reverb"]
    ]
    assert np.max(abs(x - sum(stems))) < 1e-6
    assert np.max(abs(x[-100:])) < 0.0001 and np.max(abs(x)) <= 0.831
    assert np.max(abs(stems[-1][SR * 7 : SR * 8])) > 0.0001
    for filename in ["three-metals", "three-scales", "accessories"]:
        arrange(read(ROOT / f"assets/{filename}.json"))
    with tempfile.TemporaryDirectory() as tmp:
        bank = Path(tmp) / "bank"
        recipe = {"instrument": "hang", "notes": ["A3"]}
        bank_export(recipe, bank)
        y = render(
            {
                "reverb": "dry",
                "tracks": [{**recipe, "bank": "test", "bars": [[[0, 0]]]}],
            },
            Path(tmp) / "check",
            banks={"test": bank},
        )
        assert np.max(abs(y)) > 0.15
    print("Clock, MIDI, MP3, tabs, stems and bank round trip passed")


if __name__ == "__main__":
    check()
    exports(sys.argv[1] if len(sys.argv) > 1 else "output/test")
