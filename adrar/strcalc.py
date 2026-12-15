# Note de calcul simplifiée — pré-dimensionnement d'exécution (BAEL 91 mod. 99 / CBA 93).
# Béton fc28 = 25 MPa ; acier HA FeE400 ; FPN en superstructure, FP en fondations.
import math
fc28, fe = 25.0, 400.0
ft28 = 0.6 + 0.06 * fc28                     # 2,1 MPa
fbu = 0.85 * fc28 / 1.5                      # 14,17 MPa
fsu = fe / 1.15                              # 348 MPa
sig_s_FP = min(2 / 3 * fe, 110 * math.sqrt(1.6 * ft28))   # 201,6 MPa (fissuration préjudiciable)
HA = {8: 0.503, 10: 0.785, 12: 1.131, 14: 1.539, 16: 2.011, 20: 3.142, 25: 4.909}

# ---------------- charges (kN/m²) — DTR B.C 2.2 ; données du maître d'ouvrage : planchers à entrevous polystyrène, murs en brique creuse 10 / 15 cm
import charges_murs as CM
G_CC16 = CM.G_PSE16; G_CC20 = CM.G_PSE20           # planchers 16 + 5 et 20 + 5 à entrevous PSE (DTR C.3 D, bornes hautes)
REV = 0.44 + 0.40 + 0.36          # carrelage + mortier de pose + lit de sable
ENDUIT = 0.20                     # plafond : enduit plâtre 2 cm sur grillage (protection du PSE)
CLOIS = round(CM.CLOIS_EQ, 2)     # cloisons brique 10 / 15 cm mesurées sur plan (> 2,5 kN/ml : poids réel, DTR § III.2)
G_ET16 = G_CC16 + REV + ENDUIT + CLOIS
G_ET20 = G_CC20 + REV + ENDUIT + CLOIS
G_TER16 = G_CC16 + 2.20 + 0.12 + 0.16 + 0.84 + ENDUIT   # forme de pente, étanchéité, isolant, protection
G_TER20 = G_TER16 - G_CC16 + G_CC20
G_DP = 0.15 * 25 + 2.20 + 0.28 + 0.84          # dalle pleine patio 15 cm (terrasse) : 7,07
Q_HAB, Q_TER, Q_ESC = 1.5, 1.5, 2.5
W_FAC = round(CM.W_FAC, 2)                     # mur extérieur brique 15 enduit (kN/ml, ouvertures déduites)
def qu(G, Q): return 1.35 * G + 1.5 * Q
def qs(G, Q): return G + Q

def bars(As, nmin=2, nmax=5, dias=(12, 14, 16, 20, 25)):
    """plus petite section n×HAΦ ≥ As (cm²)"""
    best = None
    for d in dias:
        for n in range(nmin, nmax + 1):
            a = n * HA[d]
            if a >= As and (best is None or a < best[2] - 1e-9):
                best = (n, d, a)
    return best
def bstr(b): return f"{b[0]}HA{b[1]}"

def flexion(Mu, b, h, d=None):
    """Mu (MN·m) → As (cm²), section rectangulaire, ELU, FeE400 (μl = 0,392)."""
    d = d or 0.9 * h
    mu = Mu / (b * d * d * fbu)
    assert mu < 0.392, f"μ = {mu:.3f} > μl : section à augmenter"
    al = 1.25 * (1 - math.sqrt(1 - 2 * mu)); z = d * (1 - 0.4 * al)
    As = Mu / (z * fsu) * 1e4
    Amin = 0.23 * b * d * ft28 / fe * 1e4
    return max(As, Amin), mu

def etriers(Vu, b, h, At=1.005):
    """Vu (MN) → espacement des cadres HA8 (2 brins, At cm²)."""
    d = 0.9 * h; tau = Vu / (b * d)
    assert tau <= min(0.2 * fc28 / 1.5, 5.0), "τu trop élevé"
    st_calc = At * 1e-4 * 0.9 * fe / 1.15 / (b * max(tau - 0.3 * ft28, 1e-6))
    st_min = At * 1e-4 * fe / (0.4 * b)
    st = min(st_calc, st_min, 0.9 * d, 0.20)          # plafonné à 20 cm (disposition constructive)
    return int(math.floor(st * 100 / 5) * 5), tau

# ---------------- poutres (sens x) : (nom, niveau, b, h, travées, q_G, q_Q)
SPANS = [3.00, 2.85, 2.85, 1.55]
def row_load(l1, l2, Gs, Q, wall=0.0, b=0.30, h=0.40, k=1.10):
    trib = (l1 + l2) / 2
    G = Gs * trib * (k if l1 and l2 else 1.0) + wall + 25 * b * h
    return G, Q * trib * (k if l1 and l2 else 1.0)
