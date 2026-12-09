# Façade Nord — proposition « ksar contemporain » : écriture actuelle, références du Touat-Gourara.
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0}"

OCRE, OCRE_D, TERRE, SABLE, PALME, CHAUX, VERRE = "#b4552f", "#8e3f22", "#6e3b24", "#e3c79d", "#5b3a1e", "#f2e6d0", "#5f7f8f"
S = 50; FX, FZ = 110, 70
def EX(x): return FX + (10.25 - x) * S          # vue depuis la rue : Est à gauche
def EZ(z): return FZ + (16.6 - z) * S
W = int(FX + 10.25 * S + 150); H = int(FZ + 17.3 * S + 90)
e = svg_open(W, H)
e.insert(1, '<defs><pattern id="tex" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="none"/>'
            '<circle cx="1.5" cy="2" r="0.6" fill="#000" fill-opacity="0.10"/><circle cx="4.5" cy="4.6" r="0.5" fill="#fff" fill-opacity="0.10"/></pattern>'
            '<pattern id="pierre" width="24" height="12" patternUnits="userSpaceOnUse"><rect width="24" height="12" fill="none"/>'
            '<path d="M0 12 H24 M12 0 V12" stroke="#000" stroke-opacity="0.18" stroke-width="0.8"/></pattern>'
            '<pattern id="mou" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#5b3a1e"/>'
            '<path d="M1 9 L5 2 L9 9 Z" fill="#d9b98a"/></pattern>'
            '<pattern id="rid" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#6d6d6d"/>'
            '<path d="M1.5 6.5 L4 2 L6.5 6.5 Z" fill="#3c3c3c"/></pattern>'
            '<linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfe6f3"/><stop offset="1" stop-color="#fdf4e3"/></linearGradient></defs>')
e.append(R(0, 0, W, EZ(0), "url(#ciel)", "none", 0))
e.append(T(W / 2, 30, "Façade Nord — « ksar contemporain »", 15, b=True))
# ---------- édicule en retrait (vu au-dessus de l'acrotère)
e.append(R(EX(7.60), EZ(15.90), EX(10.25), EZ(14.38), "#c97b55", "#5a3a28", 0.8))
# ---------- corps des étages (porte-à-faux 1,20 m)
e.append(R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), OCRE, "#3b2418", 1.4) + R(EX(0), EZ(14.38), EX(10.25), EZ(4.0), "url(#tex)", "none", 0))
# acrotère : bande pleine + claustra de triangles (masque les capteurs, laisse passer le vent)
e.append(R(EX(0), EZ(14.38), EX(10.25), EZ(13.18), OCRE_D, "#3b2418", 1))
n = 22; w_ = 10.25 / n
for i in range(n):
    x0 = i * w_
    up = i % 2 == 0
    pts = [(EX(x0 + 0.10), EZ(13.40)), (EX(x0 + w_ - 0.10), EZ(13.40)), (EX(x0 + w_ / 2), EZ(14.05))] if up else \
          [(EX(x0 + 0.10), EZ(14.05)), (EX(x0 + w_ - 0.10), EZ(14.05)), (EX(x0 + w_ / 2), EZ(13.40))]
    e.append(P(pts, "#e9d5b5" if up else "#2a1810", "none"))
# couronnement : merlons stylisés (crénelage abstrait) sur les deux bordj d'angle
for (xa, xb) in [(0.0, 0.35), (9.90, 10.25)]:
    e.append(R(EX(xb), EZ(15.05), EX(xa), EZ(4.0), OCRE_D, "#3b2418", 1.2) + R(EX(xb), EZ(15.05), EX(xa), EZ(4.0), "url(#tex)", "none", 0))
    e.append(P([(EX(xb), EZ(15.05)), (EX(xa), EZ(15.05)), (EX((xa + xb) / 2), EZ(15.45))], OCRE_D, "#3b2418", 1))
    for z in (6.2, 9.26, 12.32):                     # meurtrières de ventilation (évocation des tours de ksar)
        e.append(R(EX((xa + xb) / 2 + 0.05), EZ(z + 0.55), EX((xa + xb) / 2 - 0.05), EZ(z), "#2a1810", "none", 0))
