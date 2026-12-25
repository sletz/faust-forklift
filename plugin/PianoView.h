// The interface: the tines, one for each key, the knobs, the keyboard. The same as the page (web/app.js).
#pragma once
#include "FaustForklift.h"
#include "IControls.h"

using namespace iplug;
using namespace igraphics;

namespace look {
const IColor night{255, 17, 20, 23}, lid{255, 31, 36, 41}, well{255, 23, 27, 31}, edge{255, 58, 66, 75}, steel{255, 170, 180, 189}, paper{255, 238, 241, 243},
    glow{255, 56, 187, 168}, quiet{255, 143, 154, 165}, ink{255, 26, 30, 34}, pressed{255, 166, 224, 215}, pressedBlack{255, 31, 132, 117}, brass{255, 110, 90, 58},
    rail{255, 76, 86, 96}, felt{255, 29, 111, 100};
constexpr float margin = 14, tinesTop = 50, tinesBottom = 186, buttonsTop = 196, groupsTop = 240, groupsBottom = 338, knob = 62, pad = 10;
// The three groups of knobs, from the left
constexpr float tinesLeft = margin, caseLeft = tinesLeft + 7 * knob + 2 * pad + 26, vibratoLeft = caseLeft + 3 * knob + 2 * pad + 26, modes = 174;
inline IText label(float size, const IColor &color, EAlign align = EAlign::Center) { return IText(size, color, "Roboto-Regular", align, EVAlign::Middle); }
}

class PianoView final : public IControl {
public:
    PianoView(const IRECT &r, FaustForklift &p) : IControl(r), plug(p) { mDblAsSingleClick = true; }
    bool IsDirty() override { return true; }             // the tines move by themselves

    void Draw(IGraphics &g) override {
        using namespace look;
        hits.clear();
        keys.clear();
        g.FillRect(night, mRECT);
        g.DrawText(label(22, paper, EAlign::Near), "Faust Forklift", {margin, 8, 180, 42});
        g.DrawText(label(12, quiet, EAlign::Near), "version " PLUG_VERSION_STR, {154, 11, 280, 43});
        const int notes = plug.display.notes;
        g.DrawText(label(13, quiet, EAlign::Far), (std::to_string(notes) + (notes == 1 ? " note" : " notes")).c_str(), {mRECT.R - 260, 8, mRECT.R - margin - 90, 42});
        button(g, {mRECT.R - margin - 76, 9, mRECT.R - margin, 41}, "GitHub", false, [this] { GetUI()->OpenURL(PLUG_URL_STR); });
        const bool whole = plug.GetParam(kKeys)->Int() == 1;
        const int low = whole ? 21 : 28, high = whole ? 108 : 100;
        tines(g, low, high);
        choice(g, margin, buttonsTop, 32, {{"Stage", 72}, {"Suitcase", 88}, {"Early Felt", 92}, {"Bell Dyno", 92}}, kType);
        const float right = mRECT.R - margin;
        button(g, {right - 214, buttonsTop, right - 142, buttonsTop + 32}, "88 keys", whole, [this] { plug.display.panic = true; choose(kKeys, 1 - plug.GetParam(kKeys)->Int()); });
        button(g, {right - 134, buttonsTop, right - 72, buttonsTop + 32}, "Pedal", plug.display.pedal >= .5f, [this] { pedal(true); });
        button(g, {right - 64, buttonsTop, right, buttonsTop + 32}, "Panic", false, [this] { plug.display.panic = true; });
        group(g, "Tines", tinesLeft, 7 * knob);
        group(g, "Case", caseLeft, 3 * knob);
        group(g, "Vibrato", vibratoLeft, modes + 3 * knob);
        choice(g, vibratoLeft + pad, (groupsTop + groupsBottom) / 2 - 14, 30, {{"Off", 42}, {"Pan", 46}, {"Tremolo", 74}}, kVibrato);
        keyboard(g, {margin, groupsBottom + 14, right, mRECT.B - margin}, low, high);
    }

