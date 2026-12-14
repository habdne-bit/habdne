# STR-01 rév. B — planche d'exécution du radier général nervuré (calcul : radier.py).
# Repère et miroir identiques aux planches APD / STR (Est à gauche, rue en bas).
import io, contextlib, math
_s = open("/home/user/habdne/adrar/strdwg.py").read()
exec(_s[:_s.index("# =====================================================================================\n# STR-02")])
exec(_s[_s.index("def table(head, rows):"):_s.index("TYPN = ")])
exec(_s[_s.index("def section("):_s.index("o = svg_open(1340, 700)")])
with contextlib.redirect_stdout(io.StringIO()):
    import radier as RD
V = RD.V

# ------------------------------------------------------------------ vérifications complémentaires
NU_MAX = max(1.35 * v[0] + 1.5 * v[1] for v in V.N.values()) / 1000           # MN
UC = 2 * (0.35 + 0.35 + 2 * RD.HN); QLIM = 0.045 * UC * RD.HN * 25 / 1.5         # poinçonnement BAEL A.5.2,42
# rigidité : L ≤ (π/2)·Le, Le = (4 E I / (K b))^(1/4) — section en T (nervure 50 × 120 + table b = 4,50 m)
Ei, Ks, bt = 32164e3, 40e3, 4.50                     # kPa, kN/m³ (hypothèse), m
A1, A2 = bt * RD.HR, RD.BN * (RD.HN - RD.HR)
zg = (A1 * RD.HR / 2 + A2 * (RD.HR + (RD.HN - RD.HR) / 2)) / (A1 + A2)
I_T = bt * RD.HR ** 3 / 12 + A1 * (zg - RD.HR / 2) ** 2 + RD.BN * (RD.HN - RD.HR) ** 3 / 12 + A2 * (RD.HR + (RD.HN - RD.HR) / 2 - zg) ** 2
LE = (4 * Ei * I_T / (Ks * bt)) ** 0.25; LMAX = 4.74
TAU_LIM = min(0.15 * 25 / 1.5, 4.0)

# ------------------------------------------------------------------ PLAN
S = 54; OX, OY = 130, 120
X, Y, RR = frame(S, OX, OY, 0)
W = int(OX + 10.25 * S + 470); H = int(OY + 12 * S + 150)
o = svg_open(W, H) + [T(OX + 10.25 * S / 2, 36, "RADIER GÉNÉRAL NERVURÉ — plan de coffrage et de ferraillage", 14, b=True),
                      T(OX + 10.25 * S / 2, 56, "dalle 40 cm · nervures 50 × 120 (au-dessus de la dalle) · sous-face −1,35 · dessus nervures −0,15 · béton de propreté 10 cm (fond de fouille −1,45)", 9.5, "#555")]
# mitoyens (hachures) et rue
o.append(R(X(0), Y(12) - 26, X(0) + 34, Y(0), "url(#sol)", "#a98b6b", 0.6))
o.append(R(X(10.25) - 34, Y(12) - 26, X(10.25), Y(0), "url(#sol)", "#a98b6b", 0.6))
o.append(R(X(10.25) - 34, Y(12) - 26, X(0) + 34, Y(12), "url(#sol)", "#a98b6b", 0.6))
o.append(T(X(0) + 17, Y(6), "MITOYEN OUEST", 8.5, "#7a5c3e", b=True, rot=90) + T(X(10.25) - 17, Y(6), "MITOYEN EST", 8.5, "#7a5c3e", b=True, rot=-90))
o.append(T(X(5.125), Y(12) - 10, "MITOYEN SUD", 8.5, "#7a5c3e", b=True))
# dalle
o.append(RR(0, 0, 10.25, 12, "#eef3f7", "#111", 2.2))
# nervures
def band(nm):
    d, pos, sup = RD.NERV[nm]; w = RD.BN
    if d == "x":
        yc = min(max(pos, w / 2), 12 - w / 2); return (sup[0], yc - w / 2, sup[-1], yc + w / 2)
    xc = min(max(pos, w / 2), 10.25 - w / 2); return (xc - w / 2, sup[0], xc + w / 2, sup[-1])
