# STR-01 rév. C — planche d'exécution des fondations mixtes (calcul : fondmix.py).
# Repère et miroir identiques aux planches APD / STR (x = 0 à droite = mitoyen Ouest, rue en bas).
import io, contextlib, math
_s = open("/home/user/habdne/adrar/strdwg.py").read()
exec(_s[:_s.index("# =====================================================================================\n# STR-02")])
exec(_s[_s.index("def table(head, rows):"):_s.index("TYPN = ")])
with contextlib.redirect_stdout(io.StringIO()):
    import fondmix as F
K = F.K; O = F.O
def bs(lst): return " + ".join(f"{n}HA{d}" for n, d in lst)

# ------------------------------------------------------------------ données de ferraillage
NERV = {}       # nervures des filantes : filants 3HA16 haut et bas + renforts
for k, v in F.NV.items():
    NERV[k] = dict(v, top=[(3, 16)] + ([F.bars_b(v["At"])] if F.bars_b(v["At"]) else []), bot=[(3, 16)] + ([F.bars_b(v["Aa"])] if F.bars_b(v["Aa"]) else []))
# travée 1-2 de FN et FS = longrines LR1 / LR4 (redressement des poteaux d'angle) : M = Mt + M_LR (borne supérieure)
LRD = {r["n"]: r for r in F.LRES}
def as_n(Mu):
    d = F.HN - F.FS
    return max(K.flexion(Mu / 1000, F.BN, F.HN, d)[0], Mu / 1.40 / 1000 / (0.9 * d * K.sig_s_FP) * 1e4)
for k, lr in (("FN", "LR1"), ("FS", "LR4")):
    A_ = as_n(NERV[k]["Mt"] + LRD[lr]["Mu"]); NERV[k]["A12"] = A_; NERV[k]["top12"] = [(3, 16), F.bars_b(A_)]
LRD["LR1"]["dans"] = "nervure FN (travée 1-2)"; LRD["LR4"]["dans"] = "nervure FS (travée 1-2)"

# ------------------------------------------------------------------ PLAN
S = 54; OX, OY = 130, 120
X, Y, RR = frame(S, OX, OY, 0)
W = int(OX + 10.25 * S + 470); H = int(OY + 12 * S + 150)
o = svg_open(W, H) + [T(OX + 10.25 * S / 2, 36, "FONDATIONS — semelles isolées, filantes périphériques nervurées et longrines de redressement", 13.5, b=True),
                      T(OX + 10.25 * S / 2, 56, "σ̄ sol = 1,5 bar · fond de fouille −1,20 · béton de propreté 10 cm · sous-face des semelles −1,10 · dessus des nervures et longrines −0,20", 9.5, "#555")]
o.append(R(X(0), Y(12) - 26, X(0) + 34, Y(0), "url(#sol)", "#a98b6b", 0.6))
o.append(R(X(10.25) - 34, Y(12) - 26, X(10.25), Y(0), "url(#sol)", "#a98b6b", 0.6))
o.append(R(X(10.25) - 34, Y(12) - 26, X(0) + 34, Y(12), "url(#sol)", "#a98b6b", 0.6))
o.append(T(X(0) + 17, Y(6), "MITOYEN OUEST", 8.5, "#7a5c3e", b=True, rot=90) + T(X(10.25) - 17, Y(6), "MITOYEN EST", 8.5, "#7a5c3e", b=True, rot=-90))
o.append(T(X(5.125), Y(12) - 10, "MITOYEN SUD", 8.5, "#7a5c3e", b=True))
o.append(RR(0, 0, 10.25, 12, "white", "#999", 0.8, ' stroke-dasharray="6 3"'))
# filantes
for k, s_ in F.STRIPS.items():
    x0, x1, y0, y1 = s_["box"]
    o.append(RR(x0, y0, x1, y1, "#e9e3d6", "#333", 1.3))
# nervures des filantes
NB = F.BN
for (x0, y0, x1, y1) in [(0, 0, NB, 12), (0, 0, 8.70, NB), (0, 12 - NB, 10.25, 12), (8.70 - NB / 2, 0, 8.70 + NB / 2, 12), (10.25 - NB, 0, 10.25, 12)]:
    o.append(RR(x0, y0, x1, y1, "#b9a68f", "#5d4a36", 0.9))
# semelles isolées
SN = {(3.0, 3.0): "S1", (5.85, 3.0): "S2", (3.0, 7.74): "S3", (5.85, 7.74): "S4"}
for p, v in F.IS.items():
    B = v["B"]; o.append(RR(p[0] - B / 2, p[1] - B / 2, p[0] + B / 2, p[1] + B / 2, "#dfe9f2", "#1f4e79", 1.4))
