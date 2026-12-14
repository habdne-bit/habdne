# Vérification indépendante des fondations (STR-01) — descente de charges recalculée et contrôles BAEL 91 mod. 99 / DTR BC 2.331.
# Le script relit les charges linéiques des poutres de strcalc.py et refait chaque contrôle sans réutiliser les résultats de STR-01.
import math, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import strcalc as K
B_ = {b["name"]: b for b in K.BEAMS}
XS = [0.0, 3.00, 5.85, 8.70, 10.25]
SIG_SOL = 0.15                      # MPa, hypothèse de STR-01 (à confirmer par le rapport géotechnique)
GAM_T, GAM_B = 18.0, 25.0           # kN/m³ remblai, béton armé
FF = 1.50                           # profondeur du fond de fouille (m) sous ±0,00
W_MIT = 2.8 * 2.66                  # mur mitoyen aveugle double paroi (kN/ml) par étage : 7,4
W_MIT_RDC = 2.8 * 3.60              # mur mitoyen du RDC sur longrine (kN/ml) : 10,1

def reactions(xs, q):
    """réactions d'appui par longueurs afférentes"""
    n = len(xs); R = {}
    for i, x in enumerate(xs):
        l = ((xs[i] - xs[i - 1]) if i > 0 else 0) / 2 + ((xs[i + 1] - xs[i]) if i < n - 1 else 0) / 2
        R[x] = q * l          # pas de 2e majoration : la continuité (×1,10) est déjà dans la charge linéique (row_load)
    return R

N = {}          # (x, y) -> [G, Q] en kN, au niveau de l'arase des fondations
def add(p, g, q=0.0):
    v = N.setdefault((round(p[0], 2), round(p[1], 2)), [0.0, 0.0]); v[0] += g; v[1] += q

# --- étages courants et terrasse : files A (−1,20), C, D, E
TIP = {}        # charges en about de console (x) -> [G, Q]
for lv in ("P", "P", "T"):
    for nm, y, xs in [(lv + "1", -1.2, XS), (lv + "2", 3.0, XS), (lv + "3", 7.74, [0, 5.85, 8.70, 10.25]),
                      (lv + "4", 12.0, [0, 3.0, 5.85, 7.60, 8.70, 10.25])]:
        b = B_[nm]
        for x, r in reactions(xs, b["G"]).items():
            rq = reactions(xs, b["Q"])[x]
            if y == -1.2: TIP.setdefault(x, [0, 0]); TIP[x][0] += r; TIP[x][1] += rq
            else: add((x, y), r, rq)
