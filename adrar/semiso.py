# STR-01 rév. C — fondations en semelles isolées, toutes (choix du maître d'ouvrage).
# Données : σ̄ sol = 1,5 bar (0,15 MPa), fond de fouille −1,20 (béton de propreté 10 cm, sous-face des semelles −1,10).
# Murs mitoyens simples (brique creuse 15 cm + enduit plâtre) au lieu des murs doubles ; console de 1,20 conservée.
# Descente de charges : celle de fondverif.py (STR-00), relancée avec ces nouvelles hypothèses.
import io, contextlib, math, itertools, sys
_src = open("/home/user/habdne/adrar/fondverif.py").read().split('if __name__ == "__main__":')[0]
W_SIMPLE = 1.30 + 0.20                       # kN/m² : brique creuse 15 cm + enduit plâtre 2 cm (DTR B.C 2.2)
_src = _src.replace("W_MIT = 2.8 * 2.66", f"W_MIT = {W_SIMPLE} * 2.66").replace("W_MIT_RDC = 2.8 * 3.60", f"W_MIT_RDC = {W_SIMPLE} * 3.60")
import charges_murs as _CM
_src = _src.replace("for w in (W_MIT, W_MIT, W_MIT, 1.2 * 2.8):", f"for w in (W_MIT, W_MIT, W_MIT, {_CM.ACRO}):")   # acrotère brique 15 enduite
_src = _src.replace("0.35 * 0.35 * 5.10 * 25", "0.35 * 0.35 * 4.60 * 25")          # poteau RDC de l'arase −0,60 à +4,00
# mur mitoyen Sud (file E) : porté par NE, P4 (×2) et T4 (acrotère) — double paroi 6,0 kN/ml → simple
_src = _src.replace('B_ = {b["name"]: b for b in K.BEAMS}',
    'import copy\nB_ = {b["name"]: copy.deepcopy(b) for b in K.BEAMS}\n'
    f'B_["NE"]["G"] -= K.W_FAC - {W_SIMPLE} * 2.66; B_["P4"]["G"] -= K.W_FAC - {W_SIMPLE} * 2.66; B_["T4"]["G"] -= 0.0')
# poteaux de la cage d'escalier du RDC (axe C′, y = 4,77) : ils ne se prolongent pas aux étages (escalier d'étage sur D – E, puits au-dessus du RDC).
#  4C′ (8,70) = poteau de palier arrêté sous PP à +2,00 ; 5C′ (10,25) arrêté sous le chaînage du mur mitoyen à +4,00.
_R2 = [("+ [(8.70, 4.77), (10.25, 4.77), (7.60, 12.0)]:\n    add((x, y), 3 * 0.09 * 3.06 * 25)", "+ [(7.60, 12.0)]:\n    add((x, y), 3 * 0.09 * 3.06 * 25)"),
       (f"    for w in (W_MIT, W_MIT, W_MIT, {_CM.ACRO}):\n        for y, r in reactions(ys, w + 25 * .3 * .3).items():",
        f"    for k_, w in enumerate((W_MIT, W_MIT, W_MIT, {_CM.ACRO})):\n        for y, r in reactions(ys if k_ == 0 else [v for v in ys if v != 4.77], w + 25 * .3 * .3).items():"),
       ("for p in list(N.keys()): add(p, 0.35 * 0.35 * 4.60 * 25)", "for p in list(N.keys()): add(p, 0.35 * 0.35 * (2.60 if p == (8.70, 4.77) else 4.60) * 25)"),
       # rév. E : chaînages des murs mitoyens portés à 30 × 40 ; poutres secondaires sens y PS 30 × 40 (retombée sous plancher reportée aux appuis)
       ("w + 25 * .3 * .3).items():", "w + 25 * .3 * .4).items():"),
       ("# --- consoles 40×80 (a = 1,20", "for (lv_, x_, ys_) in YB:\n"
        "    for y0_, y1_ in zip(ys_[:-1], ys_[1:]):\n"
        "        for y_ in (y0_, y1_):\n"
        "            r_ = 25 * .30 * (HPS - 0.21) * (y1_ - y0_) / 2\n"
        "            if y_ == -1.2: TIP[x_][0] += r_\n"
        "            else: add((x_, y_), r_)\n"
        "# --- consoles 40×80 (a = 1,20")]
