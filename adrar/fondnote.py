# STR-00 — Note de vérification des fondations (contrôle de STR-01 et de l'APD planche 5).
import io, contextlib, math
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += (" table{border-collapse:collapse;font-size:11.5px;margin:6px 0 14px} td,th{border:1px solid #999;padding:3px 7px;text-align:center}"
        " th{background:#eef} td.ko{background:#f6c6c0;font-weight:bold} td.ok{background:#d5f0d5} td.av{background:#fde9b8} body{max-width:1500px}")
with contextlib.redirect_stdout(io.StringIO()):
    import fondverif as V
K = V.K
def f(v, n=2): return f"{v:.{n}f}".replace(".", ",")
AX = {0.0: "1", 3.0: "2", 5.85: "3", 7.6: "4′", 8.7: "4", 10.25: "5"}
AY = {0.0: "B", 3.0: "C", 4.77: "C′", 7.74: "D", 12.0: "E"}
REP = {v: k for k, v in V.COLMAP.items()}
for y, j in [(0.0, "J1"), (3.0, "J2"), (4.77, "J3"), (7.74, "J4")]:
    REP[(8.7, y)] = REP[(10.25, y)] = j
for x in (7.6, 8.7, 10.25): REP[(x, 12.0)] = "F1"
def table(head, rows, cls=None):
    h = "<tr>" + "".join(f"<th>{x}</th>" for x in head) + "</tr>"
    b = "".join("<tr>" + "".join((f'<td class="{c}">{x}</td>' if c else f"<td>{x}</td>") for x, c in zip(r, (cls[i] if cls else [None] * len(r)))) + "</tr>" for i, r in enumerate(rows))
    return f"<table>{h}{b}</table>"

# 1 — descente de charges
rows = []
for k in sorted(V.N, key=lambda p: (p[1], p[0])):
    g, q = V.N[k]
    rows.append([f"{AX.get(round(k[0], 2), k[0])} / {AY.get(round(k[1], 2), k[1])}", REP.get((round(k[0], 2), round(k[1], 2)), "—"),
                 f(g / 1000, 3), f(q / 1000, 3), f((g + q) / 1000, 3), f((1.35 * g + 1.5 * q) / 1000, 3)])
T1 = table(["Poteau (axe / file)", "Fondation STR-01", "G (MN)", "Q (MN)", "N ser (MN)", "N u (MN)"], rows)

# 2 — contrôle des semelles
rows, cls = [], []
for n in V.COLMAP:
    r = V.check_isolee(n); fo = V.FOOT[n]
    Axp = K.nappe(fo["Ax"], fo["L"] - 0.10)[1]; Ayp = K.nappe(fo["Ay"], fo["B"] - 0.10)[1]
    okN = r["Ns"] <= fo["N"] * 1.05
    oks = r["sig"] <= V.SIG_SOL
    oka = Axp >= r["Ax"] and Ayp >= r["Ay"]
    lr = ""; oklr = True
    if "Mred" in r:
        prov = next(x for x in K.RED if x["n"] == n)["sup"][2]
        oklr = prov >= r["As_LR_ELS"]; lr = f"{f(prov, 1)} / {f(r['As_LR_ELS'], 1)}"
    rows.append([n, f(fo["N"]), f(r["Ns"], 3), f"{(r['Ns'] / fo['N'] - 1) * 100:+.0f} %", f(fo["B"]) + " × " + f(fo["L"]),
                 f(r["sig"], 3), f"{f(Axp, 1)} / {f(r['Ax'], 1)}", f"{f(Ayp, 1)} / {f(r['Ay'], 1)}", lr or "—",
                 "oui" if r["Qu"] <= r["Qlim"] else "non", "conforme" if (okN and oks and oka and oklr) else "NON CONFORME"])
    cls.append([None, None, None, None if okN else "ko", None, "ok" if oks else "ko", "ok" if oka else "ko", None if not lr else ("ok" if oklr else "ko"),
                None, "ok" if (okN and oks and oka and oklr) else "ko"][:1] + [None, None, None if okN else "ko", None, "ok" if oks else "ko",
                "ok" if oka else "ko", "ok" if oka else "ko", ("ok" if oklr else "ko") if lr else None, "ok", "ok" if (okN and oks and oka and oklr) else "ko"])
