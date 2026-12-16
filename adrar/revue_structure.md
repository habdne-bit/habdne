# Revue d'ensemble de la structure — immeuble R+3, Adrar

Calculs : `revue_structure.py` (poutres, poutrelles, dalles, console, acrotère, escaliers), `poteaux_verif.py` (poteaux, modèle 3D avec vent et P-Δ), `semdwgE.py` / `expert_semelles.py` (fondations, STR-01 rév. E).
Règlements : BAEL 91 mod. 99 / CBA 93 ; DTR B.C 2.2 (charges) ; RNV 2013 (vent, Adrar zone II) ; RPA 99/2003 sans objet (zone 0).
Sections des poteaux conservées telles que dessinées (RDC 35 × 35, étages 30 × 30), à la demande du maître d'ouvrage.

## 1. Point de méthode

Les poutres et les poutrelles ont été calculées dans `strcalc.py` par la méthode forfaitaire (Mt = 0,85 M0, Ma = 0,5 M0). Cette méthode n'est pas applicable ici : les portées voisines sortent du rapport 0,8 – 1,25 exigé par BAEL B.6.2,21 (3,00 / 2,85 / 2,85 / 1,55 ; 5,85 / 2,85 ; 1,20 / 3,00 / 4,74 / 4,26). La revue applique donc la **méthode de Caquot minorée** (BAEL annexe E.2, planchers à charge d'exploitation modérée), avec chargement alterné et moment de rive ≥ 0,15 M0. L'analyse élastique est donnée pour information.

Correction de charge faite pendant la revue : l'acrotère est en **béton armé de 12 cm** (STR-03), soit 4,46 kN/ml pour 1,20 m de haut, et non en brique. Les fondations ont été recalculées : σ max = 0,1498 MPa ≤ 0,150 MPa, béton des semelles 26,5 m³.

## 2. Éléments conformes

| Élément | Contrôle déterminant | Résultat |
|---|---|---|
| Poutres NA, NB, NE, P1, P4, T1, T4 (30 × 40) | Mt, Ma, σbc, τu, flèche | conformes, marges ≥ 30 % |
| Poutres ND, P2, T2 (30 × 40) | Ma 33,7 / 37,2 kN·m (2HA14) | conformes |
| Poutre P3 (30 × 55, 5,85 m) | Ma 122,4 / 124,1 kN·m ; Mt 175,8 / 222,7 | conforme (appui à 99 %) |
| Poutre T3 (35 × 60, réservoirs) | Mt 226,7 / 265,0 ; Ma 153,8 / 166,2 | conforme |
| Chaînages CH 30 × 30 | Mt 17,4 / 30,2 ; flèche 4,7 / 9,5 mm | conformes |
| Consoles 40 × 80 (a = 1,20) | Mu 380 / 383 kN·m ; τu 1,12 MPa | conformes (à 99 %) |
| Dalle de compression 5 cm | TS Ø5 150 × 150 : 1,31 ≥ 0,52 cm²/ml | conforme |
| Dalle pleine du patio 15 cm | Mtx 5,0 / 15,7 kN·m/ml | conforme |
| Acrotère BA 12 cm | Mu 1,8 / 11,6 kN·m/ml | conforme |
| Escalier RDC, volée 2 (e = 15 cm) | Mt 13,6 / 23,2 kN·m/ml ; flèche conforme ; 2h + g = 60,3 cm | conforme ; G réel 7,95 kN/m² au lieu de 7,5 |

## 3. Non-conformités et corrections (aciers seulement, sections inchangées)

