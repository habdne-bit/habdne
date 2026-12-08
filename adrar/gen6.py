# Esquisse 6 = Esquisse 5 recalée sur la trame porteuse.
#  - mur arrière des chambres ramené de y=3,50 à y=3,00 (file C) : échappée de l'escalier droit
#    portée à ≈ 2,20 m sous la poutre C, puits agrandi, salon F3 agrandi ;
#  - mur séparatif des locaux et mur salon/cuisine alignés sur la file 2 (x = 4,20).
S = 44
MX, MYT, MB = 115, 105, 150
def X(x): return MX + x * S
def Y(y): return MYT + (12.0 - y) * S
W, H = int(MX + 10.25 * S + 125), int(MYT + 13.2 * S + MB)
def f(v, n=2): return f"{v:.{n}f}".replace(".", ",")

ROOMS_UP = [
    ("chA", "F3", 0, -1.2, 3.20, 3.0, "#f5b7b1", "Chambre A"),
    ("chB", "F3", 3.20, -1.2, 6.40, 3.0, "#f5b7b1", "Chambre B"),
    ("ch2", "F2", 6.40, -1.2, 10.25, 3.0, "#abebc6", "Chambre F2"),
    ("sdb3", "F3", 0, 3.0, 2.20, 5.4, "#d6eaf8", "SdB F3"),
    ("dgn3", "F3", 2.20, 3.0, 5.30, 4.1, "#fdf2e9", "Dégagement"),
    ("wc3", "F3", 2.20, 4.1, 3.20, 5.4, "#d6eaf8", "WC"),
    ("rgt3", "F3", 3.20, 4.1, 4.20, 5.4, "#f2f3f4", "Rangt"),
    ("pas3", "F3", 4.20, 4.1, 5.30, 7.74, "#fdf2e9", "Pass."),
    ("sal3", "F3", 0, 5.4, 4.20, 9.6, "#fadbd8", "Salon F3"),
    ("hal3", "F3", 4.20, 7.74, 7.60, 8.84, "#fdf2e9", "Hall d'entrée F3"),
    ("cui3", "F3", 4.20, 8.84, 7.60, 12.0, "#fdedec", "Cuisine F3"),
    ("patio", "VIDE", 0, 9.6, 4.20, 12.0, "#fef9e7", "Patio"),
    ("cui2", "F2", 5.30, 3.0, 7.35, 4.9, "#eafaf1", "Cuisine ouv."),
    ("sdb2", "F2", 7.35, 3.0, 8.85, 4.9, "#d6eaf8", "SdB F2"),
    ("sej2", "F2", 5.30, 4.9, 8.85, 7.74, "#d5f5e3", "Séjour F2"),
    ("puits", "VIDE", 8.85, 3.0, 10.25, 7.74, "#d4e6f1", "Puits"),
    ("cage", "CAGE", 7.60, 7.74, 10.25, 12.0, "#e8f8f5", ""),
]
ROOMS_GF = [
    ("loc1", "L1", 0, 0, 4.20, 12, "#fdebd0", "Local commercial 1"),
    ("loc2", "L2", 4.20, 0, 8.85, 12, "#fdebd0", "Local commercial 2"),
    ("esc", "CAGE", 8.85, 0, 10.25, 7.74, "#e8f8f5", ""),
    ("tech", "TECH", 8.85, 7.74, 10.25, 12, "#eaeded", "Local tech."),
]

def unit_at(rooms, x, y):
    for k, u, x0, y0, x1, y1, *_ in rooms:
        if x0 < x < x1 and y0 < y < y1: return u
    return None
def wall(rooms, u, x, y, boundary, facade=False):
    if facade: return 0.30
    if boundary: return 0.25
    v = unit_at(rooms, x, y)
    if v is None: return None
    if v == "VIDE" or u == "VIDE": return 0.125
    if v != u: return 0.10
    return 0.05
