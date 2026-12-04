"""Backgrounds of the Amber style (amber.py): its own eight, offered only while a page is in Amber.

Luke, 2026-12-04, on the Board's pairs sheets (ORG/notes-art/style-4/mock-amber-pairs-1/2.png): "That's all good, with the exception of the
lit panels ... please add that in [the sunken seating area] ... then push it out". The art is the approved mock art, ported as it is from
the design seat's harness (ORG/notes-art/style-4/harness: bgs.py, v3.py, pitart.py): original flat scenes in the 70s/80s amber mood of
Luke's inspiration pictures, no photograph and nothing copied. Each scene has a dark and a light version; Lit panels and Disc city also
draw a separate phone scene (390 x 780), which the hosted script lays over the desktop one on a narrow screen (amber.py PHONE_CSS).

Each background goes with one card shape (Luke's approved pairs): A Lit panel, B Poster, C Wireframe (amber.py CARD_CSS).
Like Holographic's (holo_backgrounds.py) the page's catalog never carries them: the hosted Amber script adds them while the style is on.
"""
from __future__ import annotations

from urllib.parse import quote

GROUP = "Amber"


def _uri(s: str) -> str:
    # attributes in single quotes, and only what a quoted CSS url() needs escaped (#, %, <, >, the double quote)
    return 'url("data:image/svg+xml,' + quote(s.replace('"', "'"), safe=" '=/:;,.-()!") + '")'


def svg(w, h, body, par="xMidYMid slice"):
    return _uri("<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d' viewBox='0 0 %d %d' preserveAspectRatio='%s'>%s</svg>" % (w, h, w, h, par, body))


# the film grain over every scene (a tile, drawn once by the browser)
GRAIN = _uri("<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' "
             "numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='180' height='180' filter='url(#n)' opacity='.16'/></svg>")


# ── the art, as approved (harness/bgs.py art, v3.py art3, pitart.py pit) ──