T2 = table(["Rep.", "N ser dessin (MN)", "N ser recalculé (MN)", "écart", "B × L (m)", "σ calculée (MPa)<br>adm. 0,15",
            "nappe ∥x : prévu / requis (cm²)", "nappe ∥y : prévu / requis (cm²)", "longrine LR : prévu / requis ELS (cm²)", "poinçonnement", "verdict"], rows, cls)
rows, cls = [], []
for (nm, y, Bj) in [("J1", 0.0, 1.0), ("J2", 3.0, 1.0), ("J3", 4.77, 1.0), ("J4", 7.74, 1.30)]:
    j = V.jumelee(nm, y, Bj)
    rows.append([nm, f(j["N4"] + j["N5"], 3), f(j["xr"]), f(j["xc"]), f(j["e"], 3), f(j["smoy"], 3), f(j["smax"], 3), "NON CONFORME"])
    cls.append([None] * 5 + ["ok" if j["smoy"] <= .15 else "ko", "ko", "ko"])
T3 = table(["Rep.", "N ser 4 + 5 (MN)", "x résultante", "x centre semelle", "excentricité (m)", "σ moy (MPa)", "σ max (MPa)", "verdict"], rows, cls)
NF = sum(sum(V.N[(x, 12.0)]) for x in (7.6, 8.7, 10.25)) / 1000
# 3 — bilan global / radier
tot = sum(sum(v) for v in V.N.values()) / 1000
xr = sum(k[0] * sum(v) for k, v in V.N.items()) / 1000 / tot; yr = sum(k[1] * sum(v) for k, v in V.N.items()) / 1000 / tot
Ar = 10.25 * 12
nerv = (2 * 12 + 3 * 12 + 4 * 10.25 + 2 * 10.25) * 0.50 * 0.80 * 25 / 1000
G0 = Ar * 0.40 * 25 / 1000 + nerv + Ar * 0.10 * 22 / 1000
sm = (tot + G0) / Ar; smax = sm * (1 + 6 * abs(xr - 5.125) / 10.25 + 6 * abs(yr - 6.0) / 12)
need = tot / V.SIG_SOL

ERR = [
 ("Console : effet de levier oublié", "Chaque console (porte-à-faux a = 1,20, contrepoids L = 3,00) transmet au poteau de la file B "
  "R<sub>B</sub> = P (1 + a/L) = 1,40 P, et soulage la file C de 0,40 P. STR-01 n'en tient pas compte : E3, E4, A1 et J1 sont sous-estimées."),
 ("Murs mitoyens non comptés", "Les poteaux des files 1 et 5 et de la file E portent les murs mitoyens aveugles de trois étages (≈ 7,4 kN/ml chacun), l'acrotère "
  "et le mur du RDC (≈ 10 kN/ml) sur les longrines. D'où E1, E2, A1, A2, E5, E6, J et F1 très sous-estimées (jusqu'à × 2,6 pour A1)."),
 ("Poids propre de la semelle et du remblai", "La contrainte au sol a été calculée avec N seul. Il faut ajouter la semelle et les terres qui la surmontent "
  "(fond de fouille −1,50) : + 28 à + 141 kN selon la semelle."),
 ("Réaction des semelles excentrées", "Avec une longrine de redressement, la semelle de rive reçoit R = N · l / (l − e), et non N (+ 7 à + 17 %)."),
 ("Nappe ⊥ à la limite des semelles excentrées", "La formule des bielles N (B − b) / (4 d σs) suppose une bielle symétrique. Le poteau étant en rive, "
  "la semelle travaille en console de longueur (B − b) : M = p · L · (B − b)² / 2. Les sections requises sont 2 à 4 fois celles du tableau."),
 ("Longrines de redressement à l'ELS", "En fissuration préjudiciable, c'est l'ELS qui dimensionne : A<sub>s</sub> = M<sub>ser</sub> / (0,9 d σ̄s), σ̄s = 201,6 MPa. "
  "STR-01 les a calculées à l'ELU seul. Exemple E2 : 5HA20 (15,7 cm²) prévus, 30,1 cm² requis."),
 ("Semelles jumelées des files 4-5", "Le poteau de la file 5 est en limite ; la résultante (x ≈ 9,4) ne coïncide pas avec le centre de la semelle (x = 9,20). "
  "La pression est trapézoïdale (σ max 0,45 à 0,53 MPa). J3 porte surtout le poteau de la file 5, d'où e = 0,69 m."),
 ("Semelle filante arrière F1", f"Excentrée de 0,325 m vers le mitoyen Sud sans redressement ; N recalculé {f(NF, 3)} MN contre 0,39 dans le tableau."),
 ("Ancrages", f"l<sub>s</sub> = 35,3 Φ (BAEL A.6.1,23, ψs = 1,5) : 42 cm pour HA12, 49 cm pour HA14. Pour toutes les semelles de 1,00 à 1,70 m, l<sub>s</sub> > B/4 : "
  "les barres doivent se terminer par des crochets à 180°. Ce n'est pas indiqué sur STR-01."),
]
LERR = "".join(f"<li><b>{t} :</b> {d}</li>" for t, d in ERR)

