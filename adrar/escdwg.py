# Planches STR-06 (escalier du RDC) et STR-07 (escalier d'étage en U) — ferraillage d'exécution.
# Calculs : strcalc.py (charges, ferraillage retenu, poutres palières) et revue_structure.py (vérifications ELU / ELS / flèche).
exec(open("/home/user/habdne/adrar/apd.py").read().split("# ====")[0])
_src = open("/home/user/habdne/adrar/apd.py").read()
exec(_src[_src.index("CSS = "):_src.index('page("apd1"')])
CSS += " .row{flex-wrap:wrap} svg{flex-shrink:0} table{border-collapse:collapse;font-size:11px} td,th{border:1px solid #999;padding:3px 6px;text-align:center} th{background:#eef}"
import json as _json
_PAL = next(c for c in _json.load(open('/home/user/habdne/adrar/poteaux_ferraillage.json')) if c.get('palier'))
import math, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import strcalc as K
    import revue_structure as RV
CART = ("Projet : immeuble mixte R+3 — Adrar · Béton fc28 = 25 MPa (350 kg/m³) · Acier HA FeE400 · Enrobage 2,5 cm (paillasses), 3 cm (poutres) · "
        "Recouvrements et ancrages droits : 40Φ · Q escalier = 2,5 kN/m² (DTR B.C 2.2)")
SIGN = ("<p style='color:#922b21'><b>Document à faire vérifier et signer par l'ingénieur structure agréé et viser par le CTC avant exécution.</b></p>")
RES = {r["nom"].split(" —")[0] + "|" + r["nom"]: r for r in RV.RES["escaliers"]}
def resc(key): return next(r for r in RV.RES["escaliers"] if r["nom"].startswith(key))
RED, RED2, BLU, GRY = "#922b21", "#c0392b", "#1f4e79", "#555"
KG = lambda d: 0.00617 * d * d                     # kg/m

def hstr(d, e): return f"HA{d} e = {int(round(e * 100))}"
def plen(pts): return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
def nbars(W, e): return int((W - 0.05) / e) + 1

class Coupe:
    def __init__(s, o, ox, oy, y0, zmax, S):
        s.o, s.ox, s.oy, s.y0, s.zmax, s.S = o, ox, oy, y0, zmax, S
    def X(s, y): return s.ox + (y - s.y0) * s.S
    def Z(s, z): return s.oy + (s.zmax - z) * s.S
    def poly(s, pts, fill="#ecf0f1", stroke="#222", sw=1.3, extra=""):
        s.o.append(P([(s.X(y), s.Z(z)) for y, z in pts], fill, stroke, sw, extra))
    def rect(s, y0, z0, y1, z1, fill="#d5d8dc", stroke="#222", sw=1.2):
        s.o.append(R(s.X(y0), s.Z(z0), s.X(y1), s.Z(z1), fill, stroke, sw))
    def bar(s, pts, c=RED, w=2.4, d=None):
        s.o.append('<polyline points="' + " ".join(f"{s.X(y):.1f},{s.Z(z):.1f}" for y, z in pts) + f'" fill="none" stroke="{c}" stroke-width="{w}"'
                   + (f' stroke-dasharray="{d}"' if d else "") + ' stroke-linejoin="round"/>')
    def dots(s, pts, step=0.20, c="#7b241c"):
        acc = 0.0
        for i in range(len(pts) - 1):
            (y0, z0), (y1, z1) = pts[i], pts[i + 1]; Ls = math.dist(pts[i], pts[i + 1])
            k = acc
            while k < Ls:
                t = k / Ls; s.o.append(C(s.X(y0 + t * (y1 - y0)), s.Z(z0 + t * (z1 - z0)) - 4, 2.2, c, c, 0.5)); k += step
            acc = k - Ls
    def tag(s, y, z, n, txt, dx=0, dy=-26, c=RED, a="middle"):
        px, py = s.X(y), s.Z(z)
        s.o.append(L(px, py, px + dx, py + dy, c, 0.8))
        s.o.append(C(px + dx, py + dy, 9, "white", c, 1.2) + T(px + dx, py + dy + 3.5, str(n), 9, c, b=True))
        s.o.append(T(px + dx + (12 if a == "start" else -12 if a == "end" else 0), py + dy - (13 if a == "middle" else -3.5), txt, 8.5, c, a, b=True, halo=True))
    def level(s, y, z, txt):
        px, py = s.X(y), s.Z(z)
        s.o.append(P([(px, py), (px - 5, py - 7), (px + 5, py - 7)], BLU, BLU, 0.5) + T(px + 8, py - 2, txt, 8.5, BLU, "start", b=True))
    def dim(s, y0, y1, z, txt):
        s.o.append(L(s.X(y0), s.Z(z), s.X(y1), s.Z(z), BLU, 0.8) + tick(s.X(y0), s.Z(z)) + tick(s.X(y1), s.Z(z)) + T((s.X(y0) + s.X(y1)) / 2, s.Z(z) + 13, txt, 8.5, BLU))

def steps(y_start, z_start, n_risers, h, g, direction=+1):
    """profil supérieur : n contremarches de hauteur h, giron g ; renvoie la liste de points (y, z)"""
    pts = [(y_start, z_start)]
    for k in range(n_risers):
        y = y_start + direction * k * g; z = z_start + (k + 1) * h
        pts += [(y, z)]
        if k < n_risers - 1: pts += [(y + direction * g, z)]
    return pts