for nm in RD.NERV:
    x0, y0, x1, y1 = band(nm)
    o.append(RR(x0, y0, x1, y1, "#c8b8a6", "#5d4a36", 0.9, ' fill-opacity="0.85"'))
# poteaux (amorces 35 × 35, 25 × 45 sur files 4 / 5 entre C et E)
for (x, y) in V.N:
    cx = min(max(x, 0.175), 10.075); cy = min(max(y, 0.175), 11.825)
    w_, h_ = (0.25, 0.45) if (x in (8.70, 10.25) and 3.0 <= y <= 12) else (0.35, 0.35)
    o.append(RR(cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2, "#111", "#111", 1))
# étiquettes des nervures
def rlab(nm):
    r = RD.RES[nm]
    sup = "4HA16" + (f"+{r['rt'][0]}HA{r['rt'][1]}" if r["rt"] else "")
    inf = "4HA16" + (f"+{r['ra'][0]}HA{r['ra'][1]}" if r["ra"] else "")
    return sup, inf
LBX = {"NB": 4.30, "NC": 4.30, "NC′": 9.48, "ND": 4.30, "NE": 4.30}
for nm, xl in LBX.items():
    x0, y0, x1, y1 = band(nm); yc = (y0 + y1) / 2
    o.append(T(X(xl), Y(yc) + 3.5, nm, 8.5, "#3b2a1a", b=True, halo=True))
LBY = {"N1": 1.55, "N2": 1.55, "N3": 1.55, "N4′": 9.90, "N4": 1.55, "N5": 1.55}
for nm, yl in LBY.items():
    x0, y0, x1, y1 = band(nm); xc = (x0 + x1) / 2
    o.append(T(X(xc) + 3.5, Y(yl), nm, 8.5, "#3b2a1a", b=True, rot=-90, halo=True))
# repères de ferraillage des nervures renforcées (haut = travées / bas = appuis)
o.append(T(X(3.0) - 14, Y(5.4), "N2 : haut 4HA16+2HA16 · bas 4HA16+4HA20", 7.5, "#922b21", b=True, rot=-90, halo=True))
o.append(T(X(5.85) - 14, Y(5.4), "N3 : haut 4HA16+1HA16 · bas 4HA16+4HA20", 7.5, "#922b21", b=True, rot=-90, halo=True))
o.append(T(X(7.60) - 12, Y(9.85), "N4′ : haut 4HA16+2HA16", 7.5, "#922b21", b=True, rot=-90, halo=True))
o.append(T(X(0) - 14, Y(9.9), "N1 : bas 4HA16+1HA16", 7.5, "#922b21", b=True, rot=-90, halo=True))
o.append(T(X(8.70) - 12, Y(5.9), "N4 : bas +1HA16", 7.5, "#922b21", b=True, rot=-90, halo=True))
# panneau type et nappes de la dalle
o.append(RR(0.25, 3.25, 2.75, 7.49, "none", "#1f4e79", 1.2, ' stroke-dasharray="6 3"'))
o.append(T(X(1.5), Y(5.55), "panneau de calcul", 8, "#1f4e79", halo=True) + T(X(1.5), Y(5.25), "3,00 × 4,74", 8, "#1f4e79", b=True, halo=True))
ax, ay = X(1.5), Y(4.35)
o.append(L(ax + 34, ay, ax - 34, ay, "#922b21", 2.2) + L(ax, ay + 30, ax, ay - 30, "#c0392b", 1.6, "6 3"))
o.append(T(ax, ay - 34, "nappe SUP.", 7.5, "#922b21", b=True, halo=True))
o.append(T(ax, ay + 12, "HA14 e=20 ∥ x", 7.5, "#922b21", b=True, halo=True) + T(ax, ay + 40, "HA12 e=20 ∥ y", 7.5, "#c0392b", halo=True))
# coupes
def cut(x0, y0, x1, y1, n):
    o.append(L(X(x0), Y(y0), X(x1), Y(y1), "#1f4e79", 1.4, "12 4 2 4"))
    for (xx, yy) in ((x0, y0), (x1, y1)):
        o.append(C(X(xx), Y(yy), 10, "white", "#1f4e79", 1.2) + T(X(xx), Y(yy) + 4, n, 10, "#1f4e79", b=True))
