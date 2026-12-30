"""Synthetic strikes and diffuse stereo room. No recordings or external IRs."""

import numpy as np
from scales import number
from scipy.signal import butter, oaconvolve, sosfilt

SR = 48000
# time to -60 dB at A3, octave, twelfth, upper edge, body, spectral beating in Hz, contact
PATCHES = {
    "handpan": {
        "stainless": (4.25, 0.52, 0.35, 0.21, 0.28, 1.13, 0.75),
        "nitrided": (2.35, 0.65, 0.48, 0.39, 0.36, 1.74, 1.28),
        "ember": (5.35, 0.40, 0.23, 0.12, 0.37, 0.84, 0.62),
        "deep": (4.8, 0.36, 0.20, 0.14, 0.71, 0.67, 0.9),
        "bright": (3.85, 0.72, 0.57, 0.52, 0.22, 2.2, 1.1),
        "muted": (1.32, 0.42, 0.24, 0.29, 0.33, 1.7, 1.5),
    },
    "hang": {
        "integral": (2.74, 0.67, 0.28, 0.19, 0.69, 1.48, 1.15),
        "first": (2.98, 0.54, 0.54, 0.36, 0.43, 1.88, 1.34),
        "low": (3.39, 0.6, 0.22, 0.13, 0.81, 1.02, 0.98),
    },
    "tongue": {
        "octave": (5.4, 0.50, 0.065, 0.19, 0.16, 0.54, 0.52),
        "classic": (4.55, 0.072, 0.035, 0.23, 0.12, 0.43, 0.59),
        "overtone": (6.28, 0.33, 0.29, 0.23, 0.21, 0.71, 0.56),
        "mini": (2.58, 0.17, 0.06, 0.42, 0.09, 1.4, 1.08),
    },
}
ROOMS = {
    "air": (0.43, 7.2, 42, 0.55),
    "hall": (0.33, 4.3, 28, 0.42),
    "cloud": (0.52, 11, 62, 0.68),
    "room": (0.20, 1.55, 14, 0.36),
    "dry": (0, 1, 0, 0),
}
AUX = ("shaker", "buzz", "clap", "chick")
STROKES = (
    "open",
    "soft",
    "finger",
    "thumb",
    "slap",
    "rim",
    "mute",
    "harmonic",
    "octave",
    "fifth",
    "gu",
    "mallet",
    "felt",
    "rubber",
) + AUX
TAU = 2 * np.pi


def room(data):
    if isinstance(data, str):
        data = {"preset": data}
    wet, rt, pre, damp = ROOMS[data.get("preset", "air")]
    if set(data) - {"preset", "mix", "seconds", "preMs", "damping", "width"}:
        raise ValueError("Unknown reverb option")
    return (
        number(data.get("mix", wet), 0, 1, "mix"),
        number(data.get("seconds", rt), 0.2, 25, "reverb seconds"),
        number(data.get("preMs", pre), 0, 300, "preMs") * 0.001,
        number(data.get("damping", damp), 0, 1, "damping"),
        number(data.get("width", 1), 0, 1.5, "width"),
    )


def filt(x, f, btype="lowpass"):
    return sosfilt(butter(2, f, btype=btype, fs=SR, output="sos"), x, axis=0)


def space(send, settings):
    """Decorrelated stereo early reflections and progressively darker late diffusion."""
    wet, rt, pre, damp, width = settings
    out = np.zeros((len(send), 2), np.float32)
    if not wet or not np.any(send):
        return out
    rng = np.random.default_rng(8201)
    t = np.arange(round(rt * 1.12 * SR)) / SR
    envelope = (1 - np.exp(-t / 0.054)) * np.exp(-6.91 * t / rt)
    norm = np.linalg.norm(envelope)
    for i in range(2):
        noise = rng.standard_normal(len(t))
        # Keep warmth in the tail. Normalize in the passband, not by broadband RMS.
        lo = filt(noise, 1400)
        ir = filt(
            (lo + (noise - lo) * np.exp(-t * (17 * damp) / rt)) * envelope / norm,
            95,
            "highpass",
        )
        ir = filt(ir, 10500 - 6800 * damp)
        for ms, gain in zip(
            (3, 14, 22, 35, 47, 64, 82), (0.26, -0.18, 0.17, 0.15, -0.105, 0.089, 0.08)
        ):
            ir[round((ms + rng.uniform(-2, 2)) * 0.001 * SR)] += gain
        start = round(pre * SR)
        if start < len(send):
            out[start:, i] = oaconvolve(send, ir.astype("f"), mode="full")[
                : len(send) - start
            ]
    mid = out.mean(axis=1, keepdims=True)
    return (mid + width * (out - mid)) * wet


def noise_hit(rng, style):
    t = np.arange(round(0.34 * SR)) / SR
    band, length = {
        "clap": ((740, 5100), 0.032),
        "chick": ((6100, 14000), 0.019),
        "shaker": ((3900, 10500), 0.052),
        "buzz": ((940, 8450), 0.064),
    }[style]
    env = np.exp(-t / length)
    if style == "clap":
        env *= 0.46 + 2.2 * (np.sin(t * 303) > 0.47) * (t < 0.035)
    if style == "buzz":
        env *= 0.7 + 0.35 * np.sin(t * 811)
    if style == "shaker":
        env *= np.minimum(1, t / 0.021)
    return (
        0.27
        * filt(rng.normal(size=len(t)), band, "bandpass")
        * env
        * (1 - np.exp(-t / 0.0008))
    )


