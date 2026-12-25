// The piano around the two Faust programs, for the AudioWorklet and for Node: plugin/PianoHost.h in JavaScript. Each key has
// its tine (wasm/tine), that is computed as long as it rings, and their sum goes through wasm/cabinet. No voice is ever taken
// from a note: there is one for each key.
import { FaustWasmDsp } from "./faust-wasm-dsp.js";

export const LOWEST = 21, KEYS = 88;

/** A Faust program, or several voices of it, whose controls are found by the end of their address. */
export class Program extends FaustWasmDsp {
  constructor(compiled, sampleRate, block, voices = 1) {
    super(compiled, sampleRate, block, voices);
    this.names = new Map();
    for (const [key, index] of this.controls) this.names.set(key.split("/").at(-1), index);
  }
  index(name) {
    const index = this.names.get(name);
    if (index === undefined) throw new Error(`no control ${name}`);
    return index;
  }
  write(index, value, voice = 0) { this.exports.setParamValue(voice * this.stride, index, value); }
  read(index, voice = 0) { return this.exports.getParamValue(voice * this.stride, index); }
}

export class PianoEngine {
  /** @param {{tine, cabinet}} compiled {module, json} of each program */
  constructor(compiled, sampleRate, block = 128) {
    this.sampleRate = sampleRate;
    this.block = block;
    this.tines = new Program(compiled.tine, sampleRate, block, KEYS);
    this.cabinet = new Program(compiled.cabinet, sampleRate, block);
    const c = (name) => this.tines.index(name);
    this.control = { gain: c("gain"), gate: c("gate"), pedal: c("pedal"), strike: c("strike"), off: c("off"), level: c("level") };
    for (let i = 0; i < KEYS; i += 1) this.tines.write(c("key"), LOWEST + i, i);
    this.held = new Array(KEYS).fill(false);
    this.rings = new Array(KEYS).fill(false);
    this.strikes = 0;
    this.pedalValue = 0;
    this.idle = 0;         // frames of silence since the last note
    this.lowest = 28;      // the 73 keys of the instrument; 21 to 108 for a whole keyboard
    this.highest = 100;
    this.peak = 0;
  }
  /** A knob, by its label in the programs: Type, Tone... Volume. Type and Noise are in both. */
  set(name, value) {
    const tine = this.tines.names.get(name), cabinet = this.cabinet.names.get(name);
    if (tine === undefined && cabinet === undefined) throw new Error(`no control ${name}`);
    if (tine !== undefined) for (let i = 0; i < KEYS; i += 1) this.tines.write(tine, value, i);
    if (cabinet !== undefined) this.cabinet.write(cabinet, value);
  }
  setRange(whole) { [this.lowest, this.highest] = whole ? [21, 108] : [28, 100]; }

  noteOn(note, velocity) {
    if (velocity <= 0) { this.noteOff(note); return; }
    if (note < this.lowest || note > this.highest) return;
    const i = note - LOWEST, { control: c, tines } = this;
    this.held[i] = this.rings[i] = true;
    this.strikes += 1;
    tines.write(c.gain, Math.min(1, velocity / 127), i);
    tines.write(c.gate, 1, i);
    tines.write(c.strike, this.strikes, i);
    this.idle = 0;
  }
  /** @param {number} velocity how fast the key goes up, or 0 when the keyboard does not say it */
  noteOff(note, velocity = 0) {
    const i = note - LOWEST;
    if (!this.held[i]) return;
    this.held[i] = false;
    this.tines.write(this.control.off, velocity / 127, i);
    this.tines.write(this.control.gate, 0, i);
  }
  /** @param {number} value 0 to 1: the dampers press lightly from 0.33 and are clear of the tines at 0.5 */
  pedal(value) {
    if (value === this.pedalValue) return;
    this.pedalValue = value;
    this.idle = 0;         // the dampers make a noise
    for (let i = 0; i < KEYS; i += 1) this.tines.write(this.control.pedal, value, i);
    this.cabinet.write(this.cabinet.index("pedal"), value);
  }
  allOff() {
    this.pedal(0);
    for (let i = 0; i < KEYS; i += 1) if (this.held[i]) this.noteOff(LOWEST + i);
  }
  level(note) { const i = note - LOWEST; return this.rings[i] ? this.tines.read(this.control.level, i) : 0; }

  /** Writes n frames, at most `block`, to `left` and `right`. */
  render(left, right, n) {
    const { tines, cabinet, control, rings } = this;
    if (this.idle > 2 * this.sampleRate) { left.fill(0, 0, n); right.fill(0, 0, n); this.peak = 0; return; }
    let sounding = false;
    for (let c = 0; c < 3; c += 1) cabinet.input(c).fill(0, 0, n);
    for (let k = 0; k < KEYS; k += 1) {
      if (!rings[k]) continue;
      sounding = true;
      tines.compute(n, k);
      for (let c = 0; c < 3; c += 1) {
        const sum = cabinet.input(c), sound = tines.output(c);
        for (let i = 0; i < n; i += 1) sum[i] += sound[i];
      }
      rings[k] = tines.read(control.level, k) > 0;
    }
    cabinet.compute(n);
    const l = cabinet.output(0), r = cabinet.output(1);
    let peak = 0;
    for (let i = 0; i < n; i += 1) { left[i] = l[i]; right[i] = r[i]; peak = Math.max(peak, Math.abs(l[i]), Math.abs(r[i])); }
    this.peak = Math.max(this.peak, peak);
    this.idle = sounding || peak >= 5e-6 ? 0 : this.idle + n;
  }
}
