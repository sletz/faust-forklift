// The page: a keyboard, the knobs, a view of the tines, around the PianoEngine of piano-processor.js.
import { demo } from "./demo.js";

const $ = (id) => document.getElementById(id);
let context, node, whole = false, playing = false, notes = [], peak = 0;
const send = (...messages) => node?.port.postMessage(messages);

// ---- The knobs, dragged up and down, turned by the arrows, put back by a double click
const plain = (x) => `${x}`, signed = (x) => `${x > 0 ? "+" : ""}${x}`;
const KNOBS = [ // where, name in the programs, label, first place, how it is shown, lowest, highest, step
  ["tine-knobs", "Tone", "Tone", 64, plain], ["tine-knobs", "Bark", "Bark", 64, plain], ["tine-knobs", "Bell", "Bell", 64, plain],
  ["tine-knobs", "Hammer", "Hammer", 64, plain], ["tine-knobs", "Decay", "Decay", 64, plain], ["tine-knobs", "Release", "Release", 64, plain],
  ["tine-knobs", "Tune", "Tune", 0, (x) => `${signed(x)} ct`, -50, 50],
  ["case-knobs", "Noise", "Noise", 48, plain], ["case-knobs", "Spread", "Spread", 0, plain], ["case-knobs", "Volume", "Volume", 0, (x) => `${x.toFixed(1)} dB`, -12, 12, 0.1],
  ["vibrato-knobs", "Vibrato_Depth", "Depth", 64, plain], ["vibrato-knobs", "Vibrato_Rate", "Rate", 90, (x) => `${(0.5 * 24 ** (x / 127)).toFixed(1)} Hz`], ["vibrato-knobs", "Vibrato_Shape", "Shape", 0, plain]];
const CHOICES = [["type", "Type", ["Stage", "Suitcase", "Early Felt", "Bell Dyno"]], ["vibrato", "Vibrato", ["Off", "Pan", "Tremolo"]]];
const HINTS = { Tone: "Where the pickup is: round, or with a bell", Bark: "How far the tine swings before its pickup", Bell: "The high partials of the tine", Hammer: "Soft or hard tips",
  Decay: "How long a note rings", Release: "How long it takes to stop under its damper", Tune: "In cents", Noise: "The hammer, the dampers and the pedal", Spread: "The bass on the left, the treble on the right",
  Depth: "Of the pan or of the tremolo", Rate: "Of the pan or of the tremolo", Shape: "From a sine to a square; above the middle, the lamp of an amplifier" };
const settings = {}, resets = [];
function apply(name, value) { settings[name] = value; send(["set", name, value]); }

