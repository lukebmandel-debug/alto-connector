"""Retro's scenery backgrounds: eight Art Deco nights (Luke 2026-12-03, from eight pictures he sent: "Use these as inspiration to build new
backgrounds for retro, don't just directly copy them"; the second round "follow the originals much more closely"; v2 mocks approved: "good for now
on retro, release"). One scene per picture, matched in scene, mood, palette and depth, each drawn here from scratch as flat vector SVG, nothing
traced and no layout copied, no people as the subject (only tiny silhouettes for scale), no text or logos.

Light without blur (WebKit): bloom is layered radial gradients, searchlights are three nested translucent wedges, reflections are broken
vertical dashes, the moon's or sun's path is a ladder of short dashes widening toward the viewer. Each scene is one 1600x1000 picture laid
"cover" over the window at its own focal point (FOCAL), so a phone shows its strongest part; retro_backgrounds.py adds the reading-column
scrim, a fine grain tile and Retro's gilt frame, and carries each picture ONCE in the hosted Retro script (ORG/notes-art/retro-bg-deco/v2).
"""
from __future__ import annotations

import math
import random

W, H = 1600, 1000

def f(v): return f"{v:.0f}" if abs(v - round(v)) < .05 else f"{v:.1f}"

# ── shared defs: bloom gradients, beam gradient, column / gold strip gradients ──
def defs(pal):
    g = pal
    return (
     f"<radialGradient id='bw'><stop offset='0' stop-color='{g['glow']}' stop-opacity='.75'/><stop offset='.35' stop-color='{g['glow']}' stop-opacity='.22'/><stop offset='1' stop-color='{g['glow']}' stop-opacity='0'/></radialGradient>"
     f"<radialGradient id='bm'><stop offset='0' stop-color='#fff4d6' stop-opacity='.55'/><stop offset='.3' stop-color='#cdbfe8' stop-opacity='.16'/><stop offset='1' stop-color='#cdbfe8' stop-opacity='0'/></radialGradient>"
     f"<radialGradient id='bs'><stop offset='0' stop-color='#ffcf7a' stop-opacity='.8'/><stop offset='.3' stop-color='#ff8a5c' stop-opacity='.3'/><stop offset='1' stop-color='#ff6a5c' stop-opacity='0'/></radialGradient>"
     "<linearGradient id='bb' x1='0' y1='1' x2='0' y2='0'><stop offset='0' stop-color='#fff3d0' stop-opacity='.42'/><stop offset='.55' stop-color='#fff3d0' stop-opacity='.12'/><stop offset='1' stop-color='#fff3d0' stop-opacity='0'/></linearGradient>"
     f"<linearGradient id='col' x1='0' y1='0' x2='1' y2='0'><stop offset='0' stop-color='{g['colD']}'/><stop offset='.45' stop-color='{g['colL']}'/><stop offset='.6' stop-color='#fff3d4'/><stop offset='1' stop-color='{g['colD']}'/></linearGradient>"
     f"<linearGradient id='gs' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{g['glow']}' stop-opacity='.4'/><stop offset='.5' stop-color='#fff1c8'/><stop offset='1' stop-color='{g['glow']}'/></linearGradient>"
     f"<linearGradient id='rf' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{g['glow']}' stop-opacity='.7'/><stop offset='1' stop-color='{g['glow']}' stop-opacity='0'/></linearGradient>"
     f"<linearGradient id='hz' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{g['haze']}' stop-opacity='0'/><stop offset='.5' stop-color='{g['haze']}' stop-opacity='.55'/><stop offset='1' stop-color='{g['haze']}' stop-opacity='0'/></linearGradient>"
     "<linearGradient id='tw' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#f3ead6'/><stop offset='.6' stop-color='#f6dcae'/><stop offset='1' stop-color='#ffc978'/></linearGradient>"
     "<linearGradient id='td' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#4a4670'/><stop offset='1' stop-color='#1c1a36'/></linearGradient>"
     "<linearGradient id='fl' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#000' stop-opacity='0'/><stop offset='1' stop-color='#000' stop-opacity='.55'/></linearGradient>")

def sky(stops):
    s = "".join(f"<stop offset='{o}' stop-color='{c}'/>" for o, c in stops)
    return f"<linearGradient id='sk' x1='0' y1='0' x2='0' y2='1'>{s}</linearGradient>", f"<rect width='{W}' height='{H}' fill='url(#sk)'/>"

def stars(n, ymax, seed=1):
    r = random.Random(seed)
    return "".join(f"<circle cx='{r.randint(0,W)}' cy='{r.randint(0,ymax)}' r='{r.choice((.7,.9,1.2,1.6))}' fill='#fff' opacity='{r.choice((.3,.5,.75))}'/>" for _ in range(n))

def clouds(n, y0, y1, col, seed=2, op=.35):
    r = random.Random(seed)
    return "".join(f"<ellipse cx='{r.randint(0,W)}' cy='{r.randint(y0,y1)}' rx='{r.randint(90,260)}' ry='{r.choice((2.5,3.5,5))}' fill='{col}' opacity='{op*r.choice((.5,.8,1)):.2f}'/>" for _ in range(n))

def bloom(cx, cy, r, g="bw", op=1):
    return f"<circle cx='{f(cx)}' cy='{f(cy)}' r='{f(r)}' fill='url(#{g})' opacity='{op}'/>"

def moon(cx, cy, r, col="#f6ecd0"):
    return bloom(cx, cy, r * 6, "bm") + f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='{col}'/>"

