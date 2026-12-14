# STR-01 rév. B — Radier général nervuré : calcul (méthode du radier rigide, nervures en poutres continues renversées)
# et planche d'exécution. BAEL 91 mod. 99 / CBA 93, fissuration préjudiciable.
import io, contextlib, math
with contextlib.redirect_stdout(io.StringIO()):
    import fondverif as V
K = V.K
# ------------------------------------------------------------------ données
LX, LY = 10.25, 12.0
HR, HN, BN = 0.40, 1.20, 0.50                  # dalle, hauteur totale nervure, largeur nervure
D_N = HN - 0.05; D_D = HR - 0.05
TOT_S = sum(sum(v) for v in V.N.values()) / 1000
TOT_U = sum(1.35 * v[0] + 1.5 * v[1] for v in V.N.values()) / 1000
XR = sum(k[0] * sum(v) for k, v in V.N.items()) / 1000 / TOT_S
YR = sum(k[1] * sum(v) for k, v in V.N.items()) / 1000 / TOT_S
EX_, EY_ = XR - LX / 2, YR - LY / 2
KEXC = 6 * abs(EX_) / LX + 6 * abs(EY_) / LY
NERV_L = 5 * 12 + 4.26 + 4 * 10.25 + 1.55          # longueur des nervures (m)
G0 = (LX * LY * HR + NERV_L * BN * (HN - HR)) * 25 / 1000      # radier + nervures (MN)
SIG_MOY = (TOT_S + G0 + LX * LY * (0.10 * 22 + 0.80 * 18 * 0.9) / 1000) / (LX * LY)   # + dallage et remblai entre nervures
SIG_MAX = SIG_MOY * (1 + KEXC); SIG_MIN = SIG_MOY * (1 - KEXC)
# pression nette de calcul (réaction due aux poteaux seuls), valeur au quart : σ(3/4) = σm (1 + k/2)
QU = TOT_U / (LX * LY) * (1 + KEXC / 2) * 1000        # kPa
QS = TOT_S / (LX * LY) * (1 + KEXC / 2) * 1000
RS = QS / QU

# ------------------------------------------------------------------ dalle (panneaux sur 4 côtés, BAEL A.8.2,41)
def panneau(lx, ly, rive=True):
    lx, ly = min(lx, ly), max(lx, ly); al = lx / ly
    mux = 1 / (8 * (1 + 2.4 * al ** 3)); muy = max(al ** 3 * (1.9 - 0.9 * al), 0.25)
    M0x = mux * QU * lx * lx; M0y = muy * M0x
    kt = 0.85 if rive else 0.75
    return dict(lx=lx, ly=ly, al=al, Mtx=kt * M0x, Mty=kt * M0y, Ma=0.5 * M0x)
def As_dalle(Mu):   # kN·m/m → cm²/m (max ELU / ELS FP / minimum)
    a_elu, _ = K.flexion(Mu / 1000, 1.0, HR, D_D)
    a_els = Mu * RS / 1000 / (0.9 * D_D * K.sig_s_FP) * 1e4
    return max(a_elu, a_els, 0.23 * D_D * K.ft28 / K.fe * 1e4)
PAN = panneau(3.00, 4.74)            # panneau le plus défavorable (1-2 / C-D), de rive
DALLE = dict(Atx=As_dalle(PAN["Mtx"]), Aty=As_dalle(PAN["Mty"]), Aa=As_dalle(PAN["Ma"]))

# ------------------------------------------------------------------ nervures : charges équivalentes des panneaux
XL = [0, 3.0, 5.85, 8.70, 10.25]; YL = [0, 3.0, 7.74, 12.0]
PANELS = []
for i in range(4):
    for j in range(3):
        x0, x1, y0, y1 = XL[i], XL[i + 1], YL[j], YL[j + 1]
        if i == 3 and j == 1: PANELS += [(x0, x1, 3.0, 4.77), (x0, x1, 4.77, 7.74)]; continue
        if i == 2 and j == 2: PANELS += [(5.85, 7.60, y0, y1), (7.60, 8.70, y0, y1)]; continue
        PANELS.append((x0, x1, y0, y1))
