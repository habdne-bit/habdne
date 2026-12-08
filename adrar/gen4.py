# Esquisse 4 = Esquisse 1 révisée : patio arrière 2 m, puits d'escalier exploité, colonnes EU/EV hors des locaux.
import gen
from gen import rect, stairs, dim_h, dim_v, X, Y, S, W, H, DEFS, neighbours, street

def stack(x, y, lab, col="#8e44ad"):
    return (f'<circle cx="{X(x)}" cy="{Y(y)}" r="7" fill="{col}" stroke="white" stroke-width="1.5"/>'
            f'<text x="{X(x)}" y="{Y(y)+3.5}" font-size="8" fill="white" text-anchor="middle" font-weight="bold">{lab}</text>')

def line(pts, col="#8e44ad", w=2.5, dash="7 4"):
    p = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)
    return f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash}"/>'

STK = {"S1": (8.95, 5.2), "S2": (7.45, 10.6), "S3": (4.40, 4.5), "S4": (0.2, 11.8)}

# ---------------- ÉTAGE COURANT ----------------
uf, A, R = [], {}, {}
def add(key, name, *args, **kw):
    r, a = rect(*args, **kw); uf.append(r); A[key] = A.get(key, 0) + a; R[name] = R.get(name, 0) + a
add("F3", "صالون F3", 0, -1.2, 3.95, 3.5, "#fadbd8", "صالون F3", fs=11)
add("F3", "طعام F3", 0, 3.5, 2.80, 5.5, "#fdedec", "ركن طعام", fs=9)
add("F3", "حمام F3", 2.80, 3.5, 4.40, 5.5, "#d6eaf8", "حمام F3", fs=8)
add("F2", "صالون F2", 3.95, -1.2, 7.30, 3.5, "#d5f5e3", "صالون F2", fs=11)
add("F2", "غرفة F2", 7.30, -1.2, 10.25, 3.5, "#abebc6", "غرفة F2", fs=11)
add("F2", "حمام F2", 4.40, 3.5, 5.90, 5.5, "#d6eaf8", "حمام F2", fs=8)
add("F2", "مطبخ F2", 5.90, 3.5, 7.60, 5.5, "#eafaf1", "مطبخ F2", fs=9)
add("F2", "رواق F2", 7.60, 3.5, 8.85, 7.74, "#eafaf1", "رواق F2", " ", fs=8)
r, a = rect(8.85, 3.5, 10.25, 7.74, "#d4e6f1", "بئر الدرج", "إنارة+تهوية", fs=8); uf.append(r); A["بئر الدرج"] = a
add("F3", "رواق F3", 0, 5.5, 5.40, 6.6, "#fdf2e9", "رواق F3", " ", fs=8)
add("F3", "مدخل F3", 5.40, 5.5, 7.60, 8.84, "#fdf2e9", "مدخل F3", fs=9)
add("F3", "غرفة A", 0, 6.6, 2.70, 10.0, "#f5b7b1", "غرفة A", fs=11)
add("F3", "غرفة B", 2.70, 6.6, 5.40, 10.0, "#f5b7b1", "غرفة B", fs=11)
add("F3", "مطبخ F3", 5.40, 8.84, 7.60, 12.0, "#fdedec", "مطبخ F3", fs=10)
r, a = rect(0, 10.0, 5.40, 12.0, "#fef9e7", "الفناء الخلفي", "عرض 2.00 م", fs=11, dash="4 3"); uf.append(r); A["فناء"] = a
r, a = rect(7.60, 7.74, 10.25, 12, "#e8f8f5"); uf.append(r); A["قفص الدرج"] = a
uf.append(rect(7.60, 7.74, 10.25, 8.84, "#d5f5e3", "بسطة", " ", fs=9)[0])
uf.append(stairs(8.85, 10.25, 8.84, 10.92, 8, +1)); uf.append(stairs(7.60, 8.85, 8.84, 10.92, 8, -1))
uf.append(rect(7.60, 10.92, 10.25, 12, "#d5f5e3", "بسطة وسطى", " ", fs=8)[0])
# ouvertures (bleu) : fenêtres sur puits / patio / cage
for (x0, y0, x1, y1) in [(8.95, 3.5, 10.15, 3.5), (8.85, 3.8, 8.85, 7.5), (0.3, 10.0, 2.4, 10.0), (3.0, 10.0, 5.1, 10.0),
                         (5.40, 10.2, 5.40, 11.8), (7.60, 9.2, 7.60, 10.6)]:
    uf.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#2e86c1" stroke-width="5"/>')
