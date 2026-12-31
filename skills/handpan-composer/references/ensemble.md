# Play together

Handpan Composer can conduct any subset of the nine libraries. Only the chosen players need to be installed. Each partner renders its own score with its installed engine. This preserves the instrument's voices, envelopes and performance controls. Read its local `SKILL.md` and model references before choosing a preset. Use a native score the installed version accepts. Some banks require additional local files.

- [Lanterns on the Water](../assets/lanterns.json) gives an OM-84 and Stylophone room to answer E Amara 20. Six bars, a tempo curve from 84 through 96 to 76 BPM and six seconds of release take 22.188 seconds.
- [Constellation](../assets/constellation.json) uses all nine libraries. Eight bars at 96 BPM plus 5.5 seconds of release take 25.5 seconds. Hear the upper fields first, then lower C3 under Cmaj7. Body percussion comes in with the Hang. The XY lead waits until bar five. The theremin answers before the last rolled Em. A pluck follows the metal and a sub follows the harp roots.

## Installation and discovery

Each link opens the matching repository's skill. To add a partner, use its repository marketplace in the same way as Handpan. For example `codex plugin marketplace add Pedbip/stylophone-composer` and `codex plugin add stylophone-composer@pedbip-stylophone`. In Claude Code chat, use `/plugin marketplace add Pedbip/stylophone-composer` and `/plugin install stylophone-composer@pedbip-stylophone`, then `/reload-plugins`. Use a shared Python interpreter with the dependencies of the selected engines. Chiptune needs Node.js 18 or newer on PATH.

