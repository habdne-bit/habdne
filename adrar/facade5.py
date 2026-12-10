# Façade Nord — variante 5 « hybride » : composition salmanie (variante 4) réalisée en matériaux et couleurs d'Adrar.
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

PIERRE, PIERRE2, OMBRE, BOIS, BOIS_D, BRONZE = "#ecdfc6", "#e3d2b3", "#c4ad87", "#93602f", "#5e3b1f", "#3b3029"
OCRE, OCRE_C = "#b4552f", "#d39a6b"
S = 50; FX, FZ = 110, 70
def EX(x): return FX + (10.25 - x) * S          # vue depuis la rue : Est à gauche
def EZ(z): return FZ + (16.3 - z) * S
W = int(FX + 10.25 * S + 150); H = int(FZ + 17.0 * S + 90)
DEFS = ('<defs>'
        '<pattern id="cal" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="none"/>'
        '<circle cx="2" cy="2" r="0.55" fill="#000" fill-opacity="0.07"/><circle cx="5" cy="5.2" r="0.5" fill="#fff" fill-opacity="0.22"/></pattern>'
        '<pattern id="pl" width="36" height="18" patternUnits="userSpaceOnUse"><rect width="36" height="18" fill="#b8a07c"/>'
        '<path d="M0 18 H36 M18 0 V9 M0 9 H36 M9 9 V18 M27 9 V18" stroke="#7d6648" stroke-width="0.8"/></pattern>'
        '<pattern id="cal2" width="40" height="25" patternUnits="userSpaceOnUse"><rect width="40" height="25" fill="none"/>'
        '<path d="M0 25 H40 M40 0 V25" stroke="#a88f68" stroke-opacity="0.55" stroke-width="0.8"/></pattern>'
        '<linearGradient id="lum" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6d58f"/><stop offset="1" stop-color="#b98447"/></linearGradient>'
        '<pattern id="geo" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="#6a4122"/>'
        '<path d="M8 2 L13 8 L8 14 L3 8 Z" fill="#f0c97f"/><path d="M0 0 L3 0 L0 3 Z M16 0 L13 0 L16 3 Z M0 16 L3 16 L0 13 Z M16 16 L13 16 L16 13 Z" fill="#f0c97f"/>'
        '<circle cx="8" cy="8" r="1.3" fill="#6a4122"/></pattern>'
        '<pattern id="lat" width="16" height="14" patternUnits="userSpaceOnUse"><rect width="16" height="14" fill="#d39a6b"/>'
        '<path d="M4 6 L8 1.5 L12 6 Z" fill="#4a382a"/><path d="M-4 8 L0 12.5 L4 8 Z M12 8 L16 12.5 L20 8 Z" fill="#4a382a"/></pattern>'
        '<pattern id="latg" width="16" height="14" patternUnits="userSpaceOnUse"><rect width="16" height="14" fill="#d39a6b"/>'
        '<path d="M4 6 L8 1.5 L12 6 Z" fill="#e8b866"/><path d="M-4 8 L0 12.5 L4 8 Z M12 8 L16 12.5 L20 8 Z" fill="#e8b866"/></pattern>'
        '<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfe3f1"/><stop offset="1" stop-color="#fbf1df"/></linearGradient></defs>')
e = svg_open(W, H); e.insert(1, DEFS)
e.append(R(0, 0, W, EZ(0), "url(#ciel)", "none", 0))
e.append(T(W / 2, 30, "Façade Nord — variante 5 « hybride » : salmani × Adrar", 15, b=True))
def stone(xa, xb, za, zb, fill=PIERRE, pat="cal", sw=1.2):
    return R(EX(xb), EZ(zb), EX(xa), EZ(za), fill, "#6d5a42", sw) + R(EX(xb), EZ(zb), EX(xa), EZ(za), f"url(#{pat})", "none", 0)
