// ===========================================================================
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