    void OnMouseDown(float x, float y, const IMouseMod &) override {
        if (press(x, y)) return;
        for (const auto &h : hits) if (h.rect.Contains(x, y)) { const auto action = h.action; action(); return; }
    }
    void OnMouseDrag(float x, float y, float, float, const IMouseMod &) override { if (held >= 0) press(x, y); }
    void OnMouseUp(float, float, const IMouseMod &) override { lift(); if (pedalHeld) pedal(false); }

private:
    struct Hit { IRECT rect; std::function<void()> action; };
    struct Key { IRECT rect; int note; bool black; };
    FaustForklift &plug;
    std::vector<Hit> hits;
    std::vector<Key> keys;
    int held = -1;
    bool pedalHeld = false;

    static bool black(int note) { const int k = note % 12; return k == 1 || k == 3 || k == 6 || k == 8 || k == 10; }
    void send(void (*make)(IMidiMsg &, int, int), int a, int b) { IMidiMsg m; make(m, a, b); plug.SendMidiMsgFromUI(m); }
    void lift() {
        if (held >= 0) send([](IMidiMsg &m, int n, int) { m.MakeNoteOffMsg(n, 0); }, held, 0);
        held = -1;
    }
    bool press(float x, float y) {
        const Key *found = nullptr;
        for (const auto &k : keys) if (k.rect.Contains(x, y) && (!found || k.black)) found = &k;
        if (!found) { lift(); return false; }
        if (held != found->note) {
            lift();
            held = found->note;                          // the lower the pointer, the harder the strike
            send([](IMidiMsg &m, int n, int v) { m.MakeNoteOnMsg(n, v, 0); }, held, int(35 + 85 * std::clamp((y - found->rect.T) / found->rect.H(), 0.f, 1.f)));
        }
        return true;
    }
    void pedal(bool on) {
        pedalHeld = on;
        send([](IMidiMsg &m, int, int v) { m.MakeControlChangeMsg(IMidiMsg::kSustainOnOff, v, 0); }, 0, on ? 1 : 0);
    }
    void choose(int param, int value) {
        plug.BeginInformHostOfParamChangeFromUI(param);
        plug.SendParameterValueFromUI(param, plug.GetParam(param)->ToNormalized(value));
        plug.EndInformHostOfParamChangeFromUI(param);
    }
    void button(IGraphics &g, IRECT r, const char *text, bool on, std::function<void()> action) {
        using namespace look;
        g.FillRoundRect(on ? glow : lid, r, 6);
        g.DrawRoundRect(on ? glow : edge, r, 6);
        g.DrawText(label(14, on ? night : paper), text, r);
        hits.push_back({r, std::move(action)});
    }
    void choice(IGraphics &g, float x, float y, float height, std::initializer_list<std::pair<const char *, int>> items, int param) {
        int value = 0;
        for (const auto &[text, width] : items) {
            button(g, {x, y, x + width, y + height}, text, plug.GetParam(param)->Int() == value, [this, param, value] { choose(param, value); });
            x += width + 4;
            ++value;
        }
    }
    void group(IGraphics &g, const char *name, float x, float width) {
        using namespace look;
        g.DrawRoundRect(edge, {x, groupsTop, x + width + 2 * pad, groupsBottom}, 8);
        const float w = 8 + 6.5f * float(std::strlen(name));
        g.FillRect(night, {x + 10, groupsTop - 6, x + 14 + w, groupsTop + 6});
        g.DrawText(label(12, quiet, EAlign::Near), name, {x + 14, groupsTop - 8, x + 90, groupsTop + 8});
    }