def art(dark, name):
    D=dark
    ground='#1c1512' if D else '#c9a77c'
    def g(id_, stops, kind='radial', extra=''):
        t='radialGradient' if kind=='radial' else 'linearGradient'
        return "<%s id='%s' %s>%s</%s>"%(t,id_,extra,''.join("<stop offset='%s' stop-color='%s' stop-opacity='%s'/>"%s for s in stops),t)
    full="<rect x='0' y='0' width='1440' height='900' fill='%s'/>"
    b=full%ground
    lamp='#ffd9a8'; amber='#f0a35e'; orange='#c4532a'
    ink='#f3d3a6' if D else '#5c3a24'
    if name=='vault':      # 03: nested arches receding to one hanging sphere
        b=full%('#3a1c10' if D else '#d9a066')
        for i,(w,top) in enumerate([(1320,20),(1040,120),(800,210),(590,295),(420,370),(290,440)]):
            c=(['#4a2312','#5e2c15','#74371a','#8e4520','#a95527','#c46a33'] if D else ['#d39556','#dca365','#e4b176','#ebc088','#f1ce9b','#f7dcb0'])[i]
            b+="<path d='M%d 900V%d C%d %d %d %d 720 %d C%d %d %d %d %d %d V900Z' fill='%s'/>"%(720-w/2,top+w*.42,720-w/2,top+w*.08,720-w*.3,top,top,720+w*.3,top,720+w/2,top+w*.08,720+w/2,top+w*.42,c)
        b+="<line x1='720' y1='440' x2='720' y2='660' stroke='%s' stroke-width='1.5' opacity='.6'/>"%ink
        b+=g('o',[(0,lamp,1),(.34,amber,.75),(1,amber,0)])+"<circle cx='720' cy='700' r='190' fill='url(#o)'/><circle cx='720' cy='700' r='46' fill='%s'/>"%('#ffe6bf' if D else '#fff3dc')
        b+="<rect y='790' width='1440' height='110' fill='%s' opacity='.35'/>"%('#1c0d07' if D else '#8a5a30')
    elif name=='window':   # 04: a gridded window at dusk, its light across the floor
        b=full%('#170f0b' if D else '#b8946a')
        b+=g('w',[(0,'#ffcf8f' if D else '#fff1d4',1),(.6,'#e08a45' if D else '#f4c98e',1),(1,'#7a3318' if D else '#d99a60',1)],'linear',"x1='0' y1='0' x2='0' y2='1'")
        b+="<rect x='60' y='60' width='640' height='680' fill='url(#w)' opacity='%s'/>"%(.72 if D else .95)
        fr='#170f0b' if D else '#7a5334'
        b+=''.join("<rect x='%d' y='60' width='11' height='680' fill='%s'/>"%(60+i*105,fr) for i in range(7))
        b+=''.join("<rect x='60' y='%d' width='640' height='11' fill='%s'/>"%(60+i*134,fr) for i in range(6))
        for i in range(6):
            x=60+i*108; b+="<polygon points='%d,760 %d,760 %d,900 %d,900' fill='%s' opacity='.2'/>"%(x,x+82,x+82+330,x+330,amber if D else '#fff1d4')
    elif name=='lens':     # 05: a floating lens over a dim floor
        b=full%('#150e0b' if D else '#caa87e')
        b+=g('h',[(0,amber,.55 if D else .7),(1,amber,0)])+"<ellipse cx='720' cy='250' rx='640' ry='280' fill='url(#h)'/>"
        b+=g('l',[(0,'#ffe2b8',1),(.7,'#f6ab64',1),(1,'#d8662f',1)],'linear',"x1='0' y1='0' x2='0' y2='1'")
        b+="<path d='M420 300 C440 170 560 105 720 105 C890 105 1010 180 1030 300 C940 335 520 335 420 300Z' fill='url(#l)' opacity='%s'/>"%(.9 if D else 1)
        b+="<path d='M-40 690 Q720 560 1480 690' fill='none' stroke='%s' stroke-width='2.5'/>"%amber
        b+="<path d='M-40 690 Q720 560 1480 690 V900 H-40Z' fill='%s' opacity='.55'/>"%('#0e0806' if D else '#a98558')
        for r,(y,w,n) in enumerate([(700,70,6),(752,96,6),(818,128,6)]):
            for i in range(n):
                x=720+(i-n/2+.5)*(w*1.22)-w/2
                b+="<rect x='%d' y='%d' width='%d' height='%d' rx='%d' fill='%s' stroke='%s' stroke-opacity='.5'/>"%(x,y,w,w*.42,w*.14,'#24150f' if D else '#8f6a45',amber)
    elif name=='ring':     # 07: one ring lamp in the dark
        b=full%('#120b08' if D else '#cfae84')
        b+=g('p',[(0,orange,.42),(1,orange,0)])+"<ellipse cx='720' cy='330' rx='760' ry='330' fill='url(#p)'/>"
        for w,o in [(64,.07),(40,.14),(22,.35)]:
            b+="<ellipse cx='720' cy='235' rx='520' ry='92' fill='none' stroke='%s' stroke-width='%d' opacity='%s'/>"%(amber,w,o)
        b+="<ellipse cx='720' cy='235' rx='520' ry='92' fill='none' stroke='%s' stroke-width='11' stroke-dasharray='790 14'/>"%('#ffc98a' if D else '#fff0d6')
        b+="<ellipse cx='720' cy='800' rx='560' ry='80' fill='%s' opacity='.14'/>"%amber
    elif name=='sun':      # Solstice art in Amber's colours
        ink2='#c9a77c' if D else '#2a211b'
        b+="<circle cx='120' cy='1210' r='640' fill='%s'/><g stroke='%s' stroke-width='7' opacity='%s'>"%(orange,ink2,.7 if D else 1)
        b+=''.join("<line x1='%d' y1='900' x2='1440' y2='%d'/>"%(560+i*34,520+i*34) for i in range(12))+"</g>"
    elif name=='sphere':   # Meridian art
        w='#f1e4cd' if D else '#6b4a30'
        rib=''.join("<path d='M720 470 C 340 470 330 %d -40 %d'/>"%(y,y) for y in range(-40,961,100))
        rib+=''.join("<path d='M720 470 C 1100 470 1110 %d 1480 %d'/>"%(y,y) for y in range(-40,961,100))
        ring=''.join("<rect x='%d' y='%d' width='%d' height='%d' rx='%d'/>"%(720-a,470-a*.62,2*a,2*a*.62,a*.25) for a in (190,330,500,720))
        b+="<g fill='none' stroke='%s' stroke-width='1' opacity='.22'>%s%s</g><circle cx='720' cy='470' r='62' fill='#ee7f3d' opacity='.85'/>"%(w,rib,ring)
    return svg(1440,900,b)