for (x0, y0, x1, y1) in [(7.60, 7.84, 7.60, 8.74), (7.70, 7.74, 8.75, 7.74)]:
    uf.append(f'<line x1="{X(x0)}" y1="{Y(y0)}" x2="{X(x1)}" y2="{Y(y1)}" stroke="#e74c3c" stroke-width="4"/>')
uf.append(f'<text x="{X(7.0)}" y="{Y(8.25)}" font-size="9" fill="#e74c3c">باب F3</text>')
uf.append(f'<text x="{X(8.22)}" y="{Y(7.55)}" font-size="9" fill="#e74c3c" text-anchor="middle">باب F2</text>')
for k, (x, y) in STK.items(): uf.append(stack(x, y, k))
uf.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')
uf.append(dim_h(0, 3.95, -1.2, "3.95", off=30)); uf.append(dim_h(3.95, 7.30, -1.2, "3.35", off=30)); uf.append(dim_h(7.30, 10.25, -1.2, "2.95", off=30))
uf.append(dim_v(-1.2, 3.5, 10.25, "4.70", off=34)); uf.append(dim_v(3.5, 7.74, 10.25, "4.24", off=34)); uf.append(dim_v(7.74, 12, 10.25, "4.26", off=34))
uf.append(dim_v(10, 12, 0, "2.00", off=-30)); uf.append(dim_v(6.6, 10, 0, "3.40", off=-30))
uf.append(dim_h(0, 2.70, 6.6, "2.70", off=-4)); uf.append(dim_h(2.70, 5.40, 6.6, "2.70", off=-4))

# ---------------- RDC avec réseau ----------------
gf = []
gf.append(rect(0, 0, 4.40, 12, "#fdebd0", "المحل 1", f"{4.40*12:.1f} م²")[0])
gf.append(rect(4.40, 0, 8.85, 12, "#fdebd0", "المحل 2", f"{4.45*12:.1f} م²")[0])
gf.append(rect(0, 10.3, 1.4, 12, "#d6eaf8", "WC", " ", fs=9)[0])
gf.append(rect(7.30, 10.0, 8.85, 12, "#d6eaf8", "WC+مخزن", " ", fs=8)[0])
gf.append(rect(8.85, 0, 10.25, 7.74, "#e8f8f5")[0])
gf.append(stairs(8.85, 10.25, 0.80, 3.77, 12, +1)); gf.append(stairs(8.85, 10.25, 4.77, 7.74, 12, +1))
gf.append(rect(8.85, 7.74, 10.25, 12, "#eaeded", "تقني", "خزان+عدادات", fs=8)[0])
# chaînage vertical S3 dans le mur mitoyen des locaux (gaine)
gf.append(f'<rect x="{X(4.25)}" y="{Y(5.0)}" width="{0.3*S}" height="{1.0*S}" fill="#d7bde2" stroke="#8e44ad"/>')
# collecteur enterré : arrière puis bande escalier vers la rue
gf.append(line([(0.2, 11.8), (0.2, 11.4), (9.55, 11.4), (9.55, -1.0)], "#8e44ad", 3, "9 4"))
gf.append(line([(7.45, 10.6), (7.45, 11.4)], "#8e44ad", 3, "9 4"))
gf.append(line([(4.40, 4.5), (4.40, 3.2), (8.95, 3.2)], "#a569bd", 2, "3 3"))
gf.append(line([(8.95, 5.2), (8.95, 3.2)], "#a569bd", 2, "3 3"))
for k, (x, y) in STK.items(): gf.append(stack(x, y, k))
gf.append(f'<rect x="{X(9.25)}" y="{Y(0.6)}" width="{0.6*S}" height="{0.6*S}" fill="none" stroke="#8e44ad" stroke-width="2"/>')
gf.append(f'<text x="{X(9.55)}" y="{Y(-0.15)}" font-size="8" fill="#8e44ad" text-anchor="middle">غرفة تفتيش</text>')
gf.append(f'<text x="{X(9.55)}" y="{Y(-1.05)+14}" font-size="9" fill="#8e44ad" text-anchor="middle">← شبكة الصرف العمومية</text>')
gf.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(10.25)}" y2="{Y(0)}" stroke="#999" stroke-dasharray="6 4"/>')

