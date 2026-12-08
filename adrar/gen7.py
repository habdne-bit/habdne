# ESQUISSE 7 — améliorations issues de la revue (T1, T2', T3, T5, T8) + plan inversé (miroir gauche/droite).
# Géométrie saisie dans le repère des esquisses précédentes (x = 0 côté salon), puis dessinée en miroir.
S = 44
MX, MYT, MB, MR = 95, 105, 150, 150
MIRROR = True
def X(x): return MX + ((10.25 - x) if MIRROR else x) * S
def XL(a, b): return min(X(a), X(b))
def Y(y): return MYT + (12.0 - y) * S
W, H = int(MX + 10.25 * S + MR), int(MYT + 13.2 * S + MB)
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
    ("hal3", "F3", 4.20, 7.74, 7.60, 9.09, "#fdf2e9", "Hall d'entrée F3"),
    ("cui3", "F3", 4.20, 9.09, 7.60, 12.0, "#fdedec", "Cuisine F3"),
    ("patio", "VIDE", 0, 9.6, 4.20, 12.0, "#fef9e7", "Patio"),
    ("rep2", "F2", 5.30, 3.0, 6.30, 4.9, "#d5f5e3", "Repas"),
    ("dg2", "F2", 6.30, 3.0, 7.35, 4.9, "#eafaf1", "Dégt"),
    ("sdb2", "F2", 7.35, 3.0, 8.85, 4.9, "#d6eaf8", "SdB F2"),
    ("sej2", "F2", 5.30, 4.9, 8.85, 7.74, "#d5f5e3", "Séjour + cuisine F2"),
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
def text(px, py, t, fs=9, c="#000", a="middle", b=False, rot=None):
    tr = f' transform="rotate({rot} {px:.1f} {py:.1f})"' if rot is not None else ""
    return f'<text x="{px:.1f}" y="{py:.1f}" font-size="{fs}" fill="{c}" text-anchor="{a}"{" font-weight=\"bold\"" if b else ""}{tr}>{t}</text>'
def rect(x0, y0, x1, y1, fill, stroke="#222", sw=1.2, extra=""):
    return f'<rect x="{XL(x0, x1):.1f}" y="{Y(y1):.1f}" width="{abs(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'

def rooms_svg(rooms):
    rects, labels = [], []
    for r in rooms:
        k, u, x0, y0, x1, y1, col, lab = r
        rects.append(rect(x0, y0, x1, y1, col, extra=' stroke-dasharray="5 3"' if u == "VIDE" else ""))
        if not lab: continue
        nx, ny = net(rooms, r)
        cx, cy = X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2
        if k in LABEL_POS: cx, cy = X(LABEL_POS[k][0]), Y(LABEL_POS[k][1])
        big = (x1 - x0) > 2.5 and (y1 - y0) > 2.5
        fs = 10.5 if big else 8.5
        halo = ' stroke="white" stroke-width="3" paint-order="stroke"'
        def t(py, txt, size, c="#000", b=False):
            return text(cx, py, txt, size, c, b=b).replace("<text ", f"<text{halo} ", 1)
        labels.append(t(cy - 6, lab, fs, b=True))
        if (x1 - x0) < 1.6 or (y1 - y0) < 1.3:
            labels.append(t(cy + 6, f"{f(nx)}×{f(ny)}", 7.5, "#1f4e79"))
        else:
            labels.append(t(cy + 7, f"{f(nx)} × {f(ny)}", fs - 2, "#1f4e79"))
            labels.append(t(cy + 18, f"≈ {f(nx*ny,1)} m²", fs - 2.5))
    return rects, labels
LABEL_POS = {"chA": (1.6, 2.05), "chB": (4.8, 2.05), "ch2": (7.7, -0.72), "sal3": (2.35, 6.75), "cui3": (5.95, 10.85),
             "sej2": (6.75, 7.15), "sdb3": (1.55, 4.15), "hal3": (5.9, 8.5), "rep2": (5.8, 4.25), "sdb2": (7.75, 4.15),
             "wc3": (2.70, 4.75)}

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
        s.append(text(px - 4, (Y(a) + Y(b)) / 2, f(b - a), fs, "#1f4e79", rot=-90))
    return s

