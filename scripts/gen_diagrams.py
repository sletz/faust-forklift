#!/usr/bin/env python3
"""The diagrams of the documentation of forklift.lib, docs/images/forklift-{model,tine,vibrato,library}.svg, in the style of
those of faust-wurli. `make diagrams` writes them. The curves are the ones of the library, computed by faustprobe."""
import os
import re
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/images'
LIGHT = dict(page='#ffffff', edge='#d0d7de', ink='#24292f', quiet='#57606a', key='#0b7a6b', box='#ffffff', line='#6e7781',
             b1='#fdf0e2', b2='#e2f3f0', b3='#e6eff9', b4='#f0ebf7', steel='#9aa5af', brass='#d9a94a', felt='#c9b8a2', glow='#bfe6df')
DARK = dict(page='#0d1117', edge='#30363d', ink='#e6edf3', quiet='#9da7b1', key='#4fd1bd', box='#161b22', line='#6e7681',
            b1='#33241a', b2='#12302c', b3='#172536', b4='#271f36', steel='#8c96a0', brass='#c9973a', felt='#8a7965', glow='#1d5a51')


def style():
    def colors(c):
        return f'''
    .page {{ fill: {c['page']}; stroke: {c['edge']} }}
    text {{ fill: {c['ink']} }}
    .quiet, .rate, .l, .f {{ fill: {c['quiet']} }}
    .k {{ fill: {c['key']} }}
    .b1 {{ fill: {c['b1']} }} .b2 {{ fill: {c['b2']} }} .b3 {{ fill: {c['b3']} }} .b4 {{ fill: {c['b4']} }}
    .box {{ fill: {c['box']}; stroke: {c['line']} }}
    .key {{ stroke: {c['ink']} }}
    .s, .w, .o {{ stroke: {c['ink']} }}
    .c, .cell {{ stroke: {c['key']} }}
    .thin {{ stroke: {c['quiet']} }}
    .is {{ fill: {c['ink']} }} .ic {{ fill: {c['key']} }}
    .steel {{ fill: {c['steel']}; stroke: {c['ink']} }} .brass {{ fill: {c['brass']}; stroke: {c['ink']} }}
    .felt {{ fill: {c['felt']}; stroke: {c['ink']} }} .ghost {{ stroke: {c['key']} }} .glow {{ fill: {c['glow']} }}
    .on {{ fill: #24292f; font-weight: bold }}'''
    return f'''  <style>
    text {{ font-size: 13px }}
    .bt {{ font-size: 16px; font-weight: bold }}
    .t {{ font-size: 14.5px; font-weight: bold }}
    .rate {{ font-style: italic }}
    .l {{ font-size: 12px }}
    .k, .f {{ font-family: Menlo, Consolas, monospace; font-size: 11.5px }}
    .k {{ font-weight: bold }}
    .box {{ stroke-width: 1.2 }}
    .key {{ stroke-width: 2.2 }}
    .s {{ fill: none; stroke-width: 1.8 }}
    .w, .cell, .o {{ fill: none; stroke-width: 1.7; stroke-linejoin: round; stroke-linecap: round }}
    .o {{ stroke-width: 2.8 }}
    .c {{ fill: none; stroke-width: 1.6; stroke-dasharray: 5 4 }}
    .thin {{ fill: none; stroke-width: 1 }}
    .steel, .brass, .felt {{ stroke-width: 1.2 }}
    .ghost {{ fill: none; stroke-width: 1.4; stroke-dasharray: 5 4 }}{colors(LIGHT)}
    @media (prefers-color-scheme: dark) {{{colors(DARK)}
    }}
  </style>
  <defs>
    <marker id="s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="is"/></marker>
    <marker id="c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="ic"/></marker>
  </defs>'''


