# Rév. E — moments des poutres tirés du modèle 3D (poteaux_verif.py : diaphragme rigide, vent RNV 2013, P-Δ), toutes combinaisons.
# Convention PyNite (membre horizontal) : Mz > 0 = fibre supérieure tendue (moment sur appui), Mz < 0 = fibre inférieure tendue.
# Sorties (kN·m), par poutre :
#   a_hog : moment maximal sur appui, fibre supérieure tendue ; a_sag : moment maximal sur appui, fibre inférieure tendue (inversion sous vent) ;
#   t_sag : moment maximal en travée, fibre inférieure tendue ; dW : incrément dû au vent seul sur appui, 1,5 |M_W| = |M(W+ + Q) − M(W− + Q)| / 2.
# Poutres x : la flexion de gravité est calculée par Caquot minorée (revue_structure.py) ; on y ajoute dW.
# Poutres y (PS, CH) : le plancher est porté par les poutres x dans le modèle ; la bande de plancher (0,65 m) est ajoutée par Caquot dans strcalc.py.
import io, contextlib, json
with contextlib.redirect_stdout(io.StringIO()):
    import poteaux_verif as PV
OUT = "/home/user/habdne/adrar/poutres_portique.json"
LVN = {1: "+4,00", 2: "étages", 3: "étages", 4: "+13,18"}
FILE = {0.0: "1", 3.0: "2", 5.85: "3", 8.7: "4", 10.25: "5"}

def group(t):
    kind, nm, lv, f, a0, a1 = t
    if kind == "x": return nm
    if nm == "PS": return {1: "NS", 2: "S", 3: "S", 4: "TS"}[lv] + FILE[f]
    if nm == "CH": return "CH" + ("T" if lv == 4 else "")
    if nm == "CONS": return "CL"                       # rév. H : consoles 30 × 40 (A – B), tous niveaux
    return nm + FILE[f]

def envelope(res):
    m = res["m"]; G = {}
    for mb, t in m.TAGS.items():
        M = m.members[mb]; L = M.L(); g = G.setdefault(group(t), dict(a_hog=0.0, a_sag=0.0, t_sag=0.0, dW=0.0, n=0))
        g["n"] += 1
        for c in PV.COMBOS:
            ends = [M.moment("Mz", 0.0, c), M.moment("Mz", L, c)]
            span = [M.moment("Mz", L * k / 10, c) for k in range(1, 10)]
            g["a_hog"] = max(g["a_hog"], *ends); g["a_sag"] = max(g["a_sag"], *[-e for e in ends]); g["t_sag"] = max(g["t_sag"], *[-s for s in span])
        for d in ("x", "y"):
            for x_ in (0.0, L):
                g["dW"] = max(g["dW"], abs(M.moment("Mz", x_, f"W+{d}+Q") - M.moment("Mz", x_, f"W-{d}+Q")) / 2)
    return {k: {kk: round(float(vv), 2) for kk, vv in v.items()} for k, v in G.items()}

if __name__ == "__main__":
    E = envelope(PV.run(0.35))
    json.dump(E, open(OUT, "w"), indent=1, ensure_ascii=False)
    for k, v in sorted(E.items()): print(f"{k:6} appui {v['a_hog']:7.1f} (inv. {v['a_sag']:5.1f})  travée {v['t_sag']:6.1f}  vent {v['dW']:5.1f}  [{v['n']} barres]")
