# Façade Nord — variante 3 « salmani » : écriture contemporaine inspirée de l'architecture najdie (Charte urbaine du roi Salmane, 2021).
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

PIERRE, PIERRE_D, ARGILE, BOIS, BRONZE, GYPSE, VERRE = "#dcc49d", "#c4a67a", "#9c6e48", "#6b4226", "#3a2e26", "#f3eadb", "#73909c"
S = 50; FX, FZ = 110, 70
def EX(x): return FX + (10.25 - x) * S          # vue depuis la rue : Est à gauche
def EZ(z): return FZ + (16.0 - z) * S
W = int(FX + 10.25 * S + 150); H = int(FZ + 16.7 * S + 90)
e = svg_open(W, H)
e.insert(1, '<defs><pattern id="ass" width="40" height="15" patternUnits="userSpaceOnUse"><rect width="40" height="15" fill="none"/>'
            '<path d="M0 15 H40" stroke="#8a6f4e" stroke-opacity="0.35" stroke-width="0.7"/><path d="M28 0 V15" stroke="#8a6f4e" stroke-opacity="0.18" stroke-width="0.6"/></pattern>'
            '<pattern id="naj" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#3a2e26"/>'
            '<path d="M1 9 L5 2 L9 9 Z" fill="#c9a877"/></pattern>'
            '<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d6e9f4"/><stop offset="1" stop-color="#fbf5ea"/></linearGradient></defs>')
e.append(R(0, 0, W, EZ(0), "url(#ciel)", "none", 0))
e.append(T(W / 2, 30, "Façade Nord — variante 3 « salmani contemporain »", 15, b=True))
def tri_row(xa, xb, z, h, n, fill="#2a211b"):          # rangée de triangles évidés (pointe en haut)
    w = (xb - xa) / n
    for i in range(n):
        x0 = xa + i * w
        e.append(P([(EX(x0 + w * 0.18), EZ(z)), (EX(x0 + w * 0.82), EZ(z)), (EX(x0 + w / 2), EZ(z + h))], fill, "none"))
# édicule en retrait
e.append(R(EX(7.60), EZ(15.40), EX(10.25), EZ(14.38), PIERRE_D, "#7a6044", 0.8))
# ---------- corps : pierre calcaire beige (type « pierre de Riyad ») en assises horizontales
e.append(R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), PIERRE, "#5d4a3a", 1.4) + R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), "url(#ass)", "none", 0))
# bandes verticales en retrait (rythme vertical) : chaque travée de baies sur trois niveaux
WINS = [(0.80, 2.20), (3.75, 5.15), (6.95, 8.35)]
SCR = {4.00: [1, 0, 1], 7.06: [0, 1, 0], 10.12: [1, 0, 1]}     # 1 = écran najdi devant la moitié de la baie
for (a, b) in WINS:
    e.append(R(EX(b + 0.20), EZ(13.00), EX(a - 0.20), EZ(4.55), ARGILE, "#5a3e28", 1))
    for z0 in (4.00, 7.06, 10.12):
        e.append(R(EX(b), EZ(z0 + 2.25), EX(a), EZ(z0 + 1.00), VERRE, BRONZE, 1.6))           # baie, menuiserie bronze
        e.append(L(EX((a + b) / 2), EZ(z0 + 2.25), EX((a + b) / 2), EZ(z0 + 1.00), BRONZE, 1.4))
        if SCR[z0][WINS.index((a, b))]:
            e.append(R(EX(b), EZ(z0 + 2.25), EX((a + b) / 2), EZ(z0 + 1.00), "url(#naj)", BRONZE, 1))   # écran métallique, motif najdi
        e.append(R(EX(b + 0.20), EZ(z0 + 1.00), EX(a - 0.20), EZ(z0 + 0.90), GYPSE, "none", 0))         # appui clair
        if z0 < 10.12: tri_row(a, b, z0 + 2.62, 0.26, 6, GYPSE)                                       # allège : triangles en relief
# petite baie F2 : fente verticale (0,70)
for z0 in (4.00, 7.06, 10.12):
    e.append(R(EX(9.90), EZ(z0 + 2.25), EX(9.20), EZ(z0 + 1.00), VERRE, BRONZE, 1.6) + R(EX(9.90), EZ(z0 + 2.25), EX(9.55), EZ(z0 + 1.00), "url(#naj)", BRONZE, 1))