# joints creux aux niveaux de plancher
for z in (7.06, 10.12):
    e.append(L(EX(0.35), EZ(z), EX(9.90), EZ(z), "#6e2f18", 2.2))
# frise de triangles au nez du porte-à-faux (+4,00)
e.append(R(EX(0), EZ(4.0), EX(10.25), EZ(3.60), TERRE, "#2a1810", 1.2))
m = 34; w2 = 10.25 / m
for i in range(m):
    x0 = i * w2
    e.append(P([(EX(x0 + 0.03), EZ(3.66)), (EX(x0 + w2 - 0.03), EZ(3.66)), (EX(x0 + w2 / 2), EZ(3.94))], SABLE, "none"))
# ---------- baies des chambres + moucharabiehs coulissants (2 vantaux de 0,70)
WINS = [(0.80, 2.20), (3.75, 5.15), (6.95, 8.35)]
STATE = {4.00: ["F", "O", "D"], 7.06: ["O", "D", "F"], 10.12: ["D", "F", "O"]}   # F fermé, O ouvert, D demi
for z0 in (4.00, 7.06, 10.12):
    for (a, b), st in zip(WINS, STATE[z0]):
        e.append(R(EX(b + 0.15), EZ(z0 + 2.50), EX(a - 0.15), EZ(z0 + 0.80), SABLE, "#6e4b33", 1))         # cadre saillant
        e.append(R(EX(b), EZ(z0 + 2.25), EX(a), EZ(z0 + 1.00), VERRE, "#333", 0.8))
        e.append(L(EX(a - 0.72), EZ(z0 + 2.40), EX(b + 0.72), EZ(z0 + 2.40), "#2a1810", 1.6))              # rail haut
        for k, (la, lb) in enumerate([(a, a + 0.70), (a + 0.70, b)]):
            if st == "O" and a < 1.0: la, lb = (b + 0.03, b + 0.73) if k == 0 else (b, b + 0.70)   # vantaux télescopiques (bordj)
            elif st == "O":   la, lb = (a - 0.70, a) if k == 0 else (b, b + 0.70)
            elif st == "D": la, lb = (a - 0.35, a + 0.35) if k == 0 else (b - 0.35, b + 0.35)
            e.append(R(EX(lb), EZ(z0 + 2.37), EX(la), EZ(z0 + 0.88), "url(#mou)", "#2a1810", 0.9))
    # petite baie F2 (9,15-9,75) : claustra fixe
    e.append(R(EX(9.80), EZ(z0 + 2.45), EX(9.10), EZ(z0 + 0.85), SABLE, "#6e4b33", 1) + R(EX(9.75), EZ(z0 + 2.30), EX(9.15), EZ(z0 + 0.95), "url(#mou)", "#2a1810", 0.9))
# ---------- RDC : socle en pierre / béton bouchardé terre
e.append(R(EX(0), EZ(3.60), EX(10.25), EZ(0), TERRE, "#2a1810", 1.2) + R(EX(0), EZ(3.60), EX(10.25), EZ(0), "url(#pierre)", "none", 0))
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    a2, b2 = a + (0.25 if a == 0 else 0.20), b - 0.20
    e.append(R(EX(b2), EZ(3.20), EX(a2), EZ(0.02), "#3a2214", "none", 0))                                   # embrasure profonde
    e.append(R(EX(b2 - 0.08), EZ(2.70), EX(a2 + 0.08), EZ(0.02), "#9fc0cf", "#2a1810", 1))                   # vitrine
    e.append(L((EX(a2) + EX(b2)) / 2, EZ(2.70), (EX(a2) + EX(b2)) / 2, EZ(0.02), "#2a1810", 1))
    e.append(R(EX(b2 - 0.08), EZ(3.12), EX(a2 + 0.08), EZ(2.78), "url(#rid)", "#2a1810", 0.8))                # coffre rideau micro-perforé
    e.append(T((EX(a2) + EX(b2)) / 2, EZ(3.33) + 4, f"ENSEIGNE {i + 1}", 8, CHAUX, b=True))
