"""Mesure les tours et les toits du château sur le LiDAR brut, avec TOUS les points.

Pourquoi : hauteurs_lidar_v1.py ne garde que la classe « bâtiment » (6). Or l'IGN a classé
les tours ouest en végétation (4, 5), la tour d'escalier et la tour octogonale en « non
classé » (1) : elles manquaient dans la première mesure.

Méthode : tous les points sauf le sol (classe 2), dans les coordonnées de la maquette
(x vers l'est, z vers le sud, mètres autour du centre du château, comme
maquette-3d/outils/preparer_donnees.py). Pour chaque élément : point le plus haut et sa
position. Sur un toit pointu, c'est une valeur basse : le laser rate souvent la pointe
et l'épi. Les arbres autour des tours ouest culminent vers 131 m, sous les toits des
tours : ils ne faussent pas le sommet.

Sorties : plan-masse/hauteurs-tours-lidar.csv, et prive/hauteurs-tours-lidar.png
(carte des hauteurs vue du dessus, contours de la maquette en noir).

Usage (depuis la racine du projet) :  py plan-masse/outils/hauteurs_tours_lidar.py
"""
import csv, glob, math, os
import numpy as np
import laspy

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV = os.path.join(RACINE, 'plan-masse', 'hauteurs-tours-lidar.csv')
PNG = os.path.join(RACINE, 'prive', 'hauteurs-tours-lidar.png')

# Lambert 93, formules de l'IGN ; centre et échelles de la maquette
N_, C_, XS, YS, E = 0.7256077650, 11754255.426, 700000, 12655612.050, 0.0818191910435
LON0, LAT0 = -0.00464, 48.05974
KX, KZ = 111320 * math.cos(math.radians(48.06)), 111320


def l93(lon, lat):
    p = math.radians(lat); s = math.sin(p)
    L = math.log(math.tan(math.pi / 4 + p / 2) * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    r = C_ * math.exp(-N_ * L); g = N_ * math.radians(lon - 3)
    return XS + r * math.sin(g), YS - r * math.cos(g)


def dans(px, pz, poly):
    r = np.zeros(len(px), bool); q = poly + poly[:1]
    for (x1, z1), (x2, z2) in zip(q, q[1:]):
        m = (z1 > pz) != (z2 > pz)
        r[m] ^= px[m] < (x2 - x1) * (pz[m] - z1) / (z2 - z1) + x1
    return r


# Formes de la maquette (maquette-3d/chateau.js et blender/chateau.py)
CORPS = [(-13.76, -3.56), (9, -6.79), (10.04, 3.12), (-11.83, 6.23)]
PAVILLON = [(8.56, -9.02), (17.56, -10.35), (18.9, -0.56), (9.95, 0.7)]
ESCALIER = [(-2.53, 4.68), (2.98, 4.34), (3.27, 9.02), (-1.34, 9.46)]
CHEMINEES = [(-14.4, 1.4), (-10.4, -0.2), (-6.7, -0.4), (-1, -1.6), (4.4, -2.6), (10.8, -4.2)]
ELEMENTS = [  # nom, forme, sommet et gouttière de la maquette
    ('Corps de logis (faîtage)', 'corps', 136.0, 130.9),
    ('Pavillon est', PAVILLON, 142.1, 133.5),
    ('Tour octogonale', (12.9, 2.5, 2.9), 141.0, 133.0),
    ('Tour ronde nord-ouest', (-16.3, -2.0, 2.45), 140.5, 134.0),
    ('Tour ronde sud-ouest', (-15.5, 6.1, 2.45), 139.5, 133.3),
    ("Tour d'escalier", ESCALIER, 137.5, 132.8),
    ('Tourelle de brique', (4.0, 2.4, 1.35), 138.8, 134.2),
]

# --- Lecture des points autour du château ---
cx, cy = l93(LON0, LAT0)
ex = np.subtract(l93(LON0 + 1 / KX, LAT0), (cx, cy))
ez = np.subtract(l93(LON0, LAT0 - 1 / KZ), (cx, cy))
M = np.linalg.inv(np.column_stack([ex, ez]))
morceaux = []
for chemin in sorted(glob.glob(os.path.join(RACINE, 'prive', 'lidar', '*.laz'))):
    with laspy.open(chemin) as lecteur:
        for ch in lecteur.chunk_iterator(3_000_000):
            X, Y = np.asarray(ch.x), np.asarray(ch.y)
            m = (abs(X - cx) < 50) & (abs(Y - cy) < 50)
            if m.any():
                lx, lz = M @ np.vstack([X[m] - cx, Y[m] - cy])
                morceaux.append(np.column_stack([lx, lz, np.asarray(ch.z)[m], np.asarray(ch.classification)[m]]))
if not morceaux:
    raise SystemExit('Aucune dalle .laz dans prive/lidar/ : voir sources/A-RASSEMBLER.md')
x, z, h, c = np.concatenate(morceaux).T
pas_sol = c != 2

# --- Mesures ---
lignes = []
for nom, forme, m_sommet, m_gout in ELEMENTS:
    if forme == 'corps':
        # Faîtage : hors cheminées, tourelle et tour d'escalier ; médiane des maxima par tranche de 2 m
        m = pas_sol & dans(x, z, CORPS) & ~dans(x, z, PAVILLON) & ~dans(x, z, ESCALIER)
        for a, b in CHEMINEES:
            m &= ~((abs(x - a) < 1.3) & (abs(z - b) < 1.3))
        m &= np.hypot(x - 4.0, z - 2.4) > 2.0
        maxi = [h[m & (x >= x0) & (x < x0 + 2)].max() for x0 in range(-12, 10, 2) if (m & (x >= x0) & (x < x0 + 2)).any()]
        sommet = float(np.median(maxi)); i = None
    else:
        m = pas_sol & (dans(x, z, forme) if isinstance(forme, list) else np.hypot(x - forme[0], z - forme[1]) < forme[2])
        i = int(np.argmax(np.where(m, h, -1e9))); sommet = float(h[i])
    classes = dict(zip(*np.unique(c[m].astype(int), return_counts=True)))
    lignes.append(dict(
        element=nom, sommet_lidar_m=round(sommet, 1), sommet_maquette_m=m_sommet,
        ecart_m=round(sommet - m_sommet, 1),
        x_sommet=round(float(x[i]), 1) if i is not None else '', z_sommet=round(float(z[i]), 1) if i is not None else '',
        points=int(m.sum()), classes=' '.join(f'{k}:{v}' for k, v in sorted(classes.items()))))

with open(CSV, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0]))
    w.writeheader(); w.writerows(lignes)
