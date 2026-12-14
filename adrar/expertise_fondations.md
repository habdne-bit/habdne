# Expertise indépendante des fondations — immeuble R+3, Adrar

**Objet** : contrôle de la descente de charges et des 23 semelles isolées de STR-01 rév. D (`semelles.py`), avec optimisation des hauteurs.
**Référentiels** : CBA 93 / BAEL 91 mod. 99 (ELU, ELS en fissuration préjudiciable), DTR B.C 2.2 (charges), DTR B.C 2.33.1 (fondations superficielles), DTU 13.12 (règles de calcul des fondations superficielles, 1988) comme document d'application. Adrar est en zone 0 : le RPA 99/2003 ne s'applique pas et aucune action sismique n'est prise en compte.
**Scripts** (nouveaux, aucun fichier existant modifié) :
- `expert_frame.py` : modèle 3D du portique gravitaire (PyNiteFEA 3.3) et comparaison avec la descente.
- `expert_semelles.py` : vérification et optimisation des semelles, longrines de redressement, plaques sur sol de Winkler, audit des charges.

---

## 1. Hypothèses

| Donnée | Valeur retenue | Origine |
|---|---|---|
| Béton / acier | fc28 = 25 MPa, ft28 = 2,1 MPa, FeE400 ; fbu = 14,17 MPa, fsu = 348 MPa | strcalc |
| Fissuration (fondations) | préjudiciable : σ̄s = 201,6 MPa, σ̄bc = 0,6 fc28 = 15 MPa | BAEL A.4.5,33 et A.4.5,2 |
| Sol | σ̄ = 1,5 bar = 150 kPa (donnée du maître d'ouvrage, **sans rapport géotechnique**) | MO |
| Calage | fond de fouille −1,20 ; béton de propreté 10 cm ; sous-face des semelles −1,10 ; remblai jusqu'à −0,15 ; dallage 10 cm | semelles.py |
| Surcharge des terres | q0(h) = 25 h + 18 (0,95 − h) + 2,2 kPa, ajoutée à la pression | semelles.py |
| Charges | descente `semiso.N` : murs mitoyens simples 1,50 kN/m², poteau RDC 4,60 m, ΣNser = 7,27 MN | semiso.py |
| Enrobage | 5 cm. d = h − 0,06 (lit inférieur) et h − 0,078 (lit supérieur) | expertise (rév. D : d = h − 0,05) |
| Ancrage droit | ls = 35,3 Φ (ψs = 1,5, τsu = 0,6 ψs² ft28) | BAEL A.6.1,23 |

---

## 2. Modèle 3D (tâche 1)

### 2.1 Description
- **Logiciel** : PyNiteFEA 3.3 (PyPI), éléments poutres 3D à 12 ddl. Unités : kN et m. Eij = 11 000 · 25^(1/3) = 32 164 MPa, ν = 0,2. Rigidité de torsion des poutres réduite à 10 % (béton fissuré).
- **Poteaux** : 23 poteaux RDC 35×35, de l'arase −0,60 à +4,00 ; poteaux d'étage 30×30 de +4,00 à +13,18 (files A sur about de console, C, D sauf 2D, E, 4C′, 5C′, 4′E). Le poids propre est appliqué comme charge répartie sur les barres.
- **Poutres (sens x)** : NA–NE à +4,00, P1–P4 à +7,06 et +10,12, T1–T4 à +13,18, avec les sections de strcalc (30×40 ; P3 30×55 ; T3 35×60).
- **Consoles** : 40×70 en porte-à-faux (1,20 m) et 40×80 en contrepoids B→C (3,00 m), encastrées sur les poteaux B et C. Elles portent les poteaux de façade de la file A. Le bras de levier n'est pas imposé : il résulte de la rigidité du système.
- **Chaînages** 30×30 des files 1 et 5 à chaque niveau, chargés par les murs mitoyens. J'ai ajouté une poutre palière C′ 30×30 entre 4C′ et 5C′, non chargée, parce que les poteaux C′ des étages ne sont tenus par aucune poutre dans la descente. C'est une hypothèse de l'expert.
- **Appuis** : encastrés à −0,60 (variante articulée testée).
- **Cas de charge** : G et Q séparés. Les charges appliquées directement aux semelles dans la descente (escalier RDC, murs RDC sur longrines) sont ajoutées à l'identique.

### 2.2 Jeux de charges et variantes
- **EF-A, « mêmes charges »** : poutres chargées exactement par les charges linéiques de la descente (`B_[…]["G"/"Q"]`, coefficient 1,10 et réservoirs compris). Contrôle d'équilibre : ΣG = 6 359,3 kN et ΣQ = 910,2 kN, identiques à la descente. L'écart EF/descente mesure donc uniquement la **répartition**.
- **EF-B, « charges physiques »** : les poutrelles sont calculées comme poutres continues élastiques (pas de ×1,10), avec 16+4 ou 20+5 selon la travée et des réservoirs de 60 kN sur la seule travée 0–5,85 de T3.
- **Élastique** : toutes les charges sont appliquées sur la structure complète.
- **Phasé** : G est appliquée niveau par niveau sur la structure construite jusqu'à ce niveau, ce qui représente le phasage de construction ; Q est appliquée sur la structure complète.
- **Poteaux indéformables** : borne haute des effets de continuité (poutres continues sur appuis rigides).

### 2.3 Comparaison des réactions (Nser = G + Q, kN)

| Poteau | (x ; y) | Descente G+Q (kN) | EF-A élastique | Δ | EF-A phasé | Δ | EF-A poteaux indéf. | Δ | EF-B phasé (charges physiques) | Δ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1B | (0 ; 0) | 347 | 343 | -1.1 % | 330 | -4.7 % | 329 | -5.0 % | 301 | -13.3 % |
| 2B | (3 ; 0) | 458 | 444 | -2.9 % | 457 | -0.1 % | 455 | -0.6 % | 402 | -12.2 % |
| 3B | (5.85 ; 0) | 448 | 433 | -3.3 % | 441 | -1.4 % | 440 | -1.7 % | 387 | -13.6 % |
| 4B | (8.7 ; 0) | 361 | 337 | -6.5 % | 345 | -4.3 % | 343 | -4.9 % | 307 | -14.8 % |
| 5B | (10.25 ; 0) | 250 | 266 | +6.4 % | 251 | +0.5 % | 253 | +1.3 % | 232 | -7.1 % |
| 1C | (0 ; 3) | 332 | 339 | +2.2 % | 333 | +0.4 % | 322 | -2.8 % | 333 | +0.5 % |
| 2C | (3 ; 3) | 390 | 412 | +5.8 % | 417 | +6.9 % | 426 | +9.3 % | 416 | +6.7 % |
| 3C | (5.85 ; 3) | 380 | 395 | +3.7 % | 393 | +3.2 % | 389 | +2.4 % | 393 | +3.2 % |
| 4C | (8.7 ; 3) | 314 | 311 | -0.7 % | 320 | +1.9 % | 355 | +13.1 % | 318 | +1.4 % |
| 5C | (10.25 ; 3) | 210 | 203 | -3.0 % | 200 | -4.7 % | 187 | -10.7 % | 201 | -4.1 % |
| 4C' | (8.7 ; 4.77) | 47 | 61 | +30.0 % | 55 | +17.6 % | 40 | -14.9 % | 55 | +17.1 % |
| 5C' | (10.25 ; 4.77) | 121 | 131 | +8.7 % | 126 | +4.1 % | 117 | -3.0 % | 126 | +3.9 % |
| 1D | (0 ; 7.74) | 631 | 591 | -6.4 % | 582 | -7.8 % | 588 | -6.9 % | 577 | -8.7 % |
| 2D | (3 ; 7.74) | 127 | 152 | +19.7 % | 154 | +21.0 % | 131 | +3.0 % | 154 | +21.5 % |
| 3D | (5.85 ; 7.74) | 737 | 776 | +5.2 % | 809 | +9.6 % | 896 | +21.5 % | 782 | +6.0 % |
| 4D | (8.7 ; 7.74) | 454 | 427 | -5.9 % | 416 | -8.3 % | 329 | -27.6 % | 396 | -12.8 % |
| 5D | (10.25 ; 7.74) | 317 | 300 | -5.5 % | 298 | -6.1 % | 332 | +4.7 % | 286 | -9.9 % |
| 1E | (0 ; 12) | 242 | 239 | -1.2 % | 231 | -4.5 % | 220 | -8.9 % | 211 | -12.6 % |
| 2E | (3 ; 12) | 309 | 315 | +2.1 % | 324 | +4.8 % | 331 | +7.2 % | 281 | -9.1 % |
| 3E | (5.85 ; 12) | 250 | 249 | -0.4 % | 251 | +0.2 % | 255 | +2.0 % | 219 | -12.6 % |
| 4'E | (7.6 ; 12) | 191 | 186 | -2.7 % | 182 | -4.8 % | 170 | -10.9 % | 161 | -15.5 % |
| 4E | (8.7 ; 12) | 159 | 173 | +9.1 % | 172 | +8.2 % | 171 | +7.3 % | 154 | -3.0 % |
| 5E | (10.25 ; 12) | 196 | 184 | -6.1 % | 184 | -6.2 % | 190 | -3.0 % | 173 | -11.8 % |
| **Σ** | | **7269** | **7269** | -0.0 % | **7269** | +0.0 % | **7269** | +0.0 % | **6864** | -5.6 % |

Avec des appuis articulés, les réactions s'écartent de moins de 0,5 % du cas encastré. Avec l'inertie des poutres divisée par deux (fissuration), l'écart est inférieur ou égal à 4 %, sauf pour 2D (−7 %) et 4C′ (−11 %).

### 2.4 Interprétation
1. **ΣN** : à charges identiques, le modèle retrouve ΣN = 7,27 MN. La descente est donc équilibrée et sans oubli ni double compte global. Avec des charges « physiques » (EF-B), ΣN = 6,86 MN, soit −5,6 % ; l'origine de cet écart est détaillée au § 5.
2. **Continuité des poutres à travées inégales** : c'est l'écart le plus significatif. P3 et T3 (5,85 / 2,85 / 1,55) et ND (3,00 / 2,85 / 2,85 / 1,55) ont des rapports de portées successives atteignant 2,05. Ils sortent donc du domaine de la méthode forfaitaire (0,8 à 1,25 ; BAEL B.6.2,21), et la majoration forfaitaire de 10 % des réactions (BAEL B.8.1,1 ; numéro d'article à vérifier dans l'édition utilisée) n'est pas représentative ici.
   - **3D** reçoit +5 % (élastique), +10 % (phasé) et jusqu'à +21 % (poteaux indéformables).
   - **4D** est allégé de 6 à 28 %.
   - **2D**, poteau RDC seul sous ND, reçoit +20 % (+27 kN), car les poteaux voisins 1D et 3D, très chargés, se raccourcissent davantage.
3. **Effet console** : le levier R_B = P(1 + a/L) et R_C = −P·a/L est globalement confirmé, mais un peu atténué. Les poteaux RDC de la file B reprennent une part du moment d'encastrement de la console. Sur la file B, ΣN passe de 1 863 kN (descente) à 1 823 kN (EF, −2 %). Sur la file C, il passe de 1 625 à 1 660 kN (+2 %).
4. **4C′ et 5C′** : +30 % sur 4C′ mais seulement +14 kN en valeur absolue. Ce résultat dépend de mon hypothèse de poutre palière C′. Pour 5C′, le surplus de +5 à +10 kN vient de la continuité du chaînage de la file 5 (travées 1,77 / 2,97).

**Charge de calcul retenue pour les semelles** : pour chaque poteau, le maximum de quatre valeurs : descente, EF-A élastique encastré, EF-A élastique articulé, EF-A phasé. La borne « poteaux indéformables » n'est retenue que pour 3D, au moyen d'un agrandissement préventif de sa semelle (§ 4).

---

## 3. Base réglementaire : semelle rigide (bielles) ou semelle flexible (moments)

1. **La condition d ≥ (B − b)/4 n'est pas une exigence générale de résistance.** C'est la condition d'application de la **méthode des bielles**, c'est-à-dire de la semelle dite « rigide ». Le DTU 13.12 et les cours d'application algériens la formulent ainsi : (B − b)/4 ≤ d ≤ (B − b), avec sol entièrement comprimé (e ≤ B/6). Quand cette condition n'est pas respectée, la semelle se calcule en flexion par la **méthode des moments (consoles)** : moment dans la section S1 située à **0,35 b de l'axe du poteau** (0,15 b à l'intérieur du nu), armatures calculées à l'ELU et à l'ELS. C'est la même méthode que pour les semelles à charge excentrée (e > B/24) dans le DTU 13.12.
   - **Réserve** : je n'ai pas pu vérifier l'article exact du DTR B.C 2.33.1 qui reprend ces règles, ni le contenu détaillé de la partie B.9 du BAEL citée par les cours. Je ne donne donc pas de numéro d'article pour ces deux textes.
   - **Ce qui est sûr** : aucun texte consulté n'interdit une semelle flexible justifiée en flexion, à l'effort tranchant et au poinçonnement.