def sun(cx, cy, r, hz):   # a low sun cut by the horizon at y=hz
    return (bloom(cx, hz, r * 7, "bs") + f"<clipPath id='sc'><rect width='{W}' height='{hz}'/></clipPath>"
            f"<circle cx='{cx}' cy='{hz - r*.45:.0f}' r='{r}' fill='#ffe0a0' clip-path='url(#sc)'/>")

def beam(x, y, ang, L=1100, w=60):
    s = f"<g transform='translate({f(x)} {f(y)}) rotate({ang})'>"
    for k, o in ((1, .5), (.55, .7), (.22, 1)):
        s += f"<path d='M-3 0L{f(-w*k)} {-L}L{f(w*k)} {-L}L3 0Z' fill='url(#bb)' opacity='{o}'/>"
    return s + "</g>"

def haze(y, h, op=1):
    return f"<rect x='0' y='{f(y)}' width='{W}' height='{f(h)}' fill='url(#hz)' opacity='{op}'/>"

def hills(pts, col, base=H):
    d = "M" + "L".join(f"{x} {y}" for x, y in pts) + f"L{pts[-1][0]} {base}L{pts[0][0]} {base}Z"
    return f"<path d='{d}' fill='{col}'/>"

def town(x0, x1, y, n, seed=3, col="#ffd98a"):
    r = random.Random(seed)
    return "".join(f"<circle cx='{r.uniform(x0,x1):.0f}' cy='{y + r.uniform(-6,6):.0f}' r='{r.choice((.9,1.2,1.6))}' fill='{col}' opacity='{r.choice((.5,.8,1))}'/>" for _ in range(n))

def water(y0, top, bot, ripples=60, seed=4, col="#ffffff"):
    r = random.Random(seed)
    s = (f"<linearGradient id='wt' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{top}'/><stop offset='1' stop-color='{bot}'/></linearGradient>"
         f"<rect x='0' y='{y0}' width='{W}' height='{H-y0}' fill='url(#wt)'/>")
    for _ in range(ripples):
        y = r.uniform(y0 + 4, H); w = r.uniform(30, 160) * (1 + (y - y0) / 300)
        s += f"<rect x='{r.uniform(0,W):.0f}' y='{y:.0f}' width='{w:.0f}' height='1.2' fill='{col}' opacity='{r.uniform(.04,.12):.2f}'/>"
    return s

def path_of_light(x, y0, y1, spread=40, col="#fff1c8", n=34, seed=5, op=.85):
    """the moon's or sun's broken path on water: short dashes widening toward the viewer"""
    r = random.Random(seed); s = ""
    for i in range(n):
        t = i / n; y = y0 + (y1 - y0) * t ** 1.3; w = (8 + spread * t) * r.uniform(.5, 1.4)
        s += f"<rect x='{x - w/2 + r.uniform(-spread*t*.4, spread*t*.4):.0f}' y='{y:.0f}' width='{w:.0f}' height='{1.5 + 3*t:.1f}' fill='{col}' opacity='{op*(1 - .5*t)*r.uniform(.6,1):.2f}'/>"
    return s

def reflect(x, y0, h, w=6, seed=6, op=.7, col=None):
    """a long broken vertical gold reflection on a mirror floor or water"""
    r = random.Random(seed + int(x)); s = ""; y = y0
    while y < y0 + h:
        hh = r.uniform(4, 16); ww = w * r.uniform(.6, 1.6); t = (y - y0) / h
        s += f"<rect x='{x - ww/2:.1f}' y='{y:.0f}' width='{ww:.1f}' height='{hh:.0f}' fill='{col or 'url(#gs)'}' opacity='{op*(1-t)*r.uniform(.5,1):.2f}'/>"
        y += hh + r.uniform(2, 9)
    return s

def cypress(x, base, h, col, w=None):
    w = w or h * .09
    return f"<path d='M{f(x)} {f(base-h)}C{f(x+w*.8)} {f(base-h*.6)} {f(x+w*.6)} {f(base-h*.08)} {f(x+w*.42)} {f(base)}L{f(x-w*.42)} {f(base)}C{f(x-w*.6)} {f(base-h*.08)} {f(x-w*.8)} {f(base-h*.6)} {f(x)} {f(base-h)}Z' fill='{col}'/>"

def palm(x, base, h, col, lean=1, seed=7):
    r = random.Random(seed + int(x)); tx, ty = x + .12 * h * lean, base - h
    s = f"<path d='M{f(x-.025*h)} {f(base)}Q{f(x+.05*h*lean)} {f(base-h*.5)} {f(tx)} {f(ty)}L{f(tx+.02*h)} {f(ty+3)}Q{f(x+.07*h*lean)} {f(base-h*.5)} {f(x+.025*h)} {f(base)}Z' fill='{col}'/>"
    for a in range(-160, 181, 26):
        L = h * r.uniform(.28, .42)
        ex, ey = tx + L * math.cos(math.radians(a - 90)) * 1.1, ty + L * math.sin(math.radians(a - 90)) * .55 + L * .35
        mx, my = (tx + ex) / 2, min(ty, ey) - L * .25
        s += f"<path d='M{f(tx)} {f(ty)}Q{f(mx)} {f(my)} {f(ex)} {f(ey)}Q{f(mx)} {f(my+L*.12)} {f(tx)} {f(ty+4)}Z' fill='{col}'/>"
    return s

