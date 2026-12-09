# APD — Planche 4 : assainissement (EU/EV/EP) et Planche 5 : fondations.
# Même repère et même miroir que apd.py (Est à gauche, rue en bas).
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

S = 46; OX, OY = 150, 80
def X(x): return OX + (10.25 - x) * S
def Y(y): return OY + (12.0 - y) * S
def RR(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(X(x0), Y(y0), X(x1), Y(y1), fill, stroke, sw, extra)
def PL(pts, c, w, d=None, arrow=False):
    dd = f' stroke-dasharray="{d}"' if d else ""
    me = ' marker-end="url(#ar)"' if arrow else ""
    return f'<polyline points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)}" fill="none" stroke="{c}" stroke-width="{w}"{dd}{me}/>'

def base_gf(o):
    """Fond de plan RDC : mitoyens, locaux, cage, colonnes, cotes, rue."""
    o += [RR(-0.35, -0.0, 0, 12.3, "url(#h)", "none", 0), RR(10.25, 0, 10.6, 12.3, "url(#h)", "none", 0), RR(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
    o.append(RR(0, -2.6, 10.25, 0, "#eceae4", "none", 0))
    o.append(L(X(-0.35), Y(-2.6), X(10.6), Y(-2.6), "#999", 0.8, "6 4"))
    o.append(T(X(5.125), Y(-2.35) + 4, "trottoir (domaine public)", 8, "#777"))
    for (x0, x1, n) in [(0, 3.00, "Local 1"), (3.00, 5.85, "Local 2"), (5.85, 8.70, "Local 3")]:
        o.append(RR(x0, 0, x1, 12, "#fbf7ef", "#444", 1.2))
        o.append(T(X((x0 + x1) / 2), Y(10.9), n, 9, "#999", b=True))
    o.append(RR(8.70, 0, 10.25, 7.74, "#eef7f4", "#444", 1.2) + RR(8.70, 7.74, 10.25, 12, "#eeeeee", "#444", 1.2))
    o.append(T(X(9.47), Y(10.9), "Local tech.", 8, "#888", b=True))
    for k in range(13): o.append(L(X(8.70), Y(0.80 + k * 0.2475), X(10.25), Y(0.80 + k * 0.2475), "#c9ddd6", 0.6))
    for k in range(13): o.append(L(X(8.70), Y(4.77 + k * 0.2475), X(10.25), Y(4.77 + k * 0.2475), "#c9ddd6", 0.6))
    o.append(T(X(9.47), Y(2.3), "volée 1", 7, "#7a9", rot=-90) + T(X(9.47), Y(6.3), "volée 2", 7, "#7a9", rot=-90))
    o.append(RR(8.72, 3.79, 10.23, 4.75, "#f6fbf9", "#9bb", 0.6, ' stroke-dasharray="3 2"') )
    o.append(RR(0, 0, 10.25, 12, "none", "#222", 2))
    o.append(T(X(5.125), Y(12.1), "Mitoyen Sud", 9, "#2471a3"))
    o.append(T(X(10.43), Y(6), "Mitoyen Est", 9, "#2471a3", rot=-90) + T(X(-0.17), Y(6), "Mitoyen Ouest", 9, "#2471a3", rot=90))
    o.append(T(X(5.125), Y(-2.6) + 22, "RUE (18,00 m) — NORD ↓", 12, "#555", b=True))
    return o

COLS_GF = [(x, y) for y in (0, 3.0, 7.74, 12.0) for x in XS] + [(8.70, 4.77), (10.25, 4.77), (7.60, 12.0)]
def cols(o, fill="#111"):
    for (x, y) in COLS_GF:
        cx = min(max(x, 0.175), 10.075); cy = min(max(y, 0.175), 11.825)
        flat = x in (8.70, 10.25) and 3.0 <= y <= 12
        w, h = (0.25, 0.45) if flat else (0.35, 0.35)
        o.append(RR(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, fill, fill, 1))
    return o

# =====================================================================================
# PLANCHE 4 — ASSAINISSEMENT
# =====================================================================================
W = int(OX + 10.25 * S + 470); H = int(OY + 14.6 * S + 40)
a = svg_open(W, H) + [T(OX + 10.25 * S / 2, 34, "Plan des réseaux enterrés sous dallage RDC — EU/EV et EP (séparatif intérieur)", 13, b=True)]
a = base_gf(a); a = cols(a, "#666")
EU, EPc = "#a04000", "#1f77b4"
# regards
REG = {"R0": (9.47, 11.55), "R1": (9.47, 8.30), "R2": (9.47, 4.27), "R3": (9.47, 0.45), "RB": (9.47, -0.80)}
FE = {"R0": -0.55, "R1": -0.62, "R2": -0.70, "R3": -0.78, "RB": -0.85}
# collecteur principal EU/EV
a.append(PL([REG["R0"], REG["R1"], REG["R2"], REG["R3"], REG["RB"]], EU, 4))
# branchements des chutes (pied de chute → regard)
BR = [[(6.12, 11.82), (6.12, 11.55), REG["R0"]],            # S2
      [(6.10, 7.52), (6.10, 8.30), REG["R1"]],              # S4
      [(8.55, 3.40), (8.55, 4.27), REG["R2"]],              # S1
      [(3.00, 5.32), (3.00, 4.55), (8.55, 4.55), (8.80, 4.27), REG["R2"]]]   # S3
for p in BR: a.append(PL(p, EU, 2.4))
# réseau EP (parallèle, ne rejoint jamais l'EU à l'intérieur)
EPN = [[(6.15, 7.60), (6.35, 7.60), (6.35, 8.10), (9.85, 8.10), (9.85, -0.80)],       # EP1 → tranchée commune sous la cage
       [(8.55, 2.85), (8.55, 2.40), (9.85, 2.40)],                                   # EP2
       [(3.00, 11.80), (2.85, 11.80), (2.85, -0.80)],                                # EP4 (patio) + EP3 en chemin
       [(3.15, 2.85), (2.85, 2.85)]]                                                 # EP3
for p in EPN: a.append(PL(p, EPc, 2.2, "7 3"))
a.append(RR(9.70, -1.05, 10.00, -0.55, "#d6eaf8", EPc, 1.2) + RR(2.70, -1.05, 3.00, -0.55, "#d6eaf8", EPc, 1.2))
a.append(T(X(9.85) - 22, Y(-0.80) + 22, "RE1", 8, EPc, b=True, halo=True) + T(X(2.85), Y(-0.80) + 22, "RE2", 8, EPc, b=True, halo=True))
a.append(L(X(9.85), Y(-1.05), X(9.85), Y(-2.6), EPc, 2, "7 3", ' marker-end="url(#ar)"') + L(X(2.85), Y(-1.05), X(2.85), Y(-2.6), EPc, 2, "7 3", ' marker-end="url(#ar)"'))
a.append(T(X(2.85) - 6, Y(-1.85), "vers caniveau / réseau (prescription ONA)", 7, EPc, "end", halo=True))
# branchement au réseau public
a.append(L(X(9.47), Y(-0.80), X(9.47), Y(-2.6) + 8, EU, 4) + P([(X(9.47) - 6, Y(-2.6) + 8), (X(9.47) + 6, Y(-2.6) + 8), (X(9.47), Y(-2.6) + 20)], EU, "none"))
a.append(T(X(9.47) + 8, Y(-1.95), "branchement PVC Ø160 · p ≥ 3 %", 7.5, EU, "start", b=True, halo=True))
a.append(T(X(9.47) + 8, Y(-2.25), "→ collecteur public (axe chaussée)", 7.5, EU, "start", halo=True))
for n, (x, y) in REG.items():
    big = n == "RB"
    sz = 0.30 if big else 0.25
    a.append(RR(x - sz, y - sz, x + sz, y + sz, "#fdf2e9", EU, 1.6) + L(X(x - sz), Y(y - sz), X(x + sz), Y(y + sz), EU, 0.8) + L(X(x - sz), Y(y + sz), X(x + sz), Y(y - sz), EU, 0.8))
    a.append(T(X(x - sz) + 5, Y(y) + 3.5, n, 8.5, EU, "start", b=True, halo=True))
    a.append(T(X(x - sz) + 5, Y(y) + 14, "fe " + f(FE[n]), 7, EU, "start", halo=True))
# chutes et descentes
for (x, y, n) in [(8.55, 3.40, "S1"), (6.12, 11.82, "S2"), (3.00, 5.32, "S3"), (6.10, 7.52, "S4")]:
    a.append(C(X(x), Y(y), 6, "#a04000", "#fff", 1.5) + T(X(x) - 9, Y(y) + 3.5, n, 8.5, EU, "end", b=True, halo=True))
for (x, y, n) in [(6.15, 7.60, "EP1"), (8.55, 2.85, "EP2"), (3.15, 2.85, "EP3"), (3.00, 11.80, "EP4")]:
    a.append(C(X(x), Y(y), 4.5, EPc, "#fff", 1.2) + T(X(x) + 7, Y(y) + 12, n, 7.5, EPc, "start", b=True, halo=True))
# annotations de tronçons
a.append(T(X(9.47) + 9, Y(11.05), "EU/EV PVC Ø125 · p = 2 %", 7.5, EU, "start", rot=90, halo=True))
a.append(T(X(9.47) + 9, Y(6.6), "Ø125 · 2 %", 7.5, EU, "start", rot=90, halo=True))
a.append(T(X(7.0), Y(11.55) - 6, "Ø100 · 2 %", 7.5, EU, halo=True) + T(X(7.8), Y(8.30) - 6, "Ø100 · 2 %", 7.5, EU, halo=True))
a.append(T(X(5.8), Y(4.55) - 6, "Ø100 · 2 % sous dallage L2–L3 (sans regard)", 7.5, EU, halo=True))
a.append(T(X(2.85) - 8, Y(7.6), "EP Ø100 · 1 %", 7.5, EPc, "start", rot=90, halo=True))
a.append(T(X(9.85) + 4, Y(1.3), "EP Ø100", 7, EPc, "end", rot=-90, halo=True))
a.append(L(X(8.95), Y(7.74), X(9.95), Y(7.74), "#e67e22", 4))
a.append(T(X(5.0), Y(0.9), "fourreaux Ø160 réservés dans les", 7, "#555", halo=True) + T(X(5.0), Y(0.6), "longrines à chaque traversée", 7, "#555", halo=True))
# légende
lx = X(-0.35) + 40; ly = OY + 20
legs = [(EU, 4, None, "collecteur EU/EV enterré"), (EU, 2.4, None, "branchement de chute"), (EPc, 2.2, "7 3", "eaux pluviales (EP)")]
for i, (c, w, d, t) in enumerate(legs):
    a.append(L(lx, ly + i * 22, lx + 34, ly + i * 22, c, w, d) + T(lx + 42, ly + i * 22 + 3.5, t, 8.5, "#333", "start"))
y0 = ly + 66
a.append(C(lx + 8, y0, 6, EU, "#fff", 1.5) + T(lx + 42, y0 + 3.5, "chute EU/EV (S) — pied de chute à té de visite", 8.5, "#333", "start"))
a.append(C(lx + 8, y0 + 22, 4.5, EPc, "#fff", 1.2) + T(lx + 42, y0 + 25.5, "descente EP", 8.5, "#333", "start"))
a.append(R(lx, y0 + 36, lx + 16, y0 + 52, "#fdf2e9", EU, 1.6) + T(lx + 42, y0 + 48, "regard 50×50, tampon étanche", 8.5, "#333", "start"))
a.append(T(lx + 42, y0 + 61, "fe = fil d'eau (m / ±0,00 RDC)", 8, "#555", "start"))
a.append(R(lx, y0 + 72, lx + 16, y0 + 88, "#d6eaf8", EPc, 1.2) + T(lx + 42, y0 + 84, "regard EP (RE)", 8.5, "#333", "start"))
a.append(L(lx, y0 + 104, lx + 34, y0 + 104, "#e67e22", 4) + T(lx + 42, y0 + 107.5, "porte 0,70 (local tech. → vide sous", 8.5, "#333", "start") + T(lx + 42, y0 + 119, "volée 2 → regard R2)", 8.5, "#333", "start"))
# profil en long du collecteur
px0, pz0, ps, pzs = lx, y0 + 170, 21, 150
def PX(d): return px0 + d * ps
def PZ(z): return pz0 + (0.2 - z) * pzs
a.append(T(px0, pz0 - 28, "Profil en long R0 → RB (éch. horiz. ≠ vert.)", 9.5, "#222", "start", b=True))
pts = [("R0", 0.0), ("R1", 3.25), ("R2", 7.28), ("R3", 11.10), ("RB", 12.35)]
a.append(L(PX(0), PZ(0), PX(12.35), PZ(0), "#333", 1.2) + T(PX(12.35) + 4, PZ(0) + 3, "±0,00", 7.5, "#333", "start"))
a.append(L(PX(11.1), PZ(-0.15), PX(12.6), PZ(-0.15), "#888", 1, "4 2") + T(PX(12.6) + 4, PZ(-0.15) + 10, "trottoir ≈ −0,15", 7, "#777", "start"))
a.append(f'<polyline points="{" ".join(f"{PX(d):.1f},{PZ(FE[n]):.1f}" for n, d in pts)}" fill="none" stroke="{EU}" stroke-width="3"/>')
for n, d in pts:
    a.append(L(PX(d), PZ(0.05), PX(d), PZ(FE[n] - 0.08), "#777", 0.8) + T(PX(d), PZ(0.05) - 4, n, 8, EU, b=True))
    a.append(T(PX(d) + 3, PZ(FE[n]) + 14, f(FE[n]), 7, EU, "start"))
a.append(T(PX(5.5), PZ(-1.05), "Ø125 PVC CR8 · pente 2 % · recouvrement ≥ 0,40 sous dallage", 7.5, "#333"))
a.append('</svg>')
svg_ass = "".join(a)

# =====================================================================================
# PLANCHE 5 — FONDATIONS (pré-dimensionnement, σ_sol = 0,15 MPa HYPOTHÈSE)
# =====================================================================================
SIG = 0.15
# (x, y, type, B_x, B_y, N_ser MN)  — type : I isolée centrée, E excentrée (mitoyen / alignement), A angle, J jumelée (file 4-5), F filante
FOOT = [
    (3.00, 3.00, "I", 1.70, 1.70, 0.42), (5.85, 3.00, "I", 1.70, 1.70, 0.41),
    (5.85, 7.74, "I", 2.20, 2.20, 0.69), (3.00, 7.74, "I", 1.00, 1.00, 0.12),
    (0.00, 3.00, "E", 1.20, 1.20, 0.21), (0.00, 7.74, "E", 1.70, 1.70, 0.42),
    (3.00, 0.00, "E", 1.40, 1.40, 0.29), (5.85, 0.00, "E", 1.40, 1.40, 0.28),
    (3.00, 12.0, "E", 1.30, 1.30, 0.23), (5.85, 12.0, "E", 1.20, 1.20, 0.21),
    (0.00, 0.00, "A", 1.00, 1.00, 0.15), (0.00, 12.0, "A", 1.00, 1.00, 0.12),
]
# semelles jumelées sous la cage (files 4 et 5) : x de 8,15 à 10,25, B selon y
JUM = [(0.00, 1.00, 0.30, "J1"), (3.00, 1.00, 0.26, "J2"), (4.77, 1.00, 0.26, "J3"), (7.74, 1.30, 0.40, "J4")]
FIL = (7.10, 10.25, 11.0, 12.0, 0.39, "F1")   # filante arrière sous 4′, 4, 5 (x0, x1, y0, y1, N, nom)
def rect_of(x, y, t, bx, by):
    if t == "I": return (x - bx / 2, y - by / 2, x + bx / 2, y + by / 2)
    x0 = x - bx / 2; x1 = x + bx / 2; y0 = y - by / 2; y1 = y + by / 2
    if x == 0: x0, x1 = 0, bx
    if y == 0: y0, y1 = 0, by
    if y == 12: y0, y1 = 12 - by, 12
    return (x0, y0, x1, y1)

W5 = int(OX + 10.25 * S + 400); H5 = int(OY + 14.6 * S + 40)
b = svg_open(W5, H5) + [T(OX + 10.25 * S / 2, 34, "Plan de fondations — semelles, longrines, dallage RDC (pré-dimensionnement)", 13, b=True)]
b += [RR(-0.35, 0, 0, 12.3, "url(#h)", "none", 0), RR(10.25, 0, 10.6, 12.3, "url(#h)", "none", 0), RR(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
b.append(RR(0, 0, 10.25, 12, "#f7f5f0", "#222", 2))
b.append(L(X(-0.35), Y(0), X(10.6), Y(0), "#c0392b", 1.2, "10 4") + T(X(10.6), Y(0) + 14, "alignement (limite du domaine public) — aucune semelle au-delà", 7.5, "#c0392b", "start"))
area = 0.0; tab = []
for (x, y, t, bx, by, N) in FOOT:
    x0, y0, x1, y1 = rect_of(x, y, t, bx, by)
    col_ = {"I": "#d5dbdb", "E": "#f5cba7", "A": "#f1948a"}[t]
    b.append(RR(x0, y0, x1, y1, col_, "#333", 1.2))
    area += (x1 - x0) * (y1 - y0)
    tab.append((t, f"{f(bx)} × {f(by)}", N, (x1 - x0) * (y1 - y0)))
for (y, B, N, n) in JUM:
    y0 = 0 if y == 0 else y - B / 2; y1 = y0 + B
    b.append(RR(8.15, y0, 10.25, y1, "#a9cce3", "#333", 1.2) + T(X(9.2), Y((y0 + y1) / 2) + 3.5, n, 8, "#1b4f72", b=True, halo=True))
    area += 2.10 * B
x0, x1, y0, y1, N, n = FIL
b.append(RR(x0, y0, x1, y1, "#a9dfbf", "#333", 1.2) + T(X((x0 + x1) / 2), Y((y0 + y1) / 2) + 3.5, n, 8, "#145a32", b=True, halo=True))
area += (x1 - x0) * (y1 - y0)
# longrines
LONG_X = [0.175, 3.0, 7.74, 11.825]; LONG_Y = [0.175, 3.00, 5.85, 8.70, 10.075]
for y in LONG_X: b.append(L(X(0.175), Y(y), X(10.075), Y(y), "#7d3c98", 5, None, ' stroke-opacity="0.75"'))
for x in LONG_Y: b.append(L(X(x), Y(0.175), X(x), Y(11.825), "#7d3c98", 5, None, ' stroke-opacity="0.75"'))
for (x, ya, yb) in [(3.0, 0.175, 3.0), (5.85, 0.175, 3.0), (3.0, 7.74, 11.825), (5.85, 7.74, 11.825)]:
    b.append(L(X(x), Y(ya), X(x), Y(yb), "#4a235a", 8))
for (ya, xa, xb) in [(3.0, 0.175, 3.0), (7.74, 0.175, 3.0)]:
    b.append(L(X(xa), Y(ya), X(xb), Y(ya), "#4a235a", 8))
# poteaux
for (x, y) in COLS_GF:
    cx = min(max(x, 0.175), 10.075); cy = min(max(y, 0.175), 11.825)
    flat = x in (8.70, 10.25) and 3.0 <= y <= 12
    w, h = (0.25, 0.45) if flat else (0.35, 0.35)
    b.append(RR(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, "#111", "#111", 1))
# étiquettes semelles
LBL = ["S1", "S2", "S3", "S4", "E1", "E2", "E3", "E4", "E5", "E6", "A1", "A2"]
for (fo, nm) in zip(FOOT, LBL):
    x, y, t, bx, by, N = fo
    x0, y0, x1, y1 = rect_of(x, y, t, bx, by)
    b.append(T(X((x0 + x1) / 2) + (14 if t != "I" else 0), Y((y0 + y1) / 2) + (16 if t == "I" else 4), nm, 8, "#222", "middle", b=True, halo=True))
b.append(T(X(4.4), Y(5.4), "dallage BA 12 cm · treillis soudé", 8, "#555", halo=True) + T(X(4.4), Y(5.05), "film polyane · hérisson 20 cm compacté", 8, "#555", halo=True))
# axes
AXX = [("1", 0.0), ("2", 3.00), ("3", 5.85), ("4", 8.70), ("5", 10.25)]
AXY = [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)]
for nme, x in AXX:
    b.append(L(X(x), Y(12) - 6, X(x), Y(12) - 26, "#777", 0.6, "4 2") + C(X(x), Y(12) - 36, 10, "white", "#333") + T(X(x), Y(12) - 32, nme, 9, b=True))
for nme, y in AXY:
    b.append(L(X(0) + 6, Y(y), X(0) + 30, Y(y), "#777", 0.6, "4 2") + C(X(0) + 40, Y(y), 10, "white", "#333") + T(X(0) + 40, Y(y) + 3.5, nme, 9, b=True))
py_ = Y(0) + 30
b.append(L(X(0), py_, X(10.25), py_, "#1f4e79", 0.8))
for (u, v) in zip(XS, XS[1:]): b.append(tick(X(u), py_) + T((X(u) + X(v)) / 2, py_ - 4, f(v - u), 9, "#1f4e79"))
b.append(tick(X(10.25), py_) + T(X(5.125), py_ + 30, "RUE — NORD ↓", 11, "#555", b=True))
# légende + tableau
lx = X(-0.35) + 70; ly = OY + 10
items = [("#d5dbdb", "semelle isolée centrée (S)"), ("#f5cba7", "semelle excentrée — mitoyen / alignement (E)"), ("#f1948a", "semelle d'angle (A)"),
         ("#a9cce3", "semelle jumelée files 4-5, x = 8,15 → 10,25 (J)"), ("#a9dfbf", "semelle filante arrière (F)")]
for i, (c, t) in enumerate(items):
    b.append(R(lx, ly + i * 20, lx + 22, ly + i * 20 + 13, c, "#333", 1) + T(lx + 30, ly + i * 20 + 10.5, t, 8.5, "#333", "start"))
b.append(L(lx, ly + 108, lx + 22, ly + 108, "#7d3c98", 5) + T(lx + 30, ly + 111, "longrine 30×40 (chaînage)", 8.5, "#333", "start"))
b.append(L(lx, ly + 128, lx + 22, ly + 128, "#4a235a", 8) + T(lx + 30, ly + 131, "longrine de redressement 35×60", 8.5, "#333", "start"))
b.append(T(lx + 30, ly + 144, "(équilibre l'excentricité E / A)", 8, "#555", "start"))
ty = ly + 178
b.append(T(lx, ty, f"Pré-dimensionnement (σ sol = {f(SIG)} MPa, hypothèse)", 9.5, "#222", "start", b=True))
hdr = ["Rep.", "N ser (MN)", "B × L (m)", "h (m)"]
cx = [lx, lx + 50, lx + 135, lx + 225]
for c_, h_ in zip(cx, hdr): b.append(T(c_, ty + 20, h_, 8.5, "#222", "start", b=True))
b.append(L(lx, ty + 25, lx + 270, ty + 25, "#333", 0.8))
rows = []
for (fo, nm) in zip(FOOT, LBL):
    x, y, t, bx, by, N = fo
    hh = max(0.35, round(((max(bx, by) - 0.35) / 4 + 0.05) * 20 + 0.499) / 20)
    rows.append((nm, f(N), f"{f(bx)} × {f(by)}", f(hh)))
for (y, B, N, n) in JUM: rows.append((n, f(N), f"2,10 × {f(B)}", "0,40"))
rows.append(("F1", f(FIL[4]), "3,15 × 1,00", "0,40"))
for i, rw in enumerate(rows):
    for c_, v in zip(cx, rw): b.append(T(c_, ty + 40 + i * 15, v, 8, "#333", "start"))
yy = ty + 40 + len(rows) * 15 + 8
b.append(L(lx, yy - 10, lx + 270, yy - 10, "#333", 0.8))
b.append(T(lx, yy + 4, f"Emprise des semelles ≈ {f(area, 1)} m² / 123 m² ≈ {round(area / 123 * 100)} %", 8.5, "#222", "start", b=True))
b.append(T(lx, yy + 19, "< 50 % : semelles + longrines restent pertinentes", 8, "#555", "start"))
b.append(T(lx, yy + 33, "(au-delà, envisager un radier général)", 8, "#555", "start"))
b.append('</svg>')
svg_fond = "".join(b)

# ---------- coupe-type : semelle excentrée sur mitoyen + longrine de redressement
cs = svg_open(660, 330) + [T(330, 24, "Coupe-type : semelle excentrée (mitoyen) + longrine de redressement", 11, b=True)]
K = 120; ZX, ZZ = 70, 70
def CX(x): return ZX + x * K
def CZ(z): return ZZ + (0.3 - z) * K
cs.append(R(CX(-0.45), CZ(0.3), CX(0), CZ(-1.8), "url(#h)", "none", 0) + T(CX(-0.22), CZ(0.15), "voisin", 8, "#2471a3"))
cs.append(R(CX(0), CZ(0.0), CX(3.6), CZ(-1.8), "url(#sol)", "none", 0))
cs.append(R(CX(0), CZ(-1.50), CX(1.70), CZ(-1.60), "#ccc", "#555", 0.8))
cs.append(R(CX(0), CZ(-1.10), CX(1.70), CZ(-1.50), "#bfc9ca", "#222", 1.3))
cs.append(R(CX(0), CZ(0.3), CX(0.35), CZ(-1.10), "#7f8c8d", "#222", 1.3))
cs.append(R(CX(0), CZ(-0.50), CX(3.6), CZ(-1.10), "#d2b4de", "#222", 1.3))
cs.append(R(CX(2.75), CZ(-1.10), CX(3.6), CZ(-1.50), "#bfc9ca", "#222", 1.3) + T(CX(3.2), CZ(-1.62) + 4, "semelle intérieure", 7.5, "#333"))
cs.append(R(CX(0), CZ(0.0), CX(3.6), CZ(0.12), "#e5e7e9", "#555", 0.8) + R(CX(0.35), CZ(-0.10), CX(3.6), CZ(-0.0), "#f0e6d2", "none", 0))
cs.append(T(CX(1.9), CZ(-0.80) + 3, "longrine de redressement 35×60 (sur semelles)", 8, "#4a235a", b=True))
cs.append(T(CX(0.85), CZ(-1.28) + 3, "semelle E2 : 1,70 × 1,70 · h 0,40", 8, "#222"))
cs.append(T(CX(0.85), CZ(-1.68) + 6, "béton de propreté 10 cm", 7, "#555"))
cs.append(T(CX(2.0), CZ(0.06) + 3, "dallage 12 cm sur hérisson", 7, "#555"))
cs.append(T(CX(0.18), CZ(0.3) - 4, "poteau 35×35", 7.5, "#222"))
cs += lvl_marks(CZ, CX(3.6) + 34, [(0.0, "±0,00"), (-1.50, "−1,50 (hyp.)")], "start")
cs.append(L(CX(0), CZ(-1.9), CX(1.70), CZ(-1.9), "#1f4e79", 0.8) + tick(CX(0), CZ(-1.9)) + tick(CX(1.70), CZ(-1.9)) + T(CX(0.85), CZ(-1.9) + 14, "1,70", 8.5, "#1f4e79"))
cs.append(T(CX(-0.22), CZ(-0.6), "joint", 7, "#c0392b", rot=-90) + L(CX(0), CZ(0.3), CX(0), CZ(-1.6), "#c0392b", 1.2, "4 2"))
cs.append('</svg>')
svg_cs = "".join(cs)

page("apd4", "APD — Planche 4 : assainissement EU/EV et eaux pluviales (pré-dimensionnement — DTU 60.11 / NF EN 12056)", svg_ass,
     "<ul><li><b>Principe :</b> réseau intérieur séparatif (EU/EV ≠ EP). Un seul branchement EU/EV au réseau public, Ø160, en façade Nord. Raccordement, cote du collecteur public et mode de rejet des EP à obtenir auprès de l'ONA. Fosse septique (DTU 64.1) seulement si la rue n'est pas desservie.</li>"
     "<li><b>Chutes S1–S4 :</b> PVC Ø100. Ventilation primaire prolongée hors toiture avec chapeau. Té de visite au pied de chaque chute, accessible par trappe dans la gaine.</li>"
     "<li><b>Collecteur :</b> PVC Ø125 à 2 %. Il passe sous la cage (volée 1 sur remblai), avec des regards seulement dans des parties communes : R0 et R1 dans le local technique, R2 dans le vide sous la volée 2 (porte depuis le local technique), R3 dans l'entrée. Aucun regard dans les locaux commerciaux.</li>"
     "<li><b>EP :</b> EP1 (gaine S4) et EP2 dans la tranchée de la cage. EP3 et EP4 (sol du patio à +4,00) le long du mur L1/L2. Regards RE1 et RE2 en limite de propriété.</li>"
     "<li><b>Fils d'eau :</b> indicatifs, à recaler sur la cote du collecteur public relevée sur place.</li></ul>")
page("apd5", "APD — Planche 5 : fondations (pré-dimensionnement CBA 93 / BAEL 91, DTR BC 2.33.1 — à confirmer par étude de sol et note de calcul)", svg_fond + svg_cs,
     "<ul><li><b>Charges :</b> 4 planchers porteurs (+4,00, +7,06, +10,12, terrasse +13,18), q<sub>ser</sub> ≈ 8,5 kN/m² par niveau, +8 % pour le poids propre des poteaux. Surfaces d'influence avec porte-à-faux de 1,20 m. Rangée D : poutre P3 sur 5,85 m aux étages, d'où N(D3) ≈ 0,69 MN avec les réservoirs.</li>"
     "<li><b>Contrainte de sol :</b> σ = 0,15 MPa et ancrage −1,50 m sont des <b>hypothèses de travail</b>. L'étude géotechnique (DTR BC 2.33.1) doit aussi : rechercher d'éventuelles galeries de foggara ou cavités sous la parcelle ; vérifier l'agressivité du sol (sulfates, chlorures) pour choisir le ciment (CRS si nécessaire) ; reconnaître les fondations des voisins.</li>"
     "<li><b>Semelles excentrées :</b> pas de débord sur les mitoyens ni sur le domaine public, d'où des semelles excentrées sur les quatre côtés. L'excentricité est reprise par les longrines de redressement 35×60 vers la semelle intérieure voisine.</li>"
     "<li><b>Files 4-5 :</b> les files 4 et 5 sont à 1,55 m. Leurs semelles se chevaucheraient, elles sont donc jumelées (J1–J4) ; une filante F1 reprend 4′, 4 et 5 à l'arrière.</li>"
     "<li><b>Hauteur des semelles :</b> h ≥ (B − b)/4 + 5 cm (méthode des bielles, BAEL 91). Enrobage 5 cm. Traversées de longrines par les réseaux : fourreaux réservés (voir planche 4).</li></ul>")
print("ok")