BEAMS = []
def beam(name, lvl, b, h, spans, G, Q, note=""):
    q_u = qu(G, Q)
    M0 = [q_u * l * l / 8 / 1000 for l in spans]
    Mt = max(0.85 * m for m in M0)
    Ma = max([0.5 * max(M0[i], M0[i + 1]) for i in range(len(M0) - 1)] or [0.3 * M0[0]])
    if len(M0) == 2: Ma = 0.6 * max(M0)
    At_, mt = flexion(Mt, b, h); Aa, ma = flexion(Ma, b, h)
    Vu = 1.15 * q_u * max(spans) / 2 / 1000
    st, tau = etriers(Vu, b, h); trans = "cadre HA8"
    if st < 10: st, tau = etriers(Vu, b, h, At=2.01); trans = "cadre + étrier HA8"
    BEAMS.append(dict(name=name, lvl=lvl, b=b, h=h, spans=spans, G=G, Q=Q, qu=q_u, Mt=Mt, Ma=Ma, At=At_, Aa=Aa,
                      inf=bars(At_, 3), sup=bars(Aa, 2), st=st, tau=tau, note=note, trans=trans))

# +4,00 (plancher haut RDC) — portées des poutrelles (sens y) : A-B 1,20 ; B-C 3,00 ; C-D 4,74 ; D-E 4,26
G, Q = row_load(1.20, 0, G_ET16, Q_HAB, W_FAC); beam("NA", "+4,00", .30, .40, SPANS, G, Q, "about des consoles")
G, Q = row_load(1.20, 3.00, G_ET16, Q_HAB);      beam("NB", "+4,00", .30, .40, SPANS, G, Q, "linteau des devantures")
G, Q = row_load(3.00, 4.74, G_ET20, Q_HAB);      beam("NC", "+4,00", .30, .40, SPANS, G, Q, "retournée entre 4 et 5")
G, Q = row_load(4.74, 4.26, G_ET20, Q_HAB);      beam("ND", "+4,00", .30, .40, SPANS, G, Q, "appui intermédiaire axe 2")
G, Q = row_load(4.26, 0, G_ET16, Q_HAB, W_FAC);  beam("NE", "+4,00", .30, .40, SPANS, G, Q, "mitoyen Sud")
# étages courants (+7,06 / +10,12) et terrasse — rév. H (ossature classique) : poteaux continus en file B et en 2D ; même trame que le +4,00
# (A – B 1,20 en porte-à-faux sur consoles 30 × 40 ; B – C 3,00 ; C – D 4,74 ; D – E 4,26) ; P3 / T3 continues sur 5 appuis (plus de portée de 5,85)
G, Q = row_load(1.20, 0, G_ET16, Q_HAB, W_FAC);  beam("P1", "étages", .30, .40, SPANS, G, Q, "façade (file A), about des consoles")
G, Q = row_load(1.20, 3.00, G_ET16, Q_HAB);      beam("PB", "étages", .30, .40, SPANS, G, Q, "file B (poteaux de façade)")
G, Q = row_load(3.00, 4.74, G_ET20, Q_HAB);      beam("P2", "étages", .30, .40, SPANS, G, Q, "file C")
G, Q = row_load(4.74, 4.26, G_ET20, Q_HAB);      beam("P3", "étages", .30, .40, SPANS, G, Q, "file D (poteau 2D continu)")
G, Q = row_load(4.26, 0, G_ET16, Q_HAB, W_FAC);  beam("P4", "étages", .30, .40, SPANS, G, Q, "file E (mitoyen Sud)")
# terrasse (+13,18)
G, Q = row_load(1.20, 0, G_TER16, Q_TER, CM.ACRO); beam("T1", "+13,18", .30, .40, SPANS, G, Q, "acrotère 1,20, about des consoles")
G, Q = row_load(1.20, 3.00, G_TER16, Q_TER);     beam("TB", "+13,18", .30, .40, SPANS, G, Q, "file B")
G, Q = row_load(3.00, 4.74, G_TER20, Q_TER);     beam("T2", "+13,18", .30, .40, SPANS, G, Q, "file C")
G, Q = row_load(4.74, 4.26, G_TER20, Q_TER); G += 60 / 5.85; beam("T3", "+13,18", .30, .40, SPANS, G, Q, "file D + réservoirs (60 kN)")
G, Q = row_load(4.26, 0, G_TER16, Q_TER, CM.ACRO / 1.2); beam("T4", "+13,18", .30, .40, SPANS, G, Q, "file E")
# ---------------- rév. E : ossature sens y (BAEL B.8.3,31 — poteaux tenus dans les deux plans)
# chaînages des murs mitoyens portés à 30 × 40 ; poutres secondaires PS 30 × 40 entre poteaux (files 2, 3, 4) ; elles remplacent la poutre plate PL 60 × 21.
# Charges propres : bande de plancher de 0,65 m (une nervure remplacée) + retombée ; s'y ajoutent les moments de portique du modèle 3D
# (gravité + vent RNV 2013, P-Δ : poutres_portique.py → poutres_portique.json).
import json as _js, os as _os
_PF = "/home/user/habdne/adrar/poutres_portique.json"
FR = _js.load(open(_PF)) if _os.path.exists(_PF) else {}
G_RET = 25 * .30 * (.40 - .21)                 # retombée d'une poutre 30 × 40 sous plancher 16+5
W_CAGE = 1.50 * 2.66                           # mur de cage (brique 15 enduite, h 2,66 m) le long des trémies
beam("CH", "tous", .30, .40, [3.00, 4.74, 4.26], W_FAC + 25 * .12, 0.0, "chaînages 30×40 sous murs mitoyens (files 1 et 5)")
PS_DEF = [("NS2", "+4,00", [3.00, 4.74, 4.26], G_ET20, Q_HAB, 0.0, "file 2, B – C – D – E"),
          ("NS3", "+4,00", [3.00, 4.74, 4.26], G_ET20, Q_HAB, 0.0, "file 3, B – C – D – E"),
          ("NS4", "+4,00", [3.00, 4.74, 4.26], G_ET20, Q_HAB, W_CAGE, "file 4, B – C – D – E (rive de trémie, mur de cage)"),
          ("S2", "étages", [3.00, 4.74], G_ET20, Q_HAB, 0.0, "file 2, B – C – D"),
          ("S3", "étages", [3.00, 4.74, 4.26], G_ET20, Q_HAB, 0.0, "file 3, B – C – D – E"),
          ("S4", "étages", [3.00, 4.74], G_ET20, Q_HAB, W_CAGE, "file 4, B – C – D (rive du puits, mur de cage)"),
          ("TS2", "+13,18", [3.00, 4.74], G_TER20, Q_TER, 0.0, "file 2, B – C – D"),
          ("TS3", "+13,18", [3.00, 4.74, 4.26], G_TER20, Q_TER, 0.0, "file 3, B – C – D – E"),
          ("TS4", "+13,18", [3.00, 4.74], G_TER20, Q_TER, 0.0, "file 4, B – C – D")]
