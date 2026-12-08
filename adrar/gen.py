# Esquisse 1 - immeuble R+2+attique, Adrar. Génère plans SVG + tableau des surfaces.
S = 46          # px par mètre
MX, MY = 70, 60  # marges

def X(x): return MX + x * S
def Y(y, top=12.0): return MY + (top - y) * S   # rue en bas (y=0 alignement, y<0 = encorbellement)

def rect(x0, y0, x1, y1, fill, label="", sub="", stroke="#222", sw=1.2, fs=12, dash=None, top=12.0):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    a = (x1 - x0) * (y1 - y0)
    cx, cy = X((x0 + x1) / 2), (Y(y0, top) + Y(y1, top)) / 2
    s = f'<rect x="{X(x0):.1f}" y="{Y(y1, top):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    if label:
        s += f'<text x="{cx:.1f}" y="{cy-2:.1f}" font-size="{fs}" text-anchor="middle" font-weight="bold">{label}</text>'
        s += f'<text x="{cx:.1f}" y="{cy+13:.1f}" font-size="{fs-2}" text-anchor="middle">{sub or f"{a:.1f} م²"}</text>'
    return s, a

def stairs(x0, x1, y0, y1, n, up_dir, top=12.0):
    """n marches horizontales entre y0 et y1 + flèche de montée."""
    s = ""
    for i in range(1, n):
        yy = y0 + (y1 - y0) * i / n
        s += f'<line x1="{X(x0):.1f}" y1="{Y(yy, top):.1f}" x2="{X(x1):.1f}" y2="{Y(yy, top):.1f}" stroke="#555" stroke-width="0.7"/>'
    xm = X((x0 + x1) / 2)
    ya, yb = (y0, y1) if up_dir > 0 else (y1, y0)
    s += f'<line x1="{xm:.1f}" y1="{Y(ya+0.15*up_dir, top):.1f}" x2="{xm:.1f}" y2="{Y(yb-0.25*up_dir, top):.1f}" stroke="#c0392b" stroke-width="1.6" marker-end="url(#arr)"/>'
    return s

def dim_h(x0, x1, y, txt, top=12.0, off=0):
    yy = Y(y, top) + off
    return (f'<line x1="{X(x0)}" y1="{yy}" x2="{X(x1)}" y2="{yy}" stroke="#1f4e79" stroke-width="0.8" marker-start="url(#tk)" marker-end="url(#tk)"/>'
            f'<text x="{(X(x0)+X(x1))/2}" y="{yy-4}" font-size="10.5" fill="#1f4e79" text-anchor="middle">{txt}</text>')

def dim_v(y0, y1, x, txt, top=12.0, off=0):
    xx = X(x) + off
    cy = (Y(y0, top) + Y(y1, top)) / 2
    return (f'<line x1="{xx}" y1="{Y(y0, top)}" x2="{xx}" y2="{Y(y1, top)}" stroke="#1f4e79" stroke-width="0.8" marker-start="url(#tk)" marker-end="url(#tk)"/>'
            f'<text x="{xx-5}" y="{cy}" font-size="10.5" fill="#1f4e79" text-anchor="middle" transform="rotate(-90 {xx-5} {cy})">{txt}</text>')

DEFS = ('<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">'
        '<path d="M0,0 L8,4 L0,8 z" fill="#c0392b"/></marker>'
        '<marker id="tk" markerWidth="6" markerHeight="10" refX="3" refY="5" orient="auto">'
        '<line x1="3" y1="0" x2="3" y2="10" stroke="#1f4e79" stroke-width="1.2"/></marker>'
        '<pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#7fb3d5" stroke-width="2"/></pattern></defs>')

W = int(MX * 2 + 10.25 * S + 40)
H = int(MY * 2 + 13.2 * S + 40)

def street(top=12.0):
    y = Y(-1.2, top) + 78
    return (f'<text x="{X(5.125)}" y="{y}" font-size="13" text-anchor="middle" font-weight="bold" fill="#555">'
            f'الشارع ‏(18 م) — الشمال ↓</text>'
            f'<line x1="{X(-0.6)}" y1="{Y(0, top)}" x2="{X(10.85)}" y2="{Y(0, top)}" stroke="#999" stroke-dasharray="6 4"/>'
            f'<text x="{X(10.9)}" y="{Y(0, top)+4}" font-size="9" fill="#777">حد الملكية</text>')

