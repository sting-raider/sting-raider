"""Generate the static profile SVGs (header, nav buttons, dialogue boxes, banners, footer). Run locally: python scripts/render_assets.py"""
import html
from pathlib import Path
import random

from fontTools.ttLib import TTFont

from sprites import SPRITES
from theme import BLACK, WHITE, GRAY, YELLOW, ORANGE, RED, KRIS, SUSIE, RALSEI, NOELLE, FONTS, FAMILIES, HEART, STILL, font_css, text

OUT = Path(__file__).resolve().parent.parent / 'assets'


def svg(w, h, label, body, css=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{label}"><title>{label}</title><style>{css}</style>'
            f'<rect width="{w}" height="{h}" fill="{BLACK}"/>{body}</svg>')


def width(value, size, font):
    f = TTFont(FONTS / (FAMILIES[font] + '.ttf'))
    cmap, hmtx = f.getBestCmap(), f['hmtx']
    return sum(hmtx[cmap[ord(c)]][0] for c in value) * size / f['head'].unitsPerEm


def word_platforms(x, y, value, size, font):
    """(top, left, right) of every word in a text line, so sprites can stand on the actual glyph tops."""
    f = TTFont(FONTS / (FAMILIES[font] + '.ttf'))
    cmap, glyf, upm = f.getBestCmap(), f['glyf'], f['head'].unitsPerEm
    out, start = [], 0
    for word in value.split(' '):
        if word:
            top = max(getattr(glyf[cmap[ord(c)]], 'yMax', 0) for c in word) * size / upm
            left = x + width(value[:start], size, font)
            out.append((y - top, left, left + width(word, size, font)))
        start += len(word) + 1
    return out


def pixels(rows, palette, scale, x=0, y=0, cls=''):
    """Pixel-art grid -> one <path> per colour; '.' is transparent."""
    paths = {}
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            key, run = row[c], 1
            while c + run < len(row) and row[c + run] == key: run += 1
            if key != '.': paths.setdefault(key, []).append(f'M{c} {r}h{run}v1h-{run}z')
            c += run
    inner = ''.join(f'<path fill="{palette[k]}" d="{"".join(d)}"/>' for k, d in paths.items())
    return f'<g{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} transform="translate({x} {y}) scale({scale})">{inner}</g>'


# A white dog driving a toy coupe, side view facing right.
CAR = ({'o': '#ff8c1a', 'y': '#ffc83d', 'w': '#ffffff', 'k': '#000000', 'g': '#6a6a6a', 'r': '#e8243c', 'd': '#a3122a'},
       ['...oooooooooooooo.....', '..oyyyyyyyyyyyyyyo....', '..oyo...........yo....', '..oyo...wwww....yo....',
        '..oyo..wwwwww...yo....', '..oyo..wkwwkw...yo....', '..oyo..wwwkkw..gyo....', '..oyo...wwww..g.yo....',
        'rrrrrrrrrrrrrrrrrrrr..', 'rrrrrrrrrrrrrrrrrrrrr.', 'rrrrrrrrrrrrrrrrrrrrrr', 'rrrrrrrdrrrrrrrrrrrrrr',
        'rrrrrrrdrrrrrrrrrrrrrr', 'drrrrrrrrrrrrrrrrrrrrd', '.ddgggddddddddddgggdd.', '..ggwgg.......ggwgg...',
        '..gwwwg.......gwwwg...', '...ggg.........ggg....'])
assert len({len(r) for r in CAR[1]}) == 1


def explosion_frames(seed=7):
    """Eight 16x16 frames: white-hot core -> yellow -> orange -> brown smoke -> scattered debris."""
    rng, frames = random.Random(seed), []
    for k, r in enumerate([1.5, 3.5, 5.5, 6.5, 7, 7.2, 7, 6]):
        rows = []
        for y in range(16):
            row = ''
            for x in range(16):
                d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5 + rng.uniform(-1.2, 1.2)
                gone = d >= r or (k >= 5 and rng.random() < (k - 4) * .22)
                row += '.' if gone else '012345'[min(5, int(d / r * 2.2 + k * .6))]
            rows.append(row)
        frames.append(rows)
    return frames


BLAST = dict(zip('012345', ['#ffffff', '#fff6b0', '#ffd84a', '#ff8c1a', '#b5651d', '#6b3410']))


def sprite(name, x, ground, scale, delay):
    pal, body, a, b = SPRITES[name]
    top = ground - (len(body) + len(a)) * scale
    legs_y = top + len(body) * scale
    style = f' style="animation-delay:-{delay}s"'
    return (pixels(body, pal, scale, x, top) +
            pixels(a, pal, scale, x, legs_y, 'fa').replace('class="fa"', 'class="fa"' + style) +
            pixels(b, pal, scale, x, legs_y, 'fb').replace('class="fb"', 'class="fb"' + style))


def steps_css(name, changes, T, start):
    """Opacity keyframes that switch instantly at each (seconds, value) change."""
    frames, prev = [f'0%{{opacity:{start}}}'], start
    for t, v in changes:
        p = t / T * 100
        frames += [f'{max(p - .001, 0):.3f}%{{opacity:{prev}}}', f'{p:.3f}%{{opacity:{v}}}']
        prev = v
    return f'@keyframes {name}{{{"".join(frames)}100%{{opacity:{prev}}}}}'


