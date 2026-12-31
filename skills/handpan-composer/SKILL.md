---
name: handpan-composer
description: Compose, edit and render original handpan, Hang, pantam and steel tongue drum music in Python, or explain how to play the instruments. Use for D Kurd, E Amara, E La Sirena and custom scales, upper and lower notes, Gu, harmonics, mallets, accessories, sustained reverb, native sample generation, recorded banks, tempo changes, scene sync, playable chord voicings and ensembles with Omnichord, Stylophone synths, LIVEN Ambient, Kaossilator, Chiptune, HandMusic, Seaboard and Theremin. Supports editable JSON, WAV, MP3, MIDI, tabs and stems.
---

# Handpan Composer 3.0

For playing questions identify the family, tuning and physical layout. Explain the gesture and its score equivalent. Check [layout sources](references/library.md) and [equipment](references/accessories.md) for model claims. Distinguish a real build, a software layout, native synthesis and recorded playback. For a new piece write new phrases. Preserve explicit choices and source files on edits.

## Choose the instrument

Run `--models` for supported controls, `--scales "E Amara"` for pitch sets and `--layout "E Amara 20"` for actual addresses. Choose a timbre independently from the pitch layout. Use `notes`, `intervals`, `cents` or `extra` for custom builds. Check transposition, A4 and the last resolving pitch. E La Siena resolves to E La Sirena.

| Request | Starting point |
|---|---|
| Handpan or pantam | D Kurd, `stainless` and `air` by default. Use `nitrided` for rhythmic detail, `ember` for long releases, `deep` for body, `bright` for upper modes or `muted` for a short ring. |
| Hang drum | `integral`, `first` or `low`. For a softer strike spreading in headphones, keep `bloom` and `spread` at 1, try `profile: freepats` and leave space between notes. To hear actual Hang recordings use the stereo FreePats bank when installed and the pitches match. |
| Steel tongue drum | Try `octave` with rubber mallets, `classic` for a bell tone, `overtone` for more partials, `mini` for shorter phrases. Try `profile: studio`. |
| Two faces or extended scale | Read [two faces and calibration](references/calibration.md). Use `top:0`, `bottom:C3` or simultaneous addresses. Define `bottomFields` for custom layouts. Low pitch alone cannot establish the side. Separate the Gu cavity from tuned bottom notes. |
| A particular character | Use `shellopan` for an extended handpan reference, `spacedrum` for the stereo set or `shaktipan` for an early-spectrum approximation. Use [the nine measured profiles](references/calibration.md) with the correct family. Shellopan lower fields are assigned by pitch. Their recording side is unknown. |

## Find playable chords