PL, PR = XL(10.25, 10.7), max(X(-0.45), X(0))   # bords gauche / droit (pixels) des hachures mitoyennes
def frame(body, title, gf):
    ytop = 0 if gf else -1.2
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">',
         '<defs><pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line x1="0" y1="0" x2="0" y2="8" stroke="#7fb3d5" stroke-width="2"/></pattern>'
         '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#c0392b"/></marker></defs>',
         '<rect width="100%" height="100%" fill="white"/>', text(W / 2, 26, title, 14.5, b=True)]
    for (x0, x1) in [(-0.45, 0), (10.25, 10.7)]:
        s.append(rect(x0, 0, x1, 12, "url(#h)", "none", 0))
    s.append(rect(-0.45, 12, 10.7, 12.45, "url(#h)", "none", 0))
    s.append(text(X(5.125), Y(12.13), "Mitoyen Sud", 9, "#2471a3"))
    # plan dessiné nord en bas : la gauche du dessin est à l'Est, la droite à l'Ouest
    s.append(text(X(10.48), Y(6), "Mitoyen Est", 9, "#2471a3", rot=-90))
    s.append(text(X(-0.22), Y(6), "Mitoyen Ouest", 9, "#2471a3", rot=90))
    s += body
    s.append(line(-0.6, 0, 10.85, 0, "#999", 1, "6 4"))
    s.append(text(X(10.85) - 4, Y(0) + 12, "alignement", 8, "#777", "end"))
    s.append(text(X(5.125), Y(ytop) + 92, "RUE (18,00 m) — NORD ↓", 12.5, "#555", b=True))
    s.append('</svg>')
    return "".join(s)

def col(x, y):
    cx = min(max(x, 0.15), 10.10); cy = min(max(y, -1.05), 11.85)
    return rect(cx - 0.15, cy - 0.15, cx + 0.15, cy + 0.15, "#111", "#111", 1)
def stairs(x0, x1, y0, y1, n, up):
    s = [line(x0, y0 + (y1 - y0) * i / n, x1, y0 + (y1 - y0) * i / n, "#555", 0.7) for i in range(1, n)]
    xm = (x0 + x1) / 2; ya, yb = (y0, y1) if up > 0 else (y1, y0)
    s.append(f'<line x1="{X(xm):.1f}" y1="{Y(ya+0.15*up):.1f}" x2="{X(xm):.1f}" y2="{Y(yb-0.25*up):.1f}" stroke="#c0392b" stroke-width="1.6" marker-end="url(#ar)"/>')
    return s
def opening(x0, y0, x1, y1, bg):   # baie libre (sans porte)
    return line(x0, y0, x1, y1, bg, 3.2) + line(x0, y0, x1, y1, "#777", 0.8, "3 3")
FUR = "#7b7d7d"
def fr(x0, y0, x1, y1, fill="#ffffff", op=0.75):   # meuble
    return rect(x0, y0, x1, y1, fill, FUR, 0.9, f' fill-opacity="{op}"')
def circ(x, y, r, fill="#ffffff"):
    return f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r*S:.1f}" fill="{fill}" stroke="{FUR}" stroke-width="0.9"/>'

XS = {"1": 0.0, "2": 4.20, "3": 8.85, "4": 10.25}
COLS_UP = [(x, y) for y in (-1.2, 3.0, 7.74, 12.0) for x in XS.values()] + [(8.85, 4.77), (10.25, 4.77), (7.60, 12.0)]
COLS_GF = [(x, 0.0) for x in XS.values()] + [c for c in COLS_UP if c[1] > -1]

# ============================ ÉTAGE ============================
up, up_lab = rooms_svg(ROOMS_UP)
up += stairs(8.85, 10.25, 8.84, 10.92, 8, +1) + stairs(7.60, 8.85, 8.84, 10.92, 8, -1)
for (x0, y0, x1, y1, t) in [(7.60, 7.74, 10.25, 8.84, "Palier"), (7.60, 10.92, 10.25, 12, "Palier de repos")]:
    up.append(rect(x0, y0, x1, y1, "#d5f5e3", "#222", 1) + text(X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2 + 3, t, 8.5))
