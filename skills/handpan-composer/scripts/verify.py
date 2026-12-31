"""Behavioral checks for tuning, performance, the reverb bus, sample playback and exports."""

import sys
import tempfile
from pathlib import Path

import faces
import harmony
import mido
import numpy as np
import soundfile as sf
from handpan import arrange, audition, bank_export, patch, read, render, sampled, save
from metal import PATCHES, PROFILES, SR, STROKES, project, room, space, strike
from players import native_grid
from scales import CATALOG, MODES, ROOT, mapping, table
from tempo import TempoMap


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


def check_harmony():
    full = patch({"mode": "chromatic", "root": "C3", "count": 24}, 440)
    assert len(harmony.catalog(full)) == 12 * len(harmony.SHAPES) == 252
    kurd = patch({"scale": "D Kurd"}, 440)
    amara = patch({"scale": "E Amara 20"}, 440)
    assert harmony.voicing(kurd, "Dm/A") == [1, 4, 6]
    assert harmony.voicing(kurd, "Dm", "top") == [4, 6, 8]
    assert harmony.voicing(amara, "Cmaj7") == [13, 0, 16, 1]
    assert patch({"scale": "C Amara 20"}, 440)["bottomFields"] == amara["bottomFields"]
    assert not harmony.catalog(patch({"scale": "hang-sadjagrama"}, 440))

    def hits(at, symbol, **opts):
        return arrange(
            {
                "tracks": [
                    {
                        "scale": "D Kurd",
                        "bars": [[[at, {"chord": symbol, **opts}, 0.5, "soft"]]],
                    }
                ]
            }
        )[0][0]["events"]

    assert [(tick, i) for tick, i, *_ in hits(0, "Dm", reverse=True)] == [
        (0, 8),
        (120, 6),
        (240, 4),
    ]
    assert [e[0] for e in hits(1, "Dm", roll=0)] == [960] * 3
    hp = {"bars": [{}, {"bpm": 90}], "bpm": 80, "a4": 440}
    clock = TempoMap(hp)
    for key in ("theremin", "seaboard"):
        native = {}
        native_grid(key, native, hp, clock)
        assert native["tempoMap"][-1] == [4, 90]
    for invalid in (
        lambda: hits(0, "A"),
        lambda: hits(0, "Dm/G"),
        lambda: hits(3.75, "Dm"),
        lambda: hits(0, "Dm", side="bottom"),
        lambda: hits(0, "Dm", roll=-1),
        lambda: native_grid("chiptune", {}, hp, clock),
        lambda: native_grid(
            "handmusic", {"bpm": 102}, hp, TempoMap({"bars": [{}], "bpm": 80})
        ),
    ):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError("Invalid chord or clock accepted")
    print("Chord shapes, inversions, faces, roll timing and shared clocks passed")


def check_projection():
    p = patch(
        {"instrument": "hang", "profile": "freepats", "notes": ["A3", "D4", "G4"]}, 440
    )
    for i, f in enumerate(p["hz"]):
        y = strike(f, 220, 0.65, "open", i, p, np.random.default_rng(35))
        stereo = project(y, p, i, "open")
        assert np.allclose(stereo.mean(axis=1), y)
        assert np.array_equal(y, project(y, {**p, "spread": 0}, i, "open"))
        assert np.array_equal(y, project(y, p, i, "slap"))
        assert 0.70 < np.corrcoef(stereo[:1920].T)[0, 1] < 0.9999
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        save(folder / "bank.json", {"match": "pitch", "hz": [220, 440], "guHz": 73.416})
        x = np.zeros((2400, 2))
        x[100, 0] = 0.25
        x[240, 1] = 0.42
        sf.write(folder / "1-open-90.wav", x, SR, subtype="FLOAT")
        sf.write(folder / "0-gu-90.wav", x, SR, subtype="FLOAT")
        recipe = {"notes": ["C3", "A4", "A4"], "bottomFields": [2], "bank": "test"}
        t = patch(recipe, 440)
        for i, tech in [(1, "open"), (2, "open"), (0, "gu")]:
            assert np.allclose(sampled(folder, t, i, tech, 90 / 127), x)
        assert t["guHz"] == 73.416
        try:
            sampled(folder, t, 0, "open", 0.6)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected pitch substitution")
        recipe.update(
            bars=[[[0, "bottom:A4", 0.6, "open", 0.04]]], accessories={"buzz": 0.1}
        )
        y = render(
            {"tracks": [recipe], "reverb": "dry"},
            folder / "gate",
            banks={"test": folder},
        )
        assert np.isfinite(y).all() and not y[2000:].any()
    print("Dry projection, mono sum, stereo capture, exact pitch, Gu and gates passed")