for (const [where, name, label, initial, show, lowest = 0, highest = 127, step = 1] of KNOBS) {
  const knob = document.createElement("div");
  knob.className = "knob";
  knob.tabIndex = 0;
  knob.title = HINTS[label] ?? "";
  for (const [k, v] of Object.entries({ role: "slider", "aria-label": label, "aria-valuemin": lowest, "aria-valuemax": highest })) knob.setAttribute(k, v);
  knob.innerHTML = `<svg viewBox="-30 -30 60 60" aria-hidden="true"><path class="track" d="${arc(0, 1)}"/><path class="value"/><circle class="cap" r="19"/><line class="mark" y1="-8" y2="-16"/></svg><b>${label}</b><output></output>`;
  const zero = (Math.min(Math.max(initial === 48 ? 0 : initial, lowest), highest) - lowest) / (highest - lowest), span = highest - lowest;
  let from = null;
  const set = (x) => {
    const value = Math.min(highest, Math.max(lowest, Math.round(x / step) * step)), at = (value - lowest) / span;
    knob.querySelector(".value").setAttribute("d", arc(Math.min(zero, at), Math.max(zero, at)));
    knob.querySelector(".mark").setAttribute("transform", `rotate(${-135 + 270 * at})`);
    knob.querySelector("output").textContent = show(value);
    knob.setAttribute("aria-valuenow", value);
    knob.setAttribute("aria-valuetext", show(value));
    if (value !== settings[name]) apply(name, value);
  };
  knob.addEventListener("pointerdown", (e) => { knob.setPointerCapture(e.pointerId); from = [e.clientY, settings[name]]; });
  knob.addEventListener("pointermove", (e) => { if (from) set(from[1] + ((from[0] - e.clientY) * span) / (e.shiftKey ? 800 : 160)); });
  for (const stop of ["pointerup", "pointercancel"]) knob.addEventListener(stop, () => { from = null; });
  knob.addEventListener("dblclick", () => set(initial));
  knob.addEventListener("wheel", (e) => { e.preventDefault(); set(settings[name] - Math.sign(e.deltaY) * 2 * step); }, { passive: false });
  knob.addEventListener("keydown", (e) => {
    const move = { ArrowUp: step, ArrowRight: step, ArrowDown: -step, ArrowLeft: -step, PageUp: 10 * step, PageDown: -10 * step, Home: -span, End: span }[e.key];
    if (move) { e.preventDefault(); set(settings[name] + move); }
  });
  resets.push(() => set(initial));
  set(initial);
  $(where).append(knob);
}
for (const [id, name, labels] of CHOICES) {
  const buttons = labels.map((label, i) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.setAttribute("role", "radio");
    b.addEventListener("click", () => choose(i));
    return b;
  });
  const choose = (i) => {
    buttons.forEach((b, j) => { b.setAttribute("aria-checked", i === j); b.tabIndex = i === j ? 0 : -1; });
    if (settings[name] !== i) apply(name, i);
  };
  $(id).addEventListener("keydown", (e) => {
    const move = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (move) { e.preventDefault(); const i = (settings[name] + move + labels.length) % labels.length; choose(i); buttons[i].focus(); }
  });
  $(id).append(...buttons);
  resets.push(() => choose(0));
  choose(0);
}
function arc(a, b) { // the part of the ring between a and b, from 0 to 1
  const p = (x) => { const r = ((-225 + 270 * x) * Math.PI) / 180; return `${(25 * Math.cos(r)).toFixed(2)} ${(25 * Math.sin(r)).toFixed(2)}`; };
  return `M${p(a)}A25 25 0 ${270 * (b - a) > 180 ? 1 : 0} 1 ${p(b)}`;
}

// ---- The keyboard
const isBlack = (n) => [1, 3, 6, 8, 10].includes(n % 12);
const whites = (n) => Math.floor(n / 12) * 7 + [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6][n % 12]; // white keys below
let keys = [], low, high;
function drawKeys() {
  [low, high] = whole ? [21, 108] : [28, 100];
  const first = whites(low), w = 100 / (whites(high) - first + 1);
  keys = [];
  for (let n = low; n <= high; n += 1) {
    const k = document.createElement("i"), x = (whites(n) - first) * w;
    k.dataset.note = n;
    k.style.left = `${isBlack(n) ? x - 0.3 * w : x}%`;
    k.style.width = `${isBlack(n) ? 0.6 * w : w}%`;
    if (isBlack(n)) k.className = "black";
    keys[n] = k;
  }
  $("keys").replaceChildren(...keys.filter(Boolean));
}
const pointers = new Map();
function move(e) {
  const hit = document.elementFromPoint(e.clientX, e.clientY), n = hit?.parentElement === $("keys") ? Number(hit.dataset.note) : null, was = pointers.get(e.pointerId);
  if (n === was) return;
  if (was) send(["noteOff", was]);
  if (n) { const box = hit.getBoundingClientRect(); send(["noteOn", n, Math.round(35 + 85 * Math.min(1, Math.max(0, (e.clientY - box.top) / box.height)))]); }
  pointers.set(e.pointerId, n);
}
function up(e) { const n = pointers.get(e.pointerId); if (n) send(["noteOff", n]); pointers.delete(e.pointerId); }
$("keys").addEventListener("pointerdown", async (e) => {
  e.preventDefault();
  if (!node) { await start(); return; }
  $("keys").setPointerCapture(e.pointerId);
  pointers.set(e.pointerId, null);
  move(e);
});
$("keys").addEventListener("pointermove", (e) => { if (pointers.has(e.pointerId)) move(e); });
$("keys").addEventListener("pointerup", up);
$("keys").addEventListener("pointercancel", up);