2. **Justifications appliquées à chaque semelle flexible** :
   - flexion ELU (μ < μl = 0,392) et ELS FP exacte (section fissurée, n = 15 ; σs ≤ 201,6 MPa ; σbc ≤ 15 MPa) en S1 ;
   - pression nette p = R/A, le poids de la semelle et des terres ne la faisant pas fléchir ;
   - non-fragilité (0,23 b d ft28/fe) et minimum de dalle 0,08 % ;
   - effort tranchant **sans armatures transversales** : τu = Vu/(b d) ≤ 0,07 fc28/γb = 1,167 MPa (BAEL A.5.2,2), avec Vu calculé **au nu** du poteau ou de la longrine, ce qui est plus défavorable que la section à h/2 ; bétonnage sans reprise dans l'épaisseur ;
   - poinçonnement BAEL A.5.2,42 : Qu ≤ 0,045 uc h fc28/γb. uc est pris au feuillet moyen, et Qu est diminué de la réaction du sol sous (a + h)(b + h). La déduction sous (a + 2h)(b + 2h), plus favorable, n'est pas utilisée. Pour les poteaux en rive, le contour est pris sur 3 côtés ;
   - ancrage : ls = 35,3 Φ comparée à la longueur disponible au-delà de S1. Quand elle est insuffisante, des crochets sont prévus (« crochets » dans le tableau) ;
   - espacement 10 à 20 cm, Φ ≤ 20 mm.
