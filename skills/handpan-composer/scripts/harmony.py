"""Spell chords against the fields that are physically present on a tuned shell."""

import re

from scales import NOTES, label, midi, number

SHAPES = {
    "5": (0, 7),
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "dim": (0, 3, 6),
    "aug": (0, 4, 8),
    "sus2": (0, 2, 7),
    "sus4": (0, 5, 7),
    "6": (0, 4, 7, 9),
    "m6": (0, 3, 7, 9),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10),
    "m7b5": (0, 3, 6, 10),
    "dim7": (0, 3, 6, 9),
    "mMaj7": (0, 3, 7, 11),
    "7sus4": (0, 5, 7, 10),
    "add9": (0, 4, 7, 14),
    "madd9": (0, 3, 7, 14),
    "9": (0, 4, 7, 10, 14),
    "maj9": (0, 4, 7, 11, 14),
    "m9": (0, 3, 7, 10, 14),
}


def pitches(t, side):
    if side not in ("top", "bottom", "both"):
        raise ValueError("Choose top, bottom or both for chord fields")
    return [
        i
        for i, n in sorted(enumerate(t["fields"]), key=lambda x: x[1])
        if abs(n - round(n)) < 1e-7 and (side == "both" or i in t[side + "Fields"])
    ]


def voicing(t, symbol, side="both"):
    m = re.fullmatch(
        r"([A-Ga-g][#b]?)([^/]*)(?:/([A-Ga-g][#b]?))?",
        symbol.replace("♯", "#").replace("♭", "b"),
    )
    if not m or m[2] not in SHAPES:
        raise ValueError(f"Unknown chord {symbol!r}. See --chords and the chord guide")
    root = midi(m[1] + "4") % 12
    want = {(root + j) % 12 for j in SHAPES[m[2]]}
    bass = midi(m[3] + "4") % 12 if m[3] else None
    if bass is not None and bass not in want:
        raise ValueError("Slash bass must belong to the chord")
    options = pitches(t, side)
    missing = want - {round(t["fields"][i]) % 12 for i in options}
    if missing:
        raise ValueError(
            f"{symbol} missing {', '.join(NOTES[n] for n in sorted(missing))} on {side}"
        )
    # Try each possible bass. Keep one field per pitch class, preferring
    # root position, a compact span, then a low register.
    solutions = []
    for j, i in enumerate(options):
        low = t["fields"][i]
        pc = round(low) % 12
        if pc not in want or (bass is not None and pc != bass):
            continue
        fields = {}
        for k in options[j:]:
            pitch = round(t["fields"][k]) % 12
            if pitch in want:
                fields.setdefault(pitch, k)
            if len(fields) == len(want):
                solutions.append(
                    (pc != root, t["fields"][k] - low, low, list(fields.values()))
                )
                break
    if not solutions:
        raise ValueError(f"No {symbol} inversion fits the {side} fields")
    return min(solutions)[-1]


def catalog(t, side="both"):
    result = []
    for n in NOTES:
        for suffix in SHAPES:
            symbol = n + suffix
            try:
                ids = voicing(t, symbol, side)
            except ValueError:
                continue
            result.append(
                {
                    "chord": symbol,
                    "notes": [label(t["fields"][i]) for i in ids],
                    "positions": [t["positions"][i] for i in ids],
                    "fields": ids,
                }
            )
    return result


def expand(t, hits, beats):
    for hit in hits:
        if not isinstance(hit, list) or len(hit) < 2 or not isinstance(hit[1], dict):
            yield hit
            continue
        spec = hit[1]
        if set(spec) - {"chord", "side", "roll", "reverse"} or not isinstance(
            spec.get("chord"), str
        ):
            raise ValueError("Use chord, side, roll and reverse inside a chord hit")
        if type(spec.get("reverse", False)) != bool:
            raise ValueError("reverse needs a boolean")
        ids = voicing(t, spec["chord"], spec.get("side", "both"))
        if spec.get("reverse"):
            ids.reverse()
        roll = number(spec.get("roll", 0.125), 0, beats, "roll")
        start = number(hit[0], 0, beats, "beat")
        if roll:
            for j, i in enumerate(ids):
                yield [start + j * roll, i, *hit[2:]]
        else:
            yield [start, ids, *hit[2:]]