def svg(body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="DejaVu Sans">{DEFS}'
            f'<rect width="100%" height="100%" fill="white"/>'
            f'<text x="{W/2}" y="26" font-size="15" text-anchor="middle" font-weight="bold">{title}</text>'
            + neighbours() + "".join(body) + street() + '</svg>')

leg = ('<div style="font-size:13px;direction:rtl;background:white;border:1px solid #bbb;padding:8px;max-width:520px">'
       '<b>مفتاح:</b> 🟣 S = عمود صرف عمودي — خط متقطع = مجمّع أفقي مدفون تحت البلاطة الأرضية — '
       '🟦 خط أزرق = فتحة إنارة/تهوية — 🟥 أحمر = باب المسكن<br>'
       'S1: حمام ومطبخ F2 ← مجرى في جدار الدرج (جهة السلم) · S2: مطبخ F3 ← جدار القفص ← ركن خدمات المحل 2 · '
       'S3: حمّاما F2 وF3 متلاصقان ← مجرى داخل الجدار الفاصل بين المحلين · S4: مياه الأمطار للسطح والفناء ← دورة مياه المحل 1</div>')
rows = "".join(f"<tr><td>{k}</td><td>{v:.1f}</td></tr>" for k, v in R.items())
tot = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in A.items())
cmp = [("F3", "61.4", f"{A['F3']:.1f}"), ("F2", "50.4", f"{A['F2']:.1f}"), ("الفناء", "6.3 (وسطي)", f"{A['فناء']:.1f} (خلفي، عرض 2 م)"),
       ("مطبخ F3 بنافذة", "لا", "نعم (فناء + بيت الدرج)"), ("غرف F3 على الفناء", "0", "2"),
       ("أعمدة صرف وسط المحلات", "غير مدروس", "0 (S3 داخل الجدار الفاصل)")]
cmpr = "".join(f"<tr><td>{a}</td><td>{b}</td><td><b>{c}</b></td></tr>" for a, b, c in cmp)
html = f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>body{{font-family:'DejaVu Sans';margin:20px;background:#fafafa}} .row{{display:flex;gap:20px;flex-wrap:wrap;direction:ltr;align-items:flex-start}}
table{{border-collapse:collapse;font-size:13px;margin:6px 0;background:white}} td,th{{border:1px solid #bbb;padding:3px 9px}} h2{{margin:6px 0}}</style></head><body>
<h2>إسكيس 4 — الإسكيس 1 المعدَّل: فناء خلفي + بئر الدرج + مسارات الصرف</h2>
<div class="row">{svg(uf, "الطابق النموذجي (1 و2 والسطح)")}{svg(gf, "الأرضي — أعمدة الصرف والمجمّع المدفون")}</div>
<div class="row" style="direction:rtl">{leg}
<table><tr><th>الغرفة</th><th>م²</th></tr>{rows}</table>
<table><tr><th>الطابق</th><th>م²</th></tr>{tot}<tr><th>المجموع</th><th>{sum(A.values()):.2f}</th></tr></table>
<table><tr><th>مقارنة</th><th>إسكيس 1</th><th>إسكيس 4</th></tr>{cmpr}</table></div>
</body></html>"""
open("/home/user/habdne/adrar/esquisse4.html", "w").write(html)
print({k: round(v, 2) for k, v in A.items()}, round(sum(A.values()), 2))
print({k: round(v, 1) for k, v in R.items()})