# lanterneau (T3)
up.append(rect(7.62, 3.02, 10.23, 11.98, "none", "#8e44ad", 1.4, ' stroke-dasharray="9 4"'))
up.append(text(X(9.55), Y(6.6), "lanterneau", 7.5, "#8e44ad", rot=-90))
up.append(text(X(9.85), Y(6.6), "ventilé (toit)", 7.5, "#8e44ad", rot=-90))
# baies
for (x0, y0, x1, y1) in [(8.95, 3.0, 10.15, 3.0), (8.85, 3.2, 8.85, 4.7), (8.85, 5.1, 8.85, 7.55), (0.3, 9.6, 3.9, 9.6), (4.20, 9.85, 4.20, 11.75),
                         (0.35, -1.2, 2.85, -1.2), (4.50, -1.2, 6.10, -1.2), (6.75, -1.2, 8.55, -1.2), (9.15, -1.2, 9.95, -1.2)]:
    up.append(line(x0, y0, x1, y1, "#2e86c1", 5))
# baies libres
up += [opening(4.25, 7.74, 5.25, 7.74, "#fdf2e9"), opening(6.35, 4.9, 7.30, 4.9, "#e9f7ef"), opening(5.32, 4.9, 6.28, 4.9, "#d5f5e3")]
# portes palières + intérieures
for (x0, y0, x1, y1) in [(7.60, 7.95, 7.60, 8.85), (7.70, 7.74, 8.75, 7.74)]:
    up.append(line(x0, y0, x1, y1, "#e74c3c", 4))
for (x0, y0, x1, y1) in [(4.20, 7.95, 4.20, 8.85), (6.55, 9.09, 7.35, 9.09), (2.30, 3.0, 3.05, 3.0), (3.30, 3.0, 4.00, 3.0),
                         (2.20, 3.15, 2.20, 3.95), (2.35, 4.1, 3.05, 4.1), (3.30, 4.1, 4.10, 4.1), (6.45, 3.0, 7.25, 3.0), (7.35, 3.2, 7.35, 3.95)]:
    up.append(line(x0, y0, x1, y1, "#d35400", 3.5))
up.append(text(X(7.66), Y(8.62), "Porte F3 →", 8.5, "#e74c3c", "end"))
up.append(text(X(8.22), Y(8.0), "↑ Porte F2", 8.5, "#e74c3c"))
# --- mobilier indicatif
up += [fr(0.25, -0.4, 2.25, 1.2), fr(0.25, -0.4, 0.45, 1.2, "#ccc", 1), fr(0.25, 2.35, 2.15, 2.95, "#eee"),             # ch A
       fr(4.30, -0.4, 6.30, 1.2), fr(6.10, -0.4, 6.30, 1.2, "#ccc", 1), fr(4.40, 2.35, 6.30, 2.95, "#eee"),             # ch B
       fr(8.0, -0.1, 10.0, 1.5), fr(9.8, -0.1, 10.0, 1.5, "#ccc", 1), fr(7.40, 2.27, 8.75, 2.87, "#eee"),             # ch F2
       fr(6.55, 0.55, 7.15, 1.85, "#eee"),                                                                             # bureau
       fr(0.25, 5.6, 0.95, 9.35, "#f5cba7"), fr(0.95, 5.45, 3.95, 6.15, "#f5cba7"), fr(0.95, 8.75, 3.95, 9.45, "#f5cba7"),  # sedari
       circ(2.35, 7.75, 0.42),
       fr(4.325, 10.0, 4.925, 11.75, "#d5d8dc"), fr(4.925, 11.15, 7.50, 11.75, "#d5d8dc"), fr(4.325, 9.40, 4.925, 10.0, "#aeb6bf"),  # cuisine L + frigo
       fr(5.55, 9.55, 6.35, 10.35), fr(5.35, 8.95, 7.25, 9.04, "#eee", 1),
       fr(0.25, 3.55, 0.95, 5.30, "#ebf5fb"), fr(1.55, 4.90, 2.10, 5.30, "#ebf5fb"),                                  # SdB F3
       circ(2.70, 5.15, 0.18, "#ebf5fb"),                                                                               # WC
       fr(7.92, 3.05, 8.72, 3.80, "#ebf5fb"), circ(8.40, 4.55, 0.18, "#ebf5fb"),  # SdB F2
       fr(8.125, 4.95, 8.725, 6.50, "#d5d8dc"), fr(7.45, 4.95, 8.125, 5.55, "#d5d8dc"),                                # cuisine L F2
       fr(5.40, 5.05, 6.25, 6.95, "#abebc6"), fr(6.55, 5.55, 7.15, 6.45),                                              # canapé + table
       fr(5.47, 3.12, 6.13, 3.72)]                                                                                      # table repas F2
