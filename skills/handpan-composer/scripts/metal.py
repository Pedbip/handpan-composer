"""Synthetic strikes and diffuse stereo room. No recordings or external IRs."""

import json

import numpy as np
from scales import ROOT, number
from scipy.signal import butter, oaconvolve, sosfilt

PROFILES = json.loads((ROOT / "assets/profiles.json").read_text(encoding="utf-8-sig"))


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
    "guing",
    "shell",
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


def target(profile, pitch):
    fields = PROFILES[profile]["fields"]
    keys = sorted(map(int, fields))
    # Interpolate in semitones, clamping beyond the recorded register.
    return {
        c: float(np.interp(pitch, keys, [fields[str(k)][c] for k in keys]))
        for c in fields[str(keys[0])]
    }


def singing(patch, tech):
    return patch["instrument"] != "tongue" and tech not in AUX + (
        "rim",
        "slap",
        "gu",
        "guing",
        "shell",
        "mute",
    )


def project(y, patch, idx, tech):
    """Short, frequency-dependent side reflections. The mono sum keeps the dry attack."""
    if not singing(patch, tech) or not patch["spread"]:
        return y
    # The same field keeps its spatial signature across repeated strokes.
    z = filt(filt(y, 105, "highpass"), 5200)
    side = np.zeros_like(y)
    for k, (ms, gain) in enumerate(
        (
            (0.78, 0.12),
            (2.73, -0.10),
            (5.8, 0.105),
            (9.34, 0.08),
            (16.7, -0.065),
            (24.6, 0.045),
        )
    ):
        delay = round(SR * 0.001 * (ms + 0.09 * ((idx * (k + 2)) % 7)))
        side[delay:] += gain * z[:-delay]
    # Avoid a narrow comb-filter notch removing all the width at one pitch.
    n = min(len(y), round(SR * 0.18))
    ratio = np.sqrt(np.mean(side[:n] ** 2) / max(1e-16, np.mean(y[:n] ** 2)))
    side *= (
        np.clip(0.17 / max(ratio, 0.001), 0.48, 2.2)
        * patch["spread"]
        * (-1 if idx % 2 else 1)
    )
    side[-300:] *= np.linspace(1, 0, 300)
    return np.column_stack((y + side, y - side))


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
    if idx in patch.get("bottomFields", []) and tech not in ("gu", "guing", "shell"):
        bright *= patch["bottomBrightness"]
    measured = "profile" in patch and tech not in (
        "slap",
        "rim",
        "gu",
        "guing",
        "shell",
    )
    if measured:
        m = target(patch["profile"], patch["fields"][idx])
        # Early spectral levels are ratios to the fundamental. Limit bleed from the scale test.
        octave = 10 ** (np.clip(m["h2"], -45, 4) / 20) * 1.13
        fifth = 10 ** (np.clip(m["h3"], -50, 2) / 20) * 1.32
        click = float(
            np.clip(
                10 ** ((m["attack"] + 18) / 20),
                0.025 if patch["profile"] == "shellopan" else 0.13,
                2.6,
            )
        )
        edge = min(edge, 0.15 if tongue else 0.25)
        if "decay" in m:
            duration = (
                np.clip(3 * m["decay"], 0.6, 14)
                * (0.72 + 0.39 * v)
                * patch["sustain"]
                * (1 - 0.85 * patch["damper"])
            )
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
    if measured and tech in ("rubber", "mallet"):
        duration /= 1.14
    if tech == "mute":
        duration *= 0.11
    if tech == "shell":
        duration = 0.5
    if tech == "guing":
        duration = 1.85
    if tech in ("rim", "slap", "gu"):
        duration = 0.61 if tech != "gu" else 1.36
    bloom = patch["bloom"] if singing(patch, tech) else 0
    y = np.zeros(int(SR * min(20, max(0.45, duration * 1.23))), dtype=np.float64)

    def mode(hz, gain, rt, rise=0.002, split=0, bend=0.0):
        if hz >= 0.45 * SR or not gain:
            return
        n = min(len(y), max(60, round(1.2 * rt * SR)))
        t = np.arange(n) / SR
        phase = TAU * hz * (t + bend * 0.021 * (1 - np.exp(-t / 0.021))) + rng.uniform(
            -0.44, 0.44
        )
        if bloom:
            # The modes of the shell reach their peaks at different times.
            phase += bloom * (2.1 * np.sin(hz * 0.071 + idx) if hz > f * 1.1 else 0)
        wave = np.sin(phase)
        if split:
            wave = 0.80 * wave + 0.20 * np.sin(phase + TAU * split * t + 0.23)
        y[:n] += gain * wave * np.exp(-6.91 * t / rt) * (1 - np.exp(-t / rise))

    contact = 0.004 if tech in ("felt", "soft", "mallet", "rubber") else 0.0016
    cavity = patch.get("guHz", max(50, min(136, base * 0.52)))
    if patch.get("plug", False):
        body *= 0.2
    if tech == "guing":
        mode(base * 4, 0.8, 1.44, 0.002, 1.43)
        mode(base * 4 * 2 ** (3 / 12), 0.28, 1.02, 0.001)
        mode(base * 4 * 2 ** (4 / 12), 0.19, 0.86, 0.001)
        mode(cavity, 0.17, 0.35)
    elif tech == "shell":
        for freq, level in (
            (cavity, 0.71),
            (181, 0.48),
            (328, 0.32),
            (582, 0.24),
            (921, 0.16),
        ):
            mode(freq, level, 0.28, 0.001, bend=0.034)
        click *= 1.65
    elif tech == "gu":
        gu = PROFILES.get(patch.get("profile"), {}).get("gu")
        level = 0.33 if patch.get("plug", False) else 1.5
        if gu:
            mode(cavity, level, 3 * gu["decay"], 0.005, bend=0.028)
            for k in (2, 3):
                mode(cavity * k, level * 10 ** (gu[f"h{k}"] / 20), 0.65)
            click = 10 ** ((gu["attack"] + 18) / 20)
        else:
            mode(cavity, level, 1.1, 0.005, bend=0.049)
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
        if idx == 0 and not measured:
            body *= 1.68
            octave *= 1.17
        # Less of the hard, pitch-swept impact at the listener's centre.
        contact += bloom * (0.0021 if inst == "hang" else 0.00125)
        body *= 1 - 0.80 * bloom
        edge *= 1 - 0.48 * bloom
        click *= 1 - 0.55 * bloom
        d = beat * (0.75 + 0.46 * v) * rng.uniform(0.92, 1.08)
        # The centre vibrates first. The octave and twelfth build more slowly.
        strength = np.hypot(octave, fifth) * bright
        # Keep the score fundamental. Only upper modes carry measured detuning.
        h2, h3 = 2 * f + 0.13, 3 * f - 0.21
        if bloom:
            cents = m if measured else {}
            h2 += bloom * (
                2 * f * 2 ** (np.clip(cents.get("cents2", -5), -25, 25) / 1200) - h2
            )
            h3 += bloom * (
                3 * f * 2 ** (np.clip(cents.get("cents3", 4), -25, 25) / 1200) - h3
            )
        transfer = bloom * min(1, strength)
        normal = (1 + strength**2) ** (-0.5 * bloom) if not high else 1
        mode(
            f,
            main,
            duration,
            contact - 0.001 * bloom,
            d * 0.64,
            0.006 * v if tongue else (0.014 - 0.009 * bloom) * v,
        )
        mode(
            h2,
            octave * bright,
            duration * (0.81 + 0.17 * bloom),
            contact * 1.62 + 0.011 * transfer,
            d * (1 + 2.85 * bloom),
            0.005 * v,
        )
        mode(
            h3,
            fifth * bright,
            duration * (0.53 + 0.26 * bloom),
            contact * 1.16 + 0.008 * transfer,
            -(1.6 + 2.4 * bloom) * d,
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
        mode(cavity, body, 0.51, 0.002 + 0.004 * bloom, bend=0.07)
        mode(512.4, click * 0.14, 0.112, 0.0008, bend=0.017)
        mode(879.1, click * 0.09, 0.088, 0.0008, bend=0.013)
        mode(base * 1.013, body * 0.45, 0.32, 0.003)
        mode(1.24 * f, click * 0.45 * (1 - 0.75 * bloom), 0.065, 0.0009, bend=0.47)
        if bloom:
            # A quiet cluster of short flexural resonances keeps the upper
            # spectrum alive after the finger has left the metal.
            for ratio, gain in (
                (5.63, 0.067),
                (7.56, 0.055),
                (9.18, 0.038),
                (11.2, 0.025),
            ):
                mode(
                    f * ratio,
                    click * gain * bloom * bright,
                    min(duration, 0.58),
                    0.004,
                    beat * 3,
                )
        if bloom and patch["coupling"]:
            # Let other fields answer quietly at their actual tuning, including lower fields.
            others = sorted(
                {h for h in patch["hz"] if abs(h - f) > 3},
                key=lambda h: abs(np.log2(h / f)),
            )
            for h in dict.fromkeys(
                ([base] if idx and abs(base - f) > 3 else []) + others[:3]
            ):
                level = (0.108 if h == base else 0.065) / normal
                mode(
                    h,
                    level * bloom * patch["coupling"],
                    duration * 0.74,
                    0.016,
                    beat * 0.43,
                )
        if idx and abs(f - 2 * base) > 3:
            mode(base * 2, 0.055 * patch["coupling"], duration * 0.53, 0.032, 1.3)
    n = min(len(y), round(0.09 * SR))
    t = np.arange(n) / SR
    if bloom:
        # Distribute the contact noise over the onset instead of a single spike.
        click *= (1 + 0.35 * bloom) if measured else 1
    tap = filt(
        rng.standard_normal(n), [330, min(14000, 1300 + bright * 3400)], "bandpass"
    )
    y[:n] += (
        click
        * (0.48 + 0.6 * v)
        * 0.78
        * tap
        * (1 - np.exp(-t / (0.00046 + 0.0028 * bloom)))
        * np.exp(-t / (contact + 0.0034 + 0.005 * bloom))
    )
    y[-300:] *= np.linspace(1, 0, 300)
    if bloom:
        y *= normal
    return y * v**1.3 * rng.uniform(0.965, 1.035)
