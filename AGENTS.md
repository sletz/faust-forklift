# Agent instructions for faust-forklift

The Faust port of Fork Lift, a JSFX of [DSP-Ports-JSFX](https://github.com/chmaha/DSP-Ports-JSFX) at the commit of
`reference/UPSTREAM_COMMIT`, itself a port of [Frodhes](https://github.com/leonardoMirabal/frodhes). `README.md` describes the
port, its validation and its known differences.

- `dsp/forklift.lib` is the DSP, a documented library; `dsp/forklifttables.lib` its tables, generated (`make tables`).
  `dsp/tine.dsp` and `dsp/cabinet.dsp` are the programs of the two hosts, `dsp/forklift.dsp` the same instrument for the
  polyphonic architectures of Faust.
- `plugin/PianoHost.h` and `web/piano-engine.js` are the same host in two languages (one tine for each key, pedal, release):
  change them together, then run `make parity`. They find the controls by their **labels**.
- `plugin/PianoView.h` and `web/app.js` are the same interface.
- `make help` lists the commands. `web/wasm/` is generated and committed (`make web`): GitHub Pages serves it from `main`.
  `docs/forklift.md` and `tests/forklift_tests.dsp` come from the library (`make lib-doc`), the diagrams from
  `scripts/gen_diagrams.py` (`make diagrams`): a field that changes its name changes there too. `generated/`, `build/` and
  `plugin/resources/` are never committed.

## Rules

1. **The JSFX is the reference**; the sources of Frodhes explain its formulas. A change of `dsp/` runs `make check`,
   `make check-robust`, `make web`, `make web-test` and `make -j3 parity`. Bounds are not loosened to pass; a deliberate
   departure goes into the *Known differences* of the README.
2. **Two references.** `scripts/tap_jsfx.py` takes the 16-bit roundings out of the JSFX: the port is compared with this copy, and
   with the original for information. The script fails when a line that it changes is not found.
3. **Double precision**, compiled with `--timeout 0`. The programs must also hold in single precision (`make check-robust`).
4. **The programs of the page are compiled with `--table-init const`**: the tables are then once in the memory of a tine, not
   twice. The 88 tines take 35 MB; with the default, the memory of the module is too small.
5. **What goes into an `ondemand` block is an input of it.** What a strike computes is chained, not nested: faust-rs 0.10.0 loses
   a variable when a counted `ondemand` is inside another one.
6. **The original works by tiles** of 32 samples at 44.1 kHz (`_tile`): the losses, the vibrato and the noise of the pedal change at
   this rate, and the tests send their events at the start of a tile.
7. **The Faust libraries first.** A block that exists in them is called, not written again.
8. The version is that of `scripts/version.py`; `CHANGELOG.md` has a section for it. A tag `vX.Y.Z` makes GitHub build and
   publish the release (`.github/workflows/plugins.yml`).
9. The names of the instruments that are modelled are not used for this project, its programs or its presets.
