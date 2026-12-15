# Expertise indépendante — re-vérification et optimisation des 23 semelles (STR-01 rév. D).
# CBA 93 / BAEL 91 mod. 99 (ELU + ELS fissuration préjudiciable), DTR B.C 2.33.1, DTU 13.12 (méthode des moments, section S1 à 0,35 b).
# Les dimensions en plan de semelles.py sont conservées (sauf si σ > σ̄ avec la charge enveloppe) ; seule la hauteur est optimisée.
import io, contextlib, math, sys, types, copy, itertools
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    import semelles as SM
    import expert_frame as EF
S = SM.S; K = SM.K
fc28, fe, ft28 = K.fc28, K.fe, K.ft28
fbu, fsu, SIGS = K.fbu, K.fsu, K.sig_s_FP           # 14,17 / 348 / 201,6 MPa
SBC = 0.6 * fc28                                     # σbc ELS = 15 MPa
TAU_LIM = 0.07 * fc28 / 1.5                          # BAEL A.5.2,2 : 1,167 MPa (dalle sans armature d'effort tranchant)
LS_PHI = fe / (4 * 0.6 * 1.5 ** 2 * ft28)            # BAEL A.6.1,23 : ls = 35,3 Φ
A0 = 0.35; COVER = 0.05; SIG = SM.SIG; SIGD = SM.SIGD; QDAL = SM.QDAL      # σ̄ = 2,0 bar (rapport géotechnique)
P_BETON, P_ACIER = 18000.0, 220.0                    # DA/m³ et DA/kg mis en œuvre (hypothèse de prix, rapport ≈ 82 kg/m³)
KG = {10: 0.617, 12: 0.888, 14: 1.208, 16: 1.578, 20: 2.466}
def kp(p): return (round(float(p[0]), 2), round(float(p[1]), 2))
def q0(h): return SM.q0(h)

# ------------------------------------------------------------------ charges de calcul : enveloppe descente / EF-A (mêmes charges, répartition EF)
RUNS = EF.run_all()
TD = {kp(p): list(v) for p, v in S.N.items()}
def design_GQ(p):
    t = TD[kp(p)]
    opts = [(t, "descente")] + [(RUNS[k][kp(p)], lab) for k, lab in (("A_fixed", "EF él."), ("A_pinned", "EF art."), ("A_staged", "EF phasé"))]
    best = max(opts, key=lambda o: o[0][0] + o[0][1])
    return best

# ------------------------------------------------------------------ outils de section
def els_As(Ms, b, d, n=15.0):
    """section d'acier (cm²) telle que σs ≤ 201,6 MPa sous Ms (MN·m), section rectangulaire b×d ; renvoie (As, σbc)"""
    def stresses(As):
        A = As * 1e-4; x = (-n * A + math.sqrt((n * A) ** 2 + 2 * b * n * A * d)) / b
        I = b * x ** 3 / 3 + n * A * (d - x) ** 2
        return n * Ms * (d - x) / I, Ms * x / I
    lo, hi = 1e-3, 500.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if stresses(mid)[0] > SIGS: lo = mid
        else: hi = mid
    return hi, stresses(hi)[1]
def elu_As(Mu, b, d):
    mu = Mu / (b * d * d * fbu)
    if mu >= 0.392: return None, mu
    al = 1.25 * (1 - math.sqrt(1 - 2 * mu)); z = d * (1 - 0.4 * al)
    return Mu / (z * fsu) * 1e4, mu
def choose_bars(As, W, hmax=20):
    """nappe sur la largeur W : Φ10..16, espacement 10..20 cm (FP : st ≤ min(25 cm, 2h)) ; renvoie (n, Φ, e, A) de poids minimal"""
    best = None
    for dm in (10, 12, 14, 16, 20):
        if dm > hmax: continue
        for e in (0.20, 0.175, 0.15, 0.125, 0.10):
            n = math.floor((W - 2 * COVER) / e + 1e-9) + 1
            a = n * K.HA[dm]
            if a >= As - 1e-9:
                if best is None or a * 1.0 < best[3] - 1e-9: best = (n, dm, e, a)
                break
    return best

# ------------------------------------------------------------------ géométrie actuelle (rév. D)
FT0 = {kp(p): c for p, c in SM.FT.items()}
LR0 = {kp(r["p"]): r for r in SM.LR}
LAY = {kp(p): v for p, v in SM.LAY.items()}

