---
name: handpan-composer
description: Compose, edit, audition and render original handpan, Hang drum, pantam and steel tongue drum music with local Python. Use for scale and note layouts including D Kurd, E Amara and E La Sirena, custom tuning, playing techniques, accessories, sustained stereo reverb, sample banks and editable JSON, WAV, MP3, MIDI, tabs or stems.
---

# Handpan Composer

For playing or equipment questions, check the [scale sources](references/library.md) or [accessory guide](references/accessories.md). For audio, choose the layout and timbre separately. Describe the result as synthesis unless a recording bank was used.

## Pick a sound

- Default to handpan, `stainless`, D Kurd and `air`. For long suspended notes try `ember`, spaced soft touches and one quiet harmonic after the final bass. Keep room for the last release. For a quicker rhythmic response try `nitrided` and muted taps.
- For Hang use `integral` for the modern D layout. Try `first` with historical high tunings and `low` for lower voices. For tongue drum start with `octave` and rubber mallets. Choose `classic` for a simpler bell sound or `overtone` for a long, rich tail.
- Run `--scales "E Amara"` or `--scales hang`. Match the actual pitches, register, count, A4 and bottom notes. `E La Siena` resolves to E La Sirena. A named scale can have several layouts. If none matches, enter the supplied notes or intervals. See [the library](references/library.md) for sources and assumptions.
- For close matching of a particular instrument use the user's [local samples](references/score.md#recorded-and-generated-banks). For an equipment comparison, hold the phrase, tuning and intensity constant. For different scales, use shared field numbers where possible and resolve each ending in its own key.

## Write and render

Read [score and timing](references/score.md). Start from [three instruments](assets/three-metals.json), [three scales](assets/three-scales.json) or [attachments](assets/accessories.json). Write original phrases for a new cue. The seed changes strikes, not the composition. Save revisions separately.

Use Python 3.10+ with [requirements](scripts/requirements.txt). In the checkout, use `python setup.py` once and substitute `python compose.py` for `python scripts/handpan.py`. For an installed copy, use the skill's full script path and a compatible environment. A nearby `Handpan/handpan-composer/.venv-handpan` or `.venv-omnichord` with those packages works. Keep a fresh output prefix.

```sh
python scripts/handpan.py --models
python scripts/handpan.py --scales "D Kurd"
python scripts/handpan.py --accessories
python scripts/handpan.py --audition "E La Sirena" --instrument handpan --tone ember --out output/sirena --mp3
python scripts/handpan.py --score scene.json --out output/scene --mp3 --stems
python scripts/handpan.py --tables --out output
python scripts/verify.py output/check
```

Confirm the actual end time including the reverb, first and last notes, peak and MIDI timing. Listen to transitions and the tail when possible. Deliver the listening file, WAV and editable score, plus MIDI, tabs or stems as useful. Explain assumptions and flag custom software tunings. MIDI approximates the sound and omits continuous pitch offsets.