for nm_, lv_, sp_, Gs_, Q_, w_, note_ in PS_DEF:
    beam(nm_, lv_, .30, .40, sp_, 0.65 * Gs_ + G_RET + w_, 0.65 * Q_, "poutre secondaire " + note_)
# chevêtre patio (y = 9,60, x 0 → 4,20) : appuyé sur le chaînage de la file 1 et sur PR
beam("CV", "étages", .30, .35, [4.20], 25 * .105 + W_FAC + G_ET16 * 1.0, Q_HAB * 1.0, "chevêtre patio")
# PR : poutre de rive du patio (x = 4,20, D → E, 4,26 m, isostatique) — reçoit CV à 1,86 m de D (charge concentrée), le mur du patio et une demi-nervure
# RT : rive de la trémie d'escalier d'étage (x = 7,60, D → E, 4,26 m, isostatique) — mur de cage et une demi-nervure
def _iso_point(L, a, P, w):
    """moment max (kN·m) et réaction max (kN) d'une travée isostatique : charge P à a de l'appui gauche + charge répartie w"""
    xs = [L * k / 200 for k in range(201)]; RA = P * (L - a) / L + w * L / 2
    return max(RA * x - w * x * x / 2 - (P * (x - a) if x > a else 0) for x in xs), max(RA, P * a / L + w * L / 2)
_cvg = 25 * .105 + W_FAC + G_ET16 * 1.0; _cvq = Q_HAB * 1.0
PR_P = (_cvg * 4.20 / 2, _cvq * 4.20 / 2)                       # réaction de CV sur PR (G, Q) kN
_prw = (0.325 * G_ET16 + G_RET + W_CAGE, 0.325 * Q_HAB)
_Mg, _ = _iso_point(4.26, 1.86, PR_P[0], _prw[0]); _Mq, _ = _iso_point(4.26, 1.86, PR_P[1], _prw[1])
beam("PR", "étages", .30, .40, [4.26], 8 * _Mg / 4.26 ** 2, 8 * _Mq / 4.26 ** 2, "rive du patio x = 4,20 (D → E), reçoit CV")
beam("RT", "étages", .30, .40, [4.26], 0.325 * G_ET16 + G_RET + W_CAGE, 0.325 * Q_HAB, "rive de trémie d'escalier x = 7,60 (D → E)")

# ---------------- corrections issues de la revue (revue_structure.py, méthode de Caquot minorée, BAEL annexe E.2)
# NC : Ma = 29,3 kN·m > 27,6 (2HA12) → 2HA14 ; CV : travée unique isostatique, Mt = M0 = 40,3 kN·m > 35,5 (3HA12) → 3HA14
CORR = {"NC": dict(sup=(2, 14, 2 * HA[14]), note="retournée entre 4 et 5"),
        "CV": dict(inf=(3, 14, 3 * HA[14]), Mt_iso=True, note="chevêtre patio, isostatique · inf. porté à 3HA14 (revue)"),
        "PR": dict(Mt_iso=True), "RT": dict(Mt_iso=True)}
