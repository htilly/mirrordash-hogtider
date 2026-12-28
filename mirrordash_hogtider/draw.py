"""The row's pictures, as SVG: the candles, the midsommarstång, the new-year clock and rockets, the star,
the sun and the still fireworks. Ported from MMM-Julafton.js, which drew them in the browser; here they are drawn once on the
mirror's side, so they show whether or not the owner lets the module's script run. The script (in
widget.html) only adds what moves: the flutter, the drips and the rising fireworks.

Ids need no prefix: every card lives in a shadow root of its own, and ids are scoped to it.
"""

import math

from mirrordash_hogtider.core import Candle, Clock, Pole

SVG = 'xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false"'


def f(n: float) -> str:
    """One decimal, as JavaScript's toFixed(1) writes it."""
    return f"{n:.1f}"


# ── The candles ───────────────────────────────────────────────────────────────────────────────────────────

BASE = 142  # where the wax meets the holder
WAX = 106  # full wax length
W = 24  # candle width
GAP = 20
X0 = 20


def candles(items: list[Candle]) -> str:
    """Four advent candles on a holder: lit ones burnt down from their Sunday, wearing their melted wax, with a
    warm halo round a small flame. Empty (but there) when there is nothing to light."""
    if not items:
        return ""
    parts = [f'<rect class="julafton-holder" x="14" y="{BASE}" width="168" height="10" rx="4"/>']
    defs = []
    for i, c in enumerate(items):
        cx = X0 + i * (W + GAP) + W / 2
        h = WAX * c.height
        top = BASE - h
        lit = " julafton-wax--lit" if c.lit else ""
        parts.append(f'<rect class="julafton-wax{lit}" x="{cx - W / 2:g}" y="{f(top)}" width="{W}" height="{f(h)}" rx="4"/>')
        if not c.lit:
            # A wick, so four dark candles read as candles and not as a fence
            parts.append(f'<rect class="julafton-wick" x="{cx - 2:g}" y="{f(top - 9)}" width="4" height="10" rx="2"/>')
            continue
        # The melted wax, run through a "goo" filter that melts its shapes into one another
        goo = f"julafton-goo-{i}"
        defs.append(
            f'<filter id="{goo}" filterUnits="userSpaceOnUse" x="{cx - W / 2 - 8:g}" y="{f(top - 8)}" '
            f'width="{W + 16}" height="{f(h + 18)}" color-interpolation-filters="sRGB">'
            '<feGaussianBlur in="SourceGraphic" stdDeviation="1" result="b"/>'
            '<feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 16 -6.5"/>'
            "</filter>")
        parts.append(
            f'<g class="julafton-molten" filter="url(#{goo})" data-left="{cx - W / 2:g}" data-width="{W}" '
            f'data-top="{f(top)}" data-height="{f(h)}">{molten_wax(cx - W / 2, W, top, h, c)}</g>')
        # Each flame drifts on its own clock, so the group never pulses in unison
        parts.append(
            f'<g class="julafton-flame" style="animation-delay:{i * 0.73:.2f}s;transform-origin:{cx:g}px {f(top - 12)}px">'
            # The breeze bends the flame from its foot, one candle a beat after the other
            f'<g class="julafton-gust" style="--i:{i};transform-origin:{cx:g}px {f(top - 2)}px">'
            f'<circle class="julafton-halo" cx="{cx:g}" cy="{f(top - 12)}" r="22" fill="url(#julafton-glow)"/>'
            f'<path class="julafton-core" transform="translate({cx:g} {f(top - 3)})" '
            'd="M0 0C-7 -1 -7 -9 -2.5 -14C-0.5 -16.5 0.5 -19 0.5 -23C1.5 -19 3.5 -16.5 5 -13C8 -7 6 -1 0 0Z"/>'
            "</g></g>")
    return (f'<svg viewBox="0 0 196 160" {SVG}><defs><radialGradient id="julafton-glow">'
            '<stop offset="0%" stop-color="var(--jul-flame)" stop-opacity="0.95"/>'
            '<stop offset="45%" stop-color="var(--jul-gold)" stop-opacity="0.45"/>'
            '<stop offset="100%" stop-color="var(--jul-gold)" stop-opacity="0"/>'
            f'</radialGradient>{"".join(defs)}</defs>{"".join(parts)}</svg>')