def scene(names, platforms, T=60.0, seed=27, dt=.05):
    """Simulate one seamless loop: sprites hop between words; the dog-car drives along a line and anyone it touches
    explodes and respawns on the floor. Everything shares the period T so collisions stay in sync."""
    rng = random.Random(seed)
    floor = next(p for p in platforms if p[3] == 'floor')
    lines = {}
    for p in platforms: lines.setdefault(p[3], []).append(p)
    roads = [l for l in lines if l not in ('label', 'arena')]
    cw, ch, speed, scale = len(CAR[1][0]) * 3, len(CAR[1]) * 3, 260, 2
    drive_at = [5 + 7 * k for k in range(5)]  # last drive ends well before the walk home
    drives, blasts, active = [], [], None

    chars = []
    for name in names:
        pal, body, a, b = SPRITES[name]
        w, h = len(body[0]) * scale, (len(body) + len(a)) * scale
        lo, hi = floor[1] + w / 2, floor[2] - w / 2
        home = rng.uniform(lo, hi)
        chars.append(dict(name=name, w=w, h=h, lo=lo, hi=hi, home=home, x=home, y=floor[0], keys=[(0.0, home, floor[0])],
                          vis=[], dead_until=None, safe_until=0.0, seg_t=0.0, sx=home, sy=floor[0], line='floor',
                          segs=[(rng.uniform(0, 3), home, floor[0], 'floor')]))

    def arc(x0, y0, x, y):
        peak, secs = min(y0, y) - 28 - abs(x - x0) * .08, .45 + abs(x - x0) / 700
        return [(secs / 8, x0 + (x - x0) * k / 8, (1 - k / 8) ** 2 * y0 + 2 * (1 - k / 8) * k / 8 * peak + (k / 8) ** 2 * y, None)
                for k in range(1, 9)]

    def plan(c, t):
        """Next few segments (seconds, x, y, line-or-None-while-airborne) for one sprite."""
        cx, fy = c['sx'], c['sy']
        if t > T - 22:  # head home so the loop closes seamlessly
            segs = [] if c['line'] == 'floor' else arc(cx, fy, min(max(cx, c['lo']), c['hi']), floor[0])
            last = segs[-1][1] if segs else cx
            return segs + [(abs(c['home'] - last) / 55 + .01, c['home'], floor[0], 'floor'), (T, c['home'], floor[0], 'floor')]
        near = [p for p in platforms if p[3] != 'floor' and abs((p[1] + p[2]) / 2 - cx) < 320
                and fy - p[0] < 175 and abs(p[0] - fy) > 4 and p[0] - c['h'] > 16]  # reachable, head stays in frame
        top, left, right, line = rng.choice(near) if near and rng.random() < .85 else floor
        land = rng.uniform(left, right) if line != 'floor' else rng.uniform(c['lo'], c['hi'])
        segs = arc(cx, fy, land, top) + [(rng.uniform(.4, 1.6), land, top, line)]
        if right - left > 40:  # stroll along the word
            nx = min(max(rng.uniform(left, right), c['lo']), c['hi'])
            segs += [(abs(nx - land) / 55 + .01, nx, top, line), (rng.uniform(.2, 1.0), nx, top, line)]
        return segs

    for n in range(int(T / dt) + 1):
        t = n * dt
        if drive_at and t >= drive_at[0]:  # aim for the busiest line
            drive_at.pop(0)
            count = {l: sum(c['line'] == l and c['dead_until'] is None for c in chars) for l in roads}
            best = max(count.values())
            line = rng.choice([l for l in roads if count[l] == best] if best else roads)
            active = (t, line, min(p[0] for p in lines[line]))
            drives.append(active)
        car_x = -cw - 20 + speed * (t - active[0]) if active else None
        if car_x is not None and car_x > 1020: active = car_x = None
        for c in chars:
            if c['dead_until'] is not None:
                if t >= c['dead_until']:  # respawn on the floor, blinking like after a hit
                    x = rng.uniform(c['lo'], c['hi'])
                    c['keys'].append((t, x, floor[0]))
                    c['vis'] += [(t, 1), (t + .15, .2), (t + .3, 1), (t + .45, .2), (t + .6, 1), (t + .75, .2), (t + .9, 1)]
                    c.update(x=x, y=floor[0], sx=x, sy=floor[0], line='floor', seg_t=t, segs=[], dead_until=None, safe_until=t + 1.5)
                continue
            while not c['segs'] or t >= c['seg_t'] + c['segs'][0][0]:
                if c['segs']:
                    dur, ex, ey, line = c['segs'].pop(0)
                    c['seg_t'] += dur
                    c.update(sx=ex, sy=ey, line=line)
                    c['keys'].append((c['seg_t'], ex, ey))
                if not c['segs']: c['segs'] = plan(c, c['seg_t'])
            dur, ex, ey, line = c['segs'][0]
            f = (t - c['seg_t']) / dur
            c['x'], c['y'] = c['sx'] + (ex - c['sx']) * f, c['sy'] + (ey - c['sy']) * f
            c['line'] = line  # None while airborne: the car can't hit mid-jump
            if (car_x is not None and line == active[1] and t >= c['safe_until']
                    and car_x < c['x'] + c['w'] / 2 and car_x + cw > c['x'] - c['w'] / 2):
                c['keys'].append((t, c['x'], c['y']))
                c['vis'].append((t, 0))
                blasts.append((t, c['x'], c['y'] - c['h'] / 2))
                c.update(dead_until=t + 1.2, segs=[], line=None)

    css, out = [], []
    for i, c in enumerate(chars):
        keys = [k for k in c['keys'] if k[0] < T] + [(T, c['home'], floor[0])]
        frames = ''.join(f'{t / T * 100:.3f}%{{transform:translate({x - c["w"] / 2:.1f}px,{y - c["h"]:.1f}px)}}' for t, x, y in keys)
        css.append(f'.w{i}{{animation:w{i} {T}s linear infinite}}@keyframes w{i}{{{frames}}}'
                   f'.v{i}{{animation:v{i} {T}s linear infinite}}' + steps_css(f'v{i}', c['vis'], T, 1))
        out.append(f'<g class="w{i}" style="transform:translate({c["home"] - c["w"] / 2:.1f}px,{floor[0] - c["h"]}px)">'
                   f'<g class="v{i}">{sprite(c["name"], 0, c["h"], scale, rng.uniform(0, .36))}</g></g>')

    # Car: visible only while crossing; it slides back offscreen while hidden.
    cross = (1040 + cw) / speed
    ckeys = [(0.0, -cw - 20, floor[0] - ch)]
    for t0, _, y in drives: ckeys += [(t0, -cw - 20, y - ch), (t0 + cross, 1020, y - ch)]
    ckeys.append((T, -cw - 20, floor[0] - ch))
    cframes = ''.join(f'{t / T * 100:.3f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}' for t, x, y in ckeys)
    css.append(f'.car{{opacity:0;animation:car {T}s linear infinite,carv {T}s linear infinite}}@keyframes car{{{cframes}}}'
               + steps_css('carv', [c for t0, _, _ in drives for c in ((t0, 1), (t0 + cross, 0))], T, 0)
               + '.bump{animation:bump .2s steps(1,end) infinite}@keyframes bump{50%{transform:translateY(-3px)}}')
    out.append(f'<g class="car"><g class="bump">{pixels(CAR[1], CAR[0], 3)}</g></g>')

    # Explosions: 8 frames, each a <use> that flashes on for one frame; animation-delay places it at the hit time.
    frames, fd = explosion_frames(), .09
    defs = ''.join(f'<g id="ex{k}">{pixels(rows, BLAST, 4)}</g>' for k, rows in enumerate(frames))
    for k in range(len(frames)):
        a, b = k * fd / T * 100, (k + 1) * fd / T * 100
        css.append(f'.e{k}{{opacity:0;animation:e{k} {T}s linear infinite}}'
                   f'@keyframes e{k}{{0%,{a:.3f}%{{opacity:0}}{a + .001:.3f}%,{b:.3f}%{{opacity:1}}{b + .001:.3f}%,100%{{opacity:0}}}}')
    for t, x, y in blasts:
        out.append(f'<g transform="translate({x - 32:.1f} {y - 32:.1f})">'
                   + ''.join(f'<use href="#ex{k}" class="e{k}" style="animation-delay:{t:.2f}s"/>' for k in range(len(frames))) + '</g>')
    print(f'{len(drives)} drives on {[d[1] for d in drives]}, {len(blasts)} explosions')
    return ''.join(css), f'<defs>{defs}</defs><g shape-rendering="crispEdges">{"".join(out)}</g>'