    // A steel rod beside its brass tone bar, longer in the bass, that swings before its pickup, on a scale of 60 dB.
    void tines(IGraphics &g, int low, int high) {
        using namespace look;
        const IRECT r{margin, tinesTop, mRECT.R - margin, tinesBottom};
        g.FillRoundRect(well, r, 6);
        const float step = r.W() / float(high - low + 1), height = r.H();
        for (int n = low; n <= high; ++n) {
            const float x = r.L + (n - low + .5f) * step, length = height * (.8f - .5f * (n - 21) / 87.f), level = plug.display.level[n], rod = x + step * .1f;
            const float shown = level > 0 ? std::clamp(1.f + std::log10(level) / 3.f, 0.f, 1.f) : 0.f, sway = shown * step * .75f, tip = r.T + 8 + length;
            g.FillRect(brass, {x - step * .42f, r.T + 6, x - step * .12f, r.T + 6 + .82f * length});
            if (shown > 0) g.FillTriangle(glow.WithOpacity(.25f + .5f * shown), rod, r.T + 8, rod - sway, tip, rod + sway, tip);
            g.FillRect(shown > 0 ? COLOR_WHITE : steel, {rod - .7f, r.T + 8, rod + .7f, tip});
            g.FillCircle(shown > 0 ? IColor::LinearInterpolateBetween(edge, glow, .3f + .7f * shown) : edge, rod, tip + step * .45f + 3, step * .27f);
        }
        g.FillRect(rail, {r.L, r.T, r.R, r.T + 8});     // that holds them
        const float peak = plug.display.peak, db = std::clamp(1.f + std::log10(peak + 1e-9f) / 3.f, 0.f, 1.f);
        g.FillRect(peak > .98f ? COLOR_RED : glow, {r.L, r.B - 3, r.L + db * r.W(), r.B});
    }

    void keyboard(IGraphics &g, IRECT r, int low, int high) {
        using namespace look;
        int whites = 0;
        for (int n = low; n <= high; ++n) whites += !black(n);
        const float w = r.W() / float(whites);
        for (int pass = 0; pass < 2; ++pass) {
            int position = 0;
            for (int n = low; n <= high; ++n) {
                const bool b = black(n), down = plug.display.down[n];
                if (b == (pass == 1)) {
                    const IRECT k = b ? IRECT(r.L + position * w - .3f * w, r.T, r.L + position * w + .3f * w, r.T + .62f * r.H())
                                      : IRECT(r.L + position * w + .5f, r.T, r.L + (position + 1) * w - .5f, r.B);
                    g.FillRoundRect(down ? (b ? pressedBlack : pressed) : b ? ink : paper, k, 3);
                    keys.push_back({k, n, b});
                }
                position += !b;
            }
        }
        g.FillRect(felt, {r.L, r.T - 4, r.R, r.T});
    }
};

inline void layoutPiano(IGraphics &g, FaustForklift &plug) {
    using namespace look;
    using P = faustforklift::Piano;
    g.LoadFont("Roboto-Regular", ROBOTO_FN);
    g.AttachCornerResizer(EUIResizerMode::Scale, false);
    g.AttachPanelBackground(night);
    g.EnableMouseOver(true);
    g.AttachControl(new PianoView({0, 0, PLUG_WIDTH, PLUG_HEIGHT}, plug));
    const IVStyle style = DEFAULT_STYLE.WithColor(kBG, COLOR_TRANSPARENT).WithColor(kFG, lid).WithColor(kPR, glow).WithColor(kFR, steel).WithColor(kHL, IColor(60, 255, 255, 255))
        .WithColor(kSH, IColor(90, 0, 0, 0)).WithColor(kX1, glow).WithDrawShadows(false).WithLabelText(label(13, paper).WithVAlign(EVAlign::Top)).WithValueText(label(12, quiet).WithVAlign(EVAlign::Bottom));
    const auto row = [&](float left, std::initializer_list<std::pair<int, const char *>> knobs) {
        for (const auto &[param, name] : knobs) {
            g.AttachControl(new IVKnobControl({left, groupsTop + 9, left + knob, groupsBottom - 5}, param, name, style));
            left += knob;
        }
    };
    row(tinesLeft + pad, {{P::Tone, "Tone"}, {P::Bark, "Bark"}, {P::Bell, "Bell"}, {P::Hammer, "Hammer"}, {P::Decay, "Decay"}, {P::Release, "Release"}, {P::Tune, "Tune"}});
    row(caseLeft + pad, {{P::Noise, "Noise"}, {P::Spread, "Spread"}, {P::Volume, "Volume"}});
    row(vibratoLeft + pad + modes, {{P::Depth, "Depth"}, {P::Rate, "Rate"}, {P::Shape, "Shape"}});
}
