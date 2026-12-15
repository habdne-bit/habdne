# Vérification des poteaux (BAEL 91 mod. 99 / CBA 93) — RDC 35 × 35 actuel contre RDC 30 × 30 proposé.
# Modèle 3D du portique (expert_frame.py, charges de la descente « A ») complété par :
#   - un diaphragme de plancher à chaque niveau (biellettes articulées sens y + diagonales), sans action de portique ajoutée ;
#   - le vent RNV 2013 (DTR C 2.47), Adrar en zone II (q_réf = 435 N/m², contrôle de sensibilité en zone IV), catégorie de terrain III,
#     coefficient de force global 1,3, appliqué en ±x et ±y, sans compter la raideur des remplissages (prudent) ;
#   - une analyse P-Δ (second ordre global) ;
# puis, par poteau et par combinaison, contrôle en flexion composée déviée : excentricité additionnelle e_a (A.4.3,5),
# second ordre local e2 (A.4.4, lf = l0 entre planchers une fois le P-Δ global pris en compte),
# résistance par diagramme parabole-rectangle (A.4.3,41) et acier élasto-plastique, interaction biaxiale linéaire (prudente).
import io, contextlib, math, sys
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import expert_frame as EF
K = EF.K
fc28, fe = K.fc28, K.fe
fbu = 0.85 * fc28 / 1.5; fsu = fe / 1.15; Es = 200000.0

# ------------------------------------------------------------------ vent (RNV 2013)
import os
QREF = float(os.environ.get("QREF", 0.435))      # kN/m² : Adrar (01) = zone II selon l'annexe 1 du RNV 2013 → 0,435 (zones I à IV : 0,375 / 0,435 / 0,500 / 0,575)
KT, Z0, ZMIN = 0.215, 0.3, 5.0                  # catégorie III
def Ce(z):
    z = max(z, ZMIN); cr = KT * math.log(z / Z0); iv = 1 / math.log(z / Z0)
    return cr ** 2 * (1 + 7 * iv)
H_TOT = 13.18 + 1.20
P_W = QREF * Ce(H_TOT) * 1.3                    # kN/m², pris constant sur la hauteur (prudent)
TRIB = {1: 4.60 / 2 + 3.06 / 2, 2: 3.06, 3: 3.06, 4: 3.06 / 2 + 1.20}
WIDTH = {"y": 10.25, "x": 12.0 + 1.2}            # largeur exposée : façade rue (vent N-S) ; pignons mitoyens (vent E-O)

# ------------------------------------------------------------------ modèle paramétré
src = open("/home/user/habdne/adrar/expert_frame.py").read()
i0 = src.index("def build("); i1 = src.index("def staged(")
b = src[i0:i1].replace("def build(", "def build2(ARDC, ", 1)
REP = [('sec("C35", .35, .35)', 'sec("C35", ARDC, ARDC)'),
       ('mb = member(node(*p, "base"), node(*p, 1), "C35"); dl(mb, 25 * .35 * .35, "G")',
        'mb = member(node(*p, "base"), node(*p, 1), "C35"); dl(mb, 25 * ARDC * ARDC, "G"); COLM.append((mb, p, 0, ARDC))'),
       ('cur[0] = lv + 1; mb = member(node(*p, lv), node(*p, lv + 1), "C30"); dl(mb, 25 * .30 * .30, "G")',
        'cur[0] = lv + 1; mb = member(node(*p, lv), node(*p, lv + 1), "C30"); dl(mb, 25 * .30 * .30, "G"); COLM.append((mb, p, lv, 0.30))'),
       ('    # appuis\n', '    EXTRA(m, node, member, sec, nodes)\n    # appuis\n'),
       ('    m.add_load_combo("G", {"G": 1.0}); m.add_load_combo("Q", {"Q": 1.0})\n    with contextlib.redirect_stdout(io.StringIO()):\n        m.analyze_linear(check_statics=False)\n',
        '    for c, fac in COMBOS.items(): m.add_load_combo(c, fac)\n    with contextlib.redirect_stdout(io.StringIO()):\n        m.analyze_PDelta()\n    return None, m\n')]
for a, c in REP:
    assert b.count(a) == 1, a
    b = b.replace(a, c)
NSB = dict(EF.__dict__); exec(b, NSB)