def figure(x, base, h, col, dress=None, hat=False):
    hw = h * .13
    s = f"<circle cx='{f(x)}' cy='{f(base-h+hw)}' r='{f(hw)}' fill='{col}'/>"
    if dress:
        s += f"<path d='M{f(x-hw*.9)} {f(base-h+hw*2.1)}L{f(x+hw*.9)} {f(base-h+hw*2.1)}L{f(x+hw*2.2)} {f(base)}L{f(x-hw*2.2)} {f(base)}Z' fill='{dress}'/>"
    else:
        s += f"<path d='M{f(x-hw*1.4)} {f(base-h+hw*2.1)}L{f(x+hw*1.4)} {f(base-h+hw*2.1)}L{f(x+hw*1.1)} {f(base)}L{f(x-hw*1.1)} {f(base)}Z' fill='{col}'/>"
    if hat:
        s += f"<rect x='{f(x-hw*1.7)}' y='{f(base-h+hw*.2)}' width='{f(hw*3.4)}' height='{f(hw*.5)}' fill='{col}'/>"
    return s

def strips(x, y, w, h, n, op=1):
    gap = w / (n + 1); s = ""
    for i in range(n):
        sx = x + gap * (i + 1)
        s += f"<rect x='{f(sx-2)}' y='{f(y+8)}' width='4' height='{f(h-16)}' fill='url(#gs)' opacity='{op}'/>"
    return s

def tower(cx, base, w, h, tiers, body, face, n=3, glowtop=True):
    """stepped deco tower: a darker side face, a pale lit front, vertical gold strips, bloom at the top"""
    s, y, ww, th = "", base, w, h / tiers
    for t in range(tiers):
        x = cx - ww / 2
        s += f"<rect x='{f(x)}' y='{f(y-th)}' width='{f(ww)}' height='{f(th+1)}' fill='url(#tw)'/>"
        s += f"<rect x='{f(x+ww*.62)}' y='{f(y-th)}' width='{f(ww*.38)}' height='{f(th+1)}' fill='url(#td)'/>"
        s += strips(x, y - th, ww * .62, th, max(1, n - t))
        y -= th; ww *= .74
    if glowtop: s += bloom(cx, y + 20, w * .8, "bw", .7)
    s += f"<rect x='{f(cx-2)}' y='{f(y-th*.8)}' width='4' height='{f(th*.8)}' fill='{face}'/>"
    return s, y - th * .8

def grid_glass(x, y, w, h, cols, rows, mull, edge, thick=10):
    s = ""
    for i in range(cols + 1):
        xx = x + w * i / cols
        s += f"<rect x='{f(xx-thick/2)}' y='{f(y)}' width='{thick}' height='{f(h)}' fill='{mull}'/><rect x='{f(xx+thick/2-1.5)}' y='{f(y)}' width='1.5' height='{f(h)}' fill='{edge}' opacity='.6'/>"
    for j in range(rows + 1):
        yy = y + h * j / rows
        s += f"<rect x='{f(x)}' y='{f(yy-thick*.3)}' width='{f(w)}' height='{f(thick*.6)}' fill='{mull}'/>"
    return s

def column(x, y, w, h, light=True):
    s = f"<rect x='{f(x)}' y='{f(y)}' width='{f(w)}' height='{f(h)}' fill='url(#col)'/>"
    if light:
        s += f"<rect x='{f(x+w*.5-3)}' y='{f(y)}' width='6' height='{f(h)}' fill='url(#gs)'/>" + bloom(x + w / 2, y + h * .5, w * 1.2, "bw", .45)
    return s

def stairs(x, y, n, dx, dy, w, tread, riser):
    s = ""
    for i in range(n):
        xx, yy = x + dx * i, y + dy * i
        s += f"<rect x='{f(xx)}' y='{f(yy)}' width='{f(w)}' height='{f(abs(dy))}' fill='{riser}'/><rect x='{f(xx)}' y='{f(yy)}' width='{f(w)}' height='2.5' fill='{tread}'/>"
    return s

def skyline(x0, x1, base, col, lit, seed=8, hmin=80, hmax=320):
    r = random.Random(seed); s = ""; x = x0
    while x < x1:
        w = r.randint(24, 60); h = r.randint(hmin, hmax)
        s += f"<rect x='{x}' y='{base-h}' width='{w}' height='{h}' fill='{col}'/>"
        if r.random() < .5:
            s += f"<rect x='{x+w*.25:.0f}' y='{base-h-h*.18:.0f}' width='{w*.5:.0f}' height='{h*.18+1:.0f}' fill='{col}'/>"
        for _ in range(int(h / 22)):
            s += f"<rect x='{x + r.randint(3, max(4,w-6))}' y='{base - r.randint(6, h-4)}' width='2.5' height='3' fill='{lit}' opacity='{r.choice((.5,.8,1))}'/>"
        x += w + r.randint(2, 14)
    return s

def rain(n, seed=9, op=.16):
    r = random.Random(seed)
    return "".join(f"<path d='M{r.randint(0,W)} {r.randint(0,H)}l-7 {r.randint(18,34)}' stroke='#d6defa' stroke-width='1' opacity='{op*r.choice((.5,.8,1)):.2f}'/>" for _ in range(n))

PAL = dict(glow="#ffd27a", colL="#e9dcc0", colD="#6b6274", haze="#8a7fb8")
INK = "#05060f"

# ───────────────────────── the eight scenes ─────────────────────────

