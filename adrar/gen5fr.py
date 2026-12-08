# Esquisse 4 — version française avec dimensions intérieures approximatives (cotes nettes).
# Hypothèses d'épaisseur de murs (esquisse) :
#   façade 0,30 ; mitoyens (limites séparatives) 0,25 côté parcelle ;
#   murs donnant sur patio / puits 0,25 ; séparation entre logements ou avec la cage 0,20 ;
#   cloisons intérieures d'un même logement 0,10.
S, MX, MY = 46, 80, 70
def X(x): return MX + x * S
def Y(y): return MY + (12.0 - y) * S
W, H = int(MX * 2 + 10.25 * S + 60), int(MY * 2 + 13.2 * S + 60)
def f(v, n=2): return f"{v:.{n}f}".replace(".", ",")

# (clé, unité, x0, y0, x1, y1, couleur, libellé)
# ESQUISSE 5 — « F3 optimal + F2 compact » :
#   F3 : hall d'entrée → salon (patio) + cuisine fermée (patio) immédiatement à l'entrée ;
#        zone nuit (2 chambres façade + SdB + WC + rangement) derrière un passage court.
#   F2 : séjour + cuisine ouverte dès l'entrée, éclairés/ventilés par le puits ; chambre en façade.
ROOMS_UP = [
    ("chA", "F3", 0, -1.2, 3.20, 3.5, "#f5b7b1", "Chambre A"),
    ("chB", "F3", 3.20, -1.2, 6.40, 3.5, "#f5b7b1", "Chambre B"),
    ("ch2", "F2", 6.40, -1.2, 10.25, 3.5, "#abebc6", "Chambre F2"),
    ("sdb3", "F3", 0, 3.5, 2.20, 5.9, "#d6eaf8", "SdB F3"),
    ("dgn3", "F3", 2.20, 3.5, 5.30, 4.6, "#fdf2e9", "Dégagt nuit"),
    ("wc3", "F3", 2.20, 4.6, 3.20, 5.9, "#d6eaf8", "WC"),
    ("rgt3", "F3", 3.20, 4.6, 4.20, 5.9, "#f2f3f4", "Rangt"),
    ("pas3", "F3", 4.20, 4.6, 5.30, 7.74, "#fdf2e9", "Pass."),
    ("sal3", "F3", 0, 5.9, 4.20, 9.6, "#fadbd8", "Salon F3"),
    ("hal3", "F3", 4.20, 7.74, 7.60, 8.84, "#fdf2e9", "Hall d'entrée F3"),
    ("cui3", "F3", 4.20, 8.84, 7.60, 12.0, "#fdedec", "Cuisine F3"),
    ("patio", "VIDE", 0, 9.6, 4.20, 12.0, "#fef9e7", "Patio"),
    ("cui2", "F2", 5.30, 3.5, 7.35, 5.4, "#eafaf1", "Cuisine ouv."),
    ("sdb2", "F2", 7.35, 3.5, 8.85, 5.4, "#d6eaf8", "SdB F2"),
    ("sej2", "F2", 5.30, 5.4, 8.85, 7.74, "#d5f5e3", "Séjour F2"),
    ("puits", "VIDE", 8.85, 3.5, 10.25, 7.74, "#d4e6f1", "Puits"),
    ("cage", "CAGE", 7.60, 7.74, 10.25, 12.0, "#e8f8f5", "Cage d'escalier"),
]
ROOMS_GF = [
    ("loc1", "L1", 0, 0, 4.40, 12, "#fdebd0", "Local commercial 1"),
    ("loc2", "L2", 4.40, 0, 8.85, 12, "#fdebd0", "Local commercial 2"),
    ("esc", "CAGE", 8.85, 0, 10.25, 7.74, "#e8f8f5", "Escalier"),
    ("tech", "TECH", 8.85, 7.74, 10.25, 12, "#eaeded", "Local tech."),
]

def unit_at(rooms, x, y):
    for k, u, x0, y0, x1, y1, *_ in rooms:
        if x0 < x < x1 and y0 < y < y1: return u
    return None

def wall(rooms, u, x, y, boundary, facade=False):
    """Épaisseur retranchée du côté de la pièce pour un bord donné."""
    if facade: return 0.30
    if boundary: return 0.25
    v = unit_at(rooms, x, y)
    if v is None: return None
    if v == "VIDE" or u == "VIDE": return 0.125
    if v != u: return 0.10
    return 0.05