def typewriter(i, x, y, value, size, start, dur, cycle):
    """Cover the line with a black block that steps right one character at a time."""
    w, n = len(value) * size / 2, len(value)  # mono font: every glyph is half an em wide
    p0, p1 = start / cycle * 100, (start + dur) / cycle * 100
    css = (f'.tw{i}{{animation:tw{i} {cycle}s steps({n},end) forwards}}'
           f'@keyframes tw{i}{{0%,{p0:.2f}%{{transform:translateX(0)}}{p1:.2f}%,100%{{transform:translateX({w}px)}}}}')
    box = f'x="{x}" y="{y - size}" width="{w + 2}" height="{size * 1.3}"'
    return css, (f'<clipPath id="c{i}"><rect {box}/></clipPath>'
                 f'<g clip-path="url(#c{i})"><rect class="tw{i} cover" {box} fill="{BLACK}"/></g>')


WALK = ('.fa{animation:fa .36s infinite}.fb{opacity:0;animation:fb .36s infinite}'
        '@keyframes fa{0%,49.9%{opacity:1}50%,100%{opacity:0}}@keyframes fb{0%,49.9%{opacity:0}50%,100%{opacity:1}}')


def header():
    css = [font_css('mono', 'big'), WALK,
           'text{white-space:pre}.soul{animation:dodge 10s linear infinite}.white-bones{animation:whitewave 10s linear infinite}.blue-bone{animation:bluewave 10s linear infinite}'
           '.dodge-label{animation:dodgelabel 10s steps(1,end) infinite}.hold-label{animation:holdlabel 10s steps(1,end) infinite;opacity:0}'
           '.save{transform-box:fill-box;transform-origin:center;animation:save 3s steps(8,end) infinite}.spark{animation:spark 3s ease-out infinite}'
           '.star{animation:twinkle 4s steps(3,end) infinite}'
           '.wave{animation:wave 4s ease-in-out infinite}@keyframes wave{0%,16%,100%{transform:none}8%{transform:translateY(-9px)}}'
           '.shoot{opacity:0;animation:shoot 8s linear infinite}@keyframes shoot{0%{opacity:1;transform:none}12%{opacity:0;transform:translate(-420px,190px)}100%{opacity:0;transform:translate(-420px,190px)}}'
           '@keyframes dodge{0%,14%{transform:translate(0,-10px)}18%,24%{transform:translate(0,24px)}28%,46%{transform:translate(0,-10px)}50%,76%{transform:translate(0,0)}84%,92%{transform:translate(35px,0)}100%{transform:translate(0,-10px)}}'
           '@keyframes whitewave{0%{transform:translateX(0);opacity:1}46%{transform:translateX(-680px);opacity:1}47%,100%{transform:translateX(-680px);opacity:0}}'
           '@keyframes bluewave{0%,50%{transform:translateX(0);opacity:0}51%{transform:translateX(0);opacity:1}76%{transform:translateX(-285px);opacity:1}77%,100%{transform:translateX(-285px);opacity:0}}'
           '@keyframes dodgelabel{0%,50%{opacity:1}51%,76%{opacity:0}77%,100%{opacity:1}}@keyframes holdlabel{0%,50%{opacity:0}51%,76%{opacity:1}77%,100%{opacity:0}}'
           '@keyframes save{50%{transform:rotate(180deg) scale(.65)}100%{transform:rotate(360deg)}}'
           '@keyframes spark{0%{opacity:0;transform:translateY(0)}25%{opacity:1}100%{opacity:0;transform:translateY(-50px)}}@keyframes twinkle{50%{opacity:.2}}']
    tw_css, tw = typewriter(0, 40, 178, '* Stay determined. Keep building.', 32, .5, 2.2, 10)
    # (x, y, text, size, colour, font, line): each line is a level the sprites stand on and the car can drive along.
    words = [(40, 56, 'STING-RAIDER // SYSTEMS · COMPILERS · ROBOTICS', 16, GRAY, 'mono', 'label'),
             (36, 130, 'ALI KHAN', 64, WHITE, 'big', 'title'),
             (40, 178, '* Stay determined. Keep building.', 32, YELLOW, 'mono', 'tagline'),
             (40, 222, '* Rust servers, N64 recompilers, robot arms.', 24, WHITE, 'mono', 'line1'),
             (40, 254, '* Making the results public, failures included.', 24, WHITE, 'mono', 'line2'),
             (40, 312, 'ALI', 24, WHITE, 'big', 'stats'), (150, 312, 'LV 27', 24, WHITE, 'big', 'stats'),
             (300, 312, 'HP', 16, WHITE, 'big', 'stats'), (468, 312, '99 / 99', 24, WHITE, 'big', 'stats'),
             (705, 82, '* BONE ENCOUNTER', 16, WHITE, 'mono', 'arena')]
    platforms = [(*p, line) for x, y, v, s, _, f, line in words for p in word_platforms(x, y, v, s, f)]
    platforms += [(290, 336, 448, 'stats'), (93, 705, 952, 'arena'), (424, 20, 980, 'floor')]  # HP bar, arena roof, floor
    roam_css, roam = scene(['kid', 'skeleton', 'tall_skeleton', 'goat_mom', 'hero', 'bruiser', 'prince'], platforms)
    css += [tw_css, roam_css]
    css.append('@media(prefers-reduced-motion:reduce){*{animation:none!important}.cover,.white-bones,.blue-bone,.hold-label{display:none}.fb{opacity:0}}')
    bone = 'M-4 0h6v2h4V0h6v6h-4v{h}h4v6H6v-2H2v2h-6v-6H0V6h-4z'
    bones = ''.join(f'<g transform="translate({x} {y})"><path d="{bone.format(h=h)}"/></g>'
                    for x, y, h in [(966, 98, 31), (966, 181, 59), (1116, 98, 66), (1116, 216, 24), (1266, 98, 31), (1266, 181, 59)])
    stars = ''.join(f'<path class="star" style="animation-delay:{d}s" d="M{x} {y}v8m-4 -4h8" stroke="{WHITE}"/>'
                    for x, y, d in [(630, 88, 2), (666, 140, 0), (664, 236, 1), (902, 40, 2), (600, 52, 1)])
    body = [
        f'<rect x="14" y="14" width="972" height="412" fill="none" stroke="{WHITE}" stroke-width="4"/>',
        *(text(*w[:6]) for w in words if w[6] != 'title'), tw,
        # The name ripples letter by letter; platforms still use the resting position.
        *(text(36 + width('ALI KHAN'[:i], 64, 'big'), 130, c, 64, WHITE, 'big', f' class="wave" style="animation-delay:{i * .12:.2f}s"')
          for i, c in enumerate('ALI KHAN') if c != ' '),
        *(f'<path class="shoot" style="animation-delay:{d}s" d="M{x} {y}h26v3h-26z" fill="{WHITE}"/>' for x, y, d in [(1000, 24, 1), (1000, 60, 4), (760, 22, 6.5)]),
        # Undertale-style battle status line.
        f'<rect x="336" y="290" width="112" height="24" fill="{RED}"/><rect x="336" y="290" width="112" height="24" fill="{YELLOW}"/>',
        # Soul arena.
        f'<defs><clipPath id="arena"><rect x="705" y="95" width="247" height="160"/></clipPath>'
        f'<path id="heart" d="{HEART}"/></defs>',
        f'<rect x="705" y="95" width="247" height="160" fill="{BLACK}" stroke="{WHITE}" stroke-width="4"/>',
        f'<g clip-path="url(#arena)" shape-rendering="crispEdges"><g class="white-bones" fill="{WHITE}">{bones}</g>'
        f'<g transform="translate(967 99)"><g class="blue-bone" fill="#14a9ff"><path d="{bone.format(h=142)}"/></g></g>'
        f'<g transform="translate(818 171)"><use class="soul" href="#heart" fill="{RED}"/></g></g>',
        text(752, 282, 'WHITE / DODGE', 16, WHITE, extra=' class="dodge-label"'),
        text(728, 282, 'BLUE / HOLD STILL', 16, '#14a9ff', extra=' class="hold-label"'),
        # SAVE point.
        f'<g transform="translate(930 300)"><path class="save" d="M0 -24h6v12h6v6h12v6H12v6H6v12H0V6h-6V0h-12v-6h12v-6H0z" fill="{YELLOW}"/></g>',
        f'<g class="spark" fill="{YELLOW}"><rect x="910" y="284" width="4" height="4"/><rect x="947" y="300" width="4" height="4"/><rect x="920" y="316" width="4" height="4"/></g>',
        stars,
        roam,
    ]
    return svg(1000, 440, 'Ali Khan — an Undertale-style battle screen: a red soul dodges bones while tiny pixel characters hop from word to word, until a dog in a toy car drives through and blows them up. Stay determined, keep building.',
               ''.join(body), ''.join(css))