def seeded(seed: int):
    """mulberry32, as MMM-Julafton has it: the same numbers for the same candle on the same day."""
    state = seed & 0xFFFFFFFF

    def rnd() -> float:
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return rnd


def molten_wax(left: float, width: float, top: float, height: float, candle: Candle) -> str:
    """The wax that has already run: a slightly tilted cap over the top, slim lobes hanging from it and a little
    pooled at the foot. Drawn from the candle's number and age, so it holds still through the day and has run a
    little differently by the next morning."""
    rnd = seeded(candle.index * 7919 + candle.days_lit * 104729)
    right = left + width
    tilt = 1 if rnd() < 0.5 else -1
    out = [f'<path d="M{f(left - 1.2)} {f(top - 0.8 - tilt * 0.6)}L{f(right + 1.2)} {f(top - 0.8 + tilt * 0.6)}'
           f'L{f(right + 1.2)} {f(top + 4)}L{f(left - 1.2)} {f(top + 4)}Z"/>']
    longest = max(8, height * 0.55)

    def lobe(x, w, length):
        length = min(length, longest)
        out.append(f'<rect x="{f(x - w / 2)}" y="{f(top + 1)}" width="{f(w)}" height="{f(length)}" rx="{f(w / 2)}"/>')

    lobe(left + 1.2, 4.4, 7 + rnd() * 12)
    lobe(right - 1.2, 4.4, 7 + rnd() * 12)
    if rnd() < 0.6:
        lobe(left + width * (0.35 + rnd() * 0.3), 4, 6 + rnd() * 14)
    out.append(f'<ellipse cx="{f(left + 1 + rnd() * 3)}" cy="{BASE - 1.2:g}" rx="{f(3 + rnd() * 2)}" ry="1.9"/>')
    out.append(f'<ellipse cx="{f(right - 1 - rnd() * 3)}" cy="{BASE - 1.2:g}" rx="{f(3 + rnd() * 2)}" ry="1.9"/>')
    return "".join(out)


# ── The midsommarstång ────────────────────────────────────────────────────────────────────────────────────