SVG = svg_open(10, 10) + ['</svg>']
body = "<div style='max-width:1450px'>" + \
 "<p style='color:#922;font-weight:bold;font-size:15px'>Conclusion : STR-01 (rév. A) et l'APD planche 5 ne sont pas exécutables. Les 17 fondations du tableau sont toutes non conformes : S1, S2, S3 et S4 de peu (contrainte au sol une fois le poids propre ajouté), "  \
 "les semelles de rive, les jumelées et la filante nettement (charges sous-estimées de 33 à 160 %, acier insuffisant). Le dimensionnement de la structure portée (poutres, consoles, poteaux) n'est pas en cause ici.</p>" + \
 "<h3>1. Hypothèses de la vérification</h3><ul>" \
 "<li>Charges : celles de la note STR (DTR B.C 2.2, valeurs usuelles) : G 16+4 = 5,25 ; 20+5 = 5,70 ; terrasse 6,37 kN/m² ; Q = 1,5 (escaliers 2,5). Murs de façade 6,0 kN/ml ; murs mitoyens aveugles 2,8 kN/m² × 2,66 m = 7,4 kN/ml ; mur mitoyen du RDC 10,1 kN/ml ; acrotère 3,4 kN/ml.</li>" \
 "<li>Charges linéiques des poutres reprises de strcalc.py (majoration de continuité 1,10 des poutrelles déjà incluse, pas de seconde majoration). Réactions par longueurs afférentes, sans dégression des surcharges (4 niveaux, conservatif).</li>" \
 "<li>Sol : σ<sub>adm</sub> = 0,15 MPa (hypothèse de STR-01, non confirmée par une étude de sol). Fond de fouille −1,50 ; γ<sub>terre</sub> = 18, γ<sub>béton</sub> = 25 kN/m³.</li>" \
 "<li>BAEL 91 mod. 99 / CBA 93 ; fondations en fissuration préjudiciable, σ̄s = 201,6 MPa ; poinçonnement selon BAEL A.5.2,42.</li>" \
 f"<li>Contrôle d'équilibre : ΣN<sub>ser</sub> = {f(tot)} MN, soit {f(tot * 1000 / (10.25 * 13.2 * 4), 1)} kN/m² par niveau de plancher (10,25 × 13,20 m × 4). L'ordre de grandeur est normal pour une ossature béton à murs en double paroi.</li></ul>" + \
 "<h3>2. Descente de charges recalculée (au niveau de l'arase)</h3>" + T1 + \
 "<h3>3. Contrôle des semelles de STR-01</h3>" + T2 + \
 "<p style='font-size:12px'>σ calculée = (R + semelle + remblai) / (B·L), avec R = N pour une semelle centrée et R = N·l/(l−e) pour une semelle de rive redressée. Prévu / requis : la cellule est verte si la section prévue suffit.</p>" + T3 + \
 f"<p style='font-size:12px'>F1 (filante arrière, 3,15 × 1,00) : N recalculé {f(NF, 3)} MN contre 0,39 dans le tableau, soit σ ≈ {f((NF + 3.15 * (0.4 * 25 + 1.0 * 18) / 1000) / 3.15, 3)} MPa > 0,15 : <b>non conforme</b>.</p>" + \
 "<h3>4. Erreurs de méthode identifiées</h3><ol>" + LERR + "</ol>" + \
 "<h3>5. Conséquence : choix du type de fondation</h3>" \
 f"<p>Sans poids propre ni excentricité, la surface d'appui nécessaire est de ΣN / σ<sub>adm</sub> = {f(need, 1)} m², soit {need / Ar * 100:.0f} % de l'emprise (123 m²). "  \
 "Une fois le poids propre et les majorations des semelles de rive ajoutés, ce taux dépasse 50 %. Or 16 des 23 poteaux sont en limite de propriété (trois mitoyens et la rue). "  \
 "Des semelles corrigées se chevaucheraient sur les files 4-5 et le long des mitoyens. Au-delà de 50 % d'emprise, la pratique courante est de passer au radier général.</p>" + \
 "<p><b>Recommandation : radier général nervuré</b>, sous réserve du rapport géotechnique.</p><ul>" \
 f"<li>Pression moyenne avec poids propre : σ<sub>moy</sub> = {f(sm, 3)} MPa ; avec l'excentricité de la résultante (x = {f(xr)}, y = {f(yr)}) : σ<sub>max</sub> ≈ {f(smax, 3)} MPa &lt; 0,15. Pas de débord possible (mitoyens et rue) : le radier occupe l'emprise 10,25 × 12,00.</li>" \
 "<li>Dalle : h = 0,40 m (≥ L<sub>max</sub> / 20 = 0,24). Le poinçonnement de la dalle seule ne passe qu'à partir de 0,45 m (N<sub>u</sub> max = 1,02 MN) ; il est repris par les nervures sous poteaux.</li>" \
 "<li>Nervures sous toutes les files : 50 × 120 cm (section en T avec la dalle). Condition de radier rigide L<sub>max</sub> = 4,74 ≤ (π/2)·L<sub>e</sub> = 4,86 m, avec E<sub>i</sub> = 32 164 MPa et un module de réaction K = 40 MN/m³ (hypothèse de sol moyen, à remplacer par la valeur du rapport de sol).</li>" \
 "<li>Fond de fouille ≈ −1,70. L'excavation le long des trois mitoyens impose de reconnaître la profondeur des fondations voisines avant terrassement, avec blindage ou reprise en sous-œuvre si elles sont plus hautes.</li>" \
 "<li>Le radier se calcule sur appuis élastiques (Winkler), avec un logiciel aux éléments finis (Robot, SAP2000, ETABS) ou par la méthode des poutres sur sol élastique. Le ferraillage sera donné dans STR-01 rév. B.</li></ul>" + \
 "<h3>6. Préalables indispensables</h3><ol><li><b>Étude géotechnique</b> (DTR BC 2.33.1 et 2.33.2) : σ<sub>adm</sub>, module de réaction, agressivité (sulfates fréquents en milieu saharien → ciment CRS), niveau de la nappe et risque de remontée capillaire.</li>" \
 "<li>Relevé des fondations des trois voisins.</li><li>Note de calcul complète signée par un ingénieur agréé et visée par le CTC.</li></ol>" + \
 "<p style='font-size:12px;color:#555'>Références : CBA 93 (DTR B.C 2.41) ; BAEL 91 révisé 99 ; DTR B.C 2.2 (charges permanentes et surcharges d'exploitation) ; DTR BC 2.33.1 (fondations superficielles) ; DTR BC 2.33.2 (fondations profondes, méthodes de calcul) ; J.-P. Mougin, <i>Béton armé aux états limites 91 modifié 99</i>, Eyrolles, 2000 ; H. Thonier, <i>Conception et calcul des structures de bâtiment</i>, t. 1, Presses de l'ENPC, 1992. "  \
 "Calculs reproductibles : <code>adrar/fondverif.py</code>.</p></div>"
page("str0", "STR-00 — Note de vérification des fondations (contrôle de STR-01 rév. A)", body, "")
print("ok", f(tot), f(sm, 3), f(smax, 3))
