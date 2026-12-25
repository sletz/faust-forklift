// AudioWorklet of the page: PianoEngine in the audio thread.
import { KEYS, LOWEST, PianoEngine } from "./piano-engine.js";

registerProcessor("forklift", class extends AudioWorkletProcessor {
  constructor({ processorOptions: { compiled } }) {
    super();
    this.piano = new PianoEngine(compiled, sampleRate);
    this.wait = 0;
    this.score = null;
    this.port.onmessage = ({ data }) => {
      for (const [name, ...args] of data) {
        if (name === "demo") this.demo(args[0]);
        else this.piano[name](...args);
      }
    };
  }
  /** Plays [time, name of a method, its arguments...], sorted; null stops. */
  demo(events) {
    this.piano.allOff();
    this.score = events && { events, next: 0, time: 0 };
  }
  process(_, [out]) {
    const n = out[0].length, s = this.score;
    if (s) {
      while (s.next < s.events.length && s.events[s.next][0] <= s.time) {
        const [, name, ...args] = s.events[s.next];
        this.piano[name](...args);
        s.next += 1;
      }
      s.time += n / sampleRate;
      if (s.next === s.events.length) this.score = null;
    }
    this.piano.render(out[0], out[1] ?? out[0], n);
    if ((this.wait -= n) <= 0) {
      this.wait += sampleRate / 30;
      const { held, rings, peak, pedalValue } = this.piano, notes = [];
      for (let i = 0; i < KEYS; i += 1) if (rings[i]) notes.push([LOWEST + i, held[i], this.piano.level(LOWEST + i)]);
      this.port.postMessage({ notes, peak, pedal: pedalValue, demo: this.score !== null });
      this.piano.peak = 0;
    }
    return true;
  }
});
