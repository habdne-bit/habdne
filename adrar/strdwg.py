# Dossier d'exécution — structure (planches STR-01 à STR-05), à partir de strcalc.py.
# Repère et miroir identiques aux planches APD (Est à gauche, rue en bas).
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0} table{border-collapse:collapse;font-size:11px} td,th{border:1px solid #999;padding:3px 6px;text-align:center} th{background:#eef}"
import strcalc as K
import io as _io, contextlib as _cl
with _cl.redirect_stdout(_io.StringIO()):
    import revue_structure as RV
RVB = {r["nom"]: r for r in RV.RES["poutres"]}

COLS_GF = [(x, y) for y in (0, 3.0, 7.74, 12.0) for x in XS] + [(8.70, 4.77), (10.25, 4.77), (7.60, 12.0)]
COLS_UP = [(x, y) for y in (0.0, 3.0, 7.74, 12.0) for x in XS] + [(7.60, 12.0)]          # rév. H : ossature classique, poteaux continus
# 4C′ (8,70 ; 4,77) : poteau de palier arrêté sous PP à +2,00 ; 5C′ (10,25 ; 4,77) : arrêté sous le chaînage du mur mitoyen à +4,00 — ni l'un ni l'autre aux étages
CART = ("Projet : immeuble mixte R+3 — Adrar · Structure béton armé · Béton fc28 = 25 MPa (dosage 350 kg/m³) · Acier HA FeE400 · "
        "Enrobage : 5 cm fondations, 3 cm poutres et poteaux, 2 cm dalles")
SIGN = ("<p style='color:#922b21'><b>Document à faire vérifier et signer par l'ingénieur structure agréé et viser par le CTC avant exécution.</b> "
        "Fondations : σ̄ sol = 0,20 MPa selon le rapport géotechnique (STR-01 rév. H, DTR BC 2.33.1).</p>")

def frame(S, OX, OY, ymin):
    X = lambda x: OX + (10.25 - x) * S
    Y = lambda y: OY + (12.0 - y) * S
    RR = lambda x0, y0, x1, y1, fill, stroke="#222", sw=1, extra="": R(X(x0), Y(y0), X(x1), Y(y1), fill, stroke, sw, extra)
    return X, Y, RR

def axes(o, X, Y, ymin, AXY):
    for nme, x in [("1", 0.0), ("2", 3.00), ("3", 5.85), ("4", 8.70), ("5", 10.25)]:
        o.append(L(X(x), Y(12) - 20, X(x), Y(12) - 40, "#777", 0.6, "4 2") + C(X(x), Y(12) - 52, 12, "white", "#333") + T(X(x), Y(12) - 48, nme, 10.5, b=True))
    for nme, y in AXY:
        o.append(L(X(0) + 20, Y(y), X(0) + 40, Y(y), "#777", 0.6, "4 2") + C(X(0) + 52, Y(y), 12, "white", "#333") + T(X(0) + 52, Y(y) + 4, nme, 10.5, b=True))
    py_ = Y(ymin) + 40
    o.append(L(X(0), py_, X(10.25), py_, "#1f4e79", 0.8))
    for (u, v) in zip(XS, XS[1:]): o.append(tick(X(u), py_) + T((X(u) + X(v)) / 2, py_ - 5, f(v - u), 10, "#1f4e79"))
    o.append(tick(X(10.25), py_) + T(X(5.125), py_ + 24, "RUE — NORD ↓", 11, "#555", b=True))
    ys = [y for _, y in AXY]
    cx_ = X(0) + 82
    for (u, v) in zip(ys, ys[1:]): o.append(tick(cx_, Y(u)) + T(cx_ + 6, (Y(u) + Y(v)) / 2 + 4, f(v - u), 10, "#1f4e79", "start"))
    o.append(L(cx_, Y(ys[0]), cx_, Y(ys[-1]), "#1f4e79", 0.8) + tick(cx_, Y(ys[-1])))

def col_sq(o, RR, x, y, fill="#111", ymin=-1.2):
    cx = min(max(x, 0.15), 10.10); cy = min(max(y, ymin + 0.15), 11.85)
    w, h = (0.35, 0.35) if fill == "#111" else (0.30, 0.30)          # sections uniques : 35 × 35 au RDC, 30 × 30 aux étages (poteaux_ferraillage.py)
    o.append(RR(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, fill, "#111", 1.2))

def beam_x(o, X, Y, RR, y, x0, x1, w, label, col="#c0392b", lx=None, ymin=-1.2):
    yc = min(max(y, ymin + w / 2), 12 - w / 2)
    o.append(RR(x0, yc - w / 2, x1, yc + w / 2, col, "#333", 0.8, ' fill-opacity="0.55"'))
    if label: o.append(T(X(lx if lx is not None else (x0 + x1) / 2), Y(yc) - w * 25 - 4, label, 8.5, "#7b241c", b=True, halo=True))
def beam_y(o, X, Y, RR, x, y0, y1, w, label=None, col="#2874a6", ly=None, rot=-90):
    xc = min(max(x, w / 2), 10.25 - w / 2)
    o.append(RR(xc - w / 2, y0, xc + w / 2, y1, col, "#333", 0.8, ' fill-opacity="0.5"'))
    if label: o.append(T(X(xc) + 12, Y(ly if ly is not None else (y0 + y1) / 2), label, 8, "#1b4f72", b=True, rot=rot, halo=True))
def tremie(o, X, Y, RR, x0, y0, x1, y1, t1, t2=""):
    o.append(RR(x0, y0, x1, y1, "white", "#333", 1.2) + L(X(x0), Y(y0), X(x1), Y(y1), "#555", 0.8) + L(X(x0), Y(y1), X(x1), Y(y0), "#555", 0.8))
    o.append(T(X((x0 + x1) / 2), Y((y0 + y1) / 2) - 4, t1, 8.5, "#333", b=True, halo=True) + (T(X((x0 + x1) / 2), Y((y0 + y1) / 2) + 9, t2, 7.5, "#555", halo=True) if t2 else ""))
def portee(o, X, Y, x, y0, y1, lab):
    o.append(L(X(x), Y(y0 + 0.30), X(x), Y(y1 - 0.30), "#444", 1, None, ' marker-end="url(#ar)"') + L(X(x), Y(y1 - 0.30), X(x), Y(y0 + 0.30), "#444", 1, None, ' marker-end="url(#ar)"'))
    o.append(T(X(x) - 6, (Y(y0) + Y(y1)) / 2 + 4, lab, 8.5, "#222", "end", b=True, halo=True))

# =====================================================================================
# STR-02 — COFFRAGE PLANCHER HAUT RDC (+4,00)
# =====================================================================================
S = 52; OX, OY = 120, 110
X, Y, RR = frame(S, OX, OY, -1.2)
W = int(OX + 10.25 * S + 420); H = int(OY + 13.2 * S + 110)
o = svg_open(W, H) + [T(OX + 10.25 * S / 2, 36, "COFFRAGE PLANCHER HAUT RDC — niveau fini +4,00 (arase brute +3,94)", 14, b=True)]
o.append(RR(0, -1.2, 10.25, 12, "#fbfbf7", "#222", 2))
o.append(RR(0, 9.6, 4.20, 12, "#fdebd0", "#333", 1) + T(X(2.1), Y(10.95), "DP 15 cm (sol du patio)", 8.5, "#7e5109", b=True, halo=True) + T(X(2.1), Y(10.6), "HA10 e=20 deux sens, 2 nappes", 7.5, "#7e5109", halo=True))
tremie(o, X, Y, RR, 8.70, 3.0, 10.25, 7.74, "TRÉMIE", "escalier RDC / puits")
for (y, lab, lx) in [(-1.2, "NA 30×40", 4.4), (0.0, "NB 30×40 (linteau devantures)", 4.4), (3.0, "NC 30×40", 1.5), (7.74, "ND 30×40", 1.5), (12.0, "NE 30×40", 6.4)]:
    beam_x(o, X, Y, RR, y, 0, 10.25, 0.30, lab, lx=lx)
o.append(T(X(9.47), Y(3.45), "NC retournée (4-5)", 7.5, "#7b241c", b=True, halo=True))
beam_x(o, X, Y, RR, 9.6, 0, 4.20, 0.30, "CV 30×35", "#d35400", lx=2.1)
CSC = "#8e44ad"
for x in XS:
    beam_y(o, X, Y, RR, x, -1.2, 0.0, 0.30, None, CSC)
PSC = "#1e8449"
for x in (0.0, 10.25):
    beam_y(o, X, Y, RR, x, 0.0, 12.0, 0.30, None)
for x, nm in ((3.0, "NS2"), (5.85, "NS3"), (8.70, "NS4")):
    beam_y(o, X, Y, RR, x, 0.0, 12.0, 0.30, f"{nm} 30×40", PSC, ly=5.4 if x != 3.0 else 6.1)
beam_y(o, X, Y, RR, 4.20, 7.74, 12.0, 0.30, "PR 30×40", "#b9770e", ly=8.7)
o.append(T(X(0.15) - 12, Y(9.6), "CH 30×40", 8, "#1b4f72", b=True, rot=-90, halo=True))
for (x, y) in COLS_GF:
    if (x, y) == (8.70, 4.77): o.append(RR(8.70 - 0.125, 4.77 - 0.225, 8.70 + 0.125, 4.77 + 0.225, "white", "#111", 1.4, ' stroke-dasharray="3 2"'))
    else: col_sq(o, RR, x, y)
o.append(T(X(8.70) + 14, Y(4.77) + 4, "4C′", 7.5, "#111", "start", b=True, halo=True))
for (x, y0, y1, lab) in [(1.6, -1.2, 0, "1,20"), (1.6, 0, 3.0, "3,00"), (4.4, 3.0, 7.74, "4,74"), (6.4, 7.74, 12, "4,26")]:
    portee(o, X, Y, x, y0, y1, lab)
for (x, y, t) in [(7.3, -0.6, "16+5"), (7.3, 1.5, "16+5"), (2.3, 5.4, "20+5"), (7.3, 5.4, "20+5"), (8.0, 10.7, "16+5"), (3.2, 8.7, "16+5")]:
    o.append(R(X(x) - 22, Y(y) - 10, X(x) + 22, Y(y) + 6, "white", "#555", 0.8, ' rx="3"') + T(X(x), Y(y) + 2, t, 8.5, "#222", b=True))
axes(o, X, Y, -1.2, [("A", -1.2), ("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)])
lx_ = X(0) + 140; ly_ = OY + 10
leg = [("#c0392b", "poutre sens x (N…)"), ("#8e44ad", "console C 30×40 (porte-à-faux 1,20)"), ("#1e8449", "poutre secondaire sens y NS 30×40"), ("#2874a6", "chaînage mitoyen CH 30×40"), ("#b9770e", "rive du patio PR 30×40"), ("#d35400", "chevêtre CV 30×35"), ("#fdebd0", "dalle pleine 15 cm")]
for i, (c, t) in enumerate(leg):
    o.append(R(lx_, ly_ + i * 22, lx_ + 26, ly_ + i * 22 + 13, c, "#333", 0.8, ' fill-opacity="0.6"') + T(lx_ + 34, ly_ + i * 22 + 11, t, 9, "#333", "start"))
o.append(R(lx_ + 6, ly_ + 158, lx_ + 19, ly_ + 171, "#111", "#111") + T(lx_ + 34, ly_ + 169, "poteau RDC 35×35", 9, "#333", "start"))
o.append(T(lx_ + 34, ly_ + 191, "tous continus aux étages (30×30), sauf 4C′ / 5C′", 9, "#333", "start"))
o.append(T(lx_, ly_ + 218, "Planchers à corps creux", 10, "#222", "start", b=True))
o.append(T(lx_, ly_ + 234, "16+5 : portées ≤ 4,26 m · 20+5 : 4,74 m", 9, "#333", "start"))
o.append(T(lx_, ly_ + 248, f"poutrelles {K.bstr(K.POUT_FER['inf'])} / chapeau {K.bstr(K.POUT_FER['sup'])}, sens y", 9, "#333", "start"))
o.append(T(lx_, ly_ + 270, "Points particuliers", 10, "#222", "start", b=True))
for i, t in enumerate(["NC retournée entre axes 4 et 5 (échappée de la volée RDC)", "consoles C (files 1 à 5) : prolongent NS / CH au-delà de B",
                       "consoles : armatures en STR-04 ; ne pas décoffrer avant 28 j", "réservations Ø160 pour dévoiements EU/EP (voir planche 4)",
                       "porte-à-faux 1,20 m sur rue : étaiement jusqu'au", "coulage du plancher +7,06",
                       "4C′ (pointillé) : poteau de palier arrêté sous PP à +2,00", "5C′ : arrêté sous le chaînage à +4,00 (pas d'attentes)",
                       "ni 4C′ ni 5C′ ne se prolongent aux étages",
                       "NS2 – NS4 : poutres secondaires reliant les poteaux en y", "CV : appuyé sur CH (file 1), NS2 et PR",
                       "aciers inf. NS / CH filants sur appuis"]):
    o.append(T(lx_, ly_ + 286 + i * 15, ("  " if i == 5 else "• ") + t, 8.5, "#333", "start"))
o.append('</svg>')
svg_c1 = "".join(o)

# =====================================================================================
# STR-03 — COFFRAGE PLANCHERS ÉTAGES (+7,06 / +10,12) ET TERRASSE (+13,18)
# =====================================================================================
o = svg_open(W, H) + [T(OX + 10.25 * S / 2, 36, "COFFRAGE PLANCHERS ÉTAGES +7,06 / +10,12 et TERRASSE +13,18", 14, b=True)]
o.append(RR(0, -1.2, 10.25, 12, "#fbfbf7", "#222", 2))
tremie(o, X, Y, RR, 8.70, 3.0, 10.25, 7.74, "TRÉMIE PUITS", "lanterneau en terrasse")
tremie(o, X, Y, RR, 7.60, 7.74, 10.25, 12.0, "TRÉMIE ESCALIER", "paillasse + paliers 18 cm")
tremie(o, X, Y, RR, 0, 9.6, 4.20, 12, "TRÉMIE PATIO")
for (y, lab, lx, w) in [(-1.2, "P1 30×40 · T1 en terrasse", 4.4, 0.30), (0.0, "PB 30×40 · TB", 4.4, 0.30), (3.0, "P2 30×40 · T2", 1.5, 0.30), (7.74, "P3 30×40 · T3", 1.5, 0.30), (12.0, "P4 30×40 · T4", 5.9, 0.30)]:
    beam_x(o, X, Y, RR, y, 0, 10.25, w, lab, lx=lx)
beam_x(o, X, Y, RR, 9.6, 0, 4.20, 0.30, "CV 30×35", "#d35400", lx=2.1)
for x in XS: beam_y(o, X, Y, RR, x, -1.2, 0.0, 0.30, None, CSC)
for x in (0.0, 10.25): beam_y(o, X, Y, RR, x, 0.0, 12.0, 0.30, None)
for (x, y0, y1, lab, ly) in [(3.00, 0.0, 7.74, "S2 30×40", 1.5), (5.85, 0.0, 12.0, "S3 30×40", 1.5), (8.70, 0.0, 7.74, "S4 30×40", 1.5)]:
    beam_y(o, X, Y, RR, x, y0, y1, 0.30, lab, PSC, ly=ly)
beam_y(o, X, Y, RR, 4.20, 7.74, 12.0, 0.30, "PR 30×40", "#b9770e", ly=8.7)
beam_y(o, X, Y, RR, 7.60, 7.74, 12.0, 0.30, "RT 30×40", "#b9770e", ly=11.1)
o.append(T(X(0.15) - 12, Y(5.4), "CH 30×40", 8, "#1b4f72", b=True, rot=-90, halo=True))
for (x, y) in COLS_UP: col_sq(o, RR, x, y, "#444")
for (x, y0, y1, lab) in [(1.6, -1.2, 0, "1,20"), (1.6, 0, 3.0, "3,00"), (4.4, 3.0, 7.74, "4,74"), (6.6, 7.74, 12, "4,26")]:
    portee(o, X, Y, x, y0, y1, lab)
for (x, y, t) in [(7.3, -0.6, "16+5"), (7.3, 1.5, "16+5"), (2.4, 5.4, "20+5"), (7.0, 5.4, "20+5"), (7.05, 11.3, "16+5"), (5.0, 8.7, "16+5")]:
    o.append(R(X(x) - 22, Y(y) - 10, X(x) + 22, Y(y) + 6, "white", "#555", 0.8, ' rx="3"') + T(X(x), Y(y) + 2, t, 8.5, "#222", b=True))
o.append(RR(4.40, 8.05, 7.45, 10.35, "none", "#7d6608", 1.6, ' stroke-dasharray="6 3"') + T(X(5.92), Y(8.30), "terrasse : socle BA réservoirs (sur T3 / T4)", 7.5, "#7d6608", b=True, halo=True))
axes(o, X, Y, -1.2, [("A", -1.2), ("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)])
leg = [("#c0392b", "poutre sens x (P étages / T terrasse)"), ("#8e44ad", "console C 30×40 (porte-à-faux 1,20)"), ("#1e8449", "poutre secondaire S (TS en terrasse) 30×40"), ("#2874a6", "chaînage mitoyen CH 30×40"), ("#b9770e", "rives PR (patio) / RT (trémie) 30×40"), ("#d35400", "chevêtre CV 30×35")]
for i, (c, t) in enumerate(leg):
    o.append(R(lx_, ly_ + i * 22, lx_ + 26, ly_ + i * 22 + 13, c, "#333", 0.8, ' fill-opacity="0.6"') + T(lx_ + 34, ly_ + i * 22 + 11, t, 9, "#333", "start"))
o.append(R(lx_ + 7, ly_ + 138, lx_ + 19, ly_ + 150, "#444", "#111") + T(lx_ + 34, ly_ + 148, "poteau 30×30", 9, "#333", "start"))
o.append(T(lx_, ly_ + 174, "Différences en terrasse (+13,18)", 10, "#222", "start", b=True))
for i, t in enumerate(["poutres T 30×40 ; T3 reçoit le socle des réservoirs", "acrotère BA 1,20 (rue) / 1,00 : 12 cm, HA10 e=20",
                       "édicule : poteaux 30×30 aux 4 angles (4′, 5 / D, E),", "  dalle 16+5 à +15,90 sur chaînages 30×30",
                       "lanterneau : costière BA 15 cm sur le pourtour du puits", "forme de pente 1,5 % + étanchéité (voir APD planche 1)"]):
    o.append(T(lx_, ly_ + 190 + i * 15, ("• " if not t.startswith("  ") else "") + t, 8.5, "#333", "start"))
o.append(T(lx_, ly_ + 290, "Poteaux d'étage (ossature classique)", 10, "#222", "start", b=True))
o.append(T(lx_, ly_ + 308, "continus depuis le RDC (file B en façade, 2D compris)", 8.5, "#333", "start"))
o.append(T(lx_, ly_ + 323, "porte-à-faux 1,20 : consoles C 30×40 à chaque niveau", 8.5, "#333", "start"))
o.append(T(lx_, ly_ + 350, "Poutres secondaires (sens y)", 10, "#222", "start", b=True))
for i, t in enumerate(["S2 / S3 / S4 relient les poteaux dans le sens y (portique y)", "consoles C : prolongement de S / CH au-delà de B",
                       "pas de poutre 4 / D – E (trémie d'escalier) ni 2 / D – E (patio)", "CV (y = 9,60) s'appuie sur CH (file 1) et PR (x = 4,20)",
                       "aciers inférieurs filants sur appuis (inversion sous vent)"]):
    o.append(T(lx_, ly_ + 368 + i * 15, "• " + t, 8.5, "#333", "start"))
o.append('</svg>')
svg_c2 = "".join(o)

# =====================================================================================
# STR-01 — FONDATIONS (coffrage + ferraillage)
# =====================================================================================
S5 = 54; OX5, OY5 = 120, 120
X5, Y5, Q = frame(S5, OX5, OY5, 0)
W5 = int(OX5 + 10.25 * S5 + 130); H5 = int(OY5 + 12.4 * S5 + 100)
b = svg_open(W5, H5) + [T(OX5 + 10.25 * S5 / 2, 36, "PLAN DE FONDATIONS — implantation, semelles, longrines", 14, b=True),
                        T(OX5 + 10.25 * S5 / 2, 56, "fond de fouille −1,50 (hyp.) · béton de propreté 10 cm · arase longrines −0,20", 9.5, "#555")]
b += [Q(-0.35, 0, 0, 12.3, "url(#h)", "none", 0), Q(10.25, 0, 10.6, 12.3, "url(#h)", "none", 0), Q(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
b.append(Q(0, 0, 10.25, 12, "#fbfbf9", "#222", 2.2) + L(X5(-0.35), Y5(0), X5(10.6), Y5(0), "#c0392b", 1.4, "10 4"))
LG, LGR = "#d7bde2", "#a569bd"
for y in (0.15, 3.0, 7.74, 11.85): b.append(Q(0.15, y - 0.15, 10.10, y + 0.15, LG, "#8e44ad", 0.8))
for x in (0.15, 3.0, 5.85, 8.70, 10.10): b.append(Q(x - 0.15, 0.15, x + 0.15, 11.85, LG, "#8e44ad", 0.8))
REDB = [(2.825, 0.15, 3.175, 3.0), (5.675, 0.15, 6.025, 3.0), (2.825, 7.74, 3.175, 11.85), (5.675, 7.74, 6.025, 11.85),
        (0.15, 2.825, 3.0, 3.175), (0.15, 7.565, 3.0, 7.915), (0.15, -0.025, 3.0, 0.325), (-0.025 + 0.15, 0.15, 0.325, 3.0),
        (0.15, 11.675, 3.0, 12.025 - 0.15), (-0.025 + 0.15, 7.74, 0.325, 11.85)]
for r_ in REDB: b.append(Q(*r_, LGR, "#5b2c6f", 1))
def rect_of(x, y, t, B, Lg):
    x0, x1, y0, y1 = x - B / 2, x + B / 2, y - Lg / 2, y + Lg / 2
    if x == 0: x0, x1 = 0, B
    if y == 0: y0, y1 = 0, Lg
    if y == 12: y0, y1 = 12 - Lg, 12
    return x0, y0, x1, y1
COLF = {"I": "#d5dbdb", "Ex": "#f5cba7", "Ey": "#f5cba7", "A": "#f1948a"}
area = 0
for fr in K.FOOTR:
    x0, y0, x1, y1 = rect_of(fr["x"], fr["y"], fr["t"], fr["B"], fr["L"])
    b.append(Q(x0, y0, x1, y1, COLF[fr["t"]], "#333", 1.4, ' fill-opacity="0.92"')); area += fr["B"] * fr["L"]
for j in K.JUMR:
    y0 = 0 if j["y"] == 0 else j["y"] - j["B"] / 2
    b.append(Q(8.15, y0, 10.25, y0 + j["B"], "#a9cce3", "#333", 1.4, ' fill-opacity="0.92"')); area += 2.10 * j["B"]
b.append(Q(7.10, 11.0, 10.25, 12.0, "#a9dfbf", "#333", 1.4, ' fill-opacity="0.92"')); area += 3.15
for (x, y) in COLS_GF: col_sq(b, Q, x, y, ymin=0)
def tag(px, py, n, dims):
    return R(px - 34, py - 13, px + 34, py + 15, "white", "#333", 0.8, ' rx="3"') + T(px, py - 1, n, 9.5, "#111", b=True) + T(px, py + 11, dims, 8, "#333")
OFF = {"S1": (0, -0.55), "S2": (0, -0.55), "S3": (0, -0.75), "S4": (0, -0.75), "E1": (0.62, -0.95), "E2": (0.95, 1.55),
       "E3": (0.0, 1.30), "E4": (0.0, 1.30), "E5": (0.0, -1.35), "E6": (0.0, -1.35), "A1": (0.70, 1.30), "A2": (0.75, -1.30)}
for fr in K.FOOTR:
    dx, dy = OFF[fr["n"]]
    b.append(tag(X5(fr["x"] + dx), Y5(fr["y"] + dy), fr["n"], f"{f(fr['B'])} × {f(fr['L'])}"))
for j in K.JUMR:
    yc = (0 if j["y"] == 0 else j["y"] - j["B"] / 2) + j["B"] / 2
    b.append(tag(X5(7.50), Y5(yc), j["n"], f"2,10 × {f(j['B'])}"))
b.append(tag(X5(8.67), Y5(10.35), "F1", "3,15 × 1,00"))
axes(b, X5, Y5, 0, [("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)])
b.append('</svg>')
svg_f = "".join(b)

def table(head, rows):
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
TYPN = {"I": "isolée centrée", "Ex": "excentrée (mitoyen E/O)", "Ey": "excentrée (rue / mitoyen S)", "A": "d'angle"}
rows = []
for fr in K.FOOTR:
    rows.append([fr["n"], TYPN[fr["t"]], f(fr["N"]), f"{f(fr['B'])} × {f(fr['L'])}", f(fr["h"]), f(fr["sig"], 3), fr["nx"].replace(" e=", " e = "), fr["ny"].replace(" e=", " e = ")])
for j in K.JUMR: rows.append([j["n"], "jumelée files 4-5", f(j["N"]), f"2,10 × {f(j['B'])}", f(j["h"]), f(j["N"] / (2.10 * j["B"]), 3), j["nl"], j["nt"]])
rows.append(["F1", "filante arrière", f(K.F1["N"]), "3,15 × 1,00", "0,40", f(K.F1["N"] / 3.15, 3), "HA12 e = 20 (répartition)", f"HA12 e = 20 ({f(K.F1['At_ml'])} cm²/ml requis)"])
TAB_F = table(["Rep.", "Type", "N ser (MN)", "B (x) × L (y) m", "h (m)", "σ sol (MPa)", "nappe // x", "nappe // y"], rows)
rrows = [[r["n"], "35 × 60", f(r["Mser"] * 1000, 1), f(r["As"]), K.bstr(r["sup"]) + " (sup.)", "3HA14 (inf.)", "cadre HA8 e = 15"] for r in K.RED]
TAB_R = table(["Longrine de redressement (semelle)", "b × h (cm)", "M ser = N·e (kN·m)", "As calc. (cm²)", "Armatures haut", "Armatures bas", "Transversal"], rrows)
TAB_L = table(["Longrine", "b × h (cm)", "Haut", "Bas", "Cadres", "Rôle"],
              [["LC", "30 × 40", "3HA12", "3HA12", "HA8 e = 20", "chaînage, appui des murs du RDC"], ["LR", "35 × 60", "voir tableau", "3HA14", "HA8 e = 15", "redressement des semelles E / A"]])

# =====================================================================================
# STR-04 — FERRAILLAGE POUTRES ET CONSOLES
# =====================================================================================
def section(o, x0, y0, b, h, inf, sup, title, sc=260, ext=""):
    w, hh = b * sc, h * sc
    o.append(R(x0, y0, x0 + w, y0 + hh, "#ecf0f1", "#222", 1.4))
    c = 0.03 * sc + 3
    o.append(R(x0 + c - 3, y0 + c - 3, x0 + w - c + 3, y0 + hh - c + 3, "none", "#555", 1.2, ' rx="3"'))
    def row(n, d, yy):
        r_ = max(d / 20 * 0.01 * sc / 2 * 2, 3)
        xs = [x0 + c + r_ + i * (w - 2 * c - 2 * r_) / max(n - 1, 1) for i in range(n)]
        for xx in xs: o.append(C(xx, yy, r_, "#922b21", "#511", 0.8))
    rb = max(inf[1] / 20 * 0.01 * sc, 3); rt = max(sup[1] / 20 * 0.01 * sc, 3)
    row(inf[0], inf[1], y0 + hh - c - rb); row(sup[0], sup[1], y0 + c + rt)
    o.append(T(x0 + w / 2, y0 - 10, title, 9.5, "#222", b=True))
    o.append(T(x0 + w / 2, y0 + hh + 16, f"{int(round(b*100))} × {int(round(h*100))}", 9, "#1f4e79"))
    o.append(T(x0 + w + 8, y0 + c + rt + 4, f"{K.bstr(sup)}", 8.5, "#922b21", "start", b=True))
    o.append(T(x0 + w + 8, y0 + hh - c - rb + 4, f"{K.bstr(inf)}", 8.5, "#922b21", "start", b=True))
    if ext: o.append(T(x0 + w / 2, y0 + hh + 30, ext, 8, "#555"))
o = svg_open(1340, 700) + [T(670, 30, "FERRAILLAGE — sections types des poutres (sur appui / en travée) et console", 13, b=True)]
BD = {bb["name"]: bb for bb in K.BEAMS}
xs_ = 40
for nm in ("ND", "P2", "P3", "T3"):
    bb = BD[nm]
    section(o, xs_, 90, bb["b"], bb["h"], bb["inf"], bb["sup"], f"{nm} — {bb['lvl']}", ext=f"{bb['trans']} e = {bb['st']}")
    xs_ += bb["b"] * 260 + 120
c_ = K.CONS
section(o, xs_, 90, 0.30, 0.40, (3, 12), c_["sup"], "Console C (encastrement B)", ext=f"cadres HA8 e = {c_['st']}")
xs_ += 0.30 * 260 + 120
bb = BD["S3"]; section(o, xs_, 90, bb["b"], bb["h"], bb["inf"], bb["sup"], "S3 — poutre secondaire", ext=f"{bb['trans']} e = {bb['st']}")
# élévation console (rév. H : console 30 × 40 à chaque niveau, prolongement de la poutre sens y B – C ; poteau B continu)
ex0, ey0, sc = 60, 430, 120
def EX(y): return ex0 + (3.0 - y) * sc          # y : de C (3,00) à A (−1,20)
def EZ(z): return ey0 + (0.0 - z) * sc
o.append(T(ex0, ey0 - 95, "Élévation console C (files 1 à 5, chaque niveau) — de la file C à l'about (file A)", 10.5, "#222", "start", b=True))
o.append(R(EX(3.0), EZ(0), EX(-1.2), EZ(-0.40), "#ecf0f1", "#222", 1.4))
for yc_, nm_ in ((0.0, "poteau B"), (3.0, "poteau C")):
    o.append(R(EX(yc_) - 0.15 * sc, EZ(-0.40), EX(yc_) + 0.15 * sc, EZ(-1.2), "#bdc3c7", "#222", 1) + T(EX(yc_), EZ(-0.9), nm_, 8, "#333"))
    o.append(R(EX(yc_) - 0.15 * sc, EZ(0.55), EX(yc_) + 0.15 * sc, EZ(0), "#bdc3c7", "#222", 1) + T(EX(yc_), EZ(0.25), "30×30", 7.5, "#333"))
o.append(R(EX(-1.2) + 0.02 * sc, EZ(0.55), EX(-1.2) + 0.17 * sc, EZ(0), "#f6ddcc", "#922", 0.8) + T(EX(-1.2) + 0.10 * sc, EZ(0.75), "façade", 7.5, "#333"))
o.append(L(EX(1.50), EZ(-0.05), EX(-1.2) - 0.03 * sc, EZ(-0.05), "#922b21", 3) + L(EX(-1.2) - 0.03 * sc, EZ(-0.05), EX(-1.2) - 0.03 * sc, EZ(-0.33), "#922b21", 3))
o.append(L(EX(3.0) + 0.1 * sc, EZ(-0.08), EX(1.40), EZ(-0.08), "#c0392b", 2) + T(EX(2.2), EZ(-0.08) + 14, "aciers sup. de la travée B – C (tableau)", 7.5, "#c0392b"))
o.append(L(EX(3.0) + 0.1 * sc, EZ(-0.35), EX(-1.2) - 0.03 * sc, EZ(-0.35), "#922b21", 2))
for k in range(0, 22):
    yy = 3.0 - k * 0.20
    if yy < -1.15: break
    o.append(L(EX(yy), EZ(-0.03), EX(yy), EZ(-0.37), "#555", 0.8))
o.append(T(EX(0.15), EZ(0) - 8, f"{K.bstr(c_['sup'])} sup., de l'about jusqu'à 1,50 m au-delà de l'axe B (≥ a + ls)", 8.5, "#922b21", b=True))
o.append(T(EX(1.5), EZ(-0.40) + 16, "3HA12 inf. filants · cadres HA8 e = " + str(c_["st"]) + " (e = 10 sur 0,50 m de part et d'autre de B)", 8.5, "#922b21"))
o.append(L(EX(0.0), EZ(-1.45), EX(-1.2), EZ(-1.45), "#1f4e79", 0.8) + tick(EX(0.0), EZ(-1.45)) + tick(EX(-1.2), EZ(-1.45)) + T(EX(-0.6), EZ(-1.45) + 14, "1,20 (porte-à-faux)", 8.5, "#1f4e79"))
o.append(L(EX(3.0), EZ(-1.45), EX(0.0), EZ(-1.45), "#1f4e79", 0.8) + tick(EX(3.0), EZ(-1.45)) + T(EX(1.5), EZ(-1.45) + 14, "3,00 (travée B – C : NS / S / TS / CH)", 8.5, "#1f4e79"))
o.append(T(EX(-1.2) + 6, EZ(-0.55), "h 0,40 constante", 8, "#333", "start"))
cx0 = 760
o.append(T(cx0, ey0 - 95, "Console C 30×40 — vérification ELU (niveau le plus chargé)", 10.5, "#222", "start", b=True))
_niv = {"NA": "+4,00", "P1": "étages", "T1": "terrasse, acrotère"}[c_["niv"]]
for i, t in enumerate([f"about : réaction de la poutre de façade {c_['niv']} ({_niv}) : P ser ≈ {f(c_['Pser'] * 1000, 0)} kN · Pu ≈ {f(c_['Pu'] * 1000, 0)} kN",
                       f"Mu (encastrement B) = {f(c_['Mu'] * 1000, 0)} kN·m" + (" (modèle 3D, vent compris)" if "Mu_iso" in c_ else f" (modèle 3D avec vent : {f(K.FR['CL']['a_hog'], 0)} kN·m)") + f" · μ = {f(c_['mu'], 3)} < 0,392",
                       f"As calc. = {f(c_['As'])} cm² → {K.bstr(c_['sup'])} ({f(c_['sup'][2])} cm²)",
                       f"Vu ≈ {f(c_['Vu'] * 1000, 0)} kN · τu = {f(c_['tau'])} MPa < 3,33 MPa",
                       "le moment d'encastrement est équilibré par la travée B – C", "et par le poteau B continu (30×30 / 35×35) : aucun ancrage chez le voisin",
                       "rév. H : remplace la console unique 40×80 du +4,00 (Mu ≈ 400 kN·m, 4HA25)"]):
    o.append(T(cx0, ey0 - 70 + i * 18, t, 9, "#333", "start"))
o.append('</svg>')
svg_b = "".join(o)
brows = []
for bb in K.BEAMS:
    rv = RVB[bb["name"]]
    brows.append([bb["name"], bb["lvl"], f"{int(round(bb['b']*100))} × {int(round(bb['h']*100))}", " / ".join(f(l) for l in bb["spans"]), f(bb["qu"], 1),
                  f(rv["Mt"], 1), K.bstr(bb["inf"]) + f" ({f(rv['Mri'], 1)})", f(rv["Ma"], 1), K.bstr(bb["sup"]) + f" ({f(rv['Mrs'], 1)})", f"{bb['trans']} e = {bb['st']}",
                  bb["note"] + (f" · inv. {f(rv['Mi'], 1)}" if rv["fr"] and rv["Mi"] > 0 else "")])
TAB_B = table(["Rep.", "Niveau", "b × h (cm)", "Travées (m)", "qu (kN/m)", "Mt ELU (kN·m)", "Inférieur filant (M résistant)", "Ma ELU (kN·m)", "Supérieur / chapeaux (M résistant)", "Transversal (cm)", "Observation"], brows)

# =====================================================================================
# STR-05 — POTEAUX, PLANCHERS, ESCALIERS
# =====================================================================================
o = svg_open(1520, 440) + [T(760, 30, "FERRAILLAGE — poteaux et poutrelles (sections types)", 13, b=True)]
def col_sec(o, x0, y0, a, b_, nb, d, title, sc=300, note="cadres HA8 e = 15 (e = 10 en recouvrement)"):
    w, hh = a * sc, b_ * sc
    o.append(R(x0, y0, x0 + w, y0 + hh, "#ecf0f1", "#222", 1.4) + R(x0 + 10, y0 + 10, x0 + w - 10, y0 + hh - 10, "none", "#555", 1.2, ' rx="3"'))
    r_ = max((d if not isinstance(d, str) else 16) / 10 * 0.01 * sc / 2 + 1.5, 4)
    pts = [(x0 + 10 + r_, y0 + 10 + r_), (x0 + w - 10 - r_, y0 + 10 + r_), (x0 + 10 + r_, y0 + hh - 10 - r_), (x0 + w - 10 - r_, y0 + hh - 10 - r_)]
    if nb == 6: pts += [(x0 + 10 + r_, y0 + hh / 2), (x0 + w - 10 - r_, y0 + hh / 2)]; o.append(L(x0 + 10, y0 + hh / 2, x0 + w - 10, y0 + hh / 2, "#555", 1))
    if nb == 8:
        pts += [(x0 + 10 + r_, y0 + hh / 2), (x0 + w - 10 - r_, y0 + hh / 2), (x0 + w / 2, y0 + 10 + r_), (x0 + w / 2, y0 + hh - 10 - r_)]
        o.append(P([(x0 + w / 2, y0 + 12), (x0 + w - 12, y0 + hh / 2), (x0 + w / 2, y0 + hh - 12), (x0 + 12, y0 + hh / 2)], "none", "#555", 1))
    for (px, py) in pts: o.append(C(px, py, r_, "#922b21", "#511", 0.8))
    o.append(T(x0 + w / 2, y0 - 10, title, 9.5, "#222", b=True) + T(x0 + w / 2, y0 + hh + 16, f"{int(round(a*100))} × {int(round(b_*100))} · {d if isinstance(d, str) else f'{nb}HA{d}'}", 9, "#922b21", b=True))
    o.append(T(x0 + w / 2, y0 + hh + 30, note, 8, "#555"))
col_sec(o, 50, 80, .35, .35, 4, 14, "Poteau RDC 35×35")
col_sec(o, 270, 80, .30, .30, 4, 14, "Poteau étage 30×30")
# poutrelle
px0, py0, sc = 470, 110, 300
o.append(P([(px0, py0), (px0 + 0.65 * sc, py0), (px0 + 0.65 * sc, py0 + 0.05 * sc), (px0 + 0.385 * sc, py0 + 0.05 * sc), (px0 + 0.385 * sc, py0 + 0.21 * sc),
            (px0 + 0.265 * sc, py0 + 0.21 * sc), (px0 + 0.265 * sc, py0 + 0.05 * sc), (px0, py0 + 0.05 * sc)], "#ecf0f1", "#222", 1.4))
o.append(R(px0 + 0.025 * sc, py0 + 0.05 * sc, px0 + 0.245 * sc, py0 + 0.20 * sc, "#f4f6f7", "#7f8c8d", 0.8) + R(px0 + 0.405 * sc, py0 + 0.05 * sc, px0 + 0.63 * sc, py0 + 0.20 * sc, "#f4f6f7", "#7f8c8d", 0.8))
o.append(L(px0 + 5, py0 + 0.025 * sc, px0 + 0.65 * sc - 5, py0 + 0.025 * sc, "#1f618d", 1.5, "6 2"))
for dx in (0.295, 0.355): o.append(C(px0 + dx * sc, py0 + 0.17 * sc, 4, "#922b21", "#511"))
o.append(C(px0 + 0.325 * sc, py0 + 0.035 * sc, 3.5, "#c0392b", "#511"))
o.append(T(px0 + 0.325 * sc, py0 - 12, "Poutrelle 16+5 (entraxe 65 cm, b0 = 12)", 9.5, "#222", b=True))
o.append(T(px0 + 0.325 * sc, py0 + 0.21 * sc + 16, f"inf. {K.bstr(K.POUT_FER['inf'])} · chapeau {K.bstr(K.POUT_FER['sup'])} · étriers Ø6 e = 15", 8.5, "#922b21", b=True))
o.append(T(px0 + 0.325 * sc, py0 + 0.21 * sc + 30, "dalle de compression : TS Ø5 maille 150 × 150", 8.5, "#1f618d"))
o.append(T(px0 + 0.325 * sc, py0 + 0.21 * sc + 44, "entrevous polystyrène (PSE) 16 (20 pour le 20+5) · plafond plâtre 2 cm sur grillage", 8.5, "#555"))
# poteaux renforcés (sections inchangées) — poteaux_verif.py
_NR = "cadre + losange HA8 e = 15"
# coupes types générées depuis poteaux_ferraillage.json : une coupe par (section, disposition à 8 barres)
_LV = {0: "RDC", 1: "+4,00 → +7,06", 2: "+7,06 → +10,12", 3: "+10,12 → +13,18"}
_G8 = {}
for c_ in K.COL_ALL:
    if c_["choix"].startswith("8") or "+" in c_["choix"]: _G8.setdefault((c_["a"], c_["choix"]), {}).setdefault(c_["lv"], []).append(c_["col"].replace("'", "′"))
for i_, ((a_, ch_), lvs_) in enumerate(sorted(_G8.items(), key=lambda kv: (-kv[0][0], kv[0][1]))):
    x_, y_ = 990 + (i_ % 3) * 190, 105 + (i_ // 3) * 190
    col_sec(o, x_, y_, a_, a_, 8, ch_.replace("+", " + ") if "+" in ch_ else int(ch_[3:]), "", note=_NR)
    for k_, (l, v) in enumerate(sorted(lvs_.items(), reverse=True)):
        o.append(T(x_ + a_ * 150, y_ - 8 - 12 * k_, f"{', '.join(sorted(v))} · {_LV[l]}", 8.5, "#222", b=True))
o.append(T(1225, 56, ("Poteaux renforcés à 8 barres (sections conservées) · " if _G8 else "Aucun poteau à 8 barres (rév. H) · ") + "4HA16 : même disposition que 4HA14", 10, "#922b21", b=True))
o.append(T(50, 330, "Escaliers et poutres palières : voir STR-06 (RDC) et STR-07 (étages)", 10, "#1f4e79", "start", b=True))
o.append('</svg>')
svg_p = "".join(o)
RENF_NM = {"GF 35×35 (D3)": next(c["choix"] for c in K.COL_ALL if c["col"] == "3D" and c["lv"] == 0) + " (renforcé, voir tableau croisé)", "GF 35×35 courant": "4HA14 ou 4HA16 (voir tableau croisé)"}
crow = [[c["nm"], f"{int(round(c['a']*100))} × {int(round(c['b']*100))}", f(c["Nu"]), f(c["lam"], 1), f(c["alpha"], 3), f(max(c["Areq"], 0)), f(c["A"]), RENF_NM.get(c["nm"], f"{c['ch']} ({f(c['Ach'])} cm²)"), "HA8 e = 15 · e = 10 en zone de recouvrement"] for c in K.COLS]
TAB_C = table(["Poteau", "a × b (cm)", "Nu (MN)", "λ", "α", "A calc. (cm²)", "A min (cm²)", "Choix", "Transversal"], crow)
_PF_MAX = max(((r["ft"], r["adm"]) for r in RV.RES["poutrelles"] if r["ft"]), key=lambda t: t[0] / t[1])
_EXc = next((c for c in K.COL_ALL if c["lv"] >= 1 and c["choix"] != "4HA14"), None) or next(c for c in K.COL_ALL if c["lv"] == 1)
_EXC, _EXV, _EXZ = _EXc["col"].replace("'", "′"), _EXc["choix"].replace("+", " + "), {1: "+4,00", 2: "+7,06", 3: "+10,12"}[_EXc["lv"]]
_LF1 = ", ".join(sorted({f"{c['col'].replace(chr(39), '′')} {'RDC' if c['lv'] == 0 else 'étages'}" for c in K.COL_ALL if c.get("lfy", 0.7) > 0.7}))
prow = [[r["nom"], r["travee"], f(r["L"]), "16+5" if r["h"] < 0.23 else "20+5", f(r["Mt"]), f(r["Mri"]), f(r["Ma"]), f(r["Mrs"]),
         "conditions B.6.5,1 OK" if r["fl_cond"] else f"{f(r['ft'] * 1000, 1)} / {f(r['adm'] * 1000, 1)}", "OK" if r["ok"] else "NON"] for r in RV.RES["poutrelles"]]
TAB_P = table(["Ligne de poutrelles", "Travée", "L (m)", "Plancher", "Mt ELU (kN·m)", f"M rés. {K.bstr(K.POUT_FER['inf'])}", "Ma ELU (kN·m)", f"M rés. {K.bstr(K.POUT_FER['sup'])}", "Flèche / adm. (mm)", "Bilan"], prow)
TAB_CR = table(["Poteau", "Tronçon", "Section (cm)", "Ferraillage d'origine", "Ferraillage retenu", "Ratio avec 4HA14", "Ratio retenu", "Transversal"],
               [[c[0], c[1], c[2], "4HA14", f"<b>{c[3]}</b>", f(c[4]), f(c[5]), "cadre HA8 (+ losange HA8 si 8 barres), e = 15 (10 en recouvrement)"] for c in K.COL_RENF])
_cols = sorted({(c["col"], c["x"], c["y"]) for c in K.COL_ALL}, key=lambda t: (t[2], t[1]))
_mx = {(c["col"], c["lv"]): c for c in K.COL_ALL}
def _cell(c):
    if c is None: return "—"
    t = c["choix"].replace("+", " + ") + (" <i>(±0,00 → +2,00, poteau de palier)</i>" if c.get("palier") else "")
    return f"<b style='color:#922b21'>{t}</b>" if c["choix"] != "4HA14" else t
TAB_MX = table(["Poteau (x ; y)", "RDC 35×35 (±0,00 → +4,00)", "30×30 (+4,00 → +7,06)", "30×30 (+7,06 → +10,12)", "30×30 (+10,12 → +13,18)"],
               [[f"{n} ({f(x, 2)} ; {f(y, 2)})"] + [_cell(_mx.get((n, lv))) for lv in range(4)] for n, x, y in _cols])
HYP = (f"<p><b>Charges (DTR B.C 2.2) :</b> planchers à poutrelles et entrevous polystyrène (PSE), 16+5 = {f(K.G_CC16)} et 20+5 = {f(K.G_CC20)} kN/m² (annexe C.3 D, bornes hautes) ; "
       f"cloisons en brique creuse 10 cm (1,20 kN/m² enduites) et 15 cm entre logements et sur patio / puits, mesurées sur plan : {f(K.CLOIS)} kN/m² réparti (poids > 2,5 kN/ml, donc pas le forfait de 1 kN/m², § III.2) ; "
       f"G plancher 16+5 = {f(K.G_ET16)} kN/m² ; 20+5 = {f(K.G_ET20)} ; terrasse 16+5 = {f(K.G_TER16)} ; dalle patio = {f(K.G_DP)} ; "
       f"Q habitation = terrasse accessible = 1,5 kN/m² ; Q escalier = 2,5 kN/m² ; façade brique 15 enduite = {f(K.W_FAC)} kN/ml (ouvertures déduites). ELU : 1,35 G + 1,5 Q. "
       f"Poutres continues et poutrelles : méthode de Caquot minorée (BAEL 91, annexe E.2 : G' = 2/3 G pour les moments sur appuis, l' = 0,8 l en travée intermédiaire), "
       f"la méthode forfaitaire n'étant pas applicable (rapport des portées voisines hors de 0,8 – 1,25, B.6.2,21) ; flèches selon B.6.5,2 (admissible L/500). "
       f"Vérification complète : revue_structure.py / revue_structure.md. σs (FP, fondations) = {f(K.sig_s_FP, 1)} MPa.</p>")
page("str1a", "STR-01 rév. A — Fondations superficielles <span style=\"color:#c00\">— ANNULÉE, NE PAS EXÉCUTER : remplacée par STR-01 rév. B (radier), voir STR-00</span>", svg_f,
     f"<p>{CART}</p><h2>Tableau des semelles (méthode des bielles, ELS, fissuration préjudiciable)</h2>{TAB_F}<h2>Longrines</h2>{TAB_L}<br>{TAB_R}"
     "<ul><li><b>Optimisation par rapport à l'APD :</b> les semelles excentrées sont allongées le long des limites. La dimension perpendiculaire à la limite est réduite, donc l'excentricité aussi, ce qui allège les longrines de redressement.</li>"
     "<li><b>Amorces de poteaux :</b> 35×35, avec le même ferraillage que les poteaux RDC (4HA14). Attentes de 0,60 m (40Φ) au-dessus de l'arase.</li>"
     "<li><b>Ciment :</b> CRS si le rapport de sol signale des sulfates. Protection bitumineuse des faces enterrées.</li></ul>" + SIGN)
page("str2", "STR-02 — Coffrage du plancher haut RDC (+4,00)", svg_c1, f"<p>{CART}</p>{HYP}" + SIGN)
page("str3", "STR-03 — Coffrage des planchers d'étage (+7,06 / +10,12) et de la terrasse (+13,18)", svg_c2, f"<p>{CART}</p>" + SIGN)
page("str4", "STR-04 — Ferraillage des poutres, chaînages et consoles C 30×40", svg_b,
     f"<h2>Tableau des poutres</h2>{TAB_B}<p>Mt / Ma : Caquot minorée pour la gravité, augmentée des moments du modèle 3D (poteaux_verif.py, vent RNV 2013, P-Δ ; poutres_portique.py) : "
     "poutres x, incrément de vent sur appui (1,35 G + 1,0 Q + 1,5 W) ; poutres y (NS, S, TS, CH), moments de portique complets ajoutés à ceux de la bande de plancher (0,65 m). "
     "« inv. » : moment sur appui à fibre inférieure tendue (inversion sous vent, kN·m), repris par les aciers inférieurs filants, ancrés au-delà du nu d'appui.</p>"
     f"{HYP}<ul><li>Recouvrements : 40Φ ; chapeaux sur appuis intermédiaires sur 0,25 l de part et d'autre ; aciers inférieurs filants ancrés dans les poteaux de rive par crochets.</li>"
     "<li>Cadres resserrés à 10 cm sur 0,50 m depuis chaque nu d'appui (disposition constructive).</li></ul>" + SIGN)
page("str5", "STR-05 — Ferraillage des poteaux et des planchers", svg_p,
     f"<h2>Poutrelles (section en T, table comprimée)</h2>{TAB_P}"
     f"<p>Ferraillage unifié de toutes les poutrelles : inférieur {K.bstr(K.POUT_FER['inf'])}, chapeau {K.bstr(K.POUT_FER['sup'])}. Flèche nuisible calculée selon BAEL B.6.5,2 avec ses quatre termes "
     f"Δft = fgv − fji + fpi − fgi (j : plancher seul, avant cloisons et revêtements) : au plus {f(_PF_MAX[0] * 1000, 1)} mm pour {f(_PF_MAX[1] * 1000, 1)} mm admissibles. "
     "Avec 2HA12 la flèche des travées de 4,26 m (8,7 mm) dépasserait L/500 = 8,5 mm ; avec un chapeau 1HA14, Ma = 9,1 kN·m dépasserait le moment résistant (8,8 kN·m) : la section retenue est donc la plus faible admissible.</p>"
     f"<h2>Tableau croisé du ferraillage longitudinal des poteaux (sections inchangées ; en rouge : renforcés)</h2>{TAB_MX}"
     f"<h2>Poteaux renforcés — justification (modèle 3D, vent RNV 2013 zone II, P-Δ, flexion composée déviée, ratio ≤ 0,97)</h2>{TAB_CR}"
     "<p>Les poteaux non cités restent à 4HA14. Les barres sont filantes sur la hauteur du tronçon ; les attentes laissées au-dessus de chaque plancher ont le nombre et le diamètre "
     "du tronçon <b>supérieur</b> (recouvrement 40Φ : 0,56 m en HA14, 0,64 m en HA16, 0,80 m en HA20). "
     f"Exemple : en {_EXC}, attentes {_EXV} au-dessus de {_EXZ}. "
     "Les amorces en fondation reprennent le ferraillage du tronçon RDC.</p>"
     "<p><b>Poteaux de la cage d'escalier du RDC (axe C′, y = 4,77) :</b> ils ne se prolongent pas aux étages, où l'escalier est déplacé entre les files D et E et où l'axe C′ "
     "ne porte que le puits de lumière. <b>4C′</b> (x = 8,70) est un poteau de palier 35×35 qui s'arrête sous la poutre palière PP (+2,00) : barres ancrées dans PP par retour à 90° "
     "(ancrage courbe, BAEL A.6.1,2). <b>5C′</b> (x = 10,25) s'arrête sous le chaînage du mur mitoyen à +4,00, sans attentes. Le modèle 3D et la descente de charges "
     "sont calculés sans ces deux poteaux aux étages, et le chaînage CH 30×40 du mur mitoyen franchit 4,74 m entre 5C et 5D.</p>"
     "<p><b>Longueurs de flambement (BAEL B.8.3,31) :</b> dans le plan x, poutres 30×40 au moins aussi raides que les poteaux : l<sub>f</sub> = 0,7 l<sub>0</sub>. "
     "Dans le plan y, les poteaux sont tenus par les poutres secondaires NS / S / TS 30×40, les chaînages CH 30×40 et les consoles C 30×40 : l<sub>f</sub> = 0,7 l<sub>0</sub>, "
     f"sauf pour les tronçons non tenus en y à leurs deux extrémités ({_LF1}) : l<sub>f</sub> = l<sub>0</sub>. Excentricités e<sub>a</sub> (A.4.3,5) et e<sub>2</sub> (A.4.4) ajoutées aux moments du modèle 3D.</p>"
     f"<p>Escaliers et poutres palières : planches STR-06 (RDC) et STR-07 (étages).</p><p>Dalle pleine du patio (15 cm) : HA10 e = 20 dans les deux sens, en nappe inférieure, et chapeaux HA10 e = 20 sur 0,60 m (As calculé {f(K.DP_As)} cm²/ml). "
     "Acrotère : 12 cm, HA10 e = 20 vertical + HA8 e = 20 horizontal.</p>" + SIGN)
print("ok", round(area, 1))
