# Esquisse 3 (hybride) : cage arrière (comme E1) + façade partagée F3 (salon+chambre) / F2 (séjour)
# + patio central traversé par une galerie couverte privée de F3.
import gen
from gen import rect, stairs, dim_h, dim_v, X, Y, W, H, DEFS, neighbours, street

uf, A = [], {}
def add(key, *args, **kw):
    r, a = rect(*args, **kw); uf.append(r); A[key] = A.get(key, 0) + a
    return a

R = {}  # surfaces par pièce
# --- Façade
R["صالون F3"] = add("F3", 0, -1.2, 3.45, 3.5, "#fadbd8", "صالون F3", fs=11)
R["غرفة 1 F3"] = add("F3", 3.45, -1.2, 6.25, 3.5, "#f5b7b1", "غرفة 1", fs=11)
R["صالون F2 + مطبخ مفتوح"] = add("F2", 6.25, -1.2, 10.25, 3.5, "#d5f5e3", "صالون F2", "+ مطبخ مفتوح", fs=11)
# --- Bande médiane
R["رواق F3"] = add("F3", 0, 3.5, 1.10, 7.74, "#fdf2e9", "رواق", " ", fs=8)
R["حمام F3"] = add("F3", 1.10, 3.5, 2.40, 7.74, "#d6eaf8", "حمام", " ", fs=8)
R["حمام F2"] = add("F2", 2.40, 3.5, 4.80, 5.30, "#d6eaf8", "حمام F2", fs=9)
r, a = rect(2.40, 5.30, 4.80, 7.74, "#fef9e7", "فناء", "شمالي", fs=10, dash="4 3"); uf.append(r); A["فناء"] = A.get("فناء", 0) + a
R["ممر F2"] = add("F2", 4.80, 3.5, 7.60, 4.50, "#eafaf1", "ممر F2", " ", fs=8)
R["غرفة F2"] = add("F2", 4.80, 4.50, 7.60, 7.74, "#abebc6", "غرفة F2", fs=11)
R["رواق مدخل F2"] = add("F2", 7.60, 3.5, 8.85, 7.74, "#eafaf1", "رواق", " ", fs=8)
r, a = rect(8.85, 3.5, 10.25, 7.74, "#eaeded", "بئر", "إنارة", fs=8); uf.append(r); A["بئر"] = a
# --- Bande arrière
R["مدخل + سقيفة F3"] = add("F3", 0, 7.74, 2.40, 8.84, "#fdf2e9", " ", " ", fs=8)
add("F3", 2.40, 7.74, 4.80, 8.84, "#fcf3cf", "سقيفة مغطاة", " ", fs=8)
add("F3", 4.80, 7.74, 7.60, 8.84, "#fdf2e9", "مدخل F3", " ", fs=8)
R["مدخل + سقيفة F3"] = 7.60 * 1.10
R["مطبخ F3"] = add("F3", 0, 8.84, 2.40, 12, "#fdedec", "مطبخ مغلق", fs=10)
r, a = rect(2.40, 8.84, 4.80, 12, "#fef9e7", "فناء", "جنوبي", fs=10, dash="4 3"); uf.append(r); A["فناء"] += a
R["غرفة 2 F3"] = add("F3", 4.80, 8.84, 7.60, 12, "#f5b7b1", "غرفة 2", fs=11)
# --- Cage (comme E1)
r, a = rect(7.60, 7.74, 10.25, 12, "#e8f8f5"); uf.append(r); A["قفص الدرج"] = a
uf.append(rect(7.60, 7.74, 10.25, 8.84, "#d5f5e3", "بسطة الطابق", " ", fs=9)[0])
uf.append(stairs(8.85, 10.25, 8.84, 10.92, 8, +1))
uf.append(stairs(7.60, 8.85, 8.84, 10.92, 8, -1))
uf.append(rect(7.60, 10.92, 10.25, 12, "#d5f5e3", "بسطة وسطى", " ", fs=9)[0])
for (x0, y0, x1, y1) in [(7.60, 7.84, 7.60, 8.74), (7.70, 7.74, 8.75, 7.74)]:
    uf.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#e74c3c" stroke-width="4"/>')
