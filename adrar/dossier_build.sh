#!/bin/bash
# Reconstruit le dossier d'exécution complet : calculs → planches → pièces annexes → PDF A3 paysage avec signets.
set -e -o pipefail
cd /home/user/habdne/adrar
python3 poteaux_ferraillage.py | tail -1
python3 poutres_portique.py >/dev/null
python3 apd.py >/dev/null; python3 strdwg.py; python3 semdwgE.py | tail -1; python3 escdwg.py
test "$(python3 revue_structure.py | grep -c '^NON')" = "0"
python3 dossier.py
T=$(mktemp -d); node dossier_pdf.js "$T"
python3 - "$T" <<'PY'
import json, sys, pypdf
T = sys.argv[1]; idx = json.load(open(T + "/index.json"))
w = pypdf.PdfWriter(); n = 0
for it in idx:
    r = pypdf.PdfReader(it["file"])
    for pg in r.pages: w.add_page(pg)
    w.add_outline_item(f"{it['code']} — {it['title']}", n); n += len(r.pages)
w.add_metadata({"/Title": "Dossier d'exécution — Immeuble mixte R+3, Adrar", "/Subject": "Architecture, structure béton armé, note de calcul"})
w.write("/home/user/habdne/adrar/Dossier_execution_R+3_Adrar.pdf"); print("pages :", n)
PY