def s01():  # moonlit palm conservatory over the sea
    d, b = sky([(0, "#0a1236"), (.35, "#1d2a5c"), (.55, "#3a3f78"), (.64, "#6a5a96"), (1, "#6a5a96")])
    b += stars(90, 420) + clouds(10, 300, 470, "#8f86c4", 21, .25) + moon(1120, 250, 34)
    b += hills([(560, 640), (700, 600), (820, 615), (980, 560), (1120, 600), (1300, 575), (1600, 610)], "#262a55") + town(600, 1600, 628, 90, 13)
    b += haze(560, 120, .8) + water(640, "#1d2556", "#090c22", 80) + path_of_light(1120, 642, 1000, 120, "#fff1c8", 46)
    # glass wall: arched panes with mullions, the bay seen through
    for i in range(5):
        x = 420 + i * 240
        b += f"<path d='M{x} 1000L{x} 220Q{x+120} 90 {x+240} 220L{x+240} 1000' fill='none' stroke='#0d0f22' stroke-width='14'/><path d='M{x+3} 1000L{x+3} 222Q{x+120} 96 {x+237} 222' fill='none' stroke='#d9b67a' stroke-width='1.5' opacity='.5'/>"
        b += "".join(f"<rect x='{x}' y='{y}' width='240' height='6' fill='#0d0f22'/>" for y in (380, 540))
        b += f"<rect x='{x+117}' y='220' width='6' height='780' fill='#0d0f22'/>"
    # left: lit cream columns, a terrace floor that mirrors them, palms in urns
    b += f"<rect x='0' y='0' width='430' height='1000' fill='#14112a'/>"
    for x in (40, 230):
        b += column(x, 0, 90, 800)
    b += f"<rect x='0' y='800' width='{W}' height='200' fill='#0b0c1d'/><rect x='0' y='800' width='{W}' height='3' fill='#d9b67a' opacity='.6'/>"
    b += "".join(reflect(x, 806, 190, 10, 1) for x in (85, 275)) + reflect(1120, 806, 190, 6, 2, .5)
    b += palm(150, 790, 330, INK, 1) + palm(380, 800, 420, INK, -1) + palm(1540, 810, 520, INK, -1)
    b += f"<path d='M120 800L180 800L170 760L130 760Z' fill='#2a2440'/>"
    b += cypress(1470, 805, 330, INK) + cypress(1405, 805, 250, INK)
    b += figure(520, 860, 46, INK) + figure(545, 860, 44, INK, "#a83a46") + figure(1300, 850, 34, INK)
    b += f"<rect x='0' y='800' width='{W}' height='200' fill='url(#fl)'/>"
    return d, b, "18% 50%"

def s02():  # 1930s airport hall at dusk, a prop plane outside
    d, b = sky([(0, "#141a48"), (.42, "#3c3478"), (.6, "#8a4f86"), (.7, "#e08a6a"), (.76, "#f6b47a"), (1, "#f6b47a")])
    b += clouds(14, 380, 640, "#ff9f8a", 22, .3) + beam(900, 760, -22, 900, 55) + beam(1300, 760, 14, 900, 50)
    b += f"<rect x='300' y='730' width='1300' height='40' fill='#191636'/>" + skyline(1180, 1600, 740, "#1b1838", "#ffd27a", 31, 30, 90)
    b += haze(690, 80, .7)
    b += f"<rect x='300' y='760' width='1300' height='240' fill='#1a1a3c'/>"   # the apron
    b += "".join(f"<circle cx='{x}' cy='{800 + (x%7)}' r='2.5' fill='#ffd27a'/>" for x in range(330, 1600, 54))
    # the plane: a generic twin prop airliner, silhouette with a lit cabin line
    b += ("<g transform='translate(900 735)'><path d='M-190 10Q-200 -14 -150 -22L160 -26Q205 -24 215 -4Q200 14 150 16L-150 18Q-185 18 -190 10Z' fill='#cfd3e2'/>"
          "<path d='M-150 -22L-205 -82L-180 -82L-120 -22Z' fill='#b9bdd0'/><path d='M-40 4L-110 70L-80 70L40 4Z' fill='#9ea3b8'/>"
          "<rect x='-130' y='-12' width='260' height='4' fill='#ffd27a' opacity='.9'/><circle cx='30' cy='22' r='14' fill='#2a2a40'/><circle cx='-60' cy='22' r='14' fill='#2a2a40'/>"
          "<path d='M-160 -2L180 -6' stroke='#c8323c' stroke-width='3'/></g>")
    b += grid_glass(300, 40, 1300, 760, 6, 5, "#0b0b1c", "#e2c486", 12)
    # hall: columns, a curved mezzanine with a lit edge, a mirror floor
    b += f"<rect x='0' y='0' width='300' height='1000' fill='#120f26'/>"
    for x in (40, 200):
        b += column(x, 0, 80, 820)
    b += "<path d='M0 300Q330 300 360 360Q330 420 0 420Z' fill='#e6d7b6'/><path d='M0 330Q300 330 330 372' fill='none' stroke='#ffd27a' stroke-width='4'/>"
    b += stairs(40, 560, 9, 26, 28, 120, "#ffd98a", "#2b2540")
    b += f"<rect x='0' y='800' width='{W}' height='200' fill='#0d0d22'/>"
    b += "".join(reflect(x, 806, 190, 10) for x in (80, 240)) + "".join(reflect(x, 806, 120, 3, 3, .45) for x in range(330, 1600, 108))
    b += "".join(f"<rect x='{x}' y='{830+i*30}' width='{180+i*40}' height='2' fill='#c8323c' opacity='{.4-.1*i:.2f}'/>" for i, x in enumerate((700, 640, 580)))
    b += figure(760, 880, 70, INK, hat=True) + f"<rect x='782' y='858' width='16' height='22' fill='{INK}'/>" + figure(700, 876, 64, INK, "#b23a46") + figure(470, 860, 50, INK) + figure(1180, 840, 38, INK, INK)
    b += f"<rect x='0' y='800' width='{W}' height='200' fill='url(#fl)'/>"
    return d, b, "62% 50%"