def win(a, b, za, zb, n=2):                                   # baie vitrée à cadre bois et meneaux
    e.append(R(EX(b), EZ(zb), EX(a), EZ(za), "url(#lum)", BOIS_D, 2.2))
    for k in range(1, n):
        x = a + k * (b - a) / n
        e.append(L(EX(x), EZ(zb), EX(x), EZ(za), BOIS_D, 2.2))
def lampe(x, z):
    e.append(R(EX(x) - 3.5, EZ(z) - 8, EX(x) + 3.5, EZ(z) + 8, BRONZE, "none", 0) + R(EX(x) - 2, EZ(z) - 5, EX(x) + 2, EZ(z) + 5, "#ffd98a", "none", 0))
    e.append(f'<ellipse cx="{EX(x):.1f}" cy="{EZ(z) + 2:.1f}" rx="10" ry="20" fill="#ffd98a" fill-opacity="0.18"/>')

# ---------- volume B : plan principal (x 3,00 – 8,70)
e.append(stone(0, 10.25, 4.0, 14.30))
# ---------- volume A (Ouest, x 0 – 3,00) : cadre saillant en pierre portant un grand moucharabieh bois sur deux niveaux
e.append(stone(0, 3.0, 4.0, 14.38, PIERRE2) + R(EX(3.0), EZ(14.30), EX(3.0) + 7, EZ(4.0), OMBRE, "none", 0))
e.append(R(EX(2.55), EZ(13.10), EX(0.45), EZ(7.55), "#4a3524", "#3a2a1c", 1.5))         # embrasure profonde du cadre
e.append(R(EX(2.40), EZ(12.95), EX(0.60), EZ(7.70), "url(#geo)", BOIS_D, 1.4))           # moucharabieh bois découpé (2 niveaux)
e.append(L(EX(2.40), EZ(10.12), EX(0.60), EZ(10.12), BOIS_D, 2.5))                       # traverse au plancher
for zz in (7.06, 10.12):
    for k in range(1, 4):
        x = 0.80 + k * 0.35
        e.append(L(EX(x), EZ(zz + 2.30), EX(x), EZ(zz + 0.95), "#f0c97f", 1.1, d="5,3"))   # plis des panneaux pliants
win(0.80, 2.20, 5.00, 6.25, 3)                                                           # +4,00 : baie à meneaux sous le cadre
e.append(R(EX(2.30), EZ(5.00), EX(0.70), EZ(4.90), PIERRE, "#8a765a", 0.6))
# ---------- volume C (Est, x 8,70 – 10,25) : tour en pierre surélevée + claustra verticale ajourée (devant les petites baies F2)
e.append(R(EX(8.70), EZ(14.30), EX(8.70) + 7, EZ(4.0), OMBRE, "none", 0))
e.append(stone(8.70, 10.25, 4.0, 15.30, OCRE_C))
e.append(R(EX(9.95), EZ(14.90), EX(9.05), EZ(4.55), "url(#lat)", "#6d5a42", 1.2))
for z0 in (4.00, 7.06, 10.12):
    e.append(R(EX(9.90), EZ(z0 + 2.25), EX(9.20), EZ(z0 + 1.00), "url(#latg)", "none", 0))     # baie derrière la claustra
# ---------- volume B : baies à cadre bois et meneaux, encadrement pierre saillant
for (a, b) in [(3.75, 5.15), (6.95, 8.35)]:
    for z0 in (4.00, 7.06, 10.12):
        e.append(R(EX(b + 0.18), EZ(z0 + 2.43), EX(a - 0.18), EZ(z0 + 0.82), OCRE, "#7a3a1f", 1))
        e.append(R(EX(b + 0.18) + 1, EZ(z0 + 0.82), EX(a - 0.18), EZ(z0 + 0.82) + 4, OMBRE, "none", 0))
        win(a, b, z0 + 1.00, z0 + 2.25, 3)