# ---------- couronnement : acrotère, rangée de triangles de ventilation et shurafat (merlons najdis à gradins)
e.append(L(EX(0), EZ(13.18), EX(10.25), EZ(13.18), "#8a6f4e", 1.6))
tri_row(0.25, 10.0, 13.50, 0.34, 20)
e.append(L(EX(0), EZ(14.05), EX(10.25), EZ(14.05), GYPSE, 3))
nm = 13; wm = 10.25 / nm
for i in range(nm):
    xc = (i + 0.5) * wm
    pts = [(xc - 0.30, 14.38), (xc - 0.30, 14.58), (xc - 0.18, 14.58), (xc - 0.18, 14.76), (xc - 0.07, 14.76), (xc - 0.07, 14.92),
           (xc + 0.07, 14.92), (xc + 0.07, 14.76), (xc + 0.18, 14.76), (xc + 0.18, 14.58), (xc + 0.30, 14.58), (xc + 0.30, 14.38)]
    e.append(P([(EX(x), EZ(z)) for x, z in pts], PIERRE, "#5d4a3a", 1))
# joint creux à +4,00 et bandeau de nez du porte-à-faux
e.append(R(EX(0), EZ(4.30), EX(10.25), EZ(4.0), PIERRE_D, "#5d4a3a", 1) + R(EX(0), EZ(4.0), EX(10.25), EZ(3.86), "#4a3b2f", "none", 0))
# ---------- RDC : soubassement en pierre plus sombre, vitrines encadrées
e.append(R(EX(0), EZ(3.86), EX(10.25), EZ(0), ARGILE, "#2b2622", 1.2) + R(EX(0), EZ(3.86), EX(10.25), EZ(0), "url(#ass)", "none", 0))
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    a2, b2 = a + (0.25 if a == 0 else 0.18), b - 0.18
    e.append(R(EX(b2), EZ(3.55), EX(a2), EZ(0.02), BRONZE, "none", 0))
    e.append(R(EX(b2 - 0.07), EZ(2.80), EX(a2 + 0.07), EZ(0.02), "#a9c3cd", "none", 0))
    e.append(L((EX(a2) + EX(b2)) / 2, EZ(2.80), (EX(a2) + EX(b2)) / 2, EZ(0.02), BRONZE, 1.4))
    e.append(R(EX(b2 - 0.07), EZ(3.45), EX(a2 + 0.07), EZ(2.90), PIERRE, "none", 0))
    e.append(T((EX(a2) + EX(b2)) / 2, EZ(3.18) + 4, f"ENSEIGNE {i + 1}", 8, BRONZE, b=True))
# porte najdie : bois peint, bandes de triangles et rosaces, encadrement gypse
e.append(R(EX(10.07), EZ(3.62), EX(8.88), EZ(0.02), GYPSE, "none", 0))
e.append(R(EX(9.97), EZ(3.40), EX(8.98), EZ(0.02), BOIS, "#2b2622", 1))
e.append(L(EX(9.475), EZ(3.40), EX(9.475), EZ(0.02), "#2b2622", 1))
for zz in (2.85, 1.55, 0.35):
    tri_row(8.98, 9.97, zz, 0.22, 6, "#e7c98e")
    tri_row(8.98, 9.97, zz + 0.30, -0.0001, 1, "none")
for xx in (9.23, 9.72):
    for zz in (2.25, 0.95):
        e.append(C(EX(xx), EZ(zz), 7, "#e7c98e", "#2b2622", 0.8) + C(EX(xx), EZ(zz), 3, "#a83c2a", "none", 0))
tri_row(8.88, 10.07, 3.66, 0.22, 5, BRONZE)
# sol, niveaux, cotes
e.append(L(EX(-0.6), EZ(0), EX(10.9), EZ(0), "#222", 2) + R(EX(-0.6), EZ(0), EX(10.9), EZ(-0.35), "url(#sol)", "none", 0))
e += lvl_marks(EZ, EX(-0.6) + 10, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (14.38, "+14,38"), (14.92, "+14,92")], "start")
e += [L(EX(0), EZ(-0.35) + 22, EX(10.25), EZ(-0.35) + 22, "#1f4e79", 0.8), tick(EX(0), EZ(-0.35) + 22), tick(EX(10.25), EZ(-0.35) + 22), T(EX(5.125), EZ(-0.35) + 18, "10,25", 9.5, "#1f4e79")]
e.append(T(EX(10.25), EZ(-0.35) + 42, "Est", 9, "#2471a3", "start") + T(EX(0), EZ(-0.35) + 42, "Ouest", 9, "#2471a3", "end"))
TAGS = [(1, 2.95, 9.0), (2, 1.2, 14.70), (3, 0.40, 13.67), (4, 2.40, 8.0), (5, 4.15, 7.62), (6, 6.20, 10.5), (7, 4.4, 1.5), (8, 9.47, 1.90)]
for (nn, x, z) in TAGS:
    e.append(C(EX(x), EZ(z), 9, "white", "#c0392b", 1.6) + T(EX(x), EZ(z) + 4, str(nn), 9.5, "#c0392b", b=True))
e.append('</svg>')
svg_el = "".join(e)