3. **Semelles excentrées avec longrine de redressement.** La flexion dans le sens x (perpendiculaire au mitoyen) est reprise par l'ensemble poteau + longrine + semelle : c'est le moment N·e pour lequel la longrine est justement dimensionnée. La semelle travaille donc **en console de part et d'autre de la longrine, dans le sens y**, avec la section S1 à 0,35·b_longrine de l'axe. Dans le sens x, il ne faut que des armatures de répartition (≥ 1/4 des armatures principales par mètre, et ≥ 0,08 %).
   - La rév. D imposait à la fois d ≥ (Bx − a)/2 et d ≥ (By − b)/4. Pour 1D et 5D, c'est **(By − b)/4 = 0,86 m** qui gouvernait h = 0,95, à cause de semelles très allongées le long du mitoyen (By = 3,80 et 3,85). En flexion, cette condition disparaît.
4. **Hypothèse de pression uniforme et raideur.** Une semelle plus mince est plus souple. J'ai donc vérifié par des plaques de Mindlin sur sol de Winkler (§ 4.3). En complément, j'impose un **critère de raideur qui relève de mon jugement d'ingénieur et non d'une règle de code** : p_max ≤ 1,20 p_moy pour K = 40 MN/m³. Ce critère ne modifie que 1D (0,55 → 0,60) et 5D (0,45 → 0,55).
5. **Hauteur minimale pratique : 0,40 m**, retenue pour toutes les semelles. Elle permet :
   - l'ancrage des attentes HA14 des poteaux en compression (longueur droite ≈ 0,32 m ≥ 0,6 ls ≈ 0,30 m) ;
   - le respect du piédroit (≥ 6Φ + 6 cm).

   Plusieurs semelles passeraient le calcul à 0,30–0,35 m, mais je ne le recommande pas.