def pole(model: Pole) -> str:
    """The pole where the candles stand: snow on 8 January, then one more thing done each week (POLE_STEPS)."""
    X, FOOT, TOP, BAR, HALF = 98, 148, 16, 50, 58
    RING, R = BAR + 27, 13
    on = set(model.on)
    has = on.__contains__
    parts = []

    def leaf(x, y, angle, light):
        cls = " julafton-leaf--light" if light else ""
        return (f'<ellipse class="julafton-leaf{cls}" cx="{f(x)}" cy="{f(y)}" rx="7" ry="3.3" '
                f'transform="rotate({f(angle)} {f(x)} {f(y)})"/>')

    def flower(x, y, kind, r=3.6):
        return (f'<circle class="julafton-flower julafton-flower--{kind}" cx="{f(x)}" cy="{f(y)}" r="{r:g}"/>'
                f'<circle class="julafton-flower-eye" cx="{f(x)}" cy="{f(y)}" r="{f(r * 0.38)}"/>')

    # The ground: snow, then bare earth, then grass
    ground = "grass" if has("grass") else "earth" if has("earth") else "snow"
    if ground == "snow":
        parts.append(f'<ellipse class="julafton-snow" cx="62" cy="{FOOT + 1}" rx="20" ry="5"/>')
        parts.append(f'<ellipse class="julafton-snow" cx="138" cy="{FOOT + 1}" rx="16" ry="4"/>')
    parts.append(f'<rect class="julafton-ground julafton-ground--{ground}" x="30" y="{FOOT}" width="136" height="8" rx="4"/>')

    # What comes up at the foot, in the order it does
    if has("snowdrops"):
        for k, x in enumerate((64, 71, 78)):
            h = 8 + (k % 2) * 2
            parts.append(f'<path class="julafton-stem" d="M{x} {FOOT}q0 {-h} 3 {-h - 1}"/>')
            parts.append(f'<ellipse class="julafton-flower--white" cx="{x + 3.4:g}" cy="{FOOT - h + 1.2:g}" rx="2" ry="3"/>')
    if has("crocus"):
        for k, x in enumerate((120, 127, 134)):
            kind = "yellow" if k == 1 else "violet"
            parts.append(f'<ellipse class="julafton-flower--{kind}" cx="{x}" cy="{FOOT - 3.5:g}" rx="2.4" ry="4.4"/>')
    if has("anemones"):
        for x, up in ((44, 0), (90, 1), (108, 0), (152, 1)):
            parts.append(flower(x, FOOT - 1 - up, "white", 2.8))

    # The wood; until the thaw whatever is up has snow lying on it
    if has("pole"):
        parts.append(f'<rect class="julafton-wood" x="{X - 3.5:g}" y="{TOP}" width="7" height="{FOOT - TOP}" rx="3"/>')
    if has("crossbar"):
        parts.append(f'<rect class="julafton-wood" x="{X - HALF}" y="{BAR - 2.5:g}" width="{HALF * 2}" height="5" rx="2.5"/>')
    if not has("thaw"):
        if has("crossbar"):
            parts.append(f'<rect class="julafton-snow" x="{X - HALF + 1}" y="{BAR - 6}" width="{HALF * 2 - 2}" height="4.5" rx="2.2"/>')
        if has("pole"):
            parts.append(f'<ellipse class="julafton-snow" cx="{X}" cy="{TOP + 0.5:g}" rx="5.5" ry="3.2"/>')

    # Twine, wound on to take the leaves
    def turn(x, y, dx, dy):
        return f'<line class="julafton-twine" x1="{f(x - dx)}" y1="{f(y + dy)}" x2="{f(x + dx)}" y2="{f(y - dy)}"/>'

    if has("twine"):
        for y in range(FOOT - 8, TOP + 6, -9):
            parts.append(turn(X, y, 3.5, 2.2))
        for dx in range(12, HALF - 3, 10):
            parts.append(turn(X + dx, BAR, 2.2, 2.5) + turn(X - dx, BAR, -2.2, 2.5))

    # Two lines from the top of the pole to the ends of the crossbar
    line_y, line_x = TOP + 4, HALF - 2
    if has("lines"):
        for side in (-1, 1):
            parts.append(f'<line class="julafton-line" x1="{X}" y1="{line_y}" x2="{X + side * line_x}" y2="{BAR}"/>')

    # Birch leaves wound up the pole, in three goes
    UP = 27
    up = UP if has("leaves-top") else 18 if has("leaves-mid") else 9 if has("leaves-foot") else 0
    for i in range(up):
        y = FOOT - 5 - i * (FOOT - TOP - 8) / (UP - 1)
        side = 1 if i % 2 == 0 else -1
        parts.append(leaf(X + side * 4.2, y, side * -38, i % 3 == 0))

    # Out along the crossbar
    if has("leaves-bar"):
        OUT = 10
        for i in range(OUT):
            dx = 8 + i * (HALF - 11) / (OUT - 1)
            tip = -1 if i % 2 == 0 else 1
            parts.append(leaf(X + dx, BAR + tip * 1.8, tip * 28, i % 3 == 1))
            parts.append(leaf(X - dx, BAR + tip * 1.8, tip * -28, i % 3 == 1))

    # And down the two lines
    def along(side, t):
        return X + side * line_x * t, line_y + (BAR - line_y) * t

    if has("garlands"):
        DOWN = 7
        for side in (-1, 1):
            for i in range(DOWN):
                x, y = along(side, (i + 1) / (DOWN + 1))
                parts.append(leaf(x, y, side * 30 + (50 if i % 2 == 0 else -50) * side, i % 2 == 1))

    # The hoops: hung bare first, dressed into rings later, flowers last
    for n, (side, name) in enumerate(((-1, "left"), (1, "right"))):
        if not has(f"hoop-{name}"):
            continue
        cx = X + side * (HALF - 11)
        dressed = has(f"ring-{name}")
        ring = [f'<line class="julafton-line" x1="{cx}" y1="{BAR}" x2="{cx}" y2="{RING - R}"/>',
                f'<circle class="julafton-hoop{" julafton-hoop--dressed" if dressed else ""}" cx="{cx}" cy="{RING}" r="{R}"/>']
        if dressed:
            for i in range(11):
                a = math.pi * 2 * i / 11
                ring.append(leaf(cx + R * math.cos(a), RING + R * math.sin(a), a * 180 / math.pi + 70, i % 2 == 0))
        if has("ribbons"):
            ring.append(f'<path class="julafton-ribbon julafton-ribbon--blue" d="M{cx - 2.5:g} {RING + R}q-5 10 -1 19"/>')
            ring.append(f'<path class="julafton-ribbon julafton-ribbon--yellow" d="M{cx + 2.5:g} {RING + R}q5 10 1 19"/>')
        if has("cornflowers"):
            ring.append(flower(cx, RING + R, "blue"))
        if has("clover"):
            ring.append(flower(cx - R * 0.87, RING + R * 0.5, "pink") + flower(cx + R * 0.87, RING + R * 0.5, "pink"))
        if has("crown"):
            ring.append(flower(cx - R * 0.87, RING - R * 0.5, "yellow") + flower(cx + R * 0.87, RING - R * 0.5, "yellow"))
        # Each one swings from the point it hangs by, on its own clock
        parts.append(f'<g class="julafton-swing" style="animation-delay:{n * -2.3:.1f}s;transform-origin:{cx}px {BAR}px">'
                     f'<g class="julafton-gust julafton-gust--ring" style="--i:{n};transform-origin:{cx}px {BAR}px">'
                     f'{"".join(ring)}</g></g>')

    # The flowers of the meadow, one kind a week
    if has("daisies"):
        for k, y in enumerate((132, 110, 88, 68)):
            parts.append(flower(X + (2 if k % 2 else -2), y, "white"))
    if has("cornflowers"):
        for dx in (-40, -20, 20, 40):
            parts.append(flower(X + dx, BAR, "blue"))
    if has("clover"):
        for side in (-1, 1):
            for t in (0.35, 0.7):
                parts.append(flower(*along(side, t), "pink"))
    if has("crown"):
        # A wreath where the pole and the crossbar meet, and a posy on top
        for i in range(6):
            a = math.pi * 2 * i / 6 + math.pi / 6
            parts.append(flower(X + 8 * math.cos(a), BAR + 8 * math.sin(a), ("yellow", "white", "pink")[i % 3], 3.2))
        parts.append(flower(X - 5, TOP + 5, "white") + flower(X + 5, TOP + 5, "pink") + flower(X, TOP, "yellow", 4))
    if has("ribbons"):
        parts.append(f'<line class="julafton-line" x1="{X}" y1="{TOP - 2}" x2="{X}" y2="{TOP - 14}"/>'
                     f'<path class="julafton-pennant" d="M{X} {TOP - 14}l20 3.5l-20 3.5z"/>'
                     f'<line class="julafton-pennant-stripe" x1="{X + 0.5:g}" y1="{TOP - 10.5:g}" x2="{X + 17}" y2="{TOP - 10.5:g}"/>')
    return f'<svg viewBox="0 0 196 160" {SVG}>{"".join(parts)}</svg>'


