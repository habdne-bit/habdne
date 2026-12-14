# STR-01 rév. D — planche des fondations en semelles isolées (calcul : semelles.py).
# Repère et miroir des planches APD / STR : x = 0 à droite (mitoyen Ouest), rue (Nord) en bas.
import io, contextlib, math
_s = open("/home/user/habdne/adrar/strdwg.py").read()
exec(_s[:_s.index("# =====================================================================================\n# STR-02")])
exec(_s[_s.index("def table(head, rows):"):_s.index("TYPN = ")])
with contextlib.redirect_stdout(io.StringIO()):
    import semelles as M
K = M.K; O = M.O
def bs(lst): return " + ".join(f"{n}HA{d}" for n, d in lst)
ORD = sorted(M.FT, key=lambda p: (p[1], p[0]))
NUM = {p: f"S{i + 1}" for i, p in enumerate(ORD)}

# ------------------------------------------------------------------ PLAN
S = 50; OX, OY = 140, 175
X = lambda x: OX + (10.25 - x) * S
Y = lambda y: OY + (12.0 - y) * S
def RR(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(X(x0), Y(y0), X(x1), Y(y1), fill, stroke, sw, extra)
W = int(OX + 10.25 * S + 470); H = int(OY + 13.6 * S + 120)
o = svg_open(W, H) + [T(OX + 10.25 * S / 2, 30, "FONDATIONS — semelles isolées sous tous les poteaux", 14, b=True),
                      T(OX + 10.25 * S / 2, 50, "σ̄ sol = 1,5 bar · fond de fouille −1,20 · béton de propreté 10 cm · sous-face des semelles −1,10 · dessus des longrines −0,20", 9.5, "#555")]
# voisinage
o.append(RR(-0.70, 0, 0, 13.3, "url(#sol)", "#a98b6b", 0.6) + RR(10.25, 0, 10.95, 13.3, "url(#sol)", "#a98b6b", 0.6))
o.append(T(X(-0.35), Y(6), "MITOYEN OUEST — aucun débord", 8.5, "#7a5c3e", b=True, rot=90) + T(X(10.6), Y(6), "MITOYEN EST — aucun débord", 8.5, "#7a5c3e", b=True, rot=-90))
o.append(RR(0, 12, 10.25, 13.3, "#f6efe3", "#a98b6b", 0.8, ' stroke-dasharray="5 3"'))
o.append(T(X(5.1), Y(13.05), "VOISIN SUD — débord des semelles autorisé (accord écrit à obtenir)", 8.5, "#7a5c3e", b=True))
o.append(RR(-0.70, -1.55, 10.95, 0, "#eceff1", "#90a4ae", 0.8, ' stroke-dasharray="5 3"'))
o.append(T(X(5.1), Y(-1.40) + 2, "RUE (domaine public) — débord des semelles autorisé (autorisation de voirie à obtenir)", 8.5, "#546e7a", b=True))
o.append(RR(0, 0, 10.25, 12, "none", "#111", 2.0))
# longrines de liaison périphériques (portent les murs du RDC) : files 1, 5 et E
for (x0, y0, x1, y1) in [(0, 0, 0.30, 12), (9.95, 0, 10.25, 12), (0, 11.70, 10.25, 12.0)]:
    o.append(RR(x0, y0, x1, y1, "#b7bcbd", "#555", 0.6, ' fill-opacity="0.8"'))
# semelles
for p in ORD:
    c = M.FT[p]; x0, x1, y0, y1 = M.box(c)
    o.append(RR(x0, y0, x1, y1, "#f2d7d5" if c["ecc"] else "#dfe9f2", "#1f4e79", 1.3))
# longrines de redressement
for r in M.LR:
    (xa, ya), (xb, yb) = M.cpos(r["p"]), r["pp"]
    o.append(RR(min(xa, xb), ya - r["b"] / 2, max(xa, xb), ya + r["b"] / 2, "#c0392b", "#7b241c", 0.8, ' fill-opacity="0.55"'))
# poteaux
for p in M.FT:
    cx, cy = M.cpos(p)
    w_, h_ = (0.25, 0.45) if (p[0] in (8.70, 10.25) and 3.0 <= p[1] <= 12) else (0.35, 0.35)
    o.append(RR(cx - w_ / 2, cy - h_ / 2, cx + w_ / 2, cy + h_ / 2, "#111", "#111", 1))
# étiquettes
for p in ORD:
    c = M.FT[p]; x0, x1, y0, y1 = M.box(c); cx, cy = M.cpos(p)
    narrow = c["bx"] < 1.2
    ty = y1 - 0.22 if not (p[1] == 0.0) else y0 + 0.30
    o.append(T(X((x0 + x1) / 2), Y(ty), NUM[p], 8.5, "#1f4e79", b=True, halo=True))
    lab = f"{f(c['bx'])}×{f(c['by'])}"
    if p in ((8.7, 3.0), (10.25, 3.0), (8.7, 4.77), (10.25, 4.77)): pass
    elif narrow: o.append(T(X((x0 + x1) / 2) + 3, Y((y0 + y1) / 2 + (0.75 if p[1] in (0.0, 3.0) else -0.75)), lab, 7, "#1f4e79", rot=-90, halo=True))
    else: o.append(T(X((x0 + x1) / 2), Y(ty) + 11, lab, 7, "#1f4e79", halo=True))
for r in M.LR:
    (xa, ya), (xb, yb) = M.cpos(r["p"]), r["pp"]
    xm = (xa + xb) / 2 if r["l"] < 2 else (xa + 1.6 if xa < 1 else xa - 1.6)
    if r["p"] == (0, 7.74): xm = 4.0
    o.append(T(X(xm), Y(ya) + 3, "LR", 7.5, "#7b241c", b=True, halo=True))
# axes et cotes
for nme, x in [("1", 0.0), ("2", 3.00), ("3", 5.85), ("4′", 7.60), ("4", 8.70), ("5", 10.25)]:
    o.append(L(X(x), Y(13.3) - 6, X(x), Y(13.3) - 22, "#777", 0.6, "4 2") + C(X(x), Y(13.3) - 34, 11, "white", "#333") + T(X(x), Y(13.3) - 30, nme, 10, b=True))
for nme, y in [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)]:
    o.append(L(X(-0.70) + 4, Y(y), X(-0.70) + 20, Y(y), "#777", 0.6, "4 2") + C(X(-0.70) + 32, Y(y), 11, "white", "#333") + T(X(-0.70) + 32, Y(y) + 4, nme, 10, b=True))