cut(-0.55, 1.5, 10.80, 1.5, "A")
cut(4.45, -0.25, 4.45, 12.50, "B")
# fourreaux EU
for (x, y) in ((1.6, 7.74), (8.70, 9.85), (1.4, 12.0)):
    o.append(C(X(x), Y(min(y, 11.75)), 5, "#f7dc6f", "#7d6608", 1.2))
o.append(C(X(9.0), Y(1.15), 5, "#f7dc6f", "#7d6608", 1.2) + T(X(9.0) + 10, Y(1.15) + 4, "fourreau PVC Ø200 (traversée EU)", 7.5, "#7d6608", "start", halo=True))
axes(o, X, Y, 0, [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)])
# légende
lx_, ly_ = X(0) + 120, OY + 4
o.append(T(lx_, ly_, "LÉGENDE", 10, b=True, a="start"))
leg = [("#eef3f7", "dalle de radier e = 40 cm"), ("#c8b8a6", "nervure 50 × 120 (dessus −0,15)"), ("#111", "amorce de poteau"), ("url(#sol)", "fondations voisines à relever")]
for i, (c_, t_) in enumerate(leg):
    yy = ly_ + 18 + i * 20
    o.append(R(lx_, yy - 9, lx_ + 22, yy + 4, c_, "#333", 0.8) + T(lx_ + 30, yy + 2, t_, 8.5, "#333", "start"))
yy = ly_ + 18 + 4 * 20
o.append(L(lx_, yy - 3, lx_ + 22, yy - 3, "#922b21", 2.2) + T(lx_ + 30, yy + 1, "nappe supérieure (travées)", 8.5, "#333", "start"))
yy += 20
o.append(T(lx_, yy + 1, "Nappe inférieure de la dalle :", 8.5, "#333", "start", b=True))
o.append(T(lx_, yy + 15, "HA12 e = 20 dans les 2 sens, filante", 8.5, "#333", "start"))
yy += 40
o.append(T(lx_, yy, "Filants de toutes les nervures :", 8.5, "#333", "start", b=True))
for i, t_ in enumerate(["4HA16 haut + 4HA16 bas", "peau : 4HA12 par face", "cadre + étrier HA10 (voir tableau)", "renforts : voir tableau des nervures"]):
    o.append(T(lx_, yy + 15 + 14 * i, t_, 8.5, "#333", "start"))
yy += 90
o.append(T(lx_, yy, "Pressions sous radier (ELS) :", 8.5, "#333", "start", b=True))
for i, t_ in enumerate([f"σ moy = {f(RD.SIG_MOY, 3)} MPa", f"σ max = {f(RD.SIG_MAX, 3)} MPa (≤ σ̄ = 0,15 hyp.)", f"σ min = {f(RD.SIG_MIN, 3)} MPa (> 0)",
                        f"résultante ({f(RD.XR)} ; {f(RD.YR)}) m", f"centre du radier (5,13 ; 6,00) m"]):
    o.append(T(lx_, yy + 15 + 14 * i, t_, 8.5, "#333", "start"))
o.append('</svg>')
svg_plan = "".join(o)

# ------------------------------------------------------------------ COUPES
s = svg_open(1340, 640) + [T(670, 28, "COUPE TYPE DU RADIER et SECTIONS DES NERVURES", 13, b=True)]
sc = 95; cx0, cz0 = 60, 130
def ZZ(z): return cz0 + (0.10 - z) * sc
def XX(x): return cx0 + x * sc
# terrain, fouille, propreté
s.append(R(XX(-0.3), ZZ(-1.45), XX(5.2), ZZ(-1.75), "url(#sol)", "none"))
s.append(R(XX(-0.3), ZZ(-1.35), XX(5.2), ZZ(-1.45), "#d5d8dc", "#777", 0.8))
# dalle
s.append(R(XX(-0.3), ZZ(-0.95), XX(5.2), ZZ(-1.35), "#ecf0f1", "#222", 1.3))
# nervures (2 nervures dans la coupe, entre-axes 3,00 représenté)
for xn in (0.0, 3.0):
    s.append(R(XX(xn), ZZ(-0.15), XX(xn + 0.50), ZZ(-0.95), "#ecf0f1", "#222", 1.3))