# modifications de plan proposées (justifiées dans le rapport) : (Bx, By)
# rév. G : la semelle 3D était imposée pour la borne "poteaux indéformables" (896 kN de service) de P3 / T3 franchissant 5,85 m sans poteau 2D aux étages.
# rév. H (ossature classique, 2D continu, P3 / T3 sur cinq appuis) : cette borne n'a plus d'objet ; 3D est dimensionnée comme les autres, sur l'enveloppe descente / modèle 3D.
PLAN = {}
def geom(p):
    c = FT0[p]; bx, by = PLAN.get(p, (c["bx"], c["by"]))
    g = dict(bx=bx, by=by, ecc=c["ecc"], fy=c["fy"])
    g["fx"] = (bx / 2 if p[0] == 0.0 else 10.25 - bx / 2 if p[0] == 10.25 else c["fx"])
    if c["ecc"]: g.update(e=bx / 2 - A0 / 2, l=c["l"], pp=kp(c["pp"]), bs=LR0[p]["b"])
    return g

def strap_data(NsD):
    """facteurs de redressement et allègements recalculés avec les charges de calcul"""
    F = {}; RELIEF = {p: 0.0 for p in FT0}
    for p in FT0:
        g = geom(p)
        if not g["ecc"]: continue
        e, l = g["e"], g["l"]; F[p] = dict(e=e, l=l, fac=l / (l - e), pp=g["pp"])
        RELIEF[g["pp"]] += NsD[p] * e / (l - e)
    return F, RELIEF

def footing_check(p, bx, by, h, Ns, Nu, ecc, fac, Rc, bs=None):
    """vérification complète d'une semelle (méthode des moments / consoles), renvoie dict ou None si non réalisable"""
    R, Ru = Ns * fac, Nu * fac                       # MN (réaction amplifiée par le redressement)
    A = bx * by; ps, pu = R / A, Ru / A               # MPa (pression nette : poids semelle + terres ne fléchissent pas la semelle)
    sig = Rc * 1000 / A + q0(h) + QDAL
    out = dict(p=p, bx=bx, by=by, h=h, Ns=Ns, Nu=Nu, R=R, Ru=Ru, Rc=Rc, sig=sig, ecc=ecc)
    dirs = {}
    # sens porteurs : centrée → x et y en console depuis S1 (0,35 a de l'axe) ; excentrée → y en console de part et d'autre
    # de la longrine (largeur bs), x = répartition (la flexion dans le sens x est reprise par la longrine de redressement)
    spans = []
    if ecc:
        spans.append(("y", by / 2 - 0.35 * bs, bx, (by - bs) / 2))
    else:
        cx, cy = bx / 2 - 0.35 * A0, by / 2 - 0.35 * A0
        spans += [("x", cx, by, (bx - A0) / 2), ("y", cy, bx, (by - A0) / 2)]
    spans.sort(key=lambda s: -s[1])                  # plus grand moment au lit inférieur
    for i, (dname, c, W, face) in enumerate(spans):
        d = h - COVER - (0.010 if i == 0 else 0.028)
        Ms = ps * W * c * c / 2; Mu = pu * W * c * c / 2
        Au, mu = elu_As(Mu, W, d)
        if Au is None: return None
        As_s, sbc = els_As(Ms, W, d)
        Amin = max(0.23 * W * d * ft28 / fe * 1e4, 0.0008 * W * h * 1e4)
        As = max(Au, As_s, Amin)
        bars = choose_bars(As, W)
        if bars is None or sbc > SBC: return None
        Vu = pu * W * face; tau = Vu / (W * d)
        if tau > TAU_LIM: return None
        lav = c - COVER; ls = LS_PHI * bars[1] / 1000
        dirs[dname] = dict(c=c, W=W, d=d, Ms=Ms, Mu=Mu, mu=mu, As=As, Au=Au, As_s=As_s, Amin=Amin, bars=bars, sbc=sbc, Vu=Vu, tau=tau,
                           ls=ls, hook=ls > lav)
    if ecc:                                          # armatures de répartition // x : ≥ 1/4 des armatures principales (par m) et ≥ 0,08 %
        main = dirs["y"]; d = h - COVER - 0.028
        As = max(main["As"] / bx * by / 4, 0.0008 * by * h * 1e4)
        bars = choose_bars(As, by)
        dirs["x"] = dict(c=0, W=by, d=d, Ms=0, Mu=0, mu=0, As=As, Au=0, As_s=0, Amin=As, bars=bars, sbc=0, Vu=0, tau=0, ls=0, hook=False, rep=True)
    # poinçonnement BAEL A.5.2,42 : Qu ≤ 0,045 uc h fc28/γb, uc au feuillet moyen ; déduction de la réaction sous (a+h)(b+h)
    if ecc:     # poteau en rive (au droit du mitoyen) : contour sur 3 côtés
        uc = 2 * (A0 + h / 2) + (A0 + h); Ain = (A0 + h / 2) * (A0 + h)
    else:
        uc = 4 * (A0 + h); Ain = (A0 + h) ** 2
    Qu = max(0.0, Nu - pu * min(Ain, A)); Qlim = 0.045 * uc * h * fc28 / 1.5
    out.update(dirs=dirs, Qu=Qu, Qlim=Qlim, punch=Qu / Qlim)
    if Qu > Qlim: return None
    # poids d'acier et coût
    kg = 0.0
    for dn, dd in dirs.items():
        n, dm, e, a = dd["bars"]; L = (bx if dn == "x" else by) - 2 * COVER + (2 * 12 * dm / 1000 if dd["hook"] else 0)
        kg += n * L * KG[dm]
    out.update(kg=kg, V=A * h, cost=A * h * P_BETON + kg * P_ACIER)
    return out