ICONS = {
    'sword': ['........oo', '.......ooo', '......ooo.', '.....ooo..', '....ooo...', 'o..ooo....', '.oooo.....', '..oo......', '.o..o.....', 'o.........'],
    'paper': ['.oooooo...', '.o....oo..', '.o.oo.ooo.', '.o......o.', '.o.oooo.o.', '.o......o.', '.o.oooo.o.', '.o......o.', '.oooooooo.', '..........'],
    'bubble': ['.oooooooo.', 'o........o', 'o.oo.oo..o', 'o........o', 'o........o', '.oooooooo.', '..oo......', '.oo.......', 'o.........', '..........'],
    'mail': ['..........', 'oooooooooo', 'oo......oo', 'o.o....o.o', 'o..o..o..o', 'o...oo...o', 'o........o', 'oooooooooo', '..........', '..........'],
}


def nav(label, icon, turn):
    """The soul visits the four buttons in turn, two seconds each; `turn` is this button's place in the loop."""
    w = width(label, 32, 'bold')
    face = lambda color, mark: (f'<rect x="4" y="4" width="232" height="52" fill="none" stroke="{color}" stroke-width="4"/>{mark}'
                                + text(round(50 + (182 - w) / 2), 42, label, 32, color, 'bold'))
    soul = f'<g transform="translate(28 30) scale(1.2)"><path class="beat" d="{HEART}" fill="{RED}"/></g>'
    css = (font_css('bold') + f'.on{{opacity:{int(turn == 0)};animation:on 8s -{(8 - 2 * turn) % 8}s infinite}}'
           f'.off{{opacity:{int(turn != 0)};animation:off 8s -{(8 - 2 * turn) % 8}s infinite}}'
           '@keyframes on{0%,24.99%{opacity:1}25%,100%{opacity:0}}@keyframes off{0%,24.99%{opacity:0}25%,100%{opacity:1}}'
           '.beat{animation:beat .5s steps(2,end) infinite alternate}@keyframes beat{to{transform:scale(1.25)}}' + STILL)
    return svg(240, 60, label, f'<g class="off">{face(ORANGE, pixels(ICONS[icon], {"o": ORANGE}, 3, 13, 15))}</g>'
                               f'<g class="on">{face(YELLOW, soul)}</g>', css)