def neighbours(top=12.0, y0=0.0):
    s = ""
    for (x0, x1) in [(-0.45, 0), (10.25, 10.7)]:
        s += f'<rect x="{X(x0)}" y="{Y(12, top)}" width="{(x1-x0)*S}" height="{(12-y0)*S}" fill="url(#hatch)" stroke="none"/>'
    s += f'<rect x="{X(-0.45)}" y="{Y(12.45, top)}" width="{11.15*S}" height="{0.45*S}" fill="url(#hatch)" stroke="none"/>'
    s += f'<text x="{X(5.125)}" y="{Y(12.15, top)}" font-size="10" text-anchor="middle" fill="#2471a3">جار (الجنوب)</text>'
    return s

# ---------------- REZ-DE-CHAUSSÉE ----------------
gf, areas_gf = [], {}
r, a = rect(0, 0, 4.40, 12, "#fdebd0", "المحل 1", top=12); gf.append(r); areas_gf["المحل 1"] = a
r, a = rect(4.40, 0, 8.85, 12, "#fdebd0", "المحل 2", top=12); gf.append(r); areas_gf["المحل 2"] = a
# WC des locaux
gf.append(rect(0, 10.5, 1.3, 12, "#d6eaf8", "WC", " ", fs=10)[0])
gf.append(rect(7.55, 10.5, 8.85, 12, "#d6eaf8", "WC", " ", fs=10)[0])
# cage RDC : bande 1.40
gf.append(rect(8.85, 0, 10.25, 7.74, "#e8f8f5")[0])
gf.append(rect(8.85, 0, 10.25, 0.80, "#d5f5e3", "مدخل", " ", fs=9)[0])
gf.append(stairs(8.85, 10.25, 0.80, 3.77, 12, +1))
gf.append(rect(8.85, 3.77, 10.25, 4.77, "#d5f5e3", "بسطة", "+2.00", fs=9)[0])
gf.append(stairs(8.85, 10.25, 4.77, 7.74, 12, +1))
r, a = rect(8.85, 7.74, 10.25, 12, "#eaeded", "تقني", "خزان/مخزن", fs=9); gf.append(r)
gf.append(f'<text x="{X(9.55)}" y="{Y(7.95)}" font-size="9" text-anchor="middle" fill="#c0392b">+4.00</text>')
# dims
gf.append(dim_h(0, 4.40, 0, "4.40", off=48)); gf.append(dim_h(4.40, 8.85, 0, "4.45", off=48)); gf.append(dim_h(8.85, 10.25, 0, "1.40", off=48))
gf.append(dim_h(0, 10.25, 0, "10.25", off=66))
gf.append(dim_v(0, 12, 0, "12.00", off=-30))
gf.append(dim_v(0, 0.80, 10.25, "0.80", off=34)); gf.append(dim_v(0.80, 3.77, 10.25, "2.97", off=34))
gf.append(dim_v(3.77, 4.77, 10.25, "1.00", off=34)); gf.append(dim_v(4.77, 7.74, 10.25, "2.97", off=34))
gf.append(dim_v(7.74, 12, 10.25, "4.26", off=34))
# encorbellement en pointillé
gf.append(rect(0, -1.2, 10.25, 0, "none", stroke="#888", sw=1, dash="5 4")[0])
gf.append(f'<text x="{X(5.125)}" y="{Y(-0.6)+4}" font-size="10" text-anchor="middle" fill="#666">إسقاط البروز في الطوابق العليا (1.20 م)</text>')

# ---------------- ÉTAGE COURANT ----------------
uf, A = [], {}
def add(key, *args, **kw):
    r, a = rect(*args, **kw); uf.append(r); A[key] = A.get(key, 0) + a
