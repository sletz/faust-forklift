declare name "Forklift";
declare author "Grame, after Frodhes by Leonardo Mirabal and its JSFX port by chmaha";
declare license "GPL-3.0-only";
declare version "0.5.0";
declare options "[midi:on][nvoices:32]";

// The whole instrument for Faust's polyphonic architectures: `process` is a voice, `effect` is what all of them go through.
fl = library("forklift.lib");

key = hslider("key", 60, 21, 108, 1);
velocity = hslider("gain", 0.8, 0, 1, 0.001);
gate = button("gate");
pedal = hslider("[99]Pedal[midi:ctrl 64]", 0, 0, 1, 0.01);
type = nentry("[0]Type[style:menu{'Stage':0;'Suitcase':1;'Early Felt':2;'Bell Dyno':3}]", 0, 0, 3, 1);
noise = hslider("[8]Noise", 48, 0, 127, 1);

process = fl.tine[
  type = type;
  tone = hslider("[1]Tone", 64, 0, 127, 1);
  bark = hslider("[2]Bark", 64, 0, 127, 1);
  bell = hslider("[3]Bell", 64, 0, 127, 1);
  hammer = hslider("[4]Hammer", 64, 0, 127, 1);
  decay = hslider("[5]Decay", 64, 0, 127, 1);
  release = hslider("[6]Release", 64, 0, 127, 1);
  tune = hslider("[7]Tune[unit:cent]", 0, -50, 50, 1);
  noise = noise;
  spread = hslider("[9]Spread", 0, 0, 127, 1);
].voice(key, velocity, gate, pedal, 0, 0);
effect = fl.cabinet(type, noise, pedal, mode, depth, rate, shape, volume) with {
  mode = nentry("[A]Vibrato[style:menu{'Off':0;'Pan':1;'Tremolo':2}]", 0, 0, 2, 1);
  depth = hslider("[B]Vibrato Depth", 64, 0, 127, 1);
  rate = hslider("[C]Vibrato Rate", 90, 0, 127, 1);
  shape = hslider("[D]Vibrato Shape", 0, 0, 127, 1);
  volume = hslider("[E]Volume[unit:dB]", 0, -12, 12, 0.1);
};
