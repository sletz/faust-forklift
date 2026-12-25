#!/usr/bin/env python3
"""Writes dsp/forklifttables.lib from forklift_tables.txt, the tables of the JSFX (Plugin Ports/Dependencies/ForkLift).

  python3 scripts/gen_tables.py forklift_tables.txt > dsp/forklifttables.lib

The JSFX has 64 790 numbers, in the fixed point of a small keyboard. dsp/forklift.lib computes what has a formula: the flux
of the pickup, the knobs, the tuning, the filters, the vibrato. What is left was computed by the simulations of Frodhes: the
shapes of the blows of the hammer, and for each key the partials of its tine and how hard it is struck. The numbers are
written in physical units.
"""
import math
import sys

RATE = 44100
values = [float(x) for x in open(sys.argv[1], encoding='ascii').read().replace(',', ' ').split()]
position = 0


def take(n):
    global position
    position += n
    return values[position - n:position]


def rows(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def text(x, digits=8):
    s = f'{x:.{digits}g}'
    return s if any(c in s for c in '.e') else s + '.0'


def waveform(name, numbers, write=text):
    lines, line = [], ''
    for x in numbers:
        item = write(x) + ','
        if len(line) + len(item) > 124:
            lines.append(line)
            line = ''
        line += item
    lines.append(line.rstrip(','))
    return f'{name} = waveform {{\n' + '\n'.join('  ' + l for l in lines) + '\n};'


magic, first, KEYS, MODES, LAYERS, POINTS, FLUX, ANCHORS, TONES = (int(x) for x in take(9))
assert (magic, first, KEYS, MODES, LAYERS, POINTS, ANCHORS, TONES) == (20261103, 21, 88, 5, 8, 64, 10, 67)
keys = rows(take(KEYS * 40), 40)
pulses = rows(take(KEYS * LAYERS * (POINTS + 2)), POINTS + 2)
speed0, speeds, forces = take(KEYS), rows(take(KEYS * ANCHORS), ANCHORS), rows(take(KEYS * ANCHORS), ANCHORS)
take(4 * 128 + 4 * (FLUX + 1))                           # where a velocity falls in the tables; the flux of the pickup
tones = take(16 * TONES)
take(4 + 24 + 8 + 20 + 40 + 10 * 128 + 101)              # the voicings, the filters and the knobs
hardening = take(27)
take(1025 + 3 * 128 + 256)                               # the vibrato
assert take(1) == [-999999] and position == len(values)
assert all(p[POINTS:] == [0, 0] for p in pulses) and all(not any(k[28:35]) for k in keys)

ONE = 2 ** 30


def partial(k, m):
    """Ratio to the first partial, time to fall by 60 dB alone and under the damper, and what the hammer gives it."""
    _, _, turn, loss, damped, _, push = keys[k][7 * m:7 * m + 7]
    if turn == 0 or (m == 1 and 29 <= k + first <= 39):   # the engine leaves the bar of these keys out
        return 1, 1, 1, 0
    t60 = lambda d: 3 * math.log(10) / (-0.5 * math.log1p(-d / ONE) * RATE)
    return turn / keys[k][2], t60(loss), t60(damped), push / ONE


partials = [[partial(k, m) for m in range(4)] for k in range(KEYS)]
column = lambda i: [partials[k][m][i] for k in range(KEYS) for m in range(4)]

print(f'''// The tables of forklift.lib, written by scripts/gen_tables.py: do not edit.
//
// `shape`: the force of the hammer on the tine during its contact, {POINTS} points and a zero, in parts of 32767, for each of the
// {LAYERS} velocities 8, 24, ... 120 and each of the {KEYS} keys from {first}.
// `haste`: how many contacts would fit in a second, and `force`: the largest force, for the velocities 1, 8, 24, ... 120, 127.
// `ratio`, `ring`, `stopped`, `push`: for the four partials of a key, their frequency against the one of the first, how long
// they take to fall by 60 dB (s) alone and under the damper, and what they take from the hammer.
// `output`: the level of a key. `hardening`: how a large swing raises the pitch of the keys {first} to {first + 26}.
// `offAxis`: how the fundamental falls when the pickup comes in front of the tine, from -0.5625 gap by steps of 1/128, for
// a soft and a hard note, for the four voicings, for the two distances of the pickup.
declare name "Tables of the Fork Lift library";
declare author "Grame, after Frodhes by Leonardo Mirabal and its JSFX port by chmaha";
declare license "GPL-3.0-only";
''')
print(waveform('shape', [x for p in pulses for x in p[:POINTS + 1]], lambda x: str(int(x))))
print(waveform('haste', [(a + b) * 16 / 65536 * RATE / POINTS for a, row in zip(speed0, speeds) for b in row], lambda x: text(x, 7)))
print(waveform('force', [x / 32768 for row in forces for x in row]))
for i, name in enumerate(('ratio', 'ring', 'stopped', 'push')):
    print(waveform(name, column(i)))
print(waveform('output', [k[36] / 65536 for k in keys]))
print(waveform('hardening', [x / 65536 for x in hardening]))
print(waveform('offAxis', [x / 32767 for x in tones], lambda x: text(x, 6)))
