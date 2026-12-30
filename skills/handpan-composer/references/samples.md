# Create samples from scratch

The native engine generates the strike, vibrating modes, neighboring fields, short stereo reflections and decay locally. No microphone, online service, private files or prior bank is needed. The optional measured profiles contain numbers only. A generated WAV is a synthetic interpretation even when the recipe uses a measured profile.

Run in the skill directory. From a repository checkout substitute `python compose.py` and prefix the asset paths with `skills/handpan-composer/`. Use a new directory per bank.

```sh
python scripts/handpan.py --make-bank open:D3 --out output/ding
python scripts/handpan.py --make-bank assets/ember-bank.json --out output/ember
python scripts/handpan.py --score output/ember/example.json --samples my=output/ember --out output/hear-ember --mp3
python scripts/handpan.py --make-bank output/ember/recipe.json --out output/ember-repeat
```

| Selection | Result |
|---|---|
| `open:D3` or `felt:A3` | A single dry WAV at velocity 90. Without a recipe the named pitch is the only field. |
| `thumb:bottom:C3 --recipe assets/ember-bank.json` | Only the C3 on the underside, preserving the scale, velocities and take count. |
| `open`, `soft` or any stroke ID | Render the chosen stroke on the recipe selection. Default layout is D Kurd. |
| `kit` | Rim, slap, Gu, Guing, shell, shaker, buzz, clap and chick. |
| `full` | All 20 stroke types for one instrument. 13 field-based gestures per selected index plus 7 shared sounds once per velocity and take. Default D Kurd yields 372 files. |
| `tones` | A separate bank for each of the 13 base timbres at its native default layout and stroke. 342 WAVs at three velocities. |
| A JSON path | Use the exact recipe. The original [basic bank](../assets/bank.json) still works. |

## Design and reuse

Start with [Ember](../assets/ember-bank.json). Its four fields, three pitched strokes, three underside gestures, three velocities and two alternating takes yield 90 files. The recipe describes an instrument before the mixer. Edit `tone`, `scale` or `notes`, `bottomFields`, `profile`, `guHz`, `sustain`, `damper`, `brightness`, `coupling`, `bloom` and `spread` as needed. `fields` restricts export without renumbering. Supply global indices or qualified addresses. Use `strokes` for a list and `stroke` for a single default. Set distinct integer `velocities` from 1 to 127, `roundRobin` from 1 to 16 and an integer `seed` from 0 through 4294967295. Defaults are [40,82,120], one take and seed 29. Use the same seed and field indices to compare a single control.

- `recipe.json` can regenerate the selection. `bank.json` records the field map, nominal pitch, stroke, level, take, frame and channel counts, and peak. `example.json` auditions up to 16 field and stroke combinations.
- WAVs use 48 kHz floating point, with no added room or peak normalization per strike. Keep the numbered files together. The player chooses the nearest velocity and rotates equally weighted takes in order. A level near 88 is about 0.69 in a score.
- Reuse the playback track from the example and replace its bars. Keep the tuning, layout, field order and side assignments. For other players give each bank its own `bank` ID and repeat `--samples ID=PATH`. Attachments, gain, pan, pickup, lower gain and room are playback controls. A recipe with `profile` bakes the shaping into the audio. Remove `profile` on the bank track. Leave playback spread at 1 to retain the exported width.
- For a requested acoustic sound, see [recording banks](score.md#recorded-and-generated-banks) and [source limits](calibration.md). Missing articulations or pitches cause an error. Use a separate native track for extra gestures if desired. Keep third-party audio out of the skill.