for l in lignes:
    print(l)

# --- Carte vue du dessus (privée) ---
try:
    from PIL import Image, ImageDraw
except ImportError:
    raise SystemExit('Pillow absent : pas de carte (le CSV est écrit).')
X0, X1, Z0, Z1, S = -26, 26, -20, 20, 14
m = pas_sol & (x > X0) & (x < X1) & (z > Z0) & (z < Z1)
g = np.full(((Z1 - Z0) * 2, (X1 - X0) * 2), np.nan)
o = np.argsort(h[m]); g[((z[m] - Z0) * 2).astype(int)[o], ((x[m] - X0) * 2).astype(int)[o]] = h[m][o]
t = np.clip((np.nan_to_num(g) - 128) / 15, 0, 1)
rgb = np.stack([np.clip(1.5 - abs(4 * t - k), 0, 1) for k in (3, 2, 1)], -1) * 255
rgb = np.where(np.isnan(g)[..., None], 235, rgb).astype(np.uint8)
im = Image.fromarray(rgb).resize(((X1 - X0) * S, (Z1 - Z0) * S), Image.NEAREST); d = ImageDraw.Draw(im)
P_ = lambda a, b: ((a - X0) * S, (b - Z0) * S)
for poly in (CORPS, PAVILLON, ESCALIER):
    d.line([P_(*p) for p in poly + poly[:1]], fill='black', width=2)
for _, f_, *_ in ELEMENTS:
    if isinstance(f_, tuple):
        d.ellipse([P_(f_[0] - f_[2], f_[1] - f_[2]), P_(f_[0] + f_[2], f_[1] + f_[2])], outline='black', width=2)
for l in lignes:
    if l['x_sommet'] != '':
        a, b = P_(l['x_sommet'], l['z_sommet'])
        d.line([a - 6, b - 6, a + 6, b + 6], fill='white', width=3)
        d.line([a - 6, b + 6, a + 6, b - 6], fill='white', width=3)
d.text((8, 8), 'Tous points sauf sol, nord en haut, carreaux de 2 m. Bleu 128 m -> rouge 143 m. Croix blanche : point le plus haut.', fill='black')
im.save(PNG)
print('Carte :', PNG)
