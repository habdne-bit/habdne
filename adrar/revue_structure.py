# Revue d'ensemble des éléments de la structure (BAEL 91 mod. 99 / CBA 93), hors fondations (STR-01 rév. H) et poteaux (poteaux_verif.py).
# Les sections et aciers vérifiés sont ceux des planches STR-02 à STR-05 (calculés par strcalc.py).
# Méthode : pour chaque poutre continue, analyse élastique sur appuis simples avec chargement alterné des Q (BAEL B.6.2 : la méthode
# forfaitaire ne s'applique pas, les portées voisines sortant du rapport 0,8 – 1,25) ; ELU (moments, effort tranchant, armatures d'âme),
# ELS (σbc ≤ 0,6 fc28 en fissuration peu préjudiciable), flèche (B.6.5,1, sinon calcul B.6.5,2 avec Ifi / Ifv).
import math, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import strcalc as K
fc28, fe, ft28 = K.fc28, K.fe, K.ft28
fbu, fsu = K.fbu, K.fsu
Ei = 11000 * fc28 ** (1 / 3); Ev = 3700 * fc28 ** (1 / 3)
HA = dict(K.HA); HA[6] = 0.283; HA[5] = 0.196
SBC = 0.6 * fc28; TAU_LIM = min(0.2 * fc28 / 1.5, 5.0)

# ------------------------------------------------------------------ poutre continue (méthode des rotations, appuis indéformables)
def cont(spans, w):
    """moments sur appuis (kN·m, négatifs = fibre supérieure tendue) d'une poutre continue, w[i] = charge uniforme de la travée i (kN/m)"""
    n = len(spans) + 1
    import numpy as np
    Kg = np.zeros((n, n)); F = np.zeros(n)
    for i, (L, q) in enumerate(zip(spans, w)):
        k = 2 / L
        Kg[i, i] += 2 * k; Kg[i, i + 1] += k; Kg[i + 1, i] += k; Kg[i + 1, i + 1] += 2 * k
        F[i] += q * L * L / 12; F[i + 1] -= q * L * L / 12
    th = np.linalg.solve(Kg, F)
    M = [0.0] * n
    for i, (L, q) in enumerate(zip(spans, w)):
        k = 2 / L
        Mi = k * (2 * th[i] + th[i + 1]) - q * L * L / 12        # moment d'extrémité gauche (convention rotation)
        Mj = k * (th[i] + 2 * th[i + 1]) + q * L * L / 12
        if i == 0: M[0] = Mi
        M[i + 1] = -Mj if i + 1 < n else M[i + 1]
    # extrémités : appuis simples → rotation libre ; on impose M = 0 en résolvant avec θ libres aux extrémités (déjà inclus : nœuds libres)
    M[0] = 0.0; M[-1] = 0.0
    return M
def envelope(spans, g, q, fg=1.35, fq=1.5):
    """enveloppe (chargement alterné de q) : moments en travée max, moments sur appuis min, efforts tranchants max"""
    import itertools
    n = len(spans); best_t = [0.0] * n; best_a = [0.0] * (n + 1); best_v = [0.0] * n; best_t0 = [0.0] * n
    pats = set()
    for k in range(2 ** n): pats.add(tuple((k >> i) & 1 for i in range(n)))
    for pat in pats:
        w = [fg * g[i] + fq * q[i] * pat[i] for i in range(n)]
        M = cont(spans, w)
        for i, L in enumerate(spans):
            Ml, Mr = M[i], M[i + 1]
            # moment max en travée
            V0 = w[i] * L / 2 + (Mr - Ml) / L
            x = min(max(V0 / w[i], 0), L) if w[i] > 0 else L / 2
            Mt = Ml + V0 * x - w[i] * x * x / 2
            best_t[i] = max(best_t[i], Mt); best_t0[i] = w[i] * L * L / 8 if pat == tuple([1] * n) else best_t0[i]
            best_v[i] = max(best_v[i], abs(V0), abs(V0 - w[i] * L))
        for j in range(n + 1): best_a[j] = min(best_a[j], M[j])
    return best_t, best_a, best_v