def pp_section(o, x0, y0, pp, title, sc=420):
    b, h = pp["b"], pp["h"]; w, hh = b * sc, h * sc; c = 0.03 * sc
    o.append(R(x0, y0, x0 + w, y0 + hh, "#ecf0f1", "#222", 1.4) + R(x0 + c, y0 + c, x0 + w - c, y0 + hh - c, "none", GRY, 1.3, ' rx="4"'))
    for row_y in (y0 + c + 7, y0 + hh - c - 7):
        for i in range(3): o.append(C(x0 + c + 7 + i * (w - 2 * c - 14) / 2, row_y, 5.5, RED, "#511", 0.8))
    o.append(T(x0 + w / 2, y0 - 12, title, 9.5, "#222", b=True))
    o.append(T(x0 + w + 8, y0 + c + 11, "3HA12 (haut)", 8.5, RED, "start", b=True) + T(x0 + w + 8, y0 + hh - c - 3, f"{pp['inf'][0]}HA{pp['inf'][1]} (bas)", 8.5, RED, "start", b=True))
    o.append(T(x0 + w / 2, y0 + hh + 16, f"{int(b*100)} × {int(h*100)} · cadres HA8 e = {pp['st']}", 9, BLU, b=True))
    o.append(T(x0 + w / 2, y0 + hh + 30, "(e = 10 sur 0,50 m aux appuis)", 8, GRY))

def pp_lines(pp):
    return [f"G = {f(pp['G'], 1)} kN/m · Q = {f(pp['Q'], 1)} kN/m · portée {f(pp['L'])} m",
            f"Mu = {f(pp['Mu'] * 1000, 1)} kN·m · Vu = {f(pp['Vu'] * 1000, 1)} kN",
            f"Tu = {f(pp['Tu'] * 1000, 1)} kN·m (torsion, BAEL A.5.4)",
            f"τ (V + T) = {f(pp['tau_c'])} MPa ≤ 3,33 MPa",
            f"As flexion = {f(pp['As'])} cm² + Al torsion = {f(pp['Al_T'])} cm²",
            f"fourni 3HA12 + 3HA12 = {f(2 * 3 * K.HA[12])} cm²"]

def sched_table(rows):
    tot = sum(r[-1] for r in rows)
    body = [[r[0], r[1], r[2], r[3], f(r[4]), f(r[5], 1), f(r[6], 1)] for r in rows]
    h = "".join(f"<th>{x}</th>" for x in ["Rep.", "Désignation", "Φ / espacement", "Nombre", "Longueur unitaire (m)", "Longueur totale (m)", "Poids (kg)"])
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in body)
    return f"<table><tr>{h}</tr>{b}<tr><td colspan='6'><b>Total acier</b></td><td><b>{f(tot, 0)} kg</b></td></tr></table>"

def calc_table(items):
    h = "".join(f"<th>{x}</th>" for x in ["Élément", "e (cm)", "G volée / palier (kN/m²)", "Portée (m)", "Mt ELU (kN·m/ml)", "M rés. travée", "Ma ELU", "M rés. appui",
                                            "τu / τ lim (MPa)", "σbc (MPa)", "Flèche / adm. (mm)", "2h + g (cm)", "Bilan"])
    b = ""
    for r, fi, fs in items:
        fl = "conditions B.6.5,1 OK" if r["ft"] is None else f"{f(r['ft'] * 1000, 1)} / {f(r['adm'] * 1000, 1)}"
        b += ("<tr>" + "".join(f"<td>{x}</td>" for x in [r["nom"], int(round(r["e"] * 100)), f"{f(r['Gv'])} / {f(r['Gp'])}", f(r["L"]), f(r["Mt"], 1), f"{f(r['Mrt'], 1)} ({fi})",
                                                         f(r["Ma"], 1), f"{f(r['Mra'], 1)} ({fs})", f"{f(r['tau'])} / {f(r['tau_lim'])}", f(r["sbc"], 1), fl,
                                                         f(r["blondel"] * 100, 1), "OK" if r["ok"] else "NON"]) + "</tr>")
    return f"<table><tr>{h}</tr>{b}</table>"

# =====================================================================================
# STR-06 — ESCALIER DU RDC (deux volées droites de 12 marches 16,7 × 27, palier de repos à +2,00)
# =====================================================================================
F = K.ESC_FER; G6 = K.ESC_GEO["RDC"]
h, g = 2.00 / 12, 0.27; t = h / g; W = 1.55
e1, e2 = 0.18, 0.15; v1, v2 = e1 * math.hypot(1, t), e2 * math.hypot(1, t)
c3 = 0.035                                          # axe des barres inférieures / supérieures (enrobage 2,5 + Φ/2)
s1 = lambda y: (y - 0.80) * t - v1                  # sous-face volée 1
i1 = lambda y: (y - 0.80) * t                       # ligne des angles rentrants des marches, volée 1
s2 = lambda y: 2.00 + (y - 4.77) * t - v2
i2 = lambda y: 2.00 + (y - 4.77) * t
yk1 = 0.80 + (2.00 - e1 + v1) / t                   # pli inférieur volée 1 / palier
LE = (0.55, 0.85, -0.25, -0.65)                     # longrine d'about 30 × 40
PPy = (4.62, 4.92); PPz = (2.00, 1.65)
ND = (7.59, 7.89, 4.00, 3.60)
yb2 = 4.77 + (ND[3] - 2.00 + v2) / t               # sous-face volée 2 / fond de ND

