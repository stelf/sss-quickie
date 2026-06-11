#!/usr/bin/env python3
import os, shutil
"""Build the SSS 2026 assets:
  - sss.svg          traced vector of the poster, with NAMED parts
  - sss.html         WebMIDI receiver + dub-echo wobble engine (inlines the SVG)
  - sss.strudel.js   the techdub Strudel patch that SENDS WebMIDI
  - README.md        wiring + part names
"""

# ----------------------------------------------------------------------------
# layout / palette  (single source of truth, mirrored by the wobble engine)
# ----------------------------------------------------------------------------
W, H      = 1024, 1280
MARGIN    = 4
RX        = 46
TITLE_SAFE_LEFT  = 72
TITLE_SAFE_RIGHT = 952
TITLE_CITY_GAP   = 28
BLUE      = "#4b4ef8"   # background
PINK      = "#f6a290"   # type
GREEN     = "#57e3a4"   # pattern bars

NUMCOLS   = 16
PITCH     = W / NUMCOLS           # 64
BAR_W     = 42
BAR_X0    = (PITCH - BAR_W) / 2   # left inset inside a column

PAT_TOP   = 560
PAT_BOT   = 1240
ROWS      = 4
ROW_GAP   = 8
ROW_H     = (PAT_BOT - PAT_TOP - (ROWS - 1) * ROW_GAP) / ROWS


def cell_on(col, row):
    """row 0 = solid bars; lower rows = checkerboard."""
    if row == 0:
        return True
    return (col + row) % 2 == 0


def build_svg(standalone=True):
    decl = '<?xml version="1.0" encoding="UTF-8"?>\n' if standalone else ''
    ns   = ' xmlns="http://www.w3.org/2000/svg"' if standalone else ''

    bars = []
    for row in range(ROWS):
        y = PAT_TOP + row * (ROW_H + ROW_GAP)
        on_cols = [c for c in range(NUMCOLS) if cell_on(c, row)]
        end_col = on_cols[-1] if on_cols else -1     # rightmost bar of the row = "end bar"
        bars.append(f'    <g id="pattern-row-{row}" class="prow" data-row="{row}">')
        for col in on_cols:
            x = col * PITCH + BAR_X0
            delay = col * 0.6   # per-column phase -> each row winds like a slow travelling wave
            cls = "barwrap endbar" if col == end_col else "barwrap"
            bars.append(
                f'      <g class="{cls}" style="animation-delay:-{delay:.3f}s">'
                f'<rect class="bar" id="bar-{col}-{row}" '
                f'data-col="{col}" data-row="{row}" '
                f'x="{x:.1f}" y="{y:.1f}" width="{BAR_W}" height="{ROW_H:.1f}" '
                f'fill="{GREEN}"/></g>'
            )
        bars.append('    </g>')
    bars_str = "\n".join(bars)

    # resonator wordmark, scaled to ~15% of poster width, pinned bottom-right.
    # lives outside every animated group => the one element that never moves.
    rw = round(0.15 * W)                 # ~15% width
    rh = round(rw * 200 / 1058)          # keep the wordmark's aspect ratio
    rx = W - MARGIN - 26 - rw
    ry = H - MARGIN - 26 - rh
    reson_mark = RESONATOR.replace(
        '<svg class="resonator" viewBox="115 122 1058 200" xmlns="http://www.w3.org/2000/svg">',
        f'<svg id="reson-mark" x="{rx}" y="{ry}" width="{rw}" height="{rh}" viewBox="115 122 1058 200">'
        '<style>#reson-mark path[data-color="1"]{fill:#ffffff}'
        '#reson-mark path[data-color="2"]{fill:#e9ebff}</style>'
    )

    return f'''{decl}<svg id="poster-svg" viewBox="0 0 {W} {H}"{ns}>
  <defs>
    <clipPath id="poster-clip">
      <rect x="{MARGIN}" y="{MARGIN}" width="{W-2*MARGIN}" height="{H-2*MARGIN}" rx="{RX}" ry="{RX}"/>
    </clipPath>
  </defs>

  <!-- ===== poster ===== -->
  <g id="poster" clip-path="url(#poster-clip)">

    <!-- background plate -->
    <rect id="bg" x="0" y="0" width="{W}" height="{H}" fill="{BLUE}"/>

    <!-- ===== optical bar pattern (the part that wobbles) ===== -->
    <g id="pattern">
{bars_str}
    </g>

    <!-- ===== headline type ===== -->
    <g id="title" font-family="'Helvetica Neue', Helvetica, Arial, sans-serif" fill="{PINK}">
      <text id="title-sss"  x="{TITLE_SAFE_LEFT}" y="292" font-size="188" font-weight="800"
            letter-spacing="-5">SSS 2026</text>
      <text id="title-info" x="{TITLE_SAFE_LEFT}" y="420" font-size="104" font-weight="700"
            letter-spacing="-2">June 12-14 // </text>
      <g id="city-wrap"><text id="title-city" x="723" y="420" font-size="104" font-weight="700"
            letter-spacing="-2">Sofia</text></g>
    </g>

  </g>

  <!-- resonator wordmark — fixed bottom-right, never animates (the one stable element) -->
  {reson_mark}
</svg>'''