BONE = '<path d="M-5 0h4v2h2v-2h4v4h-2v{h}h2v4h-4v-2h-2v2h-4v-4h2v-{h}h-2z" fill="{c}"/>'


def sparks(color, spots):
    """Little plus signs that float up and fade."""
    return ''.join(f'<path class="rise" style="animation-delay:-{d}s" d="M{x} 74h2v-2h2v2h2v2h-2v2h-2v-2h-2z" fill="{color}"/>' for x, d in spots)


RISE = '.rise{animation:rise 2s steps(10,end) infinite}@keyframes rise{0%{opacity:0;transform:translateY(0)}20%{opacity:1}100%{opacity:0;transform:translateY(-66px)}}'


def effects():
    """Signature move per character: name -> (css, drawn behind, drawn in front). Tile interior is 4..84."""
    bone = lambda h, c: BONE.format(h=h, c=c)
    fire = ''.join(f'<g transform="rotate({a} 44 46) translate(44 10)"><g class="flick"><path d="M-4 -6h4v-2h2v4h2v8h-2v2h-6v-2h-2v-6h2z" fill="#ff8c1a"/>'
                   f'<path d="M-2 0h4v4h-4z" fill="{YELLOW}"/></g></g>' for a in range(0, 360, 72))
    tail = {'r': '#f0322c', 'R': '#a81c1c'}
    return {
        'kid': (RISE + '.soul{animation:float 2s steps(8,end) infinite}@keyframes float{50%{transform:translateY(5px) scale(1.25)}}',
                sparks(YELLOW, [(9, 0), (17, 1.1), (66, .6), (74, 1.6)]),
                f'<g transform="translate(44 14) scale(.6)"><path class="soul" d="{HEART}" fill="{RED}"/></g>'),
        'hero': (RISE + '.soul{animation:float 2s steps(8,end) infinite}@keyframes float{50%{transform:translateY(5px) scale(1.25)}}'
                 '.blade{animation:blade 2s steps(10,end) infinite}@keyframes blade{0%,40%,100%{transform:rotate(0)}60%{transform:rotate(28deg)}}',
                 sparks('#22e0ff', [(8, 0), (15, 1.1), (72, .5)]),
                 f'<g transform="translate(66 66)"><path class="blade" d="M-2 0v-6h-3v-3h3v-26h2v-3h2v3h2v26h3v3h-3v6z" fill="#d5dcf0"/></g>'
                 f'<g transform="translate(44 14) scale(.6)"><path class="soul" d="{HEART}" fill="{RED}"/></g>'),
        'skeleton': ('.up{animation:up 1.6s steps(8,end) infinite}@keyframes up{0%,100%{transform:translateY(64px)}40%,60%{transform:translateY(0)}}'
                     '.eye{opacity:0;animation:eye 3.2s steps(1,end) infinite}@keyframes eye{50%{opacity:1;fill:#22e0ff}58%{fill:#ffff00}66%{fill:#22e0ff}74%{fill:#ffff00}82%{fill:#22e0ff}90%{opacity:0}}',
                     ''.join(f'<g transform="translate({x} {y})"><g class="up" style="animation-delay:-{d}s">{bone(60, c)}</g></g>'
                             for x, y, d, c in [(11, 34, 0, WHITE), (22, 20, .3, '#14a9ff'), (68, 20, .6, '#14a9ff'), (79, 34, .9, WHITE)]),
                     '<path class="eye" d="M52 34h8v8h-8z"/>'),
        'prince': (RISE + '.halo{animation:halo 2s steps(8,end) infinite}@keyframes halo{0%{opacity:.9;transform:scale(.2)}100%{opacity:0;transform:scale(1.2)}}',
                   '<g transform="translate(44 60)"><path class="halo" d="M-24 -12h48v24h-48z M-36 -24h72v48h-72z" fill="none" stroke="#b5e61d" stroke-width="2"/></g>',
                   sparks('#b5ff6a', [(8, 0), (16, .8), (25, 1.5), (58, .4), (66, 1.2), (75, 1.8)])),
        'tall_skeleton': ('.fly{animation:fly 1.8s linear infinite}@keyframes fly{from{transform:translateX(104px)}to{transform:translateX(-20px)}}'
                          '.spin{animation:spin .6s steps(8,end) infinite}@keyframes spin{to{transform:rotate(360deg)}}',
                          ''.join(f'<g transform="translate(0 {y})"><g class="fly" style="animation-delay:-{d}s"><g class="spin"><g transform="translate(1 -9)">{bone(10, WHITE)}</g></g></g></g>'
                                  for y, d in [(20, 0), (48, .7), (70, 1.3)]),
                          pixels(['rrr...', '.rrrrr', '...RRR'], tail, 2, 12, 40, 'fa') + pixels(['...rrr', '.rrrrr', 'rrRR..'], tail, 2, 12, 40, 'fb')),
        'goat_mom': ('.ring{transform-origin:44px 46px;animation:ring 4s linear infinite}@keyframes ring{to{transform:rotate(360deg)}}'
                     '.flick{animation:flick .3s steps(2,end) infinite}@keyframes flick{50%{transform:scale(1.4)}}', f'<g class="ring">{fire}</g>', ''),
        'bruiser': ('.cut{stroke-dasharray:120;stroke-dashoffset:120;animation:cut 2s linear infinite}@keyframes cut{0%,55%{stroke-dashoffset:120;opacity:1}70%{stroke-dashoffset:0;opacity:1}85%,100%{stroke-dashoffset:0;opacity:0}}'
                    '.body{animation:hit 2s steps(1,end) infinite}@keyframes hit{50%{transform:translateX(-5px)}58%{transform:translateX(5px)}66%{transform:translateX(-3px)}74%{transform:translateX(2px)}82%{transform:none}}',
                    '', '<path class="cut" d="M78 8C84 44 52 74 10 78" fill="none" stroke="#ff4fd8" stroke-width="8"/><path class="cut" d="M78 8C84 44 52 74 10 78" fill="none" stroke="#fff" stroke-width="3"/>'),
    }


