# Esquisse 2 - noyau central au-dessus de l'escalier droit + patio central partagé
import gen
from gen import rect, stairs, dim_h, dim_v, X, Y, S, MX, MY, W, H, DEFS, neighbours, street

uf, A = [], {}
def add(key, *args, **kw):
    r, a = rect(*args, **kw); uf.append(r); A[key] = A.get(key, 0) + a

# F3 : toute la façade + bande médiane
add("F3", 0, -1.2, 4.25, 3.5, "#fadbd8", "صالون F3", fs=11)
add("F3", 4.25, -1.2, 7.25, 3.5, "#f5b7b1", "غرفة 1", fs=11)
add("F3", 7.25, -1.2, 10.25, 3.5, "#f5b7b1", "غرفة 2", fs=11)
add("F3", 2.60, 3.5, 4.80, 6.2, "#fdedec", "مطبخ مغلق", fs=10)
add("F3", 4.80, 3.5, 6.20, 6.2, "#d6eaf8", "حمام", fs=9)
add("F3", 6.20, 3.5, 7.60, 8.84, "#fdf2e9", "رواق F3", fs=9)
add("F3", 7.60, 3.5, 8.85, 4.56, "#fdf2e9", "خزانة", " ", fs=8)
# patio
r, a = rect(2.60, 6.2, 6.20, 8.84, "#fef9e7", "فناء مشترك", "مفتوح للسماء", fs=11, dash="4 3"); uf.append(r); A["فناء"] = a
# F2 : bande arrière + bande gauche
add("F2", 0, 3.5, 2.60, 8.84, "#abebc6", "غرفة F2", fs=11)
add("F2", 0, 8.84, 7.60, 12, "#d5f5e3", "صالون + مطبخ F2", fs=11)
add("F2", 7.60, 8.84, 10.25, 12, "#d6eaf8", "مدخل + حمام F2", fs=9)
# gaine + noyau
r, a = rect(8.85, 3.5, 10.25, 4.56, "#eaeded", "بئر", " ", fs=8); uf.append(r); A["بئر"] = a
r, a = rect(7.60, 4.56, 10.25, 8.84, "#e8f8f5"); uf.append(r); A["نواة الدرج"] = a
uf.append(rect(7.60, 4.56, 10.25, 5.66, "#d5f5e3", "بسطة وسطى", " ", fs=9)[0])
uf.append(stairs(7.60, 8.85, 5.66, 7.74, 8, -1))
uf.append(stairs(8.85, 10.25, 5.66, 7.74, 8, +1))
uf.append(rect(7.60, 7.74, 10.25, 8.84, "#d5f5e3", "بسطة الطابق", " ", fs=9)[0])
for (x0, y0, x1, y1) in [(7.60, 7.84, 7.60, 8.74), (7.80, 8.84, 10.05, 8.84)]:
    uf.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#e74c3c" stroke-width="4"/>')
uf.append(f'<text x="{X(7.05)}" y="{Y(8.05)}" font-size="9" fill="#e74c3c">باب F3</text>')
uf.append(f'<text x="{X(8.9)}" y="{Y(9.15)}" font-size="9" fill="#e74c3c" text-anchor="middle">باب F2</text>')
uf.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
uf.append(dim_h(0, 4.25, -1.2, "4.25", off=30)); uf.append(dim_h(4.25, 7.25, -1.2, "3.00", off=30)); uf.append(dim_h(7.25, 10.25, -1.2, "3.00", off=30))
uf.append(dim_h(0, 10.25, -1.2, "10.25", off=48))
uf.append(dim_v(-1.2, 0, 0, "1.20", off=-30)); uf.append(dim_v(0, 12, 0, "12.00", off=-30))
uf.append(dim_v(-1.2, 3.5, 10.25, "4.70", off=34)); uf.append(dim_v(3.5, 8.84, 10.25, "5.34", off=34)); uf.append(dim_v(8.84, 12, 10.25, "3.16", off=34))
uf.append(dim_h(2.60, 6.20, 8.84, "3.60", off=-6))
uf.append(dim_v(6.2, 8.84, 2.60, "2.64", off=14))

plan = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">{DEFS}'
        f'<rect width="100%" height="100%" fill="white"/>'
        f'<text x="{W/2}" y="26" font-size="16" text-anchor="middle" font-weight="bold">الخيار 2 — الطابق النموذجي (نواة وسطية + فناء مشترك)</text>'
        + neighbours() + "".join(uf) + street() + '</svg>')

# ---------- Coupe longitudinale schématique dans la bande escalier ----------
SZ = 30
def px(y): return 60 + (y + 1.2) * SZ
def pz(z): return 520 - z * SZ
sec = []
def L(y0, z0, y1, z1, c="#c0392b", w=2.2, d=None):
    dd = f' stroke-dasharray="{d}"' if d else ""
    sec.append(f'<line x1="{px(y0):.1f}" y1="{pz(z0):.1f}" x2="{px(y1):.1f}" y2="{pz(z1):.1f}" stroke="{c}" stroke-width="{w}"{dd}/>')