// ---- The tines: each is a steel rod beside its brass tone bar, longer in the bass, that swings before its pickup
const canvas = $("tines"), pen = canvas.getContext("2d");
function drawTines() {
  const ratio = devicePixelRatio || 1, width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) { canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio); }
  pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  pen.clearRect(0, 0, width, height);
  const level = new Map(notes.map(([n, , l]) => [n, l])), step = width / (high - low + 1);
  for (let n = low; n <= high; n += 1) {
    const x = (n - low + 0.5) * step, long = height * (0.8 - (0.5 * (n - 21)) / 87), l = level.get(n) ?? 0;
    const shown = l > 0 ? Math.min(1, Math.max(0, 1 + (20 * Math.log10(l)) / 60)) : 0, sway = shown * step * 0.75, tip = 8 + long;
    pen.fillStyle = "#6e5a3a";                            // the tone bar
    pen.fillRect(x - step * 0.42, 6, Math.max(1.5, step * 0.3), long * 0.82);
    if (shown) {                                          // what the eye sees of a rod that swings too fast for it
      pen.beginPath();
      pen.moveTo(x + step * 0.1, 8);
      pen.lineTo(x + step * 0.1 - sway, tip);
      pen.lineTo(x + step * 0.1 + sway, tip);
      pen.fillStyle = `rgb(56 187 168 / ${(0.25 + 0.5 * shown).toFixed(2)})`;
      pen.fill();
    }
    pen.fillStyle = shown ? "#e9fffb" : "#aab4bd";        // the tine
    pen.fillRect(x + step * 0.1 - 0.6, 8, Math.max(1.2, step * 0.11), long);
    pen.beginPath();                                      // the pickup
    pen.arc(x + step * 0.1, tip + step * 0.45 + 3, Math.max(1.6, step * 0.27), 0, 2 * Math.PI);
    pen.fillStyle = shown ? `color-mix(in srgb, #38bba8 ${Math.round(30 + 70 * shown)}%, #3a424b)` : "#3a424b";
    pen.fill();
  }
  pen.fillStyle = "#4c5660";
  pen.fillRect(0, 0, width, 8);                           // the rail that holds them
  const db = Math.max(0, 1 + (20 * Math.log10(peak + 1e-9)) / 60);
  pen.fillStyle = peak > 0.98 ? "#ff5a3c" : "#38bba8";
  pen.fillRect(0, height - 3, Math.min(1, db) * width, 3); // the level of the output, over 60 dB
}

// ---- Sound
// All the clicks made while it loads wait for the same engine.
let loading;
async function load() {
  context = new AudioContext({ latencyHint: "interactive" });
  context.onstatechange = status;
  $("status").textContent = "Loading…";
  const compile = async (name) => {
    const [bytes, json] = await Promise.all([fetch(`wasm/${name}.wasm`).then((r) => r.arrayBuffer()), fetch(`wasm/${name}.json`).then((r) => r.json())]);
    return { module: await WebAssembly.compile(bytes), json };
  };
  const [tine, cabinet] = await Promise.all([compile("tine"), compile("cabinet"), context.audioWorklet.addModule("piano-processor.js")]);
  node = new AudioWorkletNode(context, "forklift", { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { compiled: { tine, cabinet } } });
  node.onprocessorerror = () => { $("status").textContent = "The audio engine stopped: reload the page"; };
  node.port.onmessage = ({ data }) => telemetry(data);
  send(...Object.entries(settings).map(([name, x]) => ["set", name, x]), ["setRange", whole]);
  node.connect(context.destination);
}
async function start() {
  await (loading ??= load());
  await context.resume();
  status();
}
function status() {
  const on = context?.state === "running" && node;
  $("audio").textContent = on ? "Audio on" : "Start audio";
  $("audio").classList.toggle("lit", !on);
  $("status").textContent = on ? `${notes.length} ${notes.length === 1 ? "note" : "notes"}, ${context.sampleRate / 1000} kHz` : "Audio is off";
}
function telemetry(t) {
  if (t.notes.length !== notes.length) { notes = t.notes; status(); }
  ({ notes, peak } = t);
  playing = t.demo;
  $("demo").setAttribute("aria-pressed", playing);
  $("pedal").setAttribute("aria-pressed", t.pedal >= 0.5);
  const down = new Set(notes.filter(([, held]) => held).map(([n]) => n));
  keys.forEach((k, n) => k.classList.toggle("down", down.has(n)));
  requestAnimationFrame(drawTines);
}