# longrines (redressement LR, liaison LL / LD)
def lgr(x0, y0, x1, y1, b, col="#c0392b", op="0.45"):
    if abs(y0 - y1) < 1e-6: o.append(RR(x0, y0 - b / 2, x1, y0 + b / 2, col, "#333", 0.8, f' fill-opacity="{op}"'))
    else: o.append(RR(x0 - b / 2, y0, x0 + b / 2, y1, col, "#333", 0.8, f' fill-opacity="{op}"'))
for r in F.LRES:
    if r["n"] in ("LR1", "LR4"): continue
    (x0, y0), (x1, y1) = r["p"], r["pp"]
    if r["n"] == "LR9": x1 = x0
    x0c = min(max(x0, O), 10.25 - O); y0c = min(max(y0, O), 12 - O)
    lgr(min(x0c, x1), min(y0c, y1), max(x0c, x1), max(y0c, y1), r["b"])
lgr(5.85, 7.74, 8.70, 7.74, 0.40, "#c0392b")                       # LD : reçoit LR9
for (x0, y0, x1, y1) in [(3.0, 3.0, 3.0, 7.74), (5.85, 3.0, 5.85, 7.74), (5.85, 3.0, 8.70, 3.0)]:
    lgr(x0, y0, x1, y1, 0.30, "#7f8c8d", "0.55")                    # LL 30×40 : liaison
# poteaux
for (x, y) in F.N:
    cx = min(max(x, O), 10.25 - O); cy = min(max(y, O), 12 - O)
    w_, h_ = (0.25, 0.45) if (x in (8.70, 10.25) and 3.0 <= y <= 12) else (0.35, 0.35)
    o.append(RR(cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2, "#111", "#111", 1))
# étiquettes
for p, v in F.IS.items():
    o.append(T(X(p[0]) + 0, Y(p[1]) - v["B"] / 2 * S + 13, SN[p], 9, "#1f4e79", b=True, halo=True))
    o.append(T(X(p[0]), Y(p[1]) + v["B"] / 2 * S - 5, f"{f(v['B'])}² h{int(v['h']*100)}", 7.5, "#1f4e79", halo=True))
for k, (xl, yl, rot) in {"FO": (0.95, 5.4, 90), "FN": (4.55, 1.45, None), "FS": (4.5, 10.95, None), "FE": (9.40, 5.9, -90)}.items():
    s_ = F.STRIPS[k]; x0, x1, y0, y1 = s_["box"]
    bw = (x1 - x0) if s_["dirn"] == "y" else (y1 - y0)
    o.append(T(X(xl), Y(yl), f"{k} : b = {f(bw)} · h = {f(F.HSK[k])}", 8.5, "#3b2a1a", b=True, rot=rot, halo=True))
for r in F.LRES:
    if r["n"] in ("LR1", "LR4"): continue
    (x0, y0), (x1, y1) = r["p"], r["pp"]
    if abs(y0 - y1) < 1e-6: px, py, rot = X(4.1 if r["n"] in ("LR2", "LR3") else (x0 + x1) / 2), Y(y0) + 3.5, None
    else: px, py, rot = X(x0) + 3.5, Y((max(y0, y1) + min(y0, y1)) / 2 + (-0.3 if r["n"] in ("LR5", "LR6") else 0)), -90
    o.append(T(px, py, r["n"], 8, "#7b241c", b=True, rot=rot, halo=True))
o.append(T(X(7.2), Y(7.74) + 3.5, "LD", 8, "#7b241c", b=True, halo=True))
o.append(T(X(3.0) + 3.5, Y(5.4), "LL", 7.5, "#444", b=True, rot=-90, halo=True) + T(X(5.85) + 3.5, Y(5.4), "LL", 7.5, "#444", b=True, rot=-90, halo=True) + T(X(7.0), Y(3.0) + 3, "LL", 7.5, "#444", b=True, halo=True))
o.append(T(X(2.0), Y(0.25) + 3, "LR1 = nervure FN", 7, "#7b241c", b=True, halo=True) + T(X(2.0), Y(11.75) + 3, "LR4 = nervure FS", 7, "#7b241c", b=True, halo=True))
# cotes des filantes
def cote_h(xa, xb, yy, t):
    o.append(L(X(xa), yy, X(xb), yy, "#1f4e79", 0.8) + tick(X(xa), yy) + tick(X(xb), yy) + T((X(xa) + X(xb)) / 2, yy - 4, t, 8.5, "#1f4e79"))
