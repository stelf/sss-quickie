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

## Export a seamless MP4 loop
The checked-in `sss-4.mp4` is an exported artifact, not a reproducible build output.
Its metadata shows a 60 fps H.264/AAC MP4 encoded by FFmpeg/libx264.

For a clean loop, open the deterministic render URL:

```sh
python3 -m http.server 3333
open 'http://localhost:3333/sss.html#render'
```

`#render` auto-starts playback, uses seeded visual randomness, and aligns the loop to
`76.8s`: exactly 40 Strudel cycles at `31.25 cpm` and exactly four `19.2s` bar-sway cycles.
Record at least `153.6s` from page load, then trim the second loop so delay/reverb tails are
already in steady state:

```sh
ffmpeg -i capture.mov \
  -filter_complex "[0:v]trim=start=76.8:duration=76.8,setpts=PTS-STARTPTS,fps=60,format=yuv420p[v];[0:a]atrim=start=76.8:duration=76.8,asetpts=PTS-STARTPTS[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart \
  sss-loop.mp4
```

The important part is the trim window: `76.8s` to `153.6s`. Starting at the second loop makes
the audio tail and the visual state match at the join.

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
