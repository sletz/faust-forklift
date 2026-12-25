// The demo of the page, rendered with each of the four instruments: it must sound, stay under full scale and end in silence.
import fs from "node:fs";
import { PianoEngine } from "../web/piano-engine.js";
import { demo } from "../web/demo.js";

const root = new URL("../web/wasm/", import.meta.url), RATE = 44100, BLOCK = 128;
const load = (name) => ({ module: new WebAssembly.Module(fs.readFileSync(new URL(`${name}.wasm`, root))), json: JSON.parse(fs.readFileSync(new URL(`${name}.json`, root))) });
const compiled = { tine: load("tine"), cabinet: load("cabinet") }, db = (x) => (20 * Math.log10(x + 1e-30)).toFixed(1);
let failed = 0;
["Stage", "Suitcase", "Early Felt", "Bell Dyno"].forEach((name, type) => {
  const piano = new PianoEngine(compiled, RATE, BLOCK), events = demo(), out = [new Float32Array(BLOCK), new Float32Array(BLOCK)];
  piano.set("Type", type);
  if (type === 1) for (const [knob, value] of [["Vibrato", 1], ["Vibrato_Depth", 90], ["Spread", 60]]) piano.set(knob, value);
  const seconds = events.at(-1)[0] + 5;
  let next = 0, peak = 0, energy = 0, most = 0, last = 0, notes = 0;
  for (let f = 0; f < seconds * RATE; f += BLOCK) {
    for (; next < events.length && events[next][0] <= f / RATE; next += 1) { const [, method, ...args] = events[next]; piano[method](...args); if (method === "noteOn") notes += 1; }
    piano.render(...out, BLOCK);
    most = Math.max(most, piano.rings.filter(Boolean).length);
    last = 0;
    for (const side of out) for (const x of side) { peak = Math.max(peak, Math.abs(x)); energy += x * x; last = Math.max(last, Math.abs(x)); }
  }
  const good = Number.isFinite(energy) && peak > 0.05 && peak < 1 && last < 1e-4;
  failed += !good;
  console.log(`${good ? "ok  " : "FAIL"} ${name}: ${seconds.toFixed(1)} s, ${notes} notes, up to ${most} tines, peak ${db(peak)} dB, rms ${db(Math.sqrt(energy / (2 * seconds * RATE)))} dB, end ${db(last)} dB`);
});
process.exit(failed);