for b_ in BEAMS:
    c_ = CORR.get(b_["name"])
    if not c_: continue
    if c_.get("Mt_iso"):
        b_["Mt"] = b_["qu"] * b_["spans"][0] ** 2 / 8 / 1000; b_["At"] = flexion(b_["Mt"], b_["b"], b_["h"])[0]
        if "inf" not in c_: b_["inf"] = bars(b_["At"], 3)
    for k in ("sup", "inf", "note"):
        if k in c_: b_[k] = c_[k]
# rév. E : moments de portique (modèle 3D) — poutres x : + incrément de vent sur appui ; poutres y : + moments de portique complets ;
# inversion de signe sur appui (fibre inférieure tendue) reprise par les aciers inférieurs filants
for b_ in BEAMS:
    f_ = FR.get(b_["name"])
    if not f_: continue
    y_ = b_["name"] in [p[0] for p in PS_DEF] or b_["name"] == "CH"
    Ma_ = b_["Ma"] + (f_["a_hog"] if y_ else f_["dW"]) / 1000
    Mt_ = b_["Mt"] + (f_["t_sag"] if y_ else 0.0) / 1000
    Mi_ = f_["a_sag"] / 1000
    b_.update(Ma_fr=Ma_, Mt_fr=Mt_, Mi_fr=Mi_)
    Ai_ = flexion(max(Mt_, Mi_), b_["b"], b_["h"])[0]; As_ = flexion(Ma_, b_["b"], b_["h"])[0]
    if b_["inf"][2] < Ai_ - 1e-9: b_["inf"] = bars(Ai_, 3)
    if b_["sup"][2] < As_ - 1e-9: b_["sup"] = bars(As_, 2)
# rév. H : P3, travée 2 – 3 (x 3,00 → 5,85) : réaction de PR (patio) concentrée à 1,20 de 2D → Mt = 0,85 M0 réel (revue_structure.py, § P3)
_b3 = next(x for x in BEAMS if x["name"] == "P3")
_q3 = qu(_b3["G"], _b3["Q"]); _dq3 = 1.10 * (4.26 - 1.86) / 2 * qu(G_ET16, Q_HAB)
_R3 = qu(*PR_P) * (4.26 - 1.86) / 4.26 + qu(*_prw) * 4.26 / 2
def _m0_P3(L=2.85, a=1.20, n=400):
    RA = ((_q3 - _dq3) * a * (L - a / 2) + _q3 * (L - a) * (L - a) / 2 + _R3 * (L - a)) / L
    def M(x): return RA * x - (_q3 - _dq3) * min(x, a) * (x - min(x, a) / 2) - (_q3 * (x - a) ** 2 / 2 + _R3 * (x - a) if x > a else 0)
    return max(M(L * k / n) for k in range(n + 1)) / 1000
_b3["Mt_PR"] = 0.85 * _m0_P3()
_A3 = flexion(_b3["Mt_PR"], _b3["b"], _b3["h"])[0]
if _b3["inf"][2] < _A3: _b3["inf"] = bars(_A3, 3)

# ---------------- consoles 30 × 40 (rév. H) : à chaque niveau, porte-à-faux A – B de 1,20 prolongeant les poutres sens y (files 1 à 5)
# charge en about = réaction de la poutre de façade du niveau (NA / P1 / T1, largeur d'influence max 2,925 m) ; bande de plancher 0,65 m + retombée.
def console():
    a = 1.20; out = None
    for nm in ("NA", "P1", "T1"):
        b_ = next(x for x in BEAMS if x["name"] == nm)
        Gs_, Q_ = (G_TER16, Q_TER) if nm == "T1" else (G_ET16, Q_HAB)
        Pg, Pq = b_["G"] * 2.925, b_["Q"] * 2.925
        wg, wq = 0.65 * Gs_ + G_RET, 0.65 * Q_
        Pu = qu(Pg, Pq) / 1000; wu = qu(wg, wq) / 1000
        Mu = Pu * a + wu * a * a / 2
        if out is None or Mu > out["Mu"]:
            As, mu = flexion(Mu, 0.30, 0.40)
            Vu = Pu + wu * a
            st, tau = etriers(Vu, 0.30, 0.40)
            out = dict(niv=nm, Pser=(Pg + Pq) / 1000, Pu=Pu, wu=wu, Mu=Mu, As=As, mu=mu, sup=bars(As, 3, 5, (12, 14, 16)), Vu=Vu, st=st, tau=tau,
                       b=0.30, h=0.40, a=a)
    return out