# entrée des logements : porte bois de palmier + imposte claustra + numéro
e.append(R(EX(10.05), EZ(3.20), EX(8.90), EZ(0.02), "#3a2214", "none", 0))
e.append(R(EX(9.95), EZ(2.35), EX(9.00), EZ(0.02), PALME, "#2a1810", 1) + R(EX(9.95), EZ(3.05), EX(9.00), EZ(2.45), "url(#mou)", "#2a1810", 0.8))
for k in range(1, 6): e.append(L(EX(9.95 - k * 0.16), EZ(2.30), EX(9.95 - k * 0.16), EZ(0.10), "#3d2614", 0.8))
e.append(T((EX(8.90) + EX(10.05)) / 2, EZ(3.35) + 4, "N°", 8, CHAUX, b=True))
# sol, niveaux, cotes
e.append(L(EX(-0.6), EZ(0), EX(10.9), EZ(0), "#222", 2) + R(EX(-0.6), EZ(0), EX(10.9), EZ(-0.35), "url(#sol)", "none", 0))
e += lvl_marks(EZ, EX(-0.6) + 10, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (14.38, "+14,38"), (15.45, "+15,45")], "start")
e += [L(EX(0), EZ(-0.35) + 22, EX(10.25), EZ(-0.35) + 22, "#1f4e79", 0.8), tick(EX(0), EZ(-0.35) + 22), tick(EX(10.25), EZ(-0.35) + 22), T(EX(5.125), EZ(-0.35) + 18, "10,25", 9.5, "#1f4e79")]
e.append(T(EX(10.25), EZ(-0.35) + 42, "Est", 9, "#2471a3", "start") + T(EX(0), EZ(-0.35) + 42, "Ouest", 9, "#2471a3", "end"))
# repères matériaux
TAGS = [(1, 3.0, 13.18, 0), (2, 10.0, 15.6, 0), (3, 2.95, 8.6, 0), (4, 1.50, 5.45, 0), (5, 5.1, 3.80, 0), (6, 4.4, 1.6, 0), (7, 9.47, 1.2, 0), (8, 5.5, 10.12, 0)]
for (nn, x, z, _) in TAGS:
    e.append(C(EX(x), EZ(z), 9, "white", "#c0392b", 1.6) + T(EX(x), EZ(z) + 4, str(nn), 9.5, "#c0392b", b=True))
e.append('</svg>')
svg_el = "".join(e)

# ---------- planche de détails
D = svg_open(560, 1000)
D.insert(1, '<defs><pattern id="mou2" width="20" height="20" patternUnits="userSpaceOnUse"><rect width="20" height="20" fill="#5b3a1e"/>'
            '<path d="M2 18 L10 4 L18 18 Z" fill="#d9b98a"/></pattern><pattern id="tex2" width="6" height="6" patternUnits="userSpaceOnUse">'
            '<circle cx="1.5" cy="2" r="0.6" fill="#000" fill-opacity="0.10"/></pattern></defs>')
D.append(T(20, 30, "Détails et matériaux", 14, "#222", "start", b=True))
# A — acrotère claustra
D.append(T(20, 62, "A · Acrotère en claustra de triangles (h 1,20)", 10.5, "#222", "start", b=True))
ax0, ay0, sc = 20, 75, 110
D.append(R(ax0, ay0, ax0 + 4.6 * sc / 2, ay0 + 1.2 * sc, OCRE_D, "#3b2418", 1.2))
for i in range(10):
    x0 = ax0 + i * 0.23 * sc; up = i % 2 == 0
    pts = [(x0 + 4, ay0 + 0.98 * sc), (x0 + 0.23 * sc - 4, ay0 + 0.98 * sc), (x0 + 0.115 * sc, ay0 + 0.22 * sc)] if up else \
          [(x0 + 4, ay0 + 0.22 * sc), (x0 + 0.23 * sc - 4, ay0 + 0.22 * sc), (x0 + 0.115 * sc, ay0 + 0.98 * sc)]
    D.append(P(pts, "#e9d5b5" if up else "#2a1810", "none"))