def portrait(name, accent, x, y, scale):
    """(css, svg) of one cast member performing in an 88px tile."""
    css, back, front = effects()[name]
    char = sprite(name, 44 - len(SPRITES[name][1][0]), 84, 2, 0)
    return WALK.replace('.36s', '.7s') + css, (
        f'<defs><clipPath id="t"><path d="M4 4h80v80h-80z"/></clipPath></defs><g transform="translate({x} {y}) scale({scale})">'
        f'<g clip-path="url(#t)" shape-rendering="crispEdges">{back}<g class="body">{char}</g>{front}</g>'
        f'<rect x="2" y="2" width="84" height="84" fill="none" stroke="{accent}" stroke-width="4"/></g>')


WAVE = '.wave{animation:wave 4s ease-in-out infinite}@keyframes wave{0%,16%,100%{transform:none}8%{transform:translateY(-7px)}}'


def ripple(x, y, value, size, color):
    return ''.join(text(round(x + width(value[:i], size, 'big'), 1), y, c, size, color, 'big', f' class="wave" style="animation-delay:{i * .08:.2f}s"')
                   for i, c in enumerate(value) if c != ' ')


def wrap(value, chars):
    """Greedy wrap; the '~' that marks a highlighted word takes no room."""
    lines = ['']
    for word in value.split():
        if lines[-1] and len((lines[-1] + ' ' + word).replace('~', '')) > chars: lines.append('')
        lines[-1] += (' ' if lines[-1] else '') + word
    return lines


