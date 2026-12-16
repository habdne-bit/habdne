# Charges des maçonneries et des planchers selon les données du maître d'ouvrage :
#   murs en brique creuse de 10 ou 15 cm ; planchers à poutrelles et entrevous en polystyrène expansé (PSE).
# Valeurs : DTR B.C 2.2 (CGS / Ministère de l'Habitat), annexe C :
#   C.1.1 B) parois en briques creuses (enduit non compris) : 10 cm → 0,90 kN/m² ; 15 cm → 1,30 kN/m²
#   C.2.1 enduit plâtre : 0,10 kN/m² par cm ; C.2.2 enduit au mortier de liants hydrauliques : 0,18 kN/m² par cm
#   C.3 D) planchers à entrevous très légers (polystyrène), avec table de compression : 16 + 5 → 1,70 à 2,00 ; 20 + 5 → 1,80 à 2,10 kN/m²
#   § III.2 : la charge forfaitaire de 1 kN/m² ne vaut que pour des cloisons légères de poids < 2,50 kN/ml ; au-delà, poids réel.
# Le poids des cloisons est mesuré sur le plan d'étage courant de l'APD (gen11.py, ROOMS_UP).
_src = open("/home/user/habdne/adrar/gen11.py").read()
_ns = {}
exec(_src[:_src.index("def line(")], _ns)
ROOMS = _ns["ROOMS_UP"]

# --- planchers (bornes hautes du DTR, choix prudent)
G_PSE16 = 2.00            # 16 + 5
G_PSE20 = 2.10            # 20 + 5
# --- parois (kN/m²)
P_CLOIS10 = 0.90 + 2 * 1.5 * 0.10            # brique 10 + plâtre 1,5 cm deux faces : 1,20
P_SEP15 = 1.30 + 2 * 1.5 * 0.10              # brique 15 entre logements / cage + plâtre deux faces : 1,60
P_EXT15 = 1.30 + 2.0 * 0.18 + 1.5 * 0.10     # brique 15 extérieure : mortier 2 cm + plâtre 1,5 cm : 1,81
P_MIT15 = 1.30 + 2.0 * 0.10                  # mitoyen 15 : plâtre 2 cm côté intérieur : 1,50
H_SOUS_DALLE = 3.06 - 0.21                   # hauteur d'une cloison sous plancher 16 + 5 : 2,85 m
H_SOUS_POUTRE = 3.06 - 0.40                  # mur sur poutre 30 × 40 : 2,66 m

def _room_at(x, y):
    for r in ROOMS:
        if r[2] < x < r[4] and r[3] < y < r[5]: return r
def lengths(step=0.01):
    """longueurs (m) des parois intérieures : 'interne' (même logement), 'separatif' (entre logements / cage), 'vide' (patio, puits)"""
    tot = {"interne": 0.0, "separatif": 0.0, "vide": 0.0}
    xs = sorted({r[2] for r in ROOMS} | {r[4] for r in ROOMS}); ys = sorted({r[3] for r in ROOMS} | {r[5] for r in ROOMS})
    def cls(a, b):
        if not a or not b or a is b: return None
        if "VIDE" in (a[1], b[1]): return "vide" if a[1] != b[1] else None
        return "interne" if a[1] == b[1] else "separatif"
    for x in xs:
        if 0 < x < 10.25:
            n = int(round(13.2 / step))
            for i in range(n):
                k = cls(_room_at(x - 0.005, -1.2 + (i + 0.5) * step), _room_at(x + 0.005, -1.2 + (i + 0.5) * step))
                if k: tot[k] += step
    for y in ys:
        if -1.2 < y < 12:
            n = int(round(10.25 / step))
            for i in range(n):
                k = cls(_room_at((i + 0.5) * step, y - 0.005), _room_at((i + 0.5) * step, y + 0.005))
                if k: tot[k] += step
    return tot
# ouvertures relevées sur le plan (gen11.py) : (paroi, largeur m, hauteur m)
OUV = ([("interne", w, 2.10) for w in (0.90, 0.65, 0.75, 0.80, 0.70, 0.80, 0.75, 0.75)]       # portes intérieures
       + [("interne", 1.00, 2.10), ("interne", 1.10, 2.10)]                                  # baies libres
       + [("separatif", 0.90, 2.10), ("separatif", 0.85, 2.10)]                              # portes palières
       + [("vide", w, 1.25) for w in (0.90, 3.05, 3.60, 1.90)])                              # baies sur patio et puits
L = lengths()
P = {"interne": P_CLOIS10, "separatif": P_SEP15, "vide": P_EXT15}
POIDS = {k: P[k] * (L[k] * H_SOUS_DALLE - sum(w * h for kk, w, h in OUV if kk == k)) for k in L}
A_PLANCHER = sum((r[4] - r[2]) * (r[5] - r[3]) for r in ROOMS if r[1] != "VIDE")
CLOIS_EQ = sum(POIDS.values()) / A_PLANCHER                       # charge répartie équivalente (kN/m²)
# façade Nord (file A, sur console) : brique 15 extérieure, baies 1,40 × 1,25 (×3) et 0,70 × 1,25
FAC_OUV = (3 * 1.40 + 0.70) * 1.25
W_FAC = P_EXT15 * (10.25 * H_SOUS_POUTRE - FAC_OUV) / 10.25        # kN/ml
ACRO = 1.20 * (0.12 * 25 + 2 * 2.0 * 0.18)                        # acrotère BA 12 cm (STR-03), enduit ciment 2 cm deux faces (kN/ml) : 4,46

if __name__ == "__main__":
    print("longueurs (m) :", {k: round(v, 2) for k, v in L.items()})
    print("poids par ml (sans ouverture) :", {k: round(P[k] * H_SOUS_DALLE, 2) for k in P}, "→ > 2,50 kN/ml : cloisons non « légères » (DTR § III.2)")
    print("poids (kN) :", {k: round(v, 1) for k, v in POIDS.items()}, f"total {sum(POIDS.values()):.1f} kN sur {A_PLANCHER:.1f} m²")
    print(f"charge équivalente des cloisons : {CLOIS_EQ:.2f} kN/m² ; W_FAC = {W_FAC:.2f} kN/ml ; acrotère {ACRO:.2f} kN/ml")
