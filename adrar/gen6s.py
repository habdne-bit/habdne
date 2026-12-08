# Schéma structurel préliminaire — Esquisse 6 (portiques BA + planchers à corps creux).
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from gen6 import X, Y, S, W, H, f, line, text, frame, col, chain_h, chain_v, XL, COLS_UP, COLS_GF

def cl(v, lo, hi): return min(max(v, lo), hi)
def beam(x0, y0, x1, y1, kind="P"):
    c = {"P": ("#922b21", 0.30, 0.55), "C": ("#7f8c8d", 0.22, 0.45), "T": ("#e67e22", 0.40, 0.85), "M": ("#6c3483", 0.22, 0.5)}[kind]
    col_, w, op = c
    x0, x1 = cl(x0, 0.15, 10.10), cl(x1, 0.15, 10.10); y0, y1 = cl(y0, -1.05, 11.85), cl(y1, -1.05, 11.85)
    dash = ' stroke-dasharray="7 4"' if kind == "M" else ""
    return (f'<line x1="{X(x0):.1f}" y1="{Y(y0):.1f}" x2="{X(x1):.1f}" y2="{Y(y1):.1f}" stroke="{col_}" '
            f'stroke-opacity="{op}" stroke-width="{w*S:.1f}" stroke-linecap="butt"{dash}/>')
def void(x0, y0, x1, y1, lab):
    return (f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="url(#vx)" stroke="#555" stroke-dasharray="5 3"/>'
            + "".join(text(X((x0 + x1) / 2), (Y(y0) + Y(y1)) / 2 + 4 + 12 * i, t, 9, "#333", b=(i == 0)) for i, t in enumerate(lab.split("|"))))
def joists(x0, y0, x1, y1, ns, lab):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if ns: a, b = (cx, y0 + 0.35), (cx, y1 - 0.35)
    else:  a, b = (x0 + 0.35, cy), (x1 - 0.35, cy)
    s = (f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(b[0]):.1f}" y2="{Y(b[1]):.1f}" stroke="#1a5276" stroke-width="1.6" '
         f'marker-start="url(#aj)" marker-end="url(#aj)"/>')
    tx, ty = (X(cx) + 6, Y(cy) - 4) if ns else (X(cx), Y(cy) - 7)
    for i, t in enumerate(lab.split("|")):
        s += text(tx, ty + (12 * i if ns else 21 * i), t, 9, "#1a5276", "start" if ns else "middle", b=(i == 0))
    return s
def bubble(px, py, t):
    return f'<circle cx="{px:.1f}" cy="{py:.1f}" r="10" fill="white" stroke="#333"/>' + text(px, py + 4, t, 10, b=True)
DEFS = ('<defs><pattern id="vx" width="10" height="10" patternUnits="userSpaceOnUse">'
        '<path d="M0,0 L10,10 M10,0 L0,10" stroke="#bbb" stroke-width="0.8"/></pattern>'
        '<marker id="aj" markerWidth="7" markerHeight="7" refX="3.5" refY="3.5" orient="auto-start-reverse"><path d="M0,0 L7,3.5 L0,7 z" fill="#1a5276"/></marker></defs>')
YL = {"A": -1.2, "B": 0.0, "C": 3.0, "C'": 4.77, "D": 7.74, "E": 12.0}

def axes(level):
    s = []
    for k, x in XL.items():
        s.append(line(x, -1.6, x, 12.6, "#888", 0.7, "10 3 2 3"))
        s.append(bubble(X(x), Y(12.45) - 42, k))
    for k, y in YL.items():
        if k == "B" and level != "rdc": continue
        x1 = 10.25 if k != "C'" else 10.25
        x0 = -0.6 if k != "C'" else 8.4
        s.append(line(x0, y, 10.8, y, "#888", 0.7, "10 3 2 3"))
        s.append(bubble(X(-0.45) - 58 if k != "C'" else X(8.25), Y(y), k))
    return s

