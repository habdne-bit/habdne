# Façade Nord — variante 4 « salmani moderne » : volumes emboîtés en pierre claire, moucharabiehs bois, claustra verticale.
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

PIERRE, PIERRE2, OMBRE, BOIS, BOIS_D, BRONZE = "#ece0c8", "#e2d3b6", "#c4ad87", "#93602f", "#5e3b1f", "#3b3029"
S = 50; FX, FZ = 110, 70
def EX(x): return FX + (10.25 - x) * S          # vue depuis la rue : Est à gauche
def EZ(z): return FZ + (16.3 - z) * S
W = int(FX + 10.25 * S + 150); H = int(FZ + 17.0 * S + 90)
DEFS = ('<defs>'
        '<pattern id="cal" width="30" height="20" patternUnits="userSpaceOnUse"><rect width="30" height="20" fill="none"/>'
        '<path d="M0 20 H30 M30 0 V20" stroke="#b9a47f" stroke-opacity="0.55" stroke-width="0.7"/></pattern>'
        '<pattern id="cal2" width="40" height="25" patternUnits="userSpaceOnUse"><rect width="40" height="25" fill="none"/>'
        '<path d="M0 25 H40 M40 0 V25" stroke="#a88f68" stroke-opacity="0.55" stroke-width="0.8"/></pattern>'
        '<linearGradient id="lum" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6d58f"/><stop offset="1" stop-color="#b98447"/></linearGradient>'
        '<pattern id="geo" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="#6a4122"/>'
        '<path d="M8 2 L13 8 L8 14 L3 8 Z" fill="#f0c97f"/><path d="M0 0 L3 0 L0 3 Z M16 0 L13 0 L16 3 Z M0 16 L3 16 L0 13 Z M16 16 L13 16 L16 13 Z" fill="#f0c97f"/>'
        '<circle cx="8" cy="8" r="1.3" fill="#6a4122"/></pattern>'
        '<pattern id="lat" width="16" height="14" patternUnits="userSpaceOnUse"><rect width="16" height="14" fill="#ece0c8"/>'
        '<path d="M4 6 L8 1.5 L12 6 Z" fill="#4a382a"/><path d="M-4 8 L0 12.5 L4 8 Z M12 8 L16 12.5 L20 8 Z" fill="#4a382a"/></pattern>'
        '<pattern id="latg" width="16" height="14" patternUnits="userSpaceOnUse"><rect width="16" height="14" fill="#ece0c8"/>'
        '<path d="M4 6 L8 1.5 L12 6 Z" fill="#e8b866"/><path d="M-4 8 L0 12.5 L4 8 Z M12 8 L16 12.5 L20 8 Z" fill="#e8b866"/></pattern>'
        '<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfe3f1"/><stop offset="1" stop-color="#fbf1df"/></linearGradient></defs>')
e = svg_open(W, H); e.insert(1, DEFS)
e.append(R(0, 0, W, EZ(0), "url(#ciel)", "none", 0))
e.append(T(W / 2, 30, "Façade Nord — variante 4 « salmani moderne »", 15, b=True))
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
win(0.80, 2.20, 5.00, 6.25, 3)                                                           # +4,00 : baie à meneaux sous le cadre
e.append(R(EX(2.30), EZ(5.00), EX(0.70), EZ(4.90), PIERRE, "#8a765a", 0.6))
# ---------- volume C (Est, x 8,70 – 10,25) : tour en pierre surélevée + claustra verticale ajourée (devant les petites baies F2)
e.append(R(EX(8.70), EZ(14.30), EX(8.70) + 7, EZ(4.0), OMBRE, "none", 0))
e.append(stone(8.70, 10.25, 4.0, 15.30, PIERRE2))
e.append(R(EX(9.95), EZ(14.90), EX(9.05), EZ(4.55), "url(#lat)", "#6d5a42", 1.2))
for z0 in (4.00, 7.06, 10.12):
    e.append(R(EX(9.90), EZ(z0 + 2.25), EX(9.20), EZ(z0 + 1.00), "url(#latg)", "none", 0))     # baie derrière la claustra
# ---------- volume B : baies à cadre bois et meneaux, encadrement pierre saillant
for (a, b) in [(3.75, 5.15), (6.95, 8.35)]:
    for z0 in (4.00, 7.06, 10.12):
        e.append(R(EX(b + 0.18), EZ(z0 + 2.43), EX(a - 0.18), EZ(z0 + 0.82), PIERRE, "#8a765a", 1))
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
e.append(stone(0, 10.25, 0, 3.86, "#e4d5b9", "cal2"))
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    a2, b2 = a + (0.30 if a == 0 else 0.22), b - 0.22
    e.append(R(EX(b2), EZ(3.40), EX(a2), EZ(0.02), "#4a3524", "none", 0))
    win(a2 + 0.06, b2 - 0.06, 0.04, 2.70, 2)
    e.append(R(EX(b2 - 0.06), EZ(3.32), EX(a2 + 0.06), EZ(2.80), BOIS, BOIS_D, 1))
    e.append(T((EX(a2) + EX(b2)) / 2, EZ(3.06) + 4, f"ENSEIGNE {i + 1}", 8, "#f6e7c8", b=True))
