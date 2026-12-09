# Façade Nord — variante 2 « minimaliste » : volume pur, matière locale, peu d'éléments.
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

SABLE, OCRE, TERRE, PALME, NOIR, VERRE = "#e6d6ba", "#b4552f", "#7b5a43", "#6b4626", "#2b2622", "#7f98a3"
S = 50; FX, FZ = 110, 70
def EX(x): return FX + (10.25 - x) * S          # vue depuis la rue : Est à gauche
def EZ(z): return FZ + (16.0 - z) * S
W = int(FX + 10.25 * S + 150); H = int(FZ + 16.7 * S + 90)
e = svg_open(W, H)
e.insert(1, '<defs><pattern id="tal" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="none"/>'
            '<circle cx="2" cy="2" r="0.55" fill="#000" fill-opacity="0.07"/><circle cx="5" cy="5.2" r="0.5" fill="#fff" fill-opacity="0.18"/></pattern>'
            '<pattern id="jrid" width="7" height="10" patternUnits="userSpaceOnUse"><rect width="7" height="10" fill="none"/>'
            '<rect x="0.6" width="3.4" height="10" fill="#6b4626"/><rect x="0.6" width="1" height="10" fill="#8a6038"/></pattern>'
            '<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d6e9f4"/><stop offset="1" stop-color="#fbf5ea"/></linearGradient></defs>')
e.append(R(0, 0, W, EZ(0), "url(#ciel)", "none", 0))
e.append(T(W / 2, 30, "Façade Nord — variante 2 « minimaliste »", 15, b=True))
# édicule en retrait, même teinte, à peine plus sombre
e.append(R(EX(7.60), EZ(15.55), EX(10.25), EZ(14.38), "#d8c6a6", "#8c7a62", 0.8))
# ---------- volume des étages : un seul monolithe enduit chaux sable
e.append(R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), SABLE, "#5d4a3a", 1.4) + R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), "url(#tal)", "none", 0))
# joint creux unique sous l'acrotère (le seul trait horizontal du volume)
e.append(L(EX(0), EZ(13.18), EX(10.25), EZ(13.18), "#a8957a", 1.6))
# acrotère : ligne de petits triangles évidés (rappel discret des claustras de ksour), centrée
n = 19; w_ = 0.26; x0 = (10.25 - n * w_) / 2
for i in range(n):
    xa = x0 + i * w_
    e.append(P([(EX(xa + 0.05), EZ(13.62)), (EX(xa + w_ - 0.05), EZ(13.62)), (EX(xa + w_ / 2), EZ(13.90))], "#3c2a1c", "none"))
# ---------- baies : niches profondes (30 cm), tableaux enduits ocre rouge = la « terre » du ksar dans un volume clair
WINS = [(0.80, 2.20), (3.75, 5.15), (6.95, 8.35)]
POS = {4.00: [0, 1, 2], 7.06: [2, 0, 1], 10.12: [1, 2, 0]}          # position du panneau de jrid : 0 gauche, 1 milieu, 2 dégagé
def baie(a, b, z0, pos):
    e.append(R(EX(b), EZ(z0 + 2.25), EX(a), EZ(z0 + 1.00), OCRE, "none", 0))                       # tableau ocre (vu en biais)
    e.append(R(EX(b - 0.10), EZ(z0 + 2.15), EX(a + 0.10), EZ(z0 + 1.00), VERRE, "#2b2622", 0.8))    # vitrage au nu intérieur
    e.append(L(EX((a + b) / 2), EZ(z0 + 2.15), EX((a + b) / 2), EZ(z0 + 1.00), "#2b2622", 0.8))
    e.append(R(EX(b + 0.02), EZ(z0 + 1.00), EX(a - 0.02), EZ(z0 + 0.94), "#cbb796", "#8c7a62", 0.6))   # appui fin
    if pos < 2:                                                       # panneau coulissant 0,70 en lames de nervure de palmier
        la = a if pos == 0 else a + 0.35
        e.append(R(EX(la + 0.70), EZ(z0 + 2.22), EX(la), EZ(z0 + 1.02), "url(#jrid)", "#4a3020", 0.8))
for z0 in (4.00, 7.06, 10.12):
    for (a, b), p in zip(WINS, POS[z0]): baie(a, b, z0, p)
    baie(9.20, 9.90, z0, 2)                                           # petite baie F2 (dimension d'origine rétablie)
# sous-face du porte-à-faux : ombre nette
e.append(R(EX(0), EZ(4.0), EX(10.25), EZ(3.88), "#4a3b2f", "none", 0))
# ---------- RDC : socle en retrait visuel, béton teinté terre lissé, grandes vitrines
e.append(R(EX(0), EZ(3.88), EX(10.25), EZ(0), TERRE, "#2b2622", 1.2))
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    a2, b2 = a + (0.25 if a == 0 else 0.15), b - 0.15
    e.append(R(EX(b2), EZ(3.55), EX(a2), EZ(0.02), NOIR, "none", 0))                     # cadre acier noir mince
    e.append(R(EX(b2 - 0.06), EZ(2.95), EX(a2 + 0.06), EZ(0.02), "#a9c3cd", "none", 0))  # vitrine toute hauteur
    e.append(L((EX(a2) + EX(b2)) / 2, EZ(2.95), (EX(a2) + EX(b2)) / 2, EZ(0.02), NOIR, 1.4))
    e.append(T((EX(a2) + EX(b2)) / 2, EZ(3.25) + 4, f"ENSEIGNE {i + 1}", 8, "#e6d6ba", b=True))   # lettres découpées sur bandeau acier