def cote_v(ya, yb, xx, t):
    o.append(L(xx, Y(ya), xx, Y(yb), "#1f4e79", 0.8) + tick(xx, Y(ya)) + tick(xx, Y(yb)) + T(xx - 4, (Y(ya) + Y(yb)) / 2 + 3, t, 8.5, "#1f4e79", "end"))
cote_v(0, F.BB, X(4.2), f(F.BB)); cote_v(12 - F.BS, 12, X(4.2), f(F.BS))
cote_h(0, F.BW, Y(9.2), f(F.BW)); cote_h(F.XE, 10.25, Y(9.2), f(10.25 - F.XE)); cote_h(F.XN, F.XE, Y(1.0), f(F.XE - F.XN))
# coupes
def cut(x0, y0, x1, y1, n):
    o.append(L(X(x0), Y(y0), X(x1), Y(y1), "#1f4e79", 1.4, "12 4 2 4"))
    for (xx, yy) in ((x0, y0), (x1, y1)):
        o.append(C(X(xx), Y(yy), 10, "white", "#1f4e79", 1.2) + T(X(xx), Y(yy) + 4, n, 10, "#1f4e79", b=True))
cut(-0.55, 7.74, 10.80, 7.74, "B"); cut(3.0, -0.25, 3.0, 4.35, "A")
axes(o, X, Y, 0, [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)])
# légende
lx_, ly_ = X(0) + 120, OY + 4
o.append(T(lx_, ly_, "LÉGENDE", 10, b=True, a="start"))
leg = [("#e9e3d6", "semelle filante (dalle)"), ("#b9a68f", "nervure 50 × 90"), ("#dfe9f2", "semelle isolée centrée"),
       ("#e6a59c", "longrine de redressement LR / LD"), ("#b7bcbd", "longrine de liaison LL 30 × 40"), ("#111", "poteau / amorce"), ("url(#sol)", "fondations voisines à relever")]
for i, (c_, t_) in enumerate(leg):
    yy = ly_ + 18 + i * 20
    o.append(R(lx_, yy - 9, lx_ + 22, yy + 4, c_, "#333", 0.8) + T(lx_ + 30, yy + 2, t_, 8.5, "#333", "start"))
yy = ly_ + 18 + 7 * 20 + 6
o.append(T(lx_, yy, "Contraintes du sol (ELS, σ max) :", 8.5, "#333", "start", b=True))
for i, k in enumerate(F.STRIPS):
    o.append(T(lx_, yy + 15 + 14 * i, f"{k} : {f(F.SC[k]['smax'] / 1000, 3)} MPa", 8.5, "#333", "start"))
for i, (p, v) in enumerate(F.IS.items()):
    o.append(T(lx_, yy + 15 + 14 * (4 + i), f"{SN[p]} : {f(v['sig'] / 1000, 3)} MPa", 8.5, "#333", "start"))
o.append(T(lx_, yy + 15 + 14 * 8 + 4, "σ̄ sol = 0,150 MPa (1,5 bar)", 8.5, "#922b21", "start", b=True))
o.append('</svg>')
svg_plan = "".join(o)

# ------------------------------------------------------------------ COUPES
s = svg_open(1340, 760) + [T(670, 26, "COUPES B-B (file D, vue vers le Nord) et A-A (file 2)", 13, b=True)]
sc = 100; bx0, bz0 = 70, 90
def BX(x): return bx0 + x * sc
def BZ(z): return bz0 + (0.25 - z) * sc
GR = "#ecf0f1"
def ground(x0, x1, Z_, XF):
    s.append(R(XF(x0), Z_(-1.20), XF(x1), Z_(-1.45), "url(#sol)", "none"))
    s.append(R(XF(x0), Z_(-0.05), XF(x1), Z_(-0.15), "#d6eaf8", "#777", 0.6))
def conc(x0, z0, x1, z1, XF, Z_, fill=GR, sw=1.3): s.append(R(XF(x0), Z_(z0), XF(x1), Z_(z1), fill, "#222", sw))
def prop(x0, x1, XF, Z_): s.append(R(XF(x0), Z_(-1.10), XF(x1), Z_(-1.20), "#d5d8dc", "#777", 0.6))
def amorce(xc, ztop, XF, Z_, w=0.35):
    s.append(R(XF(xc - w / 2), Z_(0.25), XF(xc + w / 2), Z_(ztop), "#d5d8dc", "#222", 1.0))
