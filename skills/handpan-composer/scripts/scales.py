"""Pitch maps. Field zero is the first entry, even on a two-sided instrument."""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
DEFAULT = {"handpan": "d-kurd", "hang": "integral", "tongue": "octave-amara"}


def number(x, lo, hi, label):
    if type(x) not in (int, float) or not lo <= x <= hi:
        raise ValueError(f"{label} must be between {lo} and {hi}")
    return x


def midi(note):
    m = re.fullmatch(
        r"([a-gA-G])([#b]?)(-?\d)",
        str(note).replace("♯", "#").replace("♭", "b").strip(),
    )
    if not m:
        raise ValueError(f"Use pitches with octave, e.g. Bb3, got {note!r}")
    key, mod, octave = m.groups()
    return (
        12 * (int(octave) + 1)
        + NOTES.index(key.upper())
        + {"": 0, "#": 1, "b": -1}[mod]
    )


def name(n):
    i = round(n)
    return NOTES[i % 12] + str(i // 12 - 1)


def label(n):
    cents = round(100 * (n - round(n)), 3)
    return name(n) + (f"{cents:+g}c" if cents else "")


def key(s):
    return (
        re.sub(
            "[^a-z0-9]+",
            "-",
            s.lower().replace("♯", "#").replace("♭", "b").replace("#", "s"),
        )
        .strip("-")
        .replace("la-siena", "la-sirena")
    )


with (ROOT / "assets/scales.csv").open(encoding="utf-8-sig") as f:
    CATALOG = {r["id"]: r for r in csv.DictReader(f)}
ALIASES = {
    "kurd": "d-kurd",
    "d-kurd-9": "d-kurd",
    "amara": "e-amara",
    "amara-20": "e-amara-20",
    "kurd-13": "d-kurd-13",
    "kurd-17": "d-kurd-17",
    "kurd-18": "d-kurd-18",
    "la-sirena-15": "elaia-la-sirena-15",
    "e-amara-9": "e-amara",
    "la-sirena": "e-la-sirena",
    "e-la-sirena-9": "e-la-sirena",
    "e-la-sirena-15": "elaia-la-sirena-15",
    "celtic": "d-celtic-minor",
    "d-celtic": "d-celtic-minor",
    "annaziska": "cs-annaziska",
    "pygmy": "f-pygmy",
    "low-pygmy": "f2-low-pygmy",
    "hijaz": "d-hijaz",
    "mystic": "cs-mystic",
    "equinox": "e-equinox",
    "akebono": "fs-akebono",
    "sabye": "d-sabye",
    "onoleo": "b-onoleo",
    "ysha-savita": "nitrided-blue-bell",
    "d3-integral": "integral",
    "hang-integral": "integral",
    "lotus": "d-kurd",
    "iris": "cs-amara",
    "e-romanian": "e-romanian-hijaz",
    "banshiki-cho": "hang-yue-diao",
    "aegean": "c-aegean",
    "golden-gate": "c-golden-gate",
    "raga-desh": "cs-raga-desh",
    "in-sen": "d-insen",
}
# Ascending studio templates. Add the root and repeat as many octaves as needed.
MODES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "lydian": [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "locrian": [0, 1, 3, 5, 6, 8, 10],
    "harmonic-minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic-minor": [0, 2, 3, 5, 7, 9, 11],
    "phrygian-dominant": [0, 1, 4, 5, 7, 8, 10],
    "double-harmonic": [0, 1, 4, 5, 7, 8, 11],
    "hungarian-minor": [0, 2, 3, 6, 7, 8, 11],
    "ukrainian-dorian": [0, 2, 3, 6, 7, 9, 10],
    "lydian-dominant": [0, 2, 4, 6, 7, 9, 10],
    "major-pentatonic": [0, 2, 4, 7, 9],
    "minor-pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "hirajoshi": [0, 2, 3, 7, 8],
    "iwato": [0, 1, 5, 6, 10],
    "in-sen": [0, 1, 5, 7, 10],
    "yo": [0, 2, 5, 7, 9],
    "whole-tone": [0, 2, 4, 6, 8, 10],
    "diminished": [0, 2, 3, 5, 6, 8, 9, 11],
    "chromatic": list(range(12)),
}
MODES.update(ionian=MODES["major"], aeolian=MODES["minor"])


def mapping(t):
    custom = set(t) & {"scale", "notes", "intervals", "mode"}
    if len(custom) > 1:
        raise ValueError("Choose one of scale, notes, intervals or mode per track")
    if "notes" in t:
        if "root" in t:
            raise ValueError(
                "Custom notes already contain the first field. Use transpose to shift them"
            )
        values = [midi(x) for x in t["notes"]]
    elif "mode" in t or "intervals" in t:
        r = midi(t["root"])
        if "intervals" in t:
            values = [
                r + number(v, -8000, 8000, "interval cents") / 100
                for v in t["intervals"]
            ]
        else:
            ints = MODES[key(t["mode"])]
            count = t.get("count", 9)
            if type(count) != int or not 1 <= count <= 128:
                raise ValueError("count must be 1..128")
            values = [
                r + 12 * (i // len(ints)) + ints[i % len(ints)] for i in range(count)
            ]
    else:
        code = key(t.get("scale", DEFAULT[t.get("instrument", "handpan")]))
        code = ALIASES.get(code, code)
        if code not in CATALOG:
            # Let 'F# Kurd' and 'C Amara 20' select the same pattern in another key.
            m = re.fullmatch(r"([a-g])([sb]?)([0-8]?)-(.+)", code)
            if not m:
                raise ValueError(f"Unknown scale {code}. Use --scales or supply notes")
            letter, acc, octave, model = m.groups()
            code = ALIASES.get(model, model)
            if code not in CATALOG:
                raise ValueError(f"Unknown scale {model}. Use --scales or supply notes")
            base = letter.upper() + acc.replace("s", "#") + (octave or "3")
        else:
            base = CATALOG[code]["root"]
        r = midi(t.get("root", base))
        values = [r + int(c) / 100 for c in CATALOG[code]["cents"].split()]
    if not values:
        raise ValueError("Empty layout")
    values.extend(midi(x) for x in t.get("extra", []))
    tuning = t.get("cents", [0] * len(values))
    if len(tuning) != len(values):
        raise ValueError("cents needs one adjustment per field")
    shift = number(t.get("transpose", 0), -96, 96, "transpose")
    return [
        number(v + shift + number(c, -1200, 1200, "cents") / 100, 0, 127, "MIDI pitch")
        for v, c in zip(values, tuning)
    ]


def table(query=""):
    for code, r in CATALOG.items():
        line = f"{r['family']:8} {code:32} {r['source']:9} " + " ".join(
            map(label, mapping({"scale": code}))
        )
        if (
            not query
            or ("-" + key(query) + "-") in ("-" + key(line) + "-")
            or ALIASES.get(key(query)) == code
            or any(
                v == code and a.startswith(key(query) + "-") for a, v in ALIASES.items()
            )
        ):
            yield line