| Élément | Constat | Correction |
|---|---|---|
| Poutre NC (+4,00) | Ma 29,3 > 27,6 kN·m (2HA12 en chapeau) | chapeaux **2HA14** (37,2 kN·m) |
| Chevêtre du patio CV 30 × 35 (portée unique 4,20) | Mt 40,3 > 35,5 kN·m : la travée isostatique a été calculée avec 0,85 M0 au lieu de M0 | inférieur **3HA14** (47,6 kN·m) |
| Poutrelles 16+5 (portées 4,20 et 4,26) | flèche 9,0 à 9,6 mm > L/500 = 8,4 à 8,5 mm avec 2HA12 | inférieur **2HA14** (flèche 7,3 à 7,8 mm) |
| Poutrelles, chapeaux sur appuis intermédiaires | Ma 9,1 > 8,8 kN·m (1HA14) | chapeaux **1HA16** (11,2 kN·m) |
| Escalier d'étage en U (e = 18 cm, L = 4,26) | G réel de la volée 9,09 kN/m² (8,2 pris) ; flèche 8,5 mm = limite 8,5 mm | inférieur **HA14 e = 15** (flèche 7,5 mm) |
| Poutre palière de l'escalier du RDC (+2,00, entre 4C′ et 5C′) | dessinée en coupe APD mais absente des planches STR | **PP 30 × 35**, 3HA12 inf. + 3HA12 sup., cadres HA8 e = 15 (Mu ≈ 9 kN·m, Vu ≈ 24 kN, Tu ≈ 2,5 kN·m) |

## 4. Poteaux (sections conservées) : aciers à renforcer

Modèle 3D (PyNiteFEA), diaphragme rigide, vent RNV 2013 zone II, analyse P-Δ ; flexion composée déviée, e_a et e2 (BAEL A.4.3, A.4.4), lf = 0,7 l0 dans le plan des poutres, l0 dans l'autre plan.

| Poteau | Aciers actuels | Taux actuel (ELU / avec vent) | Aciers proposés | Taux |
|---|---|---|---|---|
| 1D, dernier niveau (30 × 30) | 4HA14 | 1,46 / 1,68 | 4HA20 + 4HA16 | 0,73 / 0,83 |
| 1D, niveau 2 (30 × 30) | 4HA14 | 1,10 / 1,36 | 8HA16 | 0,71 / 0,87 |
| 1D, niveau 1 (30 × 30) | 4HA14 | 0,99 / 1,17 | 8HA14 | 0,76 / 0,89 |
| 3D, niveau 1 (30 × 30) | 4HA14 | 1,04 / 1,23 | 8HA14 | 0,79 / 0,93 |
| 3D, RDC (35 × 35) | 4HA14 | 0,89 / 1,11 | 8HA14 | 0,71 / 0,88 |
| 1C, 2B, 4B, RDC (35 × 35) | 4HA14 | ≤ 0,9 / 1,00 à 1,02 | 8HA12 | ≤ 0,95 |

Cause : le moment transmis par la poutre de 5,85 m (P3 / T3) à son poteau de rive 1D, et la charge du poteau 3D (portée 5,85 m et réservoirs).

## 5. Réserves

- σ̄ sol = 1,5 bar et zone de vent II à confirmer (rapport géotechnique, texte officiel du RNV 2013).
- Les remplissages en brique ne sont pas comptés dans la raideur : prudent pour le vent.
- Pré-dimensionnement à faire vérifier et signer par un ingénieur agréé et viser par le CTC.

## Corrections appliquées (planches STR-04 à STR-07)

Après application, `revue_structure.py` ne signale plus aucune non-conformité.

| Élément | Avant | Après | Planche |
|---|---|---|---|
| Poutre NC (+4,00), chapeaux | 2HA12 | 2HA14 (Mr 37,2 ≥ Ma 29,3 kN·m) | STR-04 |
| Chevêtre CV, inférieur | 3HA12 | 3HA14 (Mr 47,6 ≥ Mt 40,3 kN·m) | STR-04 |
| Poutrelles (toutes), inférieur / chapeau | 2HA12 / 1HA14 | 2HA14 / 1HA16 (flèche ≤ 7,8 mm ≤ L/500) | STR-05 |
| Poteaux 1D, 3D, 1C, 2B, 4B | 4HA14 | 8HA12 à 4HA20 + 4HA16, sections inchangées | STR-05 |
| Escalier RDC, volée 1 + palier | « sur terre-plein » | dalle portée de 18 cm, LE → PP, HA12 e = 15 (flèche 6,3 / 7,9 mm) | STR-06 |
| Escalier RDC, poutre palière PP (+2,00) | absente | 30 × 35, 3HA12 + 3HA12, cadres HA8 e = 15 (reçoit les deux volées) | STR-06 |
| Escalier d'étage, paillasse | HA14 e = 20 | HA14 e = 15 (flèche 7,5 / 8,5 mm) | STR-07 |
| Escalier d'étage, poutre palière PPE (mi-niveau, axe E) | non détaillée | 30 × 35, 3HA12 + 3HA12, cadres HA8 e = 15 | STR-07 |