# ------------------------------------------------------------------ méthode de Caquot minorée (BAEL annexe E.2) : planchers à charge d'exploitation modérée
def caquot(spans, g, q, fg=1.35, fq=1.5, rive=0.15):
    """moments en travée max, moments sur appuis (≤ 0), efforts tranchants max ; G minoré à 2/3 pour les moments sur appuis"""
    n = len(spans)
    lp = [L if i in (0, n - 1) else 0.8 * L for i, L in enumerate(spans)]
    def Msup(j, wl, wr):
        if j == 0 or j == n: return 0.0
        a, b = lp[j - 1], lp[j]
        return -(wl * a ** 3 + wr * b ** 3) / (8.5 * (a + b))
    full = [fg * 2 / 3 * g[i] + fq * q[i] for i in range(n)]
    empty = [fg * 2 / 3 * g[i] for i in range(n)]
    Ma = [Msup(j, full[j - 1] if j > 0 else 0, full[j] if j < n else 0) for j in range(n + 1)]
    M0 = [(fg * g[i] + fq * q[i]) * L * L / 8 for i, L in enumerate(spans)]
    Ma[0] = -rive * M0[0]; Ma[n] = -rive * M0[-1]
    Mt, V = [], []
    for i, L in enumerate(spans):
        # travée i chargée, voisines déchargées
        wl = Msup(i, empty[i - 1] if i > 0 else 0, full[i]); wr = Msup(i + 1, full[i], empty[i + 1] if i + 1 < n else 0)
        if i == 0: wl = 0.0
        if i == n - 1: wr = 0.0
        w = fg * g[i] + fq * q[i]
        best = 0.0
        for k in range(101):
            x = L * k / 100; m = w * x * (L - x) / 2 + wl * (1 - x / L) + wr * x / L; best = max(best, m)
        Mt.append(best)
        V.append(max(abs(w * L / 2 + (Ma[i + 1] - Ma[i]) / L), abs(-w * L / 2 + (Ma[i + 1] - Ma[i]) / L)) * 1.0)
    return Mt, Ma, V

# ------------------------------------------------------------------ sections
def Mu_lim_As(As, b, d, bt=None, h0=None):
    """moment résistant ELU (kN·m) d'une section rectangulaire (ou en T, table b, âme bt) avec As tendu (cm²)"""
    A = As * 1e-4
    if bt is not None and A * fsu <= 0.8 * h0 * b * fbu:       # axe neutre dans la table
        y = A * fsu / (0.8 * b * fbu); return A * fsu * (d - 0.4 * y) * 1000
    if bt is not None:
        bw = bt
        Ft = (b - bw) * h0 * fbu; y = (A * fsu - Ft) / (0.8 * bw * fbu)
        return (Ft * (d - h0 / 2) + 0.8 * bw * y * fbu * (d - 0.4 * y)) * 1000
    y = A * fsu / (0.8 * b * fbu)
    if y > 0.617 * d:                                          # au-delà du pivot B / acier non plastifié → limite μl
        return 0.392 * b * d * d * fbu * 1000
    return A * fsu * (d - 0.4 * y) * 1000
def sigma_bc(Ms, As, b, d, n=15):
    """contrainte max du béton (MPa) sous Ms (kN·m), section rectangulaire fissurée"""
    A = As * 1e-4; Ms = Ms / 1000
    y = (-n * A + math.sqrt((n * A) ** 2 + 2 * b * n * A * d)) / b
    I = b * y ** 3 / 3 + n * A * (d - y) ** 2
    return Ms * y / I