CONS = console()
# console : moment d'encastrement du modèle 3D (vent compris) s'il dépasse le calcul isostatique
if FR and "CL" in FR:
    _Mc = FR["CL"]["a_hog"] / 1000
    if _Mc > CONS["Mu"]:
        CONS["Mu_iso"] = CONS["Mu"]; CONS["Mu"] = _Mc
        CONS["As"], CONS["mu"] = flexion(_Mc, 0.30, 0.40); CONS["sup"] = bars(CONS["As"], 3, 5, (12, 14, 16))

# ---------------- poteaux
def poteau(a, b, l0, Nu):
    lf = 0.7 * l0; i = min(a, b) / math.sqrt(12); lam = lf / i
    alpha = 0.85 / (1 + 0.2 * (lam / 35) ** 2)
    Br = (a - 0.02) * (b - 0.02)
    Amin = max(4 * 2 * (a + b), 0.2e-2 * a * b * 1e4)          # cm²
    Areq = (Nu / alpha - Br * fc28 / (0.9 * 1.5)) * 1.15 / fe * 1e4
    return lam, alpha, max(Amin, Areq), Areq
COLS = []
for (nm, a, b, l0, Nser) in [("GF 35×35 (D3)", .35, .35, 4.00, 0.69), ("GF 35×35 courant", .35, .35, 4.00, 0.42),
                             ("ét. 30×30 (+4,00→+7,06)", .30, .30, 3.06, 0.52), ("ét. 30×30 (+10,12→+13,18)", .30, .30, 3.06, 0.18)]:
    Nu = Nser * 1.38
    lam, al, A, Areq = poteau(a, b, l0, Nu)
    nb = 6 if b > 0.40 else 4
    d = next(d for d in (12, 14, 16, 20) if nb * HA[d] >= A)
    COLS.append(dict(nm=nm, a=a, b=b, Nu=Nu, lam=lam, alpha=al, A=A, Areq=Areq, ch=f"{nb}HA{d}", Ach=nb * HA[d], dl=d))

# ---------------- semelles (ELS, méthode des bielles, FP)
def sem_centree(N, B, L, h, b0=0.35):
    d = h - 0.05
    Ax = N * (B - b0) / (8 * d * sig_s_FP) * 1e4; Ay = N * (L - b0) / (8 * d * sig_s_FP) * 1e4
    return Ax, Ay
def nappe(As, larg):
    """barres HA, espacement 15 à 25 cm, sur une largeur 'larg'"""
    for dmt in (12, 14, 16):
        for st in (0.25, 0.20, 0.15):
            n = int(larg / st) + 1
            if n * HA[dmt] >= As: return f"{n}HA{dmt} e={int(st*100)}", n * HA[dmt]
    return "à revoir", 0
FOOT = [  # rep, x, y, type, B(sens x), L(sens y), N_ser — E : dimension ⊥ à la limite réduite (redressement)
    ("S1", 3.00, 3.00, "I", 1.70, 1.70, 0.42), ("S2", 5.85, 3.00, "I", 1.70, 1.70, 0.41),
    ("S3", 5.85, 7.74, "I", 2.20, 2.20, 0.69), ("S4", 3.00, 7.74, "I", 1.00, 1.00, 0.12),
    ("E1", 0.00, 3.00, "Ex", 1.00, 1.40, 0.21), ("E2", 0.00, 7.74, "Ex", 1.20, 2.40, 0.42),
    ("E3", 3.00, 0.00, "Ey", 2.00, 1.00, 0.29), ("E4", 5.85, 0.00, "Ey", 2.00, 1.00, 0.28),
    ("E5", 3.00, 12.0, "Ey", 1.60, 1.00, 0.23), ("E6", 5.85, 12.0, "Ey", 1.40, 1.00, 0.21),
    ("A1", 0.00, 0.00, "A", 1.00, 1.00, 0.15), ("A2", 0.00, 12.0, "A", 1.00, 1.00, 0.12),
]
FOOTR = []
for (n, x, y, t, B, L, N) in FOOT:
    sig = N / (B * L)
    h = max(0.35, math.ceil(((max(B, L) if t == "I" else 2 * max(B, L) - 0.35) * 0 + ((max(B, L) - 0.35) / 4 + 0.05)) * 20) / 20)
    if t in ("Ex", "Ey", "A"):
        Bp = B if t == "Ex" else L                     # dimension ⊥ à la limite
        Ba = L if t == "Ex" else B                     # dimension // à la limite
        h = max(0.35, math.ceil(((Bp - 0.35) / 2 + 0.05) * 20) / 20) if t != "A" else max(0.35, math.ceil(((B - 0.35) / 2 + 0.05) * 20) / 20)
        d = h - 0.05
        A_perp = N * (Bp - 0.35) / (4 * d * sig_s_FP) * 1e4          # console de longueur (B−b)
        A_par = N * (Ba - 0.35) / (8 * d * sig_s_FP) * 1e4
        Ax, Ay = (A_perp, A_par) if t == "Ex" else (A_par, A_perp)
        if t == "A": Ax = Ay = N * (B - 0.35) / (4 * d * sig_s_FP) * 1e4
        e = (Bp - 0.35) / 2
        M_red = N * e                                                   # MN·m (ELS) repris par la longrine de redressement
    else:
        Ax, Ay = sem_centree(N, B, L, h); M_red = 0.0
    nx, ax = nappe(Ax, L - 0.10); ny, ay = nappe(Ay, B - 0.10)
    FOOTR.append(dict(n=n, x=x, y=y, t=t, B=B, L=L, N=N, sig=sig, h=h, Ax=Ax, Ay=Ay, nx=nx, ny=ny, Mred=M_red))