uf.append(f'<text x="{X(7.15)}" y="{Y(8.05)}" font-size="9" fill="#e74c3c">باب F3</text>')
uf.append(f'<text x="{X(8.22)}" y="{Y(7.55)}" font-size="9" fill="#e74c3c" text-anchor="middle">باب F2</text>')
uf.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
# cotes
uf.append(dim_h(0, 3.45, -1.2, "3.45", off=30)); uf.append(dim_h(3.45, 6.25, -1.2, "2.80", off=30)); uf.append(dim_h(6.25, 10.25, -1.2, "4.00", off=30))
uf.append(dim_h(0, 10.25, -1.2, "10.25", off=48))
uf.append(dim_v(-1.2, 0, 0, "1.20", off=-30)); uf.append(dim_v(0, 12, 0, "12.00", off=-30))
uf.append(dim_v(-1.2, 3.5, 10.25, "4.70", off=34)); uf.append(dim_v(3.5, 7.74, 10.25, "4.24", off=34)); uf.append(dim_v(7.74, 12, 10.25, "4.26", off=34))
uf.append(dim_h(2.40, 4.80, 12, "2.40", off=-8))

plan = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">{DEFS}'
        f'<rect width="100%" height="100%" fill="white"/>'
        f'<text x="{W/2}" y="26" font-size="16" text-anchor="middle" font-weight="bold">الخيار 3 (الهجين) — الطابق النموذجي</text>'
        + neighbours() + "".join(uf) + street() + '</svg>')

rooms = "".join(f"<tr><td>{k}</td><td>{v:.1f}</td></tr>" for k, v in R.items())
tot = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in A.items())
cmp_rows = [
    ("مساحة F3", "61.4", "66.7", f"{A['F3']:.1f}"),
    ("مساحة F2", "50.4", "46.3", f"{A['F2']:.1f}"),
    ("واجهة F3 على الشارع", "3.95 م (صالون)", "10.25 م (3 غرف)", "6.25 م (صالون + غرفة)"),
    ("واجهة F2 على الشارع", "6.30 م (صالون + غرفة)", "لا شيء", "4.00 م (صالون)"),
    ("مطبخ F3 مغلق بنافذة", "لا", "نعم", "نعم"),
    ("حمامات بنافذة طبيعية", "0", "1", "2"),
    ("الفناء", "6.3 م²", "9.5 م²", f"{A['فناء']:.1f} م² (جزءان)"),
]
cmp = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td><b>{d}</b></td></tr>" for a, b, c, d in cmp_rows)
html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:20px;background:#fafafa}} .row{{display:flex;gap:24px;flex-wrap:wrap;direction:ltr;align-items:flex-start}}
table{{border-collapse:collapse;font-size:13px;margin:8px 0;background:white}} td,th{{border:1px solid #bbb;padding:4px 10px}} h2{{margin:6px 0}}</style></head><body>
<h2>إسكيس 3 — الهجين: واجهة مقسومة + فناء مركزي تعبره سقيفة</h2>
<div class="row">{plan}<div>
<table dir="rtl"><tr><th>الغرفة</th><th>م² (إجمالي)</th></tr>{rooms}</table>
<table dir="rtl"><tr><th>الطابق</th><th>م²</th></tr>{tot}<tr><th>المجموع</th><th>{sum(A.values()):.2f}</th></tr></table>
<table dir="rtl"><tr><th>مقارنة</th><th>إسكيس 1</th><th>إسكيس 2</th><th>إسكيس 3</th></tr>{cmp}</table></div></div>
</body></html>"""
open("/home/user/habdne/adrar/esquisse3.html", "w").write(html)
print({k: round(v, 2) for k, v in A.items()}, round(sum(A.values()), 2))
print({k: round(v, 1) for k, v in R.items()})