# ----------------------------------------------------------------------------
# HTML  (receiver + wobble engine)  — normal string, JS uses ${} freely
# ----------------------------------------------------------------------------
HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SSS 2026 — techdub wobble</title>
<script src="https://unpkg.com/@strudel/web@1.0.3"></script>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; background: #0a0a12; color: #e8e8f0;
    font-family: 'Helvetica Neue', Arial, sans-serif; }
  body { display: grid; grid-template-columns: 1fr 320px; min-height: 100vh; }

  #stage { display: grid; place-items: center; padding: 24px; overflow: hidden; }
  #poster-svg { width: min(70vh, 100%); height: auto;
    filter: drop-shadow(0 30px 80px rgba(75,78,248,.35)); }

  .bar  { transform-box: fill-box; transform-origin: center bottom; will-change: transform; }
  #pattern { transform-box: fill-box; transform-origin: center bottom; }
  #title-sss  { transform-box: fill-box; transform-origin: left center; will-change: transform, filter; }
  #title-info { transform-box: fill-box; transform-origin: center; }
  .ghost { transform-box: fill-box; transform-origin: left center; fill: #f6a290;
    opacity: 0; pointer-events: none; will-change: transform, opacity; }

  /* "Sofia" twists ONLY when the music hits it — no idle motion before playback.
     each bass hit fires a damped twist-wobble (CSS one-shot, no JS frame calc). */
  #title-city { transform-box: fill-box; transform-origin: 0% 78%; will-change: transform; }
  #city-wrap  { transform-box: fill-box; transform-origin: 0% 78%; }
  #city-wrap.kick { animation: sofiaBump .7s ease-out; }
  @keyframes sofiaBump {
    0%   { transform: rotate(0) scale(1); }
    14%  { transform: rotate(-11deg) scale(1.06); }
    36%  { transform: rotate(7deg)  scale(1.02); }
    58%  { transform: rotate(-4deg); }
    80%  { transform: rotate(2deg); }
    100% { transform: rotate(0) scale(1); }
  }

  /* idle green-bar sway: pure CSS, per-bar phase via animation-delay.
     runs ONLY while strings are audibly playing (#pattern.sway), never idle.
     end bars are excluded — they belong to the chord dip below. */
  .barwrap { transform-box: fill-box; }
  /* strings pad -> bars wind slowly left & right; odd rows wind the OPPOSITE way (weave) */
  #pattern.sway .barwrap:not(.endbar) { animation: barWind 19.2s ease-in-out infinite; }
  #pattern.sway .prow[data-row="1"] .barwrap:not(.endbar),
  #pattern.sway .prow[data-row="3"] .barwrap:not(.endbar) { animation-direction: reverse; }
  @keyframes barWind { 0%,100% { transform: translateX(-9px); } 50% { transform: translateX(9px); } }

  /* chord strike → whole-poster hue blink (colour only) + END bars dip down and back up.
     both are CSS one-shots; no other bar geometry moves. */
  #poster.flash { animation: chordHue .55s ease-out; }
  @keyframes chordHue { 0% { filter: hue-rotate(160deg); } 100% { filter: hue-rotate(0deg); } }
  .endbar.dip { animation: barDip .5s ease-in-out; }
  @keyframes barDip { 0%,100% { transform: translateY(0); } 45% { transform: translateY(34px); } }

  /* ---- control panel ---- */
  #panel { background: #11111c; border-left: 1px solid #23233a;
    padding: 22px 20px; display: flex; flex-direction: column; gap: 18px;
    font-size: 13px; line-height: 1.45; }
  #panel h1 { font-size: 15px; margin: 0 0 2px; letter-spacing: .3px; }
  #panel h1 small { color: #7f7fa6; font-weight: 400; display: block; font-size: 11px; margin-top: 4px; }
  .grp { display: flex; flex-direction: column; gap: 7px; }
  .grp label { color: #9a9ac2; font-size: 11px; text-transform: uppercase; letter-spacing: .6px; }
  select, button { font: inherit; color: #e8e8f0; background: #1c1c2e;
    border: 1px solid #34344f; border-radius: 8px; padding: 8px 10px; cursor: pointer; }
  button:hover { border-color: #57e3a4; }
  button.on { background: #57e3a4; color: #0a0a12; border-color: #57e3a4; }
  .btns { display: flex; gap: 6px; }
  .row2 { display: flex; gap: 6px; }
  .row2 button { flex: 1; }
  #reload { flex: 0 0 88px; }
  .btns .voice { flex: 1; padding: 7px 0; text-align: center; font-size: 12px;
    text-transform: lowercase; letter-spacing: .3px; opacity: .55; }
  .btns .voice.on { opacity: 1; }
  #score { font-family: ui-monospace, Menlo, monospace; font-size: 10px; line-height: 1.45;
    background: #0c0c16; border: 1px solid #2a2a42; border-radius: 8px; color: #b9d9c8;
    padding: 8px; resize: vertical; white-space: pre; overflow-x: auto; }
  #score:focus { outline: none; border-color: #57e3a4; }
  #logos { margin-top: auto; display: flex; align-items: center; gap: 16px;
    padding-top: 10px; border-top: 1px solid #23233a; }
  #logos .resonator { height: 22px; width: auto; }
  #logos .resonator path[data-color="2"] { fill: #cfcfe0; }   /* wordmark legible on dark */
  #logos .resonator path[data-color="1"] { fill: #8a6bff; }   /* mark a touch brighter */
  #logos img.dubec { height: 40px; width: auto; border-radius: 9px; }
  #status { color: #7f7fa6; font-size: 11px; min-height: 28px; }
  .dot { display:inline-block; width:8px;height:8px;border-radius:50%;background:#555;margin-right:6px;vertical-align:middle;}
  .dot.live { background:#57e3a4; box-shadow:0 0 8px #57e3a4; }
  code { background:#1c1c2e; padding:1px 5px; border-radius:5px; font-size:11px; color:#f6a290;}
  .hint { color:#6c6c92; font-size:11px; }
  a { color:#8a8aff; }
</style>
</head>
<body>

<div id="stage">__SVG_INNER__</div>

<aside id="panel">
  <div>
    <h1><span class="dot" id="livedot"></span>SSS 2026 · techdub wobble
      <small>Strudel → WebMIDI → optical wobble</small></h1>
  </div>

  <div class="grp">
    <label>MIDI input (from Strudel)</label>
    <select id="inputs"><option>— requesting access —</option></select>
    <div class="hint">Pick <code>IAC Driver Bus 1</code> when running the patch on
      <a href="https://strudel.cc" target="_blank">strudel.cc</a>.</div>
  </div>

  <div class="grp">
    <label>Strudel (plays in-page)</label>
    <div class="row2">
      <button id="transport">▶ play</button>
      <button id="reload" title="re-evaluate the score">↻ reload</button>
    </div>
    <div class="btns">
      <button class="voice on" data-v="kick">kick</button>
      <button class="voice on" data-v="bass">bass</button>
      <button class="voice on" data-v="chord">chord</button>
      <button class="voice on" data-v="fuss">fuss</button>
    </div>
    <button id="strings" class="on">♪ strings pad</button>
    <label style="margin-top:4px">score — strudel.cc format, editable</label>
    <textarea id="score" spellcheck="false" rows="20"></textarea>
    <div class="hint">Strudel plays this score in-page; every note is tapped to wobble the
      SVG and fire WebMIDI out. Edit it → it re-plays. Same patch is in
      <code>sss.strudel.js</code>. Spacebar = manual stab.</div>
  </div>

  <div id="status">initialising…</div>

  <div class="grp hint">
    <strong style="color:#9a9ac2">Mapping</strong>
    kick → <em>SSS jumps position</em><br>
    bass → <em>green-bar pump</em> (entering reshuffles lower bars)<br>
    chord stab → <em>per-column dub ripples</em> (note % 16)<br>
    fuss → <em>light roving ripples</em><br>
    strings on → <em>idle width-wave on</em><br>
    Dub ~125 BPM · multi-tap echoes, long tails.
  </div>

  <div id="logos"><img class="dubec" src="dubec.png" alt="dubec"><span class="hint">resonator ↘ on poster</span></div>
</aside>

<script>
// =====================================================================
//  wobble engine  (must stay in sync with build.py constants)
// =====================================================================
const SVG       = document.getElementById('poster-svg');
const bars      = [...SVG.querySelectorAll('.bar')];
const titleS    = document.getElementById('title-sss');
const titleI    = document.getElementById('title-info');
const titleCity = document.getElementById('title-city');
const cityWrap  = document.getElementById('city-wrap');
titleCity.setAttribute('x', 100 + titleI.getComputedTextLength());   // place "Sofia" after the date separator
const patternG  = document.getElementById('pattern');
const posterG   = document.getElementById('poster');
const NUMCOLS   = 16;
const LOOP_SECONDS = 76.8;       // 40 Strudel cycles at 31.25 cpm, 4 visual sway cycles
const LOOP_WARMUP_SECONDS = LOOP_SECONDS;
const RENDER_MODE = location.hash.includes('render');

bars.forEach(b => { b._col = +b.dataset.col; b._row = +b.dataset.row; });

// motion-trail ghosts for the SSS title (rendered behind it, shown only while moving)
const TRAIL = 6;
const ghosts = [];
for (let i = 0; i < TRAIL; i++) {
  const g = titleS.cloneNode(true);
  g.removeAttribute('id');
  g.setAttribute('class', 'ghost');
  titleS.parentNode.insertBefore(g, titleS);
  ghosts.push(g);
}
const trailHist = [];
let lastTX = 0, trailGlow = 0;   // trailGlow lingers after motion so the tail stays ~2x longer

// dub-echo parameters — multi-tap, spread WIDE in time
const TAPS = [
  { dt: 0.75, fb: 0.84, n: 14 },   // long main line (~10 s of taps)
  { dt: 0.50, fb: 0.80, n: 12 },   // cross-tap => "multi-tap" feel
];
const TAU = 0.13, RING = 40, ECHO_LIFE = 0.7;

const echoes = [];           // {t, col, amp}
let pump = 0;                // bass-driven vertical pump
let barsDirty = false;       // true while the JS bar loop owns the transforms
let lfoAmt = 0, lfoTarget = 0;
let titleHit = 0;            // manual-stab title shimmer

// kick steps the SSS title to a new position each hit
const TITLE_POS = [[0,0],[16,0],[-14,0],[10,0],[-18,0],[14,0],[-10,0],[18,0]];
let kickStep = 0, tkx = 0, tky = 0, tkTargetX = 0, tkTargetY = 0, titlePunch = 0;
let rngState = 0x5eed2026;

const now = () => performance.now() / 1000;
function seededRandom() {
  rngState = (rngState * 1664525 + 1013904223) >>> 0;
  return rngState / 0x100000000;
}
const rand = () => RENDER_MODE ? seededRandom() : Math.random();

function fireStab(note, vel, hitTitle = true) {
  const col = ((note % NUMCOLS) + NUMCOLS) % NUMCOLS;
  const t0 = now();
  for (const tap of TAPS)
    for (let k = 0; k < tap.n; k++)
      echoes.push({ t: t0 + k * tap.dt, col, amp: vel * tap.fb ** k });
  if (hitTitle) titleHit = Math.min(1.2, titleHit + vel * 0.9);   // chord moves the title; fuss doesn't
}
function bumpCity() {                             // retrigger the CSS one-shot twist on "Sofia"
  cityWrap.classList.remove('kick');
  void cityWrap.getBoundingClientRect();         // force reflow so the animation restarts
  cityWrap.classList.add('kick');
}
const endbars = [...SVG.querySelectorAll('.endbar')];
function flashPoster() {                          // chord -> whole-poster hue blink (CSS one-shot)
  posterG.classList.remove('flash');
  void posterG.getBoundingClientRect();
  posterG.classList.add('flash');
}
function dipEnd() {                               // chord -> end bars dip down and back up (CSS one-shot)
  for (const e of endbars) e.classList.remove('dip');
  void SVG.getBoundingClientRect();              // force reflow so the animation restarts
  for (const e of endbars) e.classList.add('dip');
}
function updateSway() {                           // idle bar sway runs only when strings actually play
  patternG.classList.toggle('sway', stringsOn && playing);
}
function firePump(vel) {                          // bass -> green-bar pump + "Sofia" twist (CSS)
  pump = Math.min(1.5, pump + vel);
  bumpCity();
}
function fireKick(vel) {                          // kick -> SSS sometimes jumps to a new position
  if (rand() < 0.5) {                             // half the kicks move it; otherwise it stays — sparse, not mechanical
    kickStep = (kickStep + 1) % TITLE_POS.length;
    tkTargetX = TITLE_POS[kickStep][0] * (0.7 + vel) - 2;     // compact travel keeps the title inside the poster
    tkTargetY = 0;                                           // left-right only — no vertical travel
  }
  titlePunch = Math.min(1.4, titlePunch + vel);
  const t0 = now();                               // a few global echo taps as well
  for (let k = 1; k < 6; k++)
    echoes.push({ t: t0 + k * 0.375, col: -1, amp: vel * 0.4 * 0.72 ** k });
}

function handleMIDI(status, d1, d2) {
  const cmd = status & 0xf0, chan = status & 0x0f;   // chan is 0-based
  if (cmd === 0x90 && d2 > 0) {
    const v = d2 / 127;
    if      (chan === 9) fireKick(v);            // ch10 -> kick  => SSS title jumps
    else if (chan === 0) firePump(v);            // ch1  -> bass  => green-bar pump
    else                 fireStab(d1, v, false); // ch2/3 -> stab/fuss => ripples only (never the title)
  } else if (cmd === 0xb0 && d1 === 1) lfoTarget = d2 / 127;
}

function frame() {
  const t = now();
  lfoAmt += (lfoTarget - lfoAmt) * 0.08;
  pump *= 0.90;
  titleHit *= 0.92;
  titlePunch *= 0.88;
  shuf *= 0.95;                                   // bass-entry reshuffle decay
  tkx += (tkTargetX - tkx) * 0.18;                // ease SSS toward its kicked position
  tky += (tkTargetY - tky) * 0.18;
  const idleW = 0.5 + 0.5 * Math.sin(t * 0.45);   // slow shared "breath" (title shimmer only)
  for (let i = echoes.length - 1; i >= 0; i--)
    if (t - echoes[i].t > ECHO_LIFE) echoes.splice(i, 1);

  // the idle bar sway is pure CSS now (#pattern.sway); the JS per-bar loop only
  // runs while there's live event motion — echoes, bass reshuffle, pump, or CC.
  const barsActive = echoes.length > 0 || shuf > 0.002 || pump > 0.002 || lfoAmt > 0.001;
  if (barsActive) {
    for (const b of bars) {
      let dx = lfoAmt * 7 * Math.sin(t * 1.6 + b._col * 0.55 + b._row * 0.3);   // CC depth only
      let sy = 1, sk = 0, ty = 0, hot = 0;
      if (b._row > 0 && shuf > 0.002) {              // bass entry -> lower bars reshuffle
        dx += shuf * (b._sx || 0) * 26 * Math.sin(t * 9 + b._col);
        ty += shuf * (b._sy || 0) * 34;
        sy *= 1 + shuf * (b._ss || 0) * 0.5;
      }
      for (const e of echoes) {
        const dt = t - e.t;
        if (dt < 0 || dt > ECHO_LIFE) continue;
        let spread = 1;
        if (e.col >= 0) {
          const d = Math.abs(((b._col - e.col + NUMCOLS + 8) % NUMCOLS) - 8);
          spread = Math.exp(-(d * d) / 6);
        }
        const env = e.amp * spread * Math.exp(-dt / TAU) * Math.sin(dt * RING);
        dx += env * 13; sy += env * 0.26; sk += env * 0.2; hot += Math.abs(env);
      }
      sy += pump * 0.09;
      b.style.transform = `translate(${dx.toFixed(2)}px, ${ty.toFixed(2)}px) scaleY(${sy.toFixed(3)}) skewX(${sk.toFixed(2)}deg)`;
      if (hot > 0.05) b.setAttribute('fill', mix('#57e3a4', '#f6a290', Math.min(0.7, hot)));
      else if (b.getAttribute('fill') !== '#57e3a4') b.setAttribute('fill', '#57e3a4');
    }
    barsDirty = true;
  } else if (barsDirty) {                            // settle back to the CSS-only resting state once
    for (const b of bars) { b.style.transform = ''; if (b.getAttribute('fill') !== '#57e3a4') b.setAttribute('fill', '#57e3a4'); }
    barsDirty = false;
  }

  patternG.style.transform = `translateY(${(-pump * 5).toFixed(2)}px) scaleY(${(1 + pump * 0.025).toFixed(3)})`;

  const split = titleHit * 4.5 + lfoAmt * 1.2 + idleW * 0.7;   // faint idle breath on the type
  const jit = titleHit * 2 * Math.sin(t * 30);
  const py = tky;                                              // left-right only — no vertical wiggle (titlePunch -> scale)
  const cx = jit + tkx, sscale = (1 + titleHit * 0.011 + titlePunch * 0.02).toFixed(3);
  titleS.style.transform = `translate(${cx.toFixed(2)}px, ${py.toFixed(2)}px) scale(${sscale})`;
  titleS.style.filter =
    `drop-shadow(${split.toFixed(1)}px 0 0 rgba(80,255,200,.7)) drop-shadow(${(-split).toFixed(1)}px 0 0 rgba(255,90,170,.7))`;

  // motion trails — ghost copies lag behind while the SSS title moves left-right
  const speed = Math.min(1, Math.abs(cx - lastTX) / 4);
  lastTX = cx;
  trailGlow = Math.max(trailGlow * 0.95, speed);   // rises with motion, decays slowly -> tail lingers ~2x longer
  trailHist.unshift([cx, py]);
  if (trailHist.length > 48) trailHist.pop();
  for (let i = 0; i < TRAIL; i++) {
    const h = trailHist[(i + 1) * 6];              // wider lag -> longer trail in space
    if (!h) { ghosts[i].style.opacity = 0; continue; }
    ghosts[i].style.transform = `translate(${h[0].toFixed(2)}px, ${h[1].toFixed(2)}px) scale(${sscale})`;
    ghosts[i].style.opacity = (0.45 * (1 - i / TRAIL) * trailGlow).toFixed(3);
  }
  // (subtitle "Sofia" twist + chord hue-flash are pure CSS now — see styles)

  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

function mix(a, b, t) {
  const pa = [parseInt(a.slice(1,3),16),parseInt(a.slice(3,5),16),parseInt(a.slice(5,7),16)];
  const pb = [parseInt(b.slice(1,3),16),parseInt(b.slice(3,5),16),parseInt(b.slice(5,7),16)];
  const c = pa.map((v,i)=>Math.round(v+(pb[i]-v)*t));
  return '#'+c.map(v=>v.toString(16).padStart(2,'0')).join('');
}

// =====================================================================
//  WebMIDI input
// =====================================================================
const statusEl = document.getElementById('status');
const livedot  = document.getElementById('livedot');
const inputsSel= document.getElementById('inputs');
let midiAccess = null;
const say = m => statusEl.textContent = m;

async function initMIDI() {
  if (!navigator.requestMIDIAccess) { say('WebMIDI unavailable — use Chrome/Edge over http(s)/localhost.'); return; }
  try {
    midiAccess = await navigator.requestMIDIAccess({ sysex: false });
    midiAccess.onstatechange = refreshInputs;
    refreshInputs();
    say('WebMIDI ready. Choose an input.');
  } catch (e) { say('MIDI access denied: ' + e.message); }
}
function refreshInputs() {
  const prev = inputsSel.value;
  inputsSel.innerHTML = '';
  const none = new Option('— none —', '');
  inputsSel.add(none);
  for (const inp of midiAccess.inputs.values())
    inputsSel.add(new Option(inp.name, inp.id));
  // auto-pick an IAC bus if present
  const iac = [...midiAccess.inputs.values()].find(i => /IAC|Bus|loop/i.test(i.name));
  inputsSel.value = midiAccess.inputs.get(prev) ? prev : (iac ? iac.id : '');
  bindInput(inputsSel.value);
}
function bindInput(id) {
  for (const inp of midiAccess.inputs.values()) inp.onmidimessage = null;
  const inp = midiAccess.inputs.get(id);
  if (inp) { inp.onmidimessage = e => { livedot.classList.add('live'); handleMIDI(e.data[0], e.data[1], e.data[2]); };
             say('Listening on: ' + inp.name); }
  else { livedot.classList.remove('live'); }
}
inputsSel.onchange = () => bindInput(inputsSel.value);
initMIDI();

// =====================================================================
//  music: STRUDEL plays it in-page; we TAP each event (.onTrigger) to
//  drive the wobble AND fire real WebMIDI out (to IAC / hardware).
// =====================================================================
let stringsOn = true, playing = false, strudelReady = false, strudelP = null;
const voices = { kick: true, bass: true, chord: true, fuss: true };

// initStrudel injects note()/s()/stack() into global scope ASYNCHRONOUSLY;
// poll until they exist before building a pattern.
const strudelOK = () => typeof window.note === 'function' && typeof window.stack === 'function';
function ensureStrudel() {
  if (!strudelP) {
    initStrudel({ prebake: () => samples('github:tidalcycles/dirt-samples') });   // for the kick
    strudelP = new Promise(res => {
      const t = setInterval(() => { if (strudelOK()) { clearInterval(t); strudelReady = true; res(); } }, 30);
    });
  }
  return strudelP;
}

// --- lower-bar reshuffle, fired when the bass enters ---
let shuf = 0;
function reshuffleLowerBars() {
  shuf = 1;
  for (const b of bars) if (b._row > 0) {
    b._sx = Math.random() * 2 - 1;
    b._sy = Math.random() * 2 - 1;
    b._ss = Math.random();
  }
}

// --- WebMIDI OUTPUT, so the music genuinely fires webmidi ---
let midiOut = null;
function pickOutput() {
  if (!midiAccess) return;
  const outs = [...midiAccess.outputs.values()];
  midiOut = outs.find(o => /IAC|Bus|loop/i.test(o.name)) || outs[0] || null;
}
function webmidiOut(status, d1, d2) { if (midiOut) midiOut.send([status, d1, d2]); }

// --- note name/number -> midi (for the column mapping) ---
const NOTE_BASE = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
function noteNum(x) {
  if (typeof x === 'number') return x;
  const m = typeof x === 'string' && /^([a-gA-G])([#sbf]*)(-?\d+)?$/.exec(x.trim());
  if (!m) return 60;
  let n = NOTE_BASE[m[1].toLowerCase()];
  for (const c of m[2]) n += (c === '#' || c === 's') ? 1 : -1;
  return n + (parseInt(m[3] ?? '3', 10) + 1) * 12;   // c3 -> 48
}

// --- route a Strudel hap (tagged with .orbit) to visuals + MIDI out ---
const ORB = { kick: 1, bass: 2, stab: 3, fuss: 4, pad: 5 };
// visual lag per voice (ms). chord flash lands on its echo (.delaytime .2875),
// not the quiet dry stab — so the colour-pop syncs to what the ear hears.
const LAG = { [ORB.stab]: 288 };
function route(hap) {
  const v = hap.value || {};
  const vel = Math.min(1, v.gain ?? 0.9);
  switch (v.orbit) {
    case ORB.kick: fireKick(0.95);                              webmidiOut(0x99, 36, 112); break;
    case ORB.bass: firePump(0.85);                              webmidiOut(0x90, 31, 96);  break;
    case ORB.stab: { flashPoster(); dipEnd(); const n = noteNum(v.note); webmidiOut(0x91, n & 127, 96); } break;  // hue blink + end-bar dip
    case ORB.fuss: fireStab(rand() * 16 | 0, 0.45, false); webmidiOut(0x92, 75, 46); break;  // random col, no title
    // pad (orbit 5): audible bed only, no wobble
  }
  livedot.classList.add('live');
}

// --- the SCORE: strudel.cc-format, played in-page and editable live -----
//  dub is slow; chords walk an Eb-minor progression; voices tagged by .orbit
//  (1 kick · 2 bass · 3 chord · 4 fuss · 5 strings) so route() can dispatch.
const scoreEl = document.getElementById('score');
const SCORE = `// dub ~125 BPM · Eb-minor · i–VI–III–VII (Ebm7 Cbmaj7 Gbmaj7 Db7) · voices .orbit-tagged
const kick = stack(
  s("bd:6*8").gain(.42).lpf(1600).hpf(38).degradeBy(.35).orbit(1),                // click + body, drives the title
  note("eb1*8").s("sine").decay(.18).sustain(0).gain(.6).degradeBy(.35).orbit(6)  // tuned sub-boom = the power
)

const bass = stack(
  note("<eb2 cb2 gb2 db2>/2")                           // chord ROOTS, low register — bass follows the progression
    .struct("x ~ ~ x ~ ~ x ~")                         // 3-3-2 dub groove, root-driven (not a scale walk), locks the kick
    .s("sine").lpf(620).shape(.3).gain(.95)            // light saturation = more mass / translates on small speakers
    .attack(.01).decay(.34).sustain(.7).release(.18).legato(1.1).orbit(2),
  note("<eb2 cb2 gb2 db2>/2").add(note(12))            // same line one octave up — different timbre, 1/3 the force
    .struct("x ~ ~ x ~ ~ x ~")
    .s("square").lpf(1600).distort(1.3).room(.2).gain(.2)   // gritty + a little reverb, tucked low
    .attack(.01).decay(.2).sustain(.4).release(.12).legato(.9).orbit(6)
)

const chord = note("<[eb3,gb3,bb3,db4] [cb3,eb3,gb3,bb3] [gb3,bb3,db4,f4] [db3,f3,ab3,cb4]>/2")
  .struct("~ x ~ ~")
  .s("sawtooth").add(note("0,.08"))                    // detuned saws
  .vowel("<i e o>")                                    // vocoded formant
  .bpf(sine.range(300, 2800).slow(6)).bpq(4)           // bandpass centre sweeps the spectrum, slow
  .attack(.002).decay(.2).sustain(0).release(.12)      // short stab
  .delay(.6).delaytime(.2875).delayfeedback(.55).room(.6).gain(.6).orbit(3)

const fuss = s("white*8").gain("[.12 .34]*4")          // on-grid every 8th, off-beats pop
  .decay(.04).sustain(0).hpf(7000)
  .delay(.5).delaytime(.1875).delayfeedback(.15).orbit(4)

const pad = note("<[eb2,gb3,bb3] ~ ~ [cb3,eb4,gb4] ~ ~>")   // muted · gated · breathes
  .s("triangle").lpf(sine.range(450,850).slow(7))        // organic filter drift
  .attack(.6).decay(.8).sustain(.25).release(.7)         // swells then fades, not endless
  .room(.18).gain(.15).orbit(5)

stack(
  kick,    //@kick
  bass,    //@bass
  chord,   //@chord
  fuss,    //@fuss
  pad,     //@strings
)`;
scoreEl.value = SCORE;

// eval the live score; direct eval scopes the consts locally and returns the
// final stack() value. Intentional: live-coding *is* evaluating user-authored
// Strudel code (same as strudel.cc); the score is local and self-owned.
function buildPattern() {
  return eval(scoreEl.value).cpm(31.25).onTrigger((t, hap) => {                     // ~125 BPM
    const lag = LAG[(hap.value || {}).orbit] || 0;   // pile delay so visuals meet the ear
    if (lag) setTimeout(() => route(hap), lag); else route(hap);
  }, false);
}
function relaunch() {
  if (!playing) return;
  // swap the pattern in place — the scheduler keeps the clock running, so
  // toggling a voice does NOT restart playback (no hush() = no transport reset)
  try { buildPattern().play(); say('Strudel playing — dub, ~125 BPM.'); }
  catch (e) { say('score error: ' + e.message); }
}

// the voice buttons comment / uncomment their line in the score
function setVoiceLine(v, on) {
  const re = new RegExp('//@' + v + '\\s*$');
  scoreEl.value = scoreEl.value.split('\n').map(line => {
    if (!re.test(line)) return line;
    const isComment = /^\s*\/\//.test(line);
    if (on && isComment)   return line.replace(/^(\s*)\/\/ ?/, '$1');
    if (!on && !isComment) return line.replace(/^(\s*)/, '$1// ');
    return line;
  }).join('\n');
}

const transport = document.getElementById('transport');
transport.onclick = async () => {
  await ensureStrudel();
  pickOutput();
  playing = !playing;
  transport.classList.toggle('on', playing);
  transport.textContent = playing ? '■ stop' : '▶ play';
  if (playing) {
    try { buildPattern().play(); say('Strudel playing — dub, ~125 BPM.'); }
    catch (e) { say('score error: ' + e.message); }
  } else { hush(); say('Stopped.'); }
  updateSway();
};

const reloadBtn = document.getElementById('reload');
reloadBtn.onclick = async () => {                 // re-evaluate the score now
  await ensureStrudel();
  pickOutput();
  if (!playing) { playing = true; transport.classList.add('on'); transport.textContent = '■ stop'; }
  try { hush(); buildPattern().play(); say('reloaded ✓'); }
  catch (e) { say('score error: ' + e.message); }
  updateSway();
};

for (const b of document.querySelectorAll('.voice'))
  b.onclick = () => {
    const v = b.dataset.v;
    voices[v] = !voices[v];
    b.classList.toggle('on', voices[v]);
    setVoiceLine(v, voices[v]);
    if (v === 'bass' && voices.bass) reshuffleLowerBars();   // bass enters -> reshuffle lower bars
    relaunch();
  };

const strBtn = document.getElementById('strings');
strBtn.onclick = () => {
  stringsOn = !stringsOn;                                    // also gates the idle width-wave
  strBtn.classList.toggle('on', stringsOn);
  setVoiceLine('strings', stringsOn);
  updateSway();
  relaunch();
};

// live-code: re-eval shortly after manual edits to the score
let editTimer;
scoreEl.addEventListener('input', () => { clearTimeout(editTimer); editTimer = setTimeout(relaunch, 600); });

addEventListener('keydown', e => {
  if (e.code === 'Space') { e.preventDefault(); fireStab(48 + [0,3,5,7,10][(performance.now()/130|0)%5], 1); }
});

// open with #auto to start immediately (used for testing; needs autoplay allowed)
if (location.hash.includes('auto') || RENDER_MODE) setTimeout(() => transport.click(), 150);
</script>
</body>
</html>'''


# ----------------------------------------------------------------------------
# Strudel patch
# ----------------------------------------------------------------------------
STRUDEL = r'''// ===========================================================================
//  SSS 2026 — techdub patch
//  Paste into https://strudel.cc  (Chrome/Edge), hit play.
//  It plays dub AND sends WebMIDI to "IAC Driver Bus 1", which the
//  sss.html receiver turns into the optical wobble.
//
//  macOS routing: Audio MIDI Setup > double-click "IAC Driver" >
//                 tick "Device is online".  Then open sss.html and pick
//                 "IAC Driver Bus 1" as the input.
// ===========================================================================

setcps(0.52)                                 // ~125 BPM

const bus = 'IAC Driver Bus 1'

// ---- the dub voices (orbit-tagged, same as the in-page score) -------------
const kick = stack(
  s("bd:6*8").gain(.42).lpf(1600).hpf(38).degradeBy(.35).orbit(1),                // click + body, drives the title
  note("eb1*8").s("sine").decay(.18).sustain(0).gain(.6).degradeBy(.35).orbit(6)  // tuned sub-boom = the power
)

const bass = stack(
  note("<eb2 cb2 gb2 db2>/2")                           // chord ROOTS, low register — bass follows the progression
    .struct("x ~ ~ x ~ ~ x ~")                         // 3-3-2 dub groove, root-driven (not a scale walk), locks the kick
    .s("sine").lpf(620).shape(.3).gain(.95)            // light saturation = more mass / translates on small speakers
    .attack(.01).decay(.34).sustain(.7).release(.18).legato(1.1).orbit(2),
  note("<eb2 cb2 gb2 db2>/2").add(note(12))            // same line one octave up — different timbre, 1/3 the force
    .struct("x ~ ~ x ~ ~ x ~")
    .s("square").lpf(1600).distort(1.3).room(.2).gain(.2)   // gritty + a little reverb, tucked low
    .attack(.01).decay(.2).sustain(.4).release(.12).legato(.9).orbit(6)
)

const stab = note("<[eb3,gb3,bb3,db4] [cb3,eb3,gb3,bb3] [gb3,bb3,db4,f4] [db3,f3,ab3,cb4]>/2")
  .struct("~ x ~ ~")                                 // short techdub stab
  .s("sawtooth").add(note("0,.08"))                  // detuned saws
  .vowel("<i e o>")                                  // vocoded formant
  .bpf(sine.range(300, 2800).slow(6)).bpq(4)         // bandpass centre sweeps the spectrum, slow
  .attack(.002).decay(.2).sustain(0).release(.12)
  .delay(.6).delaytime(.2875).delayfeedback(.55).room(.6).gain(.6).orbit(3)

const fuss = s("white*8").gain("[.12 .34]*4")        // on-grid every 8th, off-beats pop
  .decay(.04).sustain(0).hpf(7000)
  .delay(.5).delaytime(.1875).delayfeedback(.15).orbit(4)

const pad = note("<[eb2,gb3,bb3] ~ ~ [cb3,eb4,gb4] ~ ~>")   // muted · gated · organic
  .s("triangle").lpf(sine.range(450,850).slow(7))
  .attack(.6).decay(.8).sustain(.25).release(.7)
  .room(.18).gain(.15).orbit(5)

// ---- mirror events out as MIDI control (what wobbles in sss.html) --------
//  ch10 kick -> SSS jumps  ·  ch1 bass -> pump  ·  ch2 stab -> ripples
//  ch3 fuss -> light ripples  ·  CC1 -> shimmer LFO
stack(
  kick, bass, stab, fuss, pad,
  note("c1*4").midichan(10).midi(bus),
  bass.midichan(1).midi(bus),
  stab.midichan(2).midi(bus),
  fuss.midichan(3).midi(bus),
  ccn("1").ccv(sine.range(0,127).slow(8)).midichan(2).midi(bus)
)
'''

# ----------------------------------------------------------------------------
# README
# ----------------------------------------------------------------------------
README = r'''# SSS 2026 — traced poster + techdub Strudel wobble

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
'''


# ----------------------------------------------------------------------------
# resonator logo (supplied inline SVG, wrapped with a viewBox)
# ----------------------------------------------------------------------------
RESONATOR = '''<svg class="resonator" viewBox="115 122 1058 200" xmlns="http://www.w3.org/2000/svg">
    <g>
        <path d="M180.89 212.97h-4.67c-5.39 0-10.83.68-15.77 2.61-8.73 3.37-12.35 10.22-12.35 10.22v-11.71a1.1 1.1 0 0 0-1.09-1.12h-25.89c-.63 0-1.12.49-1.12 1.12v96.15c0 .61.49 1.1 1.12 1.1h25.89c.6 0 1.09-.49 1.09-1.1v-42.31c0-15.52 12.6-28.11 28.12-28.11h4.67c.61 0 1.1-.49 1.1-1.12v-24.61c0-.63-.5-1.12-1.1-1.12" fill="#5a32ff" data-color="1"></path>
        <path d="M260.53 184.94v-.08c0-15.59-3.34-25.52-10.51-34.8-10.5-13.59-27.29-21.41-43.42-21.41h-85.48c-.63 0-1.12.49-1.12 1.1v65.56c0 .63.49 1.12 1.12 1.12h25.89c.6 0 1.09-.49 1.09-1.12V156.6c0-.62.5-1.12 1.1-1.12h54.65c15.39 0 28.27 13.43 28.58 28.82.29 15.75-12.43 28.65-28.13 28.65h-4.66c-.61 0-1.1.49-1.1 1.12v24.63c0 .61.49 1.1 1.1 1.1h4.66c15.54 0 28.13 12.6 28.13 28.13v42.29c0 .61.49 1.1 1.1 1.1h25.88c.63 0 1.12-.49 1.12-1.1v-41.31c0-8.63-1.84-17.91-6.25-25.31-5.88-9.83-14.38-15.26-21.51-17.21 7.25-1.79 15.95-7.44 21.14-16.11 4.1-6.9 6.62-15.69 6.62-25.35Z" fill="#5a32ff" data-color="1"></path>
        <path d="M366.54 182.38h15.48v13.44c5.44-10.88 14.29-15.81 26.18-15.81 3.42 0 6.81.35 10.72 1.35l-1.54 15.83c-3.22-1.02-6.28-1.54-9.52-1.54-13.58 0-24.99 9.01-24.99 29.6v48.29h-16.33z" fill="#555555" data-color="2"></path>
        <path d="M1107.63 182.38h15.49v13.44c5.42-10.88 14.27-15.81 26.18-15.81 3.4 0 6.79.35 10.7 1.35l-1.51 15.83c-3.25-1.02-6.3-1.54-9.53-1.54-13.63 0-25.01 9.01-25.01 29.6v48.29h-16.32z" fill="#555555" data-color="2"></path>
        <path d="M471.99 260.61c-20.25 0-29.58-12.08-31.97-26.03h23.05v-14.1h-23.05c2.35-12.92 10.91-22.79 23.05-25.24v-14.71c-24.18 2.77-40.06 22.06-40.06 47.07s14.12 47.95 48.63 47.95c16.15 0 30.95-6.28 39.11-12.75l-6.97-12.41c-8.33 6.12-20.93 10.21-31.8 10.21Z" fill="#555555" data-color="2"></path>
        <path d="M473.26 180.35v14.57c12.6 1.67 22.13 10.97 23.04 25.56h-23.04v14.1h39.38c.17-2.2.51-4.59.51-8.33 0-27.3-16.7-44.12-39.89-45.89Z" fill="#555555" data-color="2"></path>
        <path d="M646.71 260.29c-15.11-2.58-26.28-16.28-26.28-32.5s11.18-29.58 26.28-32.18v-15.35c-25.43 2.45-42.77 22.98-42.77 47.53s17.34 45.28 42.77 47.7z" fill="#555555" data-color="2"></path>
        <path d="M656.9 180.24v15.35c15.2 2.52 26.45 16.22 26.45 32.2s-11.25 30.02-26.45 32.54v15.19c25.37-2.37 42.77-22.63 42.77-47.72s-17.4-45.14-42.77-47.55Z" fill="#555555" data-color="2"></path>
        <path d="M860.29 260.24c-15.58-2.73-25.1-16.34-25.1-32.28s9.52-29.54 25.1-32.3v-15.29c-24.13 1.91-41.57 21.1-41.57 46.9s17.44 46.24 41.57 48.27v-15.31Z" fill="#555555" data-color="2"></path>
        <path d="M896.42 182.38v13.27c-6.7-8.12-15.46-13.46-25.94-14.98v14.76c16.55 2.08 26.96 16.05 26.96 32.35s-10.42 30.61-26.96 32.69v14.8c10.52-1.44 19.37-6.54 25.94-14.67v12.92h15.66v-91.16h-15.66z" fill="#555555" data-color="2"></path>
        <path d="M565.08 194.11c4.68 1.39 9.28 4.34 12.85 9.52l10.36-9.85c-5.2-8.18-14.04-12.68-23.21-14.01v14.33Z" fill="#555555" data-color="2"></path>
        <path d="M543.58 226.93c2.88 1.54 7.1 3.3 11.31 5.09v-16.26c-.66-.31-1.33-.61-1.95-.89-5.79-2.73-7.67-6.98-7.67-10.72 0-4.93 3.26-9.49 9.62-10.7V179.6c-15.69 1.65-25.26 12.01-25.26 25.24 0 8.33 4.25 16.83 13.95 22.1Z" fill="#555555" data-color="2"></path>
        <path d="M554.89 260.99c-6.94-1.1-14.34-5.42-19.12-14.16l-11.75 9.01c6.91 12.72 19.04 18.75 30.87 19.6v-14.46Z" fill="#555555" data-color="2"></path>
        <path d="M575.21 224.9c-3.15-1.65-6.66-3.22-10.13-4.74v16.41c.36.19.78.38 1.12.57 4.74 2.54 8.33 6.11 8.33 11.56 0 4.99-3.47 9.58-9.45 11.58v14.69c15.52-2.63 25.6-13.78 25.6-27.11 0-10.88-5.96-18.03-15.47-22.95Z" fill="#555555" data-color="2"></path>
        <path d="M1035.11 260.29c-15.11-2.58-26.28-16.28-26.28-32.5s11.17-29.58 26.28-32.18v-15.35c-25.43 2.45-42.77 22.98-42.77 47.53s17.35 45.28 42.77 47.7z" fill="#555555" data-color="2"></path>
        <path d="M1045.3 180.24v15.35c15.19 2.52 26.45 16.22 26.45 32.2s-11.26 30.02-26.45 32.54v15.19c25.36-2.37 42.79-22.63 42.79-47.72s-17.42-45.14-42.79-47.55Z" fill="#555555" data-color="2"></path>
        <path d="M764.12 180.01c-7.03 0-13.3 1.69-18.46 4.76v15.37c4.1-3.18 9.22-5.01 15.07-5.01 13.25 0 23.28 9.36 23.28 27.73v50.68h16.17v-55.27c0-26.02-17.17-38.25-36.05-38.25h-.01Z" fill="#555555" data-color="2"></path>
        <path fill="#555555" d="M735.47 182.38h-16.24v91.15h16.32v-33.9h-.08z" data-color="2"></path>
        <path d="M980.1 255.51c-4.93 3.06-10.53 5.28-16.34 5.28-10.87 0-14.78-6.98-14.78-18.03l-.04-92.69h-15.96l-.15 91.49c0 21.26 9.36 34.17 29.07 34.17 8.67 0 17.69-2.54 24.32-7.64z" fill="#555555" data-color="2"></path>
        <path fill="#555555" d="M981.29 182.38v13.95h-22.18v-13.95z" data-color="2"></path>
    </g>
</svg>'''


def main():
    with open('sss.svg', 'w') as f:
        f.write(build_svg(standalone=True))
    html = (HTML
            .replace('__SVG_INNER__', build_svg(standalone=False))
            .replace('__RESONATOR__', RESONATOR))
    with open('sss.html', 'w') as f:
        f.write(html)
    with open('sss.strudel.js', 'w') as f:
        f.write(STRUDEL)
    with open('README.md', 'w') as f:
        f.write(README)

    # copy the dubec logo into the served dir if available
    src = '../lesnouveauxhivers/public/Gxbriella-512.px.orig-oxipng-32c.png'
    if os.path.exists(src) and not os.path.exists('dubec.png'):
        shutil.copy(src, 'dubec.png')

    print('wrote sss.svg, sss.html, sss.strudel.js, README.md')


if __name__ == '__main__':
    main()
