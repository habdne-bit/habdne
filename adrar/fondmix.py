# STR-01 rév. C — fondations mixtes : semelles isolées centrées (poteaux intérieurs) + semelles filantes
# périphériques nervurées (excentrées sur les limites) + longrines de redressement.
# σ̄ sol = 1,5 bar ; fond de fouille −1,20 ; murs mitoyens simples ; console de 1,20 conservée.
# BAEL 91 mod. 99 / CBA 93, fissuration préjudiciable ; DTR B.C 2.33.1.
import io, contextlib, math
with contextlib.redirect_stdout(io.StringIO()):
    import semiso as S
    from radier import beam_fem
K = S.K; N = S.N
SIG = 150.0                         # kPa
O = 0.175                           # demi-poteau : axe des poteaux de rive à 0,175 de la limite
FS = 0.05                           # enrobage
# ------------------------------------------------------------------ niveaux (m, ±0,00 = sol fini RDC)
Z_FF, Z_SF = -1.20, -1.10           # fond de fouille, sous-face des semelles (propreté 10 cm)
Z_TN = -0.20                        # dessus des nervures et des longrines
HN = Z_TN - Z_SF                    # hauteur totale des nervures : 0,90
BN = 0.50                           # largeur des nervures
GB, GT, GD = 25.0, 18.0, 22.0
def q0(h):                          # poids de semelle + remblai jusqu'à −0,15 + dallage 10 cm (kPa)
    return h * GB + (0.95 - h) * GT + 0.10 * GD
HSK = {"FO": 0.40, "FN": 0.50, "FS": 0.40, "FE": 0.40}       # épaisseur de la dalle de chaque filante
def q0s(k): return HSK[k] * GB + (0.95 - HSK[k]) * GT + 0.10 * GD
def Ns(p): return sum(N[p]) / 1000
def Nu(p): g, q = N[p]; return (1.35 * g + 1.5 * q) / 1000

# ------------------------------------------------------------------ géométrie des filantes
BW, BB, BS = 1.55, 2.05, 1.50       # largeurs : Ouest (x = 0), rue (y = 0), Sud (y = 12)
XN = 7.40                           # fin de la dalle de FN (centrée sur la résultante) ; la nervure continue jusqu'à FE
XE = 7.90                           # bord intérieur de la filante Est (files 4-5) : x de 7,90 à 10,25
STRIPS = {
    "FO": dict(nom="filante Ouest (mitoyen, file 1)", box=(0.0, BW, 0.0, 12.0), cols=[(0.0, 0.0), (0.0, 3.0), (0, 7.74), (0, 12.0)], dirn="y"),
    "FN": dict(nom="filante Nord (rue, file B)", box=(BW, XN, 0.0, BB), cols=[(3.0, 0.0), (5.85, 0.0)], dirn="x"),
    "FS": dict(nom="filante Sud (mitoyen, file E)", box=(BW, XE, 12.0 - BS, 12.0), cols=[(3.0, 12.0), (5.85, 12.0), (7.6, 12.0)], dirn="x"),
    "FE": dict(nom="filante Est double (files 4 et 5)", box=(XE, 10.25, 0.0, 12.0),
               cols=[(8.7, 0.0), (10.25, 0.0), (8.7, 3.0), (10.25, 3.0), (8.7, 4.77), (10.25, 4.77), (8.7, 7.74), (10.25, 7.74), (8.7, 12.0), (10.25, 12.0)], dirn="y"),
}
ISO = [(3.0, 3.0), (5.85, 3.0), (3.0, 7.74), (5.85, 7.74)]

