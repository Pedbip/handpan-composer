# Two faces and acoustic references

## Playing both shells

Check `python scripts/handpan.py --layout "E Amara 20"` before writing. On a two-sided model, use a local index such as `top:0` or `bottom:0`, or a note such as `bottom:C3`. A bare number preserves the global field indexing from version 1. Both numbering systems start at 0. A bare pitch picks the first matching field. Wrong-face pitches are rejected.

```json
{"bpm":80,"reverb":"air","tracks":[
  {"instrument":"handpan","scale":"E Amara 20","tone":"ember","profile":"shaktipan",
   "bars":[[[0,"top:0",0.7],[1,"bottom:C3",0.59],[2,["bottom:3","top:3"],0.53],[3,"gu",0.4]],
           [[0,"bottom:1",0.56],[1.5,"shell",0.42],[2.5,"guing",0.4]]]}
]}
```

Use [Two Faces](../assets/two-faces.json) for a longer example. The top plays first, the underside enters at 6 seconds, the cavity, shell and lip at 12, and both faces together at 15. Use `--audition "E Amara 20" --side bottom --out output/low --mp3` or `--side top` to audition one set of tuned fields. MIDI markers and the position column in tabs identify the side. Use the JSON for exact playback. Standard MIDI cannot convey two simultaneous strikes on a duplicated pitch independently on a single channel.