def net(rooms, r):
    k, u, x0, y0, x1, y1, *_ = r
    e = 0.02
    def side(pts, bnd, fac=False):
        vals = [w for w in (wall(rooms, u, px, py, bnd, fac) for px, py in pts) if w is not None]
        return max(vals) if vals else 0.25
    xs = [x0 + (x1 - x0) * t for t in (0.13, 0.47, 0.83)]
    ys = [y0 + (y1 - y0) * t for t in (0.13, 0.47, 0.83)]
    gf = rooms is ROOMS_GF
    return ((x1 - x0) - side([(x0 - e, y) for y in ys], x0 <= 0) - side([(x1 + e, y) for y in ys], x1 >= 10.25),
            (y1 - y0) - side([(x, y0 - e) for x in xs], False, fac=(y0 <= -1.2 or (gf and y0 <= 0))) - side([(x, y1 + e) for x in xs], y1 >= 12))

def line(x0, y0, x1, y1, c, w, d=None):
    dd = f' stroke-dasharray="{d}"' if d else ""
    return f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x1):.1f}" y2="{Y(y1):.1f}" stroke="{c}" stroke-width="{w}"{dd}/>'
def text(x, y, t, fs=9, c="#000", a="middle", b=False, rot=None):
    tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot is not None else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{fs}" fill="{c}" text-anchor="{a}"{" font-weight=\"bold\"" if b else ""}{tr}>{t}</text>'

def rooms_svg(rooms):
    s = []
    for r in rooms:
        k, u, x0, y0, x1, y1, col, lab = r
        dash = ' stroke-dasharray="5 3"' if u == "VIDE" else ""
        s.append(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="{col}" stroke="#222" stroke-width="1.2"{dash}/>')
        if not lab: continue
        nx, ny = net(rooms, r)
        cx, cy = X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2
        big = (x1 - x0) > 2.5 and (y1 - y0) > 2.5
        fs = 11 if big else 8.5
        s.append(text(cx, cy - 5, lab, fs, b=True))
        if (x1 - x0) < 1.6 or (y1 - y0) < 1.3:
            s.append(text(cx, cy + 8, f"{f(nx)}×{f(ny)}", 7.5, "#1f4e79"))
        else:
            s.append(text(cx, cy + 9, f"{f(nx)} × {f(ny)}", fs - 1.5, "#1f4e79"))
            s.append(text(cx, cy + 21, f"≈ {f(nx*ny,1)} m²", fs - 2))
    return s

def tick(px, py):
    return f'<line x1="{px-4:.1f}" y1="{py+4:.1f}" x2="{px+4:.1f}" y2="{py-4:.1f}" stroke="#1f4e79" stroke-width="1.3"/>'
def chain_h(xs, py, ext_from=None, fs=9.5):
    s = [f'<line x1="{X(xs[0]):.1f}" y1="{py}" x2="{X(xs[-1]):.1f}" y2="{py}" stroke="#1f4e79" stroke-width="0.8"/>']
    for x in xs:
        s.append(tick(X(x), py))
        if ext_from is not None: s.append(f'<line x1="{X(x):.1f}" y1="{ext_from:.1f}" x2="{X(x):.1f}" y2="{py:.1f}" stroke="#9db4c8" stroke-width="0.5"/>')
    for a, b in zip(xs, xs[1:]):
        s.append(text((X(a) + X(b)) / 2, py - 4, f(b - a), fs, "#1f4e79"))
    return s
def chain_v(ys, px, ext_from=None, fs=9.5):
    s = [f'<line x1="{px}" y1="{Y(ys[0]):.1f}" x2="{px}" y2="{Y(ys[-1]):.1f}" stroke="#1f4e79" stroke-width="0.8"/>']
    for y in ys:
        s.append(tick(px, Y(y)))
        if ext_from is not None: s.append(f'<line x1="{ext_from:.1f}" y1="{Y(y):.1f}" x2="{px:.1f}" y2="{Y(y):.1f}" stroke="#9db4c8" stroke-width="0.5"/>')
    for a, b in zip(ys, ys[1:]):
        cy = (Y(a) + Y(b)) / 2
        s.append(text(px - 4, cy, f(b - a), fs, "#1f4e79", rot=-90))
    return s

def frame(body, title, gf):
    ytop = 0 if gf else -1.2
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">',
         '<defs><pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line x1="0" y1="0" x2="0" y2="8" stroke="#7fb3d5" stroke-width="2"/></pattern>'
         '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#c0392b"/></marker></defs>',
         '<rect width="100%" height="100%" fill="white"/>', text(W / 2, 26, title, 14.5, b=True)]
    for (x0, x1) in [(-0.45, 0), (10.25, 10.7)]:
        s.append(f'<rect x="{X(x0)}" y="{Y(12)}" width="{(x1-x0)*S}" height="{12*S}" fill="url(#h)"/>')
    s.append(f'<rect x="{X(-0.45)}" y="{Y(12.45)}" width="{11.15*S}" height="{0.45*S}" fill="url(#h)"/>')
    s.append(text(X(5.125), Y(12.13), "Mitoyen Sud", 9, "#2471a3"))
    s.append(text(X(-0.22), Y(6), "Mitoyen Ouest", 9, "#2471a3", rot=-90))
    s.append(text(X(10.48), Y(6), "Mitoyen Est", 9, "#2471a3", rot=90))
    s += body
    s.append(line(-0.6, 0, 10.85, 0, "#999", 1, "6 4"))
    s.append(text(X(10.75), Y(0) + 12, "alignement", 8, "#777", "start"))
    yb = Y(ytop)
    s.append(text(X(5.125), yb + 92, "RUE (18,00 m) — NORD ↓", 12.5, "#555", b=True))
    s.append('</svg>')
    return "".join(s)