# motif de triangles en grappe (losange) sur le trumeau central, dernier niveau
cx, cz = 6.05, 11.75
for r, cnt in enumerate([1, 2, 3, 4, 3, 2, 1]):
    for k in range(cnt):
        x = cx + (k - (cnt - 1) / 2) * 0.26; z = cz + (3 - r) * 0.24
        e.append(P([(EX(x - 0.08), EZ(z - 0.08)), (EX(x + 0.08), EZ(z - 0.08)), (EX(x), EZ(z + 0.08))], "#4a382a", "none"))
# frise haute de petits triangles (volume B)
for i in range(22):
    x = 3.25 + i * 0.245
    e.append(P([(EX(x), EZ(13.62)), (EX(x + 0.15), EZ(13.62)), (EX(x + 0.075), EZ(13.82))], "#4a382a", "none"))
for i in range(9):
    x = 0.35 + i * 0.27
    e.append(P([(EX(x), EZ(13.62)), (EX(x + 0.15), EZ(13.62)), (EX(x + 0.075), EZ(13.82))], "#4a382a", "none"))
e.append(L(EX(0), EZ(13.18), EX(10.25), EZ(13.18), "#b9a47f", 1.2))
# sous-face du porte-à-faux
e.append(R(EX(0), EZ(4.0), EX(10.25), EZ(3.86), "#5a4636", "none", 0))
# ---------- RDC : socle pierre grands formats, vitrines à cadre bois, portail d'entrée profond
e.append(stone(0, 10.25, 0, 3.86, "#dccaa8", "cal") + R(EX(10.25), EZ(0.50), EX(0), EZ(0), "url(#pl)", "#6d5a42", 1))
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    a2, b2 = a + (0.30 if a == 0 else 0.22), b - 0.22
    e.append(R(EX(b2), EZ(3.40), EX(a2), EZ(0.02), "#4a3524", "none", 0))
    win(a2 + 0.06, b2 - 0.06, 0.04, 2.70, 2)
    e.append(R(EX(b2 - 0.06), EZ(3.32), EX(a2 + 0.06), EZ(2.80), BOIS, BOIS_D, 1))
    e.append(T((EX(a2) + EX(b2)) / 2, EZ(3.06) + 4, f"ENSEIGNE {i + 1}", 8, "#f6e7c8", b=True))
for x in (3.0, 5.85): lampe(x, 2.30)
# portail : cadre en pierre saillant, porte bois à deux vantaux + imposte
e.append(R(EX(10.18), EZ(3.80), EX(8.80), EZ(0), OCRE_C, "#6d5a42", 1.4) + R(EX(10.18), EZ(3.80), EX(8.80), EZ(0), "url(#cal)", "none", 0))
e.append(R(EX(10.00), EZ(3.55), EX(8.98), EZ(0.12), "#3a2a1c", "none", 0))
e.append(R(EX(9.92), EZ(3.40), EX(9.06), EZ(2.85), "url(#lum)", BOIS_D, 1.4))
e.append(R(EX(9.92), EZ(2.75), EX(9.06), EZ(0.14), BOIS, BOIS_D, 1.4) + L(EX(9.49), EZ(2.75), EX(9.49), EZ(0.14), BOIS_D, 1.4))
for k in range(1, 6):
    e.append(L(EX(9.06 + k * 0.143), EZ(2.70), EX(9.06 + k * 0.143), EZ(0.20), "#7a4e28", 0.6))