# --- B-B : y = 7,74, x de 0 à 10,25
ground(-0.2, 10.45, BZ, BX)
s.append(R(BX(-0.2), BZ(-0.15), BX(10.45), BZ(-1.20), "#f5e6c8", "none"))
s.append(R(BX(-0.2), BZ(-0.05), BX(10.45), BZ(-0.15), "#d6eaf8", "#777", 0.6))
# FO
prop(0, F.BW, BX, BZ); conc(0, -0.70, F.BW, -1.10, BX, BZ); conc(0, -0.20, F.BN, -0.70, BX, BZ)
# S3 (3,00) et S4 (5,85) et LR3
v3 = F.IS[(3.0, 7.74)]; v4 = F.IS[(5.85, 7.74)]
prop(3.0 - v3["B"] / 2, 3.0 + v3["B"] / 2, BX, BZ); conc(3.0 - v3["B"] / 2, -1.10 + v3["h"], 3.0 + v3["B"] / 2, -1.10, BX, BZ, "#dfe9f2")
prop(5.85 - v4["B"] / 2, 5.85 + v4["B"] / 2, BX, BZ); conc(5.85 - v4["B"] / 2, -1.10 + v4["h"], 5.85 + v4["B"] / 2, -1.10, BX, BZ, "#dfe9f2")
lr3 = LRD["LR3"]
s.append(R(BX(F.BN), BZ(-1.05), BX(5.85), BZ(-1.10), "#fdfefe", "#999", 0.5))      # polystyrène 5 cm
conc(F.BN, -0.20, 5.85 + 0.20, -1.05, BX, BZ, "#f2d7d5")
# LD et FE
prop(F.XE, 10.25, BX, BZ); conc(F.XE, -0.70, 10.25, -1.10, BX, BZ)
conc(8.70 - F.BN / 2, -0.20, 8.70 + F.BN / 2, -0.70, BX, BZ); conc(10.25 - F.BN, -0.20, 10.25, -0.70, BX, BZ)
s.append(R(BX(5.85 + 0.20), BZ(-1.05), BX(8.45), BZ(-1.10), "#fdfefe", "#999", 0.5))
conc(5.85 + 0.20, -0.20, 8.70 - F.BN / 2, -1.05, BX, BZ, "#f2d7d5")
conc(0, -0.70, F.BW, -1.10, BX, BZ); conc(0, -0.20, F.BN, -0.70, BX, BZ)                  # redessin au-dessus des longrines
conc(3.0 - v3["B"] / 2, -1.10 + v3["h"], 3.0 + v3["B"] / 2, -1.10, BX, BZ, "#dfe9f2")
conc(5.85 - v4["B"] / 2, -1.10 + v4["h"], 5.85 + v4["B"] / 2, -1.10, BX, BZ, "#dfe9f2")
conc(F.XE, -0.70, 10.25, -1.10, BX, BZ); conc(8.70 - F.BN / 2, -0.20, 8.70 + F.BN / 2, -0.70, BX, BZ); conc(10.25 - F.BN, -0.20, 10.25, -0.70, BX, BZ)
for xc in (O, 3.0, 5.85, 8.70, 10.25 - O): amorce(xc, -0.20, BX, BZ, 0.25 if xc > 8 else 0.35)
# armatures schématiques LR3 / LD
s.append(L(BX(0.06), BZ(-0.26), BX(5.95), BZ(-0.26), "#922b21", 2.4) + L(BX(0.06), BZ(-0.26), BX(0.06), BZ(-0.75), "#922b21", 2.4))
s.append(L(BX(0.30), BZ(-0.99), BX(5.95), BZ(-0.99), "#922b21", 1.6))
s.append(T(BX(2.4), BZ(-0.26) - 6, f"LR3 {int(lr3['b']*100)}×{int(lr3['h']*100)} : haut {bs(lr3['sup'])}", 8.5, "#922b21", b=True, halo=True))
s.append(T(BX(2.4), BZ(-0.99) + 14, f"bas {bs(lr3['inf'])} · cadres HA10 e = {lr3['st']}", 8.5, "#922b21", halo=True))
s.append(T(BX(2.4), BZ(-1.10) + 26, "polystyrène 5 cm sous LR (pas d'appui sur le sol)", 8, "#555", halo=True))
s.append(T(BX(7.15), BZ(-0.60), "LD", 9, "#7b241c", b=True, halo=True))
for xx, t_ in ((0.75, "FO"), (3.0, "S3"), (5.85, "S4"), (9.35, "FE")):
    s.append(T(BX(xx), BZ(-1.10) + 44, t_, 9.5, "#1f4e79", b=True))
