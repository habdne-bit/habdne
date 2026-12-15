# APD — dossier d'avant-projet détaillé (planches 1 à 3), sur la base de l'Esquisse 10.
# Repère : x = 0 côté salon F3 (mitoyen Ouest), y = 0 alignement RDC, y croissant vers le Sud (fond de parcelle).
# Dessins en miroir (Est à gauche) comme les plans de l'Esquisse 10.
OUT = "/home/user/habdne/adrar/"
XS = [0.0, 3.00, 5.85, 8.70, 10.25]
LV = [0.0, 4.00, 7.06, 10.12, 13.18]          # niveaux finis
ACRO_N, ACRO, EDIC, LANT = 14.38, 14.18, 15.90, 14.40

def f(v, n=2): return f"{v:.{n}f}".replace(".", ",")
def svg_open(w, h): return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="DejaVu Sans">',
    '<defs><pattern id="h" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" stroke="#7fb3d5" stroke-width="2"/></pattern>'
    '<pattern id="sol" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="9" stroke="#a98b6b" stroke-width="1"/></pattern>'
    '<pattern id="tr" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="10" stroke="#999" stroke-width="0.8"/></pattern>'
    '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#1f4e79"/></marker></defs>',
    f'<rect width="{w}" height="{h}" fill="white"/>']
def T(px, py, t, fs=9, c="#000", a="middle", b=False, rot=None, halo=False):
    tr = f' transform="rotate({rot} {px:.1f} {py:.1f})"' if rot is not None else ""
    hl = ' stroke="white" stroke-width="3" paint-order="stroke"' if halo else ""
    return f'<text x="{px:.1f}" y="{py:.1f}" font-size="{fs}" fill="{c}" text-anchor="{a}"{" font-weight=\"bold\"" if b else ""}{hl}{tr}>{t}</text>'
def R(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""):   # pixels
    return f'<rect x="{min(x0,x1):.1f}" y="{min(y0,y1):.1f}" width="{abs(x1-x0):.1f}" height="{abs(y1-y0):.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'
def L(x0, y0, x1, y1, c="#222", w=1, d=None, extra=""):
    dd = f' stroke-dasharray="{d}"' if d else ""
    return f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="{w}"{dd}{extra}/>'
def C(x, y, r, fill="white", stroke="#555", sw=1): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def P(pts, fill, stroke="#222", sw=1, extra=""):
    return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'
def tick(px, py): return L(px - 4, py + 4, px + 4, py - 4, "#1f4e79", 1.3)
def lvl_marks(Z, xpx, levels, side="end"):
    s = []
    for z, t in levels:
        s += [L(xpx - 10, Z(z), xpx + 10, Z(z), "#1f4e79", 1), P([(xpx, Z(z)), (xpx - 5, Z(z) - 7), (xpx + 5, Z(z) - 7)], "#1f4e79", "none"),
              T(xpx + (14 if side == "start" else -14), Z(z) + 3.5, t, 9, "#1f4e79", side)]
    return s