def col(x, y, fill="#111"):
    cx = min(max(x, 0.15), 10.10); cy = min(max(y, -1.05), 11.85)
    return f'<rect x="{X(cx-0.15):.1f}" y="{Y(cy+0.15):.1f}" width="{0.3*S:.1f}" height="{0.3*S:.1f}" fill="{fill}" stroke="#111" stroke-width="1"/>'
def stairs(x0, x1, y0, y1, n, up):
    s = [line(x0, y0 + (y1 - y0) * i / n, x1, y0 + (y1 - y0) * i / n, "#555", 0.7) for i in range(1, n)]
    xm = (x0 + x1) / 2; ya, yb = (y0, y1) if up > 0 else (y1, y0)
    s.append(f'<line x1="{X(xm):.1f}" y1="{Y(ya+0.15*up):.1f}" x2="{X(xm):.1f}" y2="{Y(yb-0.25*up):.1f}" stroke="#c0392b" stroke-width="1.6" marker-end="url(#ar)"/>')
    return s

XL = {"1": 0.0, "2": 4.20, "3": 8.85, "4": 10.25}
# poteaux des étages (façade en encorbellement : poteaux sur la file A = -1,20)
COLS_UP = [(x, y) for y in (-1.2, 3.0, 7.74, 12.0) for x in XL.values()] + [(8.85, 4.77), (10.25, 4.77), (7.60, 12.0)]
COLS_GF = [(x, 0.0) for x in XL.values()] + [c for c in COLS_UP if c[1] > -1]

# ======================= PLAN ÉTAGE =======================
up = rooms_svg(ROOMS_UP)
up += stairs(8.85, 10.25, 8.84, 10.92, 8, +1) + stairs(7.60, 8.85, 8.84, 10.92, 8, -1)
for (x0, y0, x1, y1, t) in [(7.60, 7.74, 10.25, 8.84, "Palier"), (7.60, 10.92, 10.25, 12, "Palier de repos")]:
    up.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="#d5f5e3" stroke="#222"/>' + text(X((x0+x1)/2), (Y(y0)+Y(y1))/2 + 3, t, 8.5))
for (x0, y0, x1, y1) in [(8.95, 3.0, 10.15, 3.0), (8.85, 3.2, 8.85, 4.7), (8.85, 5.1, 8.85, 7.55), (0.3, 9.6, 3.9, 9.6), (4.20, 9.85, 4.20, 11.75),
                         (0.35, -1.2, 2.85, -1.2), (4.45, -1.2, 6.15, -1.2), (6.70, -1.2, 8.55, -1.2), (9.15, -1.2, 9.95, -1.2)]:
    up.append(line(x0, y0, x1, y1, "#2e86c1", 5))
for (x0, y0, x1, y1) in [(7.60, 7.84, 7.60, 8.74), (7.70, 7.74, 8.75, 7.74)]:
    up.append(line(x0, y0, x1, y1, "#e74c3c", 4))
