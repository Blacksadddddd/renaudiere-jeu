"""Recopie les bâtiments exportés de Blender (chateau.glb, basse-cour.glb) dans chateau-glb.js.

Pourquoi : la page doit pouvoir s'ouvrir d'un double-clic, et un navigateur n'a pas le droit de lire
un fichier local .glb dans ce cas. Un fichier .js, lui, se charge.

Usage (depuis la racine du projet) :  py maquette-3d/outils/glb_vers_js.py
"""
import base64, os, re
ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIBLE = os.path.join(ICI, 'chateau-glb.js')
actuel = {}
if os.path.exists(CIBLE):
    for m in re.finditer(r"window\.(RENAUDIERE_\w+)\s*=\s*'([^']+)';", open(CIBLE, encoding='utf-8').read()):
        actuel[m.group(1)] = m.group(2)
for cle, fic in (
    ('RENAUDIERE_CHATEAU', 'chateau.glb'),
    ('RENAUDIERE_BASSE_COUR', 'basse-cour.glb'),
    ('RENAUDIERE_ECURIES', 'ecuries.glb'),
    ('RENAUDIERE_CHAPELLE', 'chapelle.glb'),
    ('RENAUDIERE_MAISON_GRILLE', 'maison-grille.glb'),
    ('RENAUDIERE_CAVES', 'dependance-caves.glb'),
    ('RENAUDIERE_CHENIL', 'chenil.glb'),
    ('RENAUDIERE_PISCINE', 'pavillon-piscine.glb'),
    ('RENAUDIERE_GRANGE', 'grange-nord.glb'),
    ('RENAUDIERE_GRANGE_BOIS', 'grange-bois.glb'),
    ('RENAUDIERE_EGLISE', 'eglise.glb'),
    ('RENAUDIERE_FERME_NORD', 'ferme-nord.glb'),
):
    p = os.path.join(ICI, 'blender', fic)
    if os.path.exists(p):
        with open(p, 'rb') as f:
            actuel[cle] = base64.b64encode(f.read()).decode()
        print(fic, ':', round(len(actuel[cle]) / (1024 * 1024), 2), 'Mo')
with open(CIBLE, 'w', encoding='utf-8', newline='\r\n') as f:
    for cle, b in actuel.items():
        f.write(f"window.{cle} = '{b}';\n")
