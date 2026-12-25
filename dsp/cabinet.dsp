declare name "Fork Lift cabinet";
declare author "Grame, after Frodhes by Leonardo Mirabal and its JSFX port by chmaha";
declare license "GPL-3.0-only";
declare version "0.5.0";

// What the tines go through together: the noise of the pedal, the coil, the amplifier, the vibrato and the volume.
fl = library("forklift.lib");

type = nentry("[0]Type[style:menu{'Stage':0;'Suitcase':1;'Early Felt':2;'Bell Dyno':3}]", 0, 0, 3, 1);
noise = hslider("[1]Noise", 48, 0, 127, 1);
pedal = hslider("[2]pedal[midi:ctrl 64]", 0, 0, 1, 0.01);
mode = nentry("[3]Vibrato[style:menu{'Off':0;'Pan':1;'Tremolo':2}]", 0, 0, 2, 1);
depth = hslider("[4]Vibrato Depth", 64, 0, 127, 1);
rate = hslider("[5]Vibrato Rate", 90, 0, 127, 1);
shape = hslider("[6]Vibrato Shape", 0, 0, 127, 1);
volume = hslider("[7]Volume[unit:dB]", 0, -12, 12, 0.1);

process = fl.cabinet(type, noise, pedal, mode, depth, rate, shape, volume);