D.append(T(ax0 + 270, ay0 + 22, "blocs préfabriqués en béton teinté", 8.5, "#333", "start") + T(ax0 + 270, ay0 + 38, "(ou terre stabilisée), éléments 23 cm,", 8.5, "#333", "start"))
D.append(T(ax0 + 270, ay0 + 54, "alternance pointe haute / pointe basse :", 8.5, "#333", "start") + T(ax0 + 270, ay0 + 70, "motif des parapets de ksour, masque", 8.5, "#333", "start"))
D.append(T(ax0 + 270, ay0 + 86, "les chauffe-eau, ventile la terrasse.", 8.5, "#333", "start") + T(ax0 + 270, ay0 + 102, "Garde-corps : grille intérieure h 1,10.", 8.5, "#333", "start"))
# B — baie + moucharabieh
by0 = 245
D.append(T(20, by0, "B · Baie 1,40 × 1,25 et moucharabieh coulissant (2 × 0,70)", 10.5, "#222", "start", b=True))
bx0, sc = 40, 95
D.append(R(bx0, by0 + 15, bx0 + 3.0 * sc, by0 + 15 + 1.9 * sc, OCRE, "#3b2418", 1) + R(bx0, by0 + 15, bx0 + 3.0 * sc, by0 + 15 + 1.9 * sc, "url(#tex2)", "none", 0))
D.append(R(bx0 + 0.65 * sc, by0 + 15 + 0.10 * sc, bx0 + 2.35 * sc, by0 + 15 + 1.80 * sc, SABLE, "#6e4b33", 1))
D.append(R(bx0 + 0.80 * sc, by0 + 15 + 0.35 * sc, bx0 + 2.20 * sc, by0 + 15 + 1.60 * sc, VERRE, "#333", 1))
D.append(L(bx0 + 0.05 * sc, by0 + 15 + 0.20 * sc, bx0 + 2.95 * sc, by0 + 15 + 0.20 * sc, "#2a1810", 2.4))
D.append(R(bx0 + 0.10 * sc, by0 + 15 + 0.25 * sc, bx0 + 0.80 * sc, by0 + 15 + 1.72 * sc, "url(#mou2)", "#2a1810", 1))
D.append(R(bx0 + 1.50 * sc, by0 + 15 + 0.25 * sc, bx0 + 2.20 * sc, by0 + 15 + 1.72 * sc, "url(#mou2)", "#2a1810", 1))
D.append(T(bx0 + 1.5 * sc, by0 + 15 + 1.9 * sc + 16, "vantail gauche ouvert · vantail droit fermé", 8.5, "#555"))
# coupe horizontale
py0 = by0 + 260
D.append(T(bx0, py0 - 0.27 * sc - 10, "coupe horizontale", 8.5, "#555", "start", b=True))
D.append(R(bx0, py0, bx0 + 0.80 * sc, py0 + 0.30 * sc, OCRE, "#3b2418", 1) + R(bx0 + 2.20 * sc, py0, bx0 + 3.0 * sc, py0 + 0.30 * sc, OCRE, "#3b2418", 1))
D.append(R(bx0 + 0.65 * sc, py0 - 0.15 * sc, bx0 + 0.80 * sc, py0 + 0.30 * sc, SABLE, "#6e4b33", 1) + R(bx0 + 2.20 * sc, py0 - 0.15 * sc, bx0 + 2.35 * sc, py0 + 0.30 * sc, SABLE, "#6e4b33", 1))
D.append(L(bx0 + 0.80 * sc, py0 + 0.12 * sc, bx0 + 2.20 * sc, py0 + 0.12 * sc, "#5f7f8f", 4))
D.append(R(bx0 + 0.10 * sc, py0 - 0.27 * sc, bx0 + 0.80 * sc, py0 - 0.22 * sc, PALME, "none", 0) + R(bx0 + 1.50 * sc, py0 - 0.27 * sc, bx0 + 2.20 * sc, py0 - 0.22 * sc, PALME, "none", 0))
D.append(T(bx0 + 3.05 * sc, py0 - 0.22 * sc, "← moucharabieh devant le cadre (rail inox)", 8, "#333", "start"))
D.append(T(bx0 + 3.05 * sc, py0 + 0.12 * sc + 3, "← vitrage, fenêtre oscillo-battante", 8, "#333", "start"))
D.append(T(bx0, py0 + 0.30 * sc + 18, "cadre saillant 15 cm = brise-soleil latéral ; rail haut, guide bas antidérapant", 8.5, "#333", "start"))
D.append(T(bx0, py0 + 0.30 * sc + 33, "panneau : bois de palmier traité ou aluminium thermolaqué découpé laser", 8.5, "#333", "start"))
# C — palette
cy0 = 600
D.append(T(20, cy0, "C · Palette et matériaux (repères de l'élévation)", 10.5, "#222", "start", b=True))
PAL = [(OCRE_D, "1", "acrotère, bordj d'angle : enduit chaux ocre rouge foncé"), ("#c97b55", "2", "édicule en retrait : ocre clair (se fond dans le ciel)"),
       (OCRE, "3", "corps : enduit à la chaux teinté ocre rouge, taloché grossier"), (SABLE, "4", "cadres de baies : béton sablé / pierre de taille beige"),
       (TERRE, "5", "frise de triangles et nez du porte-à-faux (préfa béton)"), ("#3a2214", "6", "socle RDC : pierre locale ou béton bouchardé terre"),
       (PALME, "7", "porte d'entrée et moucharabiehs : bois de palmier / alu"), ("#2a1810", "8", "joints creux aux planchers (ombre portée)")]