# murs mitoyens (files 1 et 5) sur chaînages, par étage (+4,00, +7,06, +10,12) et acrotère en terrasse
for xm in (0.0, 10.25):
    ys = [-1.2, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [-1.2, 3.0, 7.74, 12.0]
    for w in (W_MIT, W_MIT, W_MIT, 1.2 * 2.8):
        for y, r in reactions(ys, w + 25 * .3 * .3).items():
            if y == -1.2: TIP[xm][0] += r
            else: add((xm, y), r)
# poteaux d'étage 30×30 (3 niveaux)
for (x, y) in [(x, y) for y in (3.0, 7.74, 12.0) for x in XS if not (y == 7.74 and x == 3.0)] + [(8.70, 4.77), (10.25, 4.77), (7.60, 12.0)]:
    add((x, y), 3 * 0.09 * 3.06 * 25)
for x in XS: TIP[x][0] += 3 * 0.09 * 3.06 * 25
# escalier d'étage (trémie 7,60-10,25 × 7,74-12) : supplément par rapport au plancher courant, 2 niveaux
for p in [(8.70, 7.74), (10.25, 7.74), (7.60, 12.0), (10.25, 12.0)]:   # angle 4′/D sans poteau : reporté sur 4/D par P3
    add(p, 2 * (8.2 - 5.25) * 2.65 * 4.26 / 4, 2 * (2.5 - 1.5) * 2.65 * 4.26 / 4)

# --- plancher +4,00 : files B, C, D, E (la file A, NA, porte sur les abouts de console)
for nm, y, xs in [("NB", 0.0, XS), ("NC", 3.0, XS), ("ND", 7.74, XS), ("NE", 12.0, [0, 3.0, 5.85, 7.60, 8.70, 10.25])]:
    b = B_[nm]
    for x, r in reactions(xs, b["G"]).items(): add((x, y), r, reactions(xs, b["Q"])[x])
for x, r in reactions(XS, B_["NA"]["G"]).items():
    TIP[x][0] += r; TIP[x][1] += reactions(XS, B_["NA"]["Q"])[x]
# escalier RDC (trémie 8,70-10,25 × 3,00-7,74) : 1,55 × 4,74, G 7,5 / Q 2,5, réparti sur 6 poteaux (C, C′, D)
for p in [(8.70, 3.0), (10.25, 3.0), (8.70, 4.77), (10.25, 4.77), (8.70, 7.74), (10.25, 7.74)]:
    add(p, 7.5 * 1.55 * 4.74 / 6, 2.5 * 1.55 * 4.74 / 6)
# --- consoles 40×80 (a = 1,20, contrepoids B→C, L = 3,00) : R_B = P(1 + a/L) + poids propre, R_C = −P·a/L
a, L = 1.20, 3.00
for x, (g, q) in TIP.items():
    gc = 25 * 0.40 * 0.60 * a + 25 * 0.40 * 0.80 * L              # poids propre de la console
    add((x, 0.0), g * (1 + a / L) + gc * 0.75, q * (1 + a / L))
    add((x, 3.0), -g * a / L + gc * 0.25, -q * a / L)
# --- poteaux RDC 35×35 (arase de la semelle −1,10 à +4,00) et longrines (30×40 et 35×60)
for p in list(N.keys()): add(p, 0.35 * 0.35 * 5.10 * 25)
# murs mitoyens du RDC et longrines périphériques (charges réparties par les longrines)
for xm in (0.0, 10.25):
    ys = [0, 3.0, 4.77, 7.74, 12.0] if xm == 10.25 else [0, 3.0, 7.74, 12.0]
    for y, r in reactions(ys, W_MIT_RDC + 25 * .3 * .4).items(): add((xm, y), r)
for y, r in reactions([0, 3.0, 5.85, 7.60, 8.70, 10.25], W_MIT_RDC + 25 * .3 * .4).items(): add((y, 12.0), r)

# ------------------------------------------------------------------ fondations telles que dessinées (STR-01)
FOOT = {f["n"]: f for f in K.FOOTR}
COLMAP = {"S1": (3.0, 3.0), "S2": (5.85, 3.0), "S3": (5.85, 7.74), "S4": (3.0, 7.74), "E1": (0.0, 3.0), "E2": (0.0, 7.74),
          "E3": (3.0, 0.0), "E4": (5.85, 0.0), "E5": (3.0, 12.0), "E6": (5.85, 12.0), "A1": (0.0, 0.0), "A2": (0.0, 12.0)}
TIE = {"E1": 3.0, "E2": 3.0, "E3": 3.0, "E4": 3.0, "E5": 4.26, "E6": 4.26, "A1": 3.0, "A2": 3.0}   # portée de la longrine de redressement
ls_phi = 400 / (4 * 0.6 * 1.5 ** 2 * K.ft28)             # longueur de scellement droit / Φ (BAEL A.6.1,23) ≈ 35,3

def check_isolee(n):
    f = FOOT[n]; g, q = N[COLMAP[n]]; Ns = (g + q) / 1000; Nu = (1.35 * g + 1.5 * q) / 1000
    B, Lf, h = f["B"], f["L"], f["h"]; d = h - 0.05; A = B * Lf
    P0 = A * (h * GAM_B + (FF - 0.10 - h) * GAM_T) / 1000              # semelle + remblai (MN)
    out = dict(n=n, Ns_dessin=f["N"], Ns=Ns, Nu=Nu, B=B, L=Lf, h=h)
    if f["t"] == "I":
        R = Ns; ex = 0
        sig = (R + P0) / A
        Ax = Ns * (B - 0.35) / (8 * d * K.sig_s_FP) * 1e4; Ay = Ns * (Lf - 0.35) / (8 * d * K.sig_s_FP) * 1e4
    else:
        Bp = B if f["t"] == "Ex" else Lf; Ba = Lf if f["t"] == "Ex" else B
        if f["t"] == "A": Bp = Ba = B
        e = (Bp - 0.35) / 2; l = TIE[n]
        R = Ns * l / (l - e)                                           # réaction majorée par le redressement
        sig = (R + P0) / A
        p = R / A * 1000                                                # kPa
        c = Bp - 0.35                                                   # porte-à-faux unique (poteau en rive)
        M_perp = p * Ba * c * c / 2 / 1000                              # MN·m sur toute la largeur Ba
        A_perp = M_perp / (0.9 * d * K.sig_s_FP) * 1e4
        A_par = R * (Ba - 0.35) / (8 * d * K.sig_s_FP) * 1e4 if f["t"] != "A" else A_perp
        Ax, Ay = (A_perp, A_par) if f["t"] == "Ex" else (A_par, A_perp)
        if f["t"] == "A": Ax = Ay = A_perp
        Mser = Ns * e                                                   # longrine de redressement, ELS
        out.update(R=R, e=e, Mred=Mser, As_LR_ELS=Mser / (0.9 * 0.55 * K.sig_s_FP) * 1e4)
    # poinçonnement (BAEL A.5.2,42) : Qu ≤ 0,045 uc h fc28 / γb
    a0 = 0.35 + 2 * h
    Qu = Nu * (1 - min(a0 * a0, A) / A)
    Qlim = 0.045 * 2 * (0.35 + 0.35 + 2 * h) * h * K.fc28 / 1.5
    out.update(P0=P0, sig=sig, Ax=Ax, Ay=Ay, Ax_dessin=f["Ax"], Ay_dessin=f["Ay"], Qu=Qu, Qlim=Qlim,
               d_min=((max(B, Lf) - 0.35) / 4 if f["t"] == "I" else None))
    return out

def jumelee(nm, y, B, h=0.40, x0=8.15, x1=10.25):
    g4, q4 = N[(8.70, y)]; g5, q5 = N[(10.25, y)]
    N4, N5 = (g4 + q4) / 1000, (g5 + q5) / 1000
    xr = (N4 * 8.70 + N5 * 10.25) / (N4 + N5); xc = (x0 + x1) / 2; Lj = x1 - x0
    e = xr - xc; A = Lj * B
    P0 = A * (h * GAM_B + (FF - 0.10 - h) * GAM_T) / 1000
    Ntot = N4 + N5 + P0
    smax = Ntot / A * (1 + 6 * abs(e) / Lj) if abs(e) <= Lj / 6 else 2 * Ntot / (3 * B * (Lj / 2 - abs(e)))
    return dict(n=nm, N4=N4, N5=N5, xr=xr, xc=xc, e=e, smoy=Ntot / A, smax=smax)

if __name__ == "__main__":
    print(f"σs FP = {K.sig_s_FP:.1f} MPa ; ls = {ls_phi:.1f} Φ")
    print("\n# Descente de charges (G, Q en kN à l'arase)")
    for k in sorted(N): print(k, [round(v) for v in N[k]], "Nser =", round(sum(N[k])), "kN")
    print("\n# Semelles isolées / excentrées")
    for n in COLMAP:
        r = check_isolee(n)
        s = (f"{n}: N dessin {r['Ns_dessin']:.2f} → recalculé {r['Ns']:.3f} MN | σ = {r['sig']:.3f} MPa (P0 {r['P0']*1000:.0f} kN)"
             f"{' R=' + format(r['R'], '.3f') if 'R' in r else ''} | Ax {r['Ax_dessin']:.1f}→{r['Ax']:.1f} Ay {r['Ay_dessin']:.1f}→{r['Ay']:.1f} cm²"
             f" | poinç. Qu {r['Qu']*1000:.0f} / {r['Qlim']*1000:.0f} kN")
        if "Mred" in r: s += f" | LR Mser {r['Mred']*1000:.0f} kN·m As(ELS) {r['As_LR_ELS']:.1f} cm²"
        print(s)
    print("\n# Semelles jumelées files 4-5 (x 8,15 → 10,25)")
    for (nm, y, Bj) in [("J1", 0.0, 1.0), ("J2", 3.0, 1.0), ("J3", 4.77, 1.0), ("J4", 7.74, 1.30)]:
        j = jumelee(nm, y, Bj)
        print(f"{nm}: N4 {j['N4']:.3f} N5 {j['N5']:.3f} résultante x={j['xr']:.2f} centre {j['xc']:.2f} e={j['e']:+.3f} σmoy {j['smoy']:.3f} σmax {j['smax']:.3f}")
    gE = [N[(x, 12.0)] for x in (7.60, 8.70, 10.25)]
    NF = sum(sum(v) for v in gE) / 1000
    print(f"\n# F1 : N = {NF:.3f} MN (dessin {K.F1['N']}) σ ≈ {(NF + 3.15 * (0.4 * 25 + 1.0 * 18) / 1000) / 3.15:.3f} MPa ; excentrée de 0,325 m vers le mitoyen Sud")

    # ---- bilan global et radier
    tot = sum(sum(v) for v in N.values()) / 1000
    totu = sum(1.35 * v[0] + 1.5 * v[1] for v in N.values()) / 1000
    xr = sum(k[0] * sum(v) for k, v in N.items()) / 1000 / tot; yr = sum(k[1] * sum(v) for k, v in N.items()) / 1000 / tot
    need = tot / SIG_SOL
    print(f"\n# Bilan : ΣNser = {tot:.2f} MN, ΣNu = {totu:.2f} MN ; résultante x = {xr:.2f} (centre 5,125) y = {yr:.2f} (centre 6,00)")
    print(f"surface de semelles nécessaire (sans poids propre) ≈ {need:.1f} m² = {need / (10.25 * 12) * 100:.0f} % de l'emprise 123 m²")
    Ar = 10.25 * 12; hr = 0.40; Pr = Ar * hr * 25 / 1000 + 45 * 0.5 * 0.5 * 25 / 1000 * 0 
    nerv = (2 * 12 + 3 * 12 + 4 * 10.25 + 2 * 10.25) * 0.50 * 0.80 * 25 / 1000      # nervures 50×(120−40)
    G0 = Ar * hr * 25 / 1000 + nerv + Ar * 0.10 * 22 / 1000                          # radier + nervures + dallage/forme
    ex, ey = xr - 5.125, yr - 6.0
    sm = (tot + G0) / Ar; smax = sm * (1 + 6 * abs(ex) / 10.25 + 6 * abs(ey) / 12)
    print(f"radier nervuré : poids propre {G0:.2f} MN, σmoy = {sm:.3f} MPa, σmax ≈ {smax:.3f} MPa (ex {ex:+.2f}, ey {ey:+.2f})")
    Numax = max(1.35 * v[0] + 1.5 * v[1] for v in N.values()) / 1000
    for h in (0.40, 0.45, 0.50):
        print(f"poinçonnement dalle seule h={h}: Qlim = {0.045 * 4 * (0.35 + h) * h * 25 / 1.5:.3f} MN vs Nu max {Numax:.3f} MN")