# poutres secondaires sens y (rév. E) : PS 30 × 40 reliant les poteaux dans le sens y (BAEL B.8.3,31 : l_f = 0,7 l0 dans les deux plans)
# rév. H (ossature classique) : tous les poteaux sont continus de la fondation à la terrasse (file B en façade, 2D compris) ;
# à chaque niveau, le porte-à-faux de 1,20 est assuré par des consoles légères 30 × 40 (A – B) prolongeant les poutres sens y.
# +4,00 : files 2, 3, 4 de A à E ; étages et terrasse : file 2 A – D (D – E = patio), file 3 A – E, file 4 A – D (D – E = trémie d'escalier) ;
# files 1 et 5 : chaînages CH 30 × 40 des murs mitoyens (A – E). Le segment A – B est la console.
HPS = 0.40
YB = [(1, x, [-1.2, 0.0, 3.0, 7.74, 12.0]) for x in (3.0, 5.85, 8.70)] + \
     [(lv, x, ys) for lv in (2, 3, 4) for x, ys in ((3.0, [-1.2, 0.0, 3.0, 7.74]), (5.85, [-1.2, 0.0, 3.0, 7.74, 12.0]), (8.70, [-1.2, 0.0, 3.0, 7.74]))]
_src = "HPS = %r\nYB = %r\n" % (HPS, YB) + _src
# rév. H — ossature classique : poteaux continus en file B (y = 0) et en 2D ; planchers d'étage identiques au +4,00
# (poutres A, B, C, D, E ; poutrelles A – B 1,20 / B – C 3,00 / C – D 4,74 / D – E 4,26) ; consoles 30 × 40 de 1,20 à chaque niveau.
_R2 += [('for nm, y, xs in [(lv + "1", -1.2, XS), (lv + "2", 3.0, XS), (lv + "3", 7.74, [0, 5.85, 8.70, 10.25]),',
         'for nm, y, xs in [(lv + "1", -1.2, XS), (lv + "B", 0.0, XS), (lv + "2", 3.0, XS), (lv + "3", 7.74, XS),'),
        ("    ys = [-1.2, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [-1.2, 3.0, 7.74, 12.0]\n    for k_, w",
         "    ys = [-1.2, 0.0, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [-1.2, 0.0, 3.0, 7.74, 12.0]\n    for k_, w"),
        ("for (x, y) in [(x, y) for y in (3.0, 7.74, 12.0) for x in XS if not (y == 7.74 and x == 3.0)] + [(7.60, 12.0)]:",
         "for (x, y) in [(x, y) for y in (0.0, 3.0, 7.74, 12.0) for x in XS] + [(7.60, 12.0)]:"),
        ("for x in XS: TIP[x][0] += 3 * 0.09 * 3.06 * 25\n", ""),
        ("""for x, (g, q) in TIP.items():
    gc = 25 * 0.40 * 0.60 * a + 25 * 0.40 * 0.80 * L              # poids propre de la console
    add((x, 0.0), g * (1 + a / L) + gc * 0.75, q * (1 + a / L))
    add((x, 3.0), -g * a / L + gc * 0.25, -q * a / L)""",
         """for x, (g, q) in TIP.items():                                  # rév. H : consoles 30 × 40 à chaque niveau, encastrées sur le poteau B
    add((x, 0.0), g * (1 + a / L), q * (1 + a / L))                 # et prolongées par la poutre B – C (L = 3,00) : levier P·a/L reporté de C sur B
    add((x, 3.0), -g * a / L, -q * a / L)""")]
for a_, b_ in _R2:
    assert _src.count(a_) == 1, a_
    _src = _src.replace(a_, b_)
NS = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(_src, NS)
N = NS["N"]; K = NS["K"]

SIG = 150.0                                   # kPa
LX, LY, A0 = 10.25, 12.0, 0.35; O = A0 / 2
GAP = 0.10                                    # jeu minimal entre deux semelles (m)
def q0(h): return h * 25 + (0.95 - h) * 18 + 0.10 * 22     # semelle + remblai jusqu'à −0,15 + dallage (kPa)
def up(v, s=0.05): return math.ceil(v / s - 1e-9) * s

COLS = sorted(N, key=lambda k: (k[1], k[0]))
def limx(x): return x in (0.0, 10.25)
LIM_Y = True                                  # False : semelles autorisées à déborder sous la rue (Nord) et chez le voisin Sud
def limy(y): return LIM_Y and y in (0.0, 12.0)
# longrines de redressement : longueur entre axes vers le poteau partenaire (sens x, sens y)
def partners(x, y):
    px = [] ; py = []
    if x == 0.0: px = [(3.0 - O, (3.0, y))]
    if x == 10.25: px = [(10.25 - O - 8.70, (8.70, y)), (10.25 - O - 5.85, (5.85, y))] if (8.70, y) in N else [(10.25 - O - 7.60, (7.60, y))]
    if y == 0.0 and LIM_Y: py = [(3.0 - O, (x, 3.0))]
    if y == 12.0 and LIM_Y:
        py = [(12.0 - O - 7.74, (x, 7.74))] if (x, 7.74) in N else [(math.hypot(1.10, 12.0 - O - 7.74), (8.70, 7.74))]
    return px, py