| Native score key and installed guide | Plugin ID and marketplace | Write the part |
|---|---|---|
| [tracks](../SKILL.md) | `handpan-composer@pedbip-handpan` | Use one track per handpan, pantam, Hang or tongue drum. Decide where a player can reach. Spread chords across beats and let the bass ring. |
| [omnichord](https://github.com/Pedbip/omnichord-composer/blob/main/skills/omnichord-composer/SKILL.md) | `omnichord-composer@pedbip-omnichord` | Choose the panel from OM-27 through OM-108. Check chord buttons and memory. Write one object per bar, select rhythm, bass, keyboard and strumplate gestures where supported. A sweep is [beat, first contact, last contact, duration, velocity]. Use `preset` 0 in joint MIDI. |
| [stylophone](https://github.com/Pedbip/stylophone-composer/blob/main/skills/stylophone-composer/SKILL.md) | `stylophone-composer@pedbip-stylophone` | Leave gaps in the metal for a stylus phrase. Use `lead`, `classic` or `bass` according to the panel. Write [beat, pitch, duration, velocity] in each bar, add slides or vibrato and keep each stylus line monophonic. Put synths on their own tracks. |
| [liven-ambient](https://github.com/Pedbip/liven-ambient-composer/blob/main/skills/liven-ambient-composer/SKILL.md) | `liven-ambient-composer@pedbip-liven` | Choose Drone, Pad, Atmos or Noise in `layers`. A note is [step number starting at 1, pitch or chord, length in steps, velocity]. Allow `steps` × `step` quarters per pattern and count each `chain` entry. Use locks or modulation to move a held drone. |
| [kaossilator](https://github.com/Pedbip/kaossilator-composer/blob/main/skills/kaossilator-composer/SKILL.md) | `kaossilator-composer@pedbip-kaossilator` | Pick a KO-1 `program` from its panel. Set `key` and `scale`. Each event has `at` and `dur` in beats plus `x` and `y` or a path of `xy` points [offset, x, y]. Check what each axis controls for that program. Leave space for the gate arpeggiator or overdub. |
| [chiptune](https://github.com/Pedbip/chiptune-composer/blob/main/skills/chiptune-composer/SKILL.md) | `chiptune-composer@pedbip-chiptune` | Choose the library's chip, pulse, FM, noise or drum IDs. Set a numeric bar count and write `notes` as [absolute beat, duration, pitch, velocity]. Try `chip:glass-soft` high above a damped answer. Keep `speed` at 1. |
| [handmusic](https://github.com/Pedbip/handmusic-composer/blob/main/skills/handmusic-composer/SKILL.md) | `handmusic-composer@pedbip-handmusic` | For body percussion use `body_only` and bar hits [beat, sound, velocity]. Alternate `@peito` (chest), `@coxa` (thigh), `@palma` (clap), `@estalo` (snap) or `@passo` (step). Use only hand articulations for hands alone. Use tabletop synthesis on request. Check the performance CSV and [recording credits](https://github.com/Pedbip/handmusic-composer/blob/main/skills/handmusic-composer/references/recordings.md). |
| [seaboard](https://github.com/Pedbip/seaboard-composer/blob/main/skills/seaboard-composer/SKILL.md) | `seaboard-composer@pedbip-seaboard` | Choose a BLOCK, M, Tiny, RISE, Seaboard 2 or GRAND model. Use `notes` as [absolute beat, pitch, duration, velocity]. Draw individual press, glide and slide curves on longer notes. Reserve independent MPE channels in the host. |
| [theremin](https://github.com/Pedbip/theremin-composer/blob/main/skills/theremin-composer/SKILL.md) | `theremin-composer@pedbip-theremin` | Use `phrases` as [absolute beat, pitch, duration, level] or shape pitch and volume inside the phrase. Keep one line per performer. Try `veludo` for synthesis. Check source attribution before using recorded tones. |

Run these commands from the installed skill directory. From a repository checkout replace `python scripts/handpan.py` with `python compose.py` and prefix example files with `skills/handpan-composer/`.

```sh
python scripts/handpan.py --players
python scripts/handpan.py --score assets/lanterns.json --out output/lanterns --mp3 --stems
python scripts/handpan.py --score assets/constellation.json --out output/band --mp3 --stems
python scripts/handpan.py --score pan.json --omnichord-score harp.json --out output/pair --mp3
python scripts/handpan.py --score pan.json --seaboard-score keys.json --stylophone-score synth.json --out output/reply --mp3
```

The Omnichord-style `--companions` alias lists the same paths as `--players`. Use `--composer-dir name=/trusted/path` once per player to override discovery. Use any partner ID in `--ID-score FILE` and `--ID-dir PATH`, for example `--liven-ambient-dir /music/liven-ambient-composer`. Pass either a trusted checkout or its skill directory. Explicit paths take priority. Automatic lookup checks sibling skills, Codex, Claude and user skill folders, their supported marketplace caches, then the optional `~/.config/handpan-composer/players.json` file. This file maps player IDs to absolute paths, for example `{"kaossilator":"/music/kaossilator-composer"}`. Use forward slashes in Windows JSON paths. Keep machine paths out of public scores.

## Stylophone synth

Add `stylophone` to the joint score. Each synth track chooses one source or written bars. The voices are `cross` for a layered synth lead, `pad` for sustained harmony, `sub` for bass, `arp` for rhythmic figures, `pluck` for short answers, `saw` for a bright line and `blip` for small accents. Check each voice's native range and polyphony. A regular stylus line can share the same score.

```json
{
  "bpm": 100, "tail": 4,
  "tracks": [{"scale":"D Kurd","bars":[[[0,{"chord":"Dm","roll":0.2},0.45],[1.61,"A3",0.41]]]}],
  "stylophone": {"output":"studio","tracks":[
    {"voice":"cross","follow":"handpan","followGate":0.26,"gain":0.3}
  ]}
}
```

| Value of `follow` | What drives the synth |
|---|---|
| `handpan` | All pitched contacts from the Handpan, Hang and tongue tracks, including the nominal field of a harmonic. Body, Gu and attachment hits are skipped. |
| `chords`, `root`, `plate`, `bass` | The actual Omnichord chord voices, roots, plate contacts or bass events. Enable the matching source part. Native timing and gates apply. Cross uses the same generated contacts. |
| `liven-ambient`, `kaossilator`, `chiptune`, `seaboard`, `theremin` | Native MIDI note attacks from the selected player, grouped by start time. |
| `handmusic` | Percussion attacks mapped to a required fixed pitch, for example `{"voice":"sub","follow":"handmusic","triggerNote":"D3"}`. |

The Omnichord-style spelling `{"voice":"cross","followPart":"handmusic","triggerNote":38,"triggerGate":0.21}` also works. Use the player key as the part ID. In this spelling the default gate is 0.32 beats. Handpan hosts one score per library with multiple native tracks. Keep the Omnichord engine as host for its named `ensemble` instances, offsets and independent clocks.

For sources other than Omnichord, `followGate` defaults to 0.42 quarter beats and accepts 1/960 through 16. The next attack or session grid end shortens it. Simultaneous notes share the strongest velocity. Set `triggerNote` for a fixed pitch on drum and noise parts. Use `shift` for integer semitone transposition within ±48 and keep the resulting notes in C1–C7. Omnichord follows its own shift and range rules. A follow track copies discrete attacks. The source retains continuous bends, pressure, sweeps, noise and changes of pitch between attacks. For an independent counterline, selective doubling or any sound without MIDI notes, write separate Stylophone `bars`.

A partner can play with the synth alone. Omit Handpan `tracks` and define the length with a top-level bar grid. The following example needs HandMusic and Stylophone.

```json
{
  "bpm":100, "bars":[{}], "tail":4,
  "handmusic":{"body_only":true,"tracks":[{"name":"Body","bars":[[[0,"@peito"],[1,"@estalo"]]]}]},
  "stylophone":{"output":"studio","tracks":[{"voice":"cross","follow":"handmusic","triggerNote":"D3"}]}
}
```

## Shared clock and mix

- Write `bpm`, `meter`, `a4` and `tail` or total `seconds` once at the top. Use `4`, `3` or `"6/8"`. In 6/8 count three quarters. Choose the common range of the selected engines. Start the full ensemble at 96 BPM and A4 440 Hz. The session length is 1–600 seconds subject to each player's limits. Native release settings need to fit inside the total. Shorter player audio is padded with silence. Audible overruns require a longer session.
- For Handpan, Omnichord, Stylophone, Seaboard and Theremin use the [Handpan clock](score.md#clock) for tempo changes. The adapter converts this map to the native clock. Keep the session at a constant tempo with LIVEN, Chiptune, HandMusic or Kaossilator. Use A4 440 with Chiptune and Kaossilator. Omnichord needs an integer A4 from 434 to 446. Duplicate settings must agree.
- An Omnichord part fixes the bar count. Use `{"chord":"-"}` for a rest. The Stylophone score can also be nested there. Supply each player once. Keep the `.stylophone.tempo.json` sidecar beside its matching score for standalone Stylophone imports. Use the joint score to edit the entire arrangement.
- Use `mix` keys such as `handpanDb`, `liven-ambientDb` and `stylophoneDb` from −60 through +12 dB, default 0. Set `lufs` from −35 through −8, default −17. The master limits the gain to preserve peaks in the mix and player stems. The native Omnichord duet balance is applied first.

## Export and check

Use a fresh prefix. Save the stereo master, optional MP3, joint JSON, per-player scores, player WAVs, MIDI, tabs and any native event tables. Sum the player WAVs once. With `--stems` the dry metal tracks plus the shared reverb can replace the handpan bus. The Stylophone bus includes its synths. The joint MIDI uses a 960 PPQ conductor. The six additional engines use separate MIDI ports to preserve channel assignments and expression. Load the individual MIDI files in a host that merges ports. Use audio for the exact timing of humanization, contact, tuning and effects.

Run `python scripts/verify_players.py output/check-band` with all eight partners installed and a fresh directory. It renders each partner pairing with Stylophone Cross and the full nine-library score, checks the master peak and MIDI duration, and compares the sum of player WAVs against each master.