def strike(f, base, v, tech, idx, patch, rng):
    """Mode splitting and delayed energy transfer model the bloom after contact."""
    if tech in AUX:
        return v * noise_hit(rng, tech)
    inst = patch["instrument"]
    tongue = inst == "tongue"
    decay, octave, fifth, edge, body, beat, click = PATCHES[inst][patch["tone"]]
    duration = (
        decay
        * (220 / f) ** 0.25
        * (0.72 + 0.39 * v)
        * patch["sustain"]
        * (1 - 0.85 * patch["damper"])
    )
    bright = (0.45 + 0.77 * v) * patch["brightness"]
    if tech in ("soft", "felt"):
        click *= 0.4
        bright *= 0.48
    elif tech in ("finger", "slap", "rim"):
        click *= 1.6
        bright *= 1.22
    elif tech == "thumb":
        body *= 1.5
        bright *= 0.71
    elif tech in ("mallet", "rubber"):
        click *= 0.74
        bright *= 0.86
        duration *= 1.14
    if tech == "mute":
        duration *= 0.11
    if tech in ("rim", "slap", "gu"):
        duration = 0.61 if tech != "gu" else 1.36
    y = np.zeros(int(SR * min(20, max(0.45, duration * 1.23))), dtype=np.float64)

    def mode(hz, gain, rt, rise=0.002, split=0, bend=0.0):
        if hz >= 0.45 * SR or not gain:
            return
        n = min(len(y), max(60, round(1.2 * rt * SR)))
        t = np.arange(n) / SR
        phase = TAU * hz * (t + bend * 0.021 * (1 - np.exp(-t / 0.021))) + rng.uniform(
            -0.44, 0.44
        )
        wave = np.sin(phase)
        if split:
            wave = 0.80 * wave + 0.20 * np.sin(phase + TAU * split * t + 0.23)
        y[:n] += gain * wave * np.exp(-6.91 * t / rt) * (1 - np.exp(-t / rise))

    contact = 0.004 if tech in ("felt", "soft", "mallet", "rubber") else 0.0016
    cavity = patch.get("guHz", max(50, min(136, base * 0.52)))
    if patch.get("plug", False):
        body *= 0.2
    if tech == "gu":
        mode(cavity, 1.5, 1.1, 0.005, bend=0.049)
        mode(cavity * 2, 0.52, 0.51)
        mode(cavity * 4.01, 0.18, 0.48)
    elif tech in ("rim", "slap"):
        for freq, level in [
            (183, 0.43),
            (433, 0.46),
            (719, 0.27),
            (1247, 0.21),
            (2197, 0.18),
            (3769, 0.09),
        ]:
            mode(
                freq * (1.27 if tech == "rim" else 1),
                level,
                0.26 * (500 / freq) ** 0.32,
                0.0008,
            )
        click *= 2.9
    else:
        high = tech in ("harmonic", "octave", "fifth")
        main = 0.11 if high else 1
        if high:
            octave, fifth = (0.17, 1.02) if tech == "fifth" else (1.04, 0.13)
        if idx == 0:
            body *= 1.68
            octave *= 1.17
        d = beat * (0.75 + 0.46 * v) * rng.uniform(0.92, 1.08)
        mode(f, main, duration, contact, d * 0.64, 0.006 * v if tongue else 0.014 * v)
        mode(
            2 * f + 0.13, octave * bright, duration * 0.81, contact * 1.62, d, 0.005 * v
        )
        mode(
            3 * f - 0.21,
            fifth * bright,
            duration * 0.53,
            contact * 1.16,
            -1.6 * d,
            0.008 * v,
        )
        # Shell and tongue flexural modes are intentionally inharmonic.
        partials = (
            [
                (2.73, 0.52, 0.34),
                (5.84, 0.75, 0.39),
                (8.21, 0.44, 0.19),
                (11.68, 0.21, 0.14),
            ]
            if tongue
            else [
                (1.48, 0.28, 0.18),
                (2.43, 0.35, 0.12),
                (3.98, 0.65, 0.28),
                (4.79, 0.37, 0.13),
                (6.23, 0.46, 0.088),
                (8.72, 0.30, 0.076),
            ]
        )
        for ratio, level, rt in partials:
            mode(
                ratio * f,
                level * edge * bright,
                rt * min(1, duration),
                contact * 0.48,
                bend=0.009,
            )
        mode(cavity, body, 0.51, 0.002, bend=0.07)
        mode(512.4, click * 0.14, 0.112, 0.0008, bend=0.017)
        mode(879.1, click * 0.09, 0.088, 0.0008, bend=0.013)
        mode(base * 1.013, body * 0.45, 0.32, 0.003)
        mode(1.24 * f, click * 0.45, 0.065, 0.0009, bend=0.47)
        if idx and abs(f - 2 * base) > 3:
            mode(base * 2, 0.055 * patch["coupling"], duration * 0.53, 0.032, 1.3)
    n = min(len(y), round(0.09 * SR))
    t = np.arange(n) / SR
    tap = filt(
        rng.standard_normal(n), [330, min(14000, 1300 + bright * 3400)], "bandpass"
    )
    y[:n] += (
        click
        * (0.48 + 0.6 * v)
        * 0.78
        * tap
        * (1 - np.exp(-t / 0.00046))
        * np.exp(-t / (contact + 0.0034))
    )
    y[-300:] *= np.linspace(1, 0, 300)
    return y * v**1.3 * rng.uniform(0.965, 1.035)