def fleche(L, b, h, d, As, Mg, Mp, b0=None, h0=None, Mj=0.0):
    """flèche totale nuisible Δft = fgv − fji + fpi − fgi (m) selon BAEL B.6.5,2, section rectangulaire ou en T ; admissible L/500 (L ≤ 5 m).
    Mj : moment sous les charges permanentes appliquées avant la pose des cloisons (j) ; Mj = 0 → fji = 0 (sécuritaire)."""
    A = As * 1e-4; bw = b0 or b
    # inertie homogénéisée non fissurée I0 (n = 15)
    if b0:
        a1 = b * h0; a2 = bw * (h - h0); yg = (a1 * h0 / 2 + a2 * (h0 + (h - h0) / 2) + 15 * A * d) / (a1 + a2 + 15 * A)
        I0 = b * h0 ** 3 / 12 + a1 * (yg - h0 / 2) ** 2 + bw * (h - h0) ** 3 / 12 + a2 * (h0 + (h - h0) / 2 - yg) ** 2 + 15 * A * (d - yg) ** 2
    else:
        yg = (b * h * h / 2 + 15 * A * d) / (b * h + 15 * A)
        I0 = b * h ** 3 / 3 - b * h * h * yg + b * h * yg ** 2 + 15 * A * (d - yg) ** 2
        I0 = b * yg ** 3 / 3 + b * (h - yg) ** 3 / 3 + 15 * A * (d - yg) ** 2
    rho = A / (bw * d)
    lam_i = 0.05 * ft28 / ((2 + 3 * bw / b) * rho); lam_v = 0.4 * lam_i
    def ss(M):                                                 # contrainte d'acier sous M (kN·m)
        y = (-15 * A + math.sqrt((15 * A) ** 2 + 2 * b * 15 * A * d)) / b
        I = b * y ** 3 / 3 + 15 * A * (d - y) ** 2
        return 15 * M / 1000 * (d - y) / I
    def mu(M):
        s = ss(M); return max(0.0, 1 - 1.75 * ft28 / (4 * rho * s + ft28))
    def f(M, E, lam):
        I = 1.1 * I0 / (1 + lam * mu(M)); return M / 1000 * L * L / (10 * E * I)
    fgv = f(Mg, Ev, lam_v); fgi = f(Mg, Ei, lam_i); fpi = f(Mp, Ei, lam_i); fji = f(Mj, Ei, lam_i) if Mj > 0 else 0.0
    return fgv - fji + fpi - fgi, (L / 500 if L <= 5 else 0.005 + L / 1000)

def bars_area(lst): return sum(n * HA[d] for n, d in lst)
def bstr(lst): return " + ".join(f"{n}HA{d}" for n, d in lst)