# ── The new-year clock ────────────────────────────────────────────────────────────────────────────────────

def clock(model: Clock) -> str:
    """Always a little before midnight; the stretch of the rim left to travel is lit, so the days to nyårsafton
    can be read off it like the time. On the eve both hands are on twelve."""
    CX, CY, R = 98, 80, 64

    def at(minutes, r):
        a = math.pi * 2 * minutes / 60 - math.pi / 2
        return CX + r * math.cos(a), CY + r * math.sin(a)

    minutes = 60 - model.minutes_to_twelve  # where the minute hand is
    parts = [f'<circle class="julafton-clock-rim" cx="{CX}" cy="{CY}" r="{R}"/>']
    if model.minutes_to_twelve > 0:
        x1, y1 = at(minutes, R)
        x2, y2 = at(60, R)
        large = 1 if model.minutes_to_twelve > 30 else 0
        parts.append(f'<path class="julafton-clock-left" d="M{f(x1)} {f(y1)}A{R} {R} 0 {large} 1 {f(x2)} {f(y2)}"/>')
    else:
        parts.append(f'<circle class="julafton-clock-left" cx="{CX}" cy="{CY}" r="{R}"/>')
    for h in range(12):
        twelve = h == 0
        x1, y1 = at(h * 5, R - (17 if twelve else 11))
        x2, y2 = at(h * 5, R - 6)
        cls = " julafton-clock-mark--twelve" if twelve else ""
        parts.append(f'<line class="julafton-clock-mark{cls}" x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}"/>')
    hx, hy = at(minutes / 12 + 55, R * 0.5)
    mx, my = at(minutes, R * 0.78)
    parts.append(f'<line class="julafton-clock-hand julafton-clock-hand--hour" x1="{CX}" y1="{CY}" x2="{f(hx)}" y2="{f(hy)}"/>')
    parts.append(f'<line class="julafton-clock-hand" x1="{CX}" y1="{CY}" x2="{f(mx)}" y2="{f(my)}"/>')
    parts.append(f'<circle class="julafton-clock-hub" cx="{CX}" cy="{CY}" r="4.5"/>')
    return f'<svg viewBox="0 0 196 160" {SVG}>{"".join(parts)}</svg>'