# remblai + dallage
for (a_, b_) in ((-0.3, 0.0), (0.5, 3.0), (3.5, 5.2)):
    s.append(R(XX(a_), ZZ(-0.15), XX(b_), ZZ(-0.95), "#f5e6c8", "#a98b6b", 0.6))
    s.append(T((XX(a_) + XX(b_)) / 2, ZZ(-0.55), "remblai compacté" if b_ - a_ > 1 else "", 8.5, "#7a5c3e"))
s.append(R(XX(-0.3), ZZ(-0.05), XX(5.2), ZZ(-0.15), "#d6eaf8", "#555", 0.8))
s.append(T(XX(1.75), ZZ(-0.10) + 3.5, "dallage 10 cm, treillis soudé ST25C, sur film polyane", 8, "#1f4e79"))
s.append(R(XX(-0.3), ZZ(0.0), XX(5.2), ZZ(-0.05), "#fdebd0", "#aaa", 0.5))
# armatures de la dalle
cc = 0.05
s.append(L(XX(-0.3), ZZ(-0.95 - cc), XX(5.2), ZZ(-0.95 - cc), "#922b21", 2.2))
s.append(L(XX(-0.3), ZZ(-1.35 + cc), XX(5.2), ZZ(-1.35 + cc), "#922b21", 1.8))
for i in range(28):
    xx = -0.25 + i * 0.20
    s.append(C(XX(xx), ZZ(-0.95 - cc - 0.025), 2.2, "#c0392b", "#511", 0.6) + C(XX(xx), ZZ(-1.35 + cc + 0.025), 2.2, "#c0392b", "#511", 0.6))
s.append(T(XX(4.35), ZZ(-0.95) - 8, "dalle, nappe sup. : HA14 e=20 ∥ x + HA12 e=20 ∥ y", 8, "#922b21", b=True, halo=True))
s.append(T(XX(4.35), ZZ(-1.45) + 16, "dalle, nappe inf. : HA12 e=20 (2 sens)", 8, "#922b21", b=True, halo=True))
# armatures de nervure (schéma)
for xn in (0.0, 3.0):
    s.append(R(XX(xn + 0.05), ZZ(-0.20), XX(xn + 0.45), ZZ(-1.30), "none", "#555", 1.1, ' rx="3"'))
    for zz in (-0.23, -1.27):
        for k_ in range(4): s.append(C(XX(xn + 0.08 + k_ * 0.113), ZZ(zz), 3, "#922b21", "#511", 0.6))
    for zz in (-0.45, -0.70, -0.95):
        s.append(C(XX(xn + 0.075), ZZ(zz), 2.4, "#c0392b", "#511", 0.5) + C(XX(xn + 0.425), ZZ(zz), 2.4, "#c0392b", "#511", 0.5))
# amorce de poteau sur nervure de gauche
s.append(R(XX(0.075), ZZ(0.55), XX(0.425), ZZ(-0.15), "#d5d8dc", "#222", 1.1))
s.append(L(XX(0.11), ZZ(0.55), XX(0.11), ZZ(-1.25), "#922b21", 1.8) + L(XX(0.11), ZZ(-1.25), XX(0.36), ZZ(-1.25), "#922b21", 1.8))
s.append(L(XX(0.39), ZZ(0.55), XX(0.39), ZZ(-1.25), "#922b21", 1.8))
s.append(T(XX(0.55), ZZ(0.42), "attentes poteau (4HA14) ancrées jusqu'à la nappe inf., retour 0,25", 8, "#922b21", "start"))
# cotes et niveaux
s += lvl_marks(ZZ, XX(5.2) + 30, [(0.0, "±0,00 sol fini RDC"), (-0.15, "−0,15 dessus nervures"), (-0.95, "−0,95 dessus dalle"),
                                   (-1.35, "−1,35 sous-face")], "start")