JUM = [("J1", 0.00, 1.00, 0.30), ("J2", 3.00, 1.00, 0.26), ("J3", 4.77, 1.00, 0.26), ("J4", 7.74, 1.30, 0.40)]
JUMR = []
for (n, y, B, N) in JUM:
    h = 0.40; d = 0.35
    p = N / 2.10                                    # MN/m (ELS) le long de x
    M_long = p * 2.10 ** 2 / 8 - N / 2 * 1.55 / 4   # ordre de grandeur (deux charges à 1,55 m)
    M_long = max(M_long, p * 0.275 ** 2 / 2)
    A_long = max(M_long / (0.9 * d * sig_s_FP) * 1e4, 0.0015 * B * h * 1e4)
    A_tr = N * (B - 0.35) / (8 * d * sig_s_FP) * 1e4 if y > 0 else N * (B - 0.35) / (4 * d * sig_s_FP) * 1e4
    JUMR.append(dict(n=n, y=y, B=B, N=N, h=h, Al=A_long, At=A_tr, nl=nappe(A_long, B - 0.10)[0], nt=nappe(A_tr, 2.00)[0]))
F1 = dict(n="F1", B=1.00, N=0.39, L=3.15)
F1["At_ml"] = (F1["N"] / F1["L"]) * (1.00 - 0.35) / (4 * 0.35 * sig_s_FP) * 1e4    # cm²/ml (excentrée côté mitoyen)
# longrines de redressement : M = N·e (ELS) → ×1,38 ELU
RED = []
for f in FOOTR:
    if f["Mred"] > 0:
        Mu = f["Mred"] * 1.38
        As, mu = flexion(Mu, 0.35, 0.60, 0.55)
        RED.append(dict(n=f["n"], Mser=f["Mred"], Mu=Mu, As=As, mu=mu, sup=bars(As, 3, 5, (14, 16, 20))))

# ---------------- planchers : poutrelles (b0 = 12, b = 65, table h0)
def poutrelle(G, Q, l, h, h0):
    q = qu(G, Q) * 0.65 / 1000; M0 = q * l * l / 8
    Mt, Ma = 0.85 * M0, 0.5 * M0
    d = 0.9 * h
    # table comprimée si Mt ≤ Mtable
    Mtab = 0.65 * h0 * fbu * (d - h0 / 2)
    assert Mt <= Mtab
    At_, _ = flexion(Mt, 0.65, h, d); Aa, _ = flexion(Ma, 0.12, h, d)
    At_ = max(At_, 0.23 * 0.12 * d * ft28 / fe * 1e4)
    return dict(l=l, h=h, q=q, M0=M0, Mt=Mt, Ma=Ma, At=At_, Aa=Aa, inf=bars(At_, 2, 3, (10, 12, 14)), sup=bars(Aa, 1, 2, (10, 12, 14)))
POUT = {"16+5 (l = 4,26)": poutrelle(G_ET16, Q_HAB, 4.26, 0.21, 0.05),
        "20+5 (l = 4,74)": poutrelle(G_ET20, Q_HAB, 4.74, 0.25, 0.05),
        "16+5 terrasse (l = 4,26)": poutrelle(G_TER16, Q_TER, 4.26, 0.21, 0.05),
        "20+5 terrasse (l = 4,74)": poutrelle(G_TER20, Q_TER, 4.74, 0.25, 0.05)}
# revue (Caquot minorée + flèche B.6.5,2 complète, j = plancher seul) : 2HA12 → f = 8,7 > 8,5 mm (l = 4,26) ; chapeau 1HA14 → Ma = 9,1 > 8,8 kN·m ⇒ 2HA14 / 1HA16 (taux 0,81–0,83)
POUT_FER = dict(inf=(2, 14, 2 * HA[14]), sup=(1, 16, HA[16]), etr=(6, 0.15))
for v in POUT.values(): v["inf"], v["sup"] = POUT_FER["inf"], POUT_FER["sup"]
# dalle pleine patio 15 cm (4,20 × 2,40, appuyée sur 4 côtés → calcul en bande de 2,40)
lx, ly = 2.40, 4.20
q = qu(G_DP, Q_TER) / 1000; mux = 1 / (8 * (1 + 2.4 * (lx / ly) ** 3))
Mx = mux * q * lx * lx; DP_As, _ = flexion(0.85 * Mx, 1.0, 0.15, 0.12)
# escaliers : paillasse e = 15 cm
def paillasse(lh, H, Gv=7.5, l_horiz_palier=0.0, e=0.15):
    L = math.hypot(lh, H) + l_horiz_palier
    q = qu(Gv, Q_ESC) / 1000; M0 = q * L * L / 8
    At_, _ = flexion(0.85 * M0, 1.0, e, e - 0.025)
    Aa, _ = flexion(0.5 * M0, 1.0, e, e - 0.025)
    return dict(L=L, M0=M0, At=At_, Aa=Aa, e=e)