def s03():  # marina with a deco tower and searchlights, full moon
    d, b = sky([(0, "#070c26"), (.45, "#1b2152"), (.6, "#5b3a74"), (.66, "#c4627a"), (.7, "#e8907a"), (1, "#e8907a")])
    b += stars(110, 520, 5) + moon(430, 190, 40)
    for x, a in ((1060, -32), (1110, -14), (1180, 8), (1240, 26), (1300, 40)):
        b += beam(x, 560, a, 1000, 50)
    b += hills([(0, 690), (200, 650), (360, 672), (520, 640), (760, 680), (1000, 662), (1600, 690)], "#2a2152") + town(0, 1000, 690, 120, 14)
    b += haze(640, 90, .8)
    b += water(700, "#1f2a5a", "#05081a", 120) + path_of_light(430, 702, 1000, 90, "#fff1c8", 40, 7, .7)
    # the building on the quay: stepped white deco tower, a curved glazed pavilion, a red awning, lit windows
    t, top = tower(1170, 700, 230, 520, 5, "#3a3e62", "#e9e2cf", 4)
    b += t + f"<path d='M1170 {f(top)}L1170 {f(top-40)}L1200 {f(top-31)}L1170 {f(top-22)}Z' fill='#c8323c'/>"
    b += "<path d='M930 700L930 600L1060 600Q1110 600 1110 650L1110 700Z' fill='#e3dac4'/>" + "".join(f"<rect x='{x}' y='620' width='16' height='60' fill='#ffd27a' opacity='.9'/>" for x in range(945, 1100, 26))
    b += "<path d='M1290 700L1290 560L1600 560L1600 700Z' fill='#d8cfb8'/>" + "".join(f"<rect x='{x}' y='{y}' width='18' height='26' fill='#ffd27a'/>" for x in range(1305, 1600, 34) for y in (580, 630))
    b += "<path d='M1300 662L1480 662L1500 676L1290 676Z' fill='#c8323c'/>" + bloom(1180, 650, 360, "bw", .6)
    b += "".join(reflect(x, 704, 290, 7, 4, .8) for x in (1140, 1170, 1200, 960, 1010, 1060, 1340, 1420, 1500, 1570))
    # the quay with lamps, a yacht bow and masts in front, palms
    b += "<path d='M880 1000L1080 760L1600 760L1600 1000Z' fill='#cfc8b8'/><path d='M1080 760L1600 760L1600 772L1072 772Z' fill='#f1ead8'/>"
    b += "".join(f"<rect x='{x}' y='{y}' width='4' height='26' fill='{INK}'/><circle cx='{x+2}' cy='{y}' r='4' fill='#ffd98a'/>" + bloom(x + 2, y, 30, 'bw', .8) for x, y in ((1100, 770), (1200, 790), (1330, 820), (1480, 860)))
    b += figure(1250, 820, 44, INK) + figure(1272, 822, 42, INK, "#b23a46") + figure(1400, 860, 54, INK, hat=True)
    for x, h in ((120, 640), (230, 560), (330, 700), (470, 520), (560, 610)):
        b += f"<rect x='{x}' y='{1000-h}' width='3' height='{h}' fill='{INK}'/><rect x='{x-30}' y='{1000-h*.5}' width='60' height='2' fill='{INK}'/>"
    b += "<path d='M0 860L520 820Q600 830 640 880L600 1000L0 1000Z' fill='#0b0d1e'/><path d='M0 905L560 870' stroke='#c8323c' stroke-width='6'/><path d='M0 872L540 836' stroke='#e9e2cf' stroke-width='2' opacity='.6'/>"
    b += palm(1560, 790, 420, INK, -1) + palm(1460, 780, 300, INK, 1)
    return d, b, "70% 50%"

def s04():  # clifftop cinema at sunset over the sea
    d, b = sky([(0, "#101a48"), (.28, "#3a3a7a"), (.44, "#a0567e"), (.53, "#f07a5a"), (.58, "#ffb066"), (.6, "#ffd88a"), (1, "#ffd88a")])
    hz = 600
    b += clouds(16, 250, 560, "#ffb08a", 24, .35) + sun(1380, 604, 34, hz)
    b += beam(560, 330, -14, 900, 50) + beam(640, 330, 10, 900, 50)
    b += hills([(900, 600), (1020, 540), (1130, 575), (1260, 520), (1380, 560), (1480, 590), (1600, 600)], "#3d2f62", 620) + town(980, 1300, 590, 50, 15)
    b += water(600, "#6a4c84", "#0d0f2a", 90, 6, "#ffd0a0") + path_of_light(1380, 604, 1000, 140, "#ffd88a", 44, 8, .9)
    b += haze(560, 80, .6)
    # the cliff in tiers, receding coastline to the right
    b += hills([(0, 360), (160, 380), (300, 420), (420, 470), (560, 560), (700, 660), (820, 760), (900, 900), (960, 1000)], "#1a1430")
    b += hills([(820, 700), (900, 660), (980, 690), (1040, 740), (1080, 820), (1110, 1000)], "#130f24")
    # the cinema: stepped tower, a pale screen wall, lit terraces and stair
    t, top = tower(330, 420, 170, 380, 4, "#3b3560", "#efe4cc", 3)
    b += t + "<rect x='420' y='240' width='260' height='170' fill='#e7dcc6'/><rect x='440' y='258' width='220' height='130' fill='#fff3d6'/>" + bloom(550, 323, 230, "bw", .7)
    b += "<rect x='160' y='400' width='560' height='20' fill='#e7dcc6'/><rect x='160' y='420' width='560' height='4' fill='#ffd27a'/>"
    b += "".join(f"<rect x='{x}' y='{y}' width='{w}' height='14' fill='#e7dcc6'/><rect x='{x}' y='{y}' width='{w}' height='2.5' fill='#ffd27a'/>" for x, y, w in ((260, 480, 380), (330, 560, 330), (420, 640, 280)))
    b += stairs(560, 430, 16, 16, 30, 60, "#ffd98a", "#2a2342")
    b += "<path d='M230 400L330 380L330 400Z' fill='#c8323c'/>"
    for x, h in ((120, 260), (180, 200), (700, 240), (770, 180), (840, 300)):
        b += cypress(x, 470 + (x > 600) * 240, h, INK)
    b += figure(460, 400, 30, INK) + figure(478, 400, 30, INK, "#c8323c") + figure(600, 470, 26, INK)
    b += palm(80, 1000, 430, INK, 1) + cypress(250, 1000, 380, INK) + f"<path d='M0 900L400 940L380 1000L0 1000Z' fill='{INK}'/>"
    return d, b, "40% 50%"

