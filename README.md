# SSS 2026 — traced poster + techdub Strudel wobble

| file | what it is |
|------|------------|
| `sss.svg` | vector trace of the poster, with **named parts** (see below) |
| `sss.html` | embeds **Strudel** (plays the dub in-page), taps every note to wobble the SVG, and fires WebMIDI out |
| `sss.strudel.js` | the same patch for <https://strudel.cc>, sending WebMIDI to `IAC Driver Bus 1` |

The music is **Strudel** ([`@strudel/web`](https://strudel.cc)). Each event is tapped via
`.onTrigger` to (a) drive the optical wobble and (b) emit real WebMIDI on a chosen output.

## Named parts of the SVG
- `#poster` — everything, clipped to the rounded plate (`#poster-clip`)
- `#bg` — the blue background
- `#pattern` — the optical bar field
  - `#pattern-row-0 … 3` — the four rows
  - `.bar` / `#bar-{col}-{row}` — each green bar (`data-col`, `data-row`)
- `#title`
  - `#title-sss` — “SSS 2026”
  - `#title-info` — “June 12-14 // Sofia”

## Run it (in-page — no IAC needed)
```sh
python3 -m http.server 3333
```
Open <http://localhost:3333/sss.html> in **Chrome/Edge** and hit **▶ play**.
Toggle kick / bass / chord / fuss / strings live. Spacebar = manual stab.
(Append `#auto` to the URL to start immediately.)

## Run it (external Strudel via WebMIDI)
1. macOS: *Audio MIDI Setup → IAC Driver → “Device is online”.*
2. Serve + open `sss.html`, pick `IAC Driver Bus 1` as the input.
3. Paste `sss.strudel.js` into <https://strudel.cc> and play.

## Mapping (orbit-tagged Strudel voices)
- **kick** → the SSS title jumps to a new position
- **bass** → green-bar pump; *entering* reshuffles the lower bars
- **chord stab + melody** → per-column dub ripples (note % 16), multi-tap echoes
- **fuss** → light roving ripples (shuffled noise)
- **strings on** → the idle width-wave runs (off → bars hold still)
- strong hits bleed the bars green→pink and split the title into an RGB ghost

Dub runs ~125 BPM; chords walk an Eb-minor progression (Ebm7 Cbmaj7 Gbmaj7 Db7).