e.append(L(EX(9.44), EZ(1.70), EX(9.44), EZ(1.05), "#d8c08a", 2) + L(EX(9.54), EZ(1.70), EX(9.54), EZ(1.05), "#d8c08a", 2))
e.append(R(EX(10.10), EZ(0.12), EX(8.88), EZ(0), "#d6c6a6", "#8a765a", 0.8))
lampe(8.70, 2.30)
e.append(T(EX(9.49), EZ(3.66) + 4, "N°", 8, BRONZE, b=True))
# sol, niveaux, cotes
e.append(L(EX(-0.6), EZ(0), EX(10.9), EZ(0), "#222", 2) + R(EX(-0.6), EZ(0), EX(10.9), EZ(-0.35), "url(#sol)", "none", 0))
e += lvl_marks(EZ, EX(-0.6) + 10, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (14.38, "+14,38"), (15.30, "+15,30")], "start")
e += [L(EX(0), EZ(-0.35) + 22, EX(10.25), EZ(-0.35) + 22, "#1f4e79", 0.8), tick(EX(0), EZ(-0.35) + 22), tick(EX(10.25), EZ(-0.35) + 22), T(EX(5.125), EZ(-0.35) + 18, "10,25", 9.5, "#1f4e79")]
for (xa, xb, lab) in [(0, 3.0, "A"), (3.0, 8.70, "B"), (8.70, 10.25, "C")]:
    e.append(T((EX(xa) + EX(xb)) / 2, EZ(-0.35) + 42, f"volume {lab}", 9, "#2471a3"))
TAGS = [(1, 5.95, 9.3), (2, 2.78, 10.5), (3, 9.5, 15.0), (4, 1.5, 4.6), (5, 6.05, 13.0), (6, 4.45, 5.3), (7, 7.25, 1.4), (8, 9.49, 2.0)]
for (nn, x, z) in TAGS:
    e.append(C(EX(x), EZ(z), 9, "white", "#c0392b", 1.6) + T(EX(x), EZ(z) + 4, str(nn), 9.5, "#c0392b", b=True))
e.append('</svg>')
svg_el = "".join(e)

# ---------- planche de détails
D = svg_open(560, 1060); D.insert(1, DEFS.replace('id="geo" width="16" height="16"', 'id="geo" width="16" height="16"'))
D.append(T(20, 30, "Détails et matériaux", 14, "#222", "start", b=True))
D.append(T(20, 62, "A · Moucharabieh pliant du volume A (alu imitation bois)", 10.5, "#222", "start", b=True))
D.append(R(40, 75, 40 + 1.8 * 90, 75 + 2.6 * 90, "url(#geo)", BOIS_D, 1.4))
for k, t in enumerate(["Aluminium thermolaqué imitation bois, découpe laser", "(losanges et triangles), taux de vide ≥ 40 %.",
                       "4 vantaux pliants par baie : ouverture totale pour", "l'éclairement et la ventilation des chambres.",
                       "Insensible aux UV et au sable, sans entretien lourd.", "Cadre saillant 30 cm en enduit sur ossature béton."]):
    D.append(T(230, 100 + k * 16, t, 8.5, "#333", "start"))
D.append(T(20, 350, "B · Claustra verticale du volume C", 10.5, "#222", "start", b=True))
D.append(R(40, 365, 40 + 0.9 * 110, 365 + 2.2 * 110, "url(#lat)", "#6d5a42", 1.2))
D.append(R(45, 365 + 0.9 * 110, 40 + 0.9 * 110 - 5, 365 + 1.5 * 110, "url(#latg)", "none", 0))
for k, t in enumerate(["Blocs en terre stabilisée ou béton teinté ocre,", "triangles alternés (pointe haute / basse) :", "motif najdi traité en trame continue.",
                       "Placée à 30 cm devant les petites baies de F2 :", "intimité sur rue, lumière filtrée, ventilation.", "La claustra monte jusqu'à l'acrotère surélevé", "qui masque l'édicule d'escalier."]):
    D.append(T(170, 390 + k * 16, t, 8.5, "#333", "start"))