def art3(D, name, phone):
    W,H=(390,780) if phone else (1440,900)
    ground='#1c1512' if D else '#c9a77c'
    def grad(i,stops,t='linear',x="x1='0' y1='0' x2='0' y2='1'"):
        return "<%sGradient id='%s' %s>%s</%sGradient>"%(t,i,x if t=='linear' else "cx='.5' cy='.5' r='.6'",''.join("<stop offset='%s' stop-color='%s' stop-opacity='%s'/>"%s for s in stops),t)
    b="<rect width='%d' height='%d' fill='%s'/>"%(W,H,ground)
    if name=='panels3':
        core,edge=('#ffe6b8','#d98f4e') if D else ('#fffaf0','#e2bc8c')
        b+=grad('c',[(0,core,1),(1,edge,1)],'radial')
        vx,hz=W/2,H*.52; unit=150 if phone else 340
        ys=[H*f for f in (0,.15,.25,.32,.37)]
        for k in range(4):
            y0,y1=ys[k]+ (ys[k+1]-ys[k])*.07, ys[k+1]-(ys[k+1]-ys[k])*.07
            X=lambda c,y: vx+c*unit*((hz-y)/(hz-H*.07))
            for i in range(-6,6):
                q=[(X(i+.04,y0),y0),(X(i+.96,y0),y0),(X(i+.96,y1),y1),(X(i+.04,y1),y1)]
                if max(p[0] for p in q)<0 or min(p[0] for p in q)>W: continue
                b+="<polygon points='%s' fill='url(#c)' stroke='url(#c)' stroke-width='6' stroke-linejoin='round' opacity='%s'/>"%(' '.join('%d,%d'%p for p in q),[1,.78,.52,.26][k])
        b+=grad('f',[(0,ground,0),(1,ground,1)])+"<rect y='%d' width='%d' height='%d' fill='url(#f)'/>"%(H*.1,W,H*.34)
        b+="<rect y='%d' width='%d' height='%d' fill='%s'/>"%(H*.44-1,W,H*.56+1,ground)
    else:
        top,low=('#14100f','#3a241b') if D else ('#f2ddb8','#d9a06a')
        def lg(i,stops,x="x1='0' y1='0' x2='0' y2='1'"): return grad(i,stops,'linear',x)
        b+=lg('k',[(0,top,1),(.75,low,1),(1,top if D else '#c08a5e',1)])+"<rect width='%d' height='%d' fill='url(#k)'/>"%(W,H)
        lamp='#ff9a52' if D else '#ffb468'; strip='#ffe0b0' if D else '#fff6e2'
        def tower(k,x,y,r,n,o,haze):
            hi,midc,lo=(('#5a3c2e','#2c1c16','#0b0707') if D else ('#c8966a','#8a5a3a','#4d2c19'))
            s=lg('top%s'%k,[(0,hi,1),(1,midc,1)],"x1='0' y1='0' x2='.35' y2='1'")+lg('rim%s'%k,[(0,lo,1),(.38,midc,1),(1,lo,1)],"x1='0' y1='0' x2='1' y2='0'")
            s+=lg('col%s'%k,[(0,lo,1),(.4,midc,1),(1,lo,1)],"x1='0' y1='0' x2='1' y2='0'")+lg('sp%s'%k,[(0,lamp,.55),(1,lamp,0)])
            s+="<g opacity='%s'><rect x='%d' y='%d' width='%d' height='%d' fill='url(#col%s)'/>"%(o,x-r*.11,y,r*.22,H-y,k)
            ry=r*.24; th=r*.13
            for i in range(n-1,-1,-1):
                cy=y+i*r*.64
                s+="<rect x='%d' y='%d' width='%d' height='%d' fill='url(#sp%s)'/>"%(x-r*.11,cy+th+ry*.6,r*.22,r*.3,k)
                # underside glow, then the rim band, then the shaded top
                s+="<ellipse cx='%d' cy='%d' rx='%d' ry='%d' fill='none' stroke='%s' stroke-width='%d' opacity='.28'/>"%(x,cy+th+r*.035,r*.76,ry*.78,lamp,r*.11)
                s+="<path d='M%d %d v%d a%d %d 0 0 0 %d 0 v-%d z' fill='url(#rim%s)'/>"%(x-r,cy,th,r,ry,2*r,th,k)
                s+="<path d='M%d %d a%d %d 0 0 0 %d 0' fill='none' stroke='%s' stroke-width='%.1f'/>"%(x-r*.96,cy+th*.72,r*.96,ry*.96,r*1.92,lamp,max(2,r*.045))
                s+="<path d='M%d %d a%d %d 0 0 0 %d 0' fill='none' stroke='%s' stroke-width='%.1f' stroke-dasharray='%d 3'/>"%(x-r*.96,cy+th*.72,r*.96,ry*.96,r*1.92,strip,max(1,r*.016),max(4,r*.08))
                s+="<ellipse cx='%d' cy='%d' rx='%d' ry='%d' fill='url(#top%s)'/>"%(x,cy,r,ry,k)
                s+="<ellipse cx='%d' cy='%d' rx='%d' ry='%d' fill='none' stroke='%s' stroke-width='1' opacity='.25'/>"%(x,cy,r-1,ry-1,strip)
            s+="</g>"
            if haze: s+="<rect x='%d' y='%d' width='%d' height='%d' fill='url(#hz)' />"%(x-r*1.3,y-r*.5,r*2.6,n*r*.64+r)
            return s
        b+=grad('hz',[(0,low,.45),(1,low,0)],'radial')
        if phone: b+=tower('b',292,390,52,3,.8,1)+tower('a',120,250,82,3,1,0)
        else: b+=tower('c',560,420,52,3,.7,1)+tower('d',900,380,62,3,.82,1)+tower('a',250,300,130,3,1,0)+tower('b',1180,240,150,3,1,0)
        b+=lg('m',[(0,low,0),(1,low,.75)])+"<rect y='%d' width='%d' height='%d' fill='url(#m)'/>"%(H*.7,W,H*.3)
    if name=='panels3':
        b+=pit(D,W,H,phone)
    return svg(W,H,b)


