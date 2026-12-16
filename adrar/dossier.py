# Dossier d'exécution complet (PDF A3 paysage) : page de garde, bordereau, notice générale, architecture, structure, note de calcul.
# Usage : python3 dossier.py  (régénère les pièces annexes en HTML, puis dossier_pdf.js imprime et assemble)
import io as _io, contextlib as _cl, json as _js
with _cl.redirect_stdout(_io.StringIO()):
    import poteaux_verif as _PV
_DR = float(_PV.drift(_PV.run(0.35), "W+y+Q")[4])
def _fr(v, n): return f"{v:.{n}f}".replace(".", ",")
_FD = _js.load(open("/home/user/habdne/adrar/fondations.json"))           # résultats de STR-01 (semdwgE.py)
_PAL = next(c for c in _js.load(open("/home/user/habdne/adrar/poteaux_ferraillage.json")) if c.get("palier"))
_NR_OLD = 7                                                               # tronçons de poteaux renforcés à l'indice E
import io, contextlib, json, math, datetime
with contextlib.redirect_stdout(io.StringIO()):
    import strcalc as K
    import revue_structure as RV
OUT = "/home/user/habdne/adrar/"
DATE = "16/12/2026"; IND = "H"
PROJ = "Immeuble mixte R+3 (3 locaux commerciaux + 6 logements) — Adrar"
def f(v, n=2): return f"{v:.{n}f}".replace(".", ",")

SHEETS = [  # (code, fichier, titre, lot)
    ("G-00", "dossier_garde", "Page de garde", "Généralités"),
    ("G-01", "dossier_bordereau", "Bordereau des pièces et tableau des indices", "Généralités"),
    ("G-02", "dossier_notice", "Notice générale : règlements, matériaux, charges, dispositions constructives", "Généralités"),
    ("ARC-01", "plans11", "Plans de distribution : rez-de-chaussée et étage courant", "Architecture"),
    ("ARC-02", "apd1", "Toiture-terrasse et façade Nord", "Architecture"),
    ("ARC-03", "apd2", "Coupes A-A et B-B", "Architecture"),
    ("ARC-04", "apd4", "Assainissement EU / EV et eaux pluviales", "Architecture"),
    ("STR-01", "str1", "Fondations : semelles isolées et longrines (rév. H, σ̄ = 2,0 bar)", "Structure"),
    ("STR-02", "str2", "Coffrage du plancher haut RDC (+4,00)", "Structure"),
    ("STR-03", "str3", "Coffrage des planchers d'étage (+7,06 / +10,12) et de la terrasse (+13,18)", "Structure"),
    ("STR-04", "str4", "Ferraillage des poutres, chaînages et consoles", "Structure"),
    ("STR-05", "str5", "Ferraillage des poteaux et des planchers", "Structure"),
    ("STR-06", "str6", "Escalier du RDC : volées, palier, poutre palière PP", "Structure"),
    ("STR-07", "str7", "Escalier d'étage en U : volées, paliers, poutre palière PPE", "Structure"),
    ("N-01", "dossier_note", "Note de calcul : synthèse des vérifications", "Notes"),
]
EXCLUS = [("STR-00", "Note de vérification de STR-01 rév. A", "sans objet (rév. A annulée)"),
          ("STR-01 rév. A à G", "Fondations : semelles, radier, mixte, semelles rév. D et E (σ̄ = 1,5 bar), rév. F (sans poutres secondaires), rév. G (poteaux de façade sur consoles 40×80)", "annulées, remplacées par la rév. H"),
          ("APD planche 3", "Structure : prédimensionnement indicatif", "remplacée par STR-02 à STR-07"),
          ("APD planche 5", "Plan de fondations APD", "remplacée par STR-01 rév. H"),
          ("Façades 1 à 5", "Variantes d'esquisse de la façade Nord", "études ; la façade retenue figure sur ARC-02")]

