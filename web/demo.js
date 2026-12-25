// The demo of the page: nine bars written for it, with the pedal. [time, method of PianoEngine, arguments...]
const BEAT = 60 / 72;
// The bass, the chord of the left hand, the figure of the right hand in eighths (0: a rest)
const BARS = [[39, [55, 62, 65], [70, 74, 77, 79, 0, 77, 74, 70]], [36, [58, 62, 63], [67, 70, 74, 79, 0, 77, 75, 74]], [41, [56, 60, 63], [67, 72, 75, 80, 0, 79, 77, 75]],
  [34, [56, 60, 63], [67, 70, 72, 75, 0, 74, 72, 70]], [43, [58, 62, 65], [69, 74, 77, 82, 0, 81, 77, 74]], [36, [58, 61, 64], [70, 73, 76, 79, 0, 82, 79, 76]],
  [44, [55, 60, 63], [70, 72, 75, 79, 0, 84, 82, 79]], [46, [56, 60, 62], [67, 70, 74, 80, 0, 79, 74, 70]], [39, [55, 58, 65], [70, 72, 77, 79, 82, 84, 89, 91]]];

export function demo() {
  const events = [], note = (t, d, key, velocity) => events.push([t * BEAT, "noteOn", key, velocity], [(t + d) * BEAT, "noteOff", key, 64]);
  BARS.forEach(([bass, chord, figure], bar) => {
    const t = 4 * bar, last = bar === BARS.length - 1;
    events.push([(t + 0.1) * BEAT, "pedal", 1], [(t + (last ? 9 : 3.94)) * BEAT, "pedal", 0]);
    note(t, last ? 6 : 1.8, bass, 88);
    if (!last) note(t + 2.5, 1.3, bass + (bar % 2 ? 12 : 7), 60);
    chord.forEach((key, i) => {
      note(t + 0.03 * i, last ? 6 : 1.4, key, 54 + 4 * i);
      if (!last) note(t + 2 + 0.02 * i, 0.4, key, 44 + 4 * i);
    });
    // The bars rise to the sixth one, where the tines bark
    figure.forEach((key, i) => { if (key) note(t + 0.5 * i + (i % 2 ? 0.06 : 0), last ? 2 : 0.45, key, Math.min(118, 62 + 7 * Math.min(bar, 10 - bar) + ((i * 11) % 23))); });
  });
  return events.sort((a, b) => a[0] - b[0] || (a[1] === "noteOff" ? -1 : 0) - (b[1] === "noteOff" ? -1 : 0));
}