up.append(text(X(8.42), Y(5.75), "cuis.", 7.5, "#555", rot=-90))
up.append(text(X(4.62), Y(10.6), "plan de travail", 7, "#555", rot=-90))
up += [col(x, y) for x, y in COLS_UP]
up += up_lab
# cotes
up += chain_h([0, 3.20, 6.40, 10.25], Y(-1.2) + 26, Y(-1.2))
up += chain_h([0, 10.25], Y(-1.2) + 50)
up += chain_h([0, 4.20, 7.60, 10.25], Y(12.45) - 12)
up += chain_v([-1.2, 0, 3.0, 5.4, 9.6, 12], PR + 22, X(0))
up += chain_v([-1.2, 12], PR + 48)
up += chain_v([-1.2, 3.0, 4.9, 7.74, 9.09, 12], PL - 16, X(10.25))
svg_up = frame(up, "Étage courant (1er, 2e, étage terrasse) — h = 3,06 m", False)

# ============================ RDC ============================
gf, gf_lab = rooms_svg(ROOMS_GF)
gf += stairs(8.85, 10.25, 0.80, 3.77, 12, +1) + stairs(8.85, 10.25, 4.77, 7.74, 12, +1)
gf.append(text(X(9.55), Y(0.4), "Entrée", 8))
gf.append(text(X(9.55), Y(4.27) + 3, "+2,00", 8))
gf.append(text(X(9.55), Y(7.95), "+4,00", 8, "#c0392b"))
for (x0, y0, x1, y1, t) in [(0, 10.3, 1.4, 12, "WC"), (7.30, 10.0, 8.85, 12, "WC/rés.")]:
    gf.append(rect(x0, y0, x1, y1, "#d6eaf8", "#222", 1) + text(X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2 + 3, t, 8))
gf.append(rect(1.6, 9.85, 3.95, 11.8, "#fef9e7", "#b7950b", 1.2, ' stroke-dasharray="6 3" fill-opacity="0.6"'))
gf.append(text(X(2.78), Y(10.95), "pavés de verre", 8, "#7d6608"))
gf.append(text(X(2.78), Y(10.6), "(sol du patio)", 8, "#7d6608"))
gf.append(rect(8.88, 0.35, 9.08, 0.78, "#f9e79f", "#7d6608", 1))
gf.append(text(X(9.10) + 4, Y(0.62), "compteurs", 7.5, "#7d6608", "start"))
for (x0, x1) in [(0.35, 3.85), (4.55, 8.50)]:
    gf.append(line(x0, 0, x1, 0, "#2e86c1", 5))
gf.append(line(8.95, 0, 10.15, 0, "#e74c3c", 4))
gf += [col(x, y) for x, y in COLS_GF]
gf += gf_lab
gf += chain_h([0, 4.20, 8.85, 10.25], Y(0) + 26, Y(0))
gf += chain_h([0, 10.25], Y(0) + 50)
gf += chain_h([0, 1.40, 4.20, 7.30, 8.85, 10.25], Y(12.45) - 12)
gf += chain_v([0, 3.0, 7.74, 12], PR + 22, X(0))
gf += chain_v([0, 12], PR + 48)
gf += chain_v([0, 0.80, 3.77, 4.77, 7.74, 12], PL - 16, X(10.25))
svg_gf = frame(gf, "Rez-de-chaussée — h = 4,00 m", True)

html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:14px;background:#fff}} .row{{display:flex;gap:10px;align-items:flex-start}} p{{font-size:11px;color:#444;margin:4px 0 0 6px}}</style></head><body>
<div class="row">{svg_up}{svg_gf}</div>
<p>ESQUISSE 7 (plan inversé) — cotes extérieures entre axes (m) ; dans les pièces : dimensions intérieures nettes approximatives. ■ poteaux · mobilier indicatif · tireté violet : lanterneau ventilé en toiture au-dessus de la cage et du puits.</p>
</body></html>"""
open("/home/user/habdne/adrar/plans7.html", "w").write(html)
tot = {}
for rooms in (ROOMS_UP, ROOMS_GF):
    for r in rooms:
        if r[7]:
            nx, ny = net(rooms, r); tot[r[1]] = tot.get(r[1], 0) + nx * ny
            print(f"{r[1]:5}{r[7]:22}{nx:5.2f} x {ny:5.2f} = {nx*ny:5.1f}")
print({k: round(v, 1) for k, v in tot.items()})
