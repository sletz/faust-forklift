// The sound of a key alone, without the two other outputs of dsp/tine.dsp: what faustcheck listens to for the pitch and the clicks.
process = component("../dsp/tine.dsp") : _, !, !;
