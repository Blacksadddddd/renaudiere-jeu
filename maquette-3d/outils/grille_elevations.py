"""Trace un quadrillage métrique sur les élévations « papier » rendues par blender/chateau.py --elevations.

Pourquoi : les élévations sont des vues orthographiques (sans perspective), à la même échelle partout
(50 px par mètre). Avec un quadrillage d'un mètre, on lit directement la position et la taille de chaque
fenêtre, et on les compare aux photos.

Lignes fines tous les mètres, lignes marquées tous les 5 m. À gauche : l'altitude (mètres NGF, comme le
LiDAR). En bas : la distance le long de la façade, en mètres depuis le centre du château (vers la droite
de l'image). Les vues de trois quarts (axo-*) ne sont pas quadrillées : elles servent à comparer les formes.

Usage (depuis la racine du projet) :
    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --elevations
    py maquette-3d/outils/grille_elevations.py maquette-3d/elevations
Bibliothèque : Pillow
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

DOSSIER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'elevations')
FICHIER_JSON = sys.argv[2] if len(sys.argv) > 2 else 'elevations.json'
try:
    POLICE, TITRE = ImageFont.truetype('arial.ttf', 18), ImageFont.truetype('arial.ttf', 24)
except OSError:                                   # hors Windows : police par défaut (sans accents)
    POLICE = TITRE = ImageFont.load_default()
with open(os.path.join(DOSSIER, FICHIER_JSON), encoding='utf-8') as f:
    PARAMS = json.load(f)

for nom, p in PARAMS.items():
    if p['elevation'] != 0:
        continue
    chemin = os.path.join(DOSSIER, nom + '.png')
    im = Image.open(chemin).convert('RGB')
    W, H, ppm, alt0 = p['largeur'], p['hauteur'], p['ppm'], p['alt0']
    calque = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    u_min, u_max = -W / 2 / ppm, W / 2 / ppm
    a_min, a_max = alt0 - H / 2 / ppm, alt0 + H / 2 / ppm
    for u in range(int(u_min) - 1, int(u_max) + 2):
        x = W / 2 + u * ppm
        fort = u % 5 == 0
        d.line([(x, 0), (x, H)], fill=(40, 110, 200, 120 if fort else 45), width=2 if fort else 1)
        if fort:
            d.text((x + 3, H - 24), f'{u:+d} m', fill=(20, 70, 160, 255), font=POLICE)
    for a in range(int(a_min) - 1, int(a_max) + 2):
        y = H / 2 - (a - alt0) * ppm
        fort = a % 5 == 0
        d.line([(0, y), (W, y)], fill=(200, 60, 40, 120 if fort else 45), width=2 if fort else 1)
        if fort or a in (122, 131, 134):
            d.text((4, y - 22), f'{a} m', fill=(170, 40, 20, 255), font=POLICE)
    d.text((W / 2 - 420, 10), f'{nom}  —  1 carreau = 1 m  —  altitudes à gauche, distance au centre en bas',
           fill=(30, 30, 30, 255), font=TITRE)
    im = Image.alpha_composite(im.convert('RGBA'), calque).convert('RGB')
    im.save(chemin)
    print('quadrillé :', chemin)

# Dessins en aplats : une palette de 64 couleurs suffit et divise le poids des fichiers
for nom in PARAMS:
    chemin = os.path.join(DOSSIER, nom + '.png')
    Image.open(chemin).convert('RGB').quantize(64).save(chemin, optimize=True)
