# Faust Forklift

A tine electric piano of the 1970s computed from a physical model, as a Faust library, a plugin and a web page. A hammer
strikes a steel tine beside its tone bar, a magnetic pickup hears it swing, and four instruments give it their sound. No
recording is played.

This is the Faust port of [Fork Lift](https://github.com/chmaha/DSP-Ports-JSFX), the JSFX version by chmaha of
[Frodhes](https://github.com/leonardoMirabal/frodhes) by Leonardo Mirabal (GPL-3.0-only). All the signal processing is Faust.

**[Try it in the browser](https://sletz.github.io/faust-forklift/)** ·
**[Documentation of the library, with its diagrams](docs/forklift.md)**

![The web page: the tines ring while the demo plays](docs/images/web.jpg)

*The web page: each rod is the tine of a key, beside its tone bar and above its pickup. It opens as much as it swings.*

![The plugin: the tines, the knobs and the keyboard](docs/images/plugin.jpg)

*The plugin (iPlug2).*

## What is in it

| | |
| --- | --- |
| [`dsp/forklift.lib`](dsp/forklift.lib) | the library, prefix `fl`: the tine, the body of four instruments, the vibrato, the noise of the pedal |
| `dsp/forklifttables.lib` | what describes the 88 tines: their partials, their losses, the shapes of the blow of the hammer |
| [`dsp/forklift.dsp`](dsp/forklift.dsp) | the whole instrument, for the polyphonic architectures of Faust |
| `dsp/tine.dsp`, `dsp/cabinet.dsp` | its two halves, one note and what all the notes go through, that the page and the plugin run |
| [`plugin/`](plugin) | the iPlug2 plugin: standalone, VST3, CLAP, Audio Unit |
| [`web/`](web) | the page and its AudioWorklet |

**The tine** has four partials, the ones of the steel rod and of its tone bar. Each one turns and loses its energy, slowly, or
quickly under the damper. A second strike adds to what still rings.

**The hammer** pushes the tine while its tip touches it, a few thousandths of a second. A hard blow is shorter, and wakes the high partials.

**The pickup** is a magnet in front of the tip. The flux is the largest on its axis: a soft note stays on one side and is
round, a loud one swings across, and this is the bark of the instrument.

**The cabinet** has the coil, the amplifier and the speakers of a stage piano, a suitcase, an early one with felt hammers and
one with a bright preamplifier, then the vibrato, in stereo or not.

![The stages of the instrument, with the fields of the tine](docs/images/forklift-model.svg)

The [documentation of the library](docs/forklift.md) also shows the tine with the law of its pickup, the shapes of the vibrato,
and the functions.

Each of the 88 keys has its own tine: no note is ever cut to make room for another one.

## Controls

The knobs go from 0 to 127, as the ones of the original.

| | |
| --- | --- |
| Type | the instrument: Stage, Suitcase, Early Felt, Bell Dyno. The knobs stay where they are, and act on the one that is chosen |
| Tone | the place of the pickup: away from the tine, a round sound; before it, a bell |
| Bark | how near the pickup is |
| Bell | the high partials |
| Hammer | soft or hard tips |
| Decay, Release | how long a tine rings, alone and under its damper |
| Tune | from -50 to 50 cents |
| Noise | the noises of the hammer, of the dampers and of the pedal |
| Spread | the bass on the left, the treble on the right |
| Volume | from -12 to 12 dB |
| Vibrato | none, from one side to the other, or tremolo; its depth, its rate and its shape, from a sine to a square then to a lamp with its photocell |
| 88 keys | plays beyond the 73 keys of the instrument, E1 to E7 |

The velocity is the strength of the hammer, and the speed of the release is the one of the damper. The sustain pedal (CC 64) can
stay half way down. Tone, Bark, Bell, Hammer and Tune act on the next notes.

## The library

```faust
fl = library("forklift.lib");

// three notes and their cabinet, a suitcase with its stereo vibrato
note(key) = fl.tine[type = 1;].voice(key, 0.7, button("chord"), 0, 0, 0);
process = note(48), note(55), note(64) :> fl.cabinet(1, 48, 0, 1, 80, 90, 0, 0);
```

`tine` is an environment: a part of the instrument is changed by replacing its field.

```faust
mine = fl.tine[ring(key, m) = 0.5 * fl.tine.ring(key, m); rest = -0.1;];    // shorter, and nearer the axis of the pickup
```

The library needs [faust-rs](https://github.com/grame-cncm/faust-rs) 0.10: what a strike sets is computed once, in `ondemand`.
Compile with `-double --timeout 0`; the whole instrument takes half a second. Every function is documented in
[docs/forklift.md](docs/forklift.md); `make check-lib` compiles and runs what the documentation shows.

## The plugin

To build it, with `faust-rs`, the headers of `faust`, CMake and a C++20 compiler:

```sh
make iplug2     # iPlug2 and the VST3 and CLAP SDKs, at pinned versions, in build/iPlug2
make plugin     # build/plugin/out/FaustForklift.{app,vst3,clap,component}; installs nothing
```

[The workflow](.github/workflows/plugins.yml) builds the same on GitHub, for macOS (Apple silicon and Intel) and Windows, and
runs Steinberg's validator and `auval` on the macOS plugins. The archives are kept with each run; a tag `vX.Y.Z` publishes them as
a [release](https://github.com/sletz/faust-forklift/releases).

The binaries are **not notarized** by Apple: on macOS, run this on the unpacked folder first.

```sh
xattr -dr com.apple.quarantine "Faust Forklift"
```

Then copy the plugins you use into the folders of `~/Library/Audio/Plug-Ins` (`Components`, `VST3`, `CLAP`), or open the
application.

## The web page

`make web-serve` serves it on <http://127.0.0.1:8098/web/>; the compiled programs are in the repository. It plays from the mouse,
the computer keyboard, a touch screen or a MIDI keyboard. The lower a key is pressed, the harder it strikes.

## Checked

### Against the original

`make parity` runs the JSFX in [ysfx](https://github.com/JoepVanlier/ysfx), gives both the same notes, and subtracts the results.
Each figure is the worst sample of the difference, against the peak of the sound.

The original keeps its tables and its state in 16-bit numbers, and rounds them at many places. The port computes with real
numbers. So each test is done twice: against the JSFX as it is, and against a copy of it without these roundings
(`scripts/tap_jsfx.py` makes it, and also takes out the noise of the felt, which is random).

| | Compared | Without the roundings | As it is |
| --- | --- | ---: | ---: |
| One note | 13 notes, keys 21 to 108, velocities 5 to 127, 44.1 to 96 kHz | -97 dB | -48 dB |
| The four instruments and the knobs | 17 settings, the knobs at their ends | -81 dB | -53 dB |
| The dampers, the pedal, notes struck again | 8 passages | -78 dB | -58 dB |
| The vibrato | 12 settings | -75 dB | -43 dB |
| The noises | knock, thud, pedal | -53 dB | -52 dB |
| The web page (WebAssembly) and the plugin (C++) | 6 seconds of music, up to the 88 tines at once | -65 dB | |

`make check-robust` runs [faustcheck](https://github.com/grame-cncm/faustcheck) on the tine and on the cabinet: controls at their
bounds and jumping between them, second `init`, two minutes at 192 kHz, other sample rates, single against double precision, pitch,
clicks. Nothing fails, and no deviation is accepted.

### Cost

On one core of an Apple M5 at 48 kHz, compiled by Cranelift in `faustprobe`: 0.16 % for a note, 0.4 % for the cabinet. The
music of `make parity`, with up to 88 notes, takes 3 to 5 % in the plugin and 6 to 10 % for the WebAssembly in Node.

## Known differences with the original

- **No 16-bit rounding**, neither in the tables nor in the state of the tines, as said above.
- **Two tables of the original have wrong values**, and the port computes the formula instead: the table of the tuning (at -6
  cents, the original plays -5.1) and the one of the flux before the pickup.
- **The end of a note.** The original stops a tine after a time, stops its weak partials before the others, and limits the
  number of tines when the computer is late. Here a tine stops when nobody hears it any more, at about -106 dB.
- **The knock of the case** is computed for each note. The original has one for all of them, at half the sampling rate.
- **The felt** has a noise for each tine, not the same one for all.
- **Spread** acts at once on a note that starts; the original slides to it. This is most of the difference in the music above.
- **A new instrument** has its filters already running when Type changes. In the original they start empty: -58 dB, for 23 ms.
- **The partials above 0.48 times the sampling rate** are not played.
- The interface is new.

## Not affiliated

This project has no link with the makers of the electric pianos that it models, nor with the owners of their names.

## License

GPL-3.0-only, as the originals: see [LICENSE](LICENSE), and [NOTICE](NOTICE) for who wrote what. The model of the instrument is
the work of Leonardo Mirabal (Frodhes); the JSFX version, that the port follows, is the work of chmaha.