def eq_loads(p):
    """charges équivalentes (kN/m, ELU) transmises par un panneau à ses 4 nervures : (moment, effort tranchant)"""
    x0, x1, y0, y1 = p; a, b = x1 - x0, y1 - y0; lx = min(a, b); al = lx / max(a, b)
    tri = (QU * lx / 3, QU * lx / 4); trap = (QU * lx / 2 * (1 - al * al / 3), QU * lx / 2 * (1 - al / 2))
    if abs(a - b) < 1e-6: trap = tri
    # côtés parallèles à x (longueur a) et à y (longueur b)
    sx = trap if a >= b else tri; sy = trap if b > a else tri
    return [("x", y0, x0, x1, sx), ("x", y1, x0, x1, sx), ("y", x0, y0, y1, sy), ("y", x1, y0, y1, sy)]
NERV = {   # nom : (direction, position, appuis = poteaux le long de la nervure)
    "NB": ("x", 0.0, [0, 3.0, 5.85, 8.70, 10.25]), "NC": ("x", 3.0, [0, 3.0, 5.85, 8.70, 10.25]),
    "NC′": ("x", 4.77, [8.70, 10.25]), "ND": ("x", 7.74, [0, 3.0, 5.85, 8.70, 10.25]),
    "NE": ("x", 12.0, [0, 3.0, 5.85, 7.60, 8.70, 10.25]),
    "N1": ("y", 0.0, [0, 3.0, 7.74, 12.0]), "N2": ("y", 3.0, [0, 3.0, 7.74, 12.0]), "N3": ("y", 5.85, [0, 3.0, 7.74, 12.0]),
    "N4′": ("y", 7.60, [7.74, 12.0]), "N4": ("y", 8.70, [0, 3.0, 4.77, 7.74, 12.0]), "N5": ("y", 10.25, [0, 3.0, 4.77, 7.74, 12.0])}
def span_load(dirn, pos, a, b):
    qm = qv = 0.0
    for p in PANELS:
        for (d, ps, s0, s1, (m, v)) in eq_loads(p):
            if d == dirn and abs(ps - pos) < 1e-6 and s0 <= a + 1e-6 and s1 >= b - 1e-6: qm += m; qv += v
    pp = 1.35 * 25 * BN * (HN - HR) * 0        # poids propre équilibré directement par le sol
    return qm, qv
def beam_fem(xs, q, P=()):
    """poutre continue sur appuis simples aux abscisses xs, charge uniforme q[i] par travée (kN/m) et charges
    ponctuelles P = [(x, F)] ; méthode des déplacements (Euler-Bernoulli, EI = 1).
    Retourne (moment max d'un signe, moment max de l'autre signe, effort tranchant max)."""
    import numpy as np
    nodes = sorted(set([round(x, 4) for x in xs] + [round(p[0], 4) for p in P]))
    n = len(nodes); Kg = np.zeros((2 * n, 2 * n)); F = np.zeros(2 * n)
    def qat(xm):
        for i in range(len(xs) - 1):
            if xs[i] - 1e-6 <= xm <= xs[i + 1] + 1e-6: return q[i]
    els = []
    for e in range(n - 1):
        x0, x1 = nodes[e], nodes[e + 1]; l = x1 - x0; w = qat((x0 + x1) / 2)
        k = np.array([[12, 6 * l, -12, 6 * l], [6 * l, 4 * l * l, -6 * l, 2 * l * l], [-12, -6 * l, 12, -6 * l], [6 * l, 2 * l * l, -6 * l, 4 * l * l]]) / l ** 3
        fe = np.array([w * l / 2, w * l * l / 12, w * l / 2, -w * l * l / 12])
        idx = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        for a in range(4):
            F[idx[a]] += fe[a]
            for b_ in range(4): Kg[idx[a], idx[b_]] += k[a, b_]
        els.append((x0, x1, l, w, k, fe, idx))
    for (xp, Fp) in P: F[2 * nodes.index(round(xp, 4))] += Fp
    fixed = [2 * nodes.index(round(x, 4)) for x in xs]
    free = [i for i in range(2 * n) if i not in fixed]
    u = np.zeros(2 * n); u[free] = np.linalg.solve(Kg[np.ix_(free, free)], F[free])
    Mpos = Mneg = Vmax = 0.0
    for (x0, x1, l, w, k, fe, idx) in els:
        f = k @ u[idx] - fe                       # efforts d'extrémité (convention : V, M à gauche ; V, M à droite)
        V0, M0 = f[0], f[1]
        for t in np.linspace(0, l, 41):
            M = M0 - V0 * t - w * t * t / 2          # > 0 : travée (fibre côté opposé à la charge tendue)
            Mpos = max(Mpos, M); Mneg = min(Mneg, M)
        Vmax = max(Vmax, abs(V0), abs(V0 + w * l))
    return Mpos, -Mneg, Vmax