# entrée des logements : porte pleine hauteur en lames de palmier + numéro
e.append(R(EX(10.05), EZ(3.55), EX(8.90), EZ(0.02), "#3a2a1e", "none", 0))
e.append(R(EX(9.98), EZ(3.48), EX(8.97), EZ(0.02), "url(#jrid)", "#3a2a1e", 0.8))
e.append(T(EX(9.48), EZ(3.70) + 4, "N°", 8, "#e6d6ba", b=True))
# sol, niveaux, cotes
e.append(L(EX(-0.6), EZ(0), EX(10.9), EZ(0), "#222", 2) + R(EX(-0.6), EZ(0), EX(10.9), EZ(-0.35), "url(#sol)", "none", 0))
e += lvl_marks(EZ, EX(-0.6) + 10, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (14.38, "+14,38")], "start")
e += [L(EX(0), EZ(-0.35) + 22, EX(10.25), EZ(-0.35) + 22, "#1f4e79", 0.8), tick(EX(0), EZ(-0.35) + 22), tick(EX(10.25), EZ(-0.35) + 22), T(EX(5.125), EZ(-0.35) + 18, "10,25", 9.5, "#1f4e79")]
e.append(T(EX(10.25), EZ(-0.35) + 42, "Est", 9, "#2471a3", "start") + T(EX(0), EZ(-0.35) + 42, "Ouest", 9, "#2471a3", "end"))
TAGS = [(1, 2.4, 10.9), (2, 1.6, 13.76), (3, 4.45, 8.6), (4, 7.30, 12.0), (5, 4.4, 1.6), (6, 9.47, 1.0), (7, 1.5, 3.70)]
for (nn, x, z) in TAGS:
    e.append(C(EX(x), EZ(z), 9, "white", "#c0392b", 1.6) + T(EX(x), EZ(z) + 4, str(nn), 9.5, "#c0392b", b=True))
e.append('</svg>')
svg_el = "".join(e)

# ---------- planche de détails
D = svg_open(560, 900)
D.insert(1, '<defs><pattern id="jrid2" width="12" height="10" patternUnits="userSpaceOnUse"><rect width="12" height="10" fill="none"/>'
            '<rect x="1" width="6" height="10" fill="#6b4626"/><rect x="1" width="1.6" height="10" fill="#8a6038"/></pattern></defs>')
D.append(T(20, 30, "Détails et matériaux", 14, "#222", "start", b=True))
# A — coupe horizontale de la baie
D.append(T(20, 62, "A · Baie en niche profonde — coupe horizontale", 10.5, "#222", "start", b=True))
sc, bx0, py0 = 120, 40, 110
D.append(R(bx0, py0, bx0 + 0.80 * sc, py0 + 0.30 * sc, SABLE, "#5d4a3a", 1) + R(bx0 + 2.20 * sc, py0, bx0 + 3.6 * sc, py0 + 0.30 * sc, SABLE, "#5d4a3a", 1))
D.append(R(bx0 + 0.74 * sc, py0, bx0 + 0.80 * sc, py0 + 0.30 * sc, OCRE, "none", 0) + R(bx0 + 2.20 * sc, py0, bx0 + 2.26 * sc, py0 + 0.30 * sc, OCRE, "none", 0))
D.append(L(bx0 + 0.80 * sc, py0 + 0.24 * sc, bx0 + 2.20 * sc, py0 + 0.24 * sc, VERRE, 4))
D.append(R(bx0 + 2.20 * sc, py0 + 0.03 * sc, bx0 + 2.90 * sc, py0 + 0.08 * sc, "#6b4626", "none", 0))
D.append(L(bx0 + 0.80 * sc, py0 + 0.02 * sc, bx0 + 2.95 * sc, py0 + 0.02 * sc, "#555", 1, d="4,3"))
D.append(T(bx0 + 2.55 * sc, py0 - 8, "panneau de jrid 0,70 (rangé)", 8, "#333"))
D.append(T(bx0 + 1.50 * sc, py0 + 0.30 * sc + 16, "vitrage au nu intérieur — niche de 30 cm", 8, "#333"))
D.append(T(bx0, py0 + 0.30 * sc + 40, "Tableaux et linteau enduits ocre rouge : la couleur n'apparaît qu'en creux,", 8.5, "#333", "start"))
D.append(T(bx0, py0 + 0.30 * sc + 55, "comme la terre crue dans l'ombre des ruelles du ksar. La niche ombre le vitrage", 8.5, "#333", "start"))
D.append(T(bx0, py0 + 0.30 * sc + 70, "(soleil haut l'été) sans élément rapporté. Rail encastré dans le linteau.", 8.5, "#333", "start"))
# B — panneau de jrid et acrotère
by0 = 290
D.append(T(20, by0, "B · Panneau coulissant en nervures de palmier (jrid)", 10.5, "#222", "start", b=True))
D.append(R(40, by0 + 15, 40 + 0.70 * 160, by0 + 15 + 1.20 * 160, "url(#jrid2)", "#4a3020", 1))
for k, t in enumerate(["nervures de palmier dattier traitées (autoclave)", "ou lames d'aluminium thermolaqué teinte bois,", "cadre acier 30×30, espacement 2 cm :",
                       "filtre le sable et la vue, laisse passer l'air.", "Le palmier est le matériau des toitures", "et des portes traditionnelles du Touat."]):
    D.append(T(175, by0 + 40 + k * 16, t, 8.5, "#333", "start"))