for x in (3.0, 5.85): lampe(x, 2.30)
# portail : cadre en pierre saillant, porte bois à deux vantaux + imposte
e.append(R(EX(10.18), EZ(3.80), EX(8.80), EZ(0), PIERRE, "#6d5a42", 1.4) + R(EX(10.18), EZ(3.80), EX(8.80), EZ(0), "url(#cal)", "none", 0))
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
D.append(T(20, 62, "A · Moucharabieh bois du volume A (2 niveaux)", 10.5, "#222", "start", b=True))
D.append(R(40, 75, 40 + 1.8 * 90, 75 + 2.6 * 90, "url(#geo)", BOIS_D, 1.4))
for k, t in enumerate(["Panneaux en bois massif traité (ou alu imitation bois)", "découpés en losanges et triangles, taux de vide ≥ 40 %.",
                       "Panneaux pliants devant chaque baie : ouverture totale", "pour la ventilation et l'éclairement des chambres.",
                       "Le cadre en pierre saillant (30 cm) porte l'ombre."]):
    D.append(T(230, 100 + k * 16, t, 8.5, "#333", "start"))
D.append(T(20, 350, "B · Claustra verticale du volume C", 10.5, "#222", "start", b=True))
D.append(R(40, 365, 40 + 0.9 * 110, 365 + 2.2 * 110, "url(#lat)", "#6d5a42", 1.2))
D.append(R(45, 365 + 0.9 * 110, 40 + 0.9 * 110 - 5, 365 + 1.5 * 110, "url(#latg)", "none", 0))
for k, t in enumerate(["Blocs préfabriqués en GRC ou pierre reconstituée,", "triangles alternés (pointe haute / basse) :", "motif najdi traité en trame continue.",
                       "Placée à 30 cm devant les petites baies de F2 :", "intimité sur rue, lumière filtrée, ventilation.", "La claustra monte jusqu'à l'acrotère surélevé", "qui masque l'édicule d'escalier."]):
    D.append(T(170, 390 + k * 16, t, 8.5, "#333", "start"))
D.append(T(20, 650, "C · Calepinage de la pierre", 10.5, "#222", "start", b=True))
D.append(R(40, 665, 280, 745, PIERRE, "#6d5a42", 1) + R(40, 665, 280, 745, "url(#cal)", "none", 0))
D.append(T(300, 690, "Pierre calcaire beige clair 60 × 40, joints fins,", 8.5, "#333", "start") + T(300, 706, "pose en grille, finition adoucie.", 8.5, "#333", "start"))
D.append(T(300, 722, "Socle RDC : grands formats 80 × 50.", 8.5, "#333", "start"))
py0 = 790
D.append(T(20, py0, "D · Palette (repères de l'élévation)", 10.5, "#222", "start", b=True))
PAL = [(PIERRE, "1", "pierre calcaire beige clair, calepinage en grille"), ("#6a4122", "2", "moucharabieh bois à motifs géométriques"),
       ("#4a382a", "3", "claustra ajourée (GRC teinte pierre)"), (BOIS, "4", "menuiseries bois / alu imitation bois, meneaux"),
       ("#4a382a", "5", "grappe et frise de triangles creusés"), (PIERRE2, "6", "encadrements saillants de baies en pierre"),
       ("#e4d5b9", "7", "socle RDC, vitrines à cadre bois, appliques"), (BOIS_D, "8", "portail : porte bois deux vantaux + imposte")]
for i, (c, nn, t) in enumerate(PAL):
    yy = py0 + 14 + i * 28
    D.append(R(30, yy, 80, yy + 20, c, "#333", 0.8) + C(100, yy + 10, 9, "white", "#c0392b", 1.6) + T(100, yy + 14, nn, 9.5, "#c0392b", b=True))
    D.append(T(118, yy + 14, t, 9, "#333", "start"))
D.append('</svg>')
svg_det = "".join(D)

page("fac4", "Façade Nord — variante 4 « salmani moderne » (volumes emboîtés, pierre claire, moucharabiehs bois)", svg_el + svg_det,
     "<ul><li><b>Composition :</b> la façade est lue comme trois volumes emboîtés, à la manière des villas salmanies contemporaines. A (Ouest) est un cadre en pierre saillant qui porte un grand moucharabieh bois sur deux niveaux. B (centre) est le plan principal, avec des baies à meneaux bois. C (Est) est une tour en pierre surélevée à +15,30, munie d'une claustra verticale ajourée.</li>"
     "<li><b>Éléments repris :</b> pierre calcaire claire en grille ; moucharabieh bois à losanges et triangles ; claustra verticale à triangles alternés ; grappe de triangles en losange sur le trumeau ; frise de petits triangles en haut ; baies à cadre bois et meneaux verticaux ; portail profond en pierre avec porte bois à deux vantaux et imposte ; appliques murales.</li>"
     "<li><b>Habitabilité :</b> les moucharabiehs devant les chambres sont pliants et ont au moins 40 % de vide. La claustra est à 30 cm devant les petites baies, ce qui préserve l'éclairement naturel ; il reste à vérifier par le calcul.</li>"
     "<li><b>Plan inchangé :</b> les baies restent sur leurs axes. La petite baie F2 garde 0,70 m (9,20–9,90). Le volume C n'est qu'un acrotère surélevé (+15,30) qui masque l'édicule d'escalier.</li>"
     "<li><b>Références :</b> Commission de l'architecture et du design (Ministère de la Culture, Arabie saoudite), <i>Charte urbaine du roi Salmane</i>, 2021 ; "
     "S. Al-Hathloul, <i>The Arab-Muslim City</i>, Dar Al Sahan, 1996 ; W. Facey, <i>Back to Earth: Adobe Building in Saudi Arabia</i>, 1997. Planche de référence fournie par le maître d'ouvrage (modèles salmanis modernes).</li>"
     "<li><b>Avant le dépôt :</b> faire valider par la commune d'Adrar la hauteur de l'acrotère surélevé et les saillies (cadres, portail) sur le domaine public.</li></ul>")
print("ok")