# ------------------------------------------------------------------ 1. poutres principales (sens x) et chaînages
RES = {"poutres": [], "poutrelles": [], "autres": [], "escaliers": []}
YNAMES = [p[0] for p in K.PS_DEF] + ["CH"]
def check_beam(bm, gser, qser, rive_frac=0.15):
    b, h, spans = bm["b"], bm["h"], bm["spans"]; d = 0.9 * h
    n = len(spans)
    gt, ga, gv = caquot(spans, [gser] * n, [qser] * n, rive=rive_frac)
    st_, sa_, _ = caquot(spans, [gser] * n, [qser] * n, 1.0, 1.0, rive=rive_frac)
    ge, gae, _ = envelope(spans, [gser] * n, [qser] * n)      # analyse élastique (pour information)
    Mt = max(gt); Ma = -min(ga); Vu = max(gv)
    M0max = max((1.35 * gser + 1.5 * qser) * L * L / 8 for L in spans)
    Ma = max(Ma, rive_frac * M0max)
    # rév. E : moments de portique du modèle 3D (poutres_portique.json) — gravité de portique + vent RNV 2013 + P-Δ
    fr = K.FR.get(bm["name"]); Mi = 0.0; Ma_g = Ma; Mt_g = Mt
    if fr:
        if bm["name"] in YNAMES:                    # poutres y : bande de plancher (Caquot) + moments de portique complets
            Ma = Ma + fr["a_hog"]; Mt = Mt + fr["t_sag"]
        else:                                        # poutres x : gravité par Caquot ; combinaison avec vent 1,35 G + 1,0 Q + 1,5 W
            _, ga_w, _ = caquot(spans, [gser] * n, [qser] * n, 1.35, 1.0, rive=rive_frac)
            Ma = max(Ma, max(-min(ga_w), rive_frac * M0max) + fr["dW"])
        Mi = fr["a_sag"]                             # inversion sur appui (fibre inférieure tendue)
    inf = [bm["inf"][:2]]; sup = [bm["sup"][:2]]
    Ai = bars_area(inf); As_ = bars_area(sup)
    Mri = Mu_lim_As(Ai, b, d); Mrs = Mu_lim_As(As_, b, d)
    Mts = max(st_); Mas = max(-min(sa_), rive_frac * max((gser + qser) * L * L / 8 for L in spans))
    sbt = sigma_bc(Mts, Ai, b, d); sba = sigma_bc(Mas, As_, b, d)
    tau = Vu / 1000 / (b * d)
    At = (2.01 if "étrier" in bm["trans"] else 1.005)
    st_req = At * 1e-4 * 0.9 * fe / 1.15 / (b * max(tau - 0.3 * ft28, 1e-9))
    st_ok = bm["st"] / 100 <= min(st_req, 0.9 * d, 0.40, At * 1e-4 * fe / (0.4 * b)) + 1e-9
    # flèche : travée la plus longue
    Lm = max(spans); i = spans.index(Lm)
    cond = (h / Lm >= 1 / 16, h / Lm >= st_[i] / (10 * (gser + qser) * Lm * Lm / 8), Ai / (b * d * 1e4) <= 4.2 / fe)
    ft = adm = None
    if not all(cond):
        Mg = st_[i] * gser / (gser + qser); ft, adm = fleche(Lm, b, h, d, Ai, Mg, st_[i])
    r = dict(nom=bm["name"], niv=bm["lvl"], sec=f"{int(b*100)}×{int(h*100)}", portees=spans, Mt=Mt, Ma=Ma, Mi=Mi, Ma_g=Ma_g, Mt_g=Mt_g, fr=bool(fr), Vu=Vu, inf=bstr(inf), sup=bstr(sup),
             Mri=Mri, Mrs=Mrs, rt=Mt / Mri, ra=Ma / Mrs, Ma_el=-min(gae), Mt_el=max(ge), sbt=sbt, sba=sba, tau=tau, st=bm["st"], st_req=st_req * 100, st_ok=st_ok,
             fl_cond=all(cond), ft=ft, adm=adm)
    r["ri"] = Mi / Mri
    r["ok"] = r["rt"] <= 1 and r["ra"] <= 1 and r["ri"] <= 1 and max(sbt, sba) <= SBC and tau <= TAU_LIM and st_ok and (ft is None or ft <= adm)
    RES["poutres"].append(r); return r

for bm in K.BEAMS:
    if bm["name"] in ("CV",): continue
    check_beam(bm, bm["G"], bm["Q"])
CV = next(x for x in K.BEAMS if x["name"] == "CV"); check_beam(CV, CV["G"], CV["Q"], 0.15)
# P3 (rév. H : continue sur 5 appuis, travées 3,00 / 2,85 / 2,85 / 1,55) : charge réelle au droit du patio (bande D → CV de 1,86 m au lieu de 4,26 m
# sur x 0 → 4,20) + réaction de PR à x = 4,20 (travée 3,00 → 5,85) ; réaction de RT à x = 7,60 (travée 5,85 → 8,70) ; comparées à la charge de calcul.
def _m0(L, w_list, P_list):
    xs = [L * k / 400 for k in range(401)]
    def M(x):
        RA = sum(w * (b_ - a_) * (L - (a_ + b_) / 2) / L for a_, b_, w in w_list) + sum(P * (L - a_) / L for a_, P in P_list)
        m = RA * x - sum(P * (x - a_) for a_, P in P_list if x > a_)
        for a_, b_, w in w_list:
            if x > a_: l_ = min(x, b_) - a_; m -= w * l_ * (x - a_ - l_ / 2)
        return m
    return max(M(x) for x in xs)
