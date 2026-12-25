#!/usr/bin/env python3
"""Writes a copy of ForkLift.jsfx that computes with real numbers, for the tests.

  python3 scripts/tap_jsfx.py ForkLift.jsfx COPY.jsfx

Frodhes runs on a small keyboard, and the JSFX keeps its 16-bit arithmetic: the force of the hammer, the levels and the gains
are rounded down to integers. The port does not round. With this copy, the tests tell these roundings from an error.
The tables must be beside the copy, in Dependencies/ForkLift, as they are beside the original.
"""
import re
import sys

source, copy = sys.argv[1:]
text = open(source, encoding='utf-8').read()


def replace(old, new, times=1):
    global text
    assert text.count(old) == times, (text.count(old), old)
    text = text.replace(old, new)


def unrounded(name, keep=()):
    """The function `name` without its floor() and itrunc(), but for the texts of `keep`, that find a place in a table."""
    global text
    start = text.index(f'function {name}(')
    end = text.index('\n);', start)
    body = text[start:end]
    for i, k in enumerate(keep):
        assert k in body, (name, k)
        body = body.replace(k, f'@{i}@')
    body = re.sub(r'\b(floor|itrunc)\(', '(', body)
    for i, k in enumerate(keep):
        body = body.replace(f'@{i}@', k)
    text = text[:start] + body + text[end:]


# A place in a table keeps its floor(); the fraction that goes with it is not rounded
replace('f = floor(ppos / 2) & 32767;', 'f = ppos / 2 - i * 32768;')
replace('f = floor(u / (2 ^ (TG_SH - 15))) & 32767;', 'f = u / (2 ^ (TG_SH - 15)) - i * 32768;')
replace('i = floor(ph / 4194304); f = floor(ph / 128) & 32767;', 'i = floor(ph / 4194304); f = ph / 128 - i * 32768;')
unrounded('load_pulse')
unrounded('tone_a', ['i = floor(u / (2 ^ TG_SH))'])
unrounded('tone_gain')
unrounded('v_voice', ['i = min(4, floor(u))'])
unrounded('rel_gain')
unrounded('rel_w')
unrounded('knock_strike')
unrounded('note_off')
unrounded('pedal')
unrounded('noises', ['pn_x -= floor(pn_x / TWO32) * TWO32', 'xs = floor(pn_x / 65536)', 'i = floor(kn_pos / 65536)', '(floor(kn_pos / 2) & 32767)'])
unrounded('osc_sine', ['ph -= floor(ph / TWO32) * TWO32', 'i = floor(ph / 4194304)'])
unrounded('trem_gains')
for table in ('T_TRLT', 'T_TRMK'):
    d = 'floor(tw_dpt)'
    replace(f'{table}[tw_dpt]', f'({table}[{d}] + ({table}[min(127, {d} + 1)] - {table}[{d}]) * (tw_dpt - {d}))')
replace('FRC[j] = floor(((a + floor(((bb - a) * f) / 32768)) * pamp) / 32768) * fsc;', 'FRC[j] = (((a + (((bb - a) * f) / 32768)) * pamp) / 32768) * fsc;')
replace('native ? (dl = floor((tl - gl) / 32); dr = floor((tr - gr) / 32););', '')
replace('fx_peak = floor(blk_peak * 32768);', 'fx_peak = blk_peak * 32768;')
replace('tw_lv += floor((min(32767, fx_peak) - tw_lv) / 32);', 'tw_lv += (min(32767, fx_peak) - tw_lv) / 32;')
# The place of the softest and of the hardest velocities between two points of the tables, in 256ths
replace('\ntables_load();\n', '\ntables_load();\nT_VPOSF[127] = 256;\ni = 1; loop(6, T_VPOSF[1 + i] = 256 * i / 7; T_VPOSF[120 + i] = 256 * i / 7; i += 1;);\n')
# A partial that has become weak is not stopped before the others
replace('(s[13] && !v[30] && s[11] < kill / 8)', '(0)')
# No felt: it is a noise, that the port does not draw in the same order
replace('rh_felt = T_FELT[v];', 'rh_felt = 0;')
# The gain of the lamp, from its table of 256 steps for an octave
replace('mq = e === 4096 ? 131072 : T_EXP2F[floor(e / 16)];\n  floor(mq / (2 ^ (k + 2)));', 'mq = 65536 * 2 ^ (e / 4096);\n  mq / (2 ^ (k + 2));')
replace('e = 4096 - (y & 4095);', 'e = 4096 - (y - k * 4096);')
open(copy, 'w', encoding='utf-8').write(text)