# ------------------------------------------------------------------ longrines de redressement
# (poteau excentré, poteau / ouvrage partenaire, longueur entre axes l, excentricité e de la réaction)
eW = BW / 2 - O; eB = BB / 2 - O; eS = BS / 2 - O
LR = [  # nom, poteau, partenaire, l, e
    ("LR1", (0.0, 0.0), (3.0, 0.0), 3.0 - O, eW),          # coin Nord-Ouest : la nervure de FN joue le rôle de longrine
    ("LR2", (0.0, 3.0), (5.85, 3.0), 5.85 - O, eW),        # passe sur 2/C, continue jusqu'à 3/C
    ("LR3", (0, 7.74), (5.85, 7.74), 5.85 - O, eW),        # passe sur l'amorce (3,00 ; 7,74), continue jusqu'à 3/D
    ("LR4", (0, 12.0), (3.0, 12.0), 3.0 - O, eW),          # coin Sud-Ouest : nervure de FS
    ("LR5", (3.0, 0.0), (3.0, 3.0), 3.0 - O, eB),
    ("LR6", (5.85, 0.0), (5.85, 3.0), 3.0 - O, eB),
    ("LR7", (3.0, 12.0), (3.0, 7.74), 12.0 - O - 7.74, eS),
    ("LR8", (5.85, 12.0), (5.85, 7.74), 12.0 - O - 7.74, eS),
    ("LR9", (7.6, 12.0), (5.85, 7.74), 12.0 - O - 7.74, eS),   # aboutit sur la longrine LD (3/D – 4/D), report sur 3/D et 4/D
]
R = {p: Ns(p) for p in N}; RU = {p: Nu(p) for p in N}
RELIEF = {p: 0.0 for p in N}
for nm, p, pp, l, e in LR:
    R[p] = Ns(p) * l / (l - e); RU[p] = Nu(p) * l / (l - e)
    RELIEF[pp] += Ns(p) * e / (l - e)
LRES = []
for nm, p, pp, l, e in LR:
    Mser = Ns(p) * e * 1000                          # kN·m, au droit du poteau excentré
    Mu = Nu(p) * e * 1000
    Vu = Nu(p) * e / (l - e) * 1000
    b, h = (0.50 if Ns(p) * e > 0.30 else 0.40), 0.85
    d = h - FS
    As_s = Mser / 1000 / (0.9 * d * K.sig_s_FP) * 1e4
    As_u, _ = K.flexion(Mu / 1000, b, h, d)
    As = max(As_s, As_u, 0.23 * b * d * K.ft28 / K.fe * 1e4)
    LRES.append(dict(n=nm, p=p, pp=pp, l=l, e=e, Mser=Mser, Mu=Mu, Vu=Vu, b=b, h=h, As=As, tau=Vu / 1000 / (b * d)))

# ------------------------------------------------------------------ contrôle des filantes (méthode rigide)
def strip_check(k):
    s = STRIPS[k]; x0, x1, y0, y1 = s["box"]; A = (x1 - x0) * (y1 - y0)
    along = (lambda p: p[1]) if s["dirn"] == "y" else (lambda p: p[0])
    a0, a1 = (y0, y1) if s["dirn"] == "y" else (x0, x1)
    Lg = a1 - a0
    ln = Lg if k in ("FO", "FE") else Lg                 # longueur de nervure dans la filante
    nb_n = 2 if k == "FE" else 1
    Gn = nb_n * BN * (HN - HSK[k]) * Lg * (GB - GT)          # surpoids des nervures (kN)
    W = A * q0s(k) + Gn
    Rt = sum(R[p] for p in s["cols"]) * 1000
    pos = [min(max(along(p), O), (12 if s["dirn"] == "y" else 10.25) - O) for p in s["cols"]]
    xr = sum(R[p] * 1000 * a for p, a in zip(s["cols"], pos)) / Rt
    ec = xr - (a0 + a1) / 2
    sm = (Rt + W) / A
    smax = sm + Rt / A * 6 * abs(ec) / Lg
    smin = sm - Rt / A * 6 * abs(ec) / Lg
    # pression nette ELU pour le ferraillage (σ au quart)
    Ru = sum(RU[p] for p in s["cols"]) * 1000
    qu = Ru / A * (1 + 3 * abs(ec) / Lg)
    return dict(k=k, A=A, Rt=Rt, W=W, xr=xr, ec=ec, sm=sm, smax=smax, smin=smin, qu=qu, Lg=Lg, pos=pos)
SC = {k: strip_check(k) for k in STRIPS}

# dalle des filantes : console depuis la nervure, par mètre
def slab_cons(k):
    s = STRIPS[k]; c = SC[k]; x0, x1, y0, y1 = s["box"]
    b = (x1 - x0) if s["dirn"] == "y" else (y1 - y0)
    if k == "FE":
        lc = max(XE + 0.0 - (8.70 - BN / 2) * 0 , 0)    # porte-à-faux côté intérieur : de 8,45 à 8,35 → négligeable ; travée entre nervures
        lc = 8.70 - BN / 2 - XE
        span = (10.25 - BN) - (8.70 + BN / 2)           # entre nus des nervures 4 et 5
        Mu = max(c["qu"] * lc * lc / 2, c["qu"] * span * span / 8)
        cons = max(lc, span / 2)
    else:
        cons = b - BN                                  # la nervure est en rive (sur la limite)
        Mu = c["qu"] * cons * cons / 2
    d = HSK[k] - FS
    As = max(K.flexion(Mu / 1000, 1.0, HSK[k], d)[0], Mu / 1000 / (1.35 * 0.9 * d * K.sig_s_FP) * 1e4 * 1.35 / 1.40, 0.23 * d * K.ft28 / K.fe * 1e4)
    Vu = c["qu"] * cons; tau = Vu / 1000 / d
    return dict(b=b, cons=cons, Mu=Mu, As=As, tau=tau)