# =====================================================================================
# PLANCHE 1 — PLAN DE TOITURE + FAÇADE NORD
# =====================================================================================
S = 40; OX, OY = 110, 95
def X(x): return OX + (10.25 - x) * S
def Y(y): return OY + (12.0 - y) * S
def RR(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(X(x0), Y(y0), X(x1), Y(y1), fill, stroke, sw, extra)
W1 = int(OX + 10.25 * S + 230); H1 = int(OY + 13.2 * S + 150)
r = svg_open(W1, H1) + [T(W1 / 2 - 60, 30, "Plan de toiture (+13,18) — dalle terrasse accessible", 14, b=True)]
r += [RR(-0.35, -1.2, 0, 12.3, "url(#h)", "none", 0), RR(10.25, -1.2, 10.6, 12.3, "url(#h)", "none", 0), RR(-0.35, 12, 10.6, 12.3, "url(#h)", "none", 0)]
r.append(RR(0, -1.2, 10.25, 12, "#cfc6b8", "#222", 1.6))                       # acrotère
r.append(RR(0.20, -1.0, 10.05, 11.80, "#f3efe6", "#555", 0.8))                    # étanchéité + protection
r.append(RR(0, 9.6, 4.20, 12, "white", "#222", 1.4) + RR(0, 9.6, 4.20, 12, "url(#tr)", "none", 0))
r.append(T(X(2.1), Y(10.95), "VIDE PATIO", 10, "#555", b=True, halo=True) + T(X(2.1), Y(10.55), "garde-corps h = 1,10", 8, "#555", halo=True))
r.append(RR(8.70, 3.0, 10.25, 7.74, "#d6eaf8", "#1f618d", 1.4))
for i in range(1, 8): r.append(L(X(8.70), Y(3.0 + i * 0.59), X(10.25), Y(3.0 + i * 0.59 - 0.5), "#7fb3d5", 0.8))
r.append(T(X(9.47), Y(5.6), "Lanterneau", 9, "#1f618d", b=True, rot=-90, halo=True))
r.append(T(X(9.12), Y(5.4), "vitré + ventelles anti-sable · +14,40", 7.5, "#1f618d", rot=-90, halo=True))
r.append(RR(7.60, 7.74, 10.25, 12, "#b9b0a3", "#222", 1.6))
r.append(T(X(8.92), Y(10.2), "Édicule", 10, "#222", b=True) + T(X(8.92), Y(9.75), "sortie escalier", 8, "#222") + T(X(8.92), Y(9.38), "dalle +15,90", 8, "#222"))
r.append(L(X(7.60), Y(7.95), X(7.60), Y(8.75), "#e74c3c", 4) + T(X(7.50), Y(8.30) + 3, "porte", 7.5, "#c0392b", "start"))
r.append(RR(4.40, 8.05, 7.45, 10.35, "#e5e0d6", "#555", 1, ' stroke-dasharray="4 2"'))
for cx in (4.95, 5.95, 6.95):
    for cy in (8.62, 9.78): r.append(C(X(cx), Y(cy), 0.5 * S, "#aed6f1", "#1f618d", 1.1))
r.append(T(X(5.92), Y(10.62), "Réservoirs 6 × 1 000 L (1 / logement)", 8, "#1f618d", halo=True))
r.append(T(X(5.92), Y(7.88), "socle BA sur poutres D et E", 7.5, "#555", halo=True))
for i in range(6):
    x0 = 0.85 + i * 1.45
    r.append(RR(x0, -0.62, x0 + 1.05, 1.30, "#2e4053", "#111", 1) + RR(x0 + 0.05, -0.60, x0 + 1.00, -0.28, "#bfc9ca", "#111", 0.6))
    for k in range(1, 5): r.append(L(X(x0 + 0.05), Y(-0.28 + k * 0.32), X(x0 + 1.0), Y(-0.28 + k * 0.32), "#5d6d7e", 0.5))
r.append(T(X(5.0), Y(1.62), "Chauffe-eau solaires thermosiphon 6 × 200 L — capteurs plein Sud, inclinaison ≈ 28°", 8, "#2e4053", halo=True))
units = [(0.25, 2.0 + k * 0.86) for k in range(8)]
for (x0, y0) in units: r.append(RR(x0, y0, x0 + 0.32, y0 + 0.78, "#fdfefe", "#555", 0.9))
for k in range(4): r.append(RR(1.15 + k * 0.86, 9.05, 1.93 + k * 0.86, 9.37, "#fdfefe", "#555", 0.9))
r.append(T(X(0.95) + 6, Y(5.6), "Groupes extérieurs clim. (12)", 8, "#555", rot=-90, halo=True))
r.append(L(X(1.0), Y(8.92), X(10.0), Y(8.92), "#8e44ad", 1.2, "6 3") + L(X(10.0), Y(8.92), X(10.0), Y(8.15), "#8e44ad", 1.2, "6 3") + C(X(10.0), Y(8.15), 5, "#8e44ad", "white"))
r.append(T(X(9.85), Y(8.50), "GT (clim., télécom)", 7, "#8e44ad", "start", halo=True))
for yy in (3.7, 4.4, 5.1, 5.8, 6.5, 7.2): r.append(L(X(1.5), Y(yy), X(7.30), Y(yy), "#999", 0.8, "2 2"))
r.append(T(X(4.4), Y(5.45), "Étendage (fils sur potelets, abri toile)", 8.5, "#555", halo=True))
for (x, y, n) in [(6.15, 7.60, "EP1"), (8.55, 2.85, "EP2"), (3.15, 2.85, "EP3")]:
    r.append(C(X(x), Y(y), 5, "#1abc9c", "#0e6655", 1.2) + T(X(x) + 8, Y(y) + 3, n, 8, "#0e6655", "start", b=True))
for (a, b) in [((1.8, 2.2), (3.0, 2.8)), ((7.6, 2.2), (8.4, 2.8)), ((5.0, 2.4), (3.4, 2.8)), ((2.0, 7.4), (5.7, 7.55)), ((7.2, 6.5), (6.4, 7.4))]:
    r.append(L(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), "#0e6655", 1, None, ' marker-end="url(#ar)"'))
r.append(T(X(5.1), Y(2.55), "pentes 1,5 % vers EP", 7.5, "#0e6655", halo=True))
r.append(T(X(5.125), Y(12.1), "Mitoyen Sud", 9, "#2471a3"))
r.append(T(X(10.43), Y(6), "Mitoyen Est", 9, "#2471a3", rot=-90) + T(X(-0.17), Y(6), "Mitoyen Ouest", 9, "#2471a3", rot=90))
r += [L(X(0), Y(-1.2) + 28, X(10.25), Y(-1.2) + 28, "#1f4e79", 0.8), tick(X(0), Y(-1.2) + 28), tick(X(10.25), Y(-1.2) + 28),
      T(X(5.125), Y(-1.2) + 24, "10,25", 9.5, "#1f4e79"), T(X(5.125), Y(-1.2) + 62, "RUE (18,00 m) — NORD ↓", 12, "#555", b=True)]
r += [L(X(-0.35) + 26, Y(-1.2), X(-0.35) + 26, Y(12), "#1f4e79", 0.8), tick(X(-0.35) + 26, Y(-1.2)), tick(X(-0.35) + 26, Y(12)),
      T(X(-0.35) + 22, (Y(-1.2) + Y(12)) / 2, "13,20", 9.5, "#1f4e79", rot=-90)]
r.append(T(X(5.125), Y(-1.2) + 82, "acrotère : h = 1,20 côté rue (masque les capteurs), 1,00 ailleurs", 8, "#333") + T(X(5.125), Y(-1.2) + 96, "étanchéité multicouche + isolant (épaisseur à justifier DTR C3-2 / C3-4) + protection lourde claire", 8, "#333"))
r.append('</svg>')
svg_roof = "".join(r)