_P3 = next(x for x in K.BEAMS if x["name"] == "P3"); _q3 = K.qu(_P3["G"], _P3["Q"])
_dq = 1.10 * (4.26 - 1.86) / 2 * K.qu(K.G_ET16, K.Q_HAB)                       # bande de plancher absente (patio), continuité 1,10 comme la descente
_PR = next(x for x in K.BEAMS if x["name"] == "PR"); _RT = next(x for x in K.BEAMS if x["name"] == "RT")
_RPR = K.qu(K.PR_P[0], K.PR_P[1]) * (4.26 - 1.86) / 4.26 + K.qu(K._prw[0], K._prw[1]) * 4.26 / 2
_RRT = K.qu(_RT["G"], _RT["Q"]) * 4.26 / 2
_m_cal = _m0(2.85, [(0, 2.85, _q3)], [])
_m_reel = _m0(2.85, [(0, 1.20, _q3 - _dq), (1.20, 2.85, _q3)], [(1.20, _RPR)])     # travée 2 – 3 (x 3,00 → 5,85), PR à 1,20
_m2_reel = _m0(2.85, [(0, 2.85, _q3)], [(7.60 - 5.85, _RRT)])                       # travée 3 – 4 (x 5,85 → 8,70), RT à 1,75
_r3 = next(r for r in RES["poutres"] if r["nom"] == "P3")
RES["autres"].append(dict(el="P3 — report de PR (patio) et de RT (trémie)",
                          besoin=f"M0 réels : travée 2 – 3 (PR) {_m_reel:.0f} kN·m ; travée 3 – 4 (RT) {_m2_reel:.0f} kN·m (charge répartie seule : {_m_cal:.0f})",
                          fourni=f"Mt ≤ 0,85 M0 réel = {0.85*max(_m_reel, _m2_reel):.0f} ≤ Mr {_r3['Mri']:.0f} kN·m", ok=0.85 * max(_m_reel, _m2_reel) <= _r3["Mri"]))

# ------------------------------------------------------------------ 2. poutrelles (T : b = 0,65, b0 = 0,12) — continuité réelle sens y
POUT_PROV = dict(inf=[K.POUT_FER["inf"][:2]], sup=[K.POUT_FER["sup"][:2]], etr=K.POUT_FER["etr"])
LINES = [("+4,00 (A-B-C-D-E)", [1.20, 3.00, 4.74, 4.26], [K.G_ET16, K.G_ET16, K.G_ET20, K.G_ET16], [0.21, 0.21, 0.25, 0.21], K.Q_HAB),
         ("étages (A-B-C-D-E)", [1.20, 3.00, 4.74, 4.26], [K.G_ET16, K.G_ET16, K.G_ET20, K.G_ET16], [0.21, 0.21, 0.25, 0.21], K.Q_HAB),
         ("terrasse (A-B-C-D-E)", [1.20, 3.00, 4.74, 4.26], [K.G_TER16, K.G_TER16, K.G_TER20, K.G_TER16], [0.21, 0.21, 0.25, 0.21], K.Q_TER)]
for nom, spans, gs, hs, Q in LINES:
    b, b0 = 0.65, 0.12
    g = [x * b for x in gs]; q = [Q * b] * len(spans)
    gt, ga, gv = caquot(spans, g, q); st_, sa_, _ = caquot(spans, g, q, 1, 1)
    for i, L in enumerate(spans):
        h = hs[i]; h0 = 0.05; d = h - 0.03
        Ai = bars_area(POUT_PROV["inf"]); As_ = bars_area(POUT_PROV["sup"])
        Mri = Mu_lim_As(Ai, b, d, b0, h0)
        Ma = -min(ga[i], ga[i + 1]); da = min(hs[i], hs[min(i + 1, len(hs) - 1)]) - 0.03
        Mrs = Mu_lim_As(As_, b0, min(d, da))
        tau = gv[i] / 1000 / (b0 * d)
        Aet = 2 * HA[6]; st_req = Aet * 1e-4 * 0.9 * 235 / 1.15 / (b0 * max(tau - 0.3 * ft28, 1e-9))
        M0s = (g[i] + q[i]) * L * L / 8
        cond = (h / L >= 1 / 22.5, h / L >= st_[i] / (15 * M0s), Ai / (b0 * d * 1e4) <= 3.6 / fe)
        ft = adm = None
        if not all(cond):
            j_ = (K.G_CC16 if h < 0.23 else K.G_CC20) * b                     # j : plancher seul (poutrelles, entrevous, dalle de compression)
            ft, adm = fleche(L, b, h, d, Ai, st_[i] * g[i] / (g[i] + q[i]), st_[i], b0, h0, Mj=st_[i] * j_ / (g[i] + q[i]))
        r = dict(nom=nom, travee=i + 1, L=L, h=h, Mt=gt[i], Mri=Mri, Ma=Ma, Mrs=Mrs, tau=tau, st_req=st_req * 100, fl_cond=all(cond), ft=ft, adm=adm)
        r["ok"] = gt[i] <= Mri and Ma <= Mrs * 1.0 and tau <= TAU_LIM and POUT_PROV["etr"][1] <= min(st_req, 0.9 * d) and (ft is None or ft <= adm)
        RES["poutrelles"].append(r)