# ---------- planche de détails
D = svg_open(560, 1000)
D.insert(1, '<defs><pattern id="naj2" width="20" height="20" patternUnits="userSpaceOnUse"><rect width="20" height="20" fill="#3a2e26"/>'
            '<path d="M2 18 L10 4 L18 18 Z" fill="#c9a877"/></pattern></defs>')
D.append(T(20, 30, "Détails et matériaux", 14, "#222", "start", b=True))
# A — couronnement
D.append(T(20, 62, "A · Couronnement : shurafat à gradins et triangles de ventilation", 10.5, "#222", "start", b=True))
sc, ax0, ay0 = 90, 40, 80
zb = ay0 + 1.6 * sc
D.append(R(ax0, ay0 + 0.55 * sc, ax0 + 5.0 * sc, zb, PIERRE, "#5d4a3a", 1))
for i in range(5):
    xc = ax0 + (i + 0.5) * sc
    pts = [(-0.30, 0), (-0.30, 0.20), (-0.18, 0.20), (-0.18, 0.38), (-0.07, 0.38), (-0.07, 0.54), (0.07, 0.54), (0.07, 0.38), (0.18, 0.38), (0.18, 0.20), (0.30, 0.20), (0.30, 0)]
    D.append(P([(xc + dx * sc, ay0 + 0.55 * sc - dz * sc) for dx, dz in pts], PIERRE, "#5d4a3a", 1))
    for k in (-0.25, 0.25):
        D.append(P([(xc + (k - 0.10) * sc, zb - 0.45 * sc), (xc + (k + 0.10) * sc, zb - 0.45 * sc), (xc + k * sc, zb - 0.79 * sc)], "#2a211b", "none"))
D.append(L(ax0, ay0 + 0.55 * sc + 0.33 * sc, ax0 + 5.0 * sc, ay0 + 0.55 * sc + 0.33 * sc, GYPSE, 3))
for k, t in enumerate(["Merlons à trois gradins h 0,54, en pierre ou béton préfabriqué teinté : forme abstraite des shurafat najdies.",
                       "Triangles 0,20 × 0,34 réservés dans l'acrotère : ventilation de la terrasse et rappel des ouvertures najdies.",
                       "Bandeau clair (enduit type gypse) : ligne du « tasrif » qui souligne le couronnement."]):
    D.append(T(20, zb + 22 + k * 16, t, 8.2, "#333", "start"))
# B — travée de baie
by0 = 330
D.append(T(20, by0, "B · Travée verticale en retrait et écran à motif najdi", 10.5, "#222", "start", b=True))
sc, bx0 = 70, 40
top = by0 + 15
D.append(R(bx0, top, bx0 + 3.0 * sc, top + 3.06 * sc, PIERRE, "#5d4a3a", 1))
D.append(R(bx0 + 0.60 * sc, top, bx0 + 2.40 * sc, top + 3.06 * sc, ARGILE, "#5a3e28", 1))
D.append(R(bx0 + 0.80 * sc, top + 0.76 * sc, bx0 + 2.20 * sc, top + 2.11 * sc, VERRE, BRONZE, 1.6) + R(bx0 + 1.50 * sc, top + 0.76 * sc, bx0 + 2.20 * sc, top + 2.11 * sc, "url(#naj2)", BRONZE, 1))
D.append(R(bx0 + 0.60 * sc, top + 2.11 * sc, bx0 + 2.40 * sc, top + 2.21 * sc, GYPSE, "#888", 0.5))
for i in range(6):
    x0 = bx0 + 0.80 * sc + i * 1.40 * sc / 6
    D.append(P([(x0 + 3, top + 2.70 * sc), (x0 + 1.40 * sc / 6 - 3, top + 2.70 * sc), (x0 + 0.70 * sc / 6, top + 2.44 * sc)], GYPSE, "#a08a6a", 0.6))
for k, t in enumerate(["Travée en retrait de 8 cm, enduit argile", "(rythme vertical sur trois niveaux).", "Baie 1,40 × 1,25, menuiserie bronze.",
                       "Écran fixe en aluminium découpé laser,", "motif de triangles najdis, sur une moitié.", "Allège : frise de triangles en relief", "(moulage gypse ou GRC)."]):
    D.append(T(bx0 + 3.2 * sc, top + 20 + k * 16, t, 8.5, "#333", "start"))
# C — porte
cy0 = 600
D.append(T(20, cy0, "C · Porte d'entrée « najdie » contemporaine", 10.5, "#222", "start", b=True))
sc, dx0 = 55, 40
D.append(R(dx0, cy0 + 15, dx0 + 1.0 * sc, cy0 + 15 + 3.4 * sc, BOIS, "#2b2622", 1))
for zz in (0.55, 1.85, 3.05):
    for i in range(5):
        x0 = dx0 + i * 0.2 * sc
        D.append(P([(x0 + 2, cy0 + 15 + zz * sc), (x0 + 0.2 * sc - 2, cy0 + 15 + zz * sc), (x0 + 0.1 * sc, cy0 + 15 + (zz - 0.22) * sc)], "#e7c98e", "none"))