s.append(T(XX(5.2) + 44, ZZ(-1.45) + 14, "−1,45 fond de fouille (propreté 10 cm)", 9, "#1f4e79", "start"))
s.append(T(XX(0.25), ZZ(-1.35) + 30, "50", 9, "#1f4e79") + T(XX(1.75), ZZ(-1.35) + 30, "entre-axes variable (1,10 à 4,74)", 9, "#1f4e79", halo=True))
s.append(T(XX(-0.3) + 4, ZZ(-1.15) + 3, "40", 9, "#1f4e79", "start"))
s.append(T(XX(2.5), ZZ(-1.75) + 18, "COUPE TYPE (A-A / B-B) — éch. indicative", 10, "#222", b=True))
# sections de nervures (échelle 220)
def rib_sec(x0, y0, title, top, bot, ext, sc_=200):
    w, hh = 0.50 * sc_, 1.20 * sc_
    s.append(R(x0, y0, x0 + w, y0 + hh, "#ecf0f1", "#222", 1.4))
    s.append(R(x0 - 40, y0 + hh - 0.40 * sc_, x0, y0 + hh, "#ecf0f1", "#222", 1.0) + R(x0 + w, y0 + hh - 0.40 * sc_, x0 + w + 40, y0 + hh, "#ecf0f1", "#222", 1.0))
    s.append(R(x0 + w - 1, y0 + hh - 0.40 * sc_ + 1, x0 + w + 1, y0 + hh - 1, "#ecf0f1", "none") + R(x0 - 1, y0 + hh - 0.40 * sc_ + 1, x0 + 1, y0 + hh - 1, "#ecf0f1", "none"))
    c = 0.05 * sc_
    s.append(R(x0 + c, y0 + c, x0 + w - c, y0 + hh - c, "none", "#555", 1.3, ' rx="3"'))
    s.append(L(x0 + w / 2, y0 + c, x0 + w / 2, y0 + hh - c, "#555", 1.1))
    def row(bars, yy):
        n = sum(b[0] for b in bars); ds = [d for (k, d) in bars for _ in range(k)]
        ds = sorted(ds, reverse=True); ds = ds[0::2] + ds[1::2][::-1]
        for i, d in enumerate(ds):
            xx = x0 + c + 5 + i * (w - 2 * c - 10) / max(n - 1, 1)
            s.append(C(xx, yy, d / 20 * 0.01 * sc_ * 1.0 + 1.5, "#922b21" if d == 16 else "#6e2c00", "#511", 0.7))
    row(top, y0 + c + 6); row(bot, y0 + hh - c - 6)
    for zz in (0.33, 0.55, 0.77, 0.99):
        s.append(C(x0 + c + 4, y0 + zz * sc_, 3, "#c0392b", "#511", 0.6) + C(x0 + w - c - 4, y0 + zz * sc_, 3, "#c0392b", "#511", 0.6))
    s.append(T(x0 + w / 2, y0 - 30, title, 9.5, "#222", b=True))
    s.append(T(x0 + w / 2, y0 - 12, "haut : " + " + ".join(f"{k}HA{d}" for k, d in top), 8.5, "#922b21", b=True))
    s.append(T(x0 + w / 2, y0 + hh + 16, "bas : " + " + ".join(f"{k}HA{d}" for k, d in bot), 8.5, "#922b21", b=True))
    s.append(T(x0 + w / 2, y0 + hh + 31, "50 × 120 (dalle 40) · peau 4HA12/face", 8.5, "#1f4e79"))
    s.append(T(x0 + w / 2, y0 + hh + 45, ext, 8, "#555"))
rib_sec(780, 130, "Nervure courante", [(4, 16)], [(4, 16)], "cadre + étrier HA10, e = 25")
rib_sec(990, 130, "N2 — appui (axes C, D)", [(4, 16)], [(4, 16), (4, 20)], "cadre + étrier HA10, e = 20")
rib_sec(1200, 130, "N2 — travée C-D", [(4, 16), (2, 16)], [(4, 16)], "cadre + étrier HA10, e = 20", )
s.append(T(1040, 440, "Radier soumis à la réaction du sol (charge ascendante) :", 9, "#333", b=True))
s.append(T(1040, 456, "en TRAVÉE la fibre tendue est en HAUT · sur APPUI (poteaux) elle est en BAS.", 9, "#922b21", b=True))
s.append(T(1040, 476, "Renforts d'appui : 0,25 l de part et d'autre du nu (l = plus grande portée adjacente).", 8.5, "#333"))
s.append(T(1040, 490, "Renforts de travée : arrêtés à 0,10 l du nu des appuis.", 8.5, "#333"))
s.append(T(1040, 504, "Recouvrements 50Φ hors zones de moment maximal ; crochets à 180° aux abouts.", 8.5, "#333"))
s.append(T(1040, 518, "Cadres resserrés à 10 cm sur 1,20 m de part et d'autre de chaque poteau.", 8.5, "#333"))
s.append('</svg>')
svg_sec = "".join(s)