---

## 4. Semelles : vérification et proposition (tâche 2)

### 4.1 Tableau semelle par semelle
Légende :
- « exc. » : semelle excentrée au mitoyen avec longrine de redressement ; R = N·l/(l − e).
- « * » : dimension en plan modifiée.
- σ : contrainte avec q0(h) et 50 % de l'allègement des longrines (même règle que la rév. D).
- Barres : nappe parallèle à x (répartie sur By) et nappe parallèle à y (répartie sur Bx), avec la section requise → la section fournie.

| Semelle | Ns calc. (kN) [source] | R (kN) | Rév. D : Bx×By × h | Proposé : Bx×By × h | d (m) | Nappe // x | Nappe // y | τu max (MPa) | Qu/Qlim | σ (kPa) | p max/p moy (K=40) |
|---|---|---:|---|---|---:|---|---|---:|---:|---:|---:|
| 1B (exc.) | 347 [descente] | 435 | 1.50×2.35 × 0.65 | 1.50×2.35 × **0.40** | 0.34 | 12 HA10 e=20 (7.5→9.4 cm²) [répart.] | 8 HA16 e=20 (15.9→16.1 cm²) | 0.48 | 0.73 | 145.6 | 1.04 |
| 2B | 458 [descente] | 458 | 1.85×1.85 × 0.45 | 1.85×1.85 × **0.40** | 0.34 | 12 HA12 e=15 (12.5→13.6 cm²) | 12 HA12 e=15 (13.3→13.6 cm²) | 0.43 | 0.58 | 142.9 | 1.07 |
| 3B | 448 [descente] | 448 | 1.90×1.90 × 0.45 | 1.90×1.90 × **0.40** | 0.34 | 13 HA12 e=15 (12.7→14.7 cm²) | 13 HA12 e=15 (13.4→14.7 cm²) | 0.41 | 0.57 | 146.1 | 1.07 |
| 4B | 361 [descente] | 361 | 1.30×2.05 × 0.50 | 1.30×2.05 × **0.40** | 0.34 | 12 HA10 e=17.5 (8.0→9.4 cm²) | 9 HA14 e=15 (11.4→13.9 cm²) | 0.46 | 0.43 | 147.7 | 1.05 |
| 5B (exc.) | 266 [EF art.] | 318 | 0.80×3.00 × 0.75 | 0.80×3.15 * × **0.40** | 0.34 | 16 HA12 e=20 (17.8→18.1 cm²) [répart.] | 6 HA20 e=12.5 (18.1→18.9 cm²) | 0.72 | 0.53 | 148.5 | 1.15 |
| 1C (exc.) | 339 [EF él.] | 425 | 1.50×2.25 × 0.65 | 1.50×2.25 × **0.40** | 0.34 | 11 HA10 e=20 (7.2→8.6 cm²) [répart.] | 10 HA14 e=15 (14.6→15.4 cm²) | 0.47 | 0.71 | 148.1 | 1.04 |
| 2C | 417 [EF phasé] | 417 | 1.65×1.65 × 0.40 | 1.75×1.75 * × **0.40** | 0.34 | 14 HA10 e=12.5 (10.6→11.0 cm²) | 10 HA12 e=17.5 (11.2→11.3 cm²) | 0.41 | 0.52 | 144.0 | 1.05 |
| 3C | 395 [EF él.] | 395 | 1.75×1.75 × 0.40 | 1.80×1.80 * × **0.40** | 0.34 | 14 HA10 e=12.5 (10.4→11.0 cm²) | 14 HA10 e=12.5 (11.0→11.0 cm²) | 0.38 | 0.50 | 143.9 | 1.06 |
| 4C | 320 [EF phasé] | 320 | 0.95×2.40 × 0.60 | 0.95×2.40 × **0.40** | 0.34 | 12 HA10 e=20 (9.3→9.4 cm²) crochets | 9 HA14 e=10 (12.5→13.9 cm²) | 0.58 | 0.37 | 146.6 | 1.08 |
| 5C (exc.) | 210 [descente] | 281 | 0.95×2.25 × 0.55 | 1.05×2.15 * × **0.40** | 0.34 | 11 HA10 e=20 (6.9→8.6 cm²) [répart.] | 5 HA16 e=20 (9.8→10.1 cm²) | 0.46 | 0.39 | 146.6 | 1.04 |
| 4C' | 61 [EF él.] | 61 | 0.70×0.70 × 0.40 | 0.70×0.70 × **0.40** | 0.34 | 4 HA10 e=20 (2.9→3.1 cm²) crochets | 4 HA10 e=20 (2.7→3.1 cm²) crochets | 0.09 | 0.00 | 105.3 | 1.00 |
| 5C' (exc.) | 131 [EF él.] | 172 | 1.00×1.25 × 0.40 | 1.00×1.35 * × **0.40** | 0.34 | 7 HA10 e=20 (4.3→5.5 cm²) [répart.] | 6 HA10 e=17.5 (4.1→4.7 cm²) | 0.27 | 0.19 | 149.5 | 1.01 |
| 1D (exc.) | 631 [descente] | 703 | 1.50×3.80 × 0.95 | 1.50×3.80 × **0.60** | 0.54 | 25 HA10 e=15 (18.4→19.6 cm²) [répart.] | 15 HA16 e=10 (29.0→30.2 cm²) | 0.53 | 0.75 | 146.8 | 1.12 |
| 2D | 154 [EF phasé] | 154 | 1.00×1.00 × 0.40 | 1.10×1.10 * × **0.40** | 0.34 | 6 HA10 e=20 (4.5→4.7 cm²) | 6 HA10 e=20 (4.3→4.7 cm²) | 0.20 | 0.13 | 149.2 | 1.01 |
| 3D | 809 [EF phasé] | 809 | 2.40×2.40 × 0.60 | 2.60×2.60 * × **0.45** | 0.39 | 15 HA16 e=17.5 (30.0→30.2 cm²) | 21 HA14 e=12.5 (31.6→32.3 cm²) | 0.50 | 0.93 | 136.8 | 1.17 |
| 4D | 454 [descente] | 454 | 1.30×2.60 × 0.65 | 1.30×2.60 × **0.40** | 0.34 | 13 HA10 e=20 (10.1→10.2 cm²) | 13 HA14 e=10 (19.7→20.0 cm²) | 0.61 | 0.58 | 147.2 | 1.11 |
| 5D (exc.) | 317 [descente] | 380 | 0.80×3.85 × 0.95 | 0.80×3.85 × **0.55** | 0.49 | 31 HA10 e=12.5 (22.2→24.3 cm²) [répart.] | 6 HA20 e=12.5 (18.4→18.9 cm²) | 0.61 | 0.38 | 146.4 | 1.17 |
| 1E (exc.) | 242 [descente] | 304 | 1.50×1.65 × 0.65 | 1.50×1.65 × **0.40** | 0.34 | 8 HA10 e=20 (5.3→6.3 cm²) [répart.] | 9 HA10 e=17.5 (6.7→7.1 cm²) | 0.31 | 0.47 | 144.8 | 1.01 |
| 2E | 324 [EF phasé] | 324 | 1.50×1.50 × 0.40 | 1.55×1.55 * × **0.40** | 0.34 | 9 HA10 e=17.5 (6.9→7.1 cm²) | 10 HA10 e=15 (7.3→7.9 cm²) | 0.34 | 0.38 | 144.1 | 1.03 |
| 3E | 251 [EF phasé] | 251 | 1.40×1.40 × 0.40 | 1.45×1.45 * × **0.40** | 0.34 | 8 HA10 e=17.5 (6.0→6.3 cm²) | 8 HA10 e=17.5 (5.6→6.3 cm²) | 0.28 | 0.28 | 141.5 | 1.03 |
| 4'E | 191 [descente] | 191 | 0.90×1.70 × 0.40 | 0.90×1.70 × **0.40** | 0.34 | 9 HA10 e=20 (6.6→7.1 cm²) crochets | 6 HA10 e=15 (4.6→4.7 cm²) | 0.34 | 0.18 | 146.7 | 1.02 |
| 4E | 173 [EF él.] | 173 | 0.90×1.25 × 0.40 | 0.90×1.35 * × **0.40** | 0.34 | 7 HA10 e=20 (5.2→5.5 cm²) crochets | 5 HA10 e=20 (3.7→3.9 cm²) | 0.29 | 0.14 | 149.1 | 1.01 |
| 5E (exc.) | 196 [descente] | 234 | 0.80×2.35 × 0.55 | 0.80×2.35 × **0.40** | 0.34 | 12 HA10 e=20 (7.5→9.4 cm²) [répart.] | 6 HA14 e=12.5 (9.2→9.2 cm²) | 0.51 | 0.35 | 146.8 | 1.05 |

