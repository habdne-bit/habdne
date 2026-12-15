# Expertise indépendante — modèle 3D (portique gravitaire) de l'immeuble R+3 d'Adrar.
# Bibliothèque EF : PyNiteFEA (pip install PyNiteFEA). Unités : kN, m.
# Repère PyNite : X = x (plan), Y = z (vertical, gravité −Y), Z = y (plan).
# Zone 0 (RPA 99/2003 non applicable) : charges verticales seules, cas G et Q séparés.
#
# Deux jeux de charges :
#   "A" = MÊMES charges linéiques que la descente (semiso / fondverif : poutres chargées par B_[...]["G"/"Q"],
#         y compris le coefficient de continuité 1,10 et les réservoirs répartis sur toute la poutre T3)
#         → l'écart EF / descente ne mesure que la RÉPARTITION (continuité des poutres, consoles, rigidités).
#   "B" = charges "physiques" : réactions des poutrelles calculées en poutre continue élastique (pas de ×1,10),
#         nature du plancher par travée (16+4 / 20+5), réservoirs 60 kN sur la seule travée 0–5,85 de T3.
import io, contextlib, math, sys
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import semiso as S
    from Pynite import FEModel3D
K = S.K; NS = S.NS; B_ = NS["B_"]
XS = [0.0, 3.00, 5.85, 8.70, 10.25]
ROWE = [0.0, 3.0, 5.85, 7.60, 8.70, 10.25]
Z = {"base": -0.60, 1: 4.00, 2: 7.06, 3: 10.12, 4: 13.18}
import charges_murs as _CM            # acrotère BA 12 cm
W_SIMPLE = S.W_SIMPLE                       # 1,50 kN/m² (mur mitoyen simple)
W_MIT = W_SIMPLE * 2.66                     # 3,99 kN/ml
E = 11000 * K.fc28 ** (1 / 3) * 1e3         # Eij = 32 164 MPa → kN/m²
NU = 0.20; GMOD = E / (2 * (1 + NU))

def kp(x, y): return (round(float(x), 2), round(float(y), 2))
def rect(b, h, jred=1.0):
    a, c = max(b, h), min(b, h)
    J = c ** 3 * a * (1 / 3 - 0.21 * c / a * (1 - c ** 4 / (12 * a ** 4)))
    return dict(A=b * h, Iz=b * h ** 3 / 12, Iy=h * b ** 3 / 12, J=J * jred)

# ------------------------------------------------------------------ poutrelles continues (sens y) — poutre continue élastique sur appuis indéformables
def cont_beam(spans, q):
    """réactions d'appui (kN/m de largeur) d'une poutre continue de EI constant, q uniforme par travée"""
    n = len(spans) + 1; Kg = np.zeros((2 * n, 2 * n)); F = np.zeros(2 * n)
    for i, (L, w) in enumerate(zip(spans, q)):
        k = np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                      [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]]) / L ** 3
        dofs = [2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3]
        Kg[np.ix_(dofs, dofs)] += k
        F[dofs] += [-w * L / 2, -w * L * L / 12, -w * L / 2, w * L * L / 12]
    free = [2 * i + 1 for i in range(n)]          # rotations libres, flèches bloquées
    u = np.zeros(2 * n); u[free] = np.linalg.solve(Kg[np.ix_(free, free)], F[free])
    R = Kg @ u - F
    return [R[2 * i] for i in range(n)]
def trib_beam(spans, q):
    n = len(spans) + 1
    return [(spans[i - 1] * q[i - 1] / 2 if i > 0 else 0) + (spans[i] * q[i] / 2 if i < n - 1 else 0) for i in range(n)]

ROWS_L1 = [-1.2, 0.0, 3.0, 7.74, 12.0]; SP_L1 = [1.20, 3.00, 4.74, 4.26]
ROWS_UP = [-1.2, 3.0, 7.74, 12.0];       SP_UP = [4.20, 4.74, 4.26]
def slab_lines(mode):
    """dict (niveau, y) -> (G, Q) kN/m apportés par les poutrelles sur la poutre de la file y"""
    f = cont_beam if mode == "cont" else trib_beam
    out = {}
    g1 = [K.G_ET16, K.G_ET16, K.G_ET20, K.G_ET16]; q1 = [K.Q_HAB] * 4
    for y, g, q in zip(ROWS_L1, f(SP_L1, g1), f(SP_L1, q1)): out[(1, y)] = (g, q)
    for lv in (2, 3, 4):
        if lv < 4: gu = [K.G_ET16, K.G_ET20, K.G_ET16]; qq = [K.Q_HAB] * 3
        else:      gu = [K.G_TER16, K.G_TER20, K.G_TER16]; qq = [K.Q_TER] * 3
        for y, g, q in zip(ROWS_UP, f(SP_UP, gu), f(SP_UP, qq)): out[(lv, y)] = (g, q)
    return out