K_W, RATIO_MAX = 40e3, 1.20          # critère de raideur (jugement de l'expert, pas une règle de code) : p max ≤ 1,20 p moy, K = 40 MN/m³
def wink_ratio(r, bs=None, hs=None, K_sol=K_W, mesh=0.10):
    bx, by, h, P = r["bx"], r["by"], r["h"], r["R"] * 1000
    if r["ecc"]:
        loads = [(0, bx, by / 2 - bs / 2, by / 2 + bs / 2, P)]; thick = [(0, bx, by / 2 - bs / 2, by / 2 + bs / 2, hs)]
    else:
        loads = [(bx / 2 - A0 / 2, bx / 2 + A0 / 2, by / 2 - A0 / 2, by / 2 + A0 / 2, P)]; thick = None
    pr = winkler_plate(bx, by, h, K_sol, loads, thick=thick, mesh=mesh)[0]
    return pr.max() / (P / (bx * by)), pr.max(), pr.min()

def optimise(hmin=0.40):
    NsD, NuD, SRC = {}, {}, {}
    for p in FT0:
        (g, q), src = design_GQ(p)
        NsD[p] = (g + q) / 1000; NuD[p] = (1.35 * g + 1.5 * q) / 1000; SRC[p] = src
    F, RELIEF = strap_data(NsD)
    res = {}
    for p, c in FT0.items():
        G = geom(p); ecc = G["ecc"]; fac = F[p]["fac"] if ecc else 1.0
        bs = G.get("bs"); bx, by = G["bx"], G["by"]
        Rc = NsD[p] * fac - (RELIEF[p] / 2 if not ecc else 0.0)     # même règle que semelles.py (50 % de l'allègement)
        best = None; changed = False
        for _ in range(10):                               # agrandissement éventuel si σ > σ̄ avec la charge enveloppe
            cands = []
            h = hmin
            while h <= max(c["h"], hmin) + 1e-9:
                r = footing_check(p, bx, by, round(h, 2), NsD[p], NuD[p], ecc, fac, Rc, bs)
                if r and r["sig"] <= SIGD + 1e-6: cands.append(r)
                h += 0.05
            if cands:
                hs = LR0[p]["h"] if ecc else None
                best = None
                for r in sorted(cands, key=lambda r: (round(r["cost"], -2), r["h"])):
                    ratio, pmx, pmn = wink_ratio(r, bs, hs)
                    r.update(wratio=ratio, wpmax=pmx, wpmin=pmn)
                    if ratio <= RATIO_MAX: best = r; break
                if best is None: best = max(cands, key=lambda r: r["h"])
                hmin_r = min(cands, key=lambda r: r["h"])
                hmin_r.update(dict(zip(("wratio", "wpmax", "wpmin"), wink_ratio(hmin_r, bs, hs))))
                break
            changed = True
            if ecc or (LAY[p][0] is not None and LAY[p][1] is None): by = round(by + 0.05, 2)
            else: bx = round(bx + 0.05, 2); by = round(by + 0.05, 2)
        hmin_ok = hmin_r
        changed = changed or p in PLAN
        fx = bx / 2 if p[0] == 0.0 else 10.25 - bx / 2 if p[0] == 10.25 else c["fx"]
        best.update(src=SRC[p], h0=c["h"], bx0=c["bx"], by0=c["by"], changed=changed, fac=fac, hmin_ok=hmin_ok["h"], hmin_cost=hmin_ok["cost"], hmin_V=hmin_ok["V"], hmin_kg=hmin_ok["kg"], hmin_ratio=hmin_ok["wratio"], fx=fx, fy=c["fy"],
                    e=F[p]["e"] if ecc else 0.0, l=F[p]["l"] if ecc else 0.0)
        res[p] = best
    return res, NsD, NuD, F, RELIEF