Dans STR-06, la volée 1 du RDC est désormais une dalle portée, conformément à la coupe A-A de l'APD. Avec 15 cm d'épaisseur, la flèche sur 3,97 m serait de 10,5 mm, au-delà des 7,9 mm admissibles. L'épaisseur a donc été portée à 18 cm. Le poids des marches est calculé sur la géométrie réelle des volées.

## Erratum — poteaux (dossier d'exécution, indice A)

Le tableau des poteaux ci-dessus ne retenait que six tronçons. Je l'ai contrôlé tronçon par tronçon sur le modèle 3D, sous toutes les combinaisons (`poteaux_ferraillage.py`) : avec 4HA14, **21 tronçons dépassent 1,00** sous l'enveloppe avec vent, et 5 autres sont entre 0,98 et 1,00. Les plus touchés sont les poteaux de façade de la file A au niveau 1, et les files 1 et 5.

Le ferraillage retenu est choisi pour donner un ratio ≤ 0,97 sur chaque tronçon. **26 tronçons sur 89 sont renforcés**, avec 4HA16, 8HA12, 8HA14, 8HA16 ou 4HA20 + 4HA16, et **aucune section n'est modifiée**. Le détail est dans le tableau croisé de STR-05 et dans la note N-01. Les ratios « après » cités plus haut sont remplacés par ceux de `poteaux_ferraillage.json`.

Le dossier comporte aussi une poutre plate PL 60 × 21 (x = 5,85, étages), dessinée sur STR-03 mais absente des calculs jusqu'ici. Elle est maintenant vérifiée : 4HA12 en partie inférieure, flèche 5,5 mm pour 8,4 mm admissibles.


## Modification — poteaux de la cage d'escalier du RDC (indice B)

Observation du maître d'ouvrage : les poteaux 4C′ (x = 8,70) et 5C′ (x = 10,25), sur l'axe C′ (y = 4,77) et fondés sur S11 et S12, servent à porter la poutre palière de l'escalier du RDC. Ils se prolongeaient pourtant jusqu'à la terrasse, alors qu'aux étages l'escalier est entre les files D et E et que l'axe C′ ne borde que le puits de lumière. L'observation est fondée : aux étages, ces tronçons ne portaient qu'une liaison sans charge entre eux et une portée intermédiaire du chaînage mitoyen. Cette liaison passait d'ailleurs à +4,00 au-dessus du palier de repos, ce qui ne laissait que 1,65 m d'échappée.

Disposition retenue :
- **4C′** devient un poteau de palier 35 × 35, de la semelle jusque sous PP (+2,00). Il est hors du portique, avec 4HA14 ancrés par retour à 90° dans PP. Vérification enveloppe : encastrement parfait de PP (q L²/12), torsion de PP reprise en flexion, l0 = 2,60 m, ratio 0.48.
- **5C′** s'arrête sous le chaînage du mur mitoyen à +4,00. Aux étages, le chaînage CH 30 × 30 franchit 4,74 m entre 5C et 5D, portée pour laquelle il était déjà dimensionné.
- Recalculés : descente de charges (`semiso.py`), modèle 3D (`expert_frame.py`), ferraillage des poteaux (`poteaux_ferraillage.py`) : 83 tronçons, dont 25 renforcés, ratio max 0.97.
- Semelles : S11 sous 4C′ passe de 61 à 20 kN ; S12 sous 5C′ passe de 1,00 × 1,40 à 1,00 × 0,90 ; S10 et S17 sont allongées. Aucun chevauchement ; σ max = 150,0 kPa (S10, à la limite).
- Déplacement en tête sous vent N-S : 9,5 mm avant la modification, 11,1 mm après (H/1240).
- Équilibre du redressement S12 → S11, puisque S11 ne porte plus que 20 kN : traction de la longrine sur S11 = 22,6 kN. Elle est équilibrée par la charge de S11 (20,2 kN) et le poids de la semelle et des terres (9,8 kN), soit un coefficient de 1,33. Sous charges permanentes seules, le coefficient est de 1,50. Le poids de la longrine n'est pas compté.