def net(rooms, r):
    k, u, x0, y0, x1, y1, *_ = r
    e = 0.02
    def side(pts, bnd, fac=False):
        vals = [w for w in (wall(rooms, u, px, py, bnd, fac) for px, py in pts) if w is not None]
        return max(vals) if vals else 0.25
    xs = [x0 + (x1 - x0) * t for t in (0.13, 0.47, 0.83)]
    ys = [y0 + (y1 - y0) * t for t in (0.13, 0.47, 0.83)]
    yb = min(y0, 0) if rooms is ROOMS_GF else y0
    w_left = side([(x0 - e, y) for y in ys], x0 <= 0)
    w_right = side([(x1 + e, y) for y in ys], x1 >= 10.25)
    w_front = side([(x, y0 - e) for x in xs], False, fac=(y0 <= -1.2 or (rooms is ROOMS_GF and y0 <= 0)))
    w_back = side([(x, y1 + e) for x in xs], y1 >= 12)
    return (x1 - x0) - w_left - w_right, (y1 - y0) - w_front - w_back

def draw(rooms, title, upper):
    s, table = [], []
    for r in rooms:
        k, u, x0, y0, x1, y1, col, lab = r
        dash = ' stroke-dasharray="5 3"' if u == "VIDE" else ""
        s.append(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="{col}" stroke="#222" stroke-width="1.2"{dash}/>')
        if k in ("cage", "esc"): continue
        nx, ny = net(rooms, r)
        cx, cy = X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2
        fs = 11 if (x1 - x0) > 2.5 and (y1 - y0) > 2.5 else 8.5
        small = (x1 - x0) < 1.6 or (y1 - y0) < 1.3
        s.append(f'<text x="{cx:.1f}" y="{cy-6:.1f}" font-size="{fs}" text-anchor="middle" font-weight="bold">{lab}</text>')
        if not small or k == "puits":
            s.append(f'<text x="{cx:.1f}" y="{cy+7:.1f}" font-size="{fs-1.5}" text-anchor="middle" fill="#1f4e79">{f(nx)} × {f(ny)}</text>')
            s.append(f'<text x="{cx:.1f}" y="{cy+19:.1f}" font-size="{fs-2}" text-anchor="middle">≈ {f(nx*ny,1)} m²</text>')
        else:
            s.append(f'<text x="{cx:.1f}" y="{cy+7:.1f}" font-size="7.5" text-anchor="middle" fill="#1f4e79">{f(nx)}×{f(ny)}</text>')
        table.append((u, lab, x1 - x0, y1 - y0, nx, ny))
    return s, table

def frame(body, title, upper):
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">',
         '<defs><pattern id="h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line x1="0" y1="0" x2="0" y2="8" stroke="#7fb3d5" stroke-width="2"/></pattern>'
         '<marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#c0392b"/></marker></defs>',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="{W/2}" y="28" font-size="15" text-anchor="middle" font-weight="bold">{title}</text>']
    for (x0, x1) in [(-0.45, 0), (10.25, 10.7)]:
        s.append(f'<rect x="{X(x0)}" y="{Y(12)}" width="{(x1-x0)*S}" height="{12*S}" fill="url(#h)"/>')
    s.append(f'<rect x="{X(-0.45)}" y="{Y(12.45)}" width="{11.15*S}" height="{0.45*S}" fill="url(#h)"/>')
    s.append(f'<text x="{X(5.125)}" y="{Y(12.15)}" font-size="10" text-anchor="middle" fill="#2471a3">Mitoyen (Sud)</text>')
    s.append(f'<text x="{X(-0.25)}" y="{Y(6)}" font-size="10" fill="#2471a3" text-anchor="middle" transform="rotate(-90 {X(-0.25)} {Y(6)})">Mitoyen (Ouest)</text>')
    s.append(f'<text x="{X(10.5)}" y="{Y(6)}" font-size="10" fill="#2471a3" text-anchor="middle" transform="rotate(90 {X(10.5)} {Y(6)})">Mitoyen (Est)</text>')
    s += body
    s.append(f'<line x1="{X(-0.6)}" y1="{Y(0)}" x2="{X(10.85)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
    s.append(f'<text x="{X(10.9)}" y="{Y(0)+4}" font-size="9" fill="#777">alignement</text>')
    yb = Y(-1.2) + 30
    s.append(f'<line x1="{X(0)}" y1="{yb}" x2="{X(10.25)}" y2="{yb}" stroke="#1f4e79"/>')
    s.append(f'<text x="{X(5.125)}" y="{yb-4}" font-size="10.5" fill="#1f4e79" text-anchor="middle">10,25 (axes)</text>')
    s.append(f'<text x="{X(5.125)}" y="{yb+30}" font-size="13" text-anchor="middle" font-weight="bold" fill="#555">RUE (18,00 m) — NORD ↓</text>')
    s.append('</svg>')
    return "".join(s)

def stairs(x0, x1, y0, y1, n, up):
    s = [f'<line x1="{X(x0)}" y1="{Y(y0+(y1-y0)*i/n):.1f}" x2="{X(x1)}" y2="{Y(y0+(y1-y0)*i/n):.1f}" stroke="#555" stroke-width="0.7"/>' for i in range(1, n)]
    xm = X((x0 + x1) / 2); ya, yb = (y0, y1) if up > 0 else (y1, y0)
    s.append(f'<line x1="{xm}" y1="{Y(ya+0.15*up):.1f}" x2="{xm}" y2="{Y(yb-0.25*up):.1f}" stroke="#c0392b" stroke-width="1.6" marker-end="url(#ar)"/>')
    return s

def stk(x, y, lab):
    return (f'<circle cx="{X(x)}" cy="{Y(y)}" r="7" fill="#8e44ad" stroke="white" stroke-width="1.5"/>'
            f'<text x="{X(x)}" y="{Y(y)+3.5}" font-size="8" fill="white" text-anchor="middle" font-weight="bold">{lab}</text>')
STK = {"S1": (8.98, 4.45), "S2": (7.45, 10.6), "S3": (0.2, 4.4), "S4": (0.2, 11.8)}

# --- Étage courant
up, tab_up = draw(ROOMS_UP, "", True)
up += stairs(8.85, 10.25, 8.84, 10.92, 8, +1) + stairs(7.60, 8.85, 8.84, 10.92, 8, -1)
for (x0, y0, x1, y1, t) in [(7.60, 7.74, 10.25, 8.84, "Palier"), (7.60, 10.92, 10.25, 12, "Palier interm.")]:
    up.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="#d5f5e3" stroke="#222"/>'
              f'<text x="{X((x0+x1)/2)}" y="{(Y(y0)+Y(y1))/2+3}" font-size="9" text-anchor="middle">{t}</text>')
# baies sur puits / patio
for (x0, y0, x1, y1) in [(8.95, 3.5, 10.15, 3.5), (8.85, 3.7, 8.85, 5.2), (8.85, 5.6, 8.85, 7.55),
                         (0.3, 9.6, 3.9, 9.6), (4.20, 9.85, 4.20, 11.75)]:
    up.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#2e86c1" stroke-width="5"/>')
# portes palières
for (x0, y0, x1, y1) in [(7.60, 7.84, 7.60, 8.74), (7.70, 7.74, 8.75, 7.74)]:
    up.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#e74c3c" stroke-width="4"/>')
# portes intérieures
for (x0, y0, x1, y1) in [(4.20, 7.90, 4.20, 8.70), (5.10, 8.84, 5.90, 8.84), (2.30, 3.5, 3.05, 3.5), (3.60, 3.5, 4.35, 3.5),
                         (2.20, 3.70, 2.20, 4.40), (2.35, 4.6, 3.05, 4.6), (3.30, 4.6, 4.10, 4.6),
                         (6.50, 3.5, 7.25, 3.5), (7.60, 5.4, 8.30, 5.4)]:
    up.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#d35400" stroke-width="3.5"/>')
# limite ouverte cuisine / séjour F2
up.append(f'<line x1="{X(5.32)}" y1="{Y(5.4)}" x2="{X(7.33)}" y2="{Y(5.4)}" stroke="#eafaf1" stroke-width="3"/>'
          f'<line x1="{X(5.32)}" y1="{Y(5.4)}" x2="{X(7.33)}" y2="{Y(5.4)}" stroke="#555" stroke-width="1" stroke-dasharray="4 3"/>')
up.append(f'<text x="{X(7.66)}" y="{Y(8.62)}" font-size="8.5" fill="#e74c3c">← Porte F3</text>')
up.append(f'<text x="{X(8.22)}" y="{Y(7.55)}" font-size="9" fill="#e74c3c" text-anchor="middle">Porte F2</text>')
up.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
up.append(f'<text x="{X(0.1)}" y="{Y(-0.6)}" font-size="8" fill="#777">encorbellement 1,20</text>')
up += [stk(x, y, k) for k, (x, y) in STK.items()]

# --- RDC
gf, tab_gf = draw(ROOMS_GF, "", False)
gf += stairs(8.85, 10.25, 0.80, 3.77, 12, +1) + stairs(8.85, 10.25, 4.77, 7.74, 12, +1)
gf.append(f'<text x="{X(9.55)}" y="{Y(0.4)}" font-size="8" text-anchor="middle">Entrée</text>')
gf.append(f'<text x="{X(9.55)}" y="{Y(4.27)+3}" font-size="7.5" text-anchor="middle">+2,00</text>')
gf.append(f'<text x="{X(9.55)}" y="{Y(7.95)}" font-size="8" fill="#c0392b" text-anchor="middle">+4,00</text>')
for (x0, y0, x1, y1, t) in [(0, 10.3, 1.4, 12, "WC"), (7.30, 10.0, 8.85, 12, "WC/réserve")]:
    gf.append(f'<rect x="{X(x0)}" y="{Y(y1)}" width="{(x1-x0)*S}" height="{(y1-y0)*S}" fill="#d6eaf8" stroke="#222"/>'
              f'<text x="{X((x0+x1)/2)}" y="{(Y(y0)+Y(y1))/2+3}" font-size="8" text-anchor="middle">{t}</text>')
def pl(pts, w=3, d="9 4", c="#8e44ad"):
    return f'<polyline points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d}"/>'
gf += [pl([(0.2, 11.8), (0.2, 11.4), (9.55, 11.4), (9.55, -1.0)]), pl([(7.45, 10.6), (7.45, 11.4)]),
       pl([(0.2, 4.4), (0.2, 11.4)], 2, "2 4", "#a569bd"), pl([(8.98, 4.45), (9.55, 4.45)], 2, "3 3", "#a569bd")]
gf.append(f'<text x="{X(0.45)}" y="{Y(8.0)}" font-size="7.5" fill="#8e44ad" transform="rotate(-90 {X(0.45)} {Y(8.0)})" text-anchor="middle">S3 dévoyée en faux-plafond (mitoyen)</text>')
gf.append(f'<rect x="{X(9.25)}" y="{Y(0.6)}" width="{0.6*S}" height="{0.6*S}" fill="none" stroke="#8e44ad" stroke-width="2"/>')
gf.append(f'<text x="{X(9.55)}" y="{Y(-1.05)+12}" font-size="8.5" fill="#8e44ad" text-anchor="middle">→ réseau public</text>')
gf += [stk(x, y, k) for k, (x, y) in STK.items()]

svg_up = frame(up, "ESQUISSE 5 — Étage courant (1er, 2e, étage terrasse) — h = 3,06 m", True)
svg_gf = frame(gf, "Rez-de-chaussée — h = 4,00 m — réseau EU/EV", False)

def rows(tab):
    out, tot = "", {}
    for u, lab, gx, gy, nx, ny in tab:
        out += f"<tr><td>{u if u not in ('VIDE','CAGE','TECH') else '—'}</td><td>{lab}</td><td>{f(gx)} × {f(gy)}</td><td>{f(gx*gy,1)}</td><td><b>{f(nx)} × {f(ny)}</b></td><td><b>{f(nx*ny,1)}</b></td></tr>"
        if u in ("F2", "F3"): tot[u] = tot.get(u, [0, 0]); tot[u][0] += gx * gy; tot[u][1] += nx * ny
    for u, (g, n) in tot.items():
        out += f"<tr style='background:#eee'><th></th><th>Total {u}</th><th></th><th>{f(g,1)}</th><th></th><th>{f(n,1)} (surface habitable approx.)</th></tr>"
    return out

NET = {lab: nx * ny for u, lab, gx, gy, nx, ny in tab_up}
UNIT = {lab: u for u, lab, *_ in tab_up}
def tot(u): return sum(v for k, v in NET.items() if UNIT[k] == u)
circ3 = NET["Dégagt nuit"] + NET["Pass."] + NET["Hall d'entrée F3"]
CMP_ROWS = [
    ("Surface habitable F3 (net)", "56,3 m²", f"{f(tot('F3'),1)} m²"),
    ("Surface habitable F2 (net)", "34,7 m²", f"{f(tot('F2'),1)} m²"),
    ("Cuisine F3", "5,6 m² (1,97 × 2,86)", f"{f(NET['Cuisine F3'],1)} m², fermée, baie sur patio"),
    ("Salon F3 / distance à la porte", "15,7 m² en façade, ≈ 9 m de la porte", f"{f(NET['Salon F3'],1)} m² sur patio, porte dans le hall d'entrée"),
    ("Séjour + cuisine F2", "13,8 + 3,0 m² (séparés par un dégagement)", f"{f(NET['Séjour F2']+NET['Cuisine ouv.'],1)} m², dès l'entrée, sur puits"),
    ("Circulations F3 (net / % SH)", "11,3 m² / 20 %", f"{f(circ3,1)} m² / {circ3/tot('F3')*100:.0f} %"),
    ("Circulations F2", "4,2 m² / 12 %", "0 m² / 0 %"),
    ("Largeur nette du patio", "1,62 m", f"{f(2.40-0.375)} m"),
    ("WC séparé F3", "non", "oui (+ rangement)"),
]
CMP = "<b>Comparaison E4 → E5</b><table><tr><th>Critère</th><th>Esquisse 4</th><th>Esquisse 5</th></tr>" + "".join(
    f"<tr><td>{a}</td><td>{b}</td><td><b>{c}</b></td></tr>" for a, b, c in CMP_ROWS) + "</table>"
HEAD = "<tr><th>Unité</th><th>Espace</th><th>Brut (axes) m</th><th>Brut m²</th><th>Net intérieur m</th><th>Net m²</th></tr>"
html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:20px;background:#fafafa}} .row{{display:flex;gap:20px;flex-wrap:wrap;align-items:flex-start}}
table{{border-collapse:collapse;font-size:12px;margin:6px 0;background:white}} td,th{{border:1px solid #bbb;padding:3px 8px}} h2{{margin:6px 0}} .note{{font-size:12px;background:white;border:1px solid #bbb;padding:8px;max-width:640px}}</style></head><body>
<h2>Immeuble R+2 + étage terrasse — Adrar — Parcelle 10,25 × 12,00 m — ESQUISSE 5 (F3 optimal + F2 compact)</h2>
<div class="row">{svg_up}{svg_gf}</div>
<div class="row"><div><b>Étage courant</b><table>{HEAD}{rows(tab_up)}</table>{CMP}</div>
<div><b>Rez-de-chaussée</b><table>{HEAD}{rows(tab_gf)}</table>
<div class="note"><b>Légende</b> — cotes en mètres, <i>largeur (Est-Ouest) × profondeur (Nord-Sud)</i>.<br>
<span style="color:#2e86c1">■</span> baie d'éclairage/ventilation (puits, patio) — <span style="color:#e74c3c">■</span> porte palière — <span style="color:#d35400">■</span> porte intérieure — <span style="color:#8e44ad">●</span> chute EU/EV/EP — tireté : collecteur enterré sous dallage ; pointillé fin : dévoiement en faux-plafond.<br>
S1 : SdB + cuisine F2 → gaine contre le mur de l'escalier · S2 : cuisine F3 → mur de la cage → angle WC/réserve du local 2 ·
S3 : SdB + WC F3 → gaine contre le mitoyen ouest, dévoyée sous le plancher du 1er étage (faux-plafond du local 1) jusqu'à l'angle arrière · S4 : EP terrasse + patio → WC du local 1.
<b>Aucune chute ne traverse l'espace des locaux</b> ; la gaine dans le mur séparatif des locaux (E4) est supprimée.<br>
<b>Hypothèses des cotes nettes</b> : façade 0,30 ; mitoyens 0,25 ; murs sur patio/puits 0,25 ; murs entre logements/cage 0,20 ; cloisons 0,10.
Valeurs approximatives d'esquisse, à confirmer au stade APS après choix du système constructif et pré-dimensionnement des poteaux.</div></div></div>
</body></html>"""
open("/home/user/habdne/adrar/esquisse5_fr.html", "w").write(html)
for t in (tab_up, tab_gf):
    for u, lab, gx, gy, nx, ny in t: print(f"{u:5} {lab:20} {nx:.2f} x {ny:.2f} = {nx*ny:.1f}")