py_ = Y(-1.55) + 26
o.append(L(X(0), py_, X(10.25), py_, "#1f4e79", 0.8))
XS_ = [0, 3.0, 5.85, 8.70, 10.25]
for (u, v) in zip(XS_, XS_[1:]): o.append(tick(X(u), py_) + T((X(u) + X(v)) / 2, py_ - 5, f(v - u), 9.5, "#1f4e79"))
o.append(tick(X(10.25), py_) + T(X(5.125), py_ + 20, "NORD ↓", 10, "#555", b=True))
cx_ = X(-0.70) + 62; ys = [0, 3.0, 4.77, 7.74, 12.0]
o.append(L(cx_, Y(0), cx_, Y(12), "#1f4e79", 0.8))
for (u, v) in zip(ys, ys[1:]): o.append(tick(cx_, Y(u)) + T(cx_ + 6, (Y(u) + Y(v)) / 2 + 4, f(v - u), 9.5, "#1f4e79", "start"))
o.append(tick(cx_, Y(12)))
# légende
lx_, ly_ = X(-0.70) + 120, OY - 20
o.append(T(lx_, ly_, "LÉGENDE", 10, b=True, a="start"))
leg = [("#dfe9f2", "semelle isolée centrée"), ("#f2d7d5", "semelle excentrée (mitoyens E / O)"), ("#e6a59c", "longrine de redressement LR"),
       ("#b7bcbd", "longrine de liaison LL 30 × 40 (murs RDC)"), ("#111", "poteau / amorce")]