for zz in (1.2, 2.5):
    D.append(C(dx0 + 0.5 * sc, cy0 + 15 + zz * sc, 10, "#e7c98e", "#2b2622", 0.8) + C(dx0 + 0.5 * sc, cy0 + 15 + zz * sc, 4, "#a83c2a", "none", 0))
for k, t in enumerate(["Bois massif (ou panneau composite), peint en bandes", "de triangles et rosaces : vocabulaire des portes najdies,", "simplifié en deux couleurs (ocre clair, rouge).", "Encadrement clair et petit fronton de triangles."]):
    D.append(T(dx0 + 1.3 * sc, cy0 + 40 + k * 16, t, 8.5, "#333", "start"))
# D — palette
py0 = 830
D.append(T(20, py0, "D · Palette (repères de l'élévation)", 10.5, "#222", "start", b=True))
PAL = [(PIERRE, "1", "corps : pierre calcaire beige ou enduit pierre, assises"), (ARGILE, "4", "travées en retrait et socle : enduit argile / pierre sombre"),
       (BRONZE, "5", "menuiseries et écrans : aluminium bronze"), (GYPSE, "6", "appuis, bandeau, frises : gypse / GRC blanc cassé"), (BOIS, "8", "porte : bois peint")]
for i, (c, nn, t) in enumerate(PAL):
    yy = py0 + 14 + i * 28
    D.append(R(30, yy, 80, yy + 20, c, "#333", 0.8) + C(100, yy + 10, 9, "white", "#c0392b", 1.6) + T(100, yy + 14, nn, 9.5, "#c0392b", b=True))
    D.append(T(118, yy + 14, t, 9, "#333", "start"))
D.append('</svg>')
svg_det = "".join(D)

page("fac3", "Façade Nord — variante 3 « salmani contemporain » (référence najdie, Charte urbaine du roi Salmane)", svg_el + svg_det,
     "<ul><li><b>Référence :</b> l'architecture « salmanie » est définie par la <i>Charte urbaine du roi Salmane</i>, publiée par la Commission saoudienne de l'architecture et du design le 1er décembre 2021. Elle repose sur six valeurs : authenticité, continuité, centralité de l'humain, qualité de vie, innovation et durabilité. Son expression la plus connue dérive de l'architecture najdie de Riyad.</li>"
     "<li><b>Éléments repris :</b> 1) volume massif en pierre beige à assises horizontales ; 2) shurafat, merlons à gradins du couronnement ; 3) rangées de triangles de ventilation sous l'acrotère ; 4) travées verticales en retrait qui portent les baies sur trois niveaux ; 5) écrans métalliques à motif triangulaire ; 6) frises de triangles en relief aux allèges ; 7) porte en bois peint à bandes de triangles et rosaces.</li>"
     "<li><b>Lecture contemporaine :</b> les ornements sont géométriques, préfabriqués (GRC, alu découpé laser) et limités en nombre. Aucun pastiche de matériaux en terre n'est fait.</li>"
     "<li><b>Contexte d'Adrar :</b> l'architecture najdie et les ksour du Touat partagent l'origine en terre crue, les ouvertures triangulaires et le couronnement découpé. La variante reste donc cohérente avec le climat et le paysage local. La palette beige et argile convient au site.</li>"
     "<li><b>Plan :</b> les baies restent sur leurs axes. La petite baie F2 garde 0,70 m (9,20–9,90). La hauteur hors tout passe à +14,92 au sommet des merlons, sans compter l'édicule.</li>"
     "<li><b>Références :</b> Commission de l'architecture et du design (Ministère de la Culture, Arabie saoudite), <i>Charte urbaine du roi Salmane</i>, 2021 ; "
     "S. Al-Hathloul, <i>The Arab-Muslim City: Tradition, Continuity and Change in the Physical Environment</i>, Dar Al Sahan, 1996 ; "
     "W. Facey, <i>Back to Earth: Adobe Building in Saudi Arabia</i>, Al-Turath / London Centre of Arab Studies, 1997 ; "
     "R. Badran, Grande Mosquée de Riyad et réaménagement du centre ancien (Qasr al-Hukm), Prix Aga Khan d'architecture 1995.</li>"
     "<li><b>Avant le dépôt :</b> vérifier que la hauteur des merlons et les saillies sont admises par le règlement d'urbanisme de la commune d'Adrar.</li></ul>")
print("ok")