s += lvl_marks(BZ, BX(10.45) + 22, [(0.0, "±0,00"), (-0.20, "−0,20 dessus nervures / LR"), (-0.70, "−0,70 dessus dalles FO / FE"), (-1.10, "−1,10 sous-face"), (-1.20, "−1,20 fond de fouille")], "start")
for xx, nm in ((O, "1"), (3.0, "2"), (5.85, "3"), (8.70, "4"), (10.25 - O, "5")):
    s.append(L(BX(xx), BZ(0.25), BX(xx), BZ(0.25) - 14, "#777", 0.6, "4 2") + C(BX(xx), BZ(0.25) - 24, 10, "white", "#333") + T(BX(xx), BZ(0.25) - 20, nm, 9.5, b=True))
s.append(T(BX(-0.2), BZ(0.10), "OUEST", 8.5, "#7a5c3e", "start", b=True) + T(BX(10.45), BZ(0.10), "EST", 8.5, "#7a5c3e", "end", b=True))
# --- A-A : x = 3,00, y de 0 (rue) à 4,20
sa = 110; ax0, az0 = 70, 430
def AX(y): return ax0 + y * sa
def AZ(z): return az0 + (0.25 - z) * sa
ground(-0.2, 4.3, AZ, AX)
s.append(R(AX(-0.2), AZ(-0.15), AX(4.3), AZ(-1.20), "#f5e6c8", "none"))
s.append(R(AX(-0.2), AZ(-0.05), AX(4.3), AZ(-0.15), "#d6eaf8", "#777", 0.6))
prop(0, F.BB, AX, AZ); conc(0, -1.10 + F.HSK["FN"], F.BB, -1.10, AX, AZ); conc(0, -0.20, F.BN, -1.10 + F.HSK["FN"], AX, AZ)
v1 = F.IS[(3.0, 3.0)]
prop(3.0 - v1["B"] / 2, 3.0 + v1["B"] / 2, AX, AZ); conc(3.0 - v1["B"] / 2, -1.10 + v1["h"], 3.0 + v1["B"] / 2, -1.10, AX, AZ, "#dfe9f2")
lr5 = LRD["LR5"]
s.append(R(AX(F.BB), AZ(-1.05), AX(3.0 - v1["B"] / 2), AZ(-1.10), "#fdfefe", "#999", 0.5))
conc(F.BN, -0.20, 3.0 + 0.20, -1.05, AX, AZ, "#f2d7d5")
s.append(R(AX(3.0 + 0.20), AZ(-0.20), AX(4.3), AZ(-0.60), "#d5d8dc", "#555", 0.8))
s.append(T(AX(3.9), AZ(-0.40) + 3, "LL", 8, "#444", b=True))
conc(0, -1.10 + F.HSK["FN"], F.BB, -1.10, AX, AZ); conc(0, -0.20, F.BN, -1.10 + F.HSK["FN"], AX, AZ)
conc(3.0 - v1["B"] / 2, -1.10 + v1["h"], 3.0 + v1["B"] / 2, -1.10, AX, AZ, "#dfe9f2")
for yc in (O, 3.0): amorce(yc, -0.20, AX, AZ)
# armatures A-A
s.append(L(AX(0.06), AZ(-0.26), AX(3.10), AZ(-0.26), "#922b21", 2.6) + L(AX(0.06), AZ(-0.26), AX(0.06), AZ(-1.0), "#922b21", 2.6))
s.append(L(AX(0.30), AZ(-0.99), AX(3.10), AZ(-0.99), "#922b21", 1.6))
hs = F.HSK["FN"]
s.append(L(AX(0.06), AZ(-1.04), AX(F.BB - 0.05), AZ(-1.04), "#922b21", 2.2) + L(AX(F.BB - 0.05), AZ(-1.04), AX(F.BB - 0.05), AZ(-1.10 + hs - 0.06), "#922b21", 2.2))
s.append(T(AX(1.55), AZ(-0.26) - 6, f"LR5 {int(lr5['b']*100)}×{int(lr5['h']*100)} : haut {bs(lr5['sup'])}", 8.5, "#922b21", b=True, halo=True))
s.append(T(AX(1.55), AZ(-0.99) - 6, f"bas {bs(lr5['inf'])} · cadres HA10 e = {lr5['st']}", 8.5, "#922b21", halo=True))
bfn = F.bars_e(F.SL["FN"]["As"])
s.append(T(AX(1.0), AZ(-1.10) + 18, f"FN : nappe inf. HA{bfn[0]} e = {f(bfn[1], 1).replace(',0', '')} (⊥ rue)", 8.5, "#922b21", b=True, halo=True))
s.append(T(AX(3.0), AZ(-1.10) + 18, "S1", 9.5, "#1f4e79", b=True))
s += lvl_marks(AZ, AX(4.3) + 22, [(-0.20, "−0,20"), (-1.10 + hs, f"{f(-1.10 + hs)} dessus dalle FN"), (-1.10 + v1['h'], f"{f(-1.10 + v1['h'])} dessus S1"), (-1.10, "−1,10"), (-1.20, "−1,20")], "start")
s.append(T(AX(-0.2), AZ(0.10), "RUE (Nord)", 8.5, "#7a5c3e", "start", b=True))
for yy, nm in ((O, "B"), (3.0, "C")):
    s.append(C(AX(yy), AZ(0.25) - 24, 10, "white", "#333") + T(AX(yy), AZ(0.25) - 20, nm, 9.5, b=True))
