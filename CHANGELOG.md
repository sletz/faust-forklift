# Changelog

## 0.5.0

First version: the Faust port of Fork Lift, the JSFX version of Frodhes.

- `dsp/forklift.lib`: the tine with its hammer, its damper and its pickup; the four bodies, the vibrato and the noises.
- `dsp/forklift.dsp`, the whole instrument for Faust's polyphonic architectures, `dsp/tine.dsp` and `dsp/cabinet.dsp`, its two
  halves for the hosts of this project.
- `docs/forklift.md`, its documentation, with diagrams of the instrument, of the tine and its pickup, of the vibrato and of the
  functions.
- A web page, and an iPlug2 plugin: standalone, VST3, CLAP and Audio Unit. Each key has its own tine: no note is ever cut.
- Tests against the JSFX, run by ysfx.
