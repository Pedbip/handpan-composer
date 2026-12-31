# Score and timing

```json
{
  "title": "Two drops",
  "bpm": 72,
  "reverb": {"preset":"air","mix":0.44,"seconds":7.2,"preMs":42},
  "tracks": [
    {"instrument":"handpan","tone":"ember","scale":"E Amara 20",
     "bars":[[[0,13,0.61,"thumb"],[1.25,1,0.49],[2,[3,5],0.54]],[[0,"E3",0.7],[1.5,4,0.34,"octave"]]]},
    {"instrument":"tongue","scale":"E La Sirena","gain":0.72,
     "bars":[[],[[0.5,1,0.52,"felt"],[2,"B3",0.43]]]}
  ]
}
```

## Clock

One to fifteen tracks. Each track has `bars` containing arrays of hits. Use `[]` to rest. Bar and field indexes start at zero. The score-wide `bars` array is optional and stores only tempo overrides. For example `"bars":[{},{"bpm":82,"endBpm":68}]`. Supply `tempoMap` entries as increasing `[bar,beat,bpm]` outside ramps. The clock uses 960 ticks per quarter and 24 slices per quarter in ramps. Meter `4`, `3` or `"6/8"`. Beats are quarters even in 6/8, where dotted pulses land at 0 and 1.5. BPM 20–300, default 76.

The default end is the longest bar sequence plus `tail` seconds, normally at least 3.8 seconds or the room decay. `seconds` fixes the total duration, including `fade` (default up to 0.42 s). The renderer rejects attacks after the end. Short totals truncate releases. For a constant tempo, BPM = 60 × bars × quarters per bar / (seconds − tail).

For sessions with any of the eight companion libraries, use [Play together](ensemble.md). Check which players support tempo changes and alternate tuning before writing the common clock. The renderer exports the mix, separate player WAVs and combined MIDI.

## Hit and field syntax

For side-specific addresses, lower controls, measured profiles or multi-take playback see [two faces and calibration](calibration.md).

`[beat,field,velocity,stroke,gate]` requires only the first two values. A field is an integer index, pitch string with octave, or list for simultaneous strikes. For repeated pitches, address the individual field by index. Velocity 0.001–1 defaults to 0.7. Gate in quarters damps a single strike, leaving the room tail. Repeat hits at small offsets for a roll. Limit simultaneous strikes to two per player for ordinary playing.

- `open` rings freely. `finger` is sharper, `thumb` has more body, `soft` rounds the attack. `mute` has a short decay. `harmonic` and `octave` bring out the octave. `fifth` emphasizes the third partial, an octave and a fifth above the base.
- `slap`, `rim` and `gu` trigger percussive body, rim and cavity models. Use field 0 as the reference. `felt` is gentle, `mallet` and `rubber` use the same rubber model. Use [attachments](accessories.md) as independent hits or layers.
- A track's `stroke` default is `open` or `rubber` for tongue drum. `gain` 0–3, `pan` −1 to 1, `sustain` 0.12–3, `brightness` 0.1–3, `coupling` 0–3, `send` 0–2. All default to 1 except centered pan. Seed is a nonnegative integer. `a4` is 380–490 Hz globally or per track, default 440. See [layout selection](library.md).

## Chord fields

Run `python scripts/handpan.py --chords "D Kurd"` for every matching symbol or append `--chord Dm/A` for an inversion. Filter with `--side top` or `--side bottom`. Open [the complete voicing index](chords.csv) for ready-to-play notes and local positions. Regenerate it with `--tables --out output`.

Use a letter A through G, an optional sharp or flat, then one of the following suffixes. Plain major has no suffix. The other choices are `5 m dim aug sus2 sus4 6 m6 7 maj7 m7 m7b5 dim7 mMaj7 7sus4 add9 madd9 9 maj9 m9`. Use `--models` for semitone formulas. A slash selects the lowest sounding chord member. Suffixes are case sensitive. For instance `Dm7` and `DmMaj7` have different sevenths.

```json
{"tracks":[{"scale":"E Amara 20","bars":[[
  [0,{"chord":"Cmaj7","roll":0.27},0.53,"soft"],
  [2,{"chord":"Em","side":"top","reverse":true,"roll":0.2},0.48]
]]}]}
```

The engine searches the chosen face or both by default. It uses one field per pitch class and ranks solutions by root bass, narrow span, then low register. Ninths may fold into the lower octave. A slash bass must be available below the other notes. Detuned fields are skipped. Missing notes raise an error. Spell exact voicings, doublings and microtones with field numbers. For Cmaj7 above, play bottom C3, top E3, bottom G3 and top B3. `roll` is the spacing in quarter beats, default 0.125. Zero creates a block attack. `reverse` reverses the playing order. All contacts must start within that bar. Velocity, stroke and optional gate apply to each field. Use individual events for unequal accents and unpitched strokes.

## Space and exports

`reverb` takes a preset string or object. The controls below shape a synthesized stereo impulse. Times are design targets, not measurements of a building.

| Preset | Return level | Decay in seconds | Pre-delay in ms |
|---|---:|---:|---:|
| dry | 0 | — | — |
| room | 0.20 | 1.55 | 14 |
| hall | 0.33 | 4.3 | 28 |
| air | 0.43 | 7.2 | 42 |
| cloud | 0.52 | 11 | 62 |

Override `mix` 0–1, `seconds` 0.2–25, `preMs` 0–300, `damping` 0–1 or `width` 0–1.5. Higher damping removes treble faster. Mix controls the return while the attack stays present. Use `--reverb dry` for comparison. Room decay and metal sustain are independent.

The renderer targets −17 LUFS subject to 0.83 sample peak. It writes 48 kHz stereo PCM24 WAV, a MIDI file, numbered tabs with times, and a copy of the score. Add `--mp3` or `--stems`. Sum all float WAV stems plus the shared reverb return exactly once. MIDI stores trigger pitches and approximate programs. It cannot reproduce partial emphasis, body hits, velocity timbre, reverb, alternate A4 or cents offsets.

## Recorded and generated banks

Read [Create samples from scratch](samples.md) for single strikes, all gestures, all 13 timbres, per-side selection, custom velocities and alternating takes.

Run `python scripts/handpan.py --make-bank assets/bank.json --out output/my-bank` for three dry velocity layers per field. Use an unused directory. Each recipe is a track without bars. To play it, add `"bank":"my"` to the matching track and pass `--samples my=output/my-bank`. Repeat the flag for other named banks.

For personal recordings, work on a separate copy. Keep `bank.json` with the ordered `hz` array. Replace the generated audio with your own dry WAV or FLAC files named `FIELD-STROKE-VELOCITY.wav`, for example `0-open-82.wav`. Remove unused synthetic layers from that copy if playback must be recording-only. Each stroke needs at least one matching layer, velocity 1–127. Use `0-open-rr01-82.flac` and `0-open-rr02-82.flac` for alternating takes. Nearest velocity is scaled, two-channel recordings retain their stereo image, and audio is resampled to 48 kHz. Keep consistent recording gain and trim leading silence. Strict banks reject layout or tuning mismatches. A library explicitly tagged `"match":"pitch"` uses the exact nominal frequency of each requested field across layouts. See [bank types and stereo controls](calibration.md#dry-attack-and-space). Bank playback replaces the synthesized strike including its material and articulation controls. Gain, pan, gate, pickup, attachments and room processing still apply. Keep recordings and local paths outside public examples.
