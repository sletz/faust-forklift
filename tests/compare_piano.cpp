// The engine of the plugin against the JSFX, on the passage of tests/web_parity.mjs.
//   compare_piano jsfx.f64 WORST_DB RATE FRAMES slider=N:VALUE... FRAME:STATUS:D1:D2...      the arguments of tests/render_jsfx.cpp
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include "../plugin/PianoHost.h"

int main(int argc, char **argv) {
    using faustforklift::Piano;
    const double worst = std::atof(argv[2]);
    const int rate = std::atoi(argv[3]), frames = std::atoi(argv[4]), block = 64;
    std::vector<double> theirs(2 * std::size_t(frames), 0.), left(std::size_t(frames), 0.), right(left);
    std::FILE *f = std::fopen(argv[1], "rb");
    if (!f || std::fread(theirs.data(), 8, theirs.size(), f) != theirs.size()) return std::fprintf(stderr, "cannot read %s\n", argv[1]), 2;
    std::fclose(f);
    auto piano = std::make_unique<Piano>();
    piano->prepare(rate);
    int next = 5, most = 0;
    // The sliders of the JSFX are numbered from 1; the fifteenth is the range of the keyboard.
    for (; next < argc; ++next) {
        int slider;
        double value;
        if (std::sscanf(argv[next], "slider=%d:%lf", &slider, &value) != 2) break;
        if (slider == 15) piano->setRange(value > 0); else piano->set(slider == 16 ? int(Piano::Volume) : slider - 1, value);
    }
    const auto start = std::chrono::steady_clock::now();
    for (int t = 0; t < frames; t += block) {
        for (int at, status, a, b; next < argc && std::sscanf(argv[next], "%d:%d:%d:%d", &at, &status, &a, &b) == 4 && at <= t; ++next) {
            if (status == 0x90) piano->noteOn(a, b); else if (status == 0x80) piano->noteOff(a, b); else piano->pedal(b / 127.);
        }
        piano->render(left.data() + t, right.data() + t, block);
        int now = 0;
        for (int n = Piano::lowestKey; n < Piano::lowestKey + Piano::keys; ++n) now += piano->rings(n);
        most = std::max(most, now);
    }
    const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    double gap = 0, peak = 0, difference = 0, energy = 0;
    for (std::size_t i = 0; i < theirs.size(); ++i) {
        const double x = theirs[i], d = x - (i % 2 ? right : left)[i / 2];
        gap = std::max(gap, std::abs(d)); peak = std::max(peak, std::abs(x)); difference += d * d; energy += x * x;
    }
    const double db = 20 * std::log10(gap / peak);
    std::printf("the plugin against the JSFX: worst difference %.1f dB under the peak (rms %.1f dB), up to %d of %d tines, %.0f %% of real time\n",
                db, 10 * std::log10(difference / energy), most, Piano::keys, 100 * seconds * rate / frames);
    return db <= worst ? 0 : 1;
}