# dalle de compression : treillis soudé TS Ø5 150 × 150 (fe 500) — BAEL B.6.8,423 : A⊥ ≥ 4 l / fe (50 < l ≤ 80 cm)
TS = HA[5] * 100 / 15
RES["autres"].append(dict(el="Dalle de compression 5 cm", besoin=f"A⊥ ≥ 4·65/500 = {4*65/500:.2f} cm²/ml ; A∥ ≥ A⊥/2", fourni=f"TS Ø5 150×150 : {TS:.2f} cm²/ml", ok=TS >= 4 * 65 / 500))

# ------------------------------------------------------------------ 3. consoles 30 × 40 (rév. H : une par file et par niveau, a = 1,20)
C = K.CONS
A_cons = bars_area([C["sup"][:2]])
Mr_c = Mu_lim_As(A_cons, 0.30, 0.36)
M_cons_fr = K.FR["CL"]["a_hog"]                                                   # modèle 3D, toutes combinaisons (vent compris)
RES["autres"].append(dict(el="Consoles 30×40 (a = 1,20, chaque niveau)", besoin=f"Mu = {C.get('Mu_iso', C['Mu'])*1000:.0f} kN·m (calcul isostatique, niveau {C['niv']}) ; modèle 3D avec vent : {M_cons_fr:.0f} kN·m ; Vu = {C['Vu']*1000:.0f} kN ; τu = {C['tau']:.2f} MPa",
                          fourni=f"{C['sup'][0]}HA{C['sup'][1]} sup. (Mr = {Mr_c:.0f} kN·m), cadres HA8 e = {C['st']}", ok=max(C["Mu"] * 1000, M_cons_fr) <= Mr_c and C["tau"] <= TAU_LIM))

# ------------------------------------------------------------------ 4. dalle pleine du patio 15 cm (2,40 × 4,20, sol du patio, terrasse)
lx, ly = 2.40, 4.20; a = lx / ly
qu_ = K.qu(K.G_DP, K.Q_TER); qs_ = K.G_DP + K.Q_TER
mux = 1 / (8 * (1 + 2.4 * a ** 3)); muy = a ** 3 * (1.9 - 0.9 * a)        # BAEL annexe E3 (ν = 0)
Mx = mux * qu_ * lx * lx; My = muy * Mx
Mtx = 0.85 * Mx; Max = 0.5 * Mx
A_dp = HA[10] * 5; d_dp = 0.12
Mr_dp = Mu_lim_As(A_dp, 1.0, d_dp)
cond_dp = 0.15 / lx >= 0.85 * mux * qs_ * lx * lx / (20 * mux * qs_ * lx * lx), A_dp / (100 * d_dp * 100) <= 2 / fe
RES["autres"].append(dict(el="Dalle pleine patio 15 cm", besoin=f"Mtx = {Mtx:.1f} ; Max = {Max:.1f} kN·m/ml ; Mty = {0.85*My:.1f}",
                          fourni=f"HA10 e = 20 (3,93 cm²/ml, Mr = {Mr_dp:.1f} kN·m/ml) inf. et chapeaux", ok=Mtx <= Mr_dp and Max <= Mr_dp and all(cond_dp)))

# ------------------------------------------------------------------ 5. acrotère BA 12 cm, h = 1,20 (main courante : 1,0 kN/ml, DTR B.C 2.2 § 7.4)
Mu_ac = 1.5 * 1.0 * 1.20
Mr_ac = Mu_lim_As(HA[10] * 5, 1.0, 0.12 - 0.03)
RES["autres"].append(dict(el="Acrotère BA 12 cm (h 1,20)", besoin=f"Mu = 1,5 × 1,0 × 1,20 = {Mu_ac:.1f} kN·m/ml", fourni=f"HA10 e = 20 (Mr = {Mr_ac:.1f})", ok=Mu_ac <= Mr_ac))