Toutes les semelles respectent : μ < 0,392 ; σbc ≤ 7,5 MPa (limite 15) ; τu ≤ 0,72 MPa (limite 1,167) ; Qu/Qlim ≤ 0,93 (3D) ; σ ≤ 149,5 kPa. Aucun chevauchement n'apparaît (jeu ≥ 2 cm ; vérification automatique dans le script). Débords maximaux : 1,40 m sous la rue (5B, By = 3,15) et 1,00 m chez le voisin Sud (inchangé).

### 4.2 Modifications de plan et justification
| Semelle | Rév. D | Proposé | Raison |
|---|---|---|---|
| 3D | 2,40 × 2,40 | 2,60 × 2,60 | Charge EF phasée 809 kN (+10 %). La surface couvre aussi la borne « poteaux indéformables » 896 kN (σ = 149,7 kPa). |
| 2D | 1,00 × 1,00 | 1,10 × 1,10 | +21 % de charge (continuité de ND). |
| 2C / 3C | 1,65² / 1,75² | 1,75² / 1,80² | +6 à +7 % / +4 %. |
| 2E / 3E | 1,50² / 1,40² | 1,55² / 1,45² | +5 % / +0,4 % (3E était à 149,9 kPa). |
| 4E | 0,90 × 1,25 | 0,90 × 1,35 | +9 %. |
| 5B | 0,80 × 3,00 | 0,80 × 3,15 | +6 % (EF élastique). |
| 5C′ / 5C | 1,00 × 1,25 / 0,95 × 2,25 | 1,00 × 1,35 / 1,05 × 2,15 | 5C′ : +9 %. Bx est gardée à 1,00, car l'élargir augmentait l'allègement de 4C′ au-delà de son poids propre (vérifié : 0,9(G+W) = 49 kN ≥ 1,1 × 38 kN). 5C est raccourcie pour libérer la place. |