def pit(D,W,H,phone):
    c=dict(zip('rim well wall top2 side top side2 line lamp'.split(),
      ('#5a3a28 #0d0807 #241712 #5e3d2a #1c110c #7a4e33 #2e1c13 #f0a868 #ffd9a8' if D else
       '#e4c296 #a87a55 #94653f #dcb185 #8a5a3a #ebc99e #9a6a46 #fbe6c6 #fff6e2').split()))
    def lg(i,a,b): return "<linearGradient id='%s' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='%s'/><stop offset='1' stop-color='%s'/></linearGradient>"%(i,a,b)
    s=lg('pw',c['wall'],c['well'])+lg('pt',c['top'],c['top2'])+"<radialGradient id='pl'><stop offset='0' stop-color='#f3a35e' stop-opacity='%s'/><stop offset='1' stop-color='#f3a35e' stop-opacity='0'/></radialGradient>"%(.34 if D else .55)
    def p(d,f,st=None,w=0,o=1):
        return "<path d='%s' fill='%s' stroke='%s' stroke-width='%s' stroke-linejoin='round' stroke-linecap='round' opacity='%s'/>"%(d,f,st or 'none',w,o)
    def slab(d,top,side,h,r=22):   # upholstered block: extruded sides, rounded top
        o=''.join("<g transform='translate(0 %d)'>%s</g>"%(k,p(d,side,side,r)) for k in range(h,0,-6))
        return o+p(d,top,top,r)+p(d,'none',c['line'],2.2,.7)
    # the sunken half pipe: curved rim, curved wall falling away
    well="M20 70 Q720 -6 1420 70 C1410 270 1330 420 1160 520 L280 520 C110 420 30 270 20 70 Z"
    # the lit fluted wall behind the rim, as in the room it comes from
    s+=lg('fl',c['lamp'],c['lamp']).replace("stop-color='%s'/>"%c['lamp'],"stop-color='%s' stop-opacity='0'/>"%c['lamp'],1)
    for x in range(36,1420,52):
        if 540<x<880: continue
        y=70-int(38*(1-((x-720)/700.0)**2))
        s+="<rect x='%d' y='%d' width='12' height='%d' fill='url(#fl)' opacity='%s'/>"%(x,y-150,150,.42 if D else .75)
    s+="<rect x='556' y='-106' width='328' height='182' fill='%s'/>"%('#3a2418' if D else '#9a6844')
    s+="<rect x='556' y='-106' width='328' height='182' fill='none' stroke='%s' stroke-width='2' opacity='.5'/>"%c['line']
    s+=p(well,'url(#pw)')+p("M20 70 Q720 -6 1420 70",'none',c['rim'],16)+p("M20 62 Q720 -14 1420 62",'none',c['line'],2,.8)
    s+=p("M70 150 Q720 66 1370 150",'none',c['line'],1.2,.28)
    # light seam under the back wall
    s+=p("M190 196 Q720 150 1250 196",'none',c['lamp'],3,.5)
    # outer bench (U) and the step down inside it
    s+=slab("M180 196 Q720 150 1260 196 L1250 322 L1118 322 L1118 262 Q1116 238 1070 236 Q720 214 370 236 Q324 238 322 262 L322 322 L190 322 Z",'url(#pt)',c['side'],36)
    s+=slab("M352 292 Q720 258 1088 292 L1080 382 L986 382 L986 344 Q984 326 940 324 Q720 308 500 324 Q456 326 454 344 L454 382 L360 382 Z",c['top2'],c['side2'],28)
    s+="<ellipse cx='720' cy='420' rx='330' ry='90' fill='url(#pl)'/>"
    # low table
    s+=slab("M668 374 L772 374 L780 398 L660 398 Z",c['top'],c['side'],40,8)
    # near seats stepping down to the viewer, and the stair sweeping up at the right
    s+=slab("M92 372 L318 398 Q276 446 330 470 L500 482 L488 520 L120 520 Z",c['top2'],c['side2'],22,26)
    s+=p("M1096 512 C1250 470 1344 330 1370 84 L1428 76 C1420 330 1330 460 1200 520 Z",c['top2'],c['top2'],10)
    L=[(1096,512),(1180,478),(1246,424),(1296,352),(1330,270),(1352,180),(1370,84)]
    R=[(1200,520),(1272,490),(1326,436),(1368,362),(1396,278),(1415,184),(1428,76)]
    def at(P,t):
        i=min(int(t*(len(P)-1)),len(P)-2); f=t*(len(P)-1)-i
        return (P[i][0]+(P[i+1][0]-P[i][0])*f, P[i][1]+(P[i+1][1]-P[i][1])*f)
    N=13
    for i in range(N):
        a,b,d,e=at(L,i/N),at(R,i/N),at(R,(i+.55)/N),at(L,(i+.55)/N)
        s+=p("M%d %d L%d %d L%d %d L%d %d Z"%(a+b+d+e),c['well'],c['well'],2)
        s+=p("M%d %d L%d %d"%(a+b),'none',c['lamp'],3,.9)
    s+=p("M1096 512 C1250 470 1344 330 1370 84",'none',c['line'],5)
    s+=p("M1200 520 C1330 460 1420 330 1428 76",'none',c['line'],3,.7)
    s+=slab("M930 452 Q1030 446 1100 424 L1112 470 Q1060 500 1000 520 L930 520 Z",c['top2'],c['side2'],14,18)
    # three cone lamps on the bench back
    for x,y in ((380 if phone else 262,172 if phone else 178),(720,148),(1060 if phone else 1178,172 if phone else 178)):
        s+="<ellipse cx='%d' cy='%d' rx='92' ry='56' fill='url(#pl)'/>"%(x,y+14)
        s+=p("M%d %d v40"%(x,y-26),'none',c['line'],3)+p("M%d %d L%d %d L%d %d Z"%(x,y-52,x+36,y-26,x-36,y-26),c['lamp'],c['lamp'],4)
        s+="<ellipse cx='%d' cy='%d' rx='30' ry='6' fill='%s' opacity='.45'/>"%(x,y+18,c['lamp'])
    k=(W/800.0) if phone else W/1440.0
    top=H-520*k+(-40 if phone else 10)
    foot="<rect y='%d' width='%d' height='%d' fill='%s'/>"%(top+518*k,W,H,c['well']) if phone else ''
    return foot+"<g transform='translate(%.1f %.1f) scale(%.4f)'>%s</g>"%((W-1440*k)/2,top,k,s)