for i, (c_, t_) in enumerate(leg):
    yy = ly_ + 18 + i * 20
    o.append(R(lx_, yy - 9, lx_ + 22, yy + 4, c_, "#333", 0.8) + T(lx_ + 30, yy + 2, t_, 8.5, "#333", "start"))
yy = ly_ + 18 + 5 * 20 + 8
o.append(T(lx_, yy, "Contraintes du sol (ELS, poids propre inclus) :", 8.5, "#333", "start", b=True))
o.append(T(lx_, yy + 15, f"σ max = {f(max(c['sig'] for c in M.FT.values()) / 1000, 3)} MPa ≤ σ̄ = 0,150 MPa", 8.5, "#922b21", "start", b=True))
o.append(T(lx_, yy + 31, f"débord max. sous la rue : {f(max(-M.box(c)[2] for c in M.FT.values()))} m", 8.5, "#333", "start"))
o.append(T(lx_, yy + 45, f"débord max. chez le voisin Sud : {f(max(M.box(c)[3] - 12 for c in M.FT.values()))} m", 8.5, "#333", "start"))
o.append(T(lx_, yy + 59, "jeu minimal entre semelles : 2 cm (joint polystyrène)", 8.5, "#333", "start"))
o.append(T(lx_, yy + 79, "Béton :", 8.5, "#333", "start", b=True))
o.append(T(lx_, yy + 93, f"semelles ≈ {f(M.VOL, 1)} m³ ; longrines LR ≈ {f(M.VOL_LR, 1)} m³", 8.5, "#333", "start"))
o.append('</svg>')
svg_plan = "".join(o)

# ------------------------------------------------------------------ DÉTAILS
s = svg_open(1340, 380) + [T(670, 24, "DÉTAILS TYPES", 13, b=True)]
sc = 95
def foot(x0, z0, B, h, title, bars, ecc=False, lr=None):
    # z0 = pixel de la sous-face ; colonne au centre ou en rive
    s.append(R(x0 - 20, z0, x0 + B * sc + 20, z0 + 10, "#d5d8dc", "#777", 0.6))                     # propreté
    s.append(R(x0 - 20, z0 + 10, x0 + B * sc + 20, z0 + 34, "url(#sol)", "none"))
    s.append(R(x0, z0 - h * sc, x0 + B * sc, z0, "#dfe9f2" if not ecc else "#f2d7d5", "#222", 1.3))
    cxp = x0 + (0.175 * sc if ecc else B * sc / 2)
    s.append(R(cxp - 0.175 * sc, z0 - (h + 0.90) * sc + 0.0, cxp + 0.175 * sc, z0 - h * sc, "#d5d8dc", "#222", 1))
    s.append(L(x0 + 5, z0 - 6, x0 + B * sc - 5, z0 - 6, "#922b21", 2.4))
    for xx in (x0 + 5, x0 + B * sc - 5): s.append(L(xx, z0 - 6, xx, z0 - h * sc + 8, "#922b21", 2.4))
    for xx in (cxp - 0.12 * sc, cxp + 0.12 * sc):
        s.append(L(xx, z0 - (h + 0.90) * sc, xx, z0 - 10, "#922b21", 1.6) + L(xx, z0 - 10, xx + (0.25 * sc if xx > cxp else -0.25 * sc), z0 - 10, "#922b21", 1.6))
    s.append(T(x0 + B * sc / 2, z0 + 50, title, 9.5, "#222", b=True))
    s.append(T(x0 + B * sc / 2, z0 + 64, bars, 8.5, "#922b21"))
foot(60, 250, M.FT[(5.85, 7.74)]["bx"], M.FT[(5.85, 7.74)]["h"], f"{NUM[(5.85, 7.74)]} — semelle centrée {f(M.FT[(5.85, 7.74)]['bx'])} × {f(M.FT[(5.85, 7.74)]['by'])} × h {f(M.FT[(5.85, 7.74)]['h'])}",
     f"{M.bars_n(M.FT[(5.85, 7.74)]['Asx'], 2.40)[0]}HA12 dans chaque sens, crochets à 90°")