L'équilibre des 9 semelles partenaires sous G seule, avec 0,9 (G + W) ≥ 1,1 × allègement, est vérifié pour toutes. Le cas le plus juste est 4C′ : 49 kN pour 42 kN.

### 4.3 Plaques sur sol de Winkler (Mindlin Q4, maille 5 cm, Ev = 10 819 MPa)
Hypothèses :
- Hypothèse de K entre 20 et 60 MN/m³.
- Charge R appliquée sur l'emprise du poteau (3D), ou répartie le long de la longrine, modélisée comme un raidisseur de sa hauteur (1D, 5D).
- M(S1) est obtenu par équilibre des pressions au-delà de S1.

| Semelle | h | K (MN/m³) | p moy | p max | p min | M(S1) Winkler / uniforme |
|---|---:|---:|---:|---:|---:|---:|
| 3D 2,60² | 0,45 | 20 | 120 | 130 | 110 | −2 % |
| 3D 2,60² | 0,45 | 60 | 120 | 151 | 92 | −5 % |
| 3D 2,60² | 0,60 (rév. D) | 60 | 120 | 136 | 107 | −2 % |
| 5D 0,80×3,85 | 0,55 | 20 | 123 | 134 | 108 | −4 % |
| 5D 0,80×3,85 | 0,55 | 60 | 123 | 154 | 81 | −12 % |
| 5D 0,80×3,85 | 0,95 (rév. D) | 60 | 123 | 138 | 107 | −5 % |
| 1D 1,50×3,80 | 0,60 | 20 | 123 | 131 | 112 | −3 % |
| 1D 1,50×3,80 | 0,60 | 60 | 123 | 146 | 93 | −9 % |
| 1D 1,50×3,80 | 0,95 (rév. D) | 60 | 123 | 135 | 109 | −4 % |