class Drawing:
    def __init__(self, height, title, desc):
        self.out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" font-family="Helvetica, Arial, sans-serif" '
                    'role="img" aria-labelledby="title desc">', f'  <title id="title">{title}</title>', f'  <desc id="desc">{desc}</desc>', style(),
                    f'  <rect x="0.5" y="0.5" width="999" height="{height - 1}" rx="12" class="page"/>']
        self.head, self.bands = len(self.out), []   # the bands are drawn first, under the arrows

    def add(self, s):
        self.out.append('  ' + s)

    def text(self, x, y, s, cls='', anchor='middle'):
        self.add(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>')

    def band(self, y, h, n, title, rate=''):
        self.bands.append(f'  <rect x="10" y="{y}" width="980" height="{h}" rx="10" class="b{n}"/>')
        self.text(34, y + 24, title, 'bt', 'start')
        if rate:
            self.text(974, y + 24, rate, 'rate', 'end')

    def box(self, x, y, w, h, title, *lines, key=False):
        """A line is plain text, k:fields or f:names of the library."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" class="box{" key" if key else ""}"/>')
        at = y + h / 2 - (len(lines) * 17) / 2 + 5
        self.text(x + w / 2, at, title, 't')
        for i, line in enumerate(lines):
            m = re.match(r'([kf]):(.*)', line)
            self.text(x + w / 2, at + 18 + 17 * i, m[2] if m else line, m[1] if m else 'd')

    def path(self, d, cls, marker=''):
        self.add(f'<path d="{d}" class="{cls}"{marker}/>')

    def arrow(self, *points, kind='s', head=True):
        self.path('M' + ' L'.join(f'{x} {y}' for x, y in points), kind, f' marker-end="url(#{kind})"' if head else '')

    def dot(self, x, y, cls='is'):
        self.add(f'<circle cx="{x}" cy="{y}" r="3.2" class="{cls}"/>')

    def legend(self, y, *items):
        x = 34
        for kind, name, meaning in items:
            if kind in 'sc':
                self.arrow((x, y - 4), (x + 36, y - 4), kind=kind)
                x += 44
            else:
                self.text(x, y, name, kind, 'start')
                x += round(len(name) * 7 + 9)
            self.text(x, y, meaning, 'd', 'start')
            x += round(len(meaning) * 6.4 + 26)

    def save(self, name):
        (DOCS / name).write_text('\n'.join(self.out[:self.head] + self.bands + self.out[self.head:]) + '\n</svg>\n', encoding='utf-8')


def curves(frames, *expressions):
    """The values of expressions of the library, one list for each output."""
    command = [os.environ.get('FAUSTPROBE', 'faustprobe'), '--double', '-I', str(ROOT / 'dsp'), '--sr', '44100', '--in', 'zero', '-n', str(frames)]
    for e in expressions:
        command += ['--eval', e]
    done = subprocess.run(command + [str(ROOT / 'dsp/forklift.lib')], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(done.stderr)
    rows = [[float(x) for x in line.split(',')[1:]] for line in done.stdout.splitlines() if re.match(r'\d+,', line)]
    return [list(c) for c in zip(*rows)]


def plot(points, x, y):
    return 'M' + ' L'.join(f'{x(a):.1f} {y(b):.1f}' for a, b in points)


def model():
    d = Drawing(884, 'The structure of the instrument of forklift.lib',
                'What a strike sets is computed once: the partials and their losses, the hammer, the place of the pickup and the level. For each note, the '
                'blow of the hammer moves four partials, and the pickup hears the flux change. The sum of the notes goes through the coil and the amplifier, '
                'the vibrato and the volume.')
    d.band(10, 292, 1, 'What a strike sets', 'in ondemand, once for each strike')
    d.box(34, 46, 214, 104, 'Key', 'from 21 to 108')
    d.box(292, 46, 214, 104, 'Partials', 'the tine, its tone bar', 'k:frequency, ratio, tune', 'k:push, bell', key=True)
    d.box(550, 46, 196, 104, 'Losses', 'alone, and under the damper', 'k:ring, decay', 'k:stopped, release')
    d.box(790, 46, 184, 104, 'Pickup', 'its distance and its place', 'k:far, rest, away', 'k:tone')
    d.box(34, 184, 214, 104, 'Velocity', 'read at the strike')
    d.box(292, 184, 214, 104, 'Hammer', 'its force and its time', 'k:force, haste', 'k:hammer')
    d.box(550, 184, 424, 104, 'Swing and level', 'a wide swing goes past the pole; the keyboard stays even', 'k:swing, bark', 'k:output')
    d.arrow((141, 150), (141, 167), (882, 167), (882, 150), kind='c')
    d.arrow((141, 184), (141, 167), head=False, kind='c')
    for x in (399, 648):
        d.arrow((x, 167), (x, 150), kind='c')
    for x in (399, 762):
        d.arrow((x, 167), (x, 184), kind='c')
    for x in (141, 399, 648, 762):
        d.dot(x, 167, 'ic')

    d.band(334, 236, 2, 'The tine', 'tine.voice · at each sample, for each note')
    d.box(34, 370, 176, 84, 'Blow', 'the force of the tip,', 'while it touches the tine')
    d.box(258, 370, 200, 84, 'Four partials', 'a rotation and a loss each;', 'a strike adds to them', key=True)
    d.box(506, 370, 190, 84, 'Pickup', 'the flux, for this place', 'k:flux, reach', key=True)
    d.box(744, 370, 124, 84, 'Coil', 'hears the flux', 'change')
    d.box(34, 488, 424, 66, 'Damper', 'falls on the tine, and stops it', 'k:settle, thudLevel')
    d.box(506, 488, 362, 66, 'Noises', 'the felt on the tine, the case under the hammer', 'k:feltLevel, knockLevel')
    for x in (122, 358, 601):
        d.arrow((x, 302), (x, 370), kind='c')
    d.text(368, 325, 'what a strike sets', 'l', 'start')
    d.arrow((210, 412), (258, 412))
    d.arrow((458, 412), (506, 412))
    d.arrow((696, 412), (744, 412))
    d.arrow((122, 488), (122, 454))
    d.text(132, 476, 'thud', 'l', 'start')
    d.arrow((358, 488), (358, 454), kind='c')
    d.arrow((868, 412), (924, 412), (924, 586), (174, 586), (174, 638))
    d.arrow((868, 521), (924, 521), head=False)
    d.dot(924, 521)
    d.text(934, 408, 'one note', 'l', 'start')
    d.text(540, 581, 'the sum of the notes', 'l')

    d.band(602, 236, 3, 'The cabinet', 'cabinet · for all the notes')
    d.box(34, 638, 280, 84, 'Coil, amplifier, speakers', 'the filters of four instruments', 'f:body', key=True)
    d.box(366, 638, 240, 84, 'Vibrato', 'the gains of the two sides', 'f:vibrato', key=True)
    d.box(658, 638, 170, 84, 'Volume', 'in decibels')
    d.box(34, 756, 280, 66, 'Noise of the pedal', 'all the dampers, when no note covers them', 'f:pedalNoise')
    d.arrow((314, 680), (366, 680))
    d.arrow((606, 680), (658, 680))
    d.arrow((828, 680), (884, 680))
    d.text(892, 685, 'left, right', 't', 'start')
    d.arrow((174, 756), (174, 722))
    d.arrow((632, 680), (632, 770), (486, 770), (486, 722), kind='c')
    d.dot(632, 680)
    d.text(642, 774, 'the level, for the lamp of the vibrato', 'l', 'start')
    d.legend(864, ('k', 'settle', 'field of tine'), ('f', 'vibrato', 'function of the library'), ('s', '', 'sound'), ('c', '', 'what sets the sound'))
    d.save('forklift-model.svg')


def tine():
    d = Drawing(606, 'The tine, its hammer, its damper and its pickup',
                'From the side: a steel tine and a heavy tone bar are held by the same block. A hammer strikes the tine from below, a damper stops it from below, '
                'and its tip swings before a magnetic pickup. Seen from the pickup: the tip at rest is below the axis of the pole, and its swing crosses it. At the '
                'bottom: the flux for each place of the tine, and the force of a soft and of a hard blow.')
    # From the side; the swing is drawn larger than it is
    d.text(34, 34, 'From the side', 'bt', 'start')
    d.path('M150 158 C 300 158, 440 146, 566 116', 'ghost')
    d.path('M150 166 C 300 166, 440 178, 566 208', 'ghost')
    d.add('<path d="M112 84 h296 a5 5 0 0 1 5 5 v10 a5 5 0 0 1 -5 5 h-262 v26 h-34 z" class="brass"/>')
    d.add('<rect x="76" y="126" width="74" height="72" rx="4" class="steel"/>')
    d.add('<rect x="136" y="158.500" width="430" height="7" rx="1.5" class="steel"/>')
    d.path('M494 152 l6 20 M500 152 l6 20 M506 152 l6 20 M512 152 l6 20', 's')
    d.text(424, 92, 'tone bar', 't', 'start')
    d.text(424, 108, 'ratio, push', 'k', 'start')
    d.text(113, 218, 'block', 'l')
    d.path('M518 74 L506 148', 'thin')
    d.text(518, 68, 'tuning spring', 'l')
    # the hammer and the damper
    d.add('<path d="M222 214 C 222 196, 262 196, 262 214 L 258 226 L 226 226 z" class="felt"/><rect x="235" y="226" width="14" height="40" class="brass"/>')
    d.arrow((242, 192), (242, 174))
    d.text(212, 236, 'hammer', 't', 'end')
    d.text(212, 253, 'force, haste', 'k', 'end')
    d.add('<rect x="368" y="214" width="58" height="14" rx="3" class="felt"/><path d="M397 228 V252 H440" class="w"/>')
    d.arrow((397, 208), (397, 176))
    d.text(450, 245, 'damper', 't', 'start')
    d.text(450, 262, 'stopped, settle', 'k', 'start')
    # the pickup
    d.path('M560 140 H 700', 'thin', ' stroke-dasharray="7 3 2 3"')
    d.add('<path d="M586 135 L604 124 H662 V156 H604 L586 145 z" class="steel"/><rect x="616" y="106" width="34" height="68" rx="3" class="brass"/>')
    d.path('M622 108 v64 M628 108 v64 M633 108 v64 M638 108 v64 M644 108 v64', 'thin')
    d.text(633, 194, 'pickup', 't')
    d.text(633, 210, 'flux', 'k')
    # Seen from the pickup
    d.text(748, 34, 'Seen from the pickup', 'bt', 'start')
    d.add('<circle cx="826" cy="140" r="62" class="glow"/><circle cx="826" cy="140" r="30" class="steel"/>')
    d.path('M752 140 H900', 'thin', ' stroke-dasharray="7 3 2 3"')
    d.path('M826 82 V242', 'ghost', ' marker-start="url(#c)" marker-end="url(#c)"')
    d.add('<circle cx="826" cy="162" r="6.500" class="ic"/>')
    d.path('M836 162 H906', 'thin')
    d.path('M900 140 V162', 'thin', ' marker-start="url(#s)" marker-end="url(#s)"')
    d.text(912, 148, 'rest, tone', 'k', 'start')
    d.text(912, 164, 'away', 'k', 'start')
    d.text(838, 236, 'swing, bark', 'k', 'start')
    d.text(746, 146, 'axis', 'l', 'end')
    d.text(34, 292, 'A note is round when the tine stays on one side of the axis. When it swings across, the flux goes up and down twice in a period: this is the bark.', 'd', 'start')

    d.bands.append('  <rect x="10" y="314" width="980" height="280" rx="10" class="b2"/>')
    # The law of the pickup: 0.02 gap a frame, from -4 to 4
    near, far = curves(401, 'tine.flux(0, (ba.time - 200) / 50)', 'tine.flux(1, (ba.time - 200) / 50)')
    place = curves(1, 'tine.axis(60, 1) + (tine.away(60) - 1) * tine.rest')[0][0]
    d.text(34, 340, 'The law of the pickup', 't', 'start')
    d.text(190, 340, 'the flux, for a tine at so many gaps from the axis', 'd', 'start')
    x0, x1, y0, y1 = 52, 552, 540, 358
    X = lambda u: x0 + (u + 4) / 8 * (x1 - x0)
    Y = lambda f: y0 - 10 - (f + 0.2) / 1.2 * (y0 - y1 - 20)
    d.add(f'<rect x="{x0}" y="{y1}" width="{x1 - x0}" height="{y0 - y1}" class="box"/>')
    d.path(f'M{x0} {Y(0):.1f} H{x1} ' + ' '.join(f'M{X(u)} {y0} v-5' for u in range(-3, 4)), 'thin')
    d.path(f'M{X(0)} {y1} V{y0}', 'thin', ' stroke-dasharray="7 3 2 3"')
    points = lambda c: [((i - 200) / 50, c[i]) for i in range(0, 401, 4)]
    d.path(plot(points(far), X, Y), 's', ' opacity="0.55"')
    d.path(plot(points(near), X, Y), 'cell')
    at = lambda u: near[round(200 + 50 * u)]
    # How far the middle C swings, in gaps: measured with a flux that is the place itself
    for swing, cls in ((0.795, 'thin'), (1.144, 'ghost')):
        a, b = place - swing, place + swing
        d.path(f'M{X(a):.1f} {Y(at(a)):.1f} V{y0} M{X(b):.1f} {Y(at(b)):.1f} V{y0}', cls)
    d.add(f'<circle cx="{X(place):.1f}" cy="{Y(at(place)):.1f}" r="4.500" class="ic"/>')
    for u in range(-3, 4):
        d.text(X(u), y0 + 15, str(u), 'l')
    d.path('M426 378 h24', 'cell')
    d.text(456, 382, 'keys 33 to 95', 'l', 'start')
    d.path('M426 396 h24', 's', ' opacity="0.55"')
    d.text(456, 400, 'the others: far', 'l', 'start')
    d.text(34, 576, 'The dot: the middle C at rest. Its swing for the velocities 40 (thin) and 120 (dashes).', 'd', 'start')
    # The blow, in thousandths of a second: 64 points for the time of the contact
    soft, hard = curves(65, 'tine._blow(60, 1, ba.time)', 'tine._blow(60, 7, ba.time)')
    (fs,), (fh,), (hs,), (hh,) = curves(1, 'tine.force(60, 24)', 'tine.force(60, 120)', 'tine.haste(60, 24)', 'tine.haste(60, 120)')
    d.text(612, 340, 'The blow of the hammer', 't', 'start')
    d.text(790, 340, 'its force on the middle C', 'd', 'start')
    x0, x1 = 632, 962
    X = lambda t: x0 + t / 3 * (x1 - x0)
    Y = lambda f: y0 - f / 0.85 * (y0 - y1)
    d.add(f'<rect x="{x0}" y="{y1}" width="{x1 - x0}" height="{y0 - y1}" class="box"/>')
    d.path(' '.join(f'M{X(t)} {y0} v-5' for t in (1, 2)), 'thin')
    d.path(plot([(i / 64 * 1000 / hh, fh * hard[i]) for i in range(65)], X, Y), 'cell')
    d.path(plot([(i / 64 * 1000 / hs, fs * soft[i]) for i in range(65)], X, Y), 's')
    d.text(790, 420, 'velocity 120', 'l', 'start')
    d.text(790, 437, '1.6 ms: the high partials ring', 'l', 'start')
    d.text(790, 494, 'velocity 24', 'l', 'start')
    d.text(790, 511, '2.7 ms, and 19 times weaker', 'l', 'start')
    for t in (0, 1, 2, 3):
        d.text(X(t), y0 + 15, f'{t} ms' if t else '0', 'l')
    d.text(612, 576, 'The knob "hammer" makes the tip softer or harder.', 'd', 'start')
    d.save('forklift-tine.svg')


def vibrato():
    d = Drawing(330, 'The shapes of the vibrato',
                'Three drawings of the gains of the two sides over two periods. The pan with the shape 0: two sines, one side against the other. The pan with the shape 64: '
                'nearly squares. The tremolo with the shape 127, the lamp: both sides fall fast and come back slowly.')
    # 4 Hz, at the depth 100
    rate, depth, period = 55, 100, 44100 / (0.5 * 24 ** (55 / 127))
    frames = int(4 * period)
    gains = curves(frames, *(f'vibrato({m}, {depth}, {rate}, {s}, {l})' for m, s, l in ((1, 0, 0), (1, 64, 0), (2, 0, 0), (2, 127, 0), (2, 127, 1))))
    panels = (('Pan, shape 0', 'a sine', 0, 1), ('Pan, shape 64', 'nearly a square', 2, 3), ('Tremolo, shape 0 to 127', 'from the sine to the lamp', 4, 6))
    d.bands.append('  <rect x="10" y="10" width="980" height="310" rx="10" class="b3"/>')
    step = frames // 400
    for i, (title, meaning, a, b) in enumerate(panels):
        x0, y0, w, h = 62 + 312 * i, 236, 282, 164
        d.text(x0, 40, title, 't', 'start')
        d.text(x0, 58, meaning, 'd', 'start')
        d.add(f'<rect x="{x0}" y="{y0 - h}" width="{w}" height="{h}" class="box"/>')
        X = lambda t: x0 + (t - 2 * period) / (2 * period) * w
        Y = lambda g: y0 - g / 1.6 * h
        d.path(f'M{x0} {Y(1):.1f} h{w} M{x0 + w / 2} {y0} v-6', 'thin')
        if not i:
            for g in (0, 1):
                d.text(x0 - 8, round(Y(g) + 4, 1), str(g), 'l', 'end')
        show = lambda c: [(t, gains[c][t]) for t in range(int(2 * period), frames, step)]
        d.path(plot(show(a), X, Y), 's')
        d.path(plot(show(b), X, Y), 'cell')
        if i == 2:
            d.path(plot(show(8), X, Y), 'ghost')
        d.text(x0 + w / 2, y0 + 16, 'one period', 'l')
    d.path('M62 282 h28', 's')
    d.text(98, 286, 'left', 'd', 'start')
    d.path('M136 282 h28', 'cell')
    d.text(172, 286, 'right', 'd', 'start')
    d.path('M686 282 h28', 's')
    d.text(722, 286, 'shape 0', 'd', 'start')
    d.path('M790 282 h28', 'cell')
    d.text(826, 286, 'shape 127', 'd', 'start')
    d.path('M686 302 h28', 'ghost')
    d.text(722, 306, 'shape 127, for a loud sound: it moves less', 'd', 'start')
    d.text(62, 306, 'The gains of the two sides, for the depth 100.', 'd', 'start')
    d.save('forklift-vibrato.svg')


def library():
    d = Drawing(584, 'The functions and the files of forklift.lib',
                'The page and the plugin run tine.dsp for each key and cabinet.dsp for their sum. forklift.dsp is the same instrument for the polyphonic architectures of Faust. '
                'They call tine.voice and cabinet, which calls the noise of the pedal, the body and the vibrato. The shapes of the blow and the properties of the 88 tines are in '
                'forklifttables.lib.')
    d.band(10, 182, 1, 'Programs')
    d.box(34, 46, 582, 54, 'Web page and plugin', 'f:web/piano-engine.js, plugin/PianoHost.h', key=True)
    d.box(704, 46, 270, 54, 'Polyphonic architectures', 'of Faust, 32 voices')
    d.box(34, 126, 270, 52, 'tine.dsp', '88 times, one for each key')
    d.box(346, 126, 270, 52, 'cabinet.dsp', 'once, for their sum')
    d.box(704, 126, 270, 52, 'forklift.dsp', 'process: a note; effect: the cabinet')
    d.arrow((169, 100), (169, 126))
    d.arrow((481, 100), (481, 126))
    d.arrow((839, 100), (839, 126))
    d.band(222, 96, 2, 'Entry points')
    d.box(34, 254, 270, 52, 'tine.voice', 'an environment: one field per property', key=True)
    d.box(346, 254, 628, 52, 'cabinet', 'three sums in: the sound, its side, how much the notes ring; left and right out', key=True)
    d.arrow((169, 178), (169, 254))
    d.arrow((481, 178), (481, 254))
    d.arrow((800, 178), (800, 254))
    d.arrow((880, 178), (880, 207), (230, 207), (230, 254))
    d.band(346, 96, 3, 'Parts')
    for x, name, what in ((346, 'pedalNoise', 'all the dampers'), (562, 'body', 'four instruments'), (778, 'vibrato', 'pan, tremolo, lamp')):
        d.box(x, 378, 196, 52, name, what)
        d.arrow((x + 98, 330), (x + 98, 378))
    d.box(34, 378, 270, 52, 'the fields of tine', 'hammer, damper, pickup, noises')
    d.arrow((169, 306), (169, 378))
    d.arrow((660, 306), (660, 330), head=False)
    d.arrow((444, 330), (876, 330), head=False)
    d.dot(660, 330)
    d.band(470, 78, 4, 'Data')
    d.box(120, 486, 854, 48, 'The shapes of the blow, and for each key: the partials, their losses, the level', 'f:forklifttables.lib')
    d.arrow((169, 430), (169, 486))
    d.legend(572, ('s', '', 'calls'))
    d.save('forklift-library.svg')


DOCS.mkdir(parents=True, exist_ok=True)
model()
tine()
vibrato()
library()
