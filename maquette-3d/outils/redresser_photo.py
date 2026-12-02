"""Redresse une photo calée sur le sol LiDAR : une vue du dessus, à l'échelle, nord en haut.

Pourquoi : une fois l'appareil d'une photo calé (caler_photo.py), chaque pixel du sol correspond à un seul point du
terrain, celui où le rayon de l'appareil touche le sol LiDAR. En faisant l'inverse pour chaque case d'une grille au
sol, on obtient une « photo vue du ciel » où l'on mesure directement en mètres les bords de pelouses, d'allées, les
marches. Seul le sol est juste : un objet qui dépasse (if, muret, arbre) est étiré vers le fond de l'image.
Précision : environ D² / (h × f) mètres par pixel de la photo (D distance, h hauteur de l'appareil au-dessus du sol,
f focale en px) ; depuis la lucarne nord (h ≈ 9,5 m), ~0,1 m à 30 m et ~0,3 m à 55 m.

Usage (depuis la racine du projet) :
    py maquette-3d/outils/redresser_photo.py ifs-lucarne [ifs-perron ...] [--cadre E0 E1 N0 N1] [--pas 0.05]
écrit maquette-3d/elevations/photo-<nom>-redressee.jpg (photo seule) et -redressee-zones.jpg (grille de 5 m,
zones de l'éditeur, ifs). Repère : 'monde' de caler_photo.py (est, nord en m depuis l'origine de la maquette).
Bibliothèques : numpy, scipy, Pillow
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
ELEV = os.path.join(ICI, 'elevations')
LON0, LAT0 = -0.00464, 48.05974                                   # origine de la maquette (comme preparer_donnees.py)
KX, KZ = 111320 * math.cos(math.radians(48.06)), 111320
COULEURS = {'pelouse': (0, 160, 0), 'allee': (255, 120, 0), 'mur': (255, 0, 255), 'if': (0, 200, 230)}


def grille_sol(E0, E1, N0, N1):
    """Sol LiDAR (classe 2) : médiane des 30 points les plus proches sur une grille de 0,5 m."""
    L = np.load(os.path.join(RACINE, 'prive', 'drone', 'test1', 'calage', 'lidar150.npy'))
    g = L[L[:, 3].astype(int) == 2]
    arbre = cKDTree(np.column_stack([g[:, 0], -g[:, 2]]))
    ge, gn = np.arange(E0 - 1, E1 + 1.5, 0.5), np.arange(N0 - 1, N1 + 1.5, 0.5)
    GE, GN = np.meshgrid(ge, gn)
    _, i = arbre.query(np.column_stack([GE.ravel(), GN.ravel()]), k=30)
    return RegularGridInterpolator((gn, ge), np.median(g[:, 1][i], axis=1).reshape(GE.shape))


def redresser(nom, c, sol, E0, E1, N0, N1, pas):
    es = np.arange(E0, E1, pas) + pas / 2
    ns = np.arange(N1, N0, -pas) - pas / 2
    EE, NN = np.meshgrid(es, ns)
    ZZ = sol(np.column_stack([NN.ravel(), EE.ravel()])).reshape(EE.shape)
    C = np.array(c['C']); dr, ht, av = (np.array(v) for v in c['R'])
    ph = np.asarray(Image.open(os.path.join(RACINE, c['fichier'])).convert('RGB')).astype(float)
    X = np.stack([EE - C[0], NN - C[1], ZZ - C[2]], -1)
    pa = X @ av
    u = c['W'] / 2 + c['f'] * (X @ dr) / pa
    v = c['H'] / 2 - c['f'] * (X @ ht) / pa
    ok = (pa > 2) & (u >= 0) & (u < c['W'] - 1) & (v >= 0) & (v < c['H'] - 1)
    ui, vi = np.clip(u, 0, c['W'] - 2), np.clip(v, 0, c['H'] - 2)
    u0, v0 = np.floor(ui).astype(int), np.floor(vi).astype(int)
    fu, fv = (ui - u0)[..., None], (vi - v0)[..., None]
    pix = (ph[v0, u0] * (1 - fu) * (1 - fv) + ph[v0, u0 + 1] * fu * (1 - fv)
           + ph[v0 + 1, u0] * (1 - fu) * fv + ph[v0 + 1, u0 + 1] * fu * fv)
    out = np.full(EE.shape + (3,), 255, np.uint8)
    out[ok] = pix[ok].astype(np.uint8)
    return Image.fromarray(out)


def annoter(im, E0, E1, N0, N1, pas):
    im = im.copy(); D = ImageDraw.Draw(im)
    P = lambda e, n: ((e - E0) / pas, (N1 - n) / pas)
    for e in range(math.ceil(E0 / 5) * 5, int(E1) + 1, 5):
        D.line([P(e, N0), P(e, N1)], fill=(150, 150, 255)); D.text(P(e + 0.2, N1 - 0.3), str(e), fill=(0, 0, 200))
    for n in range(math.ceil(N0 / 5) * 5, int(N1) + 1, 5):
        D.line([P(E0, n), P(E1, n)], fill=(150, 150, 255)); D.text(P(E0 + 0.2, n), str(n), fill=(0, 0, 200))
    zones = json.load(open(os.path.join(RACINE, 'plan-masse', 'zones.json'), encoding='utf-8'))
    loc = lambda q: P((q[0] - LON0) * KX, (q[1] - LAT0) * KZ)
    for f in zones['features']:
        p, g = f['properties'], f['geometry']
        col = COULEURS.get(p.get('type'))
        if not col: continue
        t, cc = g['type'], g['coordinates']
        if t == 'Point':
            x, y = loc(cc); D.ellipse([x - 8, y - 8, x + 8, y + 8], outline=col, width=3); continue
        for r in [cc[0]] if t == 'Polygon' else [cc] if t == 'LineString' else [q[0] for q in cc] if t == 'MultiPolygon' else []:
            D.line([loc(q) for q in r], fill=col, width=3)
    return im


if __name__ == '__main__':
    a = sys.argv[1:]
    cadre, pas = [-45, 30, 12, 72], 0.05
    if '--cadre' in a:
        k = a.index('--cadre'); cadre = list(map(float, a[k + 1:k + 5])); del a[k:k + 5]
    if '--pas' in a:
        k = a.index('--pas'); pas = float(a[k + 1]); del a[k:k + 2]
    cal = json.load(open(os.path.join(ELEV, 'photos-calage.json'), encoding='utf-8'))
    sol = grille_sol(*cadre)
    for nom in a:
        im = redresser(nom, cal[nom], sol, *cadre, pas)
        im.save(os.path.join(ELEV, 'photo-%s-redressee.jpg' % nom), quality=92)
        annoter(im, *cadre, pas).save(os.path.join(ELEV, 'photo-%s-redressee-zones.jpg' % nom), quality=88)
        print('écrit photo-%s-redressee.jpg et -redressee-zones.jpg (%d x %d px, %.2f m/px)' % (nom, im.width, im.height, pas))
