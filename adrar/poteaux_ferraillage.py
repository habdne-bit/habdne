# Ferraillage longitudinal de chaque tronçon de poteau (sections conservées : 35 × 35 au RDC, 30 × 30 aux étages).
# Modèle 3D de poteaux_verif.py (diaphragme rigide, vent RNV 2013 zone II, P-Δ), toutes combinaisons (ELU, ELU + W, 1,35 G + 1,5 W + Q, G + 1,5 W),
# flexion composée déviée avec e_a et e2 (BAEL A.4.3 / A.4.4), interaction linéaire My + Mz ≤ Mr(Nu).
# Règle de choix : plus petite disposition de la liste OPTS donnant un ratio ≤ 0,97 (marge de 3 % sur la limite 1,00).
import io, contextlib, math, json
with contextlib.redirect_stdout(io.StringIO()):
    import poteaux_verif as PV
OUT = "/home/user/habdne/adrar/poteaux_ferraillage.json"
XS = [0.0, 3.0, 5.85, 8.7, 10.25]
LVL = ["±0,00 → +4,00", "+4,00 → +7,06", "+7,06 → +10,12", "+10,12 → +13,18"]
OPTS = ["4HA14", "4HA16", "8HA12", "8HA14", "8HA16", "4HA20+4HA16", "8HA20"]
LIM = 0.97
def lab(p): return PV.EF.label(p) if p[1] != -1.2 else f"{XS.index(p[0]) + 1}A"
def bars(a, spec):
    if spec == "4HA20+4HA16":
        b = PV.section_bars(a, 8, 16); A20 = math.pi * 0.020 ** 2 / 4
        return [(x, y, A20 if i < 4 else A) for i, (x, y, A) in enumerate(b)]
    n, d = spec.split("HA"); return PV.section_bars(a, int(n), int(d))
def area(spec): return sum(A for _, _, A in bars(0.30, spec)) * 1e4
def ratio(res, mb, p, lv, aa, bb):
    l0 = PV.lengths(lv, aa); ea = max(0.02, l0 / 250)
    e2x = 3 * (0.7 * l0) ** 2 * (2 + 0.75 * 2) / (1e4 * aa); e2y = 3 * PV.lfy(res, p, lv, aa) ** 2 * (2 + 0.75 * 2) / (1e4 * aa)
    mem = res["m"].members[mb]; w = (0.0, None, 0, 0, 0)
    for c in PV.COMBOS:
        Nu = max(abs(mem.max_axial(c)), abs(mem.min_axial(c))) / 1000
        My = max(abs(mem.max_moment("My", c)), abs(mem.min_moment("My", c))) / 1000
        Mz = max(abs(mem.max_moment("Mz", c)), abs(mem.min_moment("Mz", c))) / 1000
        mr = PV.Mr(aa, bb, Nu)
        u = 9.99 if mr is None or mr <= 0 else max(My + Nu * (ea + e2y) + Mz, Mz + Nu * (ea + e2x) + My) / mr
        if u > w[0]: w = (u, c, Nu, My, Mz)
    return w
if __name__ == "__main__":
    res = PV.run(0.35)
    out = []
    for (mb, p, lv, aa) in res["cols"]:
        r0 = ratio(res, mb, p, lv, aa, bars(aa, "4HA14"))
        for o in OPTS:
            r = ratio(res, mb, p, lv, aa, bars(aa, o))
            if r[0] <= LIM: break
        assert r[0] <= 1.0, (lab(p), lv)
        assert area(o) * 1e-4 <= 0.05 * aa * aa, "A > 5 % B"
        out.append(dict(col=lab(p), x=p[0], y=p[1], lv=lv, niv=LVL[lv], a=aa, lfy=round(PV.lfy(res, p, lv, aa) / PV.lengths(lv, aa), 2), r0=round(r0[0], 3), choix=o, A=round(area(o), 2), r=round(r[0], 3), comb=r[1],
                        Nu=round(r[2] * 1000), My=round(r[3] * 1000, 1), Mz=round(r[4] * 1000, 1)))
    # 4C′ : poteau de palier (35 × 35, de l'arase −0,60 à la poutre palière PP, +2,00), hors portique ; ne se prolonge pas au-dessus de PP.
    # Charges : réaction ELU de PP (strcalc.PP_RDC) + poids propre ; moments majorés : encastrement parfait de PP (q L²/12) dans un plan,
    # torsion de PP (Tu) reprise en flexion dans l'autre ; e_a et e2 avec l0 = 2,60 m, longueur de flambement l0 (pas de 0,7) dans les deux plans.
    with contextlib.redirect_stdout(io.StringIO()):
        import strcalc as K
    pp = K.PP_RDC; aa = 0.35; l0 = 2.60; ea = max(0.02, l0 / 250); e2 = 3 * l0 ** 2 * (2 + 0.75 * 2) / (1e4 * aa)
    Nu = pp["Vu"] + 1.35 * 25 * aa * aa * l0 / 1000; My = pp["qu"] * pp["L"] ** 2 / 12 / 1000; Mz = pp["Tu"]      # MN, MN·m (PP_RDC en MN)
    for o in OPTS:
        mr = PV.Mr(aa, bars(aa, o), Nu); r = max(My + Nu * (ea + e2) + Mz, Mz + Nu * (ea + e2) + My) / mr
        if o == "4HA14": r0 = r
        if r <= LIM: break
    out.append(dict(col="4C'", x=8.7, y=4.77, lv=0, niv="±0,00 → +2,00 (poteau de palier)", a=aa, r0=round(r0, 3), choix=o, A=round(area(o), 2), r=round(r, 3),
                    comb="ELU (PP encastrée)", Nu=round(Nu * 1000), My=round(My * 1000, 1), Mz=round(Mz * 1000, 1), palier=True))
    print(f"4C' poteau de palier : Nu {Nu*1000:.0f} kN, My {My*1000:.1f}, Mz {Mz*1000:.1f} kN·m → {o} ratio {r:.2f}")
    json.dump(out, open(OUT, "w"), indent=0, ensure_ascii=False)
    for o in sorted(out, key=lambda o: (o["lv"], o["col"])):
        if o["choix"] != "4HA14": print(f"{o['col']:4} {o['niv']:16} {int(o['a']*100)}×{int(o['a']*100)} 4HA14 {o['r0']:.2f} → {o['choix']:12} {o['r']:.2f} ({o['comb']})")
    print(len(out), "tronçons ;", sum(o["choix"] != "4HA14" for o in out), "renforcés ; ratio max", max(o["r"] for o in out))