CSS = """@page{size:420mm 297mm;margin:12mm 12mm 22mm 12mm}
body{font-family:'DejaVu Sans',sans-serif;color:#222;margin:0}
.pg{page-break-after:always;padding:0 6mm} .pg:last-child{page-break-after:auto}
h1{font-size:26px;margin:0 0 6px} h2{font-size:17px;margin:14px 0 6px;color:#1f4e79;border-bottom:2px solid #1f4e79;padding-bottom:3px}
h3{font-size:13px;margin:10px 0 4px} p,li{font-size:12px;line-height:1.45;margin:3px 0}
table{border-collapse:collapse;font-size:11.5px;margin:4px 0 8px} td,th{border:1px solid #888;padding:3px 7px;text-align:center} th{background:#e8eef7}
td.l{text-align:left} .cols{column-count:2;column-gap:12mm} .cols>div{break-inside:avoid}
.ok{color:#196f3d;font-weight:bold} .warn{color:#922b21;font-weight:bold}"""
def page(name, body):
    open(OUT + name + ".html", "w").write(f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')
def tab(head, rows, left=()):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td{' class=l' if i in left else ''}>{x}</td>" for i, x in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"

# ------------------------------------------------------------------ G-00 page de garde
garde = f"""<div class="pg" style="height:255mm;display:flex;flex-direction:column;justify-content:space-between;border:3px double #1f4e79;padding:14mm 16mm;box-sizing:border-box">
<div><p style="font-size:14px;letter-spacing:2px;color:#1f4e79">RÉPUBLIQUE ALGÉRIENNE DÉMOCRATIQUE ET POPULAIRE — WILAYA D'ADRAR</p>
<h1 style="font-size:40px;margin-top:22mm">DOSSIER D'EXÉCUTION</h1>
<p style="font-size:22px;margin-top:4mm"><b>{PROJ}</b></p>
<p style="font-size:20px;direction:rtl;text-align:left;margin-top:3mm">الملف التنفيذي — عمارة متعددة الاستعمال R+3 — أدرار</p>
<p style="font-size:15px;margin-top:10mm">Architecture · Structure en béton armé (fondations, planchers, poutres, poteaux, escaliers) · Note de calcul</p></div>
<table style="font-size:14px;width:100%"><tr><th style="width:22%">Parcelle</th><td class="l">10,25 m (façade Nord sur rue de 18,00 m) × 12,00 m ; mitoyens Est, Ouest et Sud</td></tr>
<tr><th>Programme</th><td class="l">RDC : 3 locaux commerciaux (h = 4,00 m) · étages +4,00 / +7,06 / +10,12 : un F3 et un F2 par niveau (h = 3,06 m) · terrasse accessible +13,18 · édicule +15,90 · porte-à-faux de 1,20 m sur la rue à +4,00</td></tr>
<tr><th>Système porteur</th><td class="l">Portiques en béton armé, planchers à poutrelles et entrevous polystyrène 16+5 / 20+5, semelles isolées et longrines</td></tr>
<tr><th>Règlements</th><td class="l">CBA 93 / BAEL 91 mod. 99 · DTR B.C 2.2 · RNV 2013 (DTR C 2.47) · RPA 99 version 2003 (Adrar : zone 0) · DTR BC 2.33.1</td></tr>
<tr><th>Indice · date</th><td class="l">Indice {IND} — {DATE} — {len(SHEETS)} pièces (voir bordereau G-01)</td></tr></table>
<table style="width:100%;font-size:13px"><tr><th>Maître d'ouvrage</th><th>Architecte</th><th>Ingénieur structure (visa et signature)</th><th>Organisme de contrôle (CTC)</th></tr>
<tr style="height:30mm"><td></td><td></td><td></td><td></td></tr></table>
<p class="warn" style="font-size:13px">Fondations calculées avec σ̄ sol = 2,0 bar (rapport géotechnique) ; aucune exécution avant signature de l'ingénieur structure agréé et visa du CTC.</p></div>"""
page("dossier_garde", garde)

# ------------------------------------------------------------------ G-01 bordereau
rows = [[c, l, t, IND, DATE] for c, n, t, l in SHEETS]
bord = (f'<div class="pg"><h2>G-01 — Bordereau des pièces</h2>{tab(["N°", "Lot", "Désignation", "Indice", "Date"], rows, (2,))}'
        f'<h2>Pièces écartées (ne pas utiliser sur chantier)</h2>{tab(["Pièce", "Objet", "Statut"], [list(x) for x in EXCLUS], (1, 2))}'
        '<h2>Tableau des indices</h2>' + tab(["Indice", "Date", "Objet"], [["A", "15/12/2026", "Première diffusion du dossier d'exécution : fondations rév. E (semelles isolées, longrines ≤ largeur des poteaux), "
        "charges PSE / brique, revue d'ensemble (Caquot minorée), renforts de poteaux à sections inchangées, escaliers STR-06 / STR-07, poutre plate PL"],
        ["B", "15/12/2026", "Poteaux 4C′ et 5C′ de la cage d'escalier du RDC supprimés aux étages (4C′ = poteau de palier arrêté sous PP à +2,00 ; 5C′ arrêté sous le chaînage à +4,00) ; "
        "descente de charges, modèle 3D, ferraillage des poteaux et semelles S10, S11, S12, S17 recalculés (S12 : 1,00 × 0,90) ; ARC-01, STR-01, STR-02, STR-03, STR-05, STR-06, N-01 modifiés"],
        ["C", "15/12/2026", "Semelle S10 (poteau 5C) portée de 1,05 × 2,40 à 1,05 × 2,50 : σ sol 150,0 → 144,9 kPa (marge de 3,4 % sur σ̄) ; STR-01 et N-01 modifiés"],
        ["D", "15/12/2026", "Rapport géotechnique : σ̄ = 2,0 bar. Toutes les semelles recalculées (STR-01 rév. F) à 0,97 σ̄ = 194 kPa, surcharge du dallage (5 kPa) comptée : "
         "béton des semelles 26,7 → 19,9 m³, σ max 193,4 kPa ; STR-01, STR-06, G-02 et N-01 modifiés"],
        ["E", "15/12/2026", "Revue des poteaux et des planchers : (1) poutres secondaires sens y NS / S / TS 30×40 entre poteaux et chaînages mitoyens portés à 30×40 (la poutre plate PL est supprimée), "
         "rives PR (patio) et RT (trémie) ajoutées, dessin de STR-03 corrigé (pas de poutre 4 / D – E dans la trémie) ; (2) poteaux : sections uniques 35×35 / 30×30 (les « 25×45 » des plans sont supprimés), "
         "l<sub>f</sub> = 0,7 l<sub>0</sub> dans les deux plans là où les poutres tiennent le poteau, tronçons renforcés 25 → 7, tout le RDC en 4HA14 ; (3) flèche B.6.5,2 complétée par le terme f<sub>ji</sub> : "
         "escaliers HA14 e = 15 → HA12 e = 15 (étages) et HA12 e = 15 → HA12 e = 20 (volée 1 RDC), poutrelles maintenues 2HA14 / 1HA16 (section minimale) ; "
         "(4) poutres vérifiées avec les moments de portique et le vent du modèle 3D : chapeaux de NB, NC, ND, NE, P1, P2, P3, P4 et CH augmentés, console 5HA20 → 4HA25 ; (5) semelles recalculées (STR-01 rév. G) : "
         "20,7 m³, σ max 194,0 kPa ; STR-01 à STR-07, G-02 et N-01 modifiés"],
        ["F", "15/12/2026", "Ossature classique (demande du maître d'ouvrage) : (1) tous les poteaux sont continus de la fondation à la terrasse : les poteaux de façade des étages, qui naissaient en about des consoles (file A), "
         "sont ramenés en file B dans le prolongement de ceux du RDC, et le poteau 2D est prolongé aux étages ; (2) la console unique 40×80 du +4,00 (M<sub>u</sub> ≈ 400 kN·m, 4HA25) est remplacée par des consoles C 30×40 de 1,20 à chaque niveau "
         f"({K.bstr(K.CONS['sup'])}, M<sub>u</sub> = {_fr(K.CONS['Mu'] * 1000, 0)} kN·m) ; planchers d'étage sur la trame du +4,00 (poutres PB / TB en file B, poutrelles A – B 1,20 et B – C 3,00) ; "
         "(3) P3 30×55 et T3 35×60 (portée 5,85 m) remplacées par des poutres 30×40 continues sur cinq appuis ; poutres secondaires S2 / TS2 prolongées jusqu'à D ; "
         f"(4) tronçons de poteaux renforcés {_NR_OLD} → {len(K.COL_RENF)} ; (5) semelles recalculées (STR-01 rév. H) : {_fr(_FD['VOL'], 1)} m³, σ max {_fr(_FD['SIGMAX'], 1)} kPa. "
         "Conséquence architecturale acceptée : poteaux 30×30 dans les chambres sur rue (file B, à 1,20 m de la façade) et dans le salon F3 (2D) ; ARC-01, ARC-03, STR-01 à STR-07, G-02 et N-01 modifiés"],
        ["G", "16/12/2026", "Logement F2 rendu conforme à l'art. 34 du décret exécutif n° 91-175 du 28 mai 1991 (pièce principale ≥ 10 m², plus petite dimension ≥ 2,70 m, plus grande ≤ 2 fois la plus petite) : le coin repas est intégré au séjour-cuisine (3,17 × 2,69 = 8,5 m² → 3,17 × 3,29 = 10,4 m²), cuisine linéaire de 3,24 m avec lave-linge ; dégagement 1,85 × 1,15 avec placard desservant la chambre et la salle d'eau ; salle d'eau F2 1,22 × 1,80 (douche, WC, lave-mains), gaine S1 inchangée. Ossature, réseaux et surface du F2 (26,2 m²) inchangés ; cloisons remesurées sur plan : charge équivalente 2,12 → 2,10 kN/m², calculs relancés (aucune section, aucun ferraillage ni aucune semelle modifiés ; σ max 193,9 → 193,6 kPa) ; ARC-01 et G-01 modifiés, valeurs mises à jour sur G-02, STR-01, STR-02, STR-04, STR-05 et N-01"],
        [IND, DATE, "Cuisine du F2 retournée contre le mur du puits (demande du maître d'ouvrage) : évier, plan de travail avec lave-linge, plaques et réfrigérateur alignés sur 2,45 m, évier sous une baie de 1,40 × 1,25 sur le puits (1,75 m² ≥ 10,4 / 8 = 1,30 m²) ; canapé-lit et table déplacés contre le mur du passage F3 ; plan de travail arrêté à 0,89 m de la porte palière F2 ; évier raccordé à la chute S1 (dévoiement ≈ 1,45 m à travers la cloison de la salle d'eau). Cloisons remesurées : 2,10 → 2,14 kN/m² ; calculs relancés : semelle S16 1,30 × 1,90 → 1,30 × 1,95 (N = 447 kN, ferraillage inchangé), aucune autre section ni aucun ferraillage modifiés ; σ max 193,1 kPa ; P3 : 0,85 M0 = 65,9 ≤ Mr = 66,3 kN·m ; ARC-01, STR-01 et G-01 modifiés, valeurs mises à jour sur G-02, STR-02, STR-04, STR-05 et N-01"]], (2,)) +
        '<p>Convention des plans : repère x = 0 au mitoyen Ouest, y = 0 à l\'alignement RDC (façade Nord), y croissant vers le Sud. Les vues en plan sont dessinées Est à gauche, rue en bas. '
        'Axes : files 1 à 5 (x = 0 ; 3,00 ; 5,85 ; 8,70 ; 10,25) et A à E (y = −1,20 ; 0 ; 3,00 ; 7,74 ; 12,00). Cotes en mètres, niveaux finis. Les cotes priment sur les mesures au plan.</p></div>')
page("dossier_bordereau", bord)

# ------------------------------------------------------------------ G-02 notice générale
fr1, fr2, fe_ = K.ESC_FER["RDC1"], K.ESC_FER["RDC"], K.ESC_FER["ET"]
notice = f"""<div class="pg"><h2>G-02 — Notice générale</h2><div class="cols">
<div><h3>1. Règlements et documents de référence</h3><ul>
<li>CBA 93 (DTR B.C 2.41) / BAEL 91 modifié 99 : calcul aux états limites du béton armé.</li>
<li>DTR B.C 2.2 : charges permanentes et charges d'exploitation.</li>
<li>RNV 2013 (DTR C 2.47) : action du vent ; Adrar retenue en zone II (q<sub>réf</sub> = 435 N/m²), catégorie de terrain III.</li>
<li>RPA 99 version 2003 : la wilaya d'Adrar est en zone 0 ; pas de calcul sismique, chaînages maintenus dans les deux directions.</li>
<li>DTR BC 2.33.1 : fondations superficielles.</li></ul></div>
<div><h3>2. Matériaux</h3><ul>
<li>Béton : f<sub>c28</sub> = 25 MPa, dosage 350 kg/m³ ; f<sub>t28</sub> = 2,1 MPa ; f<sub>bu</sub> = 14,2 MPa. Ciment résistant aux sulfates en fondation si le rapport de sol le demande.</li>
<li>Béton de propreté : 150 kg/m³, épaisseur 10 cm sous semelles et longrines.</li>
<li>Aciers : HA FeE400 (f<sub>su</sub> = 348 MPa) ; treillis soudé TS Ø5 maille 150 × 150 (fe 500) en dalle de compression.</li>
<li>Enrobages : 5 cm (fondations), 3 cm (poutres et poteaux), 2,5 cm (escaliers), 2 cm (dalles).</li>
<li>Fissuration peu préjudiciable en superstructure, préjudiciable en fondation (σ<sub>s</sub> = {f(K.sig_s_FP, 1)} MPa).</li></ul></div>
<div><h3>3. Charges (DTR B.C 2.2)</h3>{tab(["Élément", "G (kN/m²)", "Q (kN/m²)"], [
["Plancher courant 16+5 (entrevous PSE, revêtement, plâtre, cloisons brique mesurées)", f(K.G_ET16), f(K.Q_HAB)],
["Plancher courant 20+5", f(K.G_ET20), f(K.Q_HAB)],
["Terrasse accessible 16+5 (forme de pente, étanchéité, isolant, protection)", f(K.G_TER16), f(K.Q_TER)],
["Dalle pleine du patio 15 cm", f(K.G_DP), f(K.Q_TER)],
["Escalier RDC : volée 1 (18 cm) / volée 2 (15 cm) / palier", f"{f(K.GV_RDC1)} / {f(K.GV_RDC)} / {f(K.G_palier(0.18))}", f(K.Q_ESC)],
["Escalier d'étage : volée / palier (18 cm)", f"{f(K.GV_ET)} / {f(K.G_palier(0.18))}", f(K.Q_ESC)]], (0,))}
<p>Façade en brique creuse 15 cm enduite : {f(K.W_FAC)} kN/ml (ouvertures déduites). Cloisons en brique 10 et 15 cm mesurées sur plan : {f(K.CLOIS)} kN/m² répartis
(poids &gt; 2,5 kN/ml, donc pas le forfait de 1 kN/m²). Acrotère en béton armé de 12 cm, h = 1,20 m. Réservoirs en terrasse : 60 kN sur T3.</p></div>
<div><h3>4. Sol et fondations</h3><ul>
<li>Contrainte admissible : σ̄ = 2,0 bar (0,20 MPa), selon le rapport géotechnique, au niveau d'assise −1,10 / −1,20. Semelles dimensionnées à 0,97 σ̄ = 194 kPa, poids de la semelle, des terres et du dallage, ainsi que la surcharge du dallage (5 kPa), compris. Les autres prescriptions du rapport (assise, tassements, agressivité, ciment) s'appliquent.</li>
<li>Fond de fouille à −1,20 m ; semelles isolées sous tous les poteaux, débordant sous la rue et chez le voisin Sud avec accord écrit ; longrines de redressement et de liaison de largeur ≤ celle des poteaux.</li>
<li>Béton de fondation : {_fr(_FD['VOL'], 1)} m³ (semelles) et {_fr(_FD['VOL_LR'], 1)} m³ (longrines de redressement). Contrainte maximale calculée : {_fr(_FD['SIGMAX'], 1)} kPa.</li></ul></div>
<div><h3>5. Méthodes de calcul</h3><ul>
<li>Poutres continues et poutrelles : méthode de Caquot minorée (BAEL annexe E.2), la méthode forfaitaire étant inapplicable (portées voisines hors du rapport 0,8 à 1,25).</li>
<li>Flèches : BAEL B.6.5,2, flèche nuisible Δf<sub>t</sub> = f<sub>gv</sub> − f<sub>ji</sub> + f<sub>pi</sub> − f<sub>gi</sub> (inerties fissurées I<sub>fi</sub> / I<sub>fv</sub>), admissible L/500.</li>
<li>Ossature classique : tous les poteaux continus de la fondation à la terrasse ; portiques dans les deux directions (poutres x ; poutres secondaires NS / S / TS et chaînages CH 30×40 en y) ; porte-à-faux de 1,20 sur rue porté à chaque niveau par des consoles C 30×40. Modèle 3D avec diaphragme rigide, vent RNV 2013, effet P-Δ.</li><li>Poteaux : flexion composée déviée avec excentricités additionnelles e<sub>a</sub> et e<sub>2</sub> (BAEL A.4.3 / A.4.4), l<sub>f</sub> = 0,7 l<sub>0</sub> quand les poutres des deux plans sont au moins aussi raides que le poteau (B.8.3,31).</li><li>Poutres : Caquot pour la gravité, augmentée des moments de portique et du vent tirés du modèle 3D (1,35 G + 1,0 Q + 1,5 W) ; inversion des moments sur appui reprise par les aciers inférieurs filants.</li>
<li>Escaliers : dalles brisées sur appuis simples, M<sub>t</sub> = 0,85 M<sub>0</sub>, M<sub>a</sub> = 0,5 M<sub>0</sub>, charges par segments en projection horizontale.</li>
<li>Poutres palières : flexion, effort tranchant et torsion (BAEL A.5.4).</li></ul></div>
<div><h3>6. Dispositions constructives</h3><ul>
<li>Recouvrements et ancrages droits : 40 Φ ; crochets normalisés aux ancrages d'extrémité dans les poutres de rive et les poteaux.</li>
<li>Cadres resserrés à 10 cm sur 0,50 m depuis chaque nu d'appui (poutres) et dans les zones de recouvrement (poteaux).</li>
<li>Poteaux renforcés (STR-05) : barres filantes sur toute la hauteur du tronçon, cadre et losange HA8.</li>
<li>Escaliers : aux plis rentrants, les barres inférieures se croisent et ne suivent jamais l'angle (STR-06 / STR-07).</li>
<li>Réservations (gaines, EU / EV / EP, trémies) à repérer sur ARC-01 et ARC-04 avant bétonnage ; aucun percement a posteriori dans les poutres et poteaux sans accord de l'ingénieur.</li></ul></div>
<div><h3>7. Bétonnage par temps chaud (climat d'Adrar)</h3><ul>
<li>Bétonner aux heures fraîches ; humidifier coffrages et supports ; protéger le béton frais du soleil et du vent.</li>
<li>Cure humide continue d'au moins 7 jours (arrosage, toile humide ou produit de cure).</li>
<li>Vibration systématique ; reprises de bétonnage aux emplacements approuvés par l'ingénieur.</li>
<li>Étaiement des planchers et des escaliers maintenu jusqu'à ce que le béton atteigne la résistance requise, à valider par l'ingénieur (ordre de grandeur : 21 à 28 jours).</li></ul></div>
<div><h3>8. Réserves</h3><ul>
<li>Rapport géotechnique reçu (σ̄ = 2,0 bar) : vérifier à l'ouverture des fouilles que le sol d'assise correspond à celui du rapport (réception du fond de fouille par le géotechnicien ou le CTC).</li>
<li>Vent : valeur de q<sub>réf</sub> à confirmer sur le texte officiel du RNV 2013.</li>
<li>Accord écrit du voisin Sud et autorisation de voirie pour les débords de semelles.</li>
<li>Dossier à signer par l'ingénieur structure agréé et à viser par le CTC.</li></ul></div>
</div></div>"""
page("dossier_notice", notice)

# ------------------------------------------------------------------ N-01 note de calcul (à partir des résultats de revue_structure.py)
R = RV.RES
def okc(b): return '<span class="ok">OK</span>' if b else '<span class="warn">NON</span>'
pr = [[r["nom"], r["niv"], r["sec"], " / ".join(f(x) for x in r["portees"]), f(r["Mt"], 1), f"{r['inf']} ({f(r['Mri'], 1)})", f(r["Ma"], 1), f"{r['sup']} ({f(r['Mrs'], 1)})",
       f(max(r["sbt"], r["sba"]), 1), f(r["tau"]), "cond. OK" if r["fl_cond"] else f"{f(r['ft']*1000, 1)} / {f(r['adm']*1000, 1)}", okc(r["ok"])] for r in R["poutres"]]
pl = [[r["nom"], r["travee"], f(r["L"]), f(r["Mt"]), f(r["Mri"]), f(r["Ma"]), f(r["Mrs"]), f(r["tau"]), "cond. OK" if r["fl_cond"] else f"{f(r['ft']*1000, 1)} / {f(r['adm']*1000, 1)}", okc(r["ok"])] for r in R["poutrelles"]]
au = [[r["el"], r["besoin"].replace(".", ","), r["fourni"], okc(r["ok"])] for r in R["autres"]]
es = [[r["nom"], int(round(r["e"]*100)), f"{f(r['Gv'])} / {f(r['Gp'])}", f(r["L"]), f(r["Mt"], 1), f(r["Mrt"], 1), f(r["Ma"], 1), f(r["Mra"], 1), f(r["tau"]),
       "cond. OK" if r["ft"] is None else f"{f(r['ft']*1000, 1)} / {f(r['adm']*1000, 1)}", f(r["blondel"]*100, 1), okc(r["ok"])] for r in R["escaliers"]]
co = [[c[0], c[1], c[2], c[3], f(c[4]), f(c[5]), okc(c[5] <= 1)] for c in K.COL_RENF]
nok = sum(not r["ok"] for k in R for r in R[k])
note = (f'<div class="pg"><h2>N-01 — Note de calcul : synthèse des vérifications (BAEL 91 mod. 99 / CBA 93)</h2>'
        f'<p>Résultats produits par <code>revue_structure.py</code> et <code>poteaux_verif.py</code> sur le ferraillage des planches STR-04 à STR-07 ; '
        f'éléments non conformes : <b>{nok}</b>. Moments en kN·m (par ml pour les dalles), contraintes en MPa, flèches en mm (calculée / admissible).</p>'
        '<h3>1. Poutres et chaînages (Caquot minorée + moments de portique et vent du modèle 3D ; M résistant entre parenthèses)</h3>'
        + tab(["Rep.", "Niveau", "b×h", "Travées (m)", "Mt ELU", "Inférieur", "Ma ELU", "Supérieur", "σbc ELS", "τu", "Flèche", "Bilan"], pr) +
        '<h3>2. Poutrelles (section en T, b = 65, b0 = 12, h0 = 5)</h3>'
        + tab(["Ligne", "Travée", "L (m)", "Mt ELU", f"M rés. {K.bstr(K.POUT_FER['inf'])}", "Ma ELU", f"M rés. {K.bstr(K.POUT_FER['sup'])}", "τu", "Flèche", "Bilan"], pl) +
        '</div><div class="pg"><h3>3. Console, dalles, acrotère, poutres palières</h3>' + tab(["Élément", "Sollicitations", "Ferraillage", "Bilan"], au, (0, 1, 2)) +
        '<h3>4. Escaliers</h3>' + tab(["Élément", "e (cm)", "G volée / palier", "Portée (m)", "Mt ELU", "M rés. travée", "Ma ELU", "M rés. appui", "τu", "Flèche", "2h + g (cm)", "Bilan"], es) +
        '<h3>5. Poteaux renforcés (sections conservées) — ratio sollicitation / résistance, enveloppe avec vent (poteaux_ferraillage.py)</h3>'
        + tab(["Poteau", "Tronçon", "Section", "Ferraillage", "Ratio avec 4HA14", "Ratio retenu", "Bilan"], co) +
        f'<p>{len(K.COL_ALL) - 1} tronçons de poteaux du portique vérifiés sous toutes les combinaisons (ELU, ELU + vent, 1,35 G + 1,5 W + Q, G + 1,5 W), plus le poteau de palier 4C′ '
        f'(±0,00 → +2,00, hors portique : 4HA14, ratio {_fr(_PAL["r"], 2)}) ; les {len(K.COL_ALL) - len(K.COL_RENF)} tronçons non cités restent à 4HA14 (ratio ≤ 0,97). '
        f'Les poteaux 4C′ et 5C′ de la cage d\'escalier du RDC ne se prolongent pas aux étages (4C′ arrêté sous PP à +2,00, 5C′ sous le chaînage à +4,00). '
        f'Déplacement en tête sous vent N-S : {_fr(_DR * 1000, 1)} mm, soit H/{int(13.78 / _DR / 10) * 10}.</p>'
        '<h3>6. Fondations</h3><p>σ̄ = 2,0 bar (rapport géotechnique), semelles dimensionnées à 0,97 σ̄ = 194 kPa, surcharge du dallage 5 kPa comprise. '
        'Vérifications détaillées sur STR-01 rév. H (flexion des consoles à 0,35 b, effort tranchant τu ≤ 1,17 MPa, poinçonnement, '
        f'modèle de Winkler K = 40 MN/m³, longrines de redressement). Volume de béton des semelles {_fr(_FD["VOL"], 1)} m³ ; σ max {_fr(_FD["SIGMAX"], 1)} kPa ≤ 194 kPa.</p></div>')
page("dossier_note", note)
json.dump([list(s) for s in SHEETS], open(OUT + "dossier_sheets.json", "w"), ensure_ascii=False)
print("ok", nok)