# ------------------------------------------------------------------ 6. escaliers
def G_volee(e, h, g, cos):
    """poids d'une volée (kN/m² de projection horizontale) : paillasse, marches, revêtement (carrelage + mortier sur marches et contremarches), enduit"""
    return 25 * e / cos + 22 * h / 2 + (0.44 + 0.40) * (1 + h / g) + 0.20 / cos
def stair(nom, e, Lh, H, h, g, paliers, A_inf, A_sup, n_ref):
    cos = Lh / math.hypot(Lh, H)
    Gv = G_volee(e, h, g, cos); Gp = 25 * e + 0.44 + 0.40 + 0.36 + 0.20
    segs = [(p, Gp) for p in paliers[:1]] + [(Lh, Gv)] + [(p, Gp) for p in paliers[1:]]
    L = sum(s for s, _ in segs)
    # moment isostatique (projection horizontale), charge par segments
    qu_ = [(s, 1.35 * G + 1.5 * K.Q_ESC) for s, G in segs]; qs_ = [(s, G + K.Q_ESC) for s, G in segs]
    def M0(q):
        R = sum(s * w * (sum(x for x, _ in q[:i]) + s / 2) for i, (s, w) in enumerate(q)) / L
        RA = sum(s * w for s, w in q) - R; best = 0; x = 0; M = 0
        xs = [i * L / 400 for i in range(401)]
        for xx in xs:
            m = RA * xx; acc = 0
            for s, w in q:
                if xx > acc: m -= w * min(s, xx - acc) * (xx - acc - min(s, xx - acc) / 2)
                acc += s
            best = max(best, m)
        return best, max(RA, R)
    M0u, Vu = M0(qu_); M0s, _ = M0(qs_)
    d = e - 0.025
    Mt, Ma = 0.85 * M0u, 0.5 * M0u
    Mrt = Mu_lim_As(A_inf, 1.0, d); Mra = Mu_lim_As(A_sup, 1.0, d)
    tau = Vu / 1000 / d; tau_lim = 0.07 * fc28 / 1.5
    sb = sigma_bc(0.85 * M0s, A_inf, 1.0, d)
    Lr = L                                               # portée de calcul (projection horizontale)
    cond = (e / Lr >= 1 / 20, e / Lr >= 0.85 / 20, A_inf / (100 * d * 100) <= 2 / fe)
    ft = adm = None
    if not all(cond):
        Gm = sum(s * G for s, G in segs) / L; Qm = K.Q_ESC
        Jv = 25 * e / cos + 22 * h / 2; Jp = 25 * e                            # j : paillasse, marches et paliers bruts (avant revêtements)
        Jm = sum(s * (Jv if G == Gv else Jp) for s, G in segs) / L
        ft, adm = fleche(Lr, 1.0, e, d, A_inf, 0.85 * M0s * Gm / (Gm + Qm), 0.85 * M0s, Mj=0.85 * M0s * Jm / (Gm + Qm))
    r = dict(nom=nom, e=e, Gv=Gv, Gref=n_ref, Gp=Gp, L=L, Mt=Mt, Mrt=Mrt, Ma=Ma, Mra=Mra, tau=tau, tau_lim=tau_lim, sbc=sb, ft=ft, adm=adm,
             blondel=2 * h + g, h=h, g=g)
    r["ok"] = Mt <= Mrt and Ma <= Mra and tau <= tau_lim and sb <= SBC and (ft is None or ft <= adm) and 0.59 <= 2 * h + g <= 0.66
    RES["escaliers"].append(r); return r