# semelle excentrée + longrine LR (file 1, D)
ce = M.FT[(0, 7.74)]; lre = [r for r in M.LR if r["p"] == (0, 7.74)][0]
x0, z0 = 470, 250
foot(x0, z0, ce["bx"], ce["h"], f"{NUM[(0, 7.74)]} — semelle excentrée {f(ce['bx'])} × {f(ce['by'])} × h {f(ce['h'])} + LR {int(lre['b']*100)}×{int(lre['h']*100)}",
     f"// x : {M.bars_n(ce['Asx'], ce['by'])[0]}HA{M.bars_n(ce['Asx'], ce['by'])[1]} · // y : {M.bars_n(ce['Asy'], ce['bx'])[0]}HA{M.bars_n(ce['Asy'], ce['bx'])[1]} · LR haut {bs(lre['sup'])}", ecc=True)
ztop = z0 - (1.10 - 0.20) * sc                       # dessus LR à −0,20 (sous-face −1,10 → 0,90 au-dessus)
s.append(R(x0 + ce["bx"] * sc, ztop, x0 + 4.9 * sc, ztop + lre["h"] * sc, "#f5b7b1", "#222", 1.1))
s.append(L(x0 + 0.06 * sc, ztop + 6, x0 + 4.9 * sc, ztop + 6, "#922b21", 2.6) + L(x0 + 0.06 * sc, ztop + 6, x0 + 0.06 * sc, z0 - 10, "#922b21", 2.6))
s.append(L(x0 + 0.40 * sc, ztop + lre["h"] * sc - 6, x0 + 4.9 * sc, ztop + lre["h"] * sc - 6, "#922b21", 1.6))
s.append(T(x0 + 3.0 * sc, ztop - 6, f"LR {int(lre['b']*100)}×{int(lre['h']*100)} (dessus −0,20) → vers {NUM[(5.85, 7.74)]}", 8.5, "#7b241c", b=True))
s.append(T(x0 + 3.3 * sc, ztop + lre["h"] * sc + 16, "aciers hauts continus jusqu'à la semelle partenaire ; polystyrène 5 cm sous la LR", 8, "#555"))
s.append(T(x0 - 6, z0 - ce["h"] * sc / 2, "MITOYEN", 8, "#7a5c3e", "end", b=True))
s.append(L(x0, z0 - (ce["h"] + 1.4) * sc, x0, z0 + 34, "#7a5c3e", 1.4, "6 3"))
s += lvl_marks(lambda z: z0 - (z + 1.10) * sc, 1300, [(-1.10 + ce["h"], f"{f(-1.10 + ce['h'])} dessus {NUM[(0, 7.74)]} · LR −0,20"), (-1.10, "−1,10 sous-face"), (-1.20, "−1,20 fond de fouille")], "end")
s.append('</svg>')
svg_det = "".join(s)

# ------------------------------------------------------------------ tableaux
rows = []
for p in ORD:
    c = M.FT[p]; bx_ = M.bars_n(c["Asx"], c["by"]); by_ = M.bars_n(c["Asy"], c["bx"])
    typ = "excentrée (mitoyen)" if c["ecc"] else ("centrée, débord rue" if p[1] == 0.0 else "centrée, débord voisin Sud" if p[1] == 12.0 else "centrée")
    rows.append([NUM[p], f"{f(p[0])} ; {f(p[1])}", typ, f(c["Ns"] * 1000, 0), f(c["R"] * 1000, 0) + (f" (×{f(c['fac'], 3)})" if c["ecc"] else ""),
                 f"{f(c['bx'])} × {f(c['by'])}", f(c["h"]), f(c["sig"] / 1000, 3), f"{bx_[0]}HA{bx_[1]} ({f(c['Asx'], 1)} cm²)", f"{by_[0]}HA{by_[1]} ({f(c['Asy'], 1)} cm²)"])