s.append(T(AX(2.0), AZ(-1.45) + 30, "COUPE A-A — semelle filante excentrée FN, longrine de redressement LR5, semelle isolée S1", 9.5, "#222", b=True))
# --- détail : semelle isolée type (S4) et nervure
dx0, dz0, ds = 820, 470, 90
B4, h4 = v4["B"], v4["h"]
s.append(R(dx0, dz0, dx0 + B4 * ds, dz0 + h4 * ds, "#dfe9f2", "#222", 1.3))
s.append(R(dx0 + (B4 / 2 - 0.175) * ds, dz0 - 0.9 * ds, dx0 + (B4 / 2 + 0.175) * ds, dz0, "#d5d8dc", "#222", 1))
s.append(L(dx0 + 5, dz0 + h4 * ds - 6, dx0 + B4 * ds - 5, dz0 + h4 * ds - 6, "#922b21", 2.4))
for xx in (dx0 + 5, dx0 + B4 * ds - 5): s.append(L(xx, dz0 + h4 * ds - 6, xx, dz0 + 10, "#922b21", 2.4))
bb4 = F.bars_n(v4["As"], B4)
s.append(T(dx0 + B4 * ds / 2, dz0 + h4 * ds + 18, f"S4 : {f(B4)} × {f(B4)} × h {f(h4)} — {bb4[0]}HA{bb4[1]} dans chaque sens, crochets", 8.5, "#922b21", b=True))
s.append(T(dx0 + B4 * ds / 2, dz0 - 0.9 * ds - 8, "amorce 35×35, attentes 4HA14 + retour 0,25", 8, "#555"))
# section de nervure type
nx0, nz0, ns = 1150, 400, 150
s.append(R(nx0, nz0, nx0 + 0.5 * ns, nz0 + 0.9 * ns, GR, "#222", 1.3))
s.append(R(nx0 + 0.5 * ns, nz0 + 0.5 * ns, nx0 + 1.05 * ns, nz0 + 0.9 * ns, GR, "#222", 1.0))
s.append(R(nx0 + 0.05 * ns, nz0 + 0.05 * ns, nx0 + 0.45 * ns, nz0 + 0.85 * ns, "none", "#555", 1.2, ' rx="3"'))
for zz in (0.09, 0.81):
    for i in range(3): s.append(C(nx0 + (0.09 + i * 0.16) * ns, nz0 + zz * ns, 4, "#922b21", "#511", 0.6))
for zz in (0.35, 0.58):
    s.append(C(nx0 + 0.08 * ns, nz0 + zz * ns, 3, "#c0392b", "#511", 0.5) + C(nx0 + 0.42 * ns, nz0 + zz * ns, 3, "#c0392b", "#511", 0.5))