W6, H6 = 1420, 690
o = svg_open(W6, H6) + [T(W6 / 2, 28, "STR-06 — ESCALIER DU RDC : coupe longitudinale A-A (x ≈ 9,45), vue en plan et poutre palière", 13, b=True)]
cp = Coupe(o, 350, 70, 0.30, 4.55, 92)
# sol, dallage
o.append(R(cp.X(0.30), cp.Z(-0.15), cp.X(8.40), cp.Z(-0.80), "url(#sol)", "none", 0))
cp.rect(0.30, 0.00, LE[0], -0.15, "#bdbdbd", GRY, 0.6)
o.append(T(cp.X(0.32), cp.Z(-0.08) + 3, "dallage", 7, "#333", "start"))
cp.rect(LE[0], LE[2], LE[1], LE[3], "#bdc3c7"); o.append(T(cp.X(0.70), cp.Z(-0.72), "LE 30×40", 8, "#333"))
# volée 1 + palier (dalle portée e = 18)
top1 = [(LE[0], 0.0), (0.80, 0.0)] + steps(0.80, 0.0, 12, h, g) + [(PPy[0], 2.00)]
cp.poly(top1 + [(PPy[0], 2.00 - e1), (yk1, 2.00 - e1), (0.80 + (LE[2] + v1) / t, LE[2]), (LE[0], LE[2])])
cp.rect(PPy[0], PPz[0], PPy[1], PPz[1], "#bdc3c7")
# volée 2
top2 = [(PPy[1], 2.00)] + [(p[0], p[1]) for p in steps(4.77, 2.00, 12, h, g)][1:] + [(ND[1], 4.00), (8.40, 4.00)]
top2 = steps(4.77, 2.00, 12, h, g) + [(8.40, 4.00)]
cp.poly(top2 + [(8.40, 3.75), (ND[1], 3.75), (ND[1], ND[3]), (yb2, ND[3]), (PPy[1], s2(PPy[1])), (PPy[1], 2.00)])
cp.rect(ND[0], ND[2], ND[1], ND[3], "#bdc3c7")
o.append(T(cp.X(4.77), cp.Z(1.53), "PP 30×35", 8, "#333") + T(cp.X(7.74), cp.Z(3.48), "ND 30×40", 8, "#333") + T(cp.X(8.20), cp.Z(3.62), "plancher 20+5", 7.5, "#333"))
# axes / niveaux
for yy, lab in ((0.0, "A (y 0)"), (3.00, "C (y 3,00)"), (4.77, "C′ (y 4,77)"), (7.74, "D (y 7,74)")):
    if yy >= 0.30: o.append(L(cp.X(yy), cp.Z(4.45), cp.X(yy), cp.Z(-0.75), "#999", 0.6, "8 3 2 3") + T(cp.X(yy), cp.Z(4.45) - 4, lab, 8, GRY))