SL = {k: slab_cons(k) for k in STRIPS}

# nervures des filantes : poutres continues renversées, appuis = poteaux
def nerv(k, line=None):
    s = STRIPS[k]; c = SC[k]; x0, x1, y0, y1 = s["box"]
    if k == "FO": sup = [O, 3.0, 7.74, 12 - O]; q = c["qu"] * BW
    elif k == "FN": sup = [O, 3.0, 5.85, 8.70]; q = c["qu"] * BB
    elif k == "FS": sup = [O, 3.0, 5.85, 7.60, 8.70]; q = c["qu"] * BS
    else:
        sup = [O, 3.0, 4.77, 7.74, 12 - O]
        trib = ((8.70 + 10.075) / 2 - XE) if line == 4 else (10.25 - (8.70 + 10.075) / 2)
        q = c["qu"] * trib
    Mt, Ma, Vu = beam_fem(sup, [q] * (len(sup) - 1))
    d = HN - FS
    def As(M):
        a_u, _ = K.flexion(M / 1000, BN, HN, d)
        a_s = M / 1.40 / 1000 / (0.9 * d * K.sig_s_FP) * 1e4
        return max(a_u, a_s, 0.23 * BN * d * K.ft28 / K.fe * 1e4)
    tau = Vu / 1000 / (BN * d)
    st = int(min(4 * K.HA[10] * 1e-4 * 0.9 * K.fe / 1.15 / (BN * max(tau - 0.3 * K.ft28, 1e-6)), 0.9 * d, 0.25) * 100 // 5 * 5)
    return dict(sup=sup, q=q, Mt=Mt, Ma=Ma, Vu=Vu, At=As(Mt), Aa=As(Ma), tau=tau, st=st)
NV = {"FO": nerv("FO"), "FN": nerv("FN"), "FS": nerv("FS"), "FE4": nerv("FE", 4), "FE5": nerv("FE", 5)}

# ------------------------------------------------------------------ semelles isolées intérieures (méthode des bielles)
def iso(p):
    n = Ns(p) - RELIEF[p] / 2; nu = Nu(p) - RELIEF[p] / 2 * 1.35   # allègement des longrines pris à 50 % (Guerrin, t. 3)
    B = 1.0
    while True:
        h = max(0.40, math.ceil(((B - 0.35) / 4 + FS) * 20) / 20)
        if n * 1000 / (B * B) + q0(h) <= SIG: break
        B = round(B + 0.05, 2)
    d = h - FS
    As_u = nu * (B - 0.35) / (8 * d * 348) * 1e4
    As_s = n * (B - 0.35) / (8 * d * K.sig_s_FP) * 1e4
    As = max(As_u, As_s)
    sig = n * 1000 / (B * B) + q0(h)
    nrel = n - RELIEF[p]
    return dict(p=p, Ns=n, Nu=nu, B=B, h=h, sig=sig, As=As, Nmin=nrel)
IS = {p: iso(p) for p in ISO}
for p in ISO: IS[p]["Gmin"] = N[p][0] / 1000 - RELIEF[p]       # G seul du poteau partenaire − allègement total (≥ 0 : pas de soulèvement)
# l'amorce (3,00 ; 7,74) reçoit LR3 en passage : son allègement est reporté sur 3/D
IS[(3.0, 7.74)]["Nmin"] = Ns((3.0, 7.74))

def bars_e(As_ml, dias=(10, 12, 14, 16)):        # cm²/ml → choix HA e
    for e in (20, 15, 12.5, 10):
        for d in dias:
            if K.HA[d] * 100 / e >= As_ml: return d, e, K.HA[d] * 100 / e
    return 16, 10, K.HA[16] * 10
def bars_n(As, B, dias=(12, 14, 16)):               # cm² sur la largeur B → n HA (espacement 10 à 20 cm)
    for d in dias:
        n = max(math.ceil(As / K.HA[d]), math.ceil((B - 0.10) / 0.20) + 1)
        if (B - 0.10) / (n - 1) >= 0.10: return n, d, n * K.HA[d]
def bars_b(As, fil=(3, 16)):
    extra = As - fil[0] * K.HA[fil[1]]
    if extra <= 0: return None
    for d in (16, 20, 25):
        n = math.ceil(extra / K.HA[d])
        if n <= 3: return (n, d)
    return (math.ceil(extra / K.HA[25]), 25)

# volumes
VOL_ISO = sum(v["B"] ** 2 * v["h"] for v in IS.values())
VOL_STR = sum(SC[k]["A"] * HSK[k] for k in STRIPS) + BN * (HN - 0.40) * (12 + 12 + 12 + (XE - BW) * 2)
VOL_LR = sum(r["b"] * r["h"] * (r["l"] - 0.5) for r in LRES)

if __name__ == "__main__":
    print(f"ΣNser = {sum(Ns(p) for p in N):.2f} MN")
    for k, c in SC.items():
        print(f"{k}: A {c['A']:.2f} m² ΣR {c['Rt']:.0f} kN W {c['W']:.0f} ; résultante {c['xr']:.2f} exc. {c['ec']:+.2f} ; σmoy {c['sm']:.0f} σmax {c['smax']:.0f} σmin {c['smin']:.0f} kPa ; qu {c['qu']:.0f}")
        sl = SL[k]; print(f"   dalle : console {sl['cons']:.2f} Mu {sl['Mu']:.1f} kN·m/m As {sl['As']:.2f} cm²/m τ {sl['tau']:.2f}")
    for k, v in NV.items():
        print(f"{k}: q {v['q']:.0f} kN/m Mt {v['Mt']:.0f} Ma {v['Ma']:.0f} Vu {v['Vu']:.0f} τ {v['tau']:.2f} At {v['At']:.1f} Aa {v['Aa']:.1f} st {v['st']}")
    for p, v in IS.items():
        print(f"iso {p}: Ns {v['Ns']*1000:.0f} B {v['B']:.2f} h {v['h']:.2f} σ {v['sig']:.0f} As {v['As']:.1f} cm² → {bars_n(v['As'], v['B'])} ; N après allègement {v['Nmin']*1000:.0f} ; G−allègement {v['Gmin']*1000:.0f}")
    for r in LRES:
        print(f"{r['n']} {r['p']}→{r['pp']} l {r['l']:.2f} e {r['e']:.2f} Mser {r['Mser']:.0f} Mu {r['Mu']:.0f} Vu {r['Vu']:.0f} As {r['As']:.1f} τ {r['tau']:.2f}")
    print(f"béton : isolées {VOL_ISO:.1f} filantes {VOL_STR:.1f} longrines LR {VOL_LR:.1f} m³")
    # conflits géométriques
    boxes = {k: s["box"] for k, s in STRIPS.items()}
    for p, v in IS.items():
        b = (p[0] - v["B"] / 2, p[0] + v["B"] / 2, p[1] - v["B"] / 2, p[1] + v["B"] / 2); boxes[p] = b
    import itertools
    for (a, A_), (b, B_) in itertools.combinations(boxes.items(), 2):
        if isinstance(a, str) and isinstance(b, str): continue
        gx = max(B_[0] - A_[1], A_[0] - B_[1]); gy = max(B_[2] - A_[3], A_[2] - B_[3])
        if gx < 0.15 and gy < 0.15: print("JEU INSUFFISANT", a, b, round(gx, 2), round(gy, 2))

def lr_bars(As, b):
    nl = 4 if b <= 0.40 else 5                      # barres par lit
    for d in (16, 20, 25):
        n = math.ceil(As / K.HA[d])
        if n <= nl: return [(n, d)]
    n1 = nl; rest = As - n1 * K.HA[25]
    for d in (16, 20, 25):
        n2 = math.ceil(rest / K.HA[d])
        if n2 <= nl: return [(n1, 25), (max(n2, 2), d)]
for r in LRES:
    r["sup"] = lr_bars(r["As"], r["b"]); r["inf"] = [(3 if r["b"] <= 0.40 else 4, 14)]
    r["st"] = 20 if r["tau"] < 0.6 else 15
