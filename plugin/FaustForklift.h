#pragma once
#include "IPlug_include_in_plug_hdr.h"
#include "PianoHost.h"
#include <atomic>

// The knobs of the piano, in its order, then the size of the keyboard
enum EParams { kType = 0, kNoise = faustforklift::Piano::Noise, kVibrato = faustforklift::Piano::Vibrato, kDepth, kRate, kShape, kVolume, kKeys, kNumParams };
static_assert(kKeys == int(faustforklift::Piano::Knobs));

class FaustForklift final : public iplug::Plugin {
public:
    // What the audio thread shows to the interface, and the only thing that it asks for besides MIDI.
    struct Display {
        std::atomic<float> level[128]{};                 // of the tine of a key
        std::atomic<bool> down[128]{};
        std::atomic<float> peak{0}, pedal{0};
        std::atomic<int> notes{0};
        std::atomic<bool> panic{false};
    };

    explicit FaustForklift(const iplug::InstanceInfo &info);
#if IPLUG_DSP
    void ProcessBlock(iplug::sample **in, iplug::sample **out, int frames) override;
    void ProcessMidiMsg(const iplug::IMidiMsg &msg) override;
    void OnReset() override;
#endif
    Display display;

private:
    faustforklift::Piano piano;
    std::array<double, kKeys> sent{};                    // the values that the piano has
    std::array<iplug::IMidiMsg, 2048> events{};
    int eventCount = 0;
};