# ------------------------------------------------------------------ tableaux
def bars(r, key):
    rr = r[key]; return "4HA16" + (f" + {rr[0]}HA{rr[1]}" if rr else "")
nrows = []
for nm, r in RD.RES.items():
    nrows.append([nm, ("// x, y = " if r["dir"] == "x" else "// y, x = ") + f(r["pos"]), " / ".join(f(l) for l in r["L"]),
                  f(r["Mt"], 0), f(r["Ma"], 0) if r["Ma"] > 1 else "—", f(r["Vu"], 0), f(r["tau"]), f(r["At"], 1), bars(r, "rt"), f(r["Aa"], 1), bars(r, "ra"),
                  f"cadre + étrier HA10 e = {r['st']}"])
TAB_N = table(["Nervure", "Position (m)", "Portées (m)", "Mt ELU (kN·m)", "Ma ELU (kN·m)", "Vu (kN)", "τu (MPa)", "At (cm²)", "HAUT (travées)", "Aa (cm²)", "BAS (appuis)", "Transversal"], nrows)
P_ = RD.PAN; Dd = RD.DALLE
TAB_D = table(["Panneau (lx × ly)", "α", "Mtx (kN·m/m)", "Mty", "Ma", "Atx (cm²/m)", "Choix ∥ x", "Aty", "Choix ∥ y", "Aa", "Nappe inférieure"],
              [[f"{f(P_['lx'])} × {f(P_['ly'])} (rive, le plus défavorable)", f(P_["al"], 3), f(P_["Mtx"], 1), f(P_["Mty"], 1), f(P_["Ma"], 1),
                f(Dd["Atx"]), "HA14 e = 20 (7,70)", f(Dd["Aty"]), "HA12 e = 20 (5,65)", f(Dd["Aa"]), "HA12 e = 20, 2 sens (5,65)"]])
TAB_V = table(["Vérification", "Valeur", "Limite", "Conclusion"], [
    ["Contrainte du sol σ max (ELS, avec poids du radier, du remblai et du dallage)", f"{f(RD.SIG_MAX, 3)} MPa", "σ̄ sol = 0,150 MPa (hypothèse)", "vérifié — à confirmer par l'étude géotechnique"],
    ["Contrainte du sol σ min (pas de décollement)", f"{f(RD.SIG_MIN, 3)} MPa", "> 0", "vérifié"],
    ["Excentricité de la résultante (k = 6e<sub>x</sub>/L<sub>x</sub> + 6e<sub>y</sub>/L<sub>y</sub>)", f(RD.KEXC, 3), "< 1 (noyau central)", "vérifié"],
    ["Rigidité relative : plus grande portée L ≤ (π/2)·L<sub>e</sub>", f"{f(LMAX)} m", f"{f(math.pi / 2 * LE)} m (L<sub>e</sub> = {f(LE)} m, K = 40 MN/m³ hyp.)", "radier rigide : méthode applicable"],
    ["Poinçonnement sous le poteau le plus chargé (BAEL A.5.2,42)", f"N<sub>u</sub> = {f(NU_MAX)} MN", f"0,045·u<sub>c</sub>·h·f<sub>c28</sub>/γ<sub>b</sub> = {f(QLIM)} MN", "vérifié"],
    ["Cisaillement des nervures τu max (FP)", f"{f(max(r['tau'] for r in RD.RES.values()))} MPa", f"{f(TAU_LIM)} MPa", "vérifié"],
    ["Dalle : épaisseur / plus grande petite portée", f"h = 0,40 m", f"≥ l<sub>x</sub>/20 = {f(3.0 / 20)} m", "vérifié"]])
