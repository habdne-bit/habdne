# STR-01 rév. D — semelles isolées sous TOUS les poteaux.
# Données : σ̄ sol = 2,0 bar (rapport géotechnique ; 1,5 bar avant le rapport) ; fond de fouille −1,20 ; murs mitoyens simples ; console de 1,20 conservée ;
# les semelles peuvent déborder sous la rue (Nord, file B) et chez le voisin Sud (file E) : elles y sont CENTRÉES.
# Restent excentrées : files 1 (mitoyen Ouest) et 5 (mitoyen Est), redressées par longrines vers la file voisine.
# BAEL 91 mod. 99 / CBA 93 (fissuration préjudiciable en fondation), DTR B.C 2.33.1.
import io, contextlib, math, itertools
with contextlib.redirect_stdout(io.StringIO()):
    import semiso as S
K = S.K; N = S.N
# σ̄ = 2,0 bar ; dimensionnement à 0,97 σ̄ (marge de 3 %, même règle que les poteaux)
SIG = 200.0; SIGD = 0.97 * SIG; QDAL = 5.0; A0 = 0.35; O = A0 / 2; GAP = 0.02; FS = 0.05          # jeu mini 2 cm (joint polystyrène entre semelles voisines)
GB, GT, GD = 25.0, 18.0, 22.0
def q0(h): return h * GB + (0.95 - h) * GT + 0.10 * GD      # semelle (sous-face −1,10) + remblai jusqu'à −0,15 + dallage (charges permanentes)
# QDAL : surcharge d'exploitation du dallage des commerces au droit des semelles (borne haute 5 kPa), comptée dans σ mais pas dans les poids stabilisants
def Ns(p): return sum(N[p]) / 1000
def Nu(p): g, q = N[p]; return (1.35 * g + 1.5 * q) / 1000
def up(v, s=0.05): return math.ceil(round(v / s, 6)) * s

# ------------------------------------------------------------------ disposition retenue : poteau -> (Bx, By, partenaire de redressement)
# Bx = dimension ⊥ au mitoyen (files 1 et 5) ; By déduite de σ̄ ; rév. H : 1D redressée vers 2D (poteau continu, ossature classique) ; centres en y sur l'axe du poteau (y = 0,175 et 11,825 sur les files B et E).
LAY = {
    (0.0, 0.0): (1.50, None, (3.0, 0.0)), (0.0, 3.0): (1.50, None, (3.0, 3.0)), (0, 7.74): (1.50, None, (3.0, 7.74)), (0, 12.0): (1.50, None, (3.0, 12.0)),
    (10.25, 0.0): (0.80, None, (8.7, 0.0)), (10.25, 3.0): (0.95, None, (8.7, 3.0)), (10.25, 4.77): (1.00, None, (8.7, 4.77)),
    (10.25, 7.74): (0.80, None, (8.7, 7.74)), (10.25, 12.0): (0.80, None, (8.7, 12.0)),
    (8.7, 0.0): (1.30, None, None), (8.7, 3.0): (0.95, None, None), (8.7, 4.77): (0.70, 0.70, None), (8.7, 7.74): (1.30, None, None),
    (8.7, 12.0): (0.90, None, None), (7.6, 12.0): (0.90, None, None),
    (3.0, 0.0): (None, None, None), (5.85, 0.0): (None, None, None), (3.0, 3.0): (None, None, None), (5.85, 3.0): (None, None, None),
    (3.0, 7.74): (None, None, None), (5.85, 7.74): (None, None, None), (3.0, 12.0): (None, None, None), (5.85, 12.0): (None, None, None),
}
def cpos(p): return (min(max(p[0], O), 10.25 - O), min(max(p[1], O), 12 - O))

def design():
    F = {}
    # 1) semelles excentrées : réaction amplifiée R = N·l/(l − e)
    RELIEF = {p: 0.0 for p in N}
    for p, (Bx, By, pp) in LAY.items():
        cx, cy = cpos(p)
        if pp is None: continue
        e = Bx / 2 - O; l = abs(cx - pp[0])
        F[p] = dict(e=e, l=l, pp=pp, fac=l / (l - e))
        RELIEF[pp] += Ns(p) * e / (l - e)
    out = {}
    for p, (Bx, By, pp) in LAY.items():
        cx, cy = cpos(p); n = Ns(p); nu = Nu(p)
        fac = F[p]["fac"] if p in F else 1.0
        R = n * fac; Ru = nu * fac
        Rc = R - RELIEF[p] / 2 if pp is None else R         # 50 % de l'allègement pour les semelles partenaires
        h = 0.40
        for _ in range(40):
            if Bx is None:                                    # carrée centrée
                B = up(math.sqrt(Rc * 1000 / (SIGD - q0(h) - QDAL))); bx = by = B
            elif By is None:
                bx = Bx; by = up(Rc * 1000 / (SIGD - q0(h) - QDAL) / bx)
            else: bx, by = Bx, By
            dx = (bx - A0) / 2 if pp is not None else (bx - A0) / 4
            dy = (by - A0) / 4
            hn = max(0.40, up(max(dx, dy) + FS))
            if abs(hn - h) < 1e-9: break
            h = hn
        fx = cx + ((bx / 2 - O) if p[0] == 0.0 else -(bx / 2 - O) if p[0] == 10.25 else 0.0)
        sig = Rc * 1000 / (bx * by) + q0(h) + QDAL
        d = h - FS
        # aciers : bielles dans le sens centré ; console dans le sens excentré
        if pp is None:
            Asx = max(Ru * (bx - A0) / (8 * d * 348), R * (bx - A0) / (8 * d * K.sig_s_FP)) * 1e4
        else:
            c = bx - A0; Mser = R / (bx * by) * by * c * c / 2; Mu = Ru / (bx * by) * by * c * c / 2
            Asx = max(Mu / (0.9 * d * 348), Mser / (0.9 * d * K.sig_s_FP)) * 1e4
        Asy = max(Ru * (by - A0) / (8 * d * 348), R * (by - A0) / (8 * d * K.sig_s_FP)) * 1e4
        Wf = bx * by * q0(h) / 1000                          # poids semelle + terres (MN)
        out[p] = dict(p=p, Ns=n, Nu=nu, R=R, Rc=Rc, bx=bx, by=by, h=h, fx=fx, fy=cy, sig=sig, Asx=Asx, Asy=Asy,
                      ecc=p in F, relief=RELIEF[p], Gmin=N[p][0] / 1000 + Wf - RELIEF[p], **({k: F[p][k] for k in ("e", "l", "pp", "fac")} if p in F else {}))
    return out