def clashes(res, gap=0.02):
    out = []
    box = lambda c: (c["fx"] - c["bx"] / 2, c["fx"] + c["bx"] / 2, c["fy"] - c["by"] / 2, c["fy"] + c["by"] / 2)
    for a, b in itertools.combinations(res, 2):
        A, B = box(res[a]), box(res[b])
        gx = max(B[0] - A[1], A[0] - B[1]); gy = max(B[2] - A[3], A[2] - B[3])
        if gx < gap - 1e-6 and gy < gap - 1e-6: out.append((a, b, round(gx, 3), round(gy, 3)))
    return out

def steel_before():
    """poids d'acier des nappes de la rév. D (barres de semelles.bars_n, longueur B − 2 enrobages, sans crochets)"""
    kg = 0.0
    for p, c in FT0.items():
        nx, dx = SM.bars_n(c["Asx"], c["by"]); ny, dy = SM.bars_n(c["Asy"], c["bx"])
        kg += nx * (c["bx"] - 0.10) * KG[dx] + ny * (c["by"] - 0.10) * KG[dy]
    return kg

# ------------------------------------------------------------------ plaque de Mindlin sur sol de Winkler (Q4, intégration 2×2)
def winkler_plate(bx, by, h, K_sol, loads, E=3700 * fc28 ** (1 / 3) * 1e3, nu=0.2, mesh=0.05, thick=None):
    """bx, by (m) ; K_sol (kN/m³) ; loads : liste (x0, x1, y0, y1, P_kN) répartis uniformément ;
       thick : liste (x0, x1, y0, y1, h_local) pour raidisseurs (longrine). Renvoie pressions nodales (kPa) et coordonnées."""
    nx, ny = max(2, round(bx / mesh)), max(2, round(by / mesh))
    xs, ys = np.linspace(0, bx, nx + 1), np.linspace(0, by, ny + 1)
    nn = (nx + 1) * (ny + 1); idx = lambda i, j: j * (nx + 1) + i
    Kg = np.zeros((3 * nn, 3 * nn)); F = np.zeros(3 * nn); kspr = np.zeros(nn)
    gp = [-1 / math.sqrt(3), 1 / math.sqrt(3)]
    for j in range(ny):
        for i in range(nx):
            x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
            a, b = (x1 - x0) / 2, (y1 - y0) / 2; xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
            he = h
            for (tx0, tx1, ty0, ty1, ht) in (thick or []):
                if tx0 <= xc <= tx1 and ty0 <= yc <= ty1: he = ht
            D = E * he ** 3 / (12 * (1 - nu ** 2)); Gs = 5 / 6 * E / (2 * (1 + nu)) * he
            Db = D * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
            ke = np.zeros((12, 12))
            for xi in gp:
                for eta in gp:
                    N = 0.25 * np.array([(1 - xi) * (1 - eta), (1 + xi) * (1 - eta), (1 + xi) * (1 + eta), (1 - xi) * (1 + eta)])
                    dNx = 0.25 * np.array([-(1 - eta), (1 - eta), (1 + eta), -(1 + eta)]) / a
                    dNy = 0.25 * np.array([-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]) / b
                    Bb = np.zeros((3, 12)); Bs = np.zeros((2, 12))
                    for k in range(4):     # dof : w, θx (= ∂w/∂x + γ), θy
                        Bb[0, 3 * k + 1] = dNx[k]; Bb[1, 3 * k + 2] = dNy[k]
                        Bb[2, 3 * k + 1] = dNy[k]; Bb[2, 3 * k + 2] = dNx[k]
                        Bs[0, 3 * k] = dNx[k]; Bs[0, 3 * k + 1] = -N[k]
                        Bs[1, 3 * k] = dNy[k]; Bs[1, 3 * k + 2] = -N[k]
                    ke += (Bb.T @ Db @ Bb + Gs * Bs.T @ Bs) * a * b
            nodes = [idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)]
            dofs = [3 * n + k for n in nodes for k in range(3)]
            Kg[np.ix_(dofs, dofs)] += ke
            for n in nodes: kspr[n] += K_sol * a * b
            for (lx0, lx1, ly0, ly1, P) in loads:
                ov = max(0, min(x1, lx1) - max(x0, lx0)) * max(0, min(y1, ly1) - max(y0, ly0))
                if ov > 0:
                    for n in nodes: F[3 * n] += P / ((lx1 - lx0) * (ly1 - ly0)) * ov / 4
    for n in range(nn): Kg[3 * n, 3 * n] += kspr[n]
    w = np.linalg.solve(Kg, F)[0::3]
    trib = kspr / K_sol
    p = K_sol * w                                      # kPa
    X, Y = np.meshgrid(xs, ys)
    return p, X.ravel(), Y.ravel(), trib

