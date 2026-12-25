#include "FaustForklift.h"
#include "IPlug_include_in_plug_src.h"
#if IPLUG_EDITOR
#include "PianoView.h"
#endif

FaustForklift::FaustForklift(const InstanceInfo &info) : iplug::Plugin(info, MakeConfig(kNumParams, 1)) {
    using P = faustforklift::Piano;
    GetParam(kType)->InitEnum("Type", 0, {"Stage", "Suitcase", "Early Felt", "Bell Dyno"});
    const auto knob = [this](int at, const char *name, int first) { GetParam(at)->InitInt(name, first, 0, 127); };
    knob(P::Tone, "Tone", 64);
    knob(P::Bark, "Bark", 64);
    knob(P::Bell, "Bell", 64);
    knob(P::Hammer, "Hammer", 64);
    knob(P::Decay, "Decay", 64);
    knob(P::Release, "Release", 64);
    knob(kNoise, "Noise", 48);
    knob(P::Spread, "Spread", 0);
    GetParam(P::Tune)->InitInt("Tune", 0, -50, 50, "ct");
    GetParam(kVibrato)->InitEnum("Vibrato", 0, {"Off", "Pan", "Tremolo"});
    knob(kDepth, "Vibrato depth", 64);
    knob(kRate, "Vibrato rate", 90);
    knob(kShape, "Vibrato shape", 0);
    GetParam(kVolume)->InitDouble("Volume", 0., -12., 12., .1, "dB");
    GetParam(kKeys)->InitEnum("Keys", 0, {"73", "88"});
#if IPLUG_EDITOR
    mMakeGraphicsFunc = [&] { return MakeGraphics(*this, PLUG_WIDTH, PLUG_HEIGHT, PLUG_FPS, GetScaleForScreen(PLUG_WIDTH, PLUG_HEIGHT)); };
    mLayoutFunc = [&](IGraphics *g) { layoutPiano(*g, *this); };
#endif
}

#if IPLUG_DSP
void FaustForklift::OnReset() {
    piano.prepare(GetSampleRate());
    sent.fill(std::nan(""));                             // all the knobs, at the next block
    eventCount = 0;
}

void FaustForklift::ProcessMidiMsg(const IMidiMsg &msg) {
    if (eventCount < int(events.size())) events[std::size_t(eventCount++)] = msg;
    else display.panic = true;
}

void FaustForklift::ProcessBlock(sample **, sample **out, int frames) {
    for (int k = 0; k < kKeys; ++k) if (const double x = GetParam(k)->Value(); x != sent[std::size_t(k)]) {
        piano.set(k, x);
        sent[std::size_t(k)] = x;
    }
    piano.setRange(GetParam(kKeys)->Int() == 1);
    if (display.panic.exchange(false)) { piano.allOff(); eventCount = 0; }
    int cursor = 0;
    for (int i = 0; i < eventCount; ++i) {
        const auto &m = events[std::size_t(i)];
        const int at = std::clamp(m.mOffset, cursor, frames);
        piano.render(out[0] + cursor, out[1] + cursor, at - cursor);
        cursor = at;
        switch (m.StatusMsg()) {
        case IMidiMsg::kNoteOn: piano.noteOn(m.NoteNumber(), m.Velocity()); break;
        case IMidiMsg::kNoteOff: piano.noteOff(m.NoteNumber(), m.Velocity()); break;
        case IMidiMsg::kControlChange:
            if (m.mData1 == 64) piano.pedal(m.mData2 / 127.);
            if (m.mData1 == 120 || m.mData1 == 123) piano.allOff();
            break;
        default: break;
        }
    }
    piano.render(out[0] + cursor, out[1] + cursor, frames - cursor);
    eventCount = 0;

    using P = faustforklift::Piano;
    int notes = 0;
    for (int n = P::lowestKey; n < P::lowestKey + P::keys; ++n) {
        display.level[n] = float(piano.level(n));
        display.down[n] = piano.held(n);
        notes += piano.rings(n);
    }
    float peak = display.peak.load() * .9f;
    for (int i = 0; i < frames; ++i) peak = std::max({peak, float(std::abs(out[0][i])), float(std::abs(out[1][i]))});
    display.peak = peak;
    display.pedal = float(piano.pedalPosition());
    display.notes = notes;
}
#endif