ay0 = by0 + 250
D.append(T(20, ay0, "C · Acrotère : une seule ligne de triangles évidés", 10.5, "#222", "start", b=True))
D.append(R(40, ay0 + 15, 500, ay0 + 15 + 1.20 * 60, SABLE, "#5d4a3a", 1))
for i in range(12):
    xa = 70 + i * 34
    D.append(P([(xa + 4, ay0 + 15 + 0.72 * 60), (xa + 30, ay0 + 15 + 0.72 * 60), (xa + 17, ay0 + 15 + 0.30 * 60)], "#3c2a1c", "none"))
D.append(T(40, ay0 + 105, "triangles 0,16 × 0,28 obtenus par réservation dans l'acrotère (moules perdus) ;", 8.5, "#333", "start"))
D.append(T(40, ay0 + 120, "motif des parapets et claustras de ksour, réduit à un trait.", 8.5, "#333", "start"))
# D — palette
cy0 = ay0 + 160
D.append(T(20, cy0, "D · Palette (repères de l'élévation)", 10.5, "#222", "start", b=True))
PAL = [(SABLE, "1", "volume : enduit à la chaux teinté sable, taloché fin"), (OCRE, "3", "tableaux de baies : enduit chaux ocre rouge"),
       ("#6b4626", "4", "panneaux et porte : jrid / alu teinte palmier"), (TERRE, "5", "socle RDC : béton teinté terre, lissé"), (NOIR, "7", "menuiseries RDC : acier noir mat")]
for i, (c, nn, t) in enumerate(PAL):
    yy = cy0 + 16 + i * 30
    D.append(R(30, yy, 80, yy + 22, c, "#333", 0.8) + C(100, yy + 11, 9, "white", "#c0392b", 1.6) + T(100, yy + 15, nn, 9.5, "#c0392b", b=True))
    D.append(T(118, yy + 15, t, 9, "#333", "start"))
D.append(T(20, cy0 + 180, "Repères 2 = acrotère évidé, 6 = porte des logements (jrid).", 8.5, "#555", "start"))
D.append('</svg>')
svg_det = "".join(D)

page("fac2", "Façade Nord — variante 2 « minimaliste » (volume pur, touches locales)", svg_el + svg_det,
     "<ul><li><b>Principe :</b> un seul volume clair, enduit à la chaux couleur sable, sans corniche, sans bandeau et sans pilastre. Le dessin repose sur trois choses seulement : le plein, le creux et l'ombre.</li>"
     "<li><b>Touche locale 1, la couleur en creux :</b> l'ocre rouge n'apparaît que dans les tableaux des baies, profondes de 30 cm. On ne la voit qu'en biais, comme la terre crue dans l'ombre d'un ksar.</li>"
     "<li><b>Touche locale 2, le palmier :</b> les panneaux coulissants de 0,70 m sont en nervures de palmier (jrid) ou en aluminium de teinte bois. Ils assurent l'intimité et filtrent le sable. La porte d'entrée est faite du même matériau.</li>"
     "<li><b>Touche locale 3, le triangle :</b> une seule ligne de triangles évidés dans l'acrotère. C'est le motif des ksour réduit à un trait.</li>"
     "<li><b>Socle :</b> le RDC est en béton teinté terre, avec des vitrines toute hauteur et des cadres en acier noir mince. Les enseignes sont en lettres découpées. L'ombre franche de la sous-face du porte-à-faux sépare les deux mondes.</li>"
     "<li><b>Plan :</b> sans bordj d'angle, la petite baie de la chambre F2 retrouve sa dimension d'origine (9,20–9,90, soit 0,70 m). L'ajustement de la variante 1 est donc annulé.</li>"
     "<li><b>Climat :</b> les niches profondes jouent le rôle de brise-soleil intégré. La couleur claire limite l'absorption solaire. L'isolation reste à justifier par le calcul thermique réglementaire (DTR C3-2 / C3-4).</li>"
     "<li><b>Références :</b> A. Ravéreau, <i>Le M'Zab, une leçon d'architecture</i>, Sindbad, 1981 (économie des moyens, volume et lumière) ; "
     "A. Moussaoui, <i>Espace et sacré au Sahara</i>, CNRS Éditions, 2002 ; H. Fathy, <i>Architecture for the Poor</i>, University of Chicago Press, 1973.</li></ul>")
print("ok")