_F = K.ESC_FER
stair("RDC — volée 1 + palier (±0,00 → +2,00), dalle portée", 0.18, 2.97, 2.00, 2.00 / 12, 0.27, [0.0, 1.00], K.as_ml(*_F["RDC1"]["inf"]), K.as_ml(*_F["RDC1"]["sup"]), 7.5)
stair("RDC — volée 2 (+2,00 → +4,00)", 0.15, 2.97, 2.00, 2.00 / 12, 0.27, [], K.as_ml(*_F["RDC"]["inf"]), K.as_ml(*_F["RDC"]["sup"]), 7.5)
stair("Étages — volée + paliers (en U)", 0.18, 2.08, 1.53, 3.06 / 18, 0.26, [1.10, 1.08], K.as_ml(*_F["ET"]["inf"]), K.as_ml(*_F["ET"]["sup"]), 8.2)
# poutres palières 30 × 35 (flexion, effort tranchant, torsion BAEL A.5.4)
for pp in (K.PP_RDC, K.PP_ET):
    d_ = 0.9 * pp["h"]; Mr = Mu_lim_As(pp["inf"][2], pp["b"], d_)
    ok = pp["Mu"] * 1000 <= Mr and pp["inf"][2] + pp["sup"][2] >= pp["As"] + pp["Al_T"] and pp["tau_c"] <= TAU_LIM and HA[8] / 0.15 >= pp["At_T"]
    RES["autres"].append(dict(el=pp["nom"] + " 30×35", besoin=f"Mu = {pp['Mu']*1000:.1f} kN·m ; Vu = {pp['Vu']*1000:.1f} kN ; Tu = {pp['Tu']*1000:.1f} kN·m ; τ = {pp['tau_c']:.2f} MPa",
                              fourni=f"{bstr([pp['inf'][:2]])} inf. (Mr = {Mr:.1f}) + 3HA12 sup., cadres HA8 e = 15", ok=ok))

def fmt(v, n=1): return f"{v:.{n}f}".replace(".", ",")
if __name__ == "__main__":
    print("# POUTRES")
    for r in RES["poutres"]:
        print(f"{'OK ' if r['ok'] else 'NON'} {r['nom']:3} {r['niv']:7} {r['sec']} Mt {r['Mt']:6.1f}/{r['Mri']:6.1f} ({r['inf']:6}) Ma {r['Ma']:6.1f}/{r['Mrs']:6.1f} ({r['sup']:6}) "
              f"σbc {max(r['sbt'], r['sba']):4.1f} τ {r['tau']:.2f} st {r['st']}/{min(r['st_req'], 99):.0f} (élast. Ma {r['Ma_el']:.1f}) flèche {'cond. OK' if r['fl_cond'] else f'{r['ft']*1000:.1f}/{r['adm']*1000:.1f} mm'}")
    print(f"# POUTRELLES ({bstr(POUT_PROV['inf'])} / chapeau {bstr(POUT_PROV['sup'])})")
    for r in RES["poutrelles"]:
        print(f"{'OK ' if r['ok'] else 'NON'} {r['nom']:20} t{r['travee']} L {r['L']:.2f} h {r['h']:.2f} Mt {r['Mt']:5.2f}/{r['Mri']:5.2f} Ma {r['Ma']:5.2f}/{r['Mrs']:5.2f} τ {r['tau']:.2f} st req {min(r['st_req'], 99):.0f} "
              f"flèche {'cond. OK' if r['fl_cond'] else f'{r['ft']*1000:.1f}/{r['adm']*1000:.1f} mm'}")
    print("# AUTRES")
    for r in RES["autres"]: print(f"{'OK ' if r['ok'] else 'NON'} {r['el']} : {r['besoin']} | {r['fourni']}")
    print("# ESCALIERS")
    for r in RES["escaliers"]:
        print(f"{'OK ' if r['ok'] else 'NON'} {r['nom']} e {r['e']} G volée {r['Gv']:.2f} (pris {r['Gref']}) G palier {r['Gp']:.2f} L {r['L']:.2f} Mt {r['Mt']*1:.1f}/{r['Mrt']:.1f} Ma {r['Ma']:.1f}/{r['Mra']:.1f} "
              f"τ {r['tau']:.2f}/{r['tau_lim']:.2f} σbc {r['sbc']:.1f} flèche {('cond. OK' if r['ft'] is None else f'{r['ft']*1000:.1f}/{r['adm']*1000:.1f} mm')} 2h+g {r['blondel']*100:.1f}")