## Indice C — semelle S10

Dans l'indice B, S10 (5C, 1,05 × 2,40) donnait σ = 150,0 kPa, exactement à la limite σ̄. Bx est bloquée par S9 (jeu de 2,5 cm). By passe donc de 2,40 à 2,50, et σ = 144,9 kPa, soit une marge de 3,4 %. Le jeu avec S5 tombe à 2,5 cm, ce qui reste au-dessus du minimum de 2 cm (joint polystyrène). Hauteur inchangée (0,40). Rapport de pressions de Winkler : 1,07 (≤ 1,20).

## Indice D — rapport géotechnique : σ̄ = 2,0 bar

Le rapport géotechnique donne σ̄ = 2,0 bar. J'ai retenu cette valeur comme contrainte admissible à l'ELS, au niveau d'assise du projet (−1,10 / −1,20). Toutes les semelles sont recalculées (STR-01 rév. F) avec la même méthode :
- enveloppe descente / modèle 3D, flexion des consoles, τu, poinçonnement, Winkler p max ≤ 1,20 p moy ;
- deux changements de règle :
  - dimensionnement à 0,97 σ̄ = 194 kPa, soit une marge de 3 %, même règle que les poteaux ;
  - surcharge du dallage des commerces (5 kPa, borne haute) comptée dans σ. Elle était seulement signalée en réserve dans la rév. E.

Résultats :
- béton des semelles : 26,7 → 19,9 m³ ;
- σ max : 193,4 kPa (S22) ;
- S15 (3D) : 2,35 × 2,35, dimensionnée pour la borne de 896 kN ;
- aucun chevauchement ;
- redressement S12 → S11 : coefficient 1,37 ;
- longrines de redressement inchangées : Bx des semelles excentrées conservée, donc même excentricité.

## Indice E — revue des poteaux et des planchers (absence de poutres, surdimensionnement)

**Constats.**
1. *Flèche (BAEL B.6.5,2).* La fonction de calcul omettait le terme f<sub>ji</sub> : on calculait f<sub>gv</sub> − f<sub>gi</sub> + f<sub>pi</sub> au lieu de Δf<sub>t</sub> = f<sub>gv</sub> − f<sub>ji</sub> + f<sub>pi</sub> − f<sub>gi</sub>. La flèche nuisible était donc surestimée, et les escaliers surarmés.
2. *Ossature sens y.* Seules les consoles 40×80 et les chaînages des murs mitoyens reliaient les poteaux dans le sens y. Les bandes « CH 30×30 » dessinées sur les files 2, 3 et 4 n'étaient ni modélisées ni calculées. Une de ces bandes traversait même la trémie d'escalier (file 4, D – E). Les poteaux travaillaient donc en console dans le plan y, avec l<sub>f</sub> = l<sub>0</sub>, d'où 25 tronçons renforcés (jusqu'à 4HA20 + 4HA16 en 30×30).
3. *Sections de poteaux.* Les plans dessinaient des poteaux « aplatis 25×45 » sur les files 4 et 5 qui n'existaient pas dans le calcul (35×35 / 30×30 partout).
4. *Patio.* Le chevêtre CV n'avait pas d'appui à x = 4,20.