def plan(level):
    s = []
    typ = level == "type"
    # vides
    s.append(void(8.85, 3.0, 10.25, 7.74, "PUITS|(vide)"))
    if typ:
        s.append(void(0, 9.6, 4.20, 12.0, "VIDE PATIO|(2e étage et terrasse ;|dalle pleine au 1er)"))
        s.append(void(7.60, 8.84, 10.25, 12.0, "TRÉMIE|ESCALIER"))
    s += axes(level)
    # poutres
    if typ:
        s += [beam(0, -1.2, 10.25, -1.2), beam(0, 3.0, 10.25, 3.0), beam(4.20, 7.74, 10.25, 7.74), beam(0, 12, 10.25, 12),
              beam(0, 3.0, 0, 12), beam(4.20, 3.0, 4.20, 12), beam(8.85, 3.0, 8.85, 7.74), beam(10.25, 3.0, 10.25, 12),
              beam(7.60, 7.74, 7.60, 12, "C"), beam(0, 9.6, 4.20, 9.6, "C"), beam(0, 7.74, 4.20, 7.74, "C"),
              beam(0, -1.2, 0, 3.0, "C"), beam(4.20, -1.2, 4.20, 3.0, "C"), beam(8.85, -1.2, 8.85, 3.0, "C"), beam(10.25, -1.2, 10.25, 3.0, "C"),
              beam(7.60, 11.85, 10.25, 11.85, "M")]
    else:
        s += [beam(0, -1.2, 10.25, -1.2), beam(0, 0, 10.25, 0), beam(0, 3.0, 10.25, 3.0), beam(4.20, 7.74, 10.25, 7.74), beam(0, 12, 10.25, 12),
              beam(0, 3.0, 0, 12), beam(4.20, 3.0, 4.20, 12), beam(8.85, 3.0, 8.85, 7.74), beam(10.25, 3.0, 10.25, 12),
              beam(0, 7.74, 4.20, 7.74, "C"), beam(8.85, 7.74, 8.85, 12, "C"), beam(8.85, 4.77, 10.25, 4.77, "M"),
              beam(0, 0, 0, 3.0), beam(4.20, 0, 4.20, 3.0), beam(8.85, 0, 8.85, 3.0), beam(10.25, 0, 10.25, 3.0)]
        s += [beam(x, -1.2, x, 0, "T") for x in XL.values()]
    # poutrelles
    if typ:
        s += [joists(0, -1.2, 4.20, 3.0, True, "16+4|L = 4,20"), joists(4.20, -1.2, 8.85, 3.0, True, "16+4|L = 4,20"),
              joists(0, 3.0, 4.20, 7.74, False, "16+4|L = 4,20"), joists(0, 7.74, 4.20, 9.6, False, "16+4  L = 4,20"),
              joists(4.20, 3.0, 8.85, 7.74, False, "20+5|L = 4,65"), joists(4.20, 7.74, 7.60, 12, False, "16+4|L = 3,40")]
    else:
        s += [joists(0, -1.2, 4.20, 3.0, True, "16+4|C→A, appui B"), joists(4.20, -1.2, 8.85, 3.0, True, "16+4|C→A, appui B"),
              joists(0, 3.0, 4.20, 7.74, False, "16+4|L = 4,20"), joists(0, 7.74, 4.20, 12, False, "16+4|L = 4,20"),
              joists(4.20, 3.0, 8.85, 7.74, False, "20+5|L = 4,65"), joists(4.20, 7.74, 8.85, 12, False, "20+5|L = 4,65"),
              text(X(9.55), Y(10.4), "dalle pleine", 8.5, "#1a5276"), text(X(9.55), Y(10.0), "(départ esc.)", 8.5, "#1a5276")]
        s.append(text(X(9.55), Y(4.40), "poutre", 8, "#6c3483"))
        s.append(text(X(9.55), Y(4.12), "pal. +2,00", 8, "#6c3483"))
    # poteaux
    if typ:
        s += [col(x, y) for x, y in COLS_UP]
    else:
        s += [col(x, y) for x, y in COLS_GF]
        s += [col(x, -1.2, "white") for x in XL.values()]
        s.append(text(X(5.125), Y(-1.2) + 20, "□ poteaux de façade naissants (étages)  —  ■ poteaux RDC", 9, "#333"))
    # cotes de travées
    s += chain_h([0, 4.20, 8.85, 10.25], Y(12.45) - 14)
    s += chain_v([-1.2, 0, 3.0, 7.74, 12] if not typ else [-1.2, 3.0, 4.77, 7.74, 12], X(-0.45) - 20)
    return s