def G_volee(e, h, g, Lh, H):
    """poids d'une volée (kN/m² en projection horizontale) : paillasse (pente H / Lh), marches (22 kN/m³), carrelage + mortier sur marches et contremarches, enduit"""
    cos = Lh / math.hypot(Lh, H)
    return 25 * e / cos + 22 * h / 2 + (0.44 + 0.40) * (1 + h / g) + 0.20 / cos
def G_palier(e): return 25 * e + 0.44 + 0.40 + 0.36 + 0.20
# géométrie (APD / gen11) : RDC = 2 volées droites de 12 marches 16,7 × 27 (cage x 8,70 → 10,25) avec palier de repos à +2,00 (y 3,77 → 4,77) ;
# étages = escalier en U de 2 × 9 marches 17 × 26 (volées y 8,84 → 10,92, largeurs 1,40 et 1,25), palier d'arrivée y 7,74 → 8,84, palier de repos y 10,92 → 12,00
ESC_GEO = dict(RDC=dict(h=2.00 / 12, g=0.27, n=12, Lh=2.97, H=2.00, larg=1.55, e=0.15),
               ET=dict(h=3.06 / 18, g=0.26, n=9, Lh=2.08, H=1.53, larg=1.40, e=0.18, pal1=1.10, pal2=1.08))
GV_RDC = G_volee(0.15, 2.00 / 12, 0.27, 2.97, 2.00); GV_ET = G_volee(0.18, 3.06 / 18, 0.26, 2.08, 1.53)
ESC_RDC = paillasse(2.97, 2.00, Gv=GV_RDC)
ESC_ET = paillasse(2.08, 1.53, Gv=GV_ET, l_horiz_palier=1.10 + 1.08, e=0.18)
# ferraillage retenu (rév. E) : flèche BAEL B.6.5,2 complète Δft = fgv − fji + fpi − fgi (j = paillasse + marches brutes) ;
# volée 1 RDC HA12 e = 20 (Mt/Mr = 0,87 ; f = 5,6 / 7,9 mm) ; étages HA12 e = 15 (0,75 ; 6,6 / 8,5 mm) — HA14 e = 15 antérieur surabondant
ESC_FER = dict(RDC1=dict(inf=(12, 0.20), sup=(10, 0.20), rep=(8, 0.20)),
               RDC=dict(inf=(12, 0.20), sup=(10, 0.20), rep=(8, 0.20)),
               ET=dict(inf=(12, 0.15), sup=(12, 0.20), rep=(8, 0.20)))
def as_ml(d_, e_): return HA[d_] / e_                  # cm²/ml (e en m)
# réaction d'appui d'une paillasse (kN/ml), ELU et ELS, sur appuis simples (portée horizontale L, charges par segments)
def reaction(segs, side="droite"):
    L = sum(s for s, _ in segs); x = 0; Mg = 0; W = 0
    for s, w in segs: Mg += s * w * (x + s / 2); W += s * w; x += s
    Rd = Mg / L; return Rd if side == "droite" else W - Rd
# poutre palière RDC (+2,00, y = 4,77, entre poteaux 4C′ (8,70) et 5C′ (10,25)) : reçoit la volée 2 et le palier de repos (1,00 m, appuyé au Nord sur le muret de la volée 1)
def poutre_paliere(nom, Lp, b, h, loads, wall=0.0):
    """loads = [(segments G, segments Q, côté de l'appui sur la poutre)] : une paillasse de chaque côté le cas échéant"""
    Rg = sum(reaction(g_, s_) for g_, _, s_ in loads); Rq = sum(reaction(q_, s_) for _, q_, s_ in loads)
    G = Rg + wall + 25 * b * h; Q = Rq
    q_u = qu(G, Q); Mu = q_u * Lp * Lp / 8 / 1000; Vu = q_u * Lp / 2 / 1000
    As, mu = flexion(Mu, b, h); st, tau = etriers(Vu, b, h)
    Tu = 1.35 * (Rg) * 0.15 * Lp / 2 / 1000 + 1.5 * Rq * 0.15 * Lp / 2 / 1000   # torsion : excentricité de l'appui de la paillasse ≈ b/2
    # torsion (BAEL A.5.4) : section creuse équivalente b0 = b/6
    b0 = b / 6; Om = (b - b0) * (h - b0); u = 2 * ((b - b0) + (h - b0))
    tauT = Tu / (2 * Om * b0); tau_c = math.hypot(tau, tauT)
    At_T = Tu / (2 * Om * fsu) * 1e4                  # cm²/m, un brin
    Al_T = Tu * u / (2 * Om * fsu) * 1e4             # cm² longitudinaux répartis
    st = min(st, 15)
    return dict(nom=nom, L=Lp, b=b, h=h, G=G, Q=Q, qu=q_u, Mu=Mu, Vu=Vu, As=As, mu=mu, st=st, tau=tau, Tu=Tu, tauT=tauT, tau_c=tau_c, At_T=At_T, Al_T=Al_T,
                inf=bars(max(As, 3 * HA[12]), 3), sup=(3, 12, 3 * HA[12]))