def dialogue(name, accent, title, tags, says, phone=False):
    """Battle-style dialogue box: portrait, rippling title, typed text. '~word' is highlighted in yellow."""
    w, size, lead = (420, 22, 27) if phone else (1000, 26, 32)
    x, y, chars = (24, 152, 33) if phone else (218, 104, 57)
    lines = [('* ' if i == 0 else '  ') + l for part in says for i, l in enumerate(wrap(part, chars - 2))]
    end = y + (len(lines) - 1) * lead
    h = end + 30 if phone else max(end + 66, 214)
    css, tile = portrait(name, accent, *((20, 20, 1.1) if phone else (28, 28, 1.8)))
    body = [tile, ripple(130 if phone else 218, 52 if phone else 64, title, 17 if phone else 28, accent)]
    tag_lines = wrap(tags, 33) if phone else [tags]
    body += [text(130, 80 + i * 20, l, 16, GRAY) if phone else text(218, h - 28, l, 20, accent) for i, l in enumerate(tag_lines)]
    if not phone:
        body.append(f'<g transform="translate(946 52)"><path class="beat" d="{HEART}" fill="{RED}"/></g>')
    t = .3
    for i, line in enumerate(lines):
        plain, ly = line.replace('~', ''), y + i * lead
        words = ' '.join(f'<tspan fill="{YELLOW}">{html.escape(v[1:])}</tspan>' if v[:1] == '~' else html.escape(v) for v in line.split(' '))
        body.append(f'<text x="{x}" y="{ly}" font-family="mono" font-size="{size}" fill="{WHITE}">{words}</text>')
        c, cover = typewriter(i, x, ly, plain, size, t, len(plain) / 60, 12)
        css += c; body.append(cover); t += len(plain) / 60
    assert t < 12, title
    frame = f'x="5" y="5" width="{w - 10}" height="{h - 10}" fill="none"'
    body.append(f'<rect {frame} stroke="{WHITE}" stroke-width="6"/><rect class="chase" {frame} pathLength="100" stroke="{accent}" stroke-width="6"/>')
    css += (font_css('mono', 'big') + WAVE + BEAT + 'text{white-space:pre}.chase{stroke-dasharray:12 38;animation:chase 5s linear infinite}'
            '@keyframes chase{to{stroke-dashoffset:-100}}' + STILL + '@media(prefers-reduced-motion:reduce){.cover{display:none}}')
    return svg(w, h, html.escape(f'{title}. {tags}. {" ".join(says)}'.replace('~', '')), ''.join(body), css)


BEAT = '.beat{animation:beat .5s steps(2,end) infinite alternate}@keyframes beat{to{transform:scale(1.25)}}'
SOULS = ['#ff0000', '#ff8c1a', '#ffff00', '#00c000', '#22e0ff', '#3b6fff', '#d535d9']


def banner(value, size):
    """Centred rippling line flanked by the soul colours."""
    w = width(value, size, 'big')
    x = (1000 - w) / 2
    souls = ''.join(f'<g transform="translate({cx} 48)"><path class="hop" style="animation-delay:-{1.4 - i * .2:.1f}s" d="{HEART}" fill="{c}"/></g>'
                    for i, c in enumerate(SOULS) for cx in (round(x - 50 - i * 34), round(x + w + 50 + i * 34)) if 0 < cx < 1000)
    return svg(1000, 90, value.title(), souls + ripple(x, 48 + size * .4, value, size, YELLOW),
               font_css('big') + WAVE + '.hop{animation:hop 1.4s ease-in-out infinite}@keyframes hop{0%,50%,100%{transform:none}25%{transform:translateY(-14px)}}' + STILL)