FT = design()

def box(c): return (c["fx"] - c["bx"] / 2, c["fx"] + c["bx"] / 2, c["fy"] - c["by"] / 2, c["fy"] + c["by"] / 2)
def clashes(gap=GAP):
    res = []
    for a, b in itertools.combinations(FT, 2):
        A, B = box(FT[a]), box(FT[b])
        gx = max(B[0] - A[1], A[0] - B[1]); gy = max(B[2] - A[3], A[2] - B[3])
        if gx < gap - 1e-6 and gy < gap - 1e-6: res.append((a, b, round(gx, 3), round(gy, 3)))
    return res

# ------------------------------------------------------------------ longrines de redressement (files 1 et 5)
LR = []
for p, c in FT.items():
    if not c["ecc"]: continue
    Mser = c["Ns"] * c["e"] * 1000; Mu = c["Nu"] * c["e"] * 1000; Vu = c["Nu"] * c["e"] / (c["l"] - c["e"]) * 1000
    b, h = (0.35, 0.70) if Mser > 120 else (0.30, 0.60)   # largeur ≤ poteau RDC 35 × 35 (demande du maître d'ouvrage)
    d = h - FS
    As = max(Mser / 1000 / (0.9 * d * K.sig_s_FP) * 1e4, K.flexion(Mu / 1000, b, h, d)[0], 0.23 * b * d * K.ft28 / K.fe * 1e4)
    LR.append(dict(p=p, pp=c["pp"], l=c["l"], e=c["e"], Mser=Mser, Mu=Mu, Vu=Vu, b=b, h=h, As=As, tau=Vu / 1000 / (b * d)))

def bars_n(As, B, dias=(12, 14, 16)):           # nombre de barres sur la largeur B (espacement 10 à 20 cm)
    for dm in dias:
        n = max(math.ceil(As / K.HA[dm]), math.ceil((B - 0.10) / 0.20) + 1)
        if (B - 0.10) / (n - 1) >= 0.10: return n, dm
    return math.ceil(As / K.HA[16]), 16
def bars_l(As, b):
    nl = 3 if b <= 0.30 else 4
    for dm in (14, 16, 20, 25):
        n = max(math.ceil(As / K.HA[dm]), 3)
        if n <= nl: return [(n, dm)]
    return [(nl, 25), (max(2, math.ceil((As - nl * K.HA[25]) / K.HA[20])), 20)]
for r in LR:
    r["sup"] = bars_l(r["As"], r["b"]); r["inf"] = [(3, 12)] if r["b"] <= 0.30 else [(3, 14)]
    r["st"] = 15 if r["tau"] > 0.6 else 20

VOL = sum(c["bx"] * c["by"] * c["h"] for c in FT.values())
VOL_LR = sum(r["b"] * r["h"] * (r["l"] - 0.30) for r in LR)
VOL_STR01C = 57.0                      # pour comparaison (rév. C)

if __name__ == "__main__":
    print(f"ΣNser = {sum(Ns(p) for p in N):.2f} MN")
    for p in S.COLS:
        c = FT[p]
        print(f"{str(p):14} N {c['Ns']*1000:4.0f} R {c['R']*1000:4.0f} Rc {c['Rc']*1000:4.0f}  {c['bx']:.2f} × {c['by']:.2f}  h {c['h']:.2f}  σ {c['sig']:5.1f} "
              f"Asx {c['Asx']:5.1f} → {bars_n(c['Asx'], c['by'])}  Asy {c['Asy']:5.1f} → {bars_n(c['Asy'], c['bx'])}  G+W−allègement {c['Gmin']*1000:5.0f}"
              + (f"  [exc. e {c['e']:.3f} l {c['l']:.3f} ×{c['fac']:.3f}]" if c["ecc"] else ""))
    for r in LR: print(f"LR {r['p']}→{r['pp']} l {r['l']:.2f} e {r['e']:.3f} Mser {r['Mser']:.0f} Mu {r['Mu']:.0f} Vu {r['Vu']:.0f} {int(r['b']*100)}×{int(r['h']*100)} As {r['As']:.1f} {r['sup']} τ {r['tau']:.2f}")
    print("conflits :", clashes())
    print(f"béton semelles {VOL:.1f} m³ + LR {VOL_LR:.1f} m³")
    print("débord max sous la rue :", max(-box(c)[2] for c in FT.values()), " chez le voisin Sud :", max(box(c)[3] - 12 for c in FT.values()))