s.append(T(nx0 + 0.5 * ns, nz0 - 24, "Nervure de filante 50 × 90 (type)", 9.5, "#222", b=True))
s.append(T(nx0 + 0.5 * ns, nz0 - 10, "filants 3HA16 haut / 3HA16 bas + renforts", 8.5, "#922b21"))
s.append(T(nx0 + 0.5 * ns, nz0 + 0.9 * ns + 16, "peau 2HA12 / face · cadre + étrier HA10", 8.5, "#922b21"))
s.append(T(nx0 + 0.5 * ns, nz0 + 0.9 * ns + 30, "dalle de filante à droite (h 0,40 / 0,50)", 8, "#555"))
s.append(T(1000, 650, "Charge du sol ascendante : en TRAVÉE la nervure est tendue en HAUT, sur APPUI (poteau) en BAS.", 9, "#922b21", b=True))
s.append(T(1000, 666, "Longrines de redressement : tendues en HAUT sur toute leur longueur (M = N·e au droit du poteau excentré).", 9, "#922b21", b=True))
s.append(T(1000, 684, "Ancrage des aciers hauts des LR dans la nervure de rive par retour vertical jusqu'à la nappe inférieure.", 8.5, "#333"))
s.append(T(1000, 698, "Recouvrements 50Φ hors zones de moment maximal ; cadres resserrés à 10 cm sur 0,80 m aux appuis.", 8.5, "#333"))
s.append('</svg>')
svg_sec = "".join(s)

# ------------------------------------------------------------------ tableaux
rows = []
for k, s_ in F.STRIPS.items():
    c = F.SC[k]; sl = F.SL[k]; x0, x1, y0, y1 = s_["box"]
    bw = (x1 - x0) if s_["dirn"] == "y" else (y1 - y0); lg = (y1 - y0) if s_["dirn"] == "y" else (x1 - x0)
    be = F.bars_e(sl["As"])
    rows.append([k, s_["nom"], f"{f(bw)} × {f(lg)}", f(F.HSK[k]), f(c["Rt"], 0), f(c["smax"] / 1000, 3), f(c["smin"] / 1000, 3), f(sl["Mu"], 1), f(sl["As"]),
                 f"HA{be[0]} e = {f(be[1], 1).replace(',0', '')} (⊥ nervure)", "HA12 e = 20 (∥ nervure)"])
TAB_F = table(["Rep.", "Semelle filante", "b × L (m)", "h dalle", "ΣR ser (kN)", "σ max (MPa)", "σ min", "Mu dalle (kN·m/m)", "As (cm²/m)", "Nappe inférieure", "Répartition"], rows)
rows = []
for k, v in NERV.items():
    top = bs(v["top"]); bot = bs(v["bot"])
    if "top12" in v: top += f" ; travée 1-2 (= {'LR1' if k == 'FN' else 'LR4'}) : {bs(v['top12'])}"
    rows.append([k, " / ".join(f(b - a) for a, b in zip(v["sup"], v["sup"][1:])), f(v["q"], 0), f(v["Mt"], 0), f(v["Ma"], 0), f(v["Vu"], 0), f(v["tau"]), f(v["At"], 1), top, f(v["Aa"], 1), bot, f"cadre + étrier HA10 e = {v['st']}"])
TAB_N = table(["Nervure", "Portées (m)", "q sol ELU (kN/m)", "Mt (kN·m)", "Ma (kN·m)", "Vu (kN)", "τu (MPa)", "At (cm²)", "HAUT (travées)", "Aa (cm²)", "BAS (appuis)", "Transversal"], rows)
rows = []
for p, v in F.IS.items():
    bn = F.bars_n(v["As"], v["B"])
    rows.append([SN[p], f"{f(p[0])} ; {f(p[1])}", f(F.Ns(p), 3), f(v["Ns"], 3), f"{f(v['B'])} × {f(v['B'])}", f(v["h"]), f(v["sig"] / 1000, 3), f(v["As"]), f"{bn[0]}HA{bn[1]} dans chaque sens", f(v["Gmin"] * 1000, 0)])
TAB_I = table(["Rep.", "Poteau (x ; y)", "N ser poteau (MN)", "N de calcul (MN)", "B × B (m)", "h (m)", "σ sol (MPa)", "As (cm²)", "Armatures (bielles, crochets)", "G − allègement LR (kN) ≥ 0"], rows)
rows = []
for r in F.LRES:
    rows.append([r["n"], f"{f(r['p'][0])} ; {f(r['p'][1])} → {f(r['pp'][0])} ; {f(r['pp'][1])}" + (" (via LD)" if r["n"] == "LR9" else ""), f(r["l"]), f(r["e"]),
                 f(r["Mser"], 0), f(r["Mu"], 0), f(r["Vu"], 0), f"{int(r['b']*100)} × {int(r['h']*100)}" if "dans" not in r else r["dans"], f(r["As"], 1),
                 bs(r["sup"]) if "dans" not in r else "voir nervure", bs(r["inf"]) if "dans" not in r else "—", f"HA10 e = {r['st']}" if "dans" not in r else "—"])