leg = ('<div class="leg"><b>Légende</b> — <span style="color:#922b21">▬</span> poutre porteuse (≈ 30×40) · '
       '<span style="color:#7f8c8d">▬</span> chaînage / poutre secondaire (≈ 30×30, noyée si possible) · '
       '<span style="color:#e67e22">▬</span> console de transfert (≈ 40×80 à l\'encastrement, à calculer) · '
       '<span style="color:#6c3483">- -</span> poutre palière à mi-niveau · ↔ sens de portée des poutrelles · ■ poteau ≈ 30×30 (35×35 au RDC).</div>')

def svg(level, title):
    body = "".join(plan(level))
    out = frame([body], title, level == "rdc")
    return out.replace("<defs>", DEFS.replace("<defs>", "<defs>").replace("</defs>", ""), 1)

# ---------------- Coupe longitudinale dans la bande escalier (x ≈ 9,55) ----------------
SZ = 30
def px(y): return 70 + (y + 2.6) * SZ
def pz(z): return 500 - z * SZ
sec = []
def L(y0, z0, y1, z1, c="#333", w=2, d=None):
    dd = f' stroke-dasharray="{d}"' if d else ""
    sec.append(f'<line x1="{px(y0):.1f}" y1="{pz(z0):.1f}" x2="{px(y1):.1f}" y2="{pz(z1):.1f}" stroke="{c}" stroke-width="{w}"{dd}/>')
def R(y0, z0, y1, z1, c, op=1):
    sec.append(f'<rect x="{px(y0):.1f}" y="{pz(z1):.1f}" width="{(y1-y0)*SZ:.1f}" height="{(z1-z0)*SZ:.1f}" fill="{c}" fill-opacity="{op}" stroke="#333" stroke-width="0.6"/>')
def T(y, z, t, fs=9.5, c="#000", a="middle", b=False):
    sec.append(f'<text x="{px(y):.1f}" y="{pz(z):.1f}" font-size="{fs}" fill="{c}" text-anchor="{a}"{" font-weight=\"bold\"" if b else ""}>{t}</text>')
lv = [4.00, 7.06, 10.12, 13.18]
L(-2.5, 0, 12.3, 0, "#333", 3)
R(-0.15, -0.6, 0.15, 4.0 - 0.8, "#bbb")                       # poteau RDC file B
for z in lv[:-1]: R(-1.35, z, -1.05, z + 3.06 - 0.40, "#bbb")  # poteaux façade naissants
for y in (12.0,):
    R(y - 0.3, 0, y, 13.18, "#ccc")
sec.append(f'<polygon points="{px(-1.2):.1f},{pz(4.0):.1f} {px(0.15):.1f},{pz(4.0):.1f} {px(0.15):.1f},{pz(3.2):.1f} {px(-1.2):.1f},{pz(3.6):.1f}" fill="#e67e22" fill-opacity="0.8" stroke="#333"/>')
for z in lv:
    R(-1.2, z - 0.20, 3.0, z, "#999")          # dalle avant (chambre F2)
    R(2.85, z - 0.30, 3.15, z, "#922b21", 0.8)  # poutre C (30×30 dans la travée 3-4)
    R(7.59, z - 0.40, 7.89, z, "#922b21", 0.8)  # poutre D
    R(7.74, z - 0.20, 8.84, z, "#999")          # palier d'étage
    R(11.7, z - 0.40, 12.0, z, "#922b21", 0.8)
    if z < 13: sec.append(f'<text x="{px(12.15):.1f}" y="{pz(z)+4:.1f}" font-size="10">{f(z)}</text>')