cp.level(0.38, 0.0, "±0,00"); cp.level(3.95, 2.00, "+2,00"); cp.level(8.05, 4.00, "+4,00")
cp.dim(0.80, 3.77, -0.95, "11 × 27 = 2,97"); cp.dim(3.77, 4.77, -0.95, "palier 1,00"); cp.dim(4.77, 7.74, -0.95, "11 × 27 = 2,97")
o.append(T(cp.X(2.1), cp.Z(1.45), "12 × 16,7", 8.5, BLU, rot=-31.7) + T(cp.X(6.1), cp.Z(3.45), "12 × 16,7", 8.5, BLU, rot=-31.7))
# ferraillage
B1 = [(0.70, LE[2] - 0.30), (0.70, s1(0.70) + c3)]
yt1 = 0.80 + (2.00 - 0.03 - c3 + v1) / t
B1 += [(yt1, 1.97), (yt1 + 0.30, 1.97)]                                           # ① inf. volée 1, prolongée jusqu'à la face sup. du palier (pli rentrant)
yx = 0.80 + (2.00 - e1 + c3 + 0.03) / t
B2 = [(4.85, 1.95), (4.85, 2.00 - e1 + c3), (yx, 2.00 - e1 + c3), (yx - 0.30, i1(yx - 0.30) - 0.03)]   # ② inf. palier, ancrée en partie haute de la volée
B3 = [(0.65, LE[2] - 0.20), (0.65, i1(0.65) - 0.03 if i1(0.65) - 0.03 > -0.1 else -0.12), (1.80, i1(1.80) - 0.03)]   # ③ chapeau LE
B3 = [(0.65, LE[2] - 0.20), (0.65, -0.03), (0.85, i1(0.85) - 0.03), (1.80, i1(1.80) - 0.03)]
B4 = [(3.85, 1.97), (4.77, 1.97), (5.60, i2(5.60) - 0.03)]                       # ④ chapeaux sur PP
B5 = [(4.70, 1.72), (4.70, s2(4.70) + c3), (7.82, s2(7.82) + c3), (7.82, 3.95)]  # ⑤ inf. volée 2
B6 = [(8.30, 3.97), (7.74, 3.97), (6.99, i2(6.99) - 0.03)]                       # ⑥ chapeaux sur ND
for b_ in (B1, B2, B5): cp.bar(b_, RED, 2.6)
for b_ in (B3, B4, B6): cp.bar(b_, RED2, 2.0)
cp.dots(B1[1:3], 0.20); cp.dots([(PPy[0], 2.00 - e1 + c3), (yk1, 2.00 - e1 + c3)], 0.20); cp.dots(B5[1:3], 0.20)
fr1, fr2 = F["RDC1"], F["RDC"]
cp.tag(2.2, s1(2.2) + c3, 1, f"{hstr(*fr1['inf'])} (inf. volée 1)", 40, 40, a="start")
cp.tag(4.3, 2.00 - e1 + c3, 2, f"{hstr(*fr1['inf'])} (inf. palier)", 20, 70, a="start")
cp.tag(1.4, i1(1.4) - 0.03, 3, hstr(*fr1["sup"]), -30, -38, RED2, "end")
cp.tag(4.2, 1.97, 4, hstr(*fr2["sup"]) + " (chapeaux PP)", -40, -42, RED2, "end")
cp.tag(6.3, s2(6.3) + c3, 5, f"{hstr(*fr2['inf'])} (inf. volée 2)", 40, 40, a="start")
cp.tag(7.3, i2(7.3) - 0.03, 6, hstr(*fr2["sup"]), -30, -40, RED2, "end")
cp.tag(1.6, s1(1.6) + c3, 7, f"répartition {hstr(*fr1['rep'])}", 0, 72, "#7b241c")
o.append(T(cp.X(0.30), cp.Z(-0.75) + 44, "← Rue (Nord)", 9, "#2471a3", "start") + T(cp.X(8.40), cp.Z(-0.75) + 44, "Sud →", 9, "#2471a3", "end"))
o.append(T(cp.X(4.35), cp.Z(2.75), "pli rentrant : barres ① et ② croisées,", 8, "#6c3483", halo=True) + T(cp.X(4.35), cp.Z(2.75) + 11, "jamais pliées en suivant l'angle", 8, "#6c3483", halo=True))
o.append(L(cp.X(yk1), cp.Z(2.00 - e1), cp.X(4.25), cp.Z(2.62), "#6c3483", 0.8))
# vue en plan
S, ox, oy = 46, 70, 82
PX = lambda x: ox + (10.25 - x) * S; PY = lambda y: oy + (8.20 - y) * S
o.append(T(ox + 0.78 * S, oy - 12, "Vue en plan (Est à gauche)", 10, "#222", b=True))
o.append(R(PX(10.25), PY(0.80), PX(8.70), PY(7.74), "#ecf0f1", "#222", 1.2))
o.append(R(PX(10.25), PY(3.77), PX(8.70), PY(4.77), "#d5f5e3", "#222", 1))
for k in range(1, 12): o.append(L(PX(10.25), PY(0.80 + k * g), PX(8.70), PY(0.80 + k * g), GRY, 0.6) + L(PX(10.25), PY(4.77 + k * g), PX(8.70), PY(4.77 + k * g), GRY, 0.6))
o.append(R(PX(10.25), PY(LE[0]), PX(8.70), PY(LE[1]), "#bdc3c7", "#222", 0.8) + R(PX(10.25), PY(PPy[0]), PX(8.70), PY(PPy[1]), "#bdc3c7", "#222", 0.8)
         + R(PX(10.25), PY(ND[0]), PX(8.70), PY(ND[1]), "#bdc3c7", "#222", 0.8))
for (x, y) in ((8.70, 4.77), (10.25, 4.77), (8.70, 7.74), (10.25, 7.74), (8.70, 0.0), (10.25, 0.0), (8.70, 3.0), (10.25, 3.0)):
    xc = min(max(x, 8.875), 10.075); o.append(R(PX(xc) - 0.175 * S, PY(y) - 0.175 * S, PX(xc) + 0.175 * S, PY(y) + 0.175 * S, "#111", "#111", 0.5))