TAB_L = table(["Longrine", "De → vers", "l (m)", "e (m)", "M ser = N·e (kN·m)", "Mu (kN·m)", "Vu (kN)", "b × h (cm)", "As (cm²)", "Haut", "Bas", "Cadres"], rows)
TAB_L2 = table(["Longrine", "Rôle", "b × h (cm)", "Haut", "Bas", "Cadres"],
               [["LD", "file D, de S4 à FE ; reçoit LR9", "40 × 85", "4HA16", "3HA14", "HA10 e = 20"],
                ["LL", "liaison S1-S3, S2-S4, S2-FE", "30 × 40", "3HA12", "3HA12", "HA8 e = 20"]])
HYPC = ("<p><b>Hypothèses :</b> σ̄ sol = 1,5 bar (0,15 MPa) donnée par le maître d'ouvrage, à confirmer par le rapport géotechnique ; fond de fouille −1,20 ; "
        f"murs mitoyens simples (brique creuse 15 cm + enduit plâtre ≈ {f(F.S.W_SIMPLE)} kN/m²) ; console de 1,20 conservée. "
        f"Descente de charges STR-00 relancée avec ces hypothèses : ΣN<sub>ser</sub> = {f(sum(F.Ns(p) for p in F.N))} MN. "
        "Semelles filantes : méthode de la semelle rigide (répartition linéaire), poids propre, remblai et dallage inclus ; nervures calculées en poutres continues renversées (méthode des déplacements). "
        "Semelles excentrées : réaction R = N·l/(l − e), moment de redressement N·e repris par les longrines LR (ELU et ELS, fissuration préjudiciable, σ̄<sub>s</sub> = 201,6 MPa) ; "
        "semelles isolées partenaires calculées avec 50 % de l'allègement, et non-soulèvement vérifié sous G seul avec 100 % de l'allègement. "
        f"Béton ≈ {f(F.VOL_ISO + F.VOL_STR + F.VOL_LR, 0)} m³ (isolées {f(F.VOL_ISO, 1)}, filantes {f(F.VOL_STR, 1)}, LR {f(F.VOL_LR, 1)}), hors LD, LL et propreté.</p>")
NOTESC = ("<ul>"
          "<li><b>Pourquoi des filantes sur le pourtour :</b> l'étude semiso.py montre qu'aucune disposition de semelles toutes isolées ne respecte σ̄ = 1,5 bar sans chevauchement (16 poteaux sur 23 sont sur les limites). Les semelles isolées sont conservées partout où elles sont possibles, sous les poteaux intérieurs.</li>"
          "<li><b>Mitoyens :</b> relevé contradictoire des fondations voisines avant terrassement ; fouilles le long des limites par passes alternées de 2 à 3 m ; blindage si les fondations voisines sont au-dessus de −1,20.</li>"
          "<li><b>Longrines LR :</b> elles ne doivent pas porter sur le sol (polystyrène 5 cm dessous) ; coulées avec la semelle excentrée et la semelle partenaire ; aciers hauts continus, sans recouvrement entre les deux semelles.</li>"
          "<li><b>Réseaux EU :</b> traversées des nervures et longrines par fourreaux PVC Ø200, à mi-hauteur, dans le tiers central des portées, à plus de 1,00 m des poteaux.</li>"
          "<li><b>Matériaux :</b> béton dosé à 350 kg/m³ (fc28 = 25 MPa), ciment CRS si sulfates ; enrobage 5 cm ; enduit bitumineux sur les faces enterrées ; film polyane sous la propreté.</li>"
          "</ul>")
SIGNC = ("<p style='color:#922b21'><b>Planche de pré-dimensionnement.</b> À reprendre selon le rapport géotechnique (DTR B.C 2.33.1 / 2.33.2 : σ̄ sol, tassements, eau, sulfates), "
         "à faire vérifier et signer par un ingénieur structure agréé, et à faire viser par le CTC avant exécution.</p>")
page("str1c", "STR-01 rév. C — Fondations mixtes <span style='color:#7d6608'>(variante remplacée par la rév. D : semelles toutes isolées, débords autorisés sous la rue et chez le voisin Sud)</span>",
     svg_plan + svg_sec,
     f"<p>{CART}</p>{HYPC}<h2>Semelles filantes</h2>{TAB_F}<h2>Nervures des semelles filantes (50 × 90)</h2>{TAB_N}"
     f"<h2>Semelles isolées</h2>{TAB_I}<h2>Longrines de redressement</h2>{TAB_L}<br>{TAB_L2}{NOTESC}{SIGNC}")
