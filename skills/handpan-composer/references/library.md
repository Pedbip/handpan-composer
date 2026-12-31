# Scales and sound models

[scales.csv](../assets/scales.csv) stores 284 named entries with the first pitch and each field's distance in cents from that pitch. Some names share a set of pitches. Each field map can drive any of 13 synthetic tones. Cross-family combinations are virtual instruments. Names and layouts are separate from materials and are not proof that a specific commercial model exists.

| Family | Entries | Tone IDs | Default layout |
|---|---:|---|---|
| handpan | 111 | stainless, nitrided, ember, bright, deep, muted | d-kurd |
| hang | 105 | integral, first, low | integral |
| tongue | 68 | classic, octave, overtone, mini | octave-amara |

See [two-sided layouts and measured timbres](calibration.md) for separate top and bottom note addresses.

## Chord lookup

The [voicing index](chords.csv) gives 7,342 layout and symbol pairs. Read the pitches and matching positions left to right. This is one default voicing per match. See [chord fields](score.md#chord-fields) for inversions, partial layouts and custom builds. The microtonal `hang-sadjagrama` layout has no complete match among the 21 equal-tempered shapes. Use field numbers for its intervals.

## Locate the exact instrument

`--scales` lists all entries. Filter by name, family, source key or note. `--tables --out output` creates an expanded CSV with pitches, frequencies at 440 and 432 Hz, and tabs. Field 0 is the first entry, usually the Ding on a handpan. Indices describe score order rather than physical orientation. Layouts can contain lower notes after the top fields.

| Request | Field numbers starting at zero |
|---|---|
| D Kurd | D3 A3 Bb3 C4 D4 E4 F4 G4 A4 |
| E Amara | E3 B3 D4 E4 F#4 G4 A4 B4 D5 |
| E La Sirena, also accepted as E La Siena | E3 G3 B3 C#4 D4 E4 F#4 G4 B4 |
| E Amara 20 | Fields 0–8 as above. 9–12 are E5 F#5 G5 A5. Bottom fields 13–19 are C3 D3 F#3 G3 A3 C4 C5. |

For D Kurd try 9, 10, 11, 13, 17 or 18 notes. E Amara has 9, 10 and 20. E La Sirena has 9, 10, 12 and 15. Use the full ID from search for a variant. E La Sirena 15 also resolves to `elaia-la-sirena-15`, whose extra fields are interleaved. Names such as Celtic, Amara, Kurd, Aeolian and Annaziska overlap in usage. Verify the actual note list. For the modern PANArt tuning select `integral` with B3. The archive's `hang-gen2-1` has Bb3.

## Other tunings

Choose one layout method per track.

- `"scale":"D Kurd","root":"F#2"` shifts the first field and preserves intervals. `"extra":["B2","C#3"]` appends absolute pitches. `"transpose":-2` shifts the whole resulting instrument by two semitones.
- `"notes":["D3","A3","Bb3","C4","D4","F4","A4","F3"]` defines any ordered fields including duplicates, underside notes or another Ding. `"cents":[0,0,-14,0,0,0,0,0]` applies a fine adjustment per field.
- `"root":"D3","intervals":[0,700,850,1000,1200]` gives explicit cents, useful for historical and regional tunings. The output must lie within MIDI 0–127. Use indices for microtonal notes.
- `"root":"C3","mode":"dorian","count":12` generates an ascending studio layout. `--models` lists all 26 mode names including synonyms. They are general scales, not product claims.

To add a permanent entry, give it a unique lowercase ID and source key, store a root and space-separated offsets in cents, and run `scripts/verify.py`. For an unlisted model, consult the maker's current note chart or use the user's instrument map. If the source omits registers or shell positions, state what was inferred.

## References and interpretation

These are pitch and construction references. No third-party audio is bundled. Short versions may use a subset of an extended instrument. Octaves are inferred for letter-only maps, typically ascending from the first pitch in the chosen register. Some maps group added fields at the end. Name variants are kept for discovery. The `studio` entries are suggested playable layouts. The library is open-ended and cannot certify coverage of every maker or individual build.

- `meinl` — [Sensory handpans](https://meinlsonicenergy.com/en/instruments/filter/Handpans-f10004.html?hd=3298), [octave tongue drum](https://meinlsonicenergy.com/en/products/ostd2nb-m76715.html), [A minor](https://meinlsonicenergy.com/en/products/std1bk-m5419.html), [G minor](https://meinlsonicenergy.com/en/products/std4pg-m52895.html) and [pocket instruments](https://meinlsonicenergy.com/content/sonic-energy/service/downloads/catalog/Meinl%20Sonic%20Energy%20Catalog%202023.pdf). Select 432 explicitly where appropriate.
- `ayasa` — [E Amara 20](https://shop.ayasainstruments.com/product/e-amara-20-ember-steel-spotted), [second maker's note map](https://www.isthmusinstruments.com/buy-handpan/e-amara-20-note-handpan). The shorter presets use the first nine and ten top notes.
- `yishama` — [La Sirena](https://www.yishama.com/product/e-la-sirena-12/), [D Hijaz](https://www.yishama.com/product/d-hijaz-13/), [F Pygmy](https://www.yishama.com/product/f-pygmy-19/), [F2 Low Pygmy](https://www.yishama.com/f2-low-pygmy/). [Elaia](https://www.elaiahandpans.com/classic) also lists the short E La Sirena.
- `mag` — [MAG scales](https://maginstruments.com/10-handpan-scales-which-one-is-right-for-you/). `spirit` — [Spirit sound models](https://hibiscus-ruby-xdmj.squarespace.com/handpan-scales). `elaia` — [Classic](https://www.elaiahandpans.com/classic), [Extended](https://www.elaiahandpans.com/extended), [first generation](https://www.elaiahandpans.com/first-generation-nitrated). More names and key variations are indexed by [Saraz](https://www.sarazhandpans.com/handpan-scales/) and [Pures Music](https://www.puresmusic.com/pages/our-handpan-scales).
- `panart` — [current Hang](https://panart.ch/en/instruments/sound-sculpture-hang) and [historical context](https://panart.ch/en/history/from-the-hang-to-the-gubal). `archive` — [Michael Paschko's Hang history and reconstructed tables](https://www.hangblog.org/hang-sound-models/). Includes all 45 numbered 2002–05 families and selected alternatives. Gen2 numbers follow the archive order, with its tenth entry under `integral`. Quarter-flat pitches and several historical cents recipes are retained. The 2002 Lydian uses an inferred C4 for the anomalous C3. Gen2 variants and historical approximations are not a serial-number lookup.
- `guda` — [Plus](https://gudadrum.com/sound/) and [Mini](https://gudadrum.com/examples-sound-scales-guda-drum-mini-overton/). `idiopan` — [Domina](https://idiopan.com/products/idiopan-domina), [Domina Pro](https://idiopan.com/products/idiopan-domina-pro), [Dominus](https://idiopan.com/products/idiopan-dominus).
- `rav` — [RAV tunings](https://ravvast.com/blogs/news/rav-vast-scales-explained), [Moon](https://ravvast.com/collections/all), [Vast A–D](https://ravvast.com/collections/all?page=2), [Vast D–G](https://ravvast.com/collections/all?page=3), including [B Kurd](https://ravvast.com/products/rav-vast-b-kurd) and [B RUS](https://ravvast.com/en-asia/products/rav-vast-b-universal-scale).
- Model design draws on [Morrison and Rossing](https://acoustics.ippt.pan.pl/index.php/aa/article/view/709) and [Sound of the Hang](https://dael.euracoustics.org/confs/acoustics2008/data/articles/002762.pdf). Partial strengths, beating, attacks, body coupling, inharmonic tongue modes and decay are sound design choices. The engine does not claim measurement of a specific instrument.