def plate_moment(p, X, Y, trib, axis, s1):
    """moment total (kN·m) dans la section S1 (coordonnée s1 selon axis) dû aux pressions du sol au-delà de S1 (côté positif)"""
    c = X if axis == "x" else Y
    m = c > s1 + 1e-9
    return float(np.sum(p[m] * trib[m] * (c[m] - s1)))

def winkler_cases(res):
    out = []
    for p, label in [((5.85, 7.74), "3D centrée"), ((10.25, 7.74), "5D excentrée + longrine"), ((0.0, 7.74), "1D excentrée + longrine")]:
        r = res[kp(p)]; bx, by = r["bx"], r["by"]
        P = r["R"] * 1000                               # kN (réaction de calcul ELS, hors poids propre)
        for Ks, h in ((20e3, r["h"]), (60e3, r["h"]), (60e3, r["h0"])):
            if not r["ecc"]:
                loads = [(bx / 2 - A0 / 2, bx / 2 + A0 / 2, by / 2 - A0 / 2, by / 2 + A0 / 2, P)]; thick = None
                s1 = by / 2 + 0.35 * A0
            else:
                lr = LR0[kp(p)]; bs = lr["b"]
                # longrine (raidisseur de hauteur lr['h']) sur toute la longueur bx, au droit du poteau ; charge R répartie le long de la longrine
                loads = [(0, bx, by / 2 - bs / 2, by / 2 + bs / 2, P)]; thick = [(0, bx, by / 2 - bs / 2, by / 2 + bs / 2, lr["h"])]
                s1 = by / 2 + 0.35 * bs
            pr, X, Y, tr = winkler_plate(bx, by, h, Ks, loads, thick=thick)
            M_w = plate_moment(pr, X, Y, tr, "y", s1)
            M_u = P / (bx * by) * bx * (by - s1) ** 2 / 2
            out.append(dict(p=kp(p), label=label, K=Ks / 1e3, h=h, pmax=pr.max(), pmin=pr.min(), pmoy=P / (bx * by),
                            M_w=M_w, M_unif=M_u, edge=float(pr[np.isclose(Y, 0)].mean())))
    return out

