"""Keep global field indices stable while exposing both sides of the shell."""

import math

from scales import ALIASES, CATALOG, key, label, midi

# Insertion order is global field order. A lower pitch need not be on the underside.
BOTTOM = {
    "e-amara-20": [13, 14, 15, 16, 17, 18, 19],
    "f-pygmy-11": [9, 10],
    "f-pygmy-19": list(range(12, 19)),
    "c-ashakiran-17": list(range(9, 17)),
    "elaia-lotus-13": [1, 2, 11, 12],
    "elaia-iris-13": [1, 3, 10, 12],
    "elaia-windflower-14": [1, 2, 3, 10, 12],
    "elaia-lunaria-15": [1, 2, 6, 8, 13, 14],
    "elaia-la-sirena-15": [1, 3, 10, 12, 13, 14],
    "elaia-desert-rose-14": [1, 2, 12, 13],
    "elaia-d-magnolia-13": [1, 2, 10, 12],
    "elaia-dahlia-15": [1, 2, 10, 12, 13, 14],
    "elaia-bluebell-13": [1, 3, 10, 12],
    "elaia-bird-of-paradise-15": [1, 9, 10, 12, 13, 14],
    # Studio variants use the same leading fields as earlier scores.
    "d-kurd-13": [9, 10, 11, 12],
    "d-kurd-17": [13, 14, 15, 16],
    "d-kurd-18": [14, 15, 16, 17],
}
SPECIAL = {"gu", "guing", "shell"}


def assign(p):
    code = key(p.get("scale", ""))
    code = ALIASES.get(code, code)
    if code not in CATALOG:
        model = code.partition("-")[2]
        code = ALIASES.get(model, model)
    indices = p.get("bottomFields", BOTTOM.get(code, []))
    n = len(p["fields"])
    if (
        not isinstance(indices, list)
        or any(type(i) != int or not 0 <= i < n for i in indices)
        or len(set(indices)) != len(indices)
    ):
        raise ValueError("bottomFields needs distinct global indices in the layout")
    p["bottomFields"] = sorted(indices)
    p["topFields"] = [i for i in range(n) if i not in indices]
    p["positions"] = [""] * n
    for side in ("top", "bottom"):
        for local, i in enumerate(p[side + "Fields"]):
            p["positions"][i] = f"{side}:{local}"


def resolve(p, x):
    if type(x) == int and 0 <= x < len(p["fields"]):
        return x
    indices = range(len(p["fields"]))
    if isinstance(x, str):
        if ":" in x:
            side, x = x.split(":", 1)
            if side not in ("top", "bottom"):
                raise ValueError("Use top: or bottom: for face-specific hits")
            indices = p[side + "Fields"]
            if x.isdigit():
                if int(x) >= len(indices):
                    raise ValueError(f"No {side}:{x} in this layout")
                return indices[int(x)]
        for i in indices:
            n = p["fields"][i]
            if label(n) == x or ("c" not in x[1:] and round(n) == midi(x)):
                return i
    raise ValueError(f"{p['name']} has no such field {x!r} on the selected face")


def position(p, i, tech):
    return "bottom:" + tech if tech in SPECIAL else p["positions"][i]


def note(p, i, tech):
    if tech == "gu":
        f = p.get("guHz", max(50, min(136, p["hz"][0] * 0.52)))
        return 69 + 12 * math.log2(f / p["a4"])
    if tech == "guing":
        return min(127, p["fields"][0] + 24)
    return p["fields"][i]


def layout(p):
    return {
        side: [
            {
                "id": p["positions"][i],
                "field": i,
                "note": label(p["fields"][i]),
                "Hz": round(p["hz"][i], 3),
            }
            for i in p[side + "Fields"]
        ]
        for side in ("top", "bottom")
    }
