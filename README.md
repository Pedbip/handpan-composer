# Handpan Composer

Compose for handpan, Hang and steel tongue drum with an AI agent or an editable JSON score. The Python renderer runs locally after setup. It synthesizes each strike, the response of the shell and a shared stereo reverb. Personal recordings are optional.

**[Download the offline listening guide](https://github.com/Pedbip/handpan-composer/raw/refs/heads/main/Handpan.html)** · [Three scales](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-scales.mp3) · [Three instruments](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-metals.mp3) · [Accessories](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/accessories.mp3)

Save `Handpan.html` and open it in a browser. The Portuguese guide includes a playable MP3 for each of 284 named tunings and variants, with filters for instrument, notes and maker. Each preview plays the fields in order before returning to the first. The three-scale example changes from D Kurd to E Amara at 0:10 and E La Sirena at 0:20.

> Write a slow E Amara 20 cue. Let a low C3 ring under two gentle finger taps. Bring in an octave tongue drum after eight seconds. Leave room for the final note to float away. Export MP3, WAV, tabs, MIDI and stems.

## Quick start

Use Python 3.10 or newer. From a checkout of this repository, run the following commands.

```sh
python setup.py --test
python compose.py --demo --out output/three-metals --mp3 --stems
python compose.py --scales "D Kurd"
python compose.py --audition "E Amara 20" --tone ember --out output/amara --mp3
python compose.py --score skills/handpan-composer/assets/three-scales.json --out output/scales --mp3
```

The installer creates `.venv-handpan` and downloads Python dependencies. To register the skill for all projects in Codex run `python setup.py --agent codex --user`. For Claude Code use `--agent claude --user`. Omit `--user` to register just in the checkout. The installer leaves differing existing copies untouched. Open a new agent session and invoke `$handpan-composer`. Plugin manifests are included for both clients.

## Write your first score

Save as `rain.json`. Field 0 is the first note. The next two entries play a pair of fields and an octave harmonic.

```json
{
  "bpm": 74,
  "reverb": "air",
  "tracks": [{
    "instrument": "handpan",
    "scale": "D Kurd",
    "tone": "stainless",
    "bars": [
      [[0, 0, 0.8, "thumb"], [1.25, [1, 4], 0.48], [2.5, 4, 0.4, "octave"]]
    ]
  }]
}
```

```sh
python compose.py --score rain.json --out output/rain --mp3 --stems
```

Choose a fresh prefix for each revision. The renderer writes a stereo WAV, MIDI, timed tabs and an editable copy. Optional stems contain one dry track per player plus an isolated reverb return. MIDI represents the trigger pitches approximately. Listen to the WAV for the actual tuning and effects.

## Library

- [Scale catalog and sources](skills/handpan-composer/references/library.md) · 111 handpan entries, 105 Hang entries, 68 tongue drum entries. Some share notes. Supply pitches, cents or intervals for unlisted instruments.
- [Controls, timing and recordings](skills/handpan-composer/references/score.md) · 13 tone profiles and five room settings. The default `air` has a 42 ms pre-delay and a nominal 7.2 second decay.
- [Accessories and compatible gear](skills/handpan-composer/references/accessories.md) · mallets, magnetic effects, pickup blend, damping, tunable tongues, support and care.
- [Agent instructions](skills/handpan-composer/SKILL.md) · [Trio score](skills/handpan-composer/assets/three-metals.json) · [Scale comparison](skills/handpan-composer/assets/three-scales.json) · [Accessory score](skills/handpan-composer/assets/accessories.json).

The tonal models are synthetic interpretations. Maker names identify reference layouts. No manufacturer recordings or third-party sample banks are included. The catalog covers selected published and studio layouts. Builders can vary register, field order, materials and intonation.

## Related projects

[Omnichord Composer](https://github.com/Pedbip/omnichord-composer) and [Stylophone Composer](https://github.com/Pedbip/stylophone-composer) use similar local workflows. This project reuses the Omnichord tempo clock and adapts the launch and registration scripts. Use a common clock and align exported stems at zero.

To rebuild the guide, run `build_catalog.py` with the project interpreter. It reuses MP3s in `output/catalog`. Move that cache aside first after a synthesis or tuning change.
