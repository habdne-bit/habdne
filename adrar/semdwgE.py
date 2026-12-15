# STR-01 rév. E — semelles isolées, hauteurs optimisées après contre-expertise (expert_semelles.py / expertise_fondations.md).
# Réutilise la mise en page de semdwg.py (rév. D) avec les résultats de l'expertise :
#  - charges de calcul = enveloppe (descente, modèle 3D PyNite) ; - semelles calculées en flexion (consoles) avec contrôles
#    de l'effort tranchant sans armatures, du poinçonnement, de σbc et de σs (FP) ; - critère de raideur p max ≤ 1,20 p moy (Winkler K = 40) ;
#  - longrines 1D et 5B renforcées (insuffisance relevée).
import io, contextlib, types, math
with contextlib.redirect_stdout(io.StringIO()):
    import semelles as SM
    import expert_semelles as EX
    res, NsD, NuD, F, RELIEF = EX.optimise()
K = SM.K
import json
_ARC = json.load(open("/home/user/habdne/adrar/revD_archive.json"))      # rév. D telle que publiée (planche str1d)
import strcalc as K_
def kp(p): return (round(float(p[0]), 2), round(float(p[1]), 2))
FT = {}
for p0 in SM.FT:
    p = kp(p0); r = res[p]; c0 = SM.FT[p0]
    dx, dy = r["dirs"]["x"], r["dirs"]["y"]
    FT[p0] = dict(c0, bx=r["bx"], by=r["by"], h=r["h"], fx=r["fx"], fy=r["fy"], sig=r["sig"], Ns=r["Ns"], R=r["R"], fac=r["fac"],
                  Asx=dx["As"], Asy=dy["As"], bxb=dx["bars"], byb=dy["bars"], tau=max(dx["tau"], dy["tau"]), punch=r["punch"], h0=_ARC["h"][f"{p[0]:.2f};{p[1]:.2f}"],
                  src=r["src"], rep=dx.get("rep", False))
LR = []
for r in SM.LR:
    r = dict(r); p = kp(r["p"])
    if p == (0.0, 7.74): r.update(h=0.80)               # 1D : 40×70 insuffisant (34,4 > 32,2 cm²) → 40×80, 4HA25 + 4HA20 (29,1 ≤ 32,2)
    if p == (10.25, 0.0): r.update(sup=[(3, 20)])       # 5B : 6,0 cm² requis pour 6,0 fournis (sans marge) → 3HA20 (9,4)
    if p == (10.25, 12.0): r.update(sup=[(3, 16)])      # 5E : 4,64 > 4,62 cm² → 3HA16 (6,0)
    if p == (0.0, 12.0): r.update(sup=[(3, 25)])        # 1E (35 × 70) : 12,64 > 12,57 cm² → 3HA25 (14,7)
    e = F[p]["e"]; Ms, Mu = NsD[p] * e, NuD[p] * e; d = r["h"] - 0.08
    r.update(e=e, Mser=Ms * 1000, Mu=Mu * 1000, Vu=Mu * 1000 / (r["l"] - e),
             As=max(EX.els_As(Ms, r["b"], d)[0], EX.elu_As(Mu, r["b"], d)[0]))
    assert sum(n * K.HA[dm] for n, dm in r["sup"]) >= r["As"], p
    LR.append(r)
def box(c): return (c["fx"] - c["bx"] / 2, c["fx"] + c["bx"] / 2, c["fy"] - c["by"] / 2, c["fy"] + c["by"] / 2)
M = types.SimpleNamespace(FT=FT, LR=LR, K=K, O=SM.O, N=SM.N, Ns=lambda p: NsD[kp(p)], cpos=SM.cpos, box=box, bars_n=SM.bars_n,
                          VOL=sum(c["bx"] * c["by"] * c["h"] for c in FT.values()), VOL_LR=sum(r["b"] * r["h"] * (r["l"] - 0.30) for r in LR))
V_D = _ARC["VOL"]