# ------------------------------------------------------------------ géométrie
RDC = sorted({kp(*p) for p in S.N})                                   # 23 poteaux RDC
# poteaux de la cage d'escalier du RDC (axe C′, y = 4,77) : 4C′ = poteau de palier arrêté sous PP (+2,00), hors portique ;
# 5C′ arrêté sous le chaînage du mur mitoyen à +4,00. Aucun des deux ne se prolonge aux étages (escalier d'étage sur D – E).
PALIER = kp(8.70, 4.77)
RDC_F = [p for p in RDC if p != PALIER]
UP = [kp(x, y) for y in (3.0, 7.74, 12.0) for x in XS if not (y == 7.74 and x == 3.0)] + \
     [kp(7.60, 12.0)] + [kp(x, -1.2) for x in XS]
# poutres sens x : (niveau, y, liste x, nom strcalc, b, h, mur kN/ml)
def xbeams():
    L = []
    L += [(1, -1.2, XS, "NA", .30, .40, K.W_FAC), (1, 0.0, XS, "NB", .30, .40, 0), (1, 3.0, XS, "NC", .30, .40, 0),
          (1, 7.74, XS, "ND", .30, .40, 0), (1, 12.0, ROWE, "NE", .30, .40, W_MIT)]
    for lv in (2, 3):
        L += [(lv, -1.2, XS, "P1", .30, .40, K.W_FAC), (lv, 3.0, XS, "P2", .30, .40, 0),
              (lv, 7.74, [0.0, 5.85, 8.70, 10.25], "P3", .30, .55, 0), (lv, 12.0, ROWE, "P4", .30, .40, W_MIT)]
    L += [(4, -1.2, XS, "T1", .30, .40, _CM.ACRO), (4, 3.0, XS, "T2", .30, .40, 0),
          (4, 7.74, [0.0, 5.85, 8.70, 10.25], "T3", .35, .60, 0), (4, 12.0, ROWE, "T4", .30, .40, _CM.ACRO / 1.2)]
    return L

