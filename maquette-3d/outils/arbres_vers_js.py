"""Réunit les modèles d'arbres (prive/arbres/modeles.json, fabriqués par generer_arbres.mjs) et les images de
feuilles et d'écorce de la bibliothèque ez-tree dans maquette-3d/arbres.js.

Pourquoi : la page s'ouvre d'un double-clic et ne peut donc lire que des fichiers .js. Les images sont réduites
à 256 px : vues à quelques mètres, c'est suffisant, et le fichier reste léger. Les buissons ne sont pas repris.

ez-tree : © 2024 Daniel Greenheck, licence MIT (https://github.com/dgreenheck/ez-tree).
Usage (depuis la racine du projet) :  py maquette-3d/outils/arbres_vers_js.py
Bibliothèque : Pillow
"""
import base64, io, json, os
from PIL import Image

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ICI), 'prive', 'arbres')
modeles = [m for m in json.load(open(os.path.join(SRC, 'modeles.json'), encoding='utf-8')) if m['sorte'] != 3]


def image(chemin, fmt):
    im = Image.open(chemin).convert('RGBA' if fmt == 'PNG' else 'RGB').resize((256, 256), Image.LANCZOS)
    t = io.BytesIO()
    im.save(t, fmt, **({'optimize': True} if fmt == 'PNG' else {'quality': 80}))
    return 'data:image/%s;base64,%s' % (fmt.lower(), base64.b64encode(t.getvalue()).decode())


A = os.path.join(SRC, 'package', 'src', 'lib', 'assets')
# feuilles : celles de ez-tree, ou celles dessinées par outils/feuilles_maison.py (marronnier, châtaignier)
MAISON = os.path.join(ICI, 'arbres-feuilles')
feuilles = {k: image(os.path.join(MAISON, k + '.png') if os.path.exists(os.path.join(MAISON, k + '.png')) else os.path.join(A, 'leaves', k + '_color.png'), 'PNG')
            for k in sorted({m['feuille'] for m in modeles})}
ecorces = {k: image(os.path.join(A, 'bark', k + '_color_1k.jpg'), 'JPEG') for k in sorted({m['ecorce'] for m in modeles})}
cible = os.path.join(ICI, 'arbres.js')
with open(cible, 'w', encoding='utf-8') as f:
    f.write('// Fichier généré par outils/arbres_vers_js.py : ne pas modifier à la main.\n')
    f.write('// Modèles et images tirés de ez-tree, © 2024 Daniel Greenheck, licence MIT.\n')
    f.write('window.RENAUDIERE_ARBRES = ' + json.dumps(dict(modeles=modeles, feuilles=feuilles, ecorces=ecorces), separators=(',', ':')) + ';\n')
print(len(modeles), 'modèles,', sum(m['triangles'] for m in modeles), 'triangles en tout ;', 'arbres.js', os.path.getsize(cible) // 1024, 'ko')