BOXES = {
    'about': ('hero', '#22e0ff', 'ALI', 'CS student / Class of 2027', [
        "I'm Ali. I study computer science at VIT Vellore.",
        'I spend most of my time on ~moddedMC-rust, plus compilers, robotics and AI.',
        '~Open ~to ~software ~and ~AI ~engineering ~internships!']),
    'moddedmc': ('kid', KRIS, 'moddedMC-rust', 'Rust / Java / Fabric', [
        'A ~Rust ~server ~for ~modded ~Minecraft. Install one mod, get the rest when you join.',
        "I'm the top contributor, with ~nearly ~1,000 ~merged ~PRs across server and engine."]),
    'plaid': ('skeleton', RALSEI, 'Plaid', 'Rust / C / MIPS', [
        'Finds the code inside ~Nintendo ~64 ~ROMs and turns it into native programs.',
        'Several games reach gameplay on Windows, including ~Super ~Mario ~64.']),
    'cos-acp': ('prince', SUSIE, 'cos-acp', 'Node.js / ACP / MCP', [
        'Lets you use ~ChatGPT ~from ~T3 ~Code, with replies streamed into the editor.',
        'Connection dropped? It ~picks ~the ~session ~back ~up.']),
    'arm': ('tall_skeleton', NOELLE, '6-DOF Robot Arm', 'Isaac Lab / PyTorch / PPO', [
        'A simulated UR10e that ~learned ~to ~reach, with a planner to carry the object to a basket.',
        'The planner took verified placements ~from ~5 ~to ~20 in a 48-trial comparison.']),
    'roleatlas': ('goat_mom', '#b98aff', 'RoleAtlas', 'TypeScript / Rust / PostgreSQL', [
        "Job search that checks ~internship ~eligibility against the employer's own listing.",
        'Every match ~links ~to ~the ~evidence.']),
    'aegisflow': ('bruiser', '#ff4fd8', 'AegisFlow', 'Python / Suricata / React', [
        'Groups ~network ~alerts into incidents and shows ~which ~signals ~triggered ~each ~one.',
        'A research demo for investigating attacks.']),
}


def parade():
    """Footer: the whole cast runs across the screen with the dog-car right behind them."""
    ground, cast = 112, ''
    for i, name in enumerate(['prince', 'goat_mom', 'kid', 'skeleton', 'hero', 'tall_skeleton', 'bruiser']):
        cast += f'<g class="hop" style="animation-delay:-{i * .37:.2f}s">{sprite(name, 130 + i * 82, ground, 2, i * .05)}</g>'
    car = f'<g class="bump">{pixels(CAR[1], CAR[0], 3, 0, ground - len(CAR[1]) * 3)}</g>'
    puffs = ''.join(f'<rect class="puff" style="animation-delay:-{d}s" x="-8" y="{ground - 12}" width="8" height="8" fill="{GRAY}"/>' for d in (0, .2, .4))
    stars = ''.join(f'<path class="star" style="animation-delay:-{i % 5 * .5}s" d="M{37 + i * 71} {14 + i * 37 % 34}v8m-4 -4h8" stroke="{WHITE}"/>' for i in range(14))
    css = (WALK.replace('.36s', '.24s') + '.run{transform:translateX(130px);animation:run 14s linear infinite}@keyframes run{from{transform:translateX(-740px)}to{transform:translateX(1040px)}}'
           '.hop{animation:hop 1.3s steps(12,end) infinite}@keyframes hop{0%,60%,100%{transform:none}80%{transform:translateY(-18px)}}'
           '.bump{animation:bump .2s steps(1,end) infinite}@keyframes bump{50%{transform:translateY(-3px)}}'
           '.puff{animation:puff .6s linear infinite}@keyframes puff{to{transform:translate(-34px,-16px);opacity:0}}'
           '.road{stroke-dasharray:24 16;animation:road .5s linear infinite}@keyframes road{to{stroke-dashoffset:40}}'
           '.star{animation:twinkle 2.5s steps(3,end) infinite}@keyframes twinkle{50%{opacity:.15}}' + STILL)
    return svg(1000, 130, 'The cast runs across the screen, chased by a dog in a toy car.',
               f'{stars}<path class="road" d="M0 116H1000" stroke="{WHITE}" stroke-width="4"/><g class="run" shape-rendering="crispEdges">{puffs}{car}{cast}</g>', css)


def main():
    files = {
        'header.svg': header(),
        'nav-portfolio.svg': nav('PORTFOLIO', 'sword', 0),
        'nav-resume.svg': nav('RÉSUMÉ', 'paper', 1),
        'nav-linkedin.svg': nav('LINKEDIN', 'bubble', 2),
        'nav-email.svg': nav('EMAIL', 'mail', 3),
        'parade.svg': parade(),
        'builds.svg': banner('SELECTED BUILDS', 36),
        'more.svg': banner('SEE ALL PROJECTS', 26),
    }
    for key, box in BOXES.items():
        files[f'box-{key}.svg'] = dialogue(*box)
        files[f'box-{key}-phone.svg'] = dialogue(*box, phone=True)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding='utf-8')
    print('wrote', ', '.join(files))


if __name__ == '__main__':
    main()
