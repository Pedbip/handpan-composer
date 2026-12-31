# Handpan Composer 3.0.0

**An AI agent skill for composing original handpan, Hang and steel tongue drum music.** Describe a scene to Codex, Claude Code or another agent. It can write an editable score, synthesize its own samples and play both sides of the instrument. The Python engine runs offline after setup and needs no external sound bank.

**[Hear the trio](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/lanterns.mp3)** · [Create samples](skills/handpan-composer/references/samples.md) · [Play with eight companions](skills/handpan-composer/references/ensemble.md) · [Install](#get-started-with-an-ai-agent) · [Skill](skills/handpan-composer/SKILL.md)

**[Download the offline listening guide](https://github.com/Pedbip/handpan-composer/raw/refs/heads/main/Handpan.html)** · [Three scales](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-scales.mp3) · [Three instruments](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/three-metals.mp3) · [Accessories](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/accessories.mp3)

The offline guide retains the original v1 previews. Save `Handpan.html` and open it in a browser. The English guide includes a playable MP3 for each of 284 named tunings and variants, with filters for instrument, notes and maker. Select a scale and then choose a chord to see the notes and positions. The menu changes the fingering display. Each preview plays the fields in order before returning to the first. The three-scale example changes from D Kurd to E Amara at 0:10 and E La Sirena at 0:20.

**[Hear all nine libraries](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/constellation.mp3)** · [Open the score](skills/handpan-composer/assets/constellation.json) · [Browse playable chords](skills/handpan-composer/references/chords.csv)

**Install** · [Codex marketplace](#codex-marketplace) · [Claude Code marketplace](#claude-code-marketplace) · [Skills CLI](#skills-cli) · [ZIP](#manual-zip) · [Git and Python](#git-and-python)

> Write a slow E Amara 20 cue. Roll a Cmaj7 from the underside to the top. Let the Hang answer from the left. Add a quiet Stylophone synth to the attacks, then leave the final note floating in the room.

## Get started with an AI agent

Choose one installation method per agent. This repository hosts the `pedbip-handpan` marketplace with one plugin, `handpan-composer`. Solo playing needs only Handpan Composer. Install the [companion skills](#nine-libraries-in-one-score) for the parts you want. Audio generation needs Python 3.10 or newer.

### Codex marketplace

```sh
codex plugin marketplace add Pedbip/handpan-composer
codex plugin add handpan-composer@pedbip-handpan
codex plugin list --marketplace pedbip-handpan
```

Check that the plugin is installed and enabled. Start a new session and ask `$handpan-composer` to write or explain a part. In clients with a marketplace browser, select **Pedbip Handpan** and install **Handpan Composer**.

### Claude Code marketplace

Run these in Claude Code chat, one at a time.

```text
/plugin marketplace add Pedbip/handpan-composer
/plugin install handpan-composer@pedbip-handpan
/reload-plugins
```

Use `/handpan-composer:handpan-composer` followed by your request.

### Skills CLI

With Node.js and npx, choose the command for your agent.

```sh
npx skills add Pedbip/handpan-composer --skill handpan-composer -a codex
npx skills add Pedbip/handpan-composer --skill handpan-composer -a claude-code
```

### Manual ZIP

[Download the repository](https://github.com/Pedbip/handpan-composer/archive/refs/heads/main.zip), extract it and copy `skills/handpan-composer` into `~/.codex/skills/` or `~/.claude/skills/`. Keep [SKILL.md](skills/handpan-composer/SKILL.md), agents, scripts, assets and references together.

### First render from an installed skill

Use a Python environment of your choice. From the installed skill folder, run these commands with a fresh output path outside the skill.

```sh
python -m pip install -r scripts/requirements.txt
python scripts/handpan.py --demo --out ../my-first-take --mp3
```

The remaining commands assume a Git checkout. In a standalone skill, replace `python compose.py` with `python scripts/handpan.py` and remove `skills/handpan-composer/` from asset paths.

### Git and Python

Use Python 3.10 or newer. From a checkout of this repository, run the following commands.

```sh
git clone https://github.com/Pedbip/handpan-composer.git
cd handpan-composer
python setup.py --test
python compose.py --demo --out output/three-metals --mp3 --stems
python compose.py --scales "D Kurd"
python compose.py --audition "E Amara 20" --tone ember --out output/amara --mp3
python compose.py --score skills/handpan-composer/assets/three-scales.json --out output/scales --mp3
```

The installer creates `.venv-handpan` and downloads Python dependencies. To register the skill for all projects in Codex run `python setup.py --agent codex --user`. For Claude Code use `--agent claude --user`. Omit `--user` to register just in the checkout. The installer leaves differing existing copies untouched. Open a new agent session and invoke `$handpan-composer`. Plugin manifests are included for both clients.

## Write your first score

Save as `rain.json`. Field 0 is the first note. The next two entries play a pair of fields and an octave harmonic. Roll Dm7 across the next bar.

```json
{
  "bpm": 74,
  "reverb": "air",
  "tracks": [{
    "instrument": "handpan",
    "scale": "D Kurd",
    "tone": "stainless",
    "bars": [
      [[0, 0, 0.8, "thumb"], [1.25, [1, 4], 0.48], [2.5, 4, 0.4, "octave"]],
      [[0, {"chord":"Dm7","roll":0.25}, 0.52], [2.5, "A3", 0.41, "soft"]]
    ]
  }]
}
```

```sh
python compose.py --score rain.json --out output/rain --mp3 --stems
```

Choose a fresh prefix for each revision. The renderer writes a stereo WAV, MIDI, timed tabs and an editable copy. Optional stems contain one dry track per player plus an isolated reverb return. MIDI represents the trigger pitches approximately. Listen to the WAV for the actual tuning and effects.

A hit is `[beat, field, velocity, stroke, gate]`. Only beat and field are required. Count bars, beats and fields from zero. Velocity runs from 0.001 to 1. Gate is a damping time in quarter beats. Use `[]` for a rest, `[1,[3,5],0.48]` for two fields together and small timing offsets for a roll. Alternate hands, allow time to change faces and put extra performers on separate tracks.

## How every chord works

A handpan chord is made by letting distinct tuned fields ring together. Strike two with separate hands or roll a larger shape while earlier notes decay. A letter gives the root, the suffix chooses the intervals and a slash fixes the bass. The table spells all 21 shapes on C. Move each interval by the same amount for another root. Numbers are semitones above the root.

| Symbol | Semitones | Chord tones | How to play or use it |
|---|---|---|---|
| C5 | 0 7 | C G | Strike root and fifth together. Leave the major or minor third to the melody. |
| C | 0 4 7 | C E G | Add the major third after the bass for an open resolution. |
| Cm | 0 3 7 | C Eb G | Let the minor third ring between the outer notes. |
| Cdim | 0 3 6 | C Eb Gb | A lowered fifth adds tension. Resolve Gb down to F. |
| Caug | 0 4 8 | C E G# | Two major thirds form a symmetrical triad. Lift G# to A in the next chord. |
| Csus2 | 0 2 7 | C D G | Replace the third with D. Keep C and G ringing as D moves to E. |
| Csus4 | 0 5 7 | C F G | Suspend F above the bass, then answer with E. |
| C6 | 0 4 7 9 | C E G A | Add A to a major triad for a gentle final color. |
| Cm6 | 0 3 7 9 | C Eb G A | The natural sixth brightens a minor triad. Accent it lightly. |
| C7 | 0 4 7 10 | C E G Bb | Let E rise to F and Bb fall to A over the next F chord. |
| Cmaj7 | 0 4 7 11 | C E G B | Play B last and keep it away from the low C for a soft dissonance. |
| Cm7 | 0 3 7 10 | C Eb G Bb | Roll the minor triad and let Bb extend the phrase. |
| Cm7b5 | 0 3 6 10 | C Eb Gb Bb | Add a minor seventh to a diminished triad. Try it before F7. |
| Cdim7 | 0 3 6 9 | C Eb Gb Bbb | Stack minor thirds. Bbb sounds like A in equal temperament. Try a short roll. |
| CmMaj7 | 0 3 7 11 | C Eb G B | Let B approach the next C while Eb sustains. |
| C7sus4 | 0 5 7 10 | C F G Bb | Sustain Bb as the suspended F moves to E for C7. |
| Cadd9 | 0 4 7 14 | C E G D | Add D above a major triad without a seventh. |
| Cmadd9 | 0 3 7 14 | C Eb G D | Let a high D answer the minor third. |
| C9 | 0 4 7 10 14 | C E G Bb D | Extend C7 with D. Spread the last two contacts across the beat. |
| Cmaj9 | 0 4 7 11 14 | C E G B D | Extend Cmaj7 and play B and D as a quiet final pair. |
| Cm9 | 0 3 7 10 14 | C Eb G Bb D | Extend Cm7 with D. Let the upper pair ring over the low root. |

### Find the actual fields

```sh
python compose.py --chords "D Kurd"
python compose.py --chords "D Kurd" --chord "Dm/A" --side top
python compose.py --chords "E Amara 20" --chord Cmaj7
python compose.py --tables --out output/maps
```

The [complete index](skills/handpan-composer/references/chords.csv) contains 7,342 layout and symbol pairs. The engine searches 12 roots × 21 shapes. It chooses one field per pitch class, preferring root bass, then a narrow span and finally a lower register. Ninths can fall into the lower octave. A slash bass must be a chord member below the others. Missing pitches produce an error. The microtonal `hang-sadjagrama` layout has no complete equal-tempered match. Use field indices for its original intervals.

| Layout | Chord | Notes in attack order | Where to strike |
|---|---|---|---|
| D Kurd | Dm | D4 F4 A4 | Top 4, 6, 8 |
| D Kurd | Dm/A | A3 D4 F4 | Top 1, 4, 6 |
| D Kurd | Dm7 | D3 A3 C4 F4 | Top 0, 1, 3, 6 |
| E Amara | Em | E4 G4 B4 | Top 3, 5, 7 |
| E Amara 20 | Cmaj7 | C3 E3 G3 B3 | Bottom 0, top 0, bottom 3, top 1 |
| Integral Hang | Dm | D4 F4 A4 | Top 4, 6, 7 |
| Octave Amara tongue drum | Dm | D4 F4 A4 | Top 3, 5, 7 |

Use `[0,{"chord":"Dm7","side":"top","roll":0.25,"reverse":true},0.55,"soft"]` to play downwards. The default spacing is 0.125 quarter beats. Zero triggers every field together. Leave enough room in the bar for all attacks. Write individual hits for a specific register, different velocities or an intentionally incomplete chord. A second instrument can supply an unavailable note. See [chord fields](skills/handpan-composer/references/score.md#chord-fields).

## Choose a sound

Start with the physical layout, then choose a tone. Use `python compose.py --models` to see all tone IDs, chord formulas, profiles and modes.

| Family | Tone | How to use it |
|---|---|---|
| Handpan | `stainless` | Balanced attack and long ring for an open melody. |
| Handpan | `nitrided` | Shorter decay and clear finger contact for busy rhythms. |
| Handpan | `ember` | Soft upper partials and long sustain for wide gaps. |
| Handpan | `deep` | Strong body resonance for low answers and bass ostinatos. |
| Handpan | `bright` | Prominent upper modes that bring harmonics forward. |
| Handpan | `muted` | Short ring for repeated patterns and close harmonies. |
| Hang | `integral` | Rounded body with a strong octave for quiet calls and replies. |
| Hang | `first` | More audible twelfth and edge for separated accents. |
| Hang | `low` | Strong body and softer highs for a low register. |
| Tongue drum | `octave` | Long paired octave sound. Give mallet strokes room. |
| Tongue drum | `classic` | Clear bell-like fundamental for a simple line. |
| Tongue drum | `overtone` | Long, richer partials for sparse chords. |
| Tongue drum | `mini` | Shorter, brighter strikes for quick answers. |

The nine measured profiles store acoustic parameters. Choose `shellopan`, `spacedrum` or `shaktipan` for handpan, `freepats` for Hang, or `natural`, `studio`, `stereo`, `tank` or `hand` for tongue drum. Synthesis remains an approximation. For recorded playback use a matching local WAV or FLAC bank with known rights. Verify tuning, positions and included strokes. The side of capture of the pitched Shellopan references is unknown. See [measurements and sources](skills/handpan-composer/references/calibration.md) and [bank matching](skills/handpan-composer/references/score.md#recorded-and-generated-banks).

## Touch, resonance and accessories

| Stroke or control | What changes |
|---|---|
| `open`, `soft`, `finger`, `thumb` | Let the note ring, round the attack, bring out contact or add weight respectively. |
| `mute` and gate | Shorten the metal for ghost notes. A gate damps a single strike while the room continues. |
| `harmonic`, `octave`, `fifth` | The first two emphasize the octave. The last brings out the third partial, an octave plus a fifth. |
| `slap`, `rim`, `shell` | Separate the hand accent, edge click and underside body tap. |
| `gu`, `guing`, `guHz` | Strike the cavity bass or the ringing lip. Set the cavity from 32 to 320 Hz. A Gu is distinct from a tuned bottom field. |
| `mallet`, `rubber`, `felt` | The first two use the same rubber model. Felt softens the tongue attack. Check the maker's guidance before using mallets. |
| `shaker`, `buzz`, `clap`, `chick` | Add grains, a snare rattle, a clustered clap or a sharp click. Use a single strike or layer `"accessories":{"shaker":0.2,"buzz":0.1}` across the track. |
| `damper`, `coupling`, `plug`, `pickup` | Dampen ringing, adjust sympathetic resonance, reduce the tongue drum cavity or blend in a filtered contact pickup. |
| `sustain`, `brightness`, `bottomGain`, `bottomBrightness` | Adjust metal decay and upper partials, then balance the lower face separately. |
| `bloom`, `spread` | On pitched handpan and Hang synthesis, start both at 1. Staggered partials soften the hit and stereo reflections widen it. Set both to 0 for a compact direct strike. |
| `gain`, `pan`, `send`, `seed` | Balance each track, place it in stereo, control its reverb feed and repeat small performance variations with a fixed score seed. |

Run `python compose.py --accessories` for the available controls. See [equipment and compatibility](skills/handpan-composer/references/accessories.md) for mounts, magnets, stands, microphones, pickups, tuning aids and care.

### Let a note hang in the air

Use `"reverb":{"preset":"air","mix":0.43,"seconds":7.2,"preMs":42}`. The first reflections arrive after the contact. `damping` removes treble from the tail and `width` sets the stereo image. Adjust metal sustain separately. Leave silence after the last strike so the release can finish.

| Preset | Return | Decay | Pre-delay | Use |
|---|---:|---:|---:|---|
| `dry` | 0 | — | — | Check direct contact and tuning |
| `room` | 0.20 | 1.55 s | 14 ms | Keep quick rolls clear |
| `hall` | 0.33 | 4.3 s | 28 ms | Connect short answers |
| `air` | 0.43 | 7.2 s | 42 ms | Float above long rests |
| `cloud` | 0.52 | 11 s | 62 ms | Build a slow wash from sparse attacks |

## Make your own samples

Generate one original D3, a custom E Amara bank, a percussion kit, a complete set of strokes for a layout or the entire set of 13 base tones. Each bank includes dry WAVs, a reusable recipe, a manifest and an audition score. The [Ember example](skills/handpan-composer/assets/ember-bank.json) produces 90 samples across two faces with three intensities and alternating takes.

```sh
python compose.py --make-bank open:D3 --out output/ding
python compose.py --make-bank skills/handpan-composer/assets/ember-bank.json --out output/ember
python compose.py --score output/ember/example.json --samples my=output/ember --out output/listen --mp3
```

See [sample selection and sound design](skills/handpan-composer/references/samples.md) for `kit`, `full`, `tones` and custom recipes.

## Nine libraries in one score

**[Listen to Constellation](https://raw.githubusercontent.com/Pedbip/handpan-composer/main/previews/constellation.mp3)** · [Follow the notes](skills/handpan-composer/assets/constellation.json). At 0:02.5, lower C3 and G3 alternate with upper E3 and B3. The Kaossilator enters after 10 seconds. A theremin line floats over the last progression.

The [ensemble guide](skills/handpan-composer/references/ensemble.md) lists all marketplace IDs, native score formats, model guides, timing rules and synth routes. Each part runs through its installed engine. Select native models and presets inside that part. Keep additional banks local. Run `--companions` or `--players` to see which engines resolve. A missing player appears as `null`.

| Library | Role in a score | Stylophone synth source |
|---|---|---|
| Handpan Composer | Handpan, Hang or tongue drum in `tracks` | `handpan` |
| [Omnichord](https://github.com/Pedbip/omnichord-composer) | Chord buttons, bass, rhythm and strumplate | `chords`, `root`, `bass` or `plate` |
| [Stylophone](https://github.com/Pedbip/stylophone-composer) | Stylus melodies, slides, vibrato and layered synths | Write synth bars alongside a stylus line |
| [LIVEN Ambient Ø](https://github.com/Pedbip/liven-ambient-composer) | Drone, Pad, Atmos and Noise layers | `liven-ambient` |
| [Kaossilator](https://github.com/Pedbip/kaossilator-composer) | KO-1 XY gestures, loops and gate patterns | `kaossilator` |
| [Chiptune](https://github.com/Pedbip/chiptune-composer) | Pulse, FM, glass and noise patterns | `chiptune` |
| [HandMusic](https://github.com/Pedbip/handmusic-composer) | Body percussion and hand rhythms | `handmusic` with `triggerNote` |
| [Seaboard](https://github.com/Pedbip/seaboard-composer) | Independent finger gestures and MPE | `seaboard` |
| [Theremin](https://github.com/Pedbip/theremin-composer) | Continuous pitch and volume phrases | `theremin` |

To double the metal, add `"stylophone":{"output":"studio","tracks":[{"voice":"cross","follow":"handpan","gain":0.3}]}` at the top level of the first score. Choose `cross`, `pad`, `sub`, `arp`, `pluck`, `saw` or `blip`. Follow copies note attacks. Use written bars for counterpoint, noise without MIDI notes and independent expression. For a partner plus synth without metal, define the bar grid and omit the Handpan tracks. See the [two working duets](skills/handpan-composer/references/ensemble.md#stylophone-synth).

```sh
python compose.py --players
python compose.py --score skills/handpan-composer/assets/constellation.json --out output/band --mp3 --stems
python compose.py --score rain.json --stylophone-score synth.json --out output/pair --mp3
```

Install all eight companions and Node.js 18+ for Constellation. The body percussion uses [HandMusic's recorded hits and credits](https://github.com/Pedbip/handmusic-composer/blob/main/skills/handmusic-composer/references/recordings.md). The metal parts use local synthesis.

### Timing, mix and export

- Write 1–15 metal tracks. Solo tempo is 20–300 BPM. Use meter `4`, `3` or `"6/8"`. In 6/8 count three quarter beats and place the dotted pulses at 0 and 1.5. Use `tempoMap` for changes or `bpm` and `endBpm` in the timing bars for ramps. Set `tail` for release time, `seconds` for a fixed total and `fade` for the ending.
- Handpan, Omnichord, Stylophone, Theremin and Seaboard can share a changing tempo. LIVEN, Kaossilator, HandMusic and Chiptune need a steady clock in joint scores. For all nine use A4 440 Hz and consistent meter and duration. Adjust the level in `mix` with keys such as `"stylophoneDb":-6`. The default loudness target is −17 LUFS subject to peak limits.
- Joint sessions write a 48 kHz PCM24 master, individual player WAVs and native parts. Use the handpan bus once or replace it with its dry stems and shared reverb. For hosts that merge MIDI ports, import the separate files.
- Run `python setup.py --test` for core checks. With all partners installed, run `python skills/handpan-composer/scripts/verify_players.py output/check-band` in the configured Python environment for eight synth pairings and the full arrangement.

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

Use `top:0` for the first upper field, `bottom:C3` for a tuned lower note and `[0,["bottom:3","top:3"],0.53]` for both faces. Bare integers address the complete list. A pitch alone can occur on either face. E Amara 20 has 13 top fields and seven lower notes, C3 D3 F#3 G3 A3 C4 C5.

Set `bottomFields` to the global indices on the underside. Use `notes` for an ordered list of pitches, `cents` for per-field offsets or `root` and `intervals` for a tuning in cents. Use `extra` to append fields, `transpose` for semitones or `root`, `mode` and `count` to generate an ascending layout. There are 26 mode names including aliases. Set `a4` from 380 to 490 Hz for a solo score. Confirm the field order and physical reach with the player.

## Library

- [Scale catalog and sources](skills/handpan-composer/references/library.md) · 111 handpan entries, 105 Hang entries, 68 tongue drum entries. Some share notes. Supply pitches, cents or intervals for unlisted instruments.
- [Controls, timing and recordings](skills/handpan-composer/references/score.md) · 13 tone profiles and five room settings. The default `air` has a 42 ms pre-delay and a nominal 7.2 second decay.
- [Accessories and compatible gear](skills/handpan-composer/references/accessories.md) · mallets, magnetic effects, pickup blend, damping, tunable tongues, support and care.
- [Agent instructions](skills/handpan-composer/SKILL.md) · [Trio score](skills/handpan-composer/assets/three-metals.json) · [Scale comparison](skills/handpan-composer/assets/three-scales.json) · [Accessory score](skills/handpan-composer/assets/accessories.json).

The tonal models are synthetic interpretations. Maker names identify reference layouts. No manufacturer recordings or third-party sample banks are included. The catalog covers selected published and studio layouts. Builders can vary register, field order, materials and intonation.

## Related projects

[Omnichord Composer](https://github.com/Pedbip/omnichord-composer) and [Stylophone Composer](https://github.com/Pedbip/stylophone-composer) use similar local workflows. This project reuses the Omnichord tempo clock and adapts the launch and registration scripts. The session renderer aligns player stems on a shared clock.

To rebuild the guide, run `build_catalog.py` with the project interpreter. It reuses MP3s in `output/catalog`. Move that cache aside first after a synthesis or tuning change.