def bars_n(As, dias=(16, 20, 25), nmax=8):
    best = None
    for dm in dias:
        n = max(3, math.ceil(As / K.HA[dm]))
        if n <= nmax and (best is None or n * K.HA[dm] < best[2]): best = (n, dm, n * K.HA[dm])
    return best
def As_nerv(Mu):    # kN·m → cm² ; max(ELU, ELS FP, minimum)
    a_elu, mu = K.flexion(Mu / 1000, BN, HN, D_N)
    a_els = Mu * RS / 1000 / (0.9 * D_N * K.sig_s_FP) * 1e4
    return max(a_elu, a_els, 0.23 * BN * D_N * K.ft28 / K.fe * 1e4)
RES = {}
FIL = (4, 16)                                                      # filants haut et bas : 4HA16
def renfort(As):
    extra = As - FIL[0] * K.HA[FIL[1]]
    if extra <= 0: return None
    for dm in (16, 20, 25):
        n = math.ceil(extra / K.HA[dm])
        if n <= 4: return (n, dm, n * K.HA[dm])
    return (math.ceil(extra / K.HA[25]), 25, 0)
ORDER = ["N4′", "NB", "NC", "NC′", "ND", "NE", "N1", "N2", "N3", "N4", "N5"]   # N4′ d'abord : sa réaction charge ND
PT = {}
for nm in ORDER:
    dirn, pos, sup = NERV[nm]
    L = [b - a for a, b in zip(sup, sup[1:])]
    qm, qv = [], []
    for a, b in zip(sup, sup[1:]):
        m, v = span_load(dirn, pos, a, b); qm.append(m); qv.append(v)
    P = PT.get(nm, [])
    Mup, Mdn, _ = beam_fem(sup, qm, P); _, _, Vu = beam_fem(sup, qv, P)
    # charge vers le haut (réaction du sol) : moment « positif » ici = travée (fibre supérieure tendue), « négatif » = appuis (fibre inférieure tendue)
    Mt_max, Ma_max = Mup, Mdn
    if nm == "N4′": PT["ND"] = [(7.60, qv[0] * L[0] / 2)]          # N4′ appuie sur ND : réaction dans le sens de la charge du sol
    At = As_nerv(Mt_max); Aa = As_nerv(max(Ma_max, 0.15 * Mt_max))
    tau = Vu / 1000 / (BN * D_N)
    Atr = 4 * K.HA[10]                                          # 1 cadre + 1 étrier HA10
    st = Atr * 1e-4 * 0.9 * K.fe / 1.15 / (BN * max(tau - 0.3 * K.ft28, 1e-6))
    st = int(min(st, 0.9 * D_N, 0.20 if tau > 0.6 else 0.25) * 100 // 5 * 5)
    RES[nm] = dict(dir=dirn, pos=pos, sup=sup, L=L, q=qm, Mt=Mt_max, Ma=Ma_max, Vu=Vu, tau=tau, At=At, Aa=Aa,
                   rt=renfort(At), ra=renfort(Aa), st=st)
RES = {k: RES[k] for k in ["NB", "NC", "NC′", "ND", "NE", "N1", "N2", "N3", "N4′", "N4", "N5"]}
APEAU = 3.0 * HN                       # armatures de peau : 3 cm²/m de parement (BAEL A.8.3)
VOL = LX * LY * HR + (NERV_L * BN - 26 * BN * BN) * (HN - HR)

if __name__ == "__main__":
    print(f"ΣNs {TOT_S:.2f} ΣNu {TOT_U:.2f} MN ; résultante ({XR:.2f}, {YR:.2f}) ; k = {KEXC:.3f}")
    print(f"G radier {G0:.2f} MN ; σmoy {SIG_MOY:.3f} σmax {SIG_MAX:.3f} σmin {SIG_MIN:.3f} MPa ; qu(3/4) {QU:.1f} qs {QS:.1f} kPa")
    print("panneau", {k: round(v, 3) for k, v in PAN.items()}, "dalle As", {k: round(v, 2) for k, v in DALLE.items()})
    for nm, r in RES.items():
        print(f"{nm:4} L={r['L']} q={[round(x) for x in r['q']]} Mt={r['Mt']:.0f} Ma={r['Ma']:.0f} kNm Vu={r['Vu']:.0f} τ={r['tau']:.2f} "
              f"At={r['At']:.1f} renf {r['rt']} Aa={r['Aa']:.1f} renf {r['ra']} st={r['st']}")
    print(f"béton radier ≈ {VOL:.1f} m³")