(pressions nettes en kPa, hors q0)

Conclusions :
- L'hypothèse de pression uniforme est **conservatrice pour la flexion** : moments réels inférieurs de 2 à 12 %.
- Elle sous-estime le pic de pression sous le poteau ou la longrine : +10 à +25 % localement pour les hauteurs proposées, contre +10 à +13 % pour les hauteurs de la rév. D.
- Ce pic local n'est pas une rupture de portance, puisque σ̄ inclut un coefficient de sécurité de l'ordre de 3. C'est néanmoins la raison du critère de raideur adopté au § 3.4.

### 4.4 Longrines de redressement (contrôle avec les charges de calcul, ELS exact, d réel)
| Longrine | Mser (kN·m) | As requis (cm²) | Fourni rév. D | Avis |
|---|---:|---:|---|---|
| 1D 40×70 | 363 | 34,4 (d = 0,62, deux lits) | 4HA25 + 4HA20 = 32,2 | **Insuffisant (−7 %)** → 4HA25 + 5HA20 = 35,3 cm², ou 8HA25 |
| 5B 30×60 | 60 | 6,1 | 3HA16 = 6,03 | Limite → 3HA16 + 1HA12 |
| 5C 30×60 (e = 0,35) | 73 | 7,6 | 3HA20 = 9,4 | OK |
| autres | — | — | — | OK |

La rév. D calculait z = 0,9 (h − 0,05), ce qui surestime le bras de levier quand il y a deux lits d'armatures.

### 4.5 Volumes
| | Rév. D | Proposé | Écart |
|---|---:|---:|---:|
| Béton des semelles | 36,1 m³ | 27,4 m³ | **−8,8 m³ (−24 %)** |
| Acier des nappes (sans attentes ni longrines) | ≈ 633 kg | ≈ 809 kg | +176 kg (+28 %) |
| « h minimal réglementaire » sans critère de raideur | — | 26,8 m³ | — |

Avec des prix supposés de 18 000 DA/m³ de béton et 220 DA/kg d'acier mis en œuvre, le gain net est d'environ 120 000 DA. Ces prix sont à remplacer par ceux du marché. Le terrassement ne change pas, puisque le fond de fouille reste à −1,20.

---

## 5. Audit des charges (tâche 3)

Variantes recalculées en ré-exécutant toute la chaîne strcalc → fondverif → semiso (`takedown_variant`) :

| Point | Constat | Effet sur ΣN |
|---|---|---:|
| Coefficient de continuité 1,10 | Appliqué des deux côtés de **toutes** les files intermédiaires, y compris C à +4,00 qui n'est pas voisine de rive, sans réduction des files de rive. La règle 10/15 % est admise pour les poteaux voisins de rive dans le domaine forfaitaire, mais elle surcharge le total. | **−285 kN (−3,9 %)** si k = 1 |
| Réservoirs T3 | 60/5,85 kN/m appliqué sur toute la longueur de T3 (10,25 m), soit 105 kN au lieu de 60 kN. **Erreur de saisie.** | −45 kN (−0,6 %) |
| Plancher 20+5 aussi côté 3,00 (NC) et 4,20 (P2, T2) | Ces travées sont en 16+4 d'après les poutrelles. | −40 kN (−0,5 %) |
| Terrasse Q = 1,5 | Justifié si la terrasse est accessible (réservoirs, usage domestique). Si elle est inaccessible, Q = 1,0. | −72 kN (−1,0 %) |
| Dégression de Q (DTR B.C 2.2, « loi de dégression » ; § 6.3 selon votre référence, non vérifié par moi) | Q0 + 0,90 (Q1 + Q2 + Q3) sous trois étages. | −69 kN (−1,0 %) |
| Façade double paroi 6,0 kN/ml | ≈ 2,76 kN/m² × 2,66 m = 7,3 kN/ml plein, soit environ 18 % d'ouvertures. **Justifié.** Avec 30 % d'ouvertures : 5,1 kN/ml. | −28 kN (−0,4 %) |
| Cumul (k = 1 + réservoirs + 16+4) | | **−366 kN (−5,0 %)**, cohérent avec EF-B (−405 kN) |