# (id, name, card shape, harness scene, its own phone scene)
AMBER_BGS = [
    ("am-panels", "Lit panels", "a", "panels3", True),
    ("am-sun", "Sun and rays", "b", "sun", False),
    ("am-sphere", "Wire sphere", "c", "sphere", False),
    ("am-vault", "Vault", "b", "vault", False),
    ("am-window", "Dusk window", "a", "window", False),
    ("am-lens", "Floating lens", "a", "lens", False),
    ("am-ring", "Ring lamp", "c", "ring", False),
    ("am-discs", "Disc city", "a", "discs3", True),
]
GROUND = {"dark": "#1c1512", "light": "#c9a77c"}


def scene(name: str, dark: bool, phone: bool = False) -> str:
    """The CSS background of one scene: the grain, the art, the theme's ground."""
    if name in ("panels3", "discs3"):
        return "%s,%s center top / cover no-repeat,%s" % (GRAIN, art3(dark, name, phone), GROUND["dark" if dark else "light"])
    return "%s,%s center / cover no-repeat,%s" % (GRAIN, art(dark, name), GROUND["dark" if dark else "light"])


def _entry(name: str, dark: bool) -> dict:
    g = GROUND["dark" if dark else "light"]
    return {"b": scene(name, dark), "a": g, "s": g, "q": g}


def client_entries() -> dict:
    """Catalog entries the Amber script adds while the style is on: {id: {g, k 'h', n, l, d, c (card shape)}}."""
    return {bid: {"g": GROUP, "k": "h", "n": n, "c": card, "l": _entry(sc, False), "d": _entry(sc, True)} for bid, n, card, sc, _ph in AMBER_BGS}


def phone_scenes() -> dict:
    """{id: (light, dark)} of the scenes with their own phone art."""
    return {bid: (scene(sc, False, True), scene(sc, True, True)) for bid, _n, _c, sc, ph in AMBER_BGS if ph}