# ── The new-year rockets ──────────────────────────────────────────────────────────────────────────────────

ROCKETS = 6  # one for each day from juldagen to nyårsafton


def rockets(days: int) -> str:
    """As many rockets on the ground as there are days to nyårsafton; the days gone by have burst above them."""
    GROUND, R = 150, 17
    gone = ROCKETS - max(0, min(ROCKETS, days))
    parts = [f'<rect class="julafton-rocket-ground" x="4" y="{GROUND}" width="188" height="4" rx="2"/>']
    for i in range(ROCKETS):
        x = 18 + 32 * i
        if i >= gone:
            parts.append(f'<g class="julafton-rocket-standing" transform="translate({x} 102)">'
                         '<line class="julafton-rocket-stick" x1="0" y1="20" x2="0" y2="48"/>'
                         '<rect class="julafton-rocket-body" x="-7" y="-8" width="14" height="32" rx="2"/>'
                         '<rect class="julafton-rocket-band" x="-7" y="3" width="14" height="5"/>'
                         '<path class="julafton-rocket-nose" d="M-10 -8L0 -25L10 -8Z"/></g>')
            continue
        y = 62 if i % 2 else 32  # every other one higher, so the bursts have room
        parts.append(f'<line class="julafton-rocket-trail" x1="{x}" y1="{y + R + 7}" x2="{x}" y2="{GROUND - 8}"/>')
        rays = []
        for k in range(12):
            a = math.pi * 2 * k / 12
            r1, r2 = R * 0.28, (R if k % 2 == 0 else R * 0.72)
            rays.append(f'<line x1="{f(x + r1 * math.cos(a))}" y1="{f(y + r1 * math.sin(a))}" '
                        f'x2="{f(x + r2 * math.cos(a))}" y2="{f(y + r2 * math.sin(a))}"/>')
        parts.append(f'<g class="julafton-burst julafton-burst--{i % 5}">{"".join(rays)}</g>')
    return f'<svg viewBox="0 0 196 160" {SVG}>{"".join(parts)}</svg>'


def year(number: int) -> str:
    """The new year in figures, for its first week."""
    return (f'<svg viewBox="0 0 196 160" {SVG}>'
            f'<text class="julafton-year-figures" x="98" y="108" text-anchor="middle">{number}</text></svg>')