def candidates(p):
    x, y = p; g, q = N[p]; Ns = (g + q)
    cx = min(max(x, O), LX - O); cy = min(max(y, O), LY - O)
    px, py = partners(x, y)
    out = []
    dims = [round(0.80 + 0.05 * i, 2) for i in range(60)]
    for Bx in dims:
        for By in dims:
            ex = (Bx / 2 - O) if limx(x) else 0.0; ey = (By / 2 - O) if limy(y) else 0.0
            for (lx, ppx) in (px or [(None, None)]):
                for (ly, ppy) in (py or [(None, None)]):
                    if (lx and ex >= 0.6 * lx) or (ly and ey >= 0.6 * ly): continue
                    fac = 1.0 + (ex / (lx - ex) if lx else 0) + (ey / (ly - ey) if ly else 0)
                    R = Ns * fac
                    # hauteur : bielles (sens centré) / console (sens excentré)
                    dmin = max(((Bx - A0) / 4) if not limx(x) else (Bx - A0) / 2.5, ((By - A0) / 4) if not limy(y) else (By - A0) / 2.5, 0.30)
                    h = up(dmin + 0.05)
                    sig = R / (Bx * By) + q0(h)
                    if sig <= SIG:
                        fx = cx + (ex if x == 0 else -ex if x == 10.25 else 0); fy = cy + (ey if y == 0 else -ey if y == 12 else 0)
                        out.append(dict(p=p, Ns=Ns / 1000, Nu=(1.35 * g + 1.5 * q) / 1000, Bx=Bx, By=By, h=h, R=R / 1000, fac=fac, sig=sig, ex=ex, ey=ey,
                                        lx=lx, ly=ly, ppx=ppx, ppy=ppy, fx=fx, fy=fy, A=Bx * By))
                        break
    # ne garder que les candidats non dominés (pour chaque Bx, le plus petit By) puis trier par surface
    best = {}
    for c in out:
        k = (c["Bx"], c["lx"], c["ly"])
        if k not in best or c["By"] < best[k]["By"]: best[k] = c
    res = sorted(best.values(), key=lambda c: c["A"])
    return [c for c in res if c["fx"] - c["Bx"] / 2 >= -1e-6 and c["fx"] + c["Bx"] / 2 <= LX + 1e-6 and (not LIM_Y or (c["fy"] - c["By"] / 2 >= -1e-6 and c["fy"] + c["By"] / 2 <= LY + 1e-6))]

def box(c): return (c["fx"] - c["Bx"] / 2, c["fx"] + c["Bx"] / 2, c["fy"] - c["By"] / 2, c["fy"] + c["By"] / 2)
def clash(c1, c2, gap=GAP):
    a1, b1, e1, d1 = box(c1); a2, b2, e2, d2 = box(c2)
    return max(a2 - b1, a1 - b2) < gap and max(e2 - d1, e1 - d2) < gap

CAND = {p: candidates(p) for p in COLS}

def solve(limit=400000):
    order = sorted(COLS, key=lambda p: len(CAND[p]))
    sol = {}; cnt = [0]
    def bt(i):
        cnt[0] += 1
        if cnt[0] > limit: return False
        if i == len(order): return True
        p = order[i]
        for c in CAND[p]:
            if all(not clash(c, s) for s in sol.values()):
                sol[p] = c
                if bt(i + 1): return True
                del sol[p]
        return False
    ok = bt(0)
    return ok, sol, cnt[0]

def min_conflicts():
    """meilleure disposition approchée : chaque semelle à sa surface minimale, liste des conflits"""
    sol = {p: CAND[p][0] for p in COLS}
    return sol, [(a, b) for a, b in itertools.combinations(COLS, 2) if clash(sol[a], sol[b])]

if __name__ == "__main__":
    tot = sum(sum(v) for v in N.values()) / 1000
    print(f"ΣNser = {tot:.2f} MN (STR-00 : 7,86)")
    for p in COLS: print(p, f"Ns {sum(N[p]):.0f} kN", "candidats", len(CAND[p]), "Amin", f"{CAND[p][0]['A']:.2f}" if CAND[p] else "AUCUN")
    ok, sol, n = solve()
    print("solution sans chevauchement :", ok, "après", n, "essais")
    s0, conf = min_conflicts()
    print("ΣA min", round(sum(c["A"] for c in s0.values()), 1), "conflits à surface minimale :", conf)