Conclusions de l'audit :
- La descente est **globalement prudente d'environ 5 %**, et de 6 à 7 % avec la dégression.
- Cette prudence globale ne compense pas la **sous-estimation locale** due à la continuité des poutres à travées inégales (3D, 2D, 2C, 4E, 5C′).
- Je déconseille donc de réduire les charges poteau par poteau sur la seule base de cet audit.
- **Omission** : q0 ne contient pas la charge d'exploitation du RDC sur le dallage, qui s'exerce aussi au-dessus des semelles (2,5 à 5 kN/m² selon l'usage commercial, à confirmer). Avec +2,5 kPa, 6 semelles proposées dépasseraient σ̄ de 0,2 à 1,2 %. Avec +5 kPa, 14 semelles la dépasseraient de 0,4 à 2,8 %. La rév. D a la même omission. Si cette charge est retenue, il faut ajouter 5 cm à la dimension libre des semelles concernées (liste fournie par le script).

---

## 6. Erreurs et faiblesses relevées dans la rév. D

1. **Charges sous-estimées localement** : la descente forfaitaire est appliquée hors de son domaine (portées inégales). Avec les charges enveloppes, **10 semelles de la rév. D dépassent σ̄** :
   - 2D : 176 kPa (+17 %) ;
   - 5C′ : 160 ; 4E : 159 ; 2C : 159 ; 3D : 158 ; 5B : 157 ;
   - 2E : 152 ; 3C : 151 ; 4C : 151 ; 3E : 150,1.
2. **Hauteurs surestimées** pour les semelles excentrées et allongées : 1D et 5D à 0,95, 5B à 0,75, files 1 et 5 à 0,55–0,65. La condition de rigidité (By − b)/4, ainsi que (Bx − a)/2 dans le sens déjà repris par la longrine, est appliquée comme une règle impérative alors que c'est la condition d'application de la méthode des bielles. **L'intuition du maître d'ouvrage est donc fondée pour ces semelles**. Pour les semelles centrées, la rév. D était déjà à 0,40–0,50 : le gain y est faible.
3. **Armatures sens x des semelles excentrées** calculées comme une console de longueur (Bx − a) chargée sur toute By. Ce moment est celui de la longrine ; ces armatures font donc double emploi (par exemple 20HA12 sur 1D).
4. **d = h − 0,05** pour les deux lits : d est optimiste de 1 à 3 cm.
5. **Longrine 1D** insuffisante d'environ 7 % et longrine 5B juste à la limite (§ 4.4).
6. **Réservoirs** comptés pour 105 kN au lieu de 60 kN (sans conséquence défavorable pour la sécurité).

---

## 7. Conclusions

- Le modèle 3D confirme la descente **globalement** : ΣN = 7,27 MN à charges identiques. Avec des charges physiques sans majoration de continuité, ΣN = 6,86 MN.
- Les écarts **locaux** sont significatifs : 3D +5 à +10 % (+21 % en borne haute), 2D +21 %, 4E +9 %, 5C′ +9 %, 2C +7 %, 4D −6 à −28 %. Ils proviennent de la continuité de poutres à travées très inégales.
- **Hauteurs proposées** :
  - 0,40 m pour 20 semelles ;
  - 0,45 m pour 3D ;
  - 0,55 m pour 5D (au lieu de 0,95) ;
  - 0,60 m pour 1D (au lieu de 0,95).

  Toutes sont justifiées en flexion (ELU + ELS FP), à l'effort tranchant sans cadres, au poinçonnement et à l'ancrage. Béton : −24 % (36,1 → 27,4 m³). Acier des nappes : +28 %.
- Huit semelles doivent être **élargies** de 5 à 20 cm, et deux sont redistribuées (5C, 5C′) ; il n'y a aucun chevauchement. La longrine 1D doit être renforcée.

## 8. Limites

- **Aucun rapport géotechnique** : σ̄ = 1,5 bar est une donnée du maître d'ouvrage. Ne sont vérifiés ni la nature du sol à −1,20, ni les tassements (absolus et différentiels entre semelles de tailles très différentes, par exemple 3D de 6,8 m² à côté de 2D de 1,2 m²), ni la présence d'eau ou de sols évolutifs (gypse, sebkha : agressivité possible des sols à Adrar ; ciment résistant aux sulfates à envisager), ni le module K, qui est une hypothèse.
- Le modèle 3D est un modèle de barres :
  - planchers à corps creux représentés par leurs réactions sur les poutres ;
  - pas de diaphragme ;
  - poutre palière C′ supposée ;
  - fluage et phasage représentés de façon simplifiée.

  Les écarts de ±5 % entre variantes donnent l'ordre de grandeur de l'incertitude.
- Les références d'articles du DTR B.C 2.33.1, de la partie B.9 du BAEL et de la loi de dégression du DTR B.C 2.2 n'ont pas pu être vérifiées sur les textes officiels. Elles sont signalées comme telles.
- Ce document est un **pré-dimensionnement d'expertise**. Les plans d'exécution doivent être établis et signés par un ingénieur agréé et soumis au **visa du CTC**. Restent à faire : attentes des poteaux, longrines (effort tranchant et ferraillage complet), dallage et joints.