def build(load_set="A", base="fixed", beam_I=1.0, tors=0.10, cons_h=0.70, top=4, lv_loads=None, col_rigid=False):
    """top : dernier niveau construit ; lv_loads : niveaux dont les charges G sont appliquées (None = tous, Q compris)"""
    LL = (lambda lv: True) if lv_loads is None else (lambda lv: lv in lv_loads)
    m = FEModel3D()
    m.add_material("BA", E, GMOD, NU, 25.0)
    def sec(name, b, h, Ifac=1.0, jred=1.0):
        if name in m.sections: return name
        r = rect(b, h, jred); m.add_section(name, r["A"] * (100 if col_rigid and name in ("C35", "C30") else 1), r["Iy"] * Ifac, r["Iz"] * Ifac, r["J"]); return name
    sec("C35", .35, .35); sec("C30", .30, .30)
    nodes = {}
    def node(x, y, lv):
        k = (kp(x, y), lv)
        if k not in nodes:
            nm = f"N{len(nodes)}"; m.add_node(nm, float(x), Z[lv], float(y)); nodes[k] = nm
        return nodes[k]
    mem = [0]; TAGS = {}; m.TAGS = TAGS          # TAGS[membre] = (type, nom, niveau, coordonnée de la file, abscisse début, abscisse fin)
    def member(n1, n2, s):
        nm = f"M{mem[0]}"; mem[0] += 1; m.add_member(nm, n1, n2, "BA", s); return nm
    cur = [1]
    def dl(mb, w, case, x1=None, x2=None):
        if abs(w) > 1e-12 and LL(cur[0]) and (case == "G" or lv_loads is None): m.add_member_dist_load(mb, "FY", -w, -w, x1, x2, case)
    # poteaux
    for p in RDC_F:
        cur[0] = 1; mb = member(node(*p, "base"), node(*p, 1), "C35"); dl(mb, 25 * .35 * .35, "G")
    for p in UP:
        for lv in (1, 2, 3):
            if lv + 1 > top: continue
            cur[0] = lv + 1; mb = member(node(*p, lv), node(*p, lv + 1), "C30"); dl(mb, 25 * .30 * .30, "G")
    # poutres sens x
    SL = slab_lines("cont") if load_set == "B" else None
    for (lv, y, xs, nm, b, h, wall) in xbeams():
        if lv > top: continue
        cur[0] = lv
        s = sec(f"B{int(b*100)}x{int(h*100)}", b, h, beam_I, tors)
        if load_set == "A": g, q = B_[nm]["G"], B_[nm]["Q"]
        else: gs, q = SL[(lv, y)]; g = gs + wall + 25 * b * h
        for x0, x1 in zip(xs[:-1], xs[1:]):
            mb = member(node(x0, y, lv), node(x1, y, lv), s); TAGS[mb] = ("x", nm, lv, y, x0, x1)
            dl(mb, g, "G"); dl(mb, q, "Q")
            if load_set == "B" and nm == "T3" and x0 == 0.0: dl(mb, 60 / 5.85, "G")      # réservoirs : travée 0–5,85 seulement
    # consoles 40×80 (sens y, +4,00) : about −1,20 → B (0) → C (3,00)
    sc = sec("CONS", .40, cons_h, beam_I, tors); sb = sec("CONSB", .40, .80, beam_I, tors)
    wch = W_MIT + 25 * .3 * .3
    cur[0] = 1
    for x in XS:
        m1 = member(node(x, -1.2, 1), node(x, 0.0, 1), sc); dl(m1, 25 * .40 * .60, "G"); TAGS[m1] = ("y", "CONSA", 1, x, -1.2, 0.0)
        m2 = member(node(x, 0.0, 1), node(x, 3.0, 1), sb); dl(m2, 25 * .40 * .80, "G"); TAGS[m2] = ("y", "CONS", 1, x, 0.0, 3.0)
        if x in (0.0, 10.25): dl(m1, wch, "G"); dl(m2, wch, "G")
    # poutres secondaires sens y PS 30 × 40 (rév. E) : retombée seule (le plancher est déjà porté par les poutres x)
    sps = sec("PS", .30, S.HPS, beam_I, tors)
    for (lv, x, ys) in S.YB:
        if lv > top: continue
        cur[0] = lv
        for y0, y1 in zip(ys[:-1], ys[1:]):
            mb = member(node(x, y0, lv), node(x, y1, lv), sps); dl(mb, 25 * .30 * (S.HPS - 0.21), "G")
            TAGS[mb] = ("y", "PS", lv, x, y0, y1)
    # chaînages 30 × 40 des murs mitoyens (files 1 et 5) — 30 × 30 avant la rév. E
    s30 = sec("CH30", .30, .40, beam_I, tors)
    for xm in (0.0, 10.25):
        ys_all = [-1.2, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [-1.2, 3.0, 7.74, 12.0]
        for lv in range(1, top + 1):
            cur[0] = lv
            ys = [y for y in ys_all if not (lv == 1 and y < 3.0) and not (lv > 1 and y == 4.77)]
            w = W_MIT + 25 * .3 * .4 if lv < 4 else _CM.ACRO + 25 * .3 * .4
            for y0, y1 in zip(ys[:-1], ys[1:]):
                mb = member(node(xm, y0, lv), node(xm, y1, lv), s30); dl(mb, w, "G"); TAGS[mb] = ("y", "CH", lv, xm, y0, y1)
    # escalier d'étage : supplément (2 niveaux) aux 4 poteaux de la trémie (idem descente)
    gst = 2 * (8.2 - 5.25) * 2.65 * 4.26 / 4; qst = 2 * (2.5 - 1.5) * 2.65 * 4.26 / 4
    for p in [(8.70, 7.74), (10.25, 7.74), (7.60, 12.0), (10.25, 12.0)]:
        for lv in (2, 3):
            if lv <= top and LL(lv): m.add_node_load(node(*p, lv), "FY", -gst / 2, "G")
            if lv <= top and lv_loads is None: m.add_node_load(node(*p, lv), "FY", -qst / 2, "Q")
    # appuis
    for p in RDC_F:
        n = node(*p, "base")
        if base == "fixed": m.def_support(n, True, True, True, True, True, True)
        else: m.def_support(n, True, True, True, False, False, False)
    m.add_load_combo("G", {"G": 1.0}); m.add_load_combo("Q", {"Q": 1.0})
    with contextlib.redirect_stdout(io.StringIO()):
        m.analyze_linear(check_statics=False)
    R = {PALIER: [25 * .35 * .35 * 2.60 if LL(1) else 0.0, 0.0]}   # poteau de palier 4C′ : poids propre (−0,60 → +2,00), charges d'escalier ci-dessous
    for p in RDC_F:
        nd = m.nodes[node(*p, "base")]
        R[p] = [nd.RxnFY["G"], nd.RxnFY["Q"]]
    # charges appliquées directement aux semelles (identiques à la descente) : escalier RDC, murs RDC sur longrines
    def addR(p, g, q=0.0):
        if lv_loads is None or 1 in lv_loads: R[kp(*p)][0] += g; R[kp(*p)][1] += q
    for p in [(8.70, 3.0), (10.25, 3.0), (8.70, 4.77), (10.25, 4.77), (8.70, 7.74), (10.25, 7.74)]:
        addR(p, 7.5 * 1.55 * 4.74 / 6, 2.5 * 1.55 * 4.74 / 6)
    wr = S.W_SIMPLE * 3.60 + 25 * .3 * .4
    for xm in (0.0, 10.25):
        ys = [0, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [0, 3.0, 7.74, 12.0]
        for y, r in NS["reactions"](ys, wr).items(): addR((xm, y), r)
    for x, r in NS["reactions"](ROWE, wr).items(): addR((x, 12.0), r)
    applied = None
    return R, m

def staged(load_set="A", base="fixed"):
    """G appliquée par phases : la phase n (structure construite jusqu'au niveau n) reçoit les charges G du niveau n ; Q sur la structure complète"""
    Rq = build(load_set, base)[0]
    R = {p: [0.0, v[1]] for p, v in Rq.items()}
    for lv in (1, 2, 3, 4):
        Rs = build(load_set, base, top=lv, lv_loads={lv})[0]
        for p in R: R[p][0] += Rs[p][0]
    return R

def takedown():
    return {kp(*p): list(v) for p, v in S.N.items()}

RUNS = {}
def run_all():
    if RUNS: return RUNS
    RUNS["A_fixed"] = build("A", "fixed")[0]
    RUNS["A_pinned"] = build("A", "pinned")[0]
    RUNS["B_fixed"] = build("B", "fixed")[0]
    RUNS["B_pinned"] = build("B", "pinned")[0]
    RUNS["B_fixed_cracked"] = build("B", "fixed", beam_I=0.5)[0]
    RUNS["A_staged"] = staged("A")
    RUNS["A_rigid"] = build("A", "fixed", col_rigid=True)[0]
    RUNS["B_staged"] = staged("B")
    return RUNS

def label(p):
    f = {0.0: "1", 3.0: "2", 5.85: "3", 7.6: "4'", 8.7: "4", 10.25: "5"}[p[0]]
    r = {0.0: "B", 3.0: "C", 4.77: "C'", 7.74: "D", 12.0: "E"}[p[1]]
    return f + r

if __name__ == "__main__":
    TD = takedown(); R = run_all()
    s = lambda D: sum(v[0] + v[1] for v in D.values())
    print("Contrôle d'équilibre : ΣG/ΣQ descente %.1f / %.1f kN ; EF-A %.1f / %.1f ; EF-A phasé %.1f / %.1f" %
          (sum(v[0] for v in TD.values()), sum(v[1] for v in TD.values()),
           sum(v[0] for v in R["A_fixed"].values()), sum(v[1] for v in R["A_fixed"].values()),
           sum(v[0] for v in R["A_staged"].values()), sum(v[1] for v in R["A_staged"].values())))
    cols = [("A_fixed", "A élast."), ("A_pinned", "A artic."), ("A_staged", "A phasé"), ("A_rigid", "A pot.rig"), ("B_fixed", "B élast."), ("B_staged", "B phasé")]
    print(f"\n{'pot.':5} {'(x, y)':14} {'descente':>8}" + "".join(f" {lab:>9} {'Δ%':>6}" for _, lab in cols))
    for p in sorted(TD, key=lambda k: (k[1], k[0])):
        t = sum(TD[p])
        print(f"{label(p):5} {str(p):14} {t:8.0f}" + "".join(f" {sum(R[k][p]):9.0f} {100*(sum(R[k][p])/t-1):+6.1f}" for k, _ in cols))
    print(f"{'Σ':20} {s(TD):8.0f}" + "".join(f" {s(R[k]):9.0f} {100*(s(R[k])/s(TD)-1):+6.1f}" for k, _ in cols))
    for k, _ in cols:
        print(k, "ΣG %.0f ΣQ %.0f" % (sum(v[0] for v in R[k].values()), sum(v[1] for v in R[k].values())))
    print("\nlignes de poutrelles (kN/m) continu vs afférent :")
    c, t = slab_lines("cont"), slab_lines("trib")
    for k in sorted(c): print(k, "G %.2f / %.2f  Q %.2f / %.2f" % (c[k][0], t[k][0], c[k][1], t[k][1]))
    # effet console : réactions files B et C
    print("\nconsole (EF-A élast.) : ΣN file B %.0f (descente %.0f) ; ΣN file C %.0f (descente %.0f)" % (
        sum(sum(R["A_fixed"][p]) for p in TD if p[1] == 0.0), sum(sum(TD[p]) for p in TD if p[1] == 0.0),
        sum(sum(R["A_fixed"][p]) for p in TD if p[1] == 3.0), sum(sum(TD[p]) for p in TD if p[1] == 3.0)))
