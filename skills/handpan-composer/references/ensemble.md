# Play together

[Lanterns on the Water](../assets/lanterns.json) starts with E Amara 20. The OM-84 enters in bar 2 and the stylus answers in bar 3. A synth pad follows the chord buttons. The score accelerates from 84 to 96 BPM and slows to 76. Six bars and a six-second release take about 22.188 seconds.

Install [Omnichord Composer](https://github.com/Pedbip/omnichord-composer) for chord harp or [Stylophone Composer](https://github.com/Pedbip/stylophone-composer) for stylus and synth. Only the requested companions are needed. The three skills share Python dependencies. The renderer looks for sibling skills, then Codex and Claude user installs. To select a specific trusted repository or skill directory, pass `--omnichord-dir PATH` and/or `--stylophone-dir PATH` on the command line. No MIDI device is opened.

```sh
python scripts/handpan.py --score assets/lanterns.json --out output/lanterns --mp3 --stems
python scripts/handpan.py --score pan.json --omnichord-score harp.json --out output/pair --mp3
python scripts/handpan.py --score pan.json --stylophone-score lead.json --out output/reply --mp3
```

## One score

Use an ordinary Handpan score with `tracks`. Add `omnichord` and/or `stylophone` as objects in that score or supply separate files as above. A combined Omnichord score may already nest its Stylophone part. Include each part only once. Use the companion guides for playable buttons, register, slides and synth voices. This example leaves space for the D minor sweep.

```json
{
  "bpm":88, "tail":5,
  "tracks":[{"scale":"D Kurd","bars":[[[0,0,0.67],[1.5,3,0.43],[3,1,0.5]]]}],
  "omnichord":{"model":"om84","mode":"manual",
    "bars":[{"chord":"Dm","sweeps":[[0.72,0,4,0.36,0.54]]}]}
}
```

- Write common `bpm`, `meter`, `a4`, `tempoMap` and `tail` or `seconds` once. Handpan defaults apply when omitted everywhere. Duplicate settings must agree. Use 20–300 BPM, meter 4, 3 or "6/8", total duration 1–600 seconds. With Omnichord use integer A4 from 434 to 446 Hz. For Stylophone alone use 400–480 Hz. Keep the same A4 on Handpan tracks.
- Use the top-level `bars` for per-bar `bpm` and `endBpm`, or write them in Omnichord bars. They are merged before rendering. In 6/8 use three quarter-note beats. Keep the exported `.stylophone.tempo.json` beside the matching `.stylophone.json` for reimport through `--stylophone-score`. The sidecar restores the actual tempo and duration from a temporary uniform grid.
- When present, Omnichord sets the bar count. Extend it with explicit rests (`{"chord":"-"}`). Use empty Handpan and Stylophone bars (`[]`) for solos. Place the response in the gaps between handpan strikes. Choose a chord that contains the ringing bass before adding strumplate contacts. Check actual pitches with `--layout`. The handpan plays the written fields. It does not automatically retune to chord changes.
- For a trio, the native Omnichord duet engine expands the Stylophone `follow` options `chords`, `root`, `plate` and `bass` on synth tracks. Without Omnichord, write Stylophone bars explicitly. For a synth alone remove the stylus track. Choose explicit tones for consistent sound through both companion paths.
- `mix` accepts `handpanDb`, `omnichordDb`, `stylophoneDb` (−60 through +12, default 0) and `lufs` (−35 through −8, default −17). In a trio the two partner stems already include the Omnichord duet balance. Keep Omnichord `preset` at 0 to include all parts in MIDI.

## Export and check

Use a fresh prefix. The master WAV, optional MP3, combined MIDI, joint score, per-player scores, tabs where supported and individual player WAVs are saved together. Sum the player WAVs once. With `--stems` the individual handpan tracks and its reverb are an alternative to the handpan bus. Keep those out of a mix that already uses that bus. Partner synth tracks are grouped with Stylophone audio. MIDI uses one 960 PPQ conductor and reserves channel 10 for drums. Reduce the part count if there are too few free channels. Verify the first simultaneous entrance, the tempo change, the last release and the sum of the stems.