# ---------- Façade Nord
S2 = 36; FX, FZ = 90, 70
def EX(x): return FX + (10.25 - x) * S2
def EZ(z): return FZ + (16.4 - z) * S2
W2 = int(FX + 10.25 * S2 + 160); H2 = int(FZ + 17.2 * S2 + 90)
e = svg_open(W2, H2) + [T(W2 / 2 - 30, 30, "Façade Nord (sur rue)", 14, b=True)]
OCRE, OCRE2, FIN = "#c98a5e", "#a8643f", "#e2b58f"
e.append(R(EX(7.60), EZ(EDIC), EX(10.25), EZ(ACRO_N), "#d8c3ab", "#555", 0.8))                # édicule en retrait
e.append(R(EX(8.95), EZ(15.55), EX(10.0), EZ(15.1), "#9cc3d5", "#555", 0.6))
e.append(R(EX(0), EZ(ACRO_N), EX(10.25), EZ(4.0), OCRE, "#3b2a20", 1.4))                       # corps des étages
for z in (7.06, 10.12, 13.18): e.append(R(EX(0), EZ(z + 0.06), EX(10.25), EZ(z - 0.10), OCRE2, "none", 0))
e.append(R(EX(0), EZ(ACRO_N), EX(10.25), EZ(ACRO_N - 0.14), OCRE2, "none", 0))
WINS = [(0.80, 2.20), (3.75, 5.15), (6.95, 8.35), (9.20, 9.90)]
for z0 in (4.00, 7.06, 10.12):
    for (a, b) in WINS:
        e.append(R(EX(b + 0.12), EZ(z0 + 2.45), EX(a - 0.12), EZ(z0 + 0.85), FIN, "#6e4b33", 0.8))  # cadre saillant
        e.append(R(EX(b), EZ(z0 + 2.25), EX(a), EZ(z0 + 1.00), "#6f8fa0", "#333", 0.8))
        for k in range(1, int((b - a) / 0.14)): e.append(L(EX(a + k * 0.14), EZ(z0 + 2.25), EX(a + k * 0.14), EZ(z0 + 1.0), "#c9a27e", 1.3))
        for xf in (a - 0.12, b + 0.12): e.append(R(EX(xf + 0.05), EZ(z0 + 2.55), EX(xf - 0.05), EZ(z0 + 0.80), "#7a4e33", "none", 0))
e.append(R(EX(0), EZ(4.0), EX(10.25), EZ(3.55), "#6b4430", "#222", 1))                       # nez de dalle / consoles
e.append(R(EX(0), EZ(3.55), EX(8.70), EZ(2.85), "#3b3b3b", "#222", 1))                        # bandeau enseignes
for i, (a, b) in enumerate([(0.0, 3.0), (3.0, 5.85), (5.85, 8.70)]):
    e.append(T((EX(a) + EX(b)) / 2, EZ(3.12), f"ENSEIGNE LOCAL {i + 1}", 7.5, "#f4d03f", b=True))
    e.append(R(EX(b - 0.18), EZ(2.85), EX(a + 0.18), EZ(0.05), "#8fb3c4", "#333", 1))
    e.append(R(EX(b - 0.18), EZ(2.85), EX(a + 0.18), EZ(2.62), "#7b7d7d", "#333", 0.8))      # caisson rideau
    e.append(L((EX(a) + EX(b)) / 2, EZ(2.62), (EX(a) + EX(b)) / 2, EZ(0.05), "#333", 0.8))
for x in XS: e.append(R(EX(x) - 0.175 * S2 if 0 < x < 10.25 else (EX(x) if x > 5 else EX(x) - 0.35 * S2), EZ(3.55), EX(x) + (0.175 * S2 if 0 < x < 10.25 else (0.35 * S2 if x > 5 else 0)), EZ(0), "#7a4e33", "#222", 0.8))
e.append(R(EX(8.70), EZ(3.55), EX(10.25), EZ(0), OCRE2, "#222", 1))                             # travée escalier
e.append(R(EX(10.05), EZ(2.40), EX(8.95), EZ(0), "#5d4037", "#222", 1) + R(EX(10.05), EZ(2.95), EX(8.95), EZ(2.50), "#9cc3d5", "#333", 0.6))
e.append(T((EX(8.70) + EX(10.25)) / 2, EZ(3.20), "N° — ENTRÉE", 7, "#fff", b=True))
e.append(L(EX(-0.6), EZ(0), EX(10.9), EZ(0), "#222", 2))
e.append(R(EX(-0.6), EZ(0), EX(10.9), EZ(-0.35), "url(#sol)", "none", 0))
e += lvl_marks(EZ, EX(-0.6) + 10, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (ACRO_N, "+14,38"), (EDIC, "+15,90")], "start")
e += [L(EX(0), EZ(-0.35) + 22, EX(10.25), EZ(-0.35) + 22, "#1f4e79", 0.8), tick(EX(0), EZ(-0.35) + 22), tick(EX(10.25), EZ(-0.35) + 22), T(EX(5.125), EZ(-0.35) + 18, "10,25", 9.5, "#1f4e79")]
e.append(T(EX(10.25), EZ(-0.35) + 44, "Est", 9, "#2471a3", "start") + T(EX(0), EZ(-0.35) + 44, "Ouest", 9, "#2471a3", "end"))
e.append(T(EX(5.125), EZ(-0.35) + 64, "enduit ocre rouge (teinte des ksour du Touat) · cadres saillants 0,40 + lames verticales · baies 1,40 × 1,25 (chambres)", 7.5, "#333"))
e.append('</svg>')
svg_fac = "".join(e)