TAB_S = table(["Rep.", "Poteau (x ; y)", "Type", "N ser (kN)", "R ser (kN)", "Bx × By (m)", "h (m)", "σ sol (MPa)", "Aciers ∥ x", "Aciers ∥ y"], rows)
rows = [[f"{NUM[r['p']]} → {NUM[r['pp']]}", f(r["l"]), f(r["e"], 3), f(r["Mser"], 0), f(r["Mu"], 0), f(r["Vu"], 0), f"{int(r['b']*100)} × {int(r['h']*100)}", f(r["As"], 1), bs(r["sup"]), bs(r["inf"]), f"HA8 e = {r['st']}"] for r in M.LR]
TAB_L = table(["Longrine LR", "l (m)", "e (m)", "M ser = N·e (kN·m)", "Mu (kN·m)", "Vu (kN)", "b × h (cm)", "As (cm²)", "Haut", "Bas", "Cadres"], rows)
HYPD = ("<p><b>Hypothèses :</b> σ̄ sol = 1,5 bar (0,15 MPa), à confirmer par le rapport géotechnique ; fond de fouille −1,20, sous-face des semelles −1,10 ; "
        f"murs mitoyens simples ; console de 1,20 conservée ; ΣN<sub>ser</sub> = {f(sum(M.Ns(p) for p in M.N))} MN. "
        "Semelles centrées : méthode des bielles, hauteur utile d ≥ (B − b)/4 (semelle rigide). Semelles excentrées (files 1 et 5) : réaction R = N·l/(l − e), "
        "moment N·e repris par la longrine de redressement LR ; partenaires calculés avec 50 % de l'allègement, non-soulèvement vérifié sous G seul. "
        "Contrainte du sol comptée avec le poids de la semelle, du remblai et du dallage. Aciers : max(ELU ; ELS, fissuration préjudiciable σ̄<sub>s</sub> = 201,6 MPa).</p>")
NOTESD = ("<ul>"
          "<li><b>Débords :</b> les semelles des files B et E sont centrées sous leurs poteaux et débordent sous la rue (jusqu'à "
          f"{f(max(-M.box(c)[2] for c in M.FT.values()))} m) et chez le voisin Sud (jusqu'à {f(max(M.box(c)[3] - 12 for c in M.FT.values()))} m). "
          "Il faut une autorisation de voirie de la commune pour la rue et un accord écrit, de préférence notarié, du voisin Sud. "
          "Repérer avant terrassement les réseaux sous trottoir (eau, assainissement, électricité, télécom).</li>"
          "<li><b>Mitoyens Est et Ouest :</b> aucun débord ; semelles excentrées redressées par longrines LR. Relevé des fondations voisines ; fouilles par passes alternées.</li>"
          "<li><b>Semelles voisines très proches</b> (file 4-5, C / C′) : jeu minimal 2 cm, rempli de polystyrène ; couler l'une puis l'autre.</li>"
          "<li><b>Longrines de liaison LL 30 × 40</b> (3HA12 haut et bas, cadres HA8 e = 20) sur les files 1, 5 et E : elles portent les murs du RDC. "
          "En zone 0, le RPA 99 / 2003 n'impose pas de réseau bidirectionnel de longrines ; on peut en ajouter sur les autres files pour faciliter l'implantation et chaîner les amorces.</li>"
          "<li><b>Amorces :</b> 35 × 35 avec les aciers des poteaux du RDC (4HA14), retour de 0,25 sur la nappe inférieure ; enrobage 5 cm ; béton 350 kg/m³, ciment CRS si sulfates.</li>"
          "</ul>")
SIGND = ("<p style='color:#922b21'><b>Planche de pré-dimensionnement.</b> À reprendre selon le rapport géotechnique (DTR B.C 2.33.1 / 2.33.2), "
         "à faire vérifier et signer par un ingénieur structure agréé, et à faire viser par le CTC avant exécution.</p>")
page("str1d", "STR-01 rév. D — Fondations : semelles isolées (variante remplacée par la rév. E : hauteurs optimisées après contre-expertise)",
     svg_plan + svg_det, f"<p>{CART}</p>{HYPD}<h2>Tableau des semelles</h2>{TAB_S}<h2>Longrines de redressement (files 1 et 5)</h2>{TAB_L}{NOTESD}{SIGND}")