sec.append(f'<text x="{px(12.15):.1f}" y="{pz(13.18)+4:.1f}" font-size="10">13,18</text>')
R(-1.2, 13.18, -1.0, 14.0, "#999"); R(11.8, 13.18, 12.0, 14.0, "#999")
# escalier droit RDC
pts = [(0.80, 0)]
for k in range(12): pts += [(0.80 + 0.27 * k, 0.1667 * (k + 1)), (0.80 + 0.27 * (k + 1) if k < 11 else 3.77, 0.1667 * (k + 1))]
pts += [(4.77, 2.0)]
for k in range(12): pts += [(4.77 + 0.27 * k, 2.0 + 0.1667 * (k + 1)), (4.77 + 0.27 * (k + 1) if k < 11 else 7.74, 2.0 + 0.1667 * (k + 1))]
sec.append('<polyline points="' + " ".join(f"{px(a):.1f},{pz(b):.1f}" for a, b in pts) + '" fill="none" stroke="#c0392b" stroke-width="2"/>')
R(4.62, 1.70, 4.92, 2.0, "#6c3483", 0.8); T(4.77, 1.35, "poutre palière +2,00", 8.5, "#6c3483")
# escalier tournant (schéma)
for z in lv[:-1]:
    L(8.84, z, 10.92, z + 1.53, "#2471a3", 2); L(10.92, z + 1.53, 12.0, z + 1.53, "#2471a3", 2)
    L(10.92, z + 1.53, 8.84, z + 3.06, "#2471a3", 1.5, "5 3")
# échappée
yh = 3.15; zst = 1.50; zb = 4.00 - 0.30
sec.append(f'<line x1="{px(yh):.1f}" y1="{pz(zst):.1f}" x2="{px(yh):.1f}" y2="{pz(zb):.1f}" stroke="#27ae60" stroke-width="1.6"/>')
for z in (zst, zb): sec.append(f'<line x1="{px(yh)-5:.1f}" y1="{pz(z):.1f}" x2="{px(yh)+5:.1f}" y2="{pz(z):.1f}" stroke="#27ae60" stroke-width="1.6"/>')
T(yh + 0.15, 2.85, "échappée", 9.5, "#1e8449", "start", True); T(yh + 0.15, 2.5, "≈ 2,20 m", 9.5, "#1e8449", "start", True)
T(5.4, 8.6, "PUITS (vide)", 9.5, "#555"); T(5.4, 8.25, "y = 3,00 → 7,74", 8.5, "#555")
T(-0.55, 2.2, "console", 8.5, "#a04000", "end"); T(-0.55, 1.85, "de transfert", 8.5, "#a04000", "end")
T(-1.95, 0.4, "RUE", 10, "#555", b=True)
T(9.9, 0.4, "Local tech.", 8.5, "#555")
for a, b, t in [(-1.2, 0, "A"), (0, 0, "B"), (3.0, 0, "C"), (4.77, 0, "C'"), (7.74, 0, "D"), (12, 0, "E")]:
    sec.append(f'<circle cx="{px(a):.1f}" cy="{pz(-1.05):.1f}" r="9" fill="white" stroke="#333"/>')
    T(a, -1.17, t, 9.5, b=True)
section = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(px(13.4))}" height="{int(pz(-1.6))}" font-family="DejaVu Sans">'
           f'<rect width="100%" height="100%" fill="white"/>'
           f'<text x="{px(4.9):.1f}" y="24" font-size="14" font-weight="bold" text-anchor="middle">Coupe schématique dans la bande escalier (x ≈ 9,55)</text>'
           + "".join(sec) + '</svg>')

html = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:14px;background:#fff}} .row{{display:flex;gap:10px;align-items:flex-start}}
.leg{{font-size:11.5px;color:#333;margin:4px 6px}}</style></head><body>
<div class="row">{svg("rdc", "Plancher haut RDC (+4,00) — poteaux RDC et consoles")}{svg("type", "Plancher type (+7,06 / +10,12 / +13,18)")}</div>
{leg}
<div class="row">{section}</div>
</body></html>"""
open("/home/user/habdne/adrar/structure6.html", "w").write(html)