COLM = []; NSB["COLM"] = COLM
def EXTRA(m, node, member, sec, nodes):
    """diaphragme rigide dans son plan + charges de vent par niveau"""
    sec("DIA", 1.0, 0.05)
    for lv in (1, 2, 3, 4):
        pts = sorted({k[0] for k in nodes if k[1] == lv})
        xs = sorted({p[0] for p in pts}); ys = sorted({p[1] for p in pts})
        # biellettes sens y (et x) articulées entre nœuds voisins d'une même file + diagonales dans chaque maille
        for x in xs:
            col = sorted(p[1] for p in pts if p[0] == x)
            for y0, y1 in zip(col[:-1], col[1:]):
                mb = member(node(x, y0, lv), node(x, y1, lv), "DIA"); m.def_releases(mb, Rxi=True, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
        for y in ys:
            row = sorted(p[0] for p in pts if p[1] == y)
            for x0, x1 in zip(row[:-1], row[1:]):
                mb = member(node(x0, y, lv), node(x1, y, lv), "DIA"); m.def_releases(mb, Rxi=True, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
        S = set(pts)
        for i, x0 in enumerate(xs[:-1]):
            x1 = xs[i + 1]
            for j, y0 in enumerate(ys[:-1]):
                y1 = ys[j + 1]
                if {(x0, y0), (x1, y1)} <= S:
                    mb = member(node(x0, y0, lv), node(x1, y1, lv), "DIA"); m.def_releases(mb, Rxi=True, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
                if {(x1, y0), (x0, y1)} <= S:
                    mb = member(node(x1, y0, lv), node(x0, y1, lv), "DIA"); m.def_releases(mb, Rxi=True, Ryi=True, Rzi=True, Ryj=True, Rzj=True)
        for d, glob, wid in (("y", "FZ", WIDTH["y"]), ("x", "FX", WIDTH["x"])):
            F = P_W * wid * TRIB[lv] / len(pts)
            for p in pts: m.add_node_load(node(*p, lv), glob, F, "W" + d)
NSB["EXTRA"] = EXTRA
PSI = 1.3 * 0.77                                 # BAEL A.3.3,21 : action d'accompagnement 1,3 ψ0
COMBOS = {"ELU": {"G": 1.35, "Q": 1.5}}
for d in ("x", "y"):
    for s in (1, -1):
        k = f"{'+' if s > 0 else '-'}{d}"
        COMBOS[f"ELU+W{k}"] = {"G": 1.35, "Q": 1.5, "W" + d: s * PSI}
        COMBOS[f"W{k}+Q"] = {"G": 1.35, "Q": PSI, "W" + d: s * 1.5}
        COMBOS[f"Gmin+W{k}"] = {"G": 1.0, "W" + d: s * 1.5}
NSB["COMBOS"] = COMBOS

# ------------------------------------------------------------------ résistance de section (flexion composée)
def section_bars(a, n, dm, c=0.03 + 0.008):
    """barres réparties sur le périmètre d'un carré a × a : n = 4 (angles) ou 8 (angles + milieux)"""
    A1 = math.pi * dm ** 2 / 4 * 1e-6; d = c + dm / 2000; u = a / 2 - d
    pts = [(u, u), (-u, u), (u, -u), (-u, -u)]
    if n == 8: pts += [(0, u), (0, -u), (u, 0), (-u, 0)]
    return [(x, y, A1) for x, y in pts]
def NM(a, bars, yn, theta=0.0, nf=60):
    """efforts résistants (N MN, M MN·m) pour un axe neutre à la profondeur yn depuis la fibre la plus comprimée (axe principal)"""
    h = a
    # pivots BAEL : pivot A (εs = 10 ‰), pivot B (εbc = 3,5 ‰), pivot C (εbc = 2 ‰ à 3h/7)
    dmax = max(h / 2 - y for _, y, _ in bars) + h / 2
    if yn <= 0.2593 * dmax: eps_top = 10e-3 * yn / (dmax - yn) if yn < dmax else 3.5e-3
    else: eps_top = 3.5e-3
    if yn > h: eps_top = 2e-3 / (1 - 3 * h / 7 / yn)
    eps_top = min(eps_top, 3.5e-3)
    def eps(y): return eps_top * (yn - (h / 2 - y)) / yn       # y mesuré depuis le centre, fibre comprimée en +h/2
    def sig_b(e):
        if e <= 0: return 0.0
        if e < 2e-3: return fbu * (1 - (1 - e / 2e-3) ** 2)
        return fbu
    N = M = 0.0; dy = h / nf
    for i in range(nf):
        y = h / 2 - (i + 0.5) * dy; s = sig_b(eps(y)) * a * dy
        N += s; M += s * y
    for x, y, A in bars:
        e = eps(y); s = max(-fsu, min(fsu, Es * e))
        if e > 0 and sig_b(e) > 0: s -= sig_b(e)                 # béton déplacé
        N += s * A; M += s * A * y
    return N, M
def Mr(a, bars, Nu):
    """moment résistant uniaxial (MN·m) sous l'effort normal Nu (MN, compression > 0) ; None si Nu > capacité"""
    lo, hi = 1e-4, 50 * a
    if NM(a, bars, hi)[0] < Nu: return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if NM(a, bars, mid)[0] < Nu: lo = mid
        else: hi = mid
    return NM(a, bars, hi)[1]

# ------------------------------------------------------------------ vérification
def lengths(lv, a):
    if lv == 0: return 4.60 - 0.40           # base (−0,60) → sous-face poutre (+3,60)
    return 3.06 - 0.40
# longueurs de flambement (BAEL B.8.3,31) : plan x (Mz local) : poutres 30 × 40 ou 30 × 55 traversantes, au moins aussi raides que le poteau → 0,7 l0 ;
# plan y (My local), rév. E : 0,7 l0 si le tronçon est tenu à ses deux extrémités (semelle ou poutre sens y : PS / CH / console 30 × 40)
# par une poutre au moins aussi raide que lui (I/L ≥ I_pot / l0) ; sinon l0 (poteaux 2E, 4′E et 4E aux étages, 4′E au RDC).
I_Y = {"PS": .30 * .40 ** 3 / 12, "CH": .30 * .40 ** 3 / 12, "CONS": .30 * .40 ** 3 / 12}          # rév. H : consoles 30 × 40
def ystiff(m):
    out = {}
    for mb, (kind, nm, lv, xf, a0, a1) in m.TAGS.items():
        if kind != "y": continue
        k = I_Y[nm] / abs(a1 - a0)
        for a in (a0, a1):
            key = (EF.kp(xf, a), lv); out[key] = max(out.get(key, 0.0), k)
    return out
def lfy(res, p, lv, aa):
    """longueur de flambement dans le plan y (m)"""
    l0 = lengths(lv, aa); kc = aa ** 4 / 12 / l0; ys = res["ystiff"]
    bot = lv == 0 or ys.get((EF.kp(*p), lv), 0.0) >= kc
    top = ys.get((EF.kp(*p), lv + 1), 0.0) >= kc
    return (0.7 if bot and top else 1.0) * l0
def check(a, n, dm, res, combos=None):
    out = []
    for (mb, p, lv, aa) in res["cols"]:
        bb = section_bars(aa, n if lv == 0 else 4, dm if lv == 0 else 14)
        l0 = lengths(lv, aa); ea = max(0.02, l0 / 250)
        e2x = 3 * (0.7 * l0) ** 2 * (2 + 0.75 * 2) / (1e4 * aa)  # BAEL A.4.4 (φ = 2, α = 0,75)
        e2y = 3 * lfy(res, p, lv, aa) ** 2 * (2 + 0.75 * 2) / (1e4 * aa); e2 = e2y
        mem = res["m"].members[mb]; worst = None
        for c in (combos or COMBOS):
            Nu = max(abs(mem.max_axial(c)), abs(mem.min_axial(c))) / 1000
            My = max(abs(mem.max_moment("My", c)), abs(mem.min_moment("My", c))) / 1000
            Mz = max(abs(mem.max_moment("Mz", c)), abs(mem.min_moment("Mz", c))) / 1000
            mr = Mr(aa, bb, Nu)
            # e_a et e2 dans une seule direction à la fois (la plus défavorable), interaction biaxiale linéaire
            u = 9.99 if mr is None or mr <= 0 else max(My + Nu * (ea + e2y) + Mz, Mz + Nu * (ea + e2x) + My) / mr
            if worst is None or u > worst[0]: worst = (u, c, Nu, My, Mz, mr, e2)
        out.append((p, lv, aa, worst))
    return out

def run(ardc):
    COLM.clear()
    _, m = NSB["build2"](ardc, "A", "fixed")
    return dict(m=m, cols=list(COLM), ystiff=ystiff(m))
def drift(res, combo="W+y+Q"):
    m = res["m"]; out = {}
    for lv in (1, 2, 3, 4):
        ds = [abs(n.DZ[combo]) for n in m.nodes.values() if abs(n.Y - EF.Z[lv]) < 1e-6]
        out[lv] = max(ds)
    return out

def centered(a, Nu, l0, As):
    """BAEL B.8.4 compression centrée (contrôle complémentaire) : capacité Nu,lim (MN)"""
    lf = 0.7 * l0; lam = lf * math.sqrt(12) / a
    al = 0.85 / (1 + 0.2 * (lam / 35) ** 2) if lam <= 50 else 0.6 * (50 / lam) ** 2
    Br = (a - 0.02) ** 2
    return al * (Br * fc28 / (0.9 * 1.5) + As * 1e-4 * fe / 1.15), lam, al

def summary(ardc, n, dm, res, combos=None):
    r = check(ardc, n, dm, res, combos)
    rdc = [x for x in r if x[1] == 0]; up = [x for x in r if x[1] > 0]
    return rdc, up

if __name__ == "__main__":
    print(f"vent : q_réf {QREF} kN/m², Ce({H_TOT:.2f} m) = {Ce(H_TOT):.2f}, Cf 1,3 → p = {P_W:.2f} kN/m² ; "
          f"effort total N-S {P_W*WIDTH['y']*H_TOT:.0f} kN, E-O {P_W*WIDTH['x']*H_TOT:.0f} kN")
    for ardc in (0.35, 0.30):
        res = run(ardc)
        for (n, dm) in ((4, 14), (4, 16), (8, 12), (8, 14), (8, 16)):
            if ardc == 0.35 and (n, dm) not in ((4, 14), (8, 12)): continue
            for lab, cb in (("charges verticales seules (1,35 G + 1,5 Q)", ["ELU"]), ("avec vent", None)):
                rdc, up = summary(ardc, n, dm, res, cb)
                ok = sum(1 for x in rdc if x[3][0] <= 1.0); w = max(rdc, key=lambda x: x[3][0]); wu = max(up, key=lambda x: x[3][0])
                print(f"RDC {int(ardc*100)}×{int(ardc*100)} {n}HA{dm:<2} | {lab:42} : {ok:2}/{len(rdc)} OK ; max {EF.label(w[0]):4} taux {w[3][0]:.2f} "
                      f"({w[3][1]}, Nu {w[3][2]*1000:.0f} kN, My {w[3][3]*1000:.1f}, Mz {w[3][4]*1000:.1f}, Mr {(w[3][5] or 0)*1000:.1f} kN·m)"
                      f" | étages 30×30 4HA14 : max {wu[3][0]:.2f} ({EF.label(wu[0])} niv. {wu[1]})")
                if cb is None and (n, dm) in ((4, 14), (8, 14)):
                    for x in sorted(rdc, key=lambda x: -x[3][0])[:5]:
                        print(f"      {EF.label(x[0]):4} taux {x[3][0]:.2f} {x[3][1]:12} Nu {x[3][2]*1000:5.0f} kN  My {x[3][3]*1000:5.1f}  Mz {x[3][4]*1000:5.1f}")
        d = drift(res); print("   déplacements sous W+y+Q (mm) :", {k: round(float(v) * 1000, 1) for k, v in d.items()}, f"→ H/d = {(EF.Z[4]+0.6)/max(d.values()):.0f}")
        mx = max((x for x in check(ardc, 4, 14, res, ["ELU"]) if x[1] == 0), key=lambda x: x[3][2])
        for As in (6.16, 9.05, 12.32):
            cap, lam, al = centered(ardc, mx[3][2], 4.20, As)
            print(f"   B.8.4 centré {int(ardc*100)}×{int(ardc*100)} As {As} cm² : λ {lam:.1f} α {al:.3f} Nu,lim {cap*1000:.0f} kN / Nu max {mx[3][2]*1000:.0f} kN ({EF.label(mx[0])})")