- The [E Amara 20](https://www.isthmusinstruments.com/buy-handpan/e-amara-20-note-handpan) has 13 upper fields and 7 lower fields. Other mappings include [Elaia Extended](https://www.elaiahandpans.com/extended), [F Pygmy 19](https://www.yishama.com/product/f-pygmy-19/) and [Ashakiran](https://maginstruments.com/10-handpan-scales-which-one-is-right-for-you/). Field order is the score order. The D Kurd 13, 17 and 18 studio splits are suggested arrangements. Check the specific build.
- Set `bottomFields` to the global indices of the lower fields to override or define a layout. For example `"notes":["D3","A3","A3"],"bottomFields":[2]` permits the same pitch on both sides. Use `extra` to append pitches before assigning sides. An unlisted map defaults to all fields on top. Do not infer the side from the pitch. For sampled instruments specify the same `bottomFields` in `bank.json` and record each index separately.
- `gu` is the cavity bass, `shell` a short unpitched body strike, and `guing` the ringing lip. These synthesized gestures also accept the `bottom:` prefix. The lip model is inspired by [PANArt's tuned neck](https://panart.ch/en/history/from-the-hang-to-the-gubal). These effects can be used on instruments without lower pitched notes. They do not imply that a given acoustic build has a tuned lip. `guHz` sets the modeled bass. `bottomGain` 0–3 adjusts the lower mix, default 1. `bottomBrightness` 0.1–3 affects pitched lower synthesis, default 0.85. The two sides are simulated. The Gu sample in the Shellopan set is labeled separately. The side of capture is unknown for the tuned notes.

## Choose playback or synthesis

Set a track's `profile` for local synthesis informed by the measured references. The [profiles](../assets/profiles.json) contain only numeric features. Use `--profile` during an audition. Omit the field for the original tone controls. For direct recorded playback, use `bank` and `--samples` with the companion banks outside the skill. Use one method per track. No automatic substitutions occur for missing samples. For a recording with synthesized Gu, add a second track with matching layout and timing for the cavity effects.

| Instrument | Profile or bank | Reference material |
|---|---|---|
| Handpan | shellopan | 56 pitch files from C2 to G6 plus a separate Gu D2 in [Handpaner](https://github.com/Robhub/handpaner/tree/1b9df7cc108e1892ac077b576e620b08d74db804/static). [Matthieu of Shellopan](https://handpaner.com/about/) is credited for recordings. The repository has an [MIT license](https://github.com/Robhub/handpaner/blob/1b9df7cc108e1892ac077b576e620b08d74db804/LICENSE). Separate sample terms and the number of independent takes are unconfirmed. Keep the bank local. |
| Handpan | spacedrum | 14 stereo hits from [DIY e-HandPan](https://github.com/dfourer/eHandPan/tree/932b11cc041af45b36998c9688fa94b10bf1fe6b/AudioSamples/Samples%20Spacedrum) by Benoît Collin, Dominique Fourer and Eric Genotelle, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sound files are labeled A2 to A#3. Their fundamentals correspond to A3 through Bb4 in this engine. |
| Handpan | shaktipan | Profile only. Eight short analysis windows in a single [CC0 Shaktipan tuning test by GeorgeNaimeh](https://freesound.org/people/GeorgeNaimeh/sounds/493864/). High-quality MP3 preview. Overlap limits harmonic accuracy. Decay stays with the selected tone. |
| Hang | freepats | [FreePats D minor 2022-03-30](https://freepats.zenvoid.org/ChromaticPercussion/hang.html). Mar played the instrument, Gonzalo and Roberto recorded it. 51 CC0 FLAC takes over 9 sampled pitches. The release text mentions C4, which is missing from both the FLACs and SFZ regions. |
| Tongue drum | natural, studio, stereo, tank, hand | [Amalie 1.0.0](https://github.com/funtasiaaudio/Amalie-Tongue-Drum/releases/tag/v1.0.0). Respectively 9, 15, 11, 7 and 8 recorded zones. Sources are [tosha73](https://freesound.org/people/tosha73/sounds/497849/), [Oldome](https://freesound.org/people/Oldome/sounds/855774/), [hollandm](https://freesound.org/people/hollandm/packs/38732/) and [nemaavla](https://freesound.org/people/nemaavla/packs/19523/). Original recordings marked CC0. Excludes the ten creative variations. |

The bank folder contains an `example.json` per instrument, a matching `bank.json`, and one or more FLAC files per pitch. New banks retain both channels of stereo sources. Mono sources use the field pan. Existing mono banks need reimporting from their original stereo sources. Equal-velocity takes alternate in file order. No pitch shifting occurs. A4 in the metadata indicates a nominal note map. Natural deviations in the recorded pitches remain. The original mono banks remain in `../Calibracao/Bancos` for comparison.

```sh
python compose.py --score ../Calibracao/Handpan-real/Estereo/freepats/example.json --samples freepats=../Calibracao/Handpan-real/Estereo/freepats --out output/hang --mp3
python compose.py --score ../Calibracao/Handpan-real/Estereo/hand/example.json --samples hand=../Calibracao/Handpan-real/Estereo/hand --out output/fingers --mp3
python compose.py --score skills/handpan-composer/assets/two-faces.json --out output/two-faces --mp3
```

## Dry attack and space

Hang and handpan pitched voices default to `bloom` 1 and `spread` 1. The first control (0–1) softens contact, staggers modal attacks, and lets nearby fields resonate at their own tuning. The second (0–1.5) controls stereo width. Delayed, filtered contributions are added to one channel and subtracted from the other, preserving the mono sum. Dry disables room reverb only. Use zero for both controls to reproduce the previous compact synth. Slap, mute, rim, Gu, Guing, shell and tongue voices keep their own attacks. For stereo recordings only spread applies, with 1 keeping the original balance at center pan.

In this checkout the updated stereo banks live in `../Calibracao/Handpan-real/Estereo` and the handpan banks in `../Calibracao/Handpan-real/Campos`. The latter use `"match":"pitch"`. This assigns sample pitches to the selected layout and never shifts sound to fill a gap. It can play C3, D3, F#3, G3, A3, C4 and C5 as the lower fields of E Amara 20. No evidence links those individual takes to a specific physical side. With duplicate pitches on different sides this mode reuses the same sample. For physical comparisons use a strict bank with independent recordings at each index.

```sh
python compose.py --audition "E Amara 20" --side bottom --samples shellopan=../Calibracao/Handpan-real/Campos/shellopan --out output/lower --mp3
python compose.py --audition "D Kurd" --profile shellopan --out output/kurd --mp3
python compose.py --score ../Calibracao/Handpan-real/Estereo/freepats/example.json --samples freepats=../Calibracao/Handpan-real/Estereo/freepats --out output/stereo-hang --mp3
```

To measure the additional banks run `python scripts/pans.py SOURCE NEW_FOLDER` from the skill. Use the linked revisions. Put the Shellopan FLACs, the file static/gu/D2.flac renamed Gu-D2.flac and the project LICENSE in SOURCE/Shellopan. Put the 14 Spacedrum WAVs and their LICENSE in SOURCE/Spacedrum. The importer trims leading silence, applies edge fades, and saves FLACs and credits. Merge its two profile entries with the seven from calibrate.py for the full numeric library. FreePats and the two additional profiles measure the second and third partials in cents relative to the recorded fundamental. Playback bounds these offsets to ±25 cents and keeps the score fundamental.

## Measurement and limits

Trim leading silence to 3 ms before 4% of peak. Analyze 18–218 ms with a Hann window for second and third partial peaks relative to the fundamental, searching within 3.2% of each nominal frequency. Attack measures the ratio of energy above 2.5 kHz to full-band energy in the first 40 ms, expressed in dB. Decay measures time from the early RMS peak to a sustained 20 dB drop in 10 ms frames. It is separate from the stereo room effect.

The fitter uses per-note median values. Missing values are interpolated in semitones with endpoint clamping. Brightness and decay are constrained for playback. These measurements describe one recorded collection at a time. Applying Shaktipan values to an E Amara, for example, is an approximation across instruments.

The test holds back the last FreePats take per note and tongue drum positions 2, 7 and 12 when present in each sorted patch. The three handpan profiles have no held-out takes. The additional handpan banks are excluded from this benchmark. For Hang alone the profile attack brightness error was 6.40 dB versus 5.85 dB native. The table shows mean absolute errors against 19 held-out observations, with single-field synthetic hits at velocity 0.7 and no added room. These are feature errors, not a percentage of audible similarity. Some individual notes regress.

| Feature | Native | Profile |
|---|---:|---:|
| Second partial | 24.30 dB | 4.73 dB |
| Third partial | 18.41 dB | 9.43 dB |
| Attack brightness | 6.79 dB | 5.57 dB |
| Decay | 0.496 s | 0.190 s |

To reproduce, place the extracted FreePats SFZ+FLAC directory, `Amalie.zip` and `Shaktipan-493864-hq.mp3` in a local source directory. Run `python scripts/calibrate.py SOURCE NEW_FOLDER` and `python scripts/benchmark.py NEW_FOLDER` from the skill folder. The benchmark uses the installed numeric profiles. Confirm they match the new profiles before comparing. Keep personal or third-party recordings outside version control.

## Additional libraries

[Monster Logo Studios D Minor Celtic](https://monsterlogostudios.gumroad.com/l/uyohv) documents separate microphone positions above and below the same handpan. This measures perspective, not lower tuned fields. [Apex D Kurd](https://apexmusicproduction.gumroad.com/l/handpankurd) offers three intensities of pings and slaps. Neither commercial collection was purchased or included.