# volée 1 + palier (+2,00) : dalle portée e = 18 cm, de la longrine d'about LE (y = 0,80) à PP (y = 4,77), portée horizontale 3,97 m
GV_RDC1 = G_volee(0.18, 2.00 / 12, 0.27, 2.97, 2.00)
_v1 = ([(2.97, GV_RDC1), (1.00, G_palier(0.18))], [(2.97, Q_ESC), (1.00, Q_ESC)], "droite")
_v2 = ([(2.97, GV_RDC)], [(2.97, Q_ESC)], "gauche")
PP_RDC = poutre_paliere("PP (RDC, +2,00)", 1.55, .30, .35, [_v1, _v2])
# poutre palière d'étage (mi-niveau +z + 1,53, y = 12,00, entre poteaux 7,60 · 8,70 · 10,25) : reçoit les deux volées en U (réaction côté palier de repos)
_segs_g = [(1.10, G_palier(0.18)), (2.08, GV_ET), (1.08, G_palier(0.18))]; _segs_q = [(s, Q_ESC) for s, _ in _segs_g]
PP_ET = poutre_paliere("PPE (étages, mi-niveau)", 1.55, .30, .35, [(_segs_g, _segs_q, "droite")], wall=W_FAC / 2)
# poteaux : ferraillage de chaque tronçon (sections inchangées) — poteaux_ferraillage.py (modèle 3D, vent RNV 2013 zone II, P-Δ, flexion déviée, ratio ≤ 0,97)
import json as _json
COL_ALL = _json.load(open("/home/user/habdne/adrar/poteaux_ferraillage.json"))
def _xy(c): return f"{c['col']} (x {c['x']:g} ; y {c['y']:g})".replace(".", ",")
COL_RENF = [(_xy(c), c["niv"], f"{int(round(c['a']*100))} × {int(round(c['a']*100))}", c["choix"], c["r0"], c["r"])
            for c in sorted(COL_ALL, key=lambda c: (c["lv"], c["col"])) if c["choix"] != "4HA14"]

if __name__ == "__main__":
    print(f"G16={G_ET16:.2f} G20={G_ET20:.2f} Gter16={G_TER16:.2f} Gdp={G_DP:.2f} σs(FP)={sig_s_FP:.1f}")
    for b_ in BEAMS:
        print(f"{b_['name']:3} {b_['lvl']:7} {int(b_['b']*100)}×{int(b_['h']*100)} qu={b_['qu']:.1f} Mt={b_['Mt']*1000:.1f} Ma={b_['Ma']*1000:.1f} "
              f"At={b_['At']:.2f}→{bstr(b_['inf'])} Aa={b_['Aa']:.2f}→{bstr(b_['sup'])} st={b_['st']} τ={b_['tau']:.2f}")
    print("console", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in CONS.items()})
    for c in COLS: print(c["nm"], f"Nu={c['Nu']:.2f} λ={c['lam']:.1f} α={c['alpha']:.3f} Areq={c['Areq']:.2f} A={c['A']:.2f} → {c['ch']}")
    for f_ in FOOTR: print(f_["n"], f_["t"], f_["B"], f_["L"], f"h={f_['h']} σ={f_['sig']:.3f} Ax={f_['Ax']:.2f} {f_['nx']} | Ay={f_['Ay']:.2f} {f_['ny']} Mred={f_['Mred']:.3f}")
    for j in JUMR: print(j)
    print("F1", F1)
    for r in RED: print(r["n"], f"Mu={r['Mu']:.3f} As={r['As']:.2f} μ={r['mu']:.3f} → {bstr(r['sup'])}")
    for k, v in POUT.items(): print(k, f"Mt={v['Mt']*1000:.2f} At={v['At']:.2f}→{bstr(v['inf'])} Aa={v['Aa']:.2f}→{bstr(v['sup'])}")
    print("dalle patio As/ml", round(DP_As, 2), "esc RDC", {k: round(v, 3) for k, v in ESC_RDC.items()}, "esc étage", {k: round(v, 3) for k, v in ESC_ET.items()})