# F3 (gauche + arrière)
add("F3", 0, -1.2, 3.95, 3.5, "#fadbd8", "صالون F3", fs=11)
add("F3", 0, 3.5, 2.80, 5.5, "#fdedec", "مطبخ مفتوح", fs=10)
add("F3", 0, 5.5, 2.80, 7.74, "#d6eaf8", "حمام + WC", fs=10)
add("F3", 2.80, 3.5, 3.95, 7.74, "#fdf2e9", "رواق", " ", fs=9)
add("F3", 2.80, 7.74, 7.60, 8.84, "#fdf2e9", "مدخل F3", fs=9)
add("F3", 0, 7.74, 2.80, 12, "#fadbd8", "غرفة A", fs=11)
add("F3", 4.80, 8.84, 7.60, 12, "#fadbd8", "غرفة B", fs=11)
# patio
r, a = rect(2.80, 8.84, 4.80, 12, "#fef9e7", "فناء", "مفتوح للسماء", fs=11, dash="4 3"); uf.append(r); A["فناء"] = a
# F2 (droite avant)
add("F2", 3.95, -1.2, 7.30, 3.5, "#d5f5e3", "صالون F2", fs=11)
add("F2", 7.30, -1.2, 10.25, 3.5, "#abebc6", "غرفة F2", fs=11)
add("F2", 3.95, 3.5, 7.60, 5.5, "#eafaf1", "مطبخ مفتوح", fs=10)
add("F2", 3.95, 5.5, 7.60, 7.74, "#d6eaf8", "حمام + WC", fs=10)
add("F2", 7.60, 3.5, 8.85, 7.74, "#eafaf1", "رواق", " ", fs=9)
# gaine / vide
r, a = rect(8.85, 3.5, 10.25, 7.74, "#eaeded", "بئر تهوية", "فوق السلم", fs=9); uf.append(r); A["بئر"] = a
# cage
r, a = rect(7.60, 7.74, 10.25, 12, "#e8f8f5"); uf.append(r); A["قفص الدرج"] = a
uf.append(rect(7.60, 7.74, 10.25, 8.84, "#d5f5e3", "بسطة الطابق", " ", fs=9)[0])
uf.append(stairs(8.85, 10.25, 8.84, 10.92, 8, +1))
uf.append(stairs(7.60, 8.85, 8.84, 10.92, 8, -1))
uf.append(rect(7.60, 10.92, 10.25, 12, "#d5f5e3", "بسطة وسطى", " ", fs=9)[0])
# portes (petits traits rouges)
for (x0, y0, x1, y1) in [(7.60, 7.74, 7.60, 8.84), (7.70, 7.74, 8.75, 7.74)]:
    uf.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#e74c3c" stroke-width="4"/>')
uf.append(f'<text x="{X(7.0)}" y="{Y(8.3)}" font-size="9" fill="#e74c3c">باب F3 →</text>')
uf.append(f'<text x="{X(8.22)}" y="{Y(7.55)}" font-size="9" fill="#e74c3c" text-anchor="middle">باب F2</text>')
# limites logement
uf.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
uf.append(dim_h(0, 3.95, -1.2, "3.95", off=30)); uf.append(dim_h(3.95, 7.30, -1.2, "3.35", off=30)); uf.append(dim_h(7.30, 10.25, -1.2, "2.95", off=30))
uf.append(dim_h(0, 10.25, -1.2, "10.25", off=48))
uf.append(dim_v(-1.2, 0, 0, "1.20", off=-30)); uf.append(dim_v(0, 12, 0, "12.00", off=-30))
uf.append(dim_v(-1.2, 3.5, 10.25, "4.70", off=34)); uf.append(dim_v(3.5, 7.74, 10.25, "4.24", off=34)); uf.append(dim_v(7.74, 12, 10.25, "4.26", off=34))
uf.append(dim_h(2.80, 4.80, 12, "2.00", off=-8))

def svg(body, title, top=12.0):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">{DEFS}'
            f'<rect width="100%" height="100%" fill="white"/>'
            f'<text x="{W/2}" y="26" font-size="16" text-anchor="middle" font-weight="bold">{title}</text>'
            + neighbours(top) + "".join(body) + street(top) + '</svg>')

svg_gf = svg(gf, "الطابق الأرضي — ارتفاع 4.00 م")
svg_uf = svg(uf, "الطابق النموذجي (1 و2 والسطح) — ارتفاع 3.06 م")

rows = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in {**areas_gf}.items())
rows2 = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in A.items())
tot = sum(A.values())
html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:20px;background:#fafafa}} .row{{display:flex;gap:24px;flex-wrap:wrap;direction:ltr}}
table{{border-collapse:collapse;font-size:13px;margin:8px 0}} td,th{{border:1px solid #bbb;padding:4px 10px}} h2{{margin:6px 0}}</style></head><body>
<h2>إسكيس 1 — عمارة R+2+سطح، أدرار (10.25 × 12 م)</h2>
<div class="row">{svg_gf}{svg_uf}</div>
<div class="row" style="direction:rtl"><table><tr><th>الأرضي</th><th>م² (إجمالي)</th></tr>{rows}</table>
<table><tr><th>الطابق النموذجي</th><th>م² (إجمالي)</th></tr>{rows2}<tr><th>المجموع</th><th>{tot:.2f}</th></tr></table></div>
</body></html>"""
open("/home/user/habdne/adrar/esquisse1.html", "w").write(html)
print(areas_gf); print({k: round(v, 2) for k, v in A.items()}, round(tot, 2))