def check_banks_and_clock():
    from banks import selection
    from session import prepare

    piece = read(ROOT / "assets/lanterns.json")
    hp, om, st, _ = prepare(piece, arrange)
    assert om["stylophone"] == st and hp["seconds"] == om["seconds"]
    assert om["bars"][2]["endBpm"] == 96 and "seconds" not in piece
    for k, x in (("bpm", 93), ("a4", 445), ("meter", 3)):
        try:
            prepare({**piece, "stylophone": {**piece["stylophone"], k: x}}, arrange)
        except ValueError:
            continue
        raise AssertionError(k)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp) / "kit"
        data = selection(
            "full",
            {
                "notes": ["D3", "A3"],
                "bottomFields": [1],
                "fields": ["bottom:0"],
                "velocities": [87],
                "roundRobin": 2,
                "sustain": 0.2,
            },
        )
        bank_export(data, folder)
        info = read(folder / "bank.json")
        assert len(info["files"]) == 2 * len(STROKES)
        t = patch(read(folder / "example.json")["tracks"][0], 440)
        for tech in STROKES:
            a, b, c = [sampled(folder, t, 1, tech, 0.65) for _ in range(3)]
            assert np.array_equal(a, c) and not np.array_equal(a, b), tech
        assert {item["position"] for item in info["files"]} == {
            "bottom:0",
            "bottom:gu",
            "bottom:guing",
            "bottom:shell",
            "top:0",
        }
        try:
            bank_export(data, folder)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Bank overwritten")
        for params in [
            {"velocities": [0]},
            {"roundRobin": 0},
            {"fields": ["top:A3"]},
            {"strokes": ["invalid"]},
        ]:
            try:
                bank_export({**data, **params}, Path(temp) / "bad")
            except ValueError:
                continue
            raise AssertionError(params)
    print("Multi-stroke banks, rotating takes and shared clock passed")


def check_faces():
    for scale in faces.BOTTOM:
        t = patch({"scale": scale}, 440)
        assert len(t["bottomFields"]) > 0
        assert [faces.resolve(t, x) for x in t["positions"]] == list(
            range(len(t["fields"]))
        )
    t = patch({"scale": "E Amara 20"}, 440)
    assert len(t["topFields"]) == 13
    assert [
        faces.resolve(t, "bottom:" + n)
        for n in ["C3", "D3", "F#3", "G3", "A3", "C4", "C5"]
    ] == list(range(13, 20))
    x = patch({"notes": ["D3", "A3", "A3"], "bottomFields": [2]}, 440)
    assert faces.resolve(x, "bottom:A3") == 2 and faces.resolve(x, "top:A3") == 1
    for bad in ["top:C3", "bottom:E3", "bottom:7", "top:13", "left:0"]:
        try:
            faces.resolve(t, bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    for bad in [
        {"bottomFields": [12]},
        {"profile": "freepats"},
        {"bottomFields": [1, 1]},
    ]:
        try:
            patch(bad, 440)
        except ValueError:
            continue
        raise AssertionError(bad)
    for group, meta in PROFILES.items():
        track = patch(
            {"instrument": meta["instrument"], "profile": group, "notes": ["A3"]}, 440
        )
        y = strike(220, 220, 0.7, "open", 0, track, np.random.default_rng(1))
        assert np.isfinite(y).all() and abs(y).max() > 0.1
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "faces"
        score = {
            "reverb": "dry",
            "tracks": [
                {
                    "scale": "E amara 20",
                    "bars": [
                        [
                            [0, ["top:3", "bottom:0"]],
                            [1, "gu"],
                            [2, "shell"],
                            [3, "bottom:guing"],
                        ]
                    ],
                }
            ],
        }
        x = render(score, base)
        assert len(x) > 4 * SR
        events = [m for m in mido.MidiFile(str(base) + ".mid") if m.type == "marker"]
        assert [m.text for m in events] == [
            "top:3",
            "bottom:0",
            "bottom:gu",
            "bottom:shell",
            "bottom:guing",
        ]
        assert all(
            m.text in Path(str(base) + ".tabs.txt").read_text(encoding="utf-8")
            for m in events
        )
        both = read(ROOT / "assets/two-faces.json")
        assert arrange(both)[2] == 38
    print(f"{len(faces.BOTTOM)} two-sided maps and {len(PROFILES)} profiles passed")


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
    check_faces()
    check_harmony()
    check_projection()
    check_banks_and_clock()
    exports(sys.argv[1] if len(sys.argv) > 1 else "output/test")