Read [chord notation](references/score.md#chord-fields) and [the layout index](references/chords.csv). For the selected tuning run `--chords "D Kurd"` or `--chords "E Amara 20" --chord "Cmaj7"`. Check `--side top` separately for a seated player. Give the actual notes, octaves, faces and field numbers, then demonstrate the attack order. Choose the lowest reachable bass and leave space to switch sides. Use `[0,{"chord":"Dm/A","roll":0.25},0.6,"soft"]` to stagger contacts. Play at most two notes together with one pair of hands. For missing pitches choose another inversion if only the bass is unavailable, otherwise name the omission, assign the pitch to a companion or choose another approved layout. Preserve intentional microtones by writing field indices.

## Write the performance

Read [score and timing](references/score.md). A hit is `[beat,field,velocity,stroke,gate]`. Use quarter-note beats and zero-based bars. Plan the bass, a short answer and rests around scene changes. For a single player alternate hands and keep simultaneous attacks to two. Check whether lower reaches need an extra gap. Put overdubs on separate tracks.

- Let `open` sustain. Use `thumb` for weight, `finger` for definition and `soft` for a rounded response. Use `mute` or a short gate for ghost notes. Space repeated taps at slightly uneven intervals for a roll. Vary velocity and leave room after accents.
- For upper partials use `octave` or `harmonic`, or `fifth` for the twelfth. Use `rim`, `slap`, `shell`, `gu` and `guing` to separate edge, hand, shell, air and lip attacks. See [Two Faces](assets/two-faces.json).
- For tongue drums try `felt`, `rubber` or `mallet`. Read [accessories](references/accessories.md) before combining `shaker`, `buzz`, `clap`, `chick`, `damper`, `pickup`, `plug` or `guHz`. Use [the attachment score](assets/accessories.json). Hardware compatibility depends on the specific instrument.
- Adjust `coupling` for sympathetic resonance, `brightness` and `sustain` for tone, `bottomGain` and `bottomBrightness` for the lower face. Use `dry` to inspect contact, `room` or `hall` for shorter ambience, `air` for a hanging tail and `cloud` for a longer wash. `bloom: 0` and `spread: 0` restore the earlier compact synth attack and image. Keep the release within the requested duration.

## Choose a workflow

- **Original samples.** Read [create samples](references/samples.md). Synthesize locally from oscillators, resonant modes and noise. Use `--make-bank open:D3` for one note, `kit` for percussion, `full` for all strokes on a layout, `tones` for all 13 timbres or edit [Ember](assets/ember-bank.json) for selected fields, velocities and alternating takes. Audition `example.json` with `--samples my=FOLDER`. Keep the recipe, manifest, WAVs and score together. Use a new directory.
- **Recorded samples.** Check [bank rules](references/score.md#recorded-and-generated-banks). Use an available local bank for requested recordings. Check the source, positions, strokes and tuning. No silent substitutions. Keep private recordings outside the repository.
- **Solo.** Start with [three instruments](assets/three-metals.json), [three scales](assets/three-scales.json) or [two faces](assets/two-faces.json). Keep each player's range, hand movement and decay plausible.

## Arrange with any Composer library

Read [Play together](references/ensemble.md). Run `--companions` or `--players` to discover installed skills. Open each selected player's own `SKILL.md` and score reference alongside its scripts before choosing models, controls, gestures or banks. Use native score objects to reach the installed instrument catalog. Keep the exact requested model. Report missing skills and dependencies by name. Only the requested partners are needed.

1. Decide the length, bass, harmony, lead, pulse and rests. Start with [Lanterns on the Water](assets/lanterns.json) for changing tempo or [Constellation](assets/constellation.json) for a full band. The nine-library recipe uses constant tempo and A4 440. Check actual note overlap with the ringing metal.
2. Write Handpan, Hang and tongue drum in `tracks`. Put chord buttons and strumplate in `omnichord`, stylus lines and synth voices in `stylophone`, drones and pads in `liven-ambient`, XY gestures in `kaossilator`, chip voices in `chiptune`, body percussion in `handmusic`, MPE gestures in `seaboard` and continuous lines in `theremin`. Keep native keys, event units and program IDs. A written part may use any supported native voice. Leave out unused players.
3. For a synth doubling any family, add a Stylophone synth track with `follow` as documented in the [synth routing table](references/ensemble.md#stylophone-synth). Use a fixed pitch for percussion. The Omnichord-style `followPart` and `triggerGate` options accept player IDs and gate lengths in beats. Write independent synth bars for counterpoint, long chords or custom bends. A follow track copies attacks. Keep the expressive source in the mix. Check bass collisions and lower quieter accompaniments with the player's `Db` control.
4. Check the joint WAV, player buses, time map, MIDI ports, exported scores and release. Preserve the joint score for edits. Use the original bank and attribution terms when working with recordings.

## Render and verify

Use Python 3.10+ with [requirements](scripts/requirements.txt). From the checkout run `python setup.py` once, substitute `python compose.py` for `python scripts/handpan.py` and prefix assets with `skills/handpan-composer/`. For an installed skill use its full path and install the selected players’ dependencies into the same Python environment. Chiptune also needs Node.js 18+. Choose a fresh output prefix.

```sh
python scripts/handpan.py --players
python scripts/handpan.py --chords "E Amara 20" --chord Cmaj7
python scripts/handpan.py --score assets/constellation.json --out output/band --mp3 --stems
python scripts/handpan.py --audition "E Amara 20" --side bottom --profile shellopan --out output/lower --mp3
python scripts/handpan.py --make-bank assets/ember-bank.json --out output/ember
python scripts/handpan.py --score assets/lanterns.json --out output/trio --mp3 --stems
python scripts/handpan.py --score scene.json --out output/scene --mp3 --stems
python scripts/handpan.py --tables --out output
python scripts/verify.py output/check
```

Check edit points, first and last attacks, duration, MIDI, peaks and release. Listen to the busiest passage and ending when possible. Deliver the listening file, WAV, editable score and requested tabs, MIDI, banks or stems. Explain assumptions and label synthetic approximations. MIDI carries trigger notes and timing with approximate sounds.