for (y_, lab) in ((0.70, "LE"), (4.77, "PP"), (7.74, "ND")): o.append(T(PX(8.70) + 6, PY(y_) + 3, lab, 8, "#333", "start", b=True))
o.append(L(PX(9.48), PY(1.0), PX(9.48), PY(3.6), RED, 2.2, None, ' marker-end="url(#ar)"') + L(PX(9.48), PY(4.95), PX(9.48), PY(7.55), RED, 2.2, None, ' marker-end="url(#ar)"'))
o.append(T(PX(8.70) + 6, PY(2.3), "①", 9, RED, "start", b=True) + T(PX(8.70) + 6, PY(2.3) + 12, hstr(*fr1["inf"]), 7.5, RED, "start") + T(PX(8.70) + 6, PY(2.3) + 23, "// pente", 7.5, RED, "start"))
o.append(T(PX(8.70) + 6, PY(6.3), "⑤", 9, RED, "start", b=True) + T(PX(8.70) + 6, PY(6.3) + 12, hstr(*fr2["inf"]), 7.5, RED, "start"))
o.append(T(PX(9.48), PY(4.27) + 3, "palier +2,00", 7.5, "#1e8449", halo=True))
o.append(L(PX(10.25), PY(8.15), PX(8.70), PY(8.15), BLU, 0.8) + tick(PX(10.25), PY(8.15)) + tick(PX(8.70), PY(8.15)) + T(PX(9.475), PY(8.15) - 5, "1,55", 8.5, BLU))
o.append(T(PX(9.48), PY(-0.55), "A ↑ (coupe A-A dans l'axe de la cage)", 7.5, GRY))
# poutre palière
pp_section(o, 1190, 370, K.PP_RDC, "Poutre palière PP (+2,00)")
for i, tx in enumerate(pp_lines(K.PP_RDC)): o.append(T(1130, 570 + i * 14, tx, 8.5, "#333", "start"))
o.append(T(1130, 320, "PP : y = 4,77, entre poteaux 4C′ et 5C′ (x 8,70 → 10,25)", 8.5, "#333", "start", b=True))
o.append('</svg>')
svg6 = "".join(o)
r1 = resc("RDC — volée 1"); r2 = resc("RDC — volée 2")
fi = lambda fr: hstr(*fr["inf"]); fs = lambda fr: hstr(*fr["sup"])
# nomenclature (une cage, largeur 1,55 m)
Wb = W - 0.05
rows6 = [("①", "inf. volée 1 (ancrée dans LE, croisée au pli)", hstr(*fr1["inf"]), nbars(W, fr1["inf"][1]), plen(B1), fr1["inf"][0]),
         ("②", "inf. palier (ancrée dans PP)", hstr(*fr1["inf"]), nbars(W, fr1["inf"][1]), plen(B2), fr1["inf"][0]),
         ("③", "chapeaux sur LE", hstr(*fr1["sup"]), nbars(W, fr1["sup"][1]), plen(B3), fr1["sup"][0]),
         ("④", "chapeaux sur PP (palier + volée 2)", hstr(*fr2["sup"]), nbars(W, fr2["sup"][1]), plen(B4), fr2["sup"][0]),
         ("⑤", "inf. volée 2 (PP → ND)", hstr(*fr2["inf"]), nbars(W, fr2["inf"][1]), plen(B5), fr2["inf"][0]),
         ("⑥", "chapeaux sur ND", hstr(*fr2["sup"]), nbars(W, fr2["sup"][1]), plen(B6), fr2["sup"][0]),
         ("⑦", "répartition (volées + palier)", hstr(*fr1["rep"]), int((plen(B1) + plen(B5) + 1.0) / fr1["rep"][1]) + 3, Wb, fr1["rep"][0]),
         ("PP", "poutre palière : 3HA12 haut + 3HA12 bas", "HA12", 6, K.PP_RDC["L"] + 0.35 + 2 * 0.48, 12),
         ("PP", "poutre palière : cadres", "HA8 e = 15", int(K.PP_RDC["L"] / 0.15) + 4, 2 * (0.24 + 0.29) + 0.20, 8),
         ("LE", "longrine d'about 30×40 : 4HA12 + cadres HA8 e = 20", "HA12", 4, W + 2 * 0.40, 12),
         ("LE", "cadres", "HA8 e = 20", int(W / 0.20) + 1, 2 * (0.24 + 0.34) + 0.20, 8)]
rows6 = [(a, b_, c, n, l_, n * l_, n * l_ * KG(d)) for a, b_, c, n, l_, d in rows6]
LE_R = K.reaction([(2.97, K.GV_RDC1), (1.00, K.G_palier(0.18))], "gauche") + K.reaction([(2.97, K.Q_ESC), (1.00, K.Q_ESC)], "gauche")
page("str6", "STR-06 — Escalier du RDC : ferraillage des volées, du palier et de la poutre palière", svg6,
     f"<p>{CART}</p>"
     f"<h2>Vérifications (BAEL 91 mod. 99 : flexion simple ELU, σbc ELS, effort tranchant sans armatures d'âme τu ≤ 0,07 fc28 / γb, flèche B.6.5)</h2>"
     + calc_table([(r1, fi(fr1), fs(fr1)), (r2, fi(fr2), fs(fr2))]) +
     "<p>Moments : M0 isostatique en projection horizontale avec charges par segments (volée / palier), Mt = 0,85 M0, Ma = 0,5 M0 (semi-encastrement). "
     "La volée 1 et le palier forment une dalle brisée portant de la longrine d'about LE (y = 0,80) à la poutre palière PP (y = 4,77) : portée 3,97 m, épaisseur 18 cm (≈ L/22). "
     "Flèche nuisible calculée selon BAEL B.6.5,2 avec ses quatre termes Δft = fgv − fji + fpi − fgi (j = paillasse et marches brutes, avant revêtements) : "
     f"{f(r1['ft']*1000, 1)} mm ≤ L/500 = {f(r1['adm']*1000, 1)} mm avec HA12 e = 20. La volée 2 (15 cm) porte de PP à la poutre ND du plancher +4,00.</p>"
     f"<h2>Nomenclature des aciers (une cage, largeur 1,55 m)</h2>{sched_table(rows6)}"
     "<ul><li><b>Pli rentrant (volée 1 / palier, sous-face) :</b> les barres inférieures ne suivent jamais l'angle (poussée au vide). ① traverse le pli et remonte jusqu'à la face supérieure du palier, "
     "puis se retourne sur 0,30 m ; ② (palier) traverse le pli et s'ancre en partie haute de la volée.</li>"
     "<li>Ancrage des barres inférieures dans PP, ND et LE : retour de 0,25 m au minimum (crochet). Chapeaux sur 0,25 L de part et d'autre des appuis.</li>"
     f"<li><b>Longrine d'about LE 30 × 40</b> (y = 0,80, sous la première marche), coulée sur béton de propreté, arase −0,25 : réaction ELS ≈ {f(LE_R, 1)} kN/ml, "
     f"soit ≈ {f(LE_R / 0.30, 0)} kPa sous 30 cm (≤ 200 kPa). Elle est liaisonnée aux murs de la cage.</li>"
     "<li>Marches coulées en même temps que la paillasse (béton 350 kg/m³) ; nez de marche protégés. Échappée sous la poutre retournée de l'axe C : ≈ 2,30 m (APD, coupe A-A).</li>"
     "<li>PP est encastrée dans les poteaux 4C′ et 5C′ (35×35) ; les cadres de la poutre sont fermés (torsion) et resserrés à 10 cm sur 0,50 m à chaque appui.</li>"
     "<li>4C′ est un poteau de palier : il s'arrête sous PP (+2,00), barres retournées à 90° dans PP. 5C′ s'arrête sous le chaînage du mur mitoyen (+4,00). "
     "Ni l'un ni l'autre ne se prolonge aux étages, où l'escalier est entre les files D et E (STR-07). "
     "Vérification de 4C′ (encastrement parfait de PP et torsion de PP repris en flexion, l0 = 2,60 m) : 4HA14, ratio " + f"{_PAL['r']:.2f}".replace(".", ",") + ".</li></ul>" + SIGN)

