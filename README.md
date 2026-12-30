# Handpan Composer 2.0

**An AI agent skill for composing original handpan, Hang and steel tongue drum music.** Describe a scene to Codex, Claude Code or another agent. It can write an editable score, synthesize its own samples and play both sides of the instrument. The Python engine runs offline after setup and needs no external sound bank.

**[Hear the trio](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/lanterns.mp3)** · [Create samples](skills/handpan-composer/references/samples.md) · [Play with Omnichord and Stylophone](skills/handpan-composer/references/ensemble.md) · [Install](#quick-start) · [Skill](skills/handpan-composer/SKILL.md)

**[Download the offline listening guide](https://github.com/Pedbip/handpan-composer/raw/refs/heads/main/Handpan.html)** · [Three scales](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-scales.mp3) · [Three instruments](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-metals.mp3) · [Accessories](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/accessories.mp3)

The offline guide retains the original v1 previews. Save `Handpan.html` and open it in a browser. The Portuguese guide includes a playable MP3 for each of 284 named tunings and variants, with filters for instrument, notes and maker. Each preview plays the fields in order before returning to the first. The three-scale example changes from D Kurd to E Amara at 0:10 and E La Sirena at 0:20.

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

## Make your own samples

Generate one original D3, a custom E Amara bank, a percussion kit, a complete set of strokes for a layout or the entire set of 13 base tones. Each bank includes dry WAVs, a reusable recipe, a manifest and an audition score. The [Ember example](skills/handpan-composer/assets/ember-bank.json) produces 90 samples across two faces with three intensities and alternating takes.

```sh
python compose.py --make-bank open:D3 --out output/ding
python compose.py --make-bank skills/handpan-composer/assets/ember-bank.json --out output/ember
python compose.py --score output/ember/example.json --samples my=output/ember --out output/listen --mp3
```

See [sample selection and sound design](skills/handpan-composer/references/samples.md) for `kit`, `full`, `tones` and custom recipes.

## Perform with Omnichord and Stylophone

[Lanterns on the Water](skills/handpan-composer/assets/lanterns.json) opens with E Amara 20. An OM-84 answers with a sweep. A stylus melody enters as the tempo rises, supported by a synth pad that follows the chord buttons. Install both companion skills for this example. Solo use needs only Handpan Composer.

```sh
python compose.py --score skills/handpan-composer/assets/lanterns.json --out output/lanterns --mp3 --stems
```

Use [the ensemble guide](skills/handpan-composer/references/ensemble.md) to write duets, import separate scores or configure levels. One render produces the master, player stems, a combined MIDI file, tabs and editable parts.

## Both sides of the instrument

[Explore both faces and the calibration results](skills/handpan-composer/references/calibration.md). The renderer supports 17 preset two-sided layouts, custom bottom fields, Gu and shell gestures, nine optional measured profiles, stereo sample playback, adjustable attack, stereo width and rotating sample takes.

```sh
python compose.py --layout "E Amara 20"
python compose.py --audition "E Amara 20" --side bottom --profile shaktipan --out output/lower --mp3
python compose.py --score skills/handpan-composer/assets/two-faces.json --out output/both --mp3
```

## Library

- [Scale catalog and sources](skills/handpan-composer/references/library.md) · 111 handpan entries, 105 Hang entries, 68 tongue drum entries. Some share notes. Supply pitches, cents or intervals for unlisted instruments.
- [Controls, timing and recordings](skills/handpan-composer/references/score.md) · 13 tone profiles and five room settings. The default `air` has a 42 ms pre-delay and a nominal 7.2 second decay.
- [Accessories and compatible gear](skills/handpan-composer/references/accessories.md) · mallets, magnetic effects, pickup blend, damping, tunable tongues, support and care.
- [Agent instructions](skills/handpan-composer/SKILL.md) · [Trio score](skills/handpan-composer/assets/three-metals.json) · [Scale comparison](skills/handpan-composer/assets/three-scales.json) · [Accessory score](skills/handpan-composer/assets/accessories.json).

The tonal models are synthetic interpretations. Maker names identify reference layouts. No manufacturer recordings or third-party sample banks are included. The catalog covers selected published and studio layouts. Builders can vary register, field order, materials and intonation.

## Related projects

[Omnichord Composer](https://github.com/Pedbip/omnichord-composer) and [Stylophone Composer](https://github.com/Pedbip/stylophone-composer) use similar local workflows. This project reuses the Omnichord tempo clock and adapts the launch and registration scripts. The session renderer aligns player stems on a shared clock.

To rebuild the guide, run `build_catalog.py` with the project interpreter. It reuses MP3s in `output/catalog`. Move that cache aside first after a synthesis or tuning change.
