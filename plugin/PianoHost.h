// The piano around the two Faust programs: each key has its tine (dsp/tine.dsp), that is computed as long as it rings, and
// their sum goes through dsp/cabinet.dsp. No voice is ever taken from a note: there is one for each key.
// web/piano-engine.js is the same in JavaScript. No allocation after the constructor.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#define FAUSTFLOAT double
#include "../generated/tine_dsp.h"
#include "../generated/cabinet_dsp.h"

namespace faustforklift {

// The controls of a Faust class, by the last part of their address.
struct Controls : UI {
    std::vector<std::pair<std::string, FAUSTFLOAT *>> all;
    void openTabBox(const char *) override {}
    void openHorizontalBox(const char *) override {}
    void openVerticalBox(const char *) override {}
    void closeBox() override {}
    void addButton(const char *n, FAUSTFLOAT *z) override { all.push_back({n, z}); }
    void addCheckButton(const char *n, FAUSTFLOAT *z) override { all.push_back({n, z}); }
    void addVerticalSlider(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addHorizontalSlider(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addNumEntry(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addHorizontalBargraph(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addVerticalBargraph(const char *n, FAUSTFLOAT *z, FAUSTFLOAT, FAUSTFLOAT) override { all.push_back({n, z}); }
    void addSoundfile(const char *, const char *, Soundfile **) override {}
    FAUSTFLOAT *find(const std::string &name) const {
        for (const auto &[n, z] : all) if (n == name) return z;
        throw std::runtime_error("no control " + name);
    }
};

class Piano {
public:
    static constexpr int lowestKey = 21, keys = 88, tile = 64;
    enum Knob { Type, Tone, Bark, Bell, Hammer, Decay, Release, Noise, Spread, Tune, Vibrato, Depth, Rate, Shape, Volume, Knobs };
    static constexpr int ofTines = Tune + 1;             // the first ones are those of the tines
    static constexpr const char *names[Knobs] = {"Type", "Tone", "Bark", "Bell", "Hammer", "Decay", "Release", "Noise", "Spread", "Tune",
                                                 "Vibrato", "Vibrato Depth", "Vibrato Rate", "Vibrato Shape", "Volume"};

    Piano() {
        for (auto &t : tines) {
            t.program = std::make_unique<tine_dsp>();
            Controls c;
            t.program->buildUserInterface(&c);
            t.key = c.find("key"); t.gain = c.find("gain"); t.gate = c.find("gate"); t.pedal = c.find("pedal");
            t.strike = c.find("strike"); t.off = c.find("off"); t.level = c.find("level");
            for (int k = 0; k < ofTines; ++k) t.knobs[std::size_t(k)] = c.find(names[k]);
        }
        Controls c;
        cabinet.buildUserInterface(&c);
        cabinetPedal = c.find("pedal");
        for (const int k : {int(Type), int(Noise), int(Vibrato), int(Depth), int(Rate), int(Shape), int(Volume)}) cabinetKnobs[std::size_t(k)] = c.find(names[k]);
    }
    // Not from the audio thread. The knobs come back to their first place: set them again.
    void prepare(double rate) {
        sampleRate = rate;
        for (int i = 0; i < keys; ++i) {
            auto &t = tines[std::size_t(i)];
            t.program->init(int(rate));
            *t.key = lowestKey + i;
            t.held = t.rings = false;
        }
        cabinet.init(int(rate));
        strikes = 0;
        pedalValue = 0;
        idle = 0;
    }
    void set(int knob, double value) {
        if (knob < ofTines) for (auto &t : tines) *t.knobs[std::size_t(knob)] = value;
        if (auto *z = cabinetKnobs[std::size_t(knob)]) *z = value;
    }
    void setRange(bool whole) { lowest = whole ? 21 : 28; highest = whole ? 108 : 100; }

    void noteOn(int note, int velocity) {
        if (velocity <= 0) { noteOff(note); return; }
        if (note < lowest || note > highest) return;
        auto &t = of(note);
        t.held = t.rings = true;
        *t.gain = std::min(1., velocity / 127.);
        *t.gate = 1;
        *t.strike = double(++strikes);
        idle = 0;
    }
    // velocity: how fast the key goes up, or 0 when the keyboard does not say it
    void noteOff(int note, int velocity = 0) {
        if (note < lowestKey || note >= lowestKey + keys || !of(note).held) return;
        auto &t = of(note);
        t.held = false;
        *t.off = velocity / 127.;
        *t.gate = 0;
    }
    void pedal(double value) {                           // the dampers press lightly from 0.33 and are clear of the tines at 0.5
        if (value == pedalValue) return;
        pedalValue = value;
        idle = 0;                                        // the dampers make a noise
        for (auto &t : tines) *t.pedal = value;
        *cabinetPedal = value;
    }
    void allOff() {
        pedal(0);
        for (int i = 0; i < keys; ++i) noteOff(lowestKey + i);
    }

    template <class Sample> void render(Sample *left, Sample *right, int frames) {
        for (int done = 0; done < frames; done += tile) {
            const int n = std::min(tile, frames - done);
            renderTile(n);
            for (int i = 0; i < n; ++i) { left[done + i] = Sample(made[0][i]); right[done + i] = Sample(made[1][i]); }
        }
    }

    bool held(int note) const { return tines[std::size_t(note - lowestKey)].held; }
    bool rings(int note) const { return tines[std::size_t(note - lowestKey)].rings; }
    double level(int note) const { return rings(note) ? *tines[std::size_t(note - lowestKey)].level : 0; }
    double pedalPosition() const { return pedalValue; }

private:
    struct Tine {
        std::unique_ptr<tine_dsp> program;
        FAUSTFLOAT *key, *gain, *gate, *pedal, *strike, *off, *level;
        std::array<FAUSTFLOAT *, ofTines> knobs{};
        bool held = false, rings = false;
    };
    std::array<Tine, keys> tines;
    cabinet_dsp cabinet;
    std::array<FAUSTFLOAT *, Knobs> cabinetKnobs{};
    FAUSTFLOAT *cabinetPedal;
    double sum[3][tile]{}, sound[3][tile]{}, made[2][tile]{};
    double sampleRate = 48000, pedalValue = 0, idle = 0;
    long long strikes = 0;
    int lowest = 28, highest = 100;

    Tine &of(int note) { return tines[std::size_t(note - lowestKey)]; }
    void renderTile(int n) {
        if (idle > 2 * sampleRate) { std::memset(made, 0, sizeof made); return; }
        std::memset(sum, 0, sizeof sum);
        bool sounding = false;
        double *heard[] = {sound[0], sound[1], sound[2]};
        for (auto &t : tines) if (t.rings) {
            sounding = true;
            t.program->compute(n, nullptr, heard);
            for (int c = 0; c < 3; ++c) for (int i = 0; i < n; ++i) sum[c][i] += sound[c][i];
            t.rings = *t.level > 0;
        }
        double *from[] = {sum[0], sum[1], sum[2]}, *to[] = {made[0], made[1]};
        cabinet.compute(n, from, to);
        double peak = 0;
        for (int i = 0; i < n; ++i) peak = std::max({peak, std::abs(made[0][i]), std::abs(made[1][i])});
        idle = sounding || peak >= 5e-6 ? 0 : idle + n;
    }
};

} // namespace faustforklift