// ---- Buttons
$("audio").addEventListener("click", () => (context?.state === "running" ? context.suspend() : start()));
$("range").addEventListener("click", () => {
  whole = !whole;
  $("range").setAttribute("aria-pressed", whole);
  send(["allOff"], ["setRange", whole]);
  drawKeys();
  drawTines();
});
$("demo").addEventListener("click", async () => { if (playing) send(["demo", null]); else { await start(); send(["demo", demo()]); } });
$("reset").addEventListener("click", () => resets.forEach((reset) => reset()));
const panic = () => { held.clear(); send(["demo", null], ["allOff"]); };
$("panic").addEventListener("click", panic);
$("pedal").addEventListener("pointerdown", (e) => { $("pedal").setPointerCapture(e.pointerId); send(["pedal", 1]); });
for (const stop of ["pointerup", "pointercancel"]) $("pedal").addEventListener(stop, () => send(["pedal", 0]));

// By position, so that AZERTY and QWERTY play the same keys
const CODES = ["KeyA", "KeyW", "KeyS", "KeyE", "KeyD", "KeyF", "KeyT", "KeyG", "KeyY", "KeyH", "KeyU", "KeyJ", "KeyK", "KeyO", "KeyL", "KeyP", "Semicolon"];
const held = new Map();
let octave = 5;
addEventListener("keydown", (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.code === "Space" && !e.target.matches("button")) { e.preventDefault(); if (!e.repeat) send(["pedal", 1]); return; }
  if (e.repeat) return;
  if (e.code === "Escape") panic();
  if (e.code === "Digit1" || e.code === "Digit2") octave = Math.min(7, Math.max(2, octave + (e.code === "Digit2" ? 1 : -1)));
  const k = CODES.indexOf(e.code);
  if (k < 0 || held.has(e.code)) return;
  held.set(e.code, 12 * octave + k);
  send(["noteOn", 12 * octave + k, 92]);
});
addEventListener("keyup", (e) => {
  if (e.code === "Space" && !e.target.matches("button")) send(["pedal", 0]);
  const n = held.get(e.code);
  if (n) { held.delete(e.code); send(["noteOff", n]); }
});
addEventListener("blur", () => { held.forEach((n) => send(["noteOff", n])); held.clear(); send(["pedal", 0]); });

let access = null;
$("midi").addEventListener("click", async () => {
  if (!navigator.requestMIDIAccess) { $("status").textContent = "This browser has no MIDI input: use Chrome, Edge or Firefox"; return; }
  try {
    access ??= await navigator.requestMIDIAccess();
  } catch (e) { $("status").textContent = `MIDI refused by the browser: ${e.message}`; return; }
  await start();
  access.onstatechange = listen;
  listen();
});
function listen() {
  const inputs = [...access.inputs.values()].filter((input) => input.state === "connected");
  for (const input of inputs) input.onmidimessage = midi;
  $("midi").textContent = `MIDI: ${inputs.length || "no"} input${inputs.length > 1 ? "s" : ""}`;
  $("midi").title = inputs.map((input) => input.name).join(", ") || "Plug in a MIDI keyboard: it will be found";
  $("midi").setAttribute("aria-pressed", inputs.length > 0);
}
function midi({ data: [state, a, b] }) {
  const kind = state & 0xf0;
  if (kind === 0x90 && b) send(["noteOn", a, b]);
  else if (kind === 0x80 || kind === 0x90) send(["noteOff", a, kind === 0x80 ? b : 0]);
  else if (kind === 0xb0 && a === 64) send(["pedal", b / 127]);
  else if (kind === 0xb0 && (a === 120 || a === 123)) send(["allOff"]);
}

drawKeys();
drawTines();
addEventListener("resize", drawTines);