for (x0, y0, x1, y1) in [(4.20, 7.90, 4.20, 8.70), (5.10, 8.84, 5.90, 8.84), (2.30, 3.0, 3.05, 3.0), (3.60, 3.0, 4.00, 3.0),
                         (2.20, 3.15, 2.20, 3.95), (2.35, 4.1, 3.05, 4.1), (3.30, 4.1, 4.10, 4.1), (6.55, 3.0, 7.25, 3.0), (7.60, 4.9, 8.30, 4.9)]:
    up.append(line(x0, y0, x1, y1, "#d35400", 3.5))
up.append(line(5.32, 4.9, 7.33, 4.9, "#eafaf1", 3) + line(5.32, 4.9, 7.33, 4.9, "#555", 1, "4 3"))
up.append(text(X(7.66), Y(8.62), "← Porte F3", 8.5, "#e74c3c", "start"))
up.append(text(X(8.22), Y(7.55), "Porte F2", 8.5, "#e74c3c"))
up += [col(x, y) for x, y in COLS_UP]
# cotes (entre axes)
up += chain_h([0, 3.20, 6.40, 10.25], Y(-1.2) + 26, Y(-1.2))
up += chain_h([0, 10.25], Y(-1.2) + 50)
up += chain_h([0, 4.20, 7.60, 10.25], Y(12.45) - 12)
up += chain_v([-1.2, 0, 3.0, 5.4, 9.6, 12], X(-0.45) - 14, X(0))
up += chain_v([-1.2, 12], X(-0.45) - 40)
up += chain_v([-1.2, 3.0, 4.9, 7.74, 12], X(10.7) + 18, X(10.25))
svg_up = frame(up, "Étage courant (1er, 2e, étage terrasse) — h = 3,06 m", False)

# ======================= PLAN RDC =======================
gf = rooms_svg(ROOMS_GF)
gf += stairs(8.85, 10.25, 0.80, 3.77, 12, +1) + stairs(8.85, 10.25, 4.77, 7.74, 12, +1)
gf.append(text(X(9.55), Y(0.4), "Entrée", 8))
gf.append(text(X(9.55), Y(4.27) + 3, "+2,00", 8))
gf.append(text(X(9.55), Y(7.95), "+4,00", 8, "#c0392b"))
for (x0, y0, x1, y1, t) in [(0, 10.3, 1.4, 12, "WC"), (7.30, 10.0, 8.85, 12, "WC/rés.")]:
    gf.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="#d6eaf8" stroke="#222"/>' + text(X((x0+x1)/2), (Y(y0)+Y(y1))/2 + 3, t, 8))
for (x0, x1) in [(0.35, 3.85), (4.55, 8.50)]:
    gf.append(line(x0, 0, x1, 0, "#2e86c1", 5))
gf.append(line(8.95, 0, 10.15, 0, "#e74c3c", 4))
gf += [col(x, y) for x, y in COLS_GF]
gf += chain_h([0, 4.20, 8.85, 10.25], Y(0) + 26, Y(0))
gf += chain_h([0, 10.25], Y(0) + 50)
gf += chain_h([0, 1.40, 4.20, 7.30, 8.85, 10.25], Y(12.45) - 12)
gf += chain_v([0, 3.0, 7.74, 12], X(-0.45) - 14, X(0))
gf += chain_v([0, 12], X(-0.45) - 40)
gf += chain_v([0, 0.80, 3.77, 4.77, 7.74, 12], X(10.7) + 18, X(10.25))
svg_gf = frame(gf, "Rez-de-chaussée — h = 4,00 m", True)

html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:14px;background:#fff}} .row{{display:flex;gap:10px;align-items:flex-start}} p{{font-size:11px;color:#444;margin:4px 0 0 6px}}</style></head><body>
<div class="row">{svg_up}{svg_gf}</div>
<p>Cotes extérieures entre axes des murs (m) ; cotes dans les pièces : dimensions intérieures nettes approximatives (largeur E-O × profondeur N-S). ■ noir : poteaux.</p>
</body></html>"""
open("/home/user/habdne/adrar/plans6.html", "w").write(html)
for r in ROOMS_UP + ROOMS_GF:
    if r[7]:
        nx, ny = net(ROOMS_UP if r in ROOMS_UP else ROOMS_GF, r); print(f"{r[1]:5}{r[7]:18}{nx:5.2f} x {ny:5.2f} = {nx*ny:5.1f}")