**Corrections.**
- Ajout de poutres secondaires NS (+4,00, files 2 – 4, C – E), S (étages) et TS (terrasse) 30×40 entre poteaux : file 2 A – C, file 3 A – E (la poutre plate PL 60×21 est supprimée), file 4 A – D.
- Chaînages mitoyens portés à 30×40.
- Ajout des rives PR (patio, x = 4,20, D → E, qui reçoit CV) et RT (trémie d'escalier, x = 7,60). Leur report sur P3 a été vérifié : la charge réelle reste inférieure à la charge de calcul en travée 5,85.
- Toutes ces poutres sont modélisées dans le portique 3D (retombée seule ; plancher porté par les poutres x) et dans la descente de charges.
- Poteaux : l<sub>f</sub> = 0,7 l<sub>0</sub> dans le plan y quand le tronçon est tenu à ses deux extrémités par une poutre au moins aussi raide (B.8.3,31) ; sinon l<sub>0</sub> (2E ét., 4'E RDC, 4'E ét., 4E ét.).
- Résultat : 7 tronçons renforcés sur 83 (25 auparavant), tout le RDC en 4HA14. Déplacement en tête sous vent : 11,1 → 4,5 mm.
- Poutres : Caquot pour la gravité, plus les moments de portique et le vent du modèle 3D (poutres_portique.py). Chapeaux augmentés sur NB, NC, ND, NE, P1, P2, P3, P4 et CH ; inversion de moment sous vent reprise par les aciers inférieurs filants.
- Console : Mu = 399 kN·m (modèle 3D, vent compris) au lieu de 380 kN·m isostatique, d'où 4HA25.
- Escaliers (flèche complète) :
  - étages : HA14 e = 15 → HA12 e = 15 (Mt/Mr = 0,75, f = 6,6 / 8,5 mm) ;
  - volée 1 du RDC : HA12 e = 15 → HA12 e = 20 (Mt/Mr = 0,87, f = 5,6 / 7,9 mm).
- Poutrelles : 2HA14 / 1HA16 maintenus. C'est la section minimale : 2HA12 donne 8,7 > 8,5 mm sur 4,26 m, et un chapeau 1HA14 donne Mr = 8,8 < Ma = 9,1 kN·m. Flèche max 7,0 / 8,5 mm.
- Semelles recalculées (STR-01 rév. G) : 20,7 m³, σ max 194,0 kPa.

## Indice F — ossature classique (poteaux continus de la fondation à la terrasse)

**Demande du maître d'ouvrage.** Ne plus faire naître de poteaux sur des poutres (poteaux de façade des étages en about de console) et ne plus interrompre de poteau (2D arrêté à +4,00), afin d'éviter les renforcements qui en découlaient dans les poutres, les consoles et les semelles.

**Schéma retenu (« tout classique »).**
- Tous les poteaux sont continus de la semelle à la terrasse : les poteaux de façade des étages passent de la file A (y = −1,20, en about de console) à la file B (y = 0), dans le prolongement de ceux du RDC ; le poteau 2D (x 3,00 ; y 7,74) est prolongé aux étages. Seuls 4C′ et 5C′ (cage d'escalier du RDC) restent limités au RDC, comme à l'indice B.
- Les étages reprennent la trame du +4,00 : poutres A (P1 / T1), B (PB / TB, nouvelles), C, D, E ; poutrelles A – B 1,20 (16+5), B – C 3,00 (16+5), C – D 4,74 (20+5), D – E 4,26 (16+5).
- Le porte-à-faux de 1,20 est porté à chaque niveau (+4,00, +7,06, +10,12, +13,18) par des consoles C 30×40 sur les files 1 à 5, dans le prolongement des poutres sens y (NS / S / TS, CH). La console unique 40×80 du +4,00 est supprimée.
- P3 / T3 deviennent des poutres 30×40 continues sur cinq appuis (3,00 / 2,85 / 2,85 / 1,55) ; S2 / TS2 sont prolongées de C à D.

**Résultats (avant → après).**

| Élément | Indice E | Indice F |
|---|---|---|
| Console | 1 par file, 40×80 à +4,00, M<sub>u</sub> = 399 kN·m, 4HA25 | 1 par file et par niveau, 30×40, M<sub>u</sub> = 62 kN·m (isostatique, terrasse ; 58 kN·m dans le modèle 3D), 5HA12 |
| P3 (étages) | 30×55, portée 5,85 m | 30×40, 5HA12 inf. / 2HA16 sup. |
| T3 (terrasse, réservoirs) | 35×60, portée 5,85 m | 30×40, 5HA12 inf. / 2HA16 sup. |
| Poteaux renforcés | 7 tronçons sur 83 (dont 8HA16 en 1D) | 3 tronçons sur 86 (4HA16 : 4B et 5B au RDC, 1C au dernier niveau), aucun à 8 barres |
| Déplacement en tête (vent N-S) | 4,5 mm | 4,6 mm (H/3010) |
| ΣG descente | 6 432 kN | 6 405 kN |
| Semelles | 20,7 m³, S15 (3D) 2,35 × 2,35 | 19,3 m³, S15 1,80 × 1,80 ; σ max 193,9 kPa ≤ 0,97 σ̄ |
| Longrines de redressement | 4,3 m³ (1D redressée vers 3D, 40×80) | 3,4 m³ (1D redressée vers 2D, 35×70) |

**Vérifications particulières.**
- P3, travée 2 – 3 : la rive du patio PR apporte une charge concentrée à 1,20 m de 2D. 0,85 M<sub>0</sub> réel = 65,6 kN·m ≤ M<sub>r</sub> = 66,3 kN·m (5HA12).
- Consoles : réaction en about de la poutre de façade (largeur d'influence 2,925 m) + bande de plancher 0,65 m. Le niveau le plus chargé est la terrasse (acrotère).
- Descente de charges : la charge des consoles est reportée sur le poteau B avec l'effet de levier P·a/L de la travée B – C. Écart avec le modèle 3D élastique : file B −3 %, file C +5 %, dans l'enveloppe retenue pour les semelles.

**Conséquence architecturale (acceptée).** Poteaux 30×30 dans les chambres sur rue (file B, à 1,20 m en retrait de la façade : x = 5,85 dans la chambre B, x = 8,70 dans la chambre F2 ; x = 3,00 dans la cloison A/B) et dans le salon F3 (2D). Poutres PB / TB 30×40 en retombée (19 cm) au plafond de ces chambres. Les lits de l'ARC-01 ont été déplacés.

Toutes les vérifications de revue_structure.py sont conformes (0 « NON »).

## Indice G — séjour du F2 (16/12/2026)

Le plan ARC-01 est modifié pour que le séjour-cuisine du F2 respecte l'art. 34 du décret exécutif n° 91-175 du 28 mai 1991 :

- surface d'une pièce principale (autre que cuisine) ≥ 10 m² ;
- plus petite dimension ≥ 2,70 m ;
- plus grande dimension ≤ 2 fois la plus petite.

| Pièce (F2) | Avant (F) | Après (G) |
|---|---|---|
| Séjour-cuisine | 3,17 × 2,69 = 8,5 m² (non conforme) | 3,17 × 3,29 = 10,4 m² |
| Coin repas | 1,85 × 1,75 = 3,2 m² | intégré au séjour |
| Dégagement + placard | — | 1,85 × 1,15 |
| Salle d'eau | 1,22 × 2,40 = 2,9 m² | 1,22 × 1,80 = 2,2 m² (douche, WC, lave-mains ; lave-linge dans la cuisine) |

L'ossature, les gaines S1 à S4 et la surface du F2 (26,2 m²) sont inchangées. Les cloisons ont été remesurées sur le plan : la charge équivalente passe de 2,12 à 2,10 kN/m². La chaîne de calcul a été relancée : aucune section, aucun ferraillage et aucune semelle ne changent ; σ max = 193,6 kPa ; 0 « NON ».

## Indice H — cuisine du F2 contre le puits (16/12/2026)

À la demande du maître d'ouvrage, la cuisine du F2 est retournée contre le mur du puits. Le linéaire fait 2,45 m : évier sous la baie, plan de travail avec lave-linge, plaques, puis réfrigérateur. Le plan de travail s'arrête à 0,89 m de la porte palière, hors du débattement de la porte.

- **Baie sur le puits :** ramenée à 1,40 × 1,25 = 1,75 m², supérieure au 1/8 de la pièce (1,30 m²).
- **Mobilier :** le canapé-lit et la table passent contre le mur du passage F3.
- **Évacuation :** l'évier est raccordé à la chute S1 par un dévoiement d'environ 1,45 m.

Les cloisons ont été remesurées : 2,10 → 2,14 kN/m². Résultats du nouveau calcul :

- semelle S16 : 1,30 × 1,90 → 1,30 × 1,95 (N = 447 kN), ferraillage inchangé ;
- aucune autre section et aucun autre ferraillage ne changent ;
- σ max = 193,1 kPa ;
- P3 : 0,85 M0 = 65,9 ≤ Mr = 66,3 kN·m ;
- 0 « NON ».