src = open("/home/user/habdne/adrar/semdwg.py").read()
src = src.replace("with contextlib.redirect_stdout(io.StringIO()):\n    import semelles as M\n", "")
def bstr(b): n, dm, e, a = b; return f"{n}HA{dm} e = {f'{e*100:g}'.replace('.', ',')}"
R_ = [
    ('f"{M.bars_n(M.FT[(5.85, 7.74)][\'Asx\'], 2.40)[0]}HA12 dans chaque sens, crochets à 90°"',
     'f"∥ x : {bstr(M.FT[(5.85, 7.74)][\'bxb\'])} · ∥ y : {bstr(M.FT[(5.85, 7.74)][\'byb\'])}"'),
    ('f"// x : {M.bars_n(ce[\'Asx\'], ce[\'by\'])[0]}HA{M.bars_n(ce[\'Asx\'], ce[\'by\'])[1]} · // y : {M.bars_n(ce[\'Asy\'], ce[\'bx\'])[0]}HA{M.bars_n(ce[\'Asy\'], ce[\'bx\'])[1]} · LR haut {bs(lre[\'sup\'])}"',
     'f"∥ x (répartition) : {bstr(ce[\'bxb\'])} · ∥ y : {bstr(ce[\'byb\'])} · LR haut {bs(lre[\'sup\'])}"'),
    ('c = M.FT[p]; bx_ = M.bars_n(c["Asx"], c["by"]); by_ = M.bars_n(c["Asy"], c["bx"])', 'c = M.FT[p]'),
    ('f"{f(c[\'bx\'])} × {f(c[\'by\'])}", f(c["h"]), f(c["sig"] / 1000, 3), f"{bx_[0]}HA{bx_[1]} ({f(c[\'Asx\'], 1)} cm²)", f"{by_[0]}HA{by_[1]} ({f(c[\'Asy\'], 1)} cm²)"])',
     'f"{f(c[\'bx\'])} × {f(c[\'by\'])}", f"{f(c[\'h0\'])} → <b>{f(c[\'h\'])}</b>", f(c["sig"] / 1000, 3), bstr(c["bxb"]) + (" (répart.)" if c["rep"] else f" ({f(c[\'Asx\'], 1)} cm²)"), f"{bstr(c[\'byb\'])} ({f(c[\'Asy\'], 1)} cm²)", f(c["tau"]), f(c["punch"])])'),
    ('"Bx × By (m)", "h (m)", "σ sol (MPa)", "Aciers ∥ x", "Aciers ∥ y"]', '"Bx × By (m)", "h rév. D → rév. E (m)", "σ sol (MPa)", "Aciers ∥ x", "Aciers ∥ y", "τu (MPa) ≤ 1,17", "Qu / Qlim"]'),
    ('"Semelles centrées : méthode des bielles, hauteur utile d ≥ (B − b)/4 (semelle rigide). ',
     '"<b>Charges (données du maître d\'ouvrage, DTR B.C 2.2) :</b> planchers à entrevous polystyrène 16+5 / 20+5 (2,00 / 2,10 kN/m²) ; murs et cloisons en brique creuse 10 et 15 cm, '
     'cloisons mesurées sur plan = ' + f"{K_.CLOIS:.2f}".replace(".", ",") + ' kN/m² ; façade brique 15 enduite. '
     '<b>Rév. E (après contre-expertise) :</b> charges de calcul = enveloppe de la descente et d\'un modèle 3D du portique (PyNiteFEA) ; '
     'semelles calculées en flexion (méthode des consoles, section à 0,35 b de l\'axe), sans armature d\'effort tranchant (τu ≤ 0,07 fc28/γb = 1,17 MPa, BAEL A.5.2,2), '
     'poinçonnement vérifié (BAEL A.5.2,42), σbc ≤ 15 MPa et σs ≤ 201,6 MPa à l\'ELS ; la condition d ≥ (B − b)/4 n\'est que la condition d\'emploi de la méthode des bielles, non une exigence générale ; '
     'raideur contrôlée par un calcul de plaque sur sol de Winkler (K = 40 MN/m³, hypothèse) : p max ≤ 1,20 p moy. '),
    ('page("str1d", "STR-01 rév. D — Fondations : semelles isolées (variante remplacée par la rév. E : hauteurs optimisées après contre-expertise)"',
     'page("str1", "STR-01 rév. E — Fondations : semelles isolées sous tous les poteaux, hauteurs optimisées après contre-expertise"'),
]
for a, b in R_:
    assert src.count(a) == 1, a
    src = src.replace(a, b)
src = src.replace('"jeu minimal entre semelles : 2 cm (joint polystyrène)"', f'"béton des semelles : rév. D {V_D:.1f} m³ → rév. E {M.VOL:.1f} m³".replace(".", ",")')
_R0 = {}
for c_ in K_.COL_ALL:
    if c_["lv"] == 0 and c_["choix"] != "4HA14": _R0.setdefault(c_["choix"], []).append(c_["col"].replace("'", "′"))
_amorce = "4HA14" + "".join(f", sauf {v} sous {', '.join(sorted(_R0[v]))}" if i == 0 else f" et {v} sous {', '.join(sorted(_R0[v]))}" for i, v in enumerate(sorted(_R0)))
src = src.replace("avec les aciers des poteaux du RDC (4HA14)", f"avec les aciers des poteaux du RDC : {_amorce} (voir STR-05)")
src = src.replace('"<li><b>Amorces :</b>', '"<li><b>Charge du dallage :</b> les pressions ne comptent pas la surcharge d\'exploitation du RDC posée sur le dallage au droit des semelles ; '
                  'avec 2,5 à 5 kPa le dépassement atteindrait au plus 2,8 % de σ̄ sur quelques semelles : à reprendre si l\'étude de sol confirme 1,5 bar sans marge.</li>"\n          "<li><b>Amorces :</b>')
exec(src)
print(f"béton semelles {V_D:.1f} → {M.VOL:.1f} m³ ; σ max {max(c['sig'] for c in FT.values()):.1f} kPa ; h : " + ", ".join(f"{c['h']:.2f}" for c in FT.values()))
