#!/usr/bin/env python3
"""The Faust programs against the JSFX, sample by sample.

  python3 tests/parity.py RENDER_JSFX FORKLIFT.jsfx UNROUNDED.jsfx     (`make parity` prepares and passes the three)

UNROUNDED.jsfx is the copy of scripts/tap_jsfx.py, without the 16-bit arithmetic of the original. Each line gives the worst
sample of the difference against the peak of the sound, with that copy, the worst accepted, then the same with the original.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FAUSTPROBE = os.environ.get('FAUSTPROBE', 'faustprobe')
RENDER, ORIGINAL, UNROUNDED = sys.argv[1:]

SLIDERS = ['type', 'tone', 'bark', 'bell', 'hammer', 'decay', 'release', 'noise', 'spread', 'tune', 'mode', 'depth', 'rate', 'shape', 'range', 'volume']
NEUTRAL = dict(type=0, tone=64, bark=64, bell=64, hammer=64, decay=64, release=64, noise=0, spread=0, tune=0, mode=0, depth=64, rate=90, shape=0,
               range=1, volume=0)


def control(name):
    return f'nentry("{name}", {NEUTRAL[name]}, -200, 200, 0.001)'


# Three keys of the piano through its cabinet. The felt is left out: it is a noise, not the same one in the two instruments.
PROGRAM = '\n'.join([
    'fl = library("forklift.lib");',
    'mine = fl.tine[' + ' '.join(f'{n} = {control(n)};' for n in SLIDERS[:10]) + ' feltLevel = 0;];',
    'pedal = nentry("pedal", 0, 0, 1, 0.001);',
    'voice(i) = mine.voice(nentry("key%i", 60, 21, 108, 1), nentry("gain%i", 0, 0, 1, 0.001), button("gate%i"), pedal, nentry("strike%i", 0, 0, 1e9, 1), nentry("off%i", 0, 0, 1, 0.001));',
    f'process = par(i, 3, voice(i)) :> fl.cabinet({control("type")}, {control("noise")}, pedal, ' + ', '.join(control(n) for n in ('mode', 'depth', 'rate', 'shape', 'volume')) + ');', ''])


def on(at, key, velocity, slot=0):
    return at, 'on', slot, key, velocity


def off(at, key, velocity=64, slot=0):
    return at, 'off', slot, key, velocity


def pedal(at, value):
    return at, 'pedal', value


def knob(at, name, value):
    return at, 'knob', name, value


NOTE = [on(0, 60, 100), off(10240, 60)]
# title, rate, events at multiples of 32 samples (35 at 48 kHz), knobs, worst accepted against the unrounded copy
CASES = [
    ('The keys, from the bass to the treble', [
        *[(f'key {k}, velocity {v}', 44100, [on(0, k, v)], {}, -90) for k, v in ((21, 127), (28, 100), (40, 127), (47, 90), (60, 5), (60, 64), (72, 110), (84, 30), (100, 64), (108, 127))],
        ('key 60 at 48 kHz', 48000, [on(0, 60, 100)], {}, -90), ('key 60 at 96 kHz', 96000, [on(0, 60, 100)], {}, -90),
        ('key 40 at 88.2 kHz', 88200, [on(0, 40, 100)], {}, -90)]),
    ('The four instruments and the knobs', [
        *[(f'type {t}', 44100, NOTE, dict(type=t), -90) for t in range(4)],
        ('tone 0', 44100, NOTE, dict(tone=0), -90), ('tone 127', 44100, NOTE, dict(tone=127), -90),
        ('tone 100, type 3, key 35', 44100, [on(0, 35, 110)], dict(tone=100, type=3), -90), ('tone 90, type 2, key 25', 44100, [on(0, 25, 70)], dict(tone=90, type=2), -90),
        ('bark 0, key 30', 44100, [on(0, 30, 120)], dict(bark=0), -90), ('bark 127, key 36', 44100, [on(0, 36, 120)], dict(bark=127), -78),
        ('bell and hammer 127', 44100, NOTE, dict(bell=127, hammer=127), -90), ('bell and hammer 0', 44100, NOTE, dict(bell=0, hammer=0), -90),
        ('decay 0', 44100, NOTE, dict(decay=0), -90), ('decay and release 127', 44100, NOTE, dict(decay=127, release=127), -90),
        ('tune 50', 44100, NOTE, dict(tune=50), -90), ('volume -7.5 dB', 44100, NOTE, dict(volume=-7.5), -90),
        ('spread 127, key 45', 44100, [on(0, 45, 100)], dict(spread=127), -85)]),
    ('The dampers, the pedal and the second strike', [
        ('a fast release', 44100, [on(0, 60, 100), off(3200, 60, 127)], {}, -70), ('a slow release', 44100, [on(0, 35, 100), off(3200, 35, 1)], {}, -90),
        ('the pedal', 44100, [pedal(0, 127), *NOTE, pedal(16000, 0)], {}, -90), ('half a pedal', 44100, [pedal(0, 50), *NOTE, pedal(16000, 62)], {}, -90),
        ('struck again, held and released', 44100, [on(0, 60, 100), on(8000, 60, 40), off(12000, 60), on(12800, 60, 127)], {}, -90),
        ('struck again after a knob', 44100, [on(0, 60, 100), knob(8000, 'tone', 100), on(9600, 60, 40)], {}, -90),
        ('a knob under a note', 44100, [on(0, 60, 100), knob(8000, 'decay', 10)], {}, -90),
        ('three keys', 44100, [on(0, 40, 100), on(1600, 64, 90, 1), on(3200, 76, 110, 2)], dict(type=1), -90)]),
    ('The noises but the felt', [
        ('the knock', 44100, [on(0, 60, 100)], dict(type=1, noise=127), -50), ('the thud', 44100, [on(0, 60, 100), off(9600, 60)], dict(noise=127), -50),
        ('the pedal alone', 44100, [pedal(3200, 127), pedal(9600, 0)], dict(noise=100), -70)]),
    ('The vibrato', [
        *[(f'{("pan", "tremolo")[m - 1]}, shape {s}', 44100, [on(0, 60, 100)], dict(mode=m, shape=s, depth=100, rate=127), -80) for m in (1, 2) for s in (0, 40, 64, 90, 127)],
        ('pan and spread', 44100, [on(0, 45, 100)], dict(mode=1, spread=100), -70), ('tremolo at 48 kHz', 48000, [on(0, 60, 100)], dict(mode=2, depth=127, shape=127), -80)]),
]


def db(x):
    return 20 * np.log10(x + 1e-30)


def run(command):
    r = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'{command[0]}: {(r.stdout + r.stderr)[-1500:]}')


def compare(tmp, number, case):
    name, rate, events, knobs, accepted = case
    p, frames = {**NEUTRAL, **knobs}, rate // 2
    tile = 32 if rate == 44100 else int(32 * rate / 44100 + .5)
    theirs = [f'slider={i + 1}:{p[n]}' for i, n in enumerate(SLIDERS)]
    ours = [x for n in SLIDERS if n != 'range' for x in ('--set', f'{n}={p[n]}')]
    for at, what, *e in events:
        at = at // 32 * tile

        def write(*values, at=at):
            for v in values:
                ours.extend(['--at', at, v] if at else ['--set', v])
        if what == 'on':
            theirs.append(f'{at}:144:{e[1]}:{e[2]}')
            write(f'key{e[0]}={e[1]}', f'gain{e[0]}={e[2] / 127!r}', f'gate{e[0]}=1', f'strike{e[0]}={at + 1}')
        elif what == 'off':
            theirs.append(f'{at}:128:{e[1]}:{e[2]}')
            write(f'off{e[0]}={e[2] / 127!r}', f'gate{e[0]}=0')
        elif what == 'pedal':
            theirs.append(f'{at}:176:64:{e[0]}')
            write(f'pedal={e[0] / 127!r}')
        else:
            theirs.append(f'slider={SLIDERS.index(e[0]) + 1}:{e[1]}@{at}')
            write(f'{e[0]}={e[1]}')
    a, b = os.path.join(tmp, f'{number}.f64'), os.path.join(tmp, f'{number}.npy')
    run([FAUSTPROBE, '--double', '-I', os.path.join(ROOT, 'dsp'), '--sr', rate, '-n', frames, '--in', 'zero', '--quiet', '--out', b, *ours, os.path.join(tmp, 'piano.dsp')])
    y, gaps = np.load(b), []
    for jsfx in (UNROUNDED, ORIGINAL):
        run([RENDER, jsfx, a, rate, frames, *theirs])
        x = np.fromfile(a).reshape(-1, 2)
        gaps.append(db(np.abs(x - y).max() / np.abs(x).max()))
    return name, accepted, *gaps


failed = 0
with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
    with open(os.path.join(tmp, 'piano.dsp'), 'w', encoding='utf-8') as f:
        f.write(PROGRAM)
    numbered = [(i, c) for i, c in enumerate(c for _, cases in CASES for c in cases)]
    results = pool.map(lambda c: compare(tmp, *c), numbered)
    for title, cases in CASES:
        print(title)
        for _ in cases:
            name, accepted, gap, rounded = next(results)
            bad = not gap <= accepted
            failed += bad
            print(f'  {"FAIL" if bad else "ok  "} {gap:7.1f} dB (accepted {accepted})  with the original {rounded:6.1f} dB   {name}')
sys.exit(failed > 0)