# =====================================================================================
# PLANCHE 2 — COUPES
# =====================================================================================
S3 = 32; AX0, AZ0 = 95, 60
def SX(y): return AX0 + (y + 2.6) * S3
def SZ(z): return AZ0 + (16.4 - z) * S3
W3 = int(AX0 + 15.4 * S3 + 120); H3 = int(AZ0 + 18.6 * S3 + 70)
c = svg_open(W3, H3) + [T(W3 / 2, 30, "Coupe A-A (longitudinale, dans la travée escalier / puits, x ≈ 9,45)", 13, b=True)]
CUT = "#2b2b2b"
c.append(R(SX(-2.6), SZ(0), SX(12.6), SZ(-1.9), "url(#sol)", "none", 0))
c.append(L(SX(-2.6), SZ(0), SX(12.6), SZ(0), "#222", 1.6))
for y in (0, 3.0, 4.77, 7.74, 12.0):
    a, b = (y - 0.8, y + 0.8) if y < 12 else (10.7, 12.0)
    if y == 0: a, b = -0.2, 0.9
    c.append(R(SX(a), SZ(-1.10), SX(b), SZ(-1.55), "#bdbdbd", "#333", 0.8))
    c.append(R(SX(y - 0.15 if y < 12 else 11.7), SZ(-1.10), SX(y + 0.15 if y < 12 else 12.0), SZ(0), "#bdbdbd", "#333", 0.6))
c.append(R(SX(0), SZ(-0.15), SX(12), SZ(-0.55), "#d5d5d5", "#333", 0.6) + T(SX(6.0), SZ(-0.85), "semelles isolées et longrines : voir STR-01 rév. H", 7.5, "#333"))
c.append(R(SX(0), SZ(0), SX(12), SZ(-0.15), "#9e9e9e", "#333", 0.6))
def slab(y0, y1, z, t=0.20): return R(SX(y0), SZ(z), SX(y1), SZ(z - t), CUT, CUT, 0.5)
def beam(y, z, up=False):
    a, b = (y - 0.30, y) if y >= 11.9 else ((y, y + 0.30) if y <= -1.1 else (y - 0.15, y + 0.15))
    return R(SX(a), SZ(z + 0.20) if up else SZ(z), SX(b), SZ(z) if up else SZ(z - 0.40), CUT, CUT, 0.5)
for z in LV[1:]:
    c.append(slab(-1.2, 3.0, z)); c.append(slab(7.74, 8.84, z))
    c += [beam(-1.2, z), beam(12.0, z)]
    c.append(beam(3.0, z, up=(z == 4.00)) if z == 4.00 else beam(3.0, z))
    c.append(beam(7.74, z))
c.append(slab(8.84, 12.0, 4.00))
for z in LV[1:]: c.append(R(SX(-1.2), SZ(z - 0.20), SX(0), SZ(z - 0.40), "#8a8a8a", "#555", 0.5))   # consoles 30 × 40 à chaque niveau, vues au-delà (STR-04)
c.append(T(SX(-0.6), SZ(3.60) + 10, "consoles 30×40", 7, "#c0392b"))
c.append(T(SX(3.05) + 4, SZ(4.30), "poutre retournée", 7, "#c0392b", "start"))
c.append(R(SX(-1.5), SZ(13.18 + 1.20), SX(-1.2), SZ(13.18), CUT, CUT, 0.5))
c.append(R(SX(12.0), SZ(EDIC + 0.25), SX(12.25), SZ(0), CUT, CUT, 0.5))
for z in LV[1:4]:
    c.append(R(SX(-1.5), SZ(z + 3.06 - 0.20), SX(-1.2), SZ(z + 2.25), CUT, CUT, 0.5) + R(SX(-1.5), SZ(z + 1.00), SX(-1.2), SZ(z), CUT, CUT, 0.5))
    c.append(R(SX(-1.45), SZ(z + 2.25), SX(-1.25), SZ(z + 1.00), "#d6eaf8", "#333", 0.6))
    c.append(R(SX(2.90), SZ(z + 3.06 - 0.20), SX(3.10), SZ(z), "#555", "none", 0))
    c.append(R(SX(-0.10), SZ(z + 3.06 - 0.40), SX(0.10), SZ(z), "#555", "none", 0))          # poteau de façade file B, continu (rév. H)
    c.append(R(SX(7.64), SZ(z + 3.06 - 0.20), SX(7.84), SZ(z + 2.20), "#555", "none", 0))
    c.append(R(SX(10.92), SZ(z + 1.53), SX(12.0), SZ(z + 1.35), CUT, CUT, 0.5))
    pts = [(8.84, z)]
    for k in range(9): pts += [(8.84 + k * 0.26, z + (k + 1) * 0.17), (8.84 + (k + 1) * 0.26 if k < 8 else 10.92, z + (k + 1) * 0.17)]
    c.append('<polyline points="' + " ".join(f"{SX(a):.1f},{SZ(b):.1f}" for a, b in pts) + '" fill="none" stroke="#222" stroke-width="1.4"/>')
    c.append(L(SX(8.84), SZ(z - 0.18), SX(10.92), SZ(z + 1.53 - 0.18), "#222", 1.2))
    c.append(L(SX(10.92), SZ(z + 1.53), SX(8.84), SZ(z + 3.06), "#888", 0.9, "4 2"))
    c.append(T(SX(0.9), SZ(z + 1.55), "Chambre F2", 8, "#333") + T(SX(2.70), SZ(z + 0.5), "dress.", 7, "#333"))
    c.append(T(SX(5.37), SZ(z + 1.55), "puits", 8, "#1f618d"))
