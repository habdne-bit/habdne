# APD — Planche 4 : assainissement (EU/EV/EP) et Planche 5 : fondations.
# Même repère et même miroir que apd.py (Est à gauche, rue en bas).
# Rév. B : aucune chute ni descente verticale dans les locaux commerciaux (dévoiement sous plancher +4,00
#          vers le local technique) ; fondations sur planche seule, sans coupe-type.
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

def mk(S_, OX_, OY_):
    X = lambda x: OX_ + (10.25 - x) * S_
    Y = lambda y: OY_ + (12.0 - y) * S_
    return X, Y

COLS_GF = [(x, y) for y in (0, 3.0, 7.74, 12.0) for x in XS] + [(8.70, 4.77), (10.25, 4.77), (7.60, 12.0)]

# =====================================================================================
# PLANCHE 4 — ASSAINISSEMENT
# =====================================================================================
S = 50; OX, OY = 120, 80
X, Y = mk(S, OX, OY)
def RR(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(X(x0), Y(y0), X(x1), Y(y1), fill, stroke, sw, extra)
def PL(pts, c, w, d=None):
    dd = f' stroke-dasharray="{d}"' if d else ""
    return f'<polyline points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"{dd}/>'

EU, EPc, BT = "#a04000", "#1f77b4", "#8e44ad"
W = int(OX + 10.25 * S + 520); H = int(OY + 14.6 * S + 150)
a = svg_open(W, H) + [T(OX + 10.25 * S / 2, 34, "Plan RDC — réseaux EU/EV et EP : aucune canalisation verticale dans les locaux", 13, b=True)]
# fond de plan
a += [RR(-0.35, 0, 0, 12.3, "url(#h)", "none", 0), RR(10.25, 0, 10.6, 12.3, "url(#h)", "none", 0), RR(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
a.append(RR(0, -2.6, 10.25, 0, "#eceae4", "none", 0) + L(X(-0.35), Y(-2.6), X(10.6), Y(-2.6), "#999", 0.8, "6 4"))
a.append(T(X(5.125), Y(-2.35) + 4, "trottoir (domaine public)", 8, "#777"))
for (x0, x1, n) in [(0, 3.00, "Local 1"), (3.00, 5.85, "Local 2"), (5.85, 8.70, "Local 3")]:
    a.append(RR(x0, 0, x1, 12, "#fbf7ef", "#444", 1.2) + T(X((x0 + x1) / 2), Y(10.6), n, 10, "#999", b=True))
a.append(RR(8.70, 0, 10.25, 7.74, "#eef7f4", "#444", 1.2) + RR(8.70, 7.74, 10.25, 12, "#e6e6e6", "#444", 1.2))
for k in range(13): a.append(L(X(8.70), Y(0.80 + k * 0.2475), X(10.25), Y(0.80 + k * 0.2475), "#c9ddd6", 0.6))
for k in range(13): a.append(L(X(8.70), Y(4.77 + k * 0.2475), X(10.25), Y(4.77 + k * 0.2475), "#c9ddd6", 0.6))
a.append(T(X(9.47), Y(10.05), "LOCAL", 8, "#555", b=True) + T(X(9.47), Y(9.80), "TECH.", 8, "#555", b=True))
a.append(T(X(9.47), Y(2.3), "cage", 7, "#7a9", rot=-90))
a.append(RR(0, 0, 10.25, 12, "none", "#222", 2))
for (x, y) in COLS_GF:
    cx = min(max(x, 0.175), 10.075); cy = min(max(y, 0.175), 11.825)
    w, h = (0.25, 0.45) if (x in (8.70, 10.25) and 3.0 <= y <= 12) else (0.35, 0.35)
    a.append(RR(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, "#777", "#777", 1))
# soffites techniques (coffres sous plancher +4,00) — bande violette
SOF = [(3.00, 11.50, 8.70, 11.98), (3.00, 7.25, 8.70, 7.70), (8.22, 0.15, 8.70, 8.30), (3.00, 0.15, 3.45, 7.70)]
for (x0, y0, x1, y1) in SOF: a.append(RR(x0, y0, x1, y1, "#e8daef", BT, 0.8, ' stroke-dasharray="5 3" fill-opacity="0.85"'))
a.append(T(X(4.30), Y(11.74) + 3, "soffite BT-1", 7.5, BT, b=True, halo=True))
a.append(T(X(4.00), Y(7.47) + 3, "soffite BT-2", 7.5, BT, b=True, halo=True))
a.append(T(X(8.46), Y(1.60), "soffite BT-3", 7.5, BT, b=True, rot=-90, halo=True))
a.append(T(X(3.22), Y(1.60), "soffite BT-4", 7.5, BT, b=True, rot=-90, halo=True))
# canalisations suspendues (dans soffites, sous +4,00)
SUSP_EU = [[(6.12, 11.82), (6.12, 11.66), (9.15, 11.66)],                                       # S2
           [(3.00, 5.32), (3.22, 5.32), (3.22, 7.40), (8.42, 7.40), (8.42, 8.12), (9.15, 8.12)],  # S3 → S4 → S1
           [(6.10, 7.52), (6.10, 7.40)], [(8.55, 3.40), (8.42, 3.40), (8.42, 7.40)]]
SUSP_EP = [[(3.00, 11.80), (9.95, 11.80)],                                                       # EP4 patio
           [(6.15, 7.60), (8.30, 7.60), (8.30, 8.28), (9.95, 8.28)],                             # EP1
           [(8.55, 2.85), (8.48, 2.85), (8.48, 0.20), (8.70, 0.20)],                             # EP2 → trumeau axe 4
           [(3.15, 2.85), (3.15, 0.20), (3.00, 0.20)]]                                           # EP3 → trumeau axe 2
for p in SUSP_EU: a.append(PL(p, EU, 2.2, "9 3"))
for p in SUSP_EP: a.append(PL(p, EPc, 1.8, "3 3"))
# descentes verticales : uniquement dans le local technique et les trumeaux de façade
for (x, y, n) in [(9.15, 11.66, "DA"), (9.15, 8.12, "DB")]:
    a.append(C(X(x), Y(y), 6.5, "white", EU, 2.4) + C(X(x), Y(y), 2.5, EU, EU, 1) + T(X(x) + (10 if n == "DA" else 0), Y(y) + (4 if n == "DA" else 20), n, 8, EU, "start" if n == "DA" else "middle", b=True, halo=True))
for (x, y, n) in [(9.95, 11.80, "DE1"), (9.95, 8.28, "DE2"), (8.70, 0.12, "DE3"), (3.00, 0.12, "DE4")]:
    a.append(C(X(x), Y(y), 5, "white", EPc, 2) + C(X(x), Y(y), 2, EPc, EPc, 1))
a.append(T(X(9.95) + 8, Y(11.80) + 14, "DE1", 7.5, EPc, "start", b=True, halo=True) + T(X(9.95) + 8, Y(8.28) + 14, "DE2", 7.5, EPc, "start", b=True, halo=True))
a.append(T(X(8.70) + 8, Y(0.12) + 22, "DE3", 7.5, EPc, "start", b=True, halo=True) + T(X(3.00) + 6, Y(0.12) - 8, "DE4", 7.5, EPc, "start", b=True, halo=True))
# arrivées des étages (chutes et descentes arrêtées à +4,00 : dessinées en pointillé fin)
for (x, y, n) in [(8.55, 3.40, "S1"), (6.12, 11.82, "S2"), (3.00, 5.32, "S3"), (6.10, 7.52, "S4")]:
    a.append(C(X(x), Y(y), 5.5, "white", EU, 1.3, ) + T(X(x) + 8, Y(y) - 6, n, 8, EU, "start", b=True, halo=True))
for (x, y, n) in [(6.15, 7.60, "EP1"), (8.55, 2.85, "EP2"), (3.15, 2.85, "EP3"), (3.00, 11.80, "EP4")]:
    a.append(C(X(x), Y(y), 4, "white", EPc, 1.2) + T(X(x) + 7, Y(y) + 13, n, 7.5, EPc, "start", b=True, halo=True))
# réseau enterré : uniquement local technique + cage + trottoir
REG = {"R0": (9.40, 11.15), "R1": (9.40, 8.70), "R3": (9.40, 0.45), "RB": (9.40, -0.80)}
FE = {"R0": -0.55, "R1": -0.60, "R3": -0.77, "RB": -0.80}
a.append(PL([REG["R0"], REG["R1"], REG["R3"], REG["RB"]], EU, 4.5))
a.append(PL([(9.15, 11.66), (9.15, 11.40), REG["R0"]], EU, 3) + PL([(9.15, 8.12), (9.15, 8.45), REG["R1"]], EU, 3))
a.append(PL([(9.95, 11.80), (9.95, -0.80)], EPc, 2.6, "8 3"))
a.append(PL([(8.70, 0.12), (8.70, -0.80), (9.80, -0.80)], EPc, 2.6, "8 3") + PL([(3.00, 0.12), (3.00, -0.80)], EPc, 2.6, "8 3"))
a.append(L(X(9.40), Y(-1.10), X(9.40), Y(-2.6) + 8, EU, 4.5) + P([(X(9.40) - 6, Y(-2.6) + 8), (X(9.40) + 6, Y(-2.6) + 8), (X(9.40), Y(-2.6) + 20)], EU, "none"))
for x in (9.95, 3.00):
    a.append(L(X(x), Y(-1.05), X(x), Y(-2.6) + 8, EPc, 2, "8 3") + P([(X(x) - 5, Y(-2.6) + 8), (X(x) + 5, Y(-2.6) + 8), (X(x), Y(-2.6) + 18)], EPc, "none"))
for n, (x, y) in REG.items():
    sz = 0.30 if n == "RB" else 0.25
    a.append(RR(x - sz, y - sz, x + sz, y + sz, "#fdf2e9", EU, 1.6) + L(X(x - sz), Y(y - sz), X(x + sz), Y(y + sz), EU, 0.8) + L(X(x - sz), Y(y + sz), X(x + sz), Y(y - sz), EU, 0.8))
    a.append(T(X(x - sz) + 4, Y(y) - 2, n, 8.5, EU, "start", b=True, halo=True) + T(X(x - sz) + 4, Y(y) + 9, "fe " + f(FE[n]), 7, EU, "start", halo=True))
for (x, n) in [(9.95, "RE1"), (3.00, "RE2")]:
    a.append(RR(x - 0.15, -1.05, x + 0.15, -0.55, "#d6eaf8", EPc, 1.2) + T(X(x) - 9, Y(-0.80) + 3, n, 8, EPc, "end", b=True, halo=True))
a.append(T(X(9.40) + 10, Y(-1.95), "branchement PVC Ø160 · p ≥ 3 %", 7.5, EU, "start", b=True, halo=True))
a.append(T(X(9.40) + 10, Y(-2.25), "→ collecteur public (axe chaussée)", 7.5, EU, "start", halo=True))
a.append(T(X(3.00) - 8, Y(-1.85), "EP → caniveau ou réseau (prescription ONA)", 7.5, EPc, "end", halo=True))
a.append(T(X(9.40) + 9, Y(5.2), "EU/EV Ø125 enterré · 2 % (sous volée 1, sans raccord)", 7.5, EU, "start", rot=90, halo=True))
a.append(T(X(5.85), Y(11.25) + 3, "S2 Ø100 + EP4 Ø100 · pente 1 %", 7, "#555", halo=True))
a.append(T(X(5.85), Y(7.03) + 3, "S3 + S4 + S1 Ø100 · EP1 Ø100 · pente 1 %", 7, "#555", halo=True))
a.append(T(X(5.85), Y(5.9), "sous BT-2 : passage sous la poutre D", 7, "#555", halo=True) + T(X(5.85), Y(5.6), "uniquement au droit de BT-3 (x ≈ 8,45)", 7, "#555", halo=True))
# légende
lx = X(-0.35) + 40; ly = OY + 10
leg = [(EU, 2.2, "9 3", "EU/EV suspendue sous +4,00 (dans soffite)"), (EPc, 1.8, "3 3", "EP suspendue sous +4,00 (dans soffite)"),
       (EU, 4.5, None, "collecteur EU/EV enterré"), (EPc, 2.6, "8 3", "EP enterrée")]
for i, (c, w, d, t) in enumerate(leg):
    a.append(L(lx, ly + i * 20, lx + 34, ly + i * 20, c, w, d) + T(lx + 42, ly + i * 20 + 3.5, t, 8.5, "#333", "start"))
yb = ly + 84
a.append(R(lx, yb - 7, lx + 34, yb + 7, "#e8daef", BT, 0.8, ' stroke-dasharray="5 3"') + T(lx + 42, yb + 3.5, "soffite technique (coffre plâtre hydrofuge,", 8.5, "#333", "start"))
a.append(T(lx + 42, yb + 15, "laine minérale) — h libre dessous ≥ 3,30 m", 8.5, "#333", "start"))
a.append(C(lx + 17, yb + 34, 5.5, "white", EU, 1.3) + T(lx + 42, yb + 37.5, "chute d'étage arrêtée à +4,00 (dévoiement)", 8.5, "#333", "start"))
a.append(C(lx + 17, yb + 56, 6.5, "white", EU, 2.4) + C(lx + 17, yb + 56, 2.5, EU, EU) + T(lx + 42, yb + 59.5, "descente verticale EU au RDC (local tech.)", 8.5, "#333", "start"))
a.append(C(lx + 17, yb + 78, 5, "white", EPc, 2) + C(lx + 17, yb + 78, 2, EPc, EPc) + T(lx + 42, yb + 81.5, "descente EP au RDC (local tech. / trumeau)", 8.5, "#333", "start"))
a.append(R(lx + 9, yb + 92, lx + 25, yb + 108, "#fdf2e9", EU, 1.6) + T(lx + 42, yb + 104, "regard 50×50, tampon étanche · fe = fil d'eau", 8.5, "#333", "start"))
# schéma de principe (coupe non à l'échelle)
sx, sy = lx, yb + 150
a.append(T(sx, sy - 12, "Schéma de principe (coupe, sans échelle)", 9.5, "#222", "start", b=True))
lv = [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18")]
ZZ = lambda z: sy + 300 - z * 20
cw = 340
a.append(R(sx, ZZ(4.0), sx + 240, ZZ(0), "#fbf7ef", "#999", 0.6) + T(sx + 120, ZZ(1.6), "LOCAL COMMERCIAL", 8.5, "#999", b=True))
a.append(T(sx + 120, ZZ(1.0), "aucune canalisation verticale", 8, "#1e8449", b=True))
a.append(R(sx + 240, ZZ(4.0), sx + 300, ZZ(0), "#e6e6e6", "#999", 0.6) + T(sx + 270, ZZ(2.6), "local", 7, "#555") + T(sx + 270, ZZ(2.2), "tech.", 7, "#555"))
a.append(R(sx, ZZ(13.18), sx + 300, ZZ(4.0), "#f4f6f7", "#bbb", 0.5) + T(sx + 150, ZZ(9.2), "LOGEMENTS (gaines S1–S4 inchangées)", 8, "#888", b=True))
for z, t in lv: a.append(L(sx - 4, ZZ(z), sx + cw - 30, ZZ(z), "#888", 0.8) + T(sx + cw - 26, ZZ(z) + 3, t, 7.5, "#1f4e79", "start"))
a.append(L(sx - 4, ZZ(-0.9), sx + cw - 30, ZZ(-0.9), "#c8b89a", 0.5))
a.append(R(sx, ZZ(4.0) - 2, sx + 300, ZZ(3.55), "#e8daef", BT, 0.6, ' stroke-dasharray="5 3"'))
for xs in (40, 120, 200):
    a.append(L(sx + xs, ZZ(13.18) - 14, sx + xs, ZZ(3.72), EU, 2.2))
    a.append(T(sx + xs, ZZ(13.18) - 18, "VP", 7, EU, b=True))
a.append(L(sx + 40, ZZ(3.72), sx + 268, ZZ(3.62), EU, 2.2, "9 3"))
a.append(L(sx + 268, ZZ(3.62), sx + 268, ZZ(-0.6), EU, 3) + L(sx + 268, ZZ(-0.6), sx + 300, ZZ(-0.62), EU, 3.5))
a.append(L(sx + 300, ZZ(-0.62), sx + 330, ZZ(-0.64), EU, 3.5) + T(sx + 316, ZZ(-0.62) + 14, "→ RB", 7.5, EU, b=True))
a.append(T(sx + 150, ZZ(3.55) + 11, "dévoiement dans soffite (pente ≥ 1 %)", 7, BT, b=True))
a.append(T(sx + 72, ZZ(-0.6) + 3, "dallage : aucun regard dans les locaux", 7, "#555"))
# profil en long
px0, pz0, ps, pzs = lx, sy + 360, 22, 160
PX = lambda d: px0 + d * ps
PZ = lambda z: pz0 + (0.2 - z) * pzs
a.append(T(px0, pz0 - 10, "Profil en long R0 → RB (éch. horiz. ≠ vert.)", 9.5, "#222", "start", b=True))
pts = [("R0", 0.0), ("R1", 2.45), ("R3", 10.70), ("RB", 11.95)]
a.append(L(PX(0), PZ(0), PX(11.95), PZ(0), "#333", 1.2) + T(PX(11.95) + 4, PZ(0) + 3, "±0,00", 7.5, "#333", "start"))
a.append(f'<polyline points="{" ".join(f"{PX(d):.1f},{PZ(FE[n]):.1f}" for n, d in pts)}" fill="none" stroke="{EU}" stroke-width="3"/>')
for n, d in pts:
    a.append(L(PX(d), PZ(0.05), PX(d), PZ(FE[n] - 0.08), "#777", 0.8) + T(PX(d), PZ(0.05) - 4, n, 8, EU, b=True))
    a.append(T(PX(d) + 3, PZ(FE[n]) + 14, f(FE[n]), 7, EU, "start"))
a.append(T(PX(5.5), PZ(-1.0), "Ø125 PVC CR8 · pente 2 %", 7.5, "#333"))
a.append('</svg>')
svg_ass = "".join(a)

# =====================================================================================
# PLANCHE 5 — FONDATIONS (planche seule, sans coupe)
# =====================================================================================
SIG = 0.15
FOOT = [  # (rep, x, y, type, Bx, By, N_ser MN)
    ("S1", 3.00, 3.00, "I", 1.70, 1.70, 0.42), ("S2", 5.85, 3.00, "I", 1.70, 1.70, 0.41),
    ("S3", 5.85, 7.74, "I", 2.20, 2.20, 0.69), ("S4", 3.00, 7.74, "I", 1.00, 1.00, 0.12),
    ("E1", 0.00, 3.00, "E", 1.00, 1.40, 0.21), ("E2", 0.00, 7.74, "E", 1.20, 2.40, 0.42),
    ("E3", 3.00, 0.00, "E", 2.00, 1.00, 0.29), ("E4", 5.85, 0.00, "E", 2.00, 1.00, 0.28),
    ("E5", 3.00, 12.0, "E", 1.60, 1.00, 0.23), ("E6", 5.85, 12.0, "E", 1.40, 1.00, 0.21),
    ("A1", 0.00, 0.00, "A", 1.00, 1.00, 0.15), ("A2", 0.00, 12.0, "A", 1.00, 1.00, 0.12),
]
JUM = [("J1", 0.00, 1.00, 0.30), ("J2", 3.00, 1.00, 0.26), ("J3", 4.77, 1.00, 0.26), ("J4", 7.74, 1.30, 0.40)]
FIL = ("F1", 7.10, 10.25, 11.0, 12.0, 0.39)
def rect_of(x, y, t, bx, by):
    x0, x1, y0, y1 = x - bx / 2, x + bx / 2, y - by / 2, y + by / 2
    if t != "I":
        if x == 0: x0, x1 = 0, bx
        if y == 0: y0, y1 = 0, by
        if y == 12: y0, y1 = 12 - by, 12
    return (x0, y0, x1, y1)
def h_of(B): return max(0.35, round(((B - 0.35) / 4 + 0.05) * 20 + 0.499) / 20)

S5 = 64; OX5, OY5 = 110, 150
X5, Y5 = mk(S5, OX5, OY5)
def Q(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(X5(x0), Y5(y0), X5(x1), Y5(y1), fill, stroke, sw, extra)
W5 = int(OX5 + 10.25 * S5 + 560); H5 = int(OY5 + 13.0 * S5 + 70)
b = svg_open(W5, H5) + [T(OX5 + 10.25 * S5 / 2, 40, "PLAN DE FONDATIONS — semelles et longrines", 16, b=True),
                        T(OX5 + 10.25 * S5 / 2, 60, "pré-dimensionnement pour σ sol = 0,15 MPa (hypothèse) · ancrage −1,50 m (hypothèse)", 10, "#555")]
b += [Q(-0.35, 0, 0, 12.3, "url(#h)", "none", 0), Q(10.25, 0, 10.6, 12.3, "url(#h)", "none", 0), Q(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
b.append(Q(0, 0, 10.25, 12, "#fbfbf9", "#222", 2.2))
b.append(L(X5(-0.35), Y5(0), X5(10.6), Y5(0), "#c0392b", 1.4, "10 4"))
b.append(T(X5(5.125), Y5(0) + 16, "alignement sur rue — aucune semelle au-delà", 9, "#c0392b"))
b.append(T(X5(5.125), Y5(12.15), "Mitoyen Sud", 10, "#2471a3") + T(X5(10.45), Y5(6), "Mitoyen Est", 10, "#2471a3", rot=-90) + T(X5(-0.20), Y5(6), "Mitoyen Ouest", 10, "#2471a3", rot=90))
# longrines (rectangles à l'échelle, sous les semelles graphiquement)
LG = "#d7bde2"; LGR = "#a569bd"
for y in (0.15, 3.0, 7.74, 11.85):
    b.append(Q(0.15, y - 0.15, 10.10, y + 0.15, LG, "#8e44ad", 0.8))
for x in (0.15, 3.0, 5.85, 8.70, 10.10):
    b.append(Q(x - 0.15, 0.15, x + 0.15, 11.85, LG, "#8e44ad", 0.8))
for (x0, y0, x1, y1) in [(2.825, 0.15, 3.175, 3.0), (5.675, 0.15, 6.025, 3.0), (2.825, 7.74, 3.175, 11.85), (5.675, 7.74, 6.025, 11.85),
                         (0.15, 2.825, 3.0, 3.175), (0.15, 7.565, 3.0, 7.915)]:
    b.append(Q(x0, y0, x1, y1, LGR, "#5b2c6f", 1))
# semelles
COLF = {"I": "#d5dbdb", "E": "#f5cba7", "A": "#f1948a"}
area = 0.0
for (n, x, y, t, bx, by, N) in FOOT:
    x0, y0, x1, y1 = rect_of(x, y, t, bx, by)
    b.append(Q(x0, y0, x1, y1, COLF[t], "#333", 1.4, ' fill-opacity="0.92"'))
    area += (x1 - x0) * (y1 - y0)
for (n, y, B, N) in JUM:
    y0 = 0 if y == 0 else y - B / 2
    b.append(Q(8.15, y0, 10.25, y0 + B, "#a9cce3", "#333", 1.4, ' fill-opacity="0.92"')); area += 2.10 * B
n, x0, x1, y0, y1, N = FIL
b.append(Q(x0, y0, x1, y1, "#a9dfbf", "#333", 1.4, ' fill-opacity="0.92"')); area += (x1 - x0) * (y1 - y0)
# poteaux
for (x, y) in COLS_GF:
    cx = min(max(x, 0.175), 10.075); cy = min(max(y, 0.175), 11.825)
    w, h = (0.25, 0.45) if (x in (8.70, 10.25) and 3.0 <= y <= 12) else (0.35, 0.35)
    b.append(Q(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, "#111", "#111", 1))
# étiquettes semelles (repère + dimensions)
def tag(px, py, n, dims):
    return (R(px - 33, py - 13, px + 33, py + 15, "white", "#333", 0.8, ' rx="3"') + T(px, py - 1, n, 9.5, "#111", b=True) + T(px, py + 11, dims, 8, "#333"))
OFF = {"S1": (0, -0.55), "S2": (0, -0.55), "S3": (0, -0.75), "S4": (0, -0.75), "E1": (0.62, -0.95), "E2": (0.95, 1.55),
       "E3": (0.0, 1.30), "E4": (0.0, 1.30), "E5": (0.0, -1.35), "E6": (0.0, -1.35), "A1": (0.70, 0.75), "A2": (0.75, -0.75)}
for (n, x, y, t, bx, by, N) in FOOT:
    dx, dy = OFF[n]
    b.append(tag(X5(x + dx), Y5(y + dy), n, f"{f(bx)} × {f(by)}"))
for (n, y, B, N) in JUM:
    yc = (0 if y == 0 else y - B / 2) + B / 2
    b.append(tag(X5(7.55), Y5(yc), n, f"2,10 × {f(B)}"))
b.append(tag(X5(8.67), Y5(10.4), "F1", "3,15 × 1,00"))
# axes et cotes
for nme, x in [("1", 0.0), ("2", 3.00), ("3", 5.85), ("4", 8.70), ("5", 10.25)]:
    b.append(L(X5(x), Y5(12) - 22, X5(x), Y5(12) - 40, "#777", 0.6, "4 2") + C(X5(x), Y5(12) - 52, 12, "white", "#333") + T(X5(x), Y5(12) - 48, nme, 10.5, b=True))
for nme, y in [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)]:
    b.append(L(X5(0) + 22, Y5(y), X5(0) + 40, Y5(y), "#777", 0.6, "4 2") + C(X5(0) + 52, Y5(y), 12, "white", "#333") + T(X5(0) + 52, Y5(y) + 4, nme, 10.5, b=True))
py_ = Y5(0) + 40
b.append(L(X5(0), py_, X5(10.25), py_, "#1f4e79", 0.8))
for (u, v) in zip(XS, XS[1:]): b.append(tick(X5(u), py_) + T((X5(u) + X5(v)) / 2, py_ - 5, f(v - u), 10, "#1f4e79"))
b.append(tick(X5(10.25), py_) + T(X5(5.125), py_ + 26, "RUE — NORD ↓", 12, "#555", b=True))
cx_ = X5(0) + 82
for (u, v) in zip([0, 3.0, 4.77, 7.74], [3.0, 4.77, 7.74, 12.0]):
    b.append(tick(cx_, Y5(u)) + T(cx_ + 6, (Y5(u) + Y5(v)) / 2 + 4, f(v - u), 10, "#1f4e79", "start"))
b.append(L(cx_, Y5(0), cx_, Y5(12), "#1f4e79", 0.8) + tick(cx_, Y5(12)))
# légende
lx = X5(0) + 150; ly = OY5 + 10
items = [("#d5dbdb", "S — semelle isolée centrée"), ("#f5cba7", "E — semelle excentrée (mitoyen / alignement)"), ("#f1948a", "A — semelle d'angle"),
         ("#a9cce3", "J — semelle jumelée files 4-5 (x 8,15 → 10,25)"), ("#a9dfbf", "F — semelle filante arrière")]
for i, (c, t) in enumerate(items):
    b.append(R(lx, ly + i * 22, lx + 24, ly + i * 22 + 14, c, "#333", 1) + T(lx + 32, ly + i * 22 + 11, t, 9, "#333", "start"))
b.append(R(lx, ly + 112, lx + 24, ly + 120, LG, "#8e44ad", 0.8) + T(lx + 32, ly + 120, "longrine de chaînage 30×40", 9, "#333", "start"))
b.append(R(lx, ly + 133, lx + 24, ly + 142, LGR, "#5b2c6f", 1) + T(lx + 32, ly + 142, "longrine de redressement 35×60", 9, "#333", "start"))
b.append(T(lx + 32, ly + 156, "(reprend l'excentricité des semelles E / A)", 8, "#555", "start"))
b.append(R(lx + 6, ly + 168, lx + 18, ly + 180, "#111", "#111") + T(lx + 32, ly + 178, "poteau 35×35 (25×45 aplatis files 4-5)", 9, "#333", "start"))
# tableau
ty = ly + 225
b.append(T(lx, ty, "Tableau des semelles", 11, "#222", "start", b=True))
cx = [lx, lx + 52, lx + 140, lx + 250, lx + 320]
for c_, h_ in zip(cx, ["Rep.", "N ser (MN)", "B × L (m)", "h (m)", "Type"]): b.append(T(c_, ty + 22, h_, 9, "#222", "start", b=True))
b.append(L(lx, ty + 28, lx + 380, ty + 28, "#333", 0.9))
TYP = {"I": "centrée", "E": "excentrée", "A": "angle"}
rows = [(n, f(N), f"{f(bx)} × {f(by)}", f(h_of(max(bx, by)) if t == "I" else max(0.35, round(((min(bx, by) - 0.35) / 2 + 0.05) * 20 + 0.499) / 20)), TYP[t]) for (n, x, y, t, bx, by, N) in FOOT]
rows += [(n, f(N), f"2,10 × {f(B)}", "0,40", "jumelée") for (n, y, B, N) in JUM] + [("F1", f(FIL[5]), "3,15 × 1,00", "0,40", "filante")]
for i, rw in enumerate(rows):
    if i % 2 == 0: b.append(R(lx - 3, ty + 33 + i * 17, lx + 380, ty + 49 + i * 17, "#f4f6f7", "none", 0))
    for c_, v in zip(cx, rw): b.append(T(c_, ty + 45 + i * 17, v, 9, "#333", "start"))
yy = ty + 45 + len(rows) * 17
b.append(L(lx, yy - 8, lx + 380, yy - 8, "#333", 0.9))
b.append(T(lx, yy + 10, f"Emprise totale ≈ {f(area, 1)} m² sur 123 m² ≈ {round(area / 123 * 100)} %", 9.5, "#222", "start", b=True))
b.append(T(lx, yy + 26, "< 50 % : semelles + longrines pertinentes (sinon radier général)", 8.5, "#555", "start"))
b.append(T(lx, yy + 42, "h ≥ (B − b)/4 + 5 cm (bielles, BAEL 91) · béton de propreté 10 cm", 8.5, "#555", "start"))
b.append('</svg>')
svg_fond = "".join(b)

page("apd4", "APD — Planche 4 (rév. B) : assainissement EU/EV et EP — pré-dimensionnement DTU 60.11 / NF EN 12056", svg_ass,
     "<ul><li><b>Règle du projet :</b> aucune chute EU/EV ni descente EP ne traverse un local commercial en vertical. Les chutes S1–S4 et les descentes EP1 et EP4 s'arrêtent sous le plancher +4,00. Elles sont ensuite dévoyées dans des soffites (coffres) le long des murs séparatifs et de la poutre D, jusqu'au <b>local technique</b>, seul lieu de descente vers le réseau enterré. Pente des dévoiements suspendus ≥ 1 % (DTU 60.11).</li>"
     "<li><b>Mise en œuvre des dévoiements :</b> tuyaux PVC à paroi acoustique, sans aucun raccord démontable au-dessus des locaux. Colliers isophoniques. Coffre en plaque de plâtre hydrofuge garni de laine minérale. Tés de visite seulement en pied de descente, dans le local technique. Le soffite BT-3 passe sous la poutre D : c'est le seul point où le coffre est plus bas, avec une hauteur libre dessous ≥ 3,30 m.</li>"
     "<li><b>EP2 et EP3 (toiture avant) :</b> dévoiement court (≤ 2,85 m) au plafond, le long des murs séparatifs. Elles descendent ensuite encastrées dans les trumeaux de façade des axes 2 et 4 (DE3, DE4), jusqu'aux regards RE en pied de façade.</li>"
     "<li><b>Réseau enterré :</b> uniquement sous le local technique et la cage, sans aucun regard dans les locaux. Un seul branchement EU/EV Ø160 au réseau public. Raccordement, cote du collecteur public et rejet des EP à obtenir auprès de l'ONA.</li>"
     "<li><b>Ventilation :</b> les chutes restent prolongées en ventilation primaire hors toiture (VP), dans leurs gaines d'étage inchangées.</li></ul>")
page("apd5", "<span style=\"color:#c00\">[SUSPENDU — voir STR-00]</span> APD — Planche 5 (rév. B) : plan de fondations — pré-dimensionnement CBA 93 / BAEL 91, à confirmer par étude de sol (DTR BC 2.33.1) et note de calcul", svg_fond,
     "<ul><li><b>Charges :</b> 4 planchers porteurs, q<sub>ser</sub> ≈ 8,5 kN/m² par niveau, +8 % pour le poids des poteaux, porte-à-faux de 1,20 m inclus. S3 (D3) est le plus chargé, ≈ 0,69 MN avec les réservoirs.</li>"
     "<li><b>Semelles excentrées :</b> aucun débord n'est possible sur les mitoyens ni sur le domaine public. Les semelles E et A sont donc excentrées et rattachées par des longrines de redressement 35×60 aux semelles intérieures S1–S4.</li>"
     "<li><b>Files 4 et 5 :</b> distantes de 1,55 m seulement, elles reçoivent des semelles jumelées J1–J4 et une filante F1 à l'arrière.</li>"
     "<li><b>Étude de sol obligatoire avant exécution :</b> contrainte admissible, niveau d'ancrage, recherche de galeries de foggara ou de cavités, agressivité du sol (choix d'un ciment CRS si sulfates), reconnaissance des fondations voisines.</li></ul>")
print("ok", round(area, 1))