def s05():  # grand lobby, crystal chandelier, skyline through the glass
    d, b = sky([(0, "#1a1a4c"), (.4, "#3f3578"), (.62, "#8a5288"), (.78, "#e08a78"), (.88, "#f0a87a"), (1, "#f0a87a")])
    b += clouds(12, 300, 620, "#ff9f8a", 26, .3)
    b += skyline(820, 1600, 880, "#221c40", "#ffd27a", 41, 140, 520)
    t, top = tower(1260, 880, 120, 700, 5, "#2e2850", "#cfc3dc", 3); b += t
    b += haze(700, 200, .5)
    b += grid_glass(800, 0, 800, 900, 5, 6, "#0a0a1a", "#e2c486", 12)
    # the hall: dark wall, lit columns, the curved balcony with a gold edge, the staircase
    b += "<rect x='0' y='0' width='800' height='1000' fill='#120e24'/>"
    for x in (80, 300, 560):
        b += column(x, 0, 90, 860)
    b += "<path d='M0 360Q420 360 470 430Q420 500 0 500Z' fill='#e6d7b6'/><path d='M0 392Q400 392 445 440' fill='none' stroke='#ffd27a' stroke-width='5'/>" + bloom(250, 440, 260, "bw", .45)
    b += stairs(120, 580, 10, 0, 30, 520, "#ffd98a", "#2c2440")
    # crystal chandelier: stacked glowing tiers, hung from the ceiling
    b += "<rect x='608' y='0' width='4' height='60' fill='#d9b67a'/>" + bloom(610, 200, 260, "bw", .8)
    for i, (w, h) in enumerate(((60, 40), (100, 46), (140, 52), (110, 40), (70, 34), (30, 26))):
        y = 60 + sum(hh for _, hh in ((60, 40), (100, 46), (140, 52), (110, 40), (70, 34), (30, 26))[:i])
        b += f"<path d='M{610-w/2} {y}L{610+w/2} {y}L{610+w*.4} {y+h}L{610-w*.4} {y+h}Z' fill='#fff1c8' opacity='.95'/>" + "".join(f"<rect x='{610-w/2+k*w/6:.0f}' y='{y}' width='2' height='{h}' fill='#d9b67a'/>" for k in range(1, 6))
    b += f"<rect x='0' y='860' width='{W}' height='140' fill='#0c0b1f'/><rect x='0' y='860' width='{W}' height='3' fill='#d9b67a' opacity='.6'/>"
    b += "".join(reflect(x, 866, 130, 10) for x in (125, 345, 605)) + reflect(1260, 866, 120, 5, 3, .4)
    b += "<rect x='1000' y='900' width='120' height='34' fill='#a8323c'/><rect x='1140' y='900' width='120' height='34' fill='#a8323c'/>"
    b += figure(380, 960, 80, INK, hat=True) + figure(420, 960, 76, INK, "#b23a46") + figure(250, 580, 34, INK) + figure(1060, 900, 40, INK)
    b += palm(760, 990, 240, INK, -1)
    return d, b, "45% 50%"