c.append(R(SX(7.64), SZ(EDIC), SX(7.84), SZ(13.18), "#555", "none", 0))
c.append(R(SX(7.64), SZ(EDIC), SX(12.0), SZ(EDIC - 0.20), CUT, CUT, 0.5) + R(SX(7.64), SZ(15.55), SX(7.84), SZ(15.05), "#d6eaf8", "#333", 0.5))
c.append(T(SX(9.9), SZ(14.3), "Édicule", 8.5, "#333", b=True))
c.append(R(SX(2.90), SZ(13.18 + 0.50), SX(3.10), SZ(13.18), CUT, CUT, 0.5) + R(SX(7.64), SZ(13.18 + 0.50), SX(7.84), SZ(13.18), CUT, CUT, 0.5))
c.append(P([(SX(3.0), SZ(14.10)), (SX(7.74), SZ(14.40)), (SX(7.74), SZ(14.48)), (SX(3.0), SZ(14.18))], "#aed6f1", "#1f618d", 0.8))
for k in range(9): c.append(L(SX(3.2 + k * 0.5), SZ(13.70), SX(3.2 + k * 0.5), SZ(14.08 + k * 0.03), "#1f618d", 0.8))
c.append(T(SX(5.37), SZ(14.75), "lanterneau vitré + ventelles (tirage thermique)", 7.5, "#1f618d"))
for k in range(5): c.append(L(SX(5.37) - 30 + k * 15, SZ(6.5), SX(5.37) - 30 + k * 15, SZ(12.6), "#e67e22", 0.8, "3 4", ' marker-end="url(#ar)"'))
gpts = [(0.80, 0.0)]
for k in range(12): gpts += [(0.80 + k * 0.27, (k + 1) / 6), (min(0.80 + (k + 1) * 0.27, 3.77), (k + 1) / 6)]
gpts += [(4.77, 2.0)]
for k in range(12): gpts += [(4.77 + k * 0.27, 2.0 + (k + 1) / 6), (min(4.77 + (k + 1) * 0.27, 7.74), 2.0 + (k + 1) / 6)]
c.append('<polyline points="' + " ".join(f"{SX(a):.1f},{SZ(b):.1f}" for a, b in gpts) + '" fill="none" stroke="#222" stroke-width="1.4"/>')
c.append(L(SX(0.80), SZ(-0.20), SX(3.77), SZ(1.80), "#222", 1.2) + L(SX(4.77), SZ(1.80), SX(7.74), SZ(3.80), "#222", 1.2))
c.append(R(SX(3.77), SZ(2.0), SX(4.77), SZ(1.80), CUT, CUT, 0.5) + R(SX(4.62), SZ(1.80), SX(4.92), SZ(1.45), CUT, CUT, 0.5))
c.append(L(SX(3.15), SZ(1.50), SX(3.15), SZ(3.80), "#c0392b", 1, None, ' marker-end="url(#ar)"') + T(SX(3.30), SZ(2.6), "échappée ≈ 2,30", 8, "#c0392b", "start", halo=True))
c.append(R(SX(-0.10), SZ(3.80), SX(0.10), SZ(2.40), "#555", "none", 0) + R(SX(-0.05), SZ(2.40), SX(0.05), SZ(0), "#5d4037", "none", 0))
c.append(R(SX(7.64), SZ(3.6), SX(7.84), SZ(2.10), "#555", "none", 0))
c.append(T(SX(2.2), SZ(0.6), "Escalier RDC (2 × 12 marches 16,7 / 27)", 8, "#333", halo=True))
c.append(T(SX(9.9), SZ(1.8), "Local tech.", 8, "#333"))
c.append(T(SX(-1.9), SZ(0.5), "trottoir", 7.5, "#555"))
c += lvl_marks(SZ, SX(12.25) + 22, [(0, "±0,00"), (2.00, "+2,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (14.40, "+14,40"), (EDIC, "+15,90")], "start")
c.append(T(SX(-1.2), SZ(-1.9) + 28, "← Rue (Nord)", 9, "#2471a3") + T(SX(12.0), SZ(-1.9) + 28, "Mitoyen Sud →", 9, "#2471a3"))
c.append('</svg>')
svg_cA = "".join(c)

# ---------- Coupe B-B (transversale, y = 6,00, vue vers le Sud)
BX0 = 85
def BX(x): return BX0 + (10.25 - x) * S3
W4 = int(BX0 + 10.25 * S3 + 140)
b4 = svg_open(W4, H3) + [T(W4 / 2, 30, "Coupe B-B (transversale, y = 6,00 — vue vers le Sud)", 13, b=True)]
b4.append(R(BX(10.6), SZ(0), BX(-0.35), SZ(-1.9), "url(#sol)", "none", 0) + L(BX(10.6), SZ(0), BX(-0.35), SZ(0), "#222", 1.6))
b4.append(R(BX(10.25), SZ(0), BX(0), SZ(-0.15), "#9e9e9e", "#333", 0.6))
for x in XS: b4.append(R(BX(x) - 0.8 * S3 if 0 < x < 10.25 else (BX(x) if x == 0 else BX(x)), SZ(-1.10), BX(x) + 0.8 * S3 if 0 < x < 10.25 else (BX(x) - 1.3 * S3 if x == 0 else BX(x) + 1.3 * S3), SZ(-1.55), "none", "#777", 0.8, ' stroke-dasharray="4 2"'))
b4.append(R(BX(10.25), SZ(ACRO), BX(10.0), SZ(0), CUT, CUT, 0.5) + R(BX(0.25), SZ(ACRO), BX(0), SZ(0), CUT, CUT, 0.5))
for x in (3.00, 5.85, 8.70): b4.append(R(BX(x + 0.10), SZ(3.75), BX(x - 0.10), SZ(0), "#555", "none", 0))
for z in LV[1:]:
    b4.append(R(BX(8.70), SZ(z), BX(0.25), SZ(z - 0.25), CUT, CUT, 0.5))
for z in LV[1:4]:
    for (x, w) in [(4.20, 0.10), (5.30, 0.20)]: b4.append(R(BX(x + w / 2), SZ(z + 2.81), BX(x - w / 2), SZ(z), "#555", "none", 0))
    b4.append(R(BX(8.82), SZ(z + 2.81), BX(8.58), SZ(z + 2.25), CUT, CUT, 0.5) + R(BX(8.82), SZ(z + 1.10), BX(8.58), SZ(z), CUT, CUT, 0.5))
    b4.append(R(BX(8.78), SZ(z + 2.25), BX(8.62), SZ(z + 1.10), "#d6eaf8", "#333", 0.6))
    b4.append(R(BX(6.00), SZ(z + 0.90), BX(5.40), SZ(z), "#d5d8dc", "#555", 0.7) + R(BX(5.75), SZ(z + 2.40), BX(5.40), SZ(z + 1.55), "#d5d8dc", "#555", 0.7))
    b4.append(T(BX(2.1), SZ(z + 1.5), "Salon F3", 8.5, "#333") + T(BX(4.75), SZ(z + 1.5), "Pass.", 7.5, "#333") + T(BX(7.3), SZ(z + 1.5), "Séjour-cuis. F2", 8, "#333"))
    b4.append(T(BX(9.47), SZ(z + 1.5), "puits", 8, "#1f618d"))
b4.append(R(BX(8.70), SZ(14.10), BX(10.0), SZ(14.40), "#aed6f1", "#1f618d", 0.8) + R(BX(8.82), SZ(14.10), BX(8.58), SZ(13.18), CUT, CUT, 0.5))
b4.append(R(BX(10.25), SZ(EDIC), BX(7.60), SZ(13.18), "none", "#777", 0.9, ' stroke-dasharray="5 3"') + T(BX(8.92), SZ(15.2), "édicule (au-delà)", 7.5, "#777"))
for cx in (4.95, 5.95, 6.95):
    b4.append(R(BX(cx + 0.5), SZ(14.88), BX(cx - 0.5), SZ(13.58), "none", "#1f618d", 0.9, ' stroke-dasharray="4 2"'))
b4.append(R(BX(7.45), SZ(13.58), BX(4.40), SZ(13.18), "none", "#777", 0.9, ' stroke-dasharray="4 2"') + T(BX(5.92), SZ(15.1), "réservoirs (au-delà)", 7.5, "#1f618d"))
b4.append(R(BX(0.57), SZ(13.98), BX(0.25), SZ(13.30), "none", "#777", 0.9, ' stroke-dasharray="3 2"'))
b4.append(R(BX(10.0), SZ(3.10), BX(8.80), SZ(2.80), CUT, CUT, 0.5) + T(BX(9.40), SZ(2.2), "esc. RDC", 7.5, "#333"))
for i, (a, bb) in enumerate([(0.25, 2.90), (3.10, 5.75), (5.95, 8.60)]): b4.append(T(BX((a + bb) / 2), SZ(1.6), f"Local {i + 1}", 9, "#333", b=True))
b4 += lvl_marks(SZ, BX(-0.35) + 22, [(0, "±0,00"), (4.00, "+4,00"), (7.06, "+7,06"), (10.12, "+10,12"), (13.18, "+13,18"), (ACRO, "+14,18")], "start")
b4.append(T(BX(10.25), SZ(-1.9) + 28, "Est", 9, "#2471a3", "start") + T(BX(0), SZ(-1.9) + 28, "Ouest", 9, "#2471a3", "end"))
b4.append('</svg>')
svg_cB = "".join(b4)

# =====================================================================================
# PLANCHE 3 — STRUCTURE (plancher type des étages ; particularités du plancher haut RDC)
# =====================================================================================
S5 = 44; QX, QY = 120, 110
def QXp(x): return QX + (10.25 - x) * S5
def QYp(y): return QY + (12.0 - y) * S5
W5 = int(QX + 10.25 * S5 + 400); H5 = int(QY + 13.2 * S5 + 140)
s = svg_open(W5, H5) + [T(W5 / 2 - 120, 30, "Plan de structure — plancher type (+7,06 / +10,12 / +13,18) et plancher haut RDC (+4,00)", 13, b=True)]
def QR(x0, y0, x1, y1, fill, stroke="#222", sw=1, extra=""): return R(QXp(x0), QYp(y0), QXp(x1), QYp(y1), fill, stroke, sw, extra)
s.append(QR(0, -1.2, 10.25, 12, "#fbfaf7", "#999", 0.8))
s.append(QR(8.70, 3.0, 10.25, 7.74, "white", "#555", 1) + QR(8.70, 3.0, 10.25, 7.74, "url(#tr)", "none", 0) + T(QXp(9.47), QYp(5.4), "vide puits", 8.5, "#555", rot=-90, halo=True))
s.append(QR(7.60, 8.84, 10.25, 12, "white", "#555", 1) + QR(7.60, 8.84, 10.25, 12, "url(#tr)", "none", 0) + T(QXp(8.92), QYp(10.4), "trémie escalier", 8.5, "#555", halo=True) + T(QXp(8.92), QYp(10.0), "(paillasses + paliers)", 7.5, "#555", halo=True))
s.append(QR(0, 9.6, 4.20, 12, "white", "#555", 1) + QR(0, 9.6, 4.20, 12, "url(#tr)", "none", 0) + T(QXp(2.1), QYp(10.9), "trémie patio", 8.5, "#555", halo=True) + T(QXp(2.1), QYp(10.5), "(dalle pleine à +4,00 = sol du patio)", 7.5, "#555", halo=True))
BEAMS = [(-1.2, 0, 10.25, "P1 30×40", "#c0392b"), (3.0, 0, 10.25, "P2 30×40", "#c0392b"), (7.74, 0, 5.85, "P3 30×55 (L = 5,85)", "#922b21"),
         (7.74, 5.85, 10.25, "P2 30×40", "#c0392b"), (12.0, 0, 10.25, "P4 30×40", "#c0392b"), (9.6, 0, 4.20, "chevêtre 30×35", "#d35400")]
for (y, a, bb, t, col_) in BEAMS:
    s.append(L(QXp(a), QYp(y), QXp(bb), QYp(y), col_, 6, None, ' stroke-opacity="0.85"'))
CH = [(0, -1.2, 12), (10.25, -1.2, 12), (3.00, -1.2, 3.0), (5.85, 3.0, 12), (8.70, -1.2, 12), (7.60, 7.74, 12), (4.20, 9.6, 12)]
for (x, a, bb) in CH: s.append(L(QXp(x), QYp(a), QXp(x), QYp(bb), "#2874a6", 4, None, ' stroke-opacity="0.8"'))
s.append(L(QXp(5.85), QYp(-1.2), QXp(5.85), QYp(3.0), "#17a589", 7, "8 3"))
for (y, a, bb, t, col_) in BEAMS:
    xm = (a + bb) / 2 if t != "P2 30×40" or a > 0 else 2.0
    s.append(T(QXp(xm), QYp(y) - 7, t, 8, col_, b=True, halo=True))
s.append(T(QXp(5.85) - 8, QYp(1.0), "poutre plate 60×20 noyée", 7.5, "#117a65", rot=-90, halo=True))
s.append(T(QXp(10.25) + 9, QYp(9.0), "Ch 30×30 (chaînages)", 7.5, "#2874a6", rot=-90, halo=True))
s.append(T(QXp(9.47), QYp(3.0) + 14, "P2 retournée à +4,00", 7.5, "#922b21", halo=True))
for (y0, y1, lab) in [(-1.2, 3.0, "16+4"), (3.0, 7.74, "20+5"), (7.74, 9.6, "16+4"), (7.74, 12.0, "16+4")]:
    for xm in ((1.5, 4.4, 7.3) if y0 < 0 else (1.5, 4.4, 6.6) if y0 == 3.0 else (2.0,) if y1 == 9.6 else (6.0,)):
        s.append(L(QXp(xm), QYp(y0 + 0.35), QXp(xm), QYp(y1 - 0.35), "#555", 1, None, ' marker-end="url(#ar)"') + L(QXp(xm), QYp(y1 - 0.35), QXp(xm), QYp(y0 + 0.35), "#555", 1, None, ' marker-end="url(#ar)"'))
        s.append(T(QXp(xm) + 5, (QYp(y0) + QYp(y1)) / 2, f"{lab}", 8, "#333", "start", halo=True))
s.append(T(QXp(4.4) + 5, (QYp(3.0) + QYp(7.74)) / 2 + 12, "L = 4,74 ≥ h·22,5", 7, "#555", "start", halo=True))
COLS = [(x, y) for y in (-1.2, 3.0, 12.0) for x in XS] + [(x, 7.74) for x in XS if x != 3.00] + [(7.60, 12.0)]   # 4C′ / 5C′ : RDC seulement (cage d'escalier du RDC)
for (x, y) in COLS:
    cx = min(max(x, 0.15), 10.10); cy = min(max(y, -1.05), 11.85)
    flat = x in (8.70, 10.25) and 3.0 <= y <= 12
    w, h = (0.25, 0.45) if flat else (0.30, 0.30)
    s.append(QR(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, "#111", "#111", 1))
s.append(QR(3.00 - 0.175, 7.74 - 0.175, 3.00 + 0.175, 7.74 + 0.175, "white", "#111", 1.6) + T(QXp(3.0), QYp(7.74) + 22, "poteau RDC seul", 7.5, "#111", halo=True))
for x_ in (8.70, 10.10):
    s.append(QR(x_ - 0.125, 4.77 - 0.225, x_ + 0.125, 4.77 + 0.225, "white", "#111", 1.6))
s.append(T(QXp(9.47), QYp(4.77) + 26, "4C′ / 5C′ : poteaux du RDC seuls", 7, "#111", halo=True))
for x in XS: s.append(L(QXp(x), QYp(0), QXp(x), QYp(-1.2), "#8e44ad", 5, "5 2", ' stroke-opacity="0.7"'))
s.append(T(QXp(1.5), QYp(-0.55), "consoles C 40×80→40 (à +4,00 seulement)", 7.5, "#8e44ad", halo=True))
s.append(L(QXp(-0.5), QYp(0), QXp(10.75), QYp(0), "#999", 1, "6 4"))
AXX = [("1", 0.0), ("2", 3.00), ("3", 5.85), ("4", 8.70), ("5", 10.25)]
AXY = [("A", -1.2), ("B", 0.0), ("C", 3.0), ("C′", 4.77), ("D", 7.74), ("E", 12.0)]
for n, x in AXX:
    s.append(L(QXp(x), QYp(12.0) - 6, QXp(x), QYp(12.0) - 34, "#777", 0.6, "4 2") + C(QXp(x), QYp(12.0) - 46, 11, "white", "#333") + T(QXp(x), QYp(12.0) - 42, n, 9.5, b=True))
s.append(C(QXp(7.60), QYp(12.0) - 46, 11, "white", "#333") + T(QXp(7.60), QYp(12.0) - 42, "4′", 9, b=True))
for n, y in AXY:
    s.append(L(QXp(0) + 6, QYp(y), QXp(0) + 34, QYp(y), "#777", 0.6, "4 2") + C(QXp(0) + 46, QYp(y), 11, "white", "#333") + T(QXp(0) + 46, QYp(y) + 3.5, n, 9.5, b=True))
cx_ = QXp(0) + 70
for (a, bb) in zip([-1.2, 0, 3.0, 4.77, 7.74], [0, 3.0, 4.77, 7.74, 12.0]):
    s.append(tick(cx_, QYp(a)) + T(cx_ + 14, (QYp(a) + QYp(bb)) / 2 + 3, f(bb - a), 8.5, "#1f4e79", "start"))
s.append(L(cx_, QYp(-1.2), cx_, QYp(12), "#1f4e79", 0.8) + tick(cx_, QYp(12)))
py_ = QYp(-1.2) + 26
s.append(L(QXp(0), py_, QXp(10.25), py_, "#1f4e79", 0.8))
for (a, bb) in zip(XS, XS[1:]): s.append(tick(QXp(a), py_) + T((QXp(a) + QXp(bb)) / 2, py_ - 4, f(bb - a), 9, "#1f4e79"))
s.append(tick(QXp(10.25), py_) + T(QXp(5.125), py_ + 34, "RUE — NORD ↓", 11, "#555", b=True))
lx = QXp(-0.35) + 120; ly = QY + 10
leg = [("#c0392b", 6, None, "poutres porteuses (sens x)"), ("#2874a6", 4, None, "chaînages (sens y)"), ("#17a589", 7, "8 3", "poutre plate noyée"),
       ("#8e44ad", 5, "5 2", "consoles porte-à-faux 1,20"), ("#555", 1, None, "sens de portée des poutrelles")]
for i, (cl, w, d, t) in enumerate(leg):
    s.append(L(lx, ly + i * 20, lx + 30, ly + i * 20, cl, w, d) + T(lx + 38, ly + i * 20 + 3.5, t, 8.5, "#333", "start"))
s.append(R(lx, ly + 100, lx + 11, ly + 111, "#111", "#111") + T(lx + 38, ly + 109, "poteaux 30×30 (étages) · 35×35 (RDC)", 8.5, "#333", "start"))
s.append(R(lx + 2, ly + 120, lx + 9, ly + 133, "#111", "#111") + T(lx + 38, ly + 130, "poteaux aplatis 25×45 (cage / puits)", 8.5, "#333", "start"))
s.append('</svg>')
svg_st = "".join(s)

CSS = "body{font-family:'DejaVu Sans';margin:14px;background:#fff} .row{display:flex;gap:16px;align-items:flex-start} p,li{font-size:11px;color:#333;margin:3px 0} h2{font-size:13px;margin:10px 0 4px}"
def page(name, title, body, notes):
    open(OUT + name + ".html", "w").write(f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
        f'<h2>{title}</h2><div class="row">{body}</div>{notes}</body></html>')
page("apd1", "APD — Planche 1 : toiture et façade Nord (base : Esquisse 10, plan inversé)", svg_roof + svg_fac,
     "<p>Réservoirs et chauffe-eau à poser sur socles reportant les charges sur les poutres ; capteurs orientés Sud (côté fond de parcelle), masqués depuis la rue par l'acrotère de 1,20 m. "
     "Liaisons frigorifiques et télécom par la gaine technique palière. Eaux pluviales : EP1 (gaine S4), EP2 (axe 4), EP3 (axe 2) — toutes descentes dans des murs du RDC, aucune au milieu des locaux.</p>")
page("apd2", "APD — Planche 2 : coupes A-A et B-B", svg_cA + svg_cB,
     "<p>Hauteurs : RDC 4,00 ; étages 3,06 (sol fini à sol fini). Escalier RDC : 2 volées de 12 marches (16,7 × 27 ; 2h + g = 60,3 cm, Blondel). Escaliers d'étage en U : 18 marches de 17 × 26. "
     "La poutre P2 de l'axe C est retournée au-dessus de la volée du RDC (cachée sous la cloison du puits) : échappée portée de ≈ 2,10 à ≈ 2,30 m. "
     "Le puits et le lanterneau fonctionnent en cheminée thermique (flèches) ; l'édicule éclaire la cage par un bandeau vitré haut.</p>")
page("apd3", "APD — Planche 3 : structure (pré-dimensionnement indicatif CBA 93 / BAEL 91 — à confirmer par note de calcul)", svg_st,
     "<ul><li>Planchers à corps creux : 16+4 pour L ≤ 4,26 m ; 20+5 pour la travée centrale L = 4,74 m (h ≥ L / 22,5 = 0,21 m).</li>"
     "<li>P3 30×55 : portée 5,85 m (axe D, étages) — au RDC un poteau intermédiaire (axe 2) ramène la portée à 3,00 / 2,85 m.</li>"
     "<li>Consoles C (40×80 à l'encastrement → 40×40 en about) sous chaque file de poteaux de façade, à +4,00 uniquement ; les poteaux de façade des étages naissent sur leurs abouts.</li>"
     "<li>Fondations : semelles isolées sous poteaux intérieurs, semelles excentrées + longrines 30×40 sur les trois mitoyens. Ordre de grandeur pour le poteau le plus chargé (D3, ≈ 19,6 m² × 4 planchers, N<sub>ser</sub> ≈ 0,65 MN) : ≈ 2,00 × 2,00 m pour σ<sub>sol</sub> = 0,15 MPa (hypothèse) — <b>à redimensionner après étude géotechnique (DTR BC 2.33.1)</b>.</li>"
     "<li>Adrar en zone 0 (RPA 99 / 2003) : pas de calcul sismique exigé, mais chaînages horizontaux et verticaux maintenus dans les deux directions.</li></ul>")
print("ok")