for i, (c, nn, t) in enumerate(PAL):
    yy = cy0 + 18 + i * 34
    D.append(R(30, yy, 80, yy + 24, c, "#333", 0.8) + C(100, yy + 12, 9, "white", "#c0392b", 1.6) + T(100, yy + 16, nn, 9.5, "#c0392b", b=True))
    D.append(T(118, yy + 16, t, 9, "#333", "start"))
D.append(T(20, cy0 + 305, "Enseignes : lettres découpées en métal patiné, sans caissons lumineux,", 8.5, "#555", "start"))
D.append(T(20, cy0 + 320, "dans le bandeau de pierre ; rideaux métalliques micro-perforés (même motif).", 8.5, "#555", "start"))
D.append('</svg>')
svg_det = "".join(D)

page("fac1", "Façade Nord — proposition « ksar contemporain » (écriture actuelle, identité du Touat-Gourara)", svg_el + svg_det,
     "<ul><li><b>Lecture tripartite du ksar :</b> le socle massif en terre (RDC commercial), le corps ocre percé de baies rares et profondes, et le couronnement crénelé. Ces trois parties sont réinterprétées en volumes simples, sans pastiche.</li>"
     "<li><b>Motif du triangle :</b> il revient à trois échelles : la claustra de l'acrotère, la frise du porte-à-faux, les moucharabiehs. C'est un décor récurrent des parapets et des claustras des ksour sahariens, traité ici en préfabrication contemporaine.</li>"
     "<li><b>Bordj d'angle :</b> deux pilastres massifs encadrent la façade et dépassent l'acrotère, comme les tours d'angle des ksour. Leurs fentes étroites servent à la ventilation des gaines.</li>"
     "<li><b>Moucharabiehs coulissants :</b> ils assurent l'intimité des chambres sur rue et la protection contre le vent de sable. Leur position change selon l'usage, ce qui anime la façade.</li>"
     "<li><b>Climat :</b> les baies restent de 1,40 × 1,25 et sont protégées par des cadres de 15 cm. Les enduits à la chaux sont respirants. L'ocre a une absorption solaire moyenne, compensée par l'isolation des murs (DTR C3-2 / C3-4).</li>"
     "<li><b>Références :</b> A. Moussaoui, <i>Espace et sacré au Sahara. Ksour et oasis du Sud-Ouest algérien</i>, CNRS Éditions, 2002 ; J.-C. Echallier, <i>Villages désertés et structures agraires anciennes du Touat-Gourara</i>, AMG, 1972 ; "
     "A. Ravéreau, <i>Le M'Zab, une leçon d'architecture</i>, Sindbad, 1981 ; H. Fathy, <i>Architecture for the Poor</i>, University of Chicago Press, 1973 (moucharabieh).</li>"
     "<li><b>Ajustement du plan :</b> la petite baie de la chambre F2 passe de 9,20–9,90 à 9,15–9,75 (0,60 m), pour laisser le bordj d'angle. Les vantaux de la baie côté Ouest sont télescopiques et se rangent du même côté.</li>"
     "<li><b>Avant le dépôt :</b> vérifier auprès de la commune d'Adrar (service de l'urbanisme) les éventuelles prescriptions de couleur et de saillies sur le domaine public.</li></ul>")
print("ok")