# ── The star and the sun ──────────────────────────────────────────────────────────────────────────────────

def star() -> str:
    """A seven-pointed adventsstjärna: the row's fixed ornament."""
    C, POINTS = 80, 7
    pts = []
    for i in range(POINTS * 2):
        r = 72 if i % 2 == 0 else 30
        a = math.pi * i / POINTS - math.pi / 2
        pts.append(f"{f(C + r * math.cos(a))},{f(C + r * math.sin(a))}")
    return (f'<svg viewBox="0 0 160 160" {SVG}><defs><radialGradient id="julafton-starglow">'
            '<stop offset="0%" stop-color="var(--jul-gold)" stop-opacity="0.5"/>'
            '<stop offset="100%" stop-color="var(--jul-gold)" stop-opacity="0"/>'
            f'</radialGradient></defs><circle cx="{C}" cy="{C}" r="56" fill="url(#julafton-starglow)"/>'
            f'<polygon class="julafton-star-shape" points="{" ".join(pts)}"/></svg>')


def sun() -> str:
    """Midsommar's ornament where the star hangs. Its size (small in January, full by midsommar) is set by the
    template from the pole's progress."""
    C = 80
    rays = []
    for i in range(12):
        a = math.pi * 2 * i / 12
        r1, r2 = 44, (70 if i % 2 == 0 else 60)
        rays.append(f'<line class="julafton-sun-ray" x1="{f(C + r1 * math.cos(a))}" y1="{f(C + r1 * math.sin(a))}" '
                    f'x2="{f(C + r2 * math.cos(a))}" y2="{f(C + r2 * math.sin(a))}"/>')
    return (f'<svg viewBox="0 0 160 160" {SVG}><defs><radialGradient id="julafton-sunglow">'
            '<stop offset="0%" stop-color="var(--jul-sun)" stop-opacity="0.55"/>'
            '<stop offset="100%" stop-color="var(--jul-sun)" stop-opacity="0"/>'
            f'</radialGradient></defs><circle cx="{C}" cy="{C}" r="78" fill="url(#julafton-sunglow)"/>'
            f'<g class="julafton-sun-rays">{"".join(rays)}</g>'
            f'<circle class="julafton-sun-disc" cx="{C}" cy="{C}" r="34"/></svg>')


# ── The fireworks ─────────────────────────────────────────────────────────────────────────────────────────

# x and y as a share of the row, size as a share of its height, and colour: the bursts that stand still on
# nyårsafton when nothing moves (no script, animation off, or reduced motion)
STILL_BURSTS = [(0.1, 0.5, 0.34, 0), (0.24, 0.4, 0.28, 2), (0.4, 0.55, 0.3, 3),
                (0.62, 0.42, 0.3, 1), (0.78, 0.55, 0.34, 4), (0.91, 0.4, 0.28, 0)]


def burst(colour: int) -> str:
    """One burst in a unit box (-1.2..1.2): rays out from the centre, every other one a little shorter."""
    out = []
    for i in range(12):
        a = math.pi * 2 * i / 12
        r1, r2 = 0.28, (1 if i % 2 == 0 else 0.72)
        out.append(f'<line x1="{r1 * math.cos(a):.3f}" y1="{r1 * math.sin(a):.3f}" '
                   f'x2="{r2 * math.cos(a):.3f}" y2="{r2 * math.sin(a):.3f}"/>')
        out.append(f'<circle cx="{1.12 * math.cos(a + 0.26):.3f}" cy="{1.12 * math.sin(a + 0.26):.3f}" r="0.06"/>')
    return (f'<svg class="julafton-burst julafton-burst--{colour % 5}" viewBox="-1.2 -1.2 2.4 2.4" {SVG}>'
            f'{"".join(out)}</svg>')


def still_fireworks() -> str:
    """Bursts placed in the row by CSS, each sized by the row's height."""
    return "".join(
        f'<span class="julafton-still-burst" style="left:{x * 100:g}%;top:{y * 100:g}%;--size:{size}">{burst(c)}</span>'
        for x, y, size, c in STILL_BURSTS)