D.append(T(20, 650, "C · Enduit à la chaux et soubassement en pierre locale", 10.5, "#222", "start", b=True))
D.append(R(40, 665, 280, 745, PIERRE, "#6d5a42", 1) + R(40, 665, 280, 745, "url(#cal)", "none", 0) + R(40, 725, 280, 745, "url(#pl)", "#6d5a42", 1))
D.append(T(300, 690, "Enduit à la chaux teinté pierre, taloché fin,", 8.5, "#333", "start") + T(300, 706, "joint creux aux planchers seulement.", 8.5, "#333", "start"))
D.append(T(300, 722, "Soubassement h 0,50 en moellons de pierre locale.", 8.5, "#333", "start"))
py0 = 790
D.append(T(20, py0, "D · Palette (repères de l'élévation)", 10.5, "#222", "start", b=True))
PAL = [(PIERRE, "1", "corps : enduit à la chaux teinté pierre (au lieu de la pierre importée)"), ("#6a4122", "2", "moucharabieh pliant : alu thermolaqué imitation bois"),
       (OCRE_C, "3", "volume C et portail : enduit ocre d'Adrar, claustra en terre stabilisée"), (BOIS, "4", "menuiseries alu imitation bois, meneaux"),
       ("#4a382a", "5", "grappe et frise de triangles creusés (motif commun Touat / Najd)"), (OCRE, "6", "tableaux de baies ocre rouge (la couleur d'Adrar en creux)"),
       ("#b8a07c", "7", "socle RDC : enduit sable + soubassement pierre locale"), (BOIS_D, "8", "porte : bois de palmier traité ou alu imitation bois")]
for i, (c, nn, t) in enumerate(PAL):
    yy = py0 + 14 + i * 28
    D.append(R(30, yy, 80, yy + 20, c, "#333", 0.8) + C(100, yy + 10, 9, "white", "#c0392b", 1.6) + T(100, yy + 14, nn, 9.5, "#c0392b", b=True))
    D.append(T(118, yy + 14, t, 9, "#333", "start"))
D.append('</svg>')
svg_det = "".join(D)

page("fac5", "Façade Nord — variante 5 « hybride » : composition salmanie, matériaux et couleurs d'Adrar", svg_el + svg_det,
     "<ul><li><b>Principe :</b> la composition de la variante 4 est conservée telle quelle : trois volumes emboîtés, un grand moucharabieh sur deux niveaux, une tour à claustra et un portail profond. Seuls les matériaux et les couleurs changent, pour s'ancrer à Adrar et réduire coût et entretien.</li>"
     "<li><b>Matériaux :</b> enduit à la chaux teinté pierre au lieu de la pierre calcaire importée ; aluminium thermolaqué imitation bois au lieu du bois massif (pas de dégradation par les UV ni par le sable) ; claustra en terre stabilisée ou béton teinté au lieu du GRC ; soubassement en pierre locale.</li>"
     "<li><b>Identité d'Adrar :</b> l'ocre du Touat sur le volume C et le portail ; des tableaux de baies ocre rouge (la couleur en creux, reprise de la variante 2) ; le triangle, motif commun aux ksour du Touat et à l'architecture najdie.</li>"
     "<li><b>Habitabilité :</b> le moucharabieh est fait de 4 vantaux pliants par baie et s'ouvre entièrement ; son taux de vide est d'au moins 40 %. Le calcul d'éclairement de la petite baie F2 derrière la claustra reste à faire.</li>"
     "<li><b>Plan inchangé :</b> baies sur leurs axes, petite baie F2 de 0,70 m. Le volume C est un acrotère surélevé à +15,30.</li>"
     "<li><b>Références :</b> <i>Charte urbaine du roi Salmane</i>, 2021 ; A. Moussaoui, <i>Espace et sacré au Sahara</i>, CNRS, 2002 ; A. Ravéreau, <i>Le M'Zab, une leçon d'architecture</i>, 1981 ; H. Houben &amp; H. Guillaud, <i>Traité de construction en terre</i> (CRAterre), Parenthèses, 1989 (terre stabilisée).</li>"
     "<li><b>Avant le dépôt :</b> faire valider par la commune d'Adrar la hauteur de l'acrotère surélevé et les saillies.</li></ul>")
print("ok")