# ------------------------------------------------------------------ audit de la descente : variantes (ré-exécution de la chaîne strcalc → fondverif → semiso)
def takedown_variant(k=1.10, tanks_total=True, g20_sides=True, qter=1.5, wfac=6.0):
    src = open("/home/user/habdne/adrar/strcalc.py").read().split('if __name__ == "__main__":')[0]
    src = src.replace("h=0.40, k=1.10)", f"h=0.40, k={k})")
    src = src.replace("Q_HAB, Q_TER, Q_ESC = 1.5, 1.5, 2.5", f"Q_HAB, Q_TER, Q_ESC = 1.5, {qter}, 2.5")
    src = src.replace("W_FAC = 6.0", f"W_FAC = {wfac}")
    if not tanks_total: src = src.replace("G += 60 / 5.85", "G += 60 / 10.25")
    if not g20_sides:
        src = src.replace("row_load(3.00, 4.74, G_ET20, Q_HAB)", "row_load(3.00, 4.74, (G_ET16 * 3.00 + G_ET20 * 4.74) / 7.74, Q_HAB)")
        src = src.replace("row_load(4.20, 4.74, G_ET20, Q_HAB)", "row_load(4.20, 4.74, (G_ET16 * 4.20 + G_ET20 * 4.74) / 8.94, Q_HAB)")
        src = src.replace("row_load(4.20, 4.74, G_TER20, Q_TER)", "row_load(4.20, 4.74, (G_TER16 * 4.20 + G_TER20 * 4.74) / 8.94, Q_TER)")
    mod = types.ModuleType("strcalc"); old = sys.modules.get("strcalc")
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, "strcalc_var", "exec"), mod.__dict__)
        sys.modules["strcalc"] = mod
        ns = {}
        try: exec(S._src, ns)
        finally:
            if old is not None: sys.modules["strcalc"] = old
    N = ns["N"]
    return sum(v[0] for v in N.values()), sum(v[1] for v in N.values())

def degression():
    """DTR B.C 2.2 — dégression des Q : sous 3 étages + terrasse, Q0 + 0,90 (Q1 + Q2 + Q3). Effet sur ΣQ."""
    g, q_all = takedown_variant()
    _, q_terr = takedown_variant(qter=1.5) ; _, q_noter = takedown_variant(qter=0.0)
    q_t = q_all - q_noter                         # part terrasse
    return q_all, q_t, -0.10 * (q_all - q_t)

def label(p): return EF.label(p)