def s06():  # mountain rail station in the rain
    d, b = sky([(0, "#0a1030"), (.5, "#1c2350"), (1, "#3a3f6a")])
    b += clouds(18, 120, 520, "#8790b8", 27, .3)
    b += "<path d='M300 520L520 230L590 290L660 200L820 430L1000 520Z' fill='#d7dcec'/><path d='M520 230L560 300L600 270L660 200L700 300L640 320L580 360Z' fill='#f2f4fb'/>"
    b += hills([(0, 520), (180, 470), (360, 520), (1000, 520), (1180, 470), (1400, 520), (1600, 500)], "#2c3360")
    b += haze(440, 160, 1)
    # misty pine forests in two layers
    r = random.Random(16)
    for layer, (y, col, hmin, hmax) in enumerate(((620, "#1e2448", 60, 120), (720, "#121630", 90, 180))):
        x = -20
        while x < 1620:
            h = r.randint(hmin, hmax); b += f"<path d='M{x} {y-h}L{x+h*.22:.0f} {y}L{x-h*.22:.0f} {y}Z' fill='{col}'/>"; x += r.randint(14, 34)
        b += f"<rect x='0' y='{y}' width='{W}' height='{1000-y}' fill='{col}'/>" + haze(y - 60, 100, .8)
    # the viaduct
    b += "<rect x='200' y='560' width='600' height='14' fill='#3a4272'/>" + "".join(f"<path d='M{x} 640L{x} 590A30 30 0 0 1 {x+60} 590L{x+60} 640' fill='none' stroke='#3a4272' stroke-width='10'/>" for x in range(210, 790, 72))
    # the station: clock tower, glazed hall, lit canopy over a wet platform
    t, top = tower(1250, 820, 200, 700, 4, "#2a2e52", "#e3dccb", 3); b += t
    b += "<circle cx='1250' cy='300' r='44' fill='#fff1c8'/>" + bloom(1250, 300, 200, "bw", .8) + "<circle cx='1250' cy='300' r='40' fill='none' stroke='#2a2e52' stroke-width='3'/><path d='M1250 300L1250 270M1250 300L1270 312' stroke='#2a2e52' stroke-width='4' stroke-linecap='round'/>"
    b += "<path d='M1000 820L1000 600L1600 600L1600 820Z' fill='#1a1c38'/>" + grid_glass(1360, 620, 240, 200, 4, 3, "#0b0b1c", "#e2c486", 6) + "<rect x='1362' y='622' width='236' height='196' fill='#ffd27a' opacity='.35'/>"
    b += "<path d='M760 640L1600 640L1600 680L700 680Q700 640 760 640Z' fill='#0e0f22'/><rect x='700' y='676' width='900' height='5' fill='#ffd98a'/>" + "".join(bloom(x, 690, 70, "bw", .8) + f"<rect x='{x-20}' y='681' width='40' height='4' fill='#fff1c8'/>" for x in range(800, 1600, 130))
    b += f"<rect x='0' y='820' width='{W}' height='180' fill='#0c0d20'/>" + "".join(reflect(x, 826, 170, 8, 9, .65) for x in range(800, 1600, 130)) + reflect(1250, 826, 170, 10, 4, .6)
    b += figure(1080, 830, 50, INK, "#b23a46") + figure(1180, 826, 46, INK, hat=True) + figure(1420, 826, 40, INK)
    # the streamliner coming in on the left: rounded nose, lit windows, a red stripe, its headlight
    b += ("<path d='M0 760L560 760Q640 760 680 800Q700 830 680 860L0 860Z' fill='#d9dbe6'/><path d='M0 760L560 760Q640 760 680 800L0 800Z' fill='#2a2c48'/>"
          "<rect x='0' y='826' width='680' height='10' fill='#c8323c'/>" + "".join(f"<rect x='{x}' y='808' width='34' height='12' fill='#ffd98a'/>" for x in range(20, 560, 52))
          + bloom(668, 830, 160, "bw", 1) + "<circle cx='668' cy='830' r='9' fill='#fff8e0'/>")
    b += reflect(668, 866, 130, 12, 2, .8)
    b += rain(220, 10, .2)
    return d, b, "62% 50%"

def s07():  # pool hall with diving towers, city through the glass
    d, b = sky([(0, "#0c1236"), (.6, "#1e2556"), (1, "#3a3c78")])
    b += stars(50, 400, 9) + skyline(700, 1600, 760, "#1c2148", "#ffd27a", 51, 160, 560)
    t, top = tower(1180, 760, 130, 700, 5, "#26284c", "#bfc8e0", 3); b += t
    b += haze(560, 200, .5) + grid_glass(640, 0, 960, 760, 6, 6, "#081018", "#cfe9e0", 12)
    b += "<rect x='0' y='0' width='640' height='1000' fill='#14233a'/>"
    b += column(560, 0, 70, 780)
    # the diving tower: a pale stepped stack of platforms, red stripe, lit undersides, a ladder
    b += "<rect x='120' y='120' width='90' height='660' fill='#e6e2d4'/><rect x='190' y='120' width='20' height='660' fill='#9aa0b4'/><rect x='150' y='120' width='10' height='660' fill='#c8323c'/>"
    for y, w in ((200, 260), (380, 220), (560, 180)):
        b += f"<rect x='120' y='{y}' width='{w}' height='18' fill='#f0ece0'/><rect x='120' y='{y+18}' width='{w}' height='4' fill='#ffd98a'/>" + bloom(120 + w * .6, y + 22, 90, "bw", .6) + f"<path d='M{120+w-10} {y}l0 -40' stroke='#d9dde8' stroke-width='3'/><path d='M{120+w-60} {y-40}L{120+w-10} {y-40}' stroke='#d9dde8' stroke-width='3'/>"
    b += figure(330, 380, 30, INK, "#c8323c") + figure(355, 200, 30, INK)
    b += "".join(f"<rect x='{x}' y='{1000-h}' width='14' height='{h}' fill='#cfc9b8'/><rect x='{x+5}' y='{1000-h}' width='4' height='{h}' fill='#c8323c'/>" for x, h in ((420, 260),))
    # the pool: teal water with gold and red reflections, loungers along the far edge
    b += "<rect x='0' y='780' width='1600' height='22' fill='#e9e4d6'/>" + "".join(f"<rect x='{x}' y='766' width='44' height='12' fill='#c8323c'/>" for x in range(700, 1560, 90))
    b += water(802, "#0f5160", "#05141e", 140, 12, "#bff4f0")
    b += "".join(reflect(x, 806, 190, 8, 5, .65) for x in (165, 595, 1180)) + "".join(reflect(x, 806, 150, 3, 6, .4, "#c8323c") for x in (155, 427))
    b += "".join(reflect(x, 806, 140, 2.5, 7, .35) for x in range(760, 1600, 70))
    b += palm(680, 790, 260, INK, 1) + palm(1560, 790, 360, INK, -1) + palm(1000, 780, 200, INK, 1)
    return d, b, "48% 50%"