# =====================================================================================
# STR-07 — ESCALIER D'ÉTAGE EN U (2 × 9 marches 17 × 26, paliers d'arrivée et de repos), niveaux +4,00 → +13,18
# =====================================================================================
fe_ = F["ET"]
h, g = 3.06 / 18, 0.26; t = h / g; e = 0.18; v = e * math.hypot(1, t)
iU = lambda y: (y - 8.84) * t; sU = lambda y: iU(y) - v
yk_lo = 8.84 + (-e + v) / t; yk_hi = 8.84 + (1.53 - e + v) / t
P3 = (7.59, 7.89, 0.0, -0.55); PPE = (11.70, 12.00, 1.53, 1.18)
W7, H7 = 1420, 720
o = svg_open(W7, H7) + [T(W7 / 2, 28, "STR-07 — ESCALIER D'ÉTAGE EN U (+4,00 → +13,18) : coupe B-B sur la volée 1, vue en plan et poutre palière", 13, b=True)]
cp = Coupe(o, 360, 80, 7.20, 3.40, 140)
# plancher, poutre P3, palier d'arrivée
cp.rect(7.20, 0.0, P3[0], -0.25, "#e5e8e8", GRY, 0.8); o.append(T(cp.X(7.38), cp.Z(-0.12) + 3, "20+5", 7.5, "#333"))
cp.rect(P3[0], P3[2], P3[1], P3[3], "#bdc3c7")
topU = [(P3[1], 0.0), (8.84, 0.0)] + steps(8.84, 0.0, 9, h, g)[1:] + [(PPE[0], 1.53)]
cp.poly([(P3[1], 0.0)] + [p for p in topU[1:]] + [(PPE[0], 1.53 - e), (yk_hi, 1.53 - e), (yk_lo, -e), (P3[1], -e)])
cp.rect(PPE[0], PPE[2], PPE[1], PPE[3], "#bdc3c7")
o.append(R(cp.X(12.00), cp.Z(3.40), cp.X(12.18), cp.Z(-0.60), "#d7bde2", "#555", 0.6) + T(cp.X(12.09), cp.Z(1.0), "mur mitoyen", 7.5, "#333", rot=-90))
# volée 2 et niveau supérieur (arrière-plan)
top2 = [(PPE[0], 1.53), (10.92, 1.53)]
for k in range(9):
    y = 10.92 - k * g; z = 1.53 + (k + 1) * h
    top2 += [(y, z)] + ([(y - g, z)] if k < 8 else [])
top2 += [(P3[1], 3.06)]
cp.bar(top2, "#7f8c8d", 1.1, "5 3")
cp.rect(7.20, 3.06, P3[0], 2.81, "#f2f3f4", "#aaa", 0.6); cp.rect(P3[0], 3.06, P3[1], 2.51, "#f2f3f4", "#999", 0.8)
o.append(T(cp.X(9.6), cp.Z(2.75), "volée 2 (en arrière-plan) : ferraillage identique", 8, "#7f8c8d", halo=True) + T(cp.X(9.6), cp.Z(2.75) + 11, "par symétrie (① ancrée dans PPE, ② dans P3)", 8, "#7f8c8d", halo=True))
o.append(T(cp.X(7.74), cp.Z(-0.42), "P3 30×40", 8, "#333") + T(cp.X(11.85), cp.Z(1.30), "PPE", 8, "#333", b=True))
for yy, lab in ((7.74, "D (y 7,74)"), (12.0, "E (y 12,00)")):
    o.append(L(cp.X(yy), cp.Z(3.35), cp.X(yy), cp.Z(-0.70), "#999", 0.6, "8 3 2 3") + T(cp.X(yy), cp.Z(3.35) - 4, lab, 8, GRY))