if __name__ == "__main__":
    res, NsD, NuD, F, RELIEF = optimise()
    V0 = sum(c["bx"] * c["by"] * c["h"] for c in FT0.values()); V1 = sum(r["V"] for r in res.values())
    kg0 = steel_before(); kg1 = sum(r["kg"] for r in res.values())
    print(f"τlim = {TAU_LIM:.3f} MPa ; ls = {LS_PHI:.1f} Φ ; σs = {SIGS:.1f} MPa\n")
    hdr = (f"{'pot':4} {'Bx×By':11} {'h0':>5} {'→h':>5} {'hmin':>5} {'Ns':>5} {'src':>8} {'R':>5} {'σ':>6} {'pW/p':>4} | {'dir':3} {'c':>5} {'d':>5} {'Mser':>6} {'As':>6} "
           f"{'barres':16} {'σbc':>5} {'τu':>5} {'crochet':7} | {'Qu/Qlim':>7} {'kg':>5}")
    print(hdr)
    for p in sorted(res, key=lambda k: (k[1], k[0])):
        r = res[p]; first = True
        for dn in ("x", "y"):
            d = r["dirs"][dn]; n, dm, e, a = d["bars"]
            pre = (f"{label(p):4} {r['bx']:.2f}×{r['by']:.2f} {r['h0']:5.2f} {r['h']:5.2f} {r['hmin_ok']:5.2f} {r['Ns']*1000:5.0f} {r['src']:>8} {r['R']*1000:5.0f} {r['sig']:6.1f}"
                   if first else " " * 63)
            print(pre + (f" {r['wratio']:4.2f}" if first else "     ") + f" | {dn:3} {d['c']:5.2f} {d['d']:5.3f} {d['Ms']*1000:6.1f} {d['As']:6.1f} {f'{n}HA{dm} e={int(e*1000)/10:g}':16} {d['sbc']:5.1f} {d['tau']:5.2f} "
                  f"{('oui' if d['hook'] else 'non') if not d.get('rep') else 'répart.':7}" + (f" | {r['punch']:7.2f} {r['kg']:5.0f}" if first else "")
                  + ("  *plan modifié*" if first and r["changed"] else ""))
            first = False
    Vmin = sum(r["hmin_V"] for r in res.values()); kgmin = sum(r["hmin_kg"] for r in res.values())
    print("h minimal réglementaire (sans critère de raideur) :", {label(p): r["hmin_ok"] for p, r in sorted(res.items(), key=lambda k: (k[0][1], k[0][0]))})
    print(f"  → béton {Vmin:.1f} m³, acier {kgmin:.0f} kg ; rapports p max/p moy (K = 40) :", {label(p): round(r["hmin_ratio"], 2) for p, r in res.items()})
    print(f"\nbéton semelles : rév. D {V0:.1f} m³ → proposé {V1:.1f} m³ ({100*(V1/V0-1):+.0f} %) ; acier nappes : {kg0:.0f} kg → {kg1:.0f} kg")
    print("chevauchements (jeu 2 cm) :", clashes(res))
    print("\n# Longrines de redressement avec charges de calcul (contrôle de l'As fourni)")
    for p, r in LR0.items():
        Ns = NsD[p]; Nu = NuD[p]; e = F[p]["e"]; d = r["h"] - (0.08 if len(r["sup"]) > 1 else 0.065)
        Ms, Mu = Ns * e, Nu * e
        Areq = max(els_As(Ms, r["b"], d)[0], elu_As(Mu, r["b"], d)[0])
        Aprov = sum(n * K.HA[dm] for n, dm in r["sup"])
        print(f"LR {label(p)} e {e:.3f} (rév. D {r['e']:.3f}) d {d:.3f} {int(r['b']*100)}×{int(r['h']*100)} Mser {Ms*1000:.0f} kN·m As req {Areq:.1f} cm² (ELS exact) / fourni {Aprov:.1f} cm² {'OK' if Aprov >= Areq else 'INSUFFISANT'}")
    print("\n# Équilibre des semelles partenaires (G seules) : 0,9 (G_partenaire + W) ≥ 1,1 × allègement")
    for p, f in F.items():
        pp = f["pp"]
        Gp = max(TD[p][0], RUNS["A_fixed"][p][0], RUNS["A_staged"][p][0])
        Gpp = min(TD[pp][0], RUNS["A_fixed"][pp][0], RUNS["A_staged"][pp][0])
        rel = Gp * f["e"] / (f["l"] - f["e"]); W = res[pp]["bx"] * res[pp]["by"] * q0(res[pp]["h"])
        print(f"{label(p):4} → {label(pp):4} allègement {rel:5.0f} kN ; 0,9(G+W) = {0.9*(Gpp+W):5.0f} ≥ 1,1×all. = {1.1*rel:5.0f} : {'OK' if 0.9*(Gpp+W) >= 1.1*rel else 'NON'}")
    print("\n# Plaque sur sol de Winkler (Mindlin Q4) — hauteurs proposées")
    for w in winkler_cases(res):
        print(f"{w['label']:26} h {w['h']:.2f} K {w['K']:.0f} MN/m³ : p moy {w['pmoy']:.0f} kPa, p max {w['pmax']:.0f}, p min {w['pmin']:.0f}, bord {w['edge']:.0f} ; "
              f"M(S1) Winkler {w['M_w']:.0f} kN·m vs uniforme {w['M_unif']:.0f} kN·m ({100*(w['M_w']/w['M_unif']-1):+.0f} %)")
    print("\n# Audit de la descente (ΣG, ΣQ en kN)")
    base = takedown_variant()
    for nm, kw in [("référence (semiso)", {}), ("k = 1,00 (pas de ×1,10)", dict(k=1.0)), ("réservoirs 60 kN (pas 105)", dict(tanks_total=False)),
                   ("16+4 côté 3,00/4,20 de NC/P2/T2", dict(g20_sides=False)), ("terrasse inaccessible Q = 1,0", dict(qter=1.0)),
                   ("façade 5,1 kN/ml (30 % d'ouvertures)", dict(wfac=5.1)),
                   ("cumul k + réservoirs + 16+4", dict(k=1.0, tanks_total=False, g20_sides=False))]:
        g, q = takedown_variant(**kw)
        print(f"{nm:38} ΣG {g:7.0f} ΣQ {q:6.0f} ΣN {g+q:7.0f}  Δ {g+q-sum(base):+6.0f} kN ({100*((g+q)/sum(base)-1):+.1f} %)")
    qa, qt, dq = degression()
    print(f"dégression des Q (DTR B.C 2.2) : ΣQ {qa:.0f} dont terrasse {qt:.0f} → ΔQ = {dq:+.0f} kN ({100*dq/sum(base):+.1f} % de ΣN)")