levels = [0, 4.00, 7.06, 10.12, 13.18]
for i, z in enumerate(levels[1:], 1):  # dalles (bande voie A)
    if i == 1:
        L(-1.2, z, 3.5, z, "#333", 5); L(7.74, z, 12, z, "#333", 5)
    else:
        L(-1.2, z, 3.5, z, "#333", 5); L(7.74, z, 12, z, "#333", 5)
    sec.append(f'<text x="{px(12)+6}" y="{pz(z)+4}" font-size="11">{z:+.2f}</text>')
L(-1.2, 0, 12, 0, "#333", 5)
# RDC : escalier droit
L(0.8, 0, 3.77, 2.0); L(3.77, 2.0, 4.77, 2.0); L(4.77, 2.0, 7.74, 4.0); L(7.74, 4.0, 8.84, 4.0)
# étages : volée B (pointillé) vers le nord, palier, volée A vers le sud
for zb in levels[1:4]:
    L(7.74, zb, 5.66, zb + 1.53, "#2471a3", 2.2, "6 3")
    L(4.56, zb + 1.53, 5.66, zb + 1.53, "#2471a3", 2.2)
    L(5.66, zb + 1.53, 7.74, zb + 3.06, "#2471a3", 2.2)
    L(7.74, zb + 3.06, 8.84, zb + 3.06, "#2471a3", 2.2)
# échappée critique
sec.append(f'<line x1="{px(5.66)}" y1="{pz(2.55)}" x2="{px(5.66)}" y2="{pz(5.23)}" stroke="#27ae60" stroke-width="1.5" marker-start="url(#tk)" marker-end="url(#tk)"/>')
sec.append(f'<text x="{px(5.66)-8}" y="{pz(3.3)}" font-size="11" fill="#27ae60" text-anchor="end" direction="rtl">ارتفاع الرأس 2.68 م</text>')
sec.append(f'<text x="{px(5.125)}" y="{pz(-0.9)}" font-size="12" text-anchor="middle">الشارع ← | عمق القطعة 12.00 م | → الجار</text>')
sec.append(f'<text x="{px(1.5)}" y="{pz(1.2)}" font-size="10" fill="#c0392b">سلم مستقيم 24 درجة</text>')
sec.append(f'<text x="{px(-1.0)}" y="{pz(12.3)}" font-size="10" fill="#2471a3">سلم ذو اتجاهين: — الشاحط A  ‒‒ الشاحط B</text>')
section = (f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="580" font-family="DejaVu Sans">{DEFS}'
           f'<rect width="100%" height="100%" fill="white"/>'
           f'<text x="280" y="26" font-size="15" text-anchor="middle" font-weight="bold">مقطع طولي تخطيطي في شريط الدرج</text>'
           + "".join(sec) + '</svg>')

rows = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in A.items())
cmp_rows = [
    ("مساحة F3 (إجمالي)", "61.4 م²", f"{A['F3']:.1f} م²"),
    ("مساحة F2 (إجمالي)", "50.4 م²", f"{A['F2']:.1f} م²"),
    ("غرف F3 على الشارع", "1 (الصالون)", "3 (صالون + غرفتان)"),
    ("مطبخ مغلق بنافذة", "لا", "F3 نعم / F2 مفتوح"),
    ("مساحة الفناء", "6.3 م²", f"{A['فناء']:.1f} م²"),
    ("إطلالة F2 على الشارع", "نعم", "لا (مسكن داخلي على الفناء)"),
]
cmp = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in cmp_rows)
html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:20px;background:#fafafa}} .row{{display:flex;gap:24px;flex-wrap:wrap;direction:ltr;align-items:flex-start}}
table{{border-collapse:collapse;font-size:13px;margin:8px 0;background:white}} td,th{{border:1px solid #bbb;padding:4px 10px}} h2{{margin:6px 0}}</style></head><body>
<h2>إسكيس 2 — خيار مختلف: نواة درج وسطية فوق السلم المستقيم + فناء مشترك</h2>
<div class="row">{plan}<div>{section}
<table dir="rtl"><tr><th>الطابق النموذجي</th><th>م²</th></tr>{rows}<tr><th>المجموع</th><th>{sum(A.values()):.2f}</th></tr></table>
<table dir="rtl"><tr><th>مقارنة</th><th>الإسكيس 1</th><th>الإسكيس 2</th></tr>{cmp}</table></div></div>
</body></html>"""
open("/home/user/habdne/adrar/esquisse2.html", "w").write(html)
print({k: round(v, 2) for k, v in A.items()}, round(sum(A.values()), 2))