cp.level(7.28, 0.0, "niveau N (+4,00 / +7,06 / +10,12)"); cp.level(11.0, 1.53, "N + 1,53"); cp.level(7.28, 3.06, "N + 3,06")
cp.dim(7.74, 8.84, -0.85, "palier 1,10"); cp.dim(8.84, 10.92, -0.85, "8 × 26 = 2,08"); cp.dim(10.92, 12.00, -0.85, "palier 1,08")
o.append(T(cp.X(9.55), cp.Z(0.95), "9 × 17", 8.5, BLU, rot=-33.2))
# ferraillage
yt = 8.84 + (1.53 - 0.03 - c3 + v) / t
U1 = [(7.70, -0.40), (7.70, -e + c3), (yk_lo + 0.02, -e + c3), (yt, 1.50), (11.90, 1.50), (11.90, 1.28)]       # ① inf. continue (pli saillant), croisée au pli haut
yx = 8.84 + (1.53 - e + c3 + 0.03 + v - v) / t
yx = 8.84 + (1.53 - e + c3 + 0.03) / t
U2 = [(11.92, 1.45), (11.92, 1.53 - e + c3), (yx, 1.53 - e + c3), (yx - 0.35, iU(yx - 0.35) - 0.03)]        # ② inf. palier de repos
U3 = [(7.66, -0.35), (7.66, -0.03), (9.05, -0.03)]                                                          # ③ chapeaux P3
y4 = 8.84 + (1.50 + 0.03) / t
U4 = [(11.95, 1.25), (11.95, 1.50), (y4, 1.50), (10.65, iU(10.65) - 0.03)]                                 # ④ chapeaux PPE
for b_ in (U1, U2): cp.bar(b_, RED, 2.8)
for b_ in (U3, U4): cp.bar(b_, RED2, 2.2)
cp.dots(U1[1:4], 0.20); cp.dots([(PPE[0], 1.53 - e + c3), (yk_hi, 1.53 - e + c3)], 0.20)
cp.tag(9.9, sU(9.9) + c3, 1, f"{hstr(*fe_['inf'])} (inf. continue)", 40, 46, a="start")
cp.tag(11.45, 1.53 - e + c3, 2, f"{hstr(*fe_['inf'])} (inf. palier de repos)", -10, 80, a="end")
cp.tag(8.6, -0.03, 3, f"{hstr(*fe_['sup'])} (chapeaux P3)", 10, -95, RED2, "start")
cp.tag(10.9, iU(10.9) - 0.03, 4, f"{hstr(*fe_['sup'])} (chapeaux PPE)", -40, -50, RED2, "end")
cp.tag(8.3, -e + c3, 5, f"répartition {hstr(*fe_['rep'])}", 0, 62, "#7b241c")
o.append(T(cp.X(11.25), cp.Z(2.20), "pli rentrant : ① et ② croisées", 8, "#6c3483", halo=True) + L(cp.X(yk_hi), cp.Z(1.53 - e), cp.X(11.25), cp.Z(2.13), "#6c3483", 0.8))
o.append(T(cp.X(7.20), cp.Z(-0.70) + 44, "← Nord (rue)", 9, "#2471a3", "start") + T(cp.X(12.0), cp.Z(-0.70) + 44, "Sud (mitoyen) →", 9, "#2471a3", "end"))
# vue en plan
S, ox, oy = 62, 50, 90
PX = lambda x: ox + (10.25 - x) * S; PY = lambda y: oy + (12.30 - y) * S
o.append(T(PX(8.92), oy - 14, "Vue en plan (Est à gauche)", 10, "#222", b=True))
o.append(R(PX(10.25), PY(7.74), PX(7.60), PY(8.84), "#d5f5e3", "#222", 1) + R(PX(10.25), PY(10.92), PX(7.60), PY(12.0), "#d5f5e3", "#222", 1))
o.append(R(PX(10.25), PY(8.84), PX(8.85), PY(10.92), "#ecf0f1", "#222", 1) + R(PX(8.85), PY(8.84), PX(7.60), PY(10.92), "#f4f6f7", "#222", 1))
for k in range(1, 8): o.append(L(PX(10.25), PY(8.84 + k * g), PX(8.85), PY(8.84 + k * g), GRY, 0.6) + L(PX(8.85), PY(8.84 + k * g), PX(7.60), PY(8.84 + k * g), GRY, 0.6))
o.append(R(PX(10.25), PY(P3[0]), PX(7.60), PY(P3[1]), "#bdc3c7", "#222", 0.8) + R(PX(10.25), PY(PPE[0]), PX(7.60), PY(PPE[1]), "#bdc3c7", "#222", 0.8))
for (x, y) in ((10.25, 7.74), (8.70, 7.74), (10.25, 12.0), (8.70, 12.0), (7.60, 12.0)):
    xc = min(max(x, 7.75), 10.10); yc = min(y, 11.85)
    o.append(R(PX(xc) - 0.15 * S, PY(yc) - 0.15 * S, PX(xc) + 0.15 * S, PY(yc) + 0.15 * S, "#111", "#111", 0.5))
o.append(L(PX(9.55), PY(8.0), PX(9.55), PY(11.4), RED, 2.2, None, ' marker-end="url(#ar)"') + L(PX(8.22), PY(11.4), PX(8.22), PY(8.0), RED, 2.2, None, ' marker-end="url(#ar)"'))
o.append(T(PX(9.55) + 10, PY(9.9), "volée 1", 8, "#333", "start", rot=-90) + T(PX(8.22) + 10, PY(9.9), "volée 2", 8, "#333", "start", rot=-90))
o.append(T(PX(8.92), PY(8.29) + 3, "palier d'arrivée (niveau N)", 7.5, "#1e8449", halo=True) + T(PX(8.92), PY(11.46) + 3, "palier de repos (N + 1,53)", 7.5, "#1e8449", halo=True))
o.append(T(PX(7.60) + 6, PY(7.74) + 3, "P3", 8, "#333", "start", b=True) + T(PX(7.60) + 6, PY(11.85) + 3, "PPE", 8, "#333", "start", b=True))
o.append(L(PX(10.25), PY(12.25), PX(8.85), PY(12.25), BLU, 0.8) + tick(PX(10.25), PY(12.25)) + tick(PX(8.85), PY(12.25)) + T(PX(9.55), PY(12.25) - 4, "1,40", 8.5, BLU)
         + L(PX(8.85), PY(12.25), PX(7.60), PY(12.25), BLU, 0.8) + tick(PX(7.60), PY(12.25)) + T(PX(8.22), PY(12.25) - 4, "1,25", 8.5, BLU))