HYPB = (f"<p><b>Données :</b> descente de charges STR-00 (fondverif.py) : ΣN<sub>ser</sub> = {f(RD.TOT_S)} MN, ΣN<sub>u</sub> = {f(RD.TOT_U)} MN ; poids du radier et des nervures = {f(RD.G0)} MN. "
        f"Pression nette de calcul (au quart, σ<sub>3/4</sub> = σ<sub>m</sub>(1 + k/2)) : q<sub>u</sub> = {f(RD.QU, 1)} kPa, q<sub>ser</sub> = {f(RD.QS, 1)} kPa. "
        "Béton fc28 = 25 MPa, CRS si sulfates ; acier FeE400 ; fissuration préjudiciable (σ̄<sub>s</sub> = 201,6 MPa) ; enrobage 5 cm. "
        "Dalle : panneaux appuyés sur 4 côtés (BAEL 91 annexe E3, A.8.2,41), M<sub>t</sub> = 0,85 M<sub>0</sub> en rive, M<sub>a</sub> = 0,5 M<sub>0</sub>. "
        "Nervures : poutres continues renversées chargées par les charges équivalentes des panneaux (triangle / trapèze), résolues par la méthode des déplacements ; "
        f"la réaction de N4′ est reportée sur ND. Volume de béton du radier ≈ {f(RD.VOL, 1)} m³ (hors propreté).</p>")
NOTES = ("<ul>"
         "<li><b>Ordre des travaux :</b> relevé contradictoire des fondations des trois voisins (sondages), puis terrassement par passes alternées de 2 à 3 m le long des mitoyens, avec blindage si les fondations voisines sont au-dessus de −1,45. Aucune semelle voisine ne doit être déchaussée sans reprise en sous-œuvre.</li>"
         "<li><b>Réseaux enterrés (planche 4) :</b> les collecteurs EU croisent les nervures. Prévoir des fourreaux PVC Ø200 réservés avant le coulage, à mi-hauteur de la nervure et dans le tiers central des portées (jamais à moins de 1,00 m d'un poteau), avec 2HA12 de renfort de part et d'autre.</li>"
         "<li><b>Coulage :</b> dalle et nervures coulées en une seule fois si possible ; sinon reprise horizontale au-dessus de la dalle avec traitement de surface (repiquage, humidification) et waterstop si la nappe est proche.</li>"
         "<li><b>Protection :</b> film polyéthylène sous le béton de propreté ; enduit bitumineux sur les faces enterrées ; drainage périphérique si l'étude de sol le recommande.</li>"
         "<li><b>Limites de la méthode :</b> le calcul en radier rigide est un pré-dimensionnement. Le dimensionnement définitif doit être fait sur un modèle de plaque sur sol élastique (Winkler, module K issu de l'étude de sol), qui donnera les tassements différentiels et les moments réels sous les poteaux de rive.</li>"
         "</ul>")
SIGNB = ("<p style='color:#922b21'><b>Planche de pré-dimensionnement.</b> Avant exécution : étude géotechnique (DTR BC 2.33.1 / 2.33.2) fixant σ̄ sol, le module de réaction K, la présence d'eau et de sulfates ; "
         "note de calcul définitive signée par un ingénieur structure agréé ; visa du CTC.</p>")
page("str1b", "STR-01 rév. B — Fondations : radier général nervuré <span style='color:#7d6608'>(variante non retenue par le maître d'ouvrage — remplacée par la rév. C)</span>",
     svg_plan + svg_sec,
     f"<p>{CART}</p>{HYPB}<h2>Nervures (ELU ; At et Aa = max(ELU, ELS FP, minimum))</h2>{TAB_N}"
     f"<h2>Dalle du radier (e = 40 cm, d = 35 cm)</h2>{TAB_D}<h2>Vérifications</h2>{TAB_V}{NOTES}{SIGNB}")
print(f"Le {LE:.2f} -> {math.pi/2*LE:.2f} ; I {I_T:.4f} ; NUmax {NU_MAX:.3f} ; Qlim {QLIM:.2f}")