def s08():  # clifftop terrace restaurant at dusk over the sea
    d, b = sky([(0, "#0b143e"), (.28, "#2b3270"), (.42, "#7a4f86"), (.5, "#e8846a"), (.54, "#f8b072"), (.56, "#ffd08a"), (1, "#ffd08a")])
    hz = 560
    b += clouds(14, 260, 520, "#ffb08a", 28, .35) + sun(1420, 566, 26, hz)
    b += hills([(1000, 560), (1120, 500), (1240, 530), (1360, 490), (1600, 520)], "#3a2f62", 580) + town(1020, 1500, 548, 80, 17)
    b += water(560, "#6c5088", "#0b0e2a", 100, 8, "#ffd0a0") + path_of_light(1420, 566, 1000, 150, "#ffd88a", 46, 9, .9)
    b += haze(520, 80, .5)
    # the building: stepped lit tower, a curved terrace with a balustrade, tables with lamps
    t, top = tower(700, 700, 220, 620, 5, "#2e2a52", "#efe5cf", 4); b += t
    b += "<path d='M300 700L300 560L620 560Q680 560 680 620L680 700Z' fill='#e6dcc6'/>" + "".join(f"<rect x='{x}' y='580' width='14' height='100' fill='#ffd27a'/>" for x in range(320, 640, 26)) + bloom(480, 630, 300, "bw", .6)
    b += "<path d='M100 760Q700 700 1100 760L1100 790Q700 730 100 790Z' fill='#efe5cf'/><path d='M100 760Q700 700 1100 760' fill='none' stroke='#ffd27a' stroke-width='3'/>"
    b += "".join(f"<rect x='{x}' y='{742 - 50*(1-((x-600)/500)**2):.0f}' width='5' height='22' fill='#e6dcc6'/>" for x in range(110, 1100, 18))
    b += "<path d='M0 790L1100 790L1200 1000L0 1000Z' fill='#110e24'/>"
    for x in (420, 640, 860):
        b += f"<rect x='{x-34}' y='840' width='68' height='6' fill='#e6dcc6'/><rect x='{x-2}' y='846' width='4' height='40' fill='#e6dcc6'/>" + bloom(x, 826, 60, "bw", 1) + f"<circle cx='{x}' cy='828' r='5' fill='#fff1c8'/>"
        b += figure(x - 50, 890, 50, INK) + figure(x + 50, 890, 48, INK, "#b23a46" if x == 640 else INK)
    b += stairs(900, 800, 8, 30, 24, 90, "#ffd98a", "#221c3a")
    b += cypress(150, 790, 360, INK) + cypress(230, 790, 260, INK) + cypress(1040, 780, 300, INK) + palm(40, 1000, 420, INK, 1) + palm(1180, 1000, 300, INK, -1)
    b += "<path d='M560 560L600 545L560 530Z' fill='#c8323c'/>" + f"<rect x='560' y='530' width='3' height='30' fill='{INK}'/>"
    b += "".join(reflect(x, 800, 190, 6, 3, .4) for x in (420, 640, 860))
    return d, b, "45% 50%"


# id: (picture number, picker name, drawing, focal point x% y% for "cover", ground colour)
SCENERY = {
    "r-scene-conservatory": ("01", "Conservatory", s01, "18% 50%"),
    "r-scene-aerodrome": ("02", "Aerodrome", s02, "62% 50%"),
    "r-scene-marina": ("03", "Marina", s03, "70% 50%"),
    "r-scene-cliff": ("04", "Cliff Cinema", s04, "40% 50%"),
    "r-scene-lobby": ("05", "Grand Lobby", s05, "45% 50%"),
    "r-scene-station": ("06", "Mountain Station", s06, "62% 50%"),
    "r-scene-pool": ("07", "Diving Pool", s07, "48% 50%"),
    "r-scene-terrace": ("08", "Terrace", s08, "45% 50%"),
}
GROUND = "#070a1c"


def inner(sid: str) -> tuple[str, str]:
    """(defs, body) of one scene, in its own 1600x1000 space"""
    d, b, _ = SCENERY[sid][2]()
    return defs(PAL) + d, b


def picture(sid: str) -> str:
    """the scene as one SVG document"""
    d, b = inner(sid)
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' preserveAspectRatio='xMidYMid slice'><defs>{d}</defs>{b}</svg>"


GRAIN = ("<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' "
         "numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .07 0'/></filter>"
         "<rect width='160' height='160' filter='url(#n)'/></svg>")
# the reading column's scrim (Board B-1203-RETROBG-GO: "The central scrim keeps the cards readable"): across a wide window a column
# darkest in the middle; on an upright phone, where the column is the whole width, an even veil
SCRIM = {
    "land": ((.14, 0), (.30, .42), (.50, .50), (.70, .42), (.86, 0)),
    "short": ((.10, 0), (.26, .42), (.50, .50), (.74, .42), (.90, 0)),
    "port": ((0, .46), (1, .46)),
}


def scrim_css(fr: str) -> str:
    stops = SCRIM[fr]
    if len(stops) == 2:
        return f"linear-gradient(rgba(3,4,10,{stops[0][1]}),rgba(3,4,10,{stops[1][1]}))"
    return "linear-gradient(90deg," + ",".join(f"rgba(3,4,10,{a}) {o*100:.0f}%" for o, a in stops) + ")"
