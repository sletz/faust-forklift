declare name "Fork Lift tine";
declare author "Grame, after Frodhes by Leonardo Mirabal and its JSFX port by chmaha";
declare license "GPL-3.0-only";
declare version "0.5.0";

// One tine of the piano and its pickup, before the cabinet: the program that the page and the plugin run for each key.
fl = library("forklift.lib");

key = hslider("key", 60, 21, 108, 1);
velocity = hslider("gain", 0.8, 0, 1, 0.001);
gate = button("gate");
pedal = hslider("pedal[midi:ctrl 64]", 0, 0, 1, 0.01);
strike = nentry("strike", 0, 0, 1e9, 1);
off = hslider("off", 0, 0, 1, 0.001);
level = hbargraph("level", 0, 1);

mine = fl.tine[
  type = nentry("[0]Type[style:menu{'Stage':0;'Suitcase':1;'Early Felt':2;'Bell Dyno':3}]", 0, 0, 3, 1);
  tone = hslider("[1]Tone", 64, 0, 127, 1);
  bark = hslider("[2]Bark", 64, 0, 127, 1);
  bell = hslider("[3]Bell", 64, 0, 127, 1);
  hammer = hslider("[4]Hammer", 64, 0, 127, 1);
  decay = hslider("[5]Decay", 64, 0, 127, 1);
  release = hslider("[6]Release", 64, 0, 127, 1);
  noise = hslider("[7]Noise", 48, 0, 127, 1);
  spread = hslider("[8]Spread", 0, 0, 127, 1);
  tune = hslider("[9]Tune[unit:cent]", 0, -50, 50, 1);
];
process = mine.voice(key, velocity, gate, pedal, strike, off) : _, _, (_ <: attach(_, level));