o.append(T(PX(8.92), PY(7.35), "B ↑ (coupe B-B dans la volée 1, x ≈ 9,55)", 7.5, GRY))
o.append(T(PX(8.92), PY(7.35) + 30, "① // pente : " + hstr(*fe_["inf"]), 8.5, RED, b=True))
o.append(T(PX(8.92), PY(7.35) + 44, "poteau (7,60 ; 12,00) porte PPE", 8, "#333"))
pp_section(o, 1170, 370, K.PP_ET, "Poutre palière PPE (mi-niveau)")
o.append(T(1100, 320, "PPE : y = 12,00, sur poteaux x = 7,60 · 8,70 · 10,25", 8.5, "#333", "start", b=True))
for i, tx in enumerate(pp_lines(K.PP_ET)): o.append(T(1100, 570 + i * 14, tx, 8.5, "#333", "start"))
o.append('</svg>')
svg7 = "".join(o)
rU = resc("Étages")
nl = 3                                                              # trois niveaux d'escalier : +4,00 → +7,06 → +10,12 → +13,18
rows7 = []
for (rep, des, fr, pts, Wf) in [("①", "inf. continue (P3 → PPE)", fe_["inf"], U1, None), ("②", "inf. palier de repos (ancrée dans PPE)", fe_["inf"], U2, None),
                                ("③", "chapeaux sur P3", fe_["sup"], U3, None), ("④", "chapeaux sur PPE", fe_["sup"], U4, None)]:
    n = (nbars(1.40, fr[1]) + nbars(1.25, fr[1])) * nl
    rows7.append((rep, des + " — 2 volées × 3 niveaux", hstr(*fr), n, plen(pts), fr[0]))
nrep = int((plen(U1)) / fe_["rep"][1]) + 2
rows7.append(("⑤", "répartition — 2 volées × 3 niveaux", hstr(*fe_["rep"]), nrep * 2 * nl, 1.33, fe_["rep"][0]))
rows7 += [("PPE", "3HA12 haut + 3HA12 bas — 3 niveaux", "HA12", 6 * nl, 2.65 + 2 * 0.48, 12),
          ("PPE", "cadres HA8 e = 15 — 3 niveaux", "HA8 e = 15", (int(2.65 / 0.15) + 6) * nl, 2 * (0.24 + 0.29) + 0.20, 8)]
rows7 = [(a, b_, c, n, l_, n * l_, n * l_ * KG(d)) for a, b_, c, n, l_, d in rows7]
page("str7", "STR-07 — Escalier d'étage en U (trois niveaux identiques) : ferraillage des volées, des paliers et de la poutre palière PPE", svg7,
     f"<p>{CART}</p>"
     "<h2>Vérifications (BAEL 91 mod. 99)</h2>" + calc_table([(rU, hstr(*fe_["inf"]), hstr(*fe_["sup"]))]) +
     "<p>Chaque volée forme, avec ses deux paliers, une dalle brisée de 18 cm portant de la poutre de plancher de l'axe D (P3 30×40 aux étages, ND 30×40 à +4,00, T3 30×40 à +13,18) "
     "à la poutre palière PPE placée à mi-niveau sur l'axe E : portée horizontale 1,10 + 2,08 + 1,08 = 4,26 m. "
     "Flèche nuisible selon BAEL B.6.5,2 (Δft = fgv − fji + fpi − fgi, j = paillasse et marches brutes) : "
     f"{f(rU['ft']*1000, 1)} mm ≤ L/500 = {f(rU['adm']*1000, 1)} mm avec HA12 e = 15 (indice E : le HA14 e = 15 antérieur, issu d'un calcul de flèche omettant le terme fji, était surabondant).</p>"
     f"<h2>Nomenclature des aciers (trois niveaux, volées de 1,40 et 1,25 m)</h2>{sched_table(rows7)}"
     "<ul><li><b>Pli saillant (palier d'arrivée / volée) :</b> ① est continue et suit l'angle. <b>Pli rentrant (volée / palier de repos) :</b> ① traverse le pli et se retourne sur la face supérieure du palier ; "
     "② part de PPE et s'ancre en partie haute de la volée.</li>"
     "<li>Volée 2 : même ferraillage, en miroir (le palier de repos est en bas, le palier d'arrivée du niveau supérieur en haut) : la barre continue part de PPE, la barre croisée de la poutre de l'axe D.</li>"
     "<li>PPE 30 × 35 à mi-niveau (N + 1,53, arase supérieure du palier de repos), encastrée dans les poteaux (7,60 ; 12,00), (8,70 ; 12,00) et (10,25 ; 12,00) ; "
     "le mur mitoyen au-dessus est repris par la poutre de plancher, PPE ne porte que la moitié de sa hauteur (prise en compte : W/2).</li>"
     "<li>Chapeaux sur 0,25 L de part et d'autre des appuis ; ancrage des barres inférieures par retour de 0,25 m dans les poutres.</li></ul>" + SIGN)
print("ok", round(sum(r[-1] for r in rows6)), round(sum(r[-1] for r in rows7)))
