"""Mesure la hauteur des bâtiments du domaine sur le nuage de points LiDAR HD.

Entrée : les dalles .laz de prive/lidar/ (hors de GitHub, voir
sources/A-RASSEMBLER.md). Sortie : plan-masse/hauteurs-lidar.csv, et les mêmes
valeurs dans site.geojson.

Méthode, pour chaque bâtiment :
- sol : points classés « sol » dans une bande de 1 à 6 m autour du contour ;
- toit : points classés « bâtiment » à l'intérieur du contour ;
- sommet : point le plus haut ; faîtage : 95 % des points du toit sont plus bas ;
  bas du toit : 10 % des points du toit sont plus bas. C'est une estimation de
  la gouttière, moins fiable sur les toits complexes.

Usage (depuis la racine du projet), après py -m pip install "laspy[lazrs]" :
    py plan-masse/outils/hauteurs_lidar_v1.py
    py plan-masse/outils/geojson_vers_js.py
"""
import csv, glob, json, math, os
import numpy as np
import laspy

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
SITE = os.path.join(ICI, 'site.geojson')
CSV = os.path.join(ICI, 'hauteurs-lidar.csv')
CLASSE_SOL, CLASSE_BATIMENT = 2, 6

# Lambert 93, formules de l'IGN
N, C, XS, YS, E = 0.7256077650, 11754255.426, 700000, 12655612.050, 0.0818191910435


def l93(lon, lat):
    p = math.radians(lat); s = math.sin(p)
    L = math.log(math.tan(math.pi / 4 + p / 2) * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    r = C * math.exp(-N * L); g = N * math.radians(lon - 3)
    return XS + r * math.sin(g), YS - r * math.cos(g)


def dans(x, y, anneau):
    """Pour chaque point (x, y), dit s'il est dans le polygone."""
    r = np.zeros(len(x), bool)
    for (x1, y1), (x2, y2) in zip(anneau, anneau[1:]):
        m = (y1 > y) != (y2 > y)
        r[m] ^= x[m] < (x2 - x1) * (y[m] - y1) / (y2 - y1) + x1
    return r


def distance_contour(x, y, anneau):
    """Distance de chaque point au contour du polygone."""
    d = np.full(len(x), np.inf)
    for (x1, y1), (x2, y2) in zip(anneau, anneau[1:]):
        dx, dy = x2 - x1, y2 - y1
        t = np.clip(((x - x1) * dx + (y - y1) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return d


with open(SITE, encoding='utf-8') as f:
    site = json.load(f)
bats = []
for f in site['features']:
    p = f['properties']
    if p.get('couche') == 'batiment' and p.get('domaine'):
        g = f['geometry']
        a = g['coordinates'][0][0] if g['type'] == 'MultiPolygon' else g['coordinates'][0]
        bats.append((f, [l93(q[0], q[1]) for q in a]))
tous = [q for _, a in bats for q in a]
X0, X1 = min(q[0] for q in tous) - 10, max(q[0] for q in tous) + 10
Y0, Y1 = min(q[1] for q in tous) - 10, max(q[1] for q in tous) + 10

morceaux = []
for chemin in sorted(glob.glob(os.path.join(RACINE, 'prive', 'lidar', '*.laz'))):
    with laspy.open(chemin) as lecteur:
        for ch in lecteur.chunk_iterator(2_000_000):
            x, y = np.asarray(ch.x), np.asarray(ch.y)
            m = (x >= X0) & (x < X1) & (y >= Y0) & (y < Y1)
            morceaux.append((x[m], y[m], np.asarray(ch.z)[m], np.asarray(ch.classification)[m]))
if not morceaux:
    raise SystemExit('Aucune dalle .laz dans prive/lidar/ : voir sources/A-RASSEMBLER.md')
x, y, z, c = (np.concatenate([m[i] for m in morceaux]) for i in range(4))

lignes = []
for f, a in bats:
    p = f['properties']
    xa = [q[0] for q in a]; ya = [q[1] for q in a]
    m = (x > min(xa) - 7) & (x < max(xa) + 7) & (y > min(ya) - 7) & (y < max(ya) + 7)
    xl, yl, zl, cl = x[m], y[m], z[m], c[m]
    dedans = dans(xl, yl, a)
    toit = zl[dedans & (cl == CLASSE_BATIMENT)]
    autour = (~dedans) & (cl == CLASSE_SOL)
    autour[autour] = distance_contour(xl[autour], yl[autour], a) <= 6
    autour[autour] &= distance_contour(xl[autour], yl[autour], a) >= 1
    sol = zl[autour]
    if len(toit) < 20 or len(sol) < 20:
        print('Trop peu de points :', p.get('nom'), len(toit), len(sol))
        continue
    sol_bas, sol_haut = np.percentile(sol, [5, 95])
    sommet = toit.max(); faite = np.percentile(toit, 95); bas = np.percentile(toit, 10)
    v = dict(sol_bas_m=round(float(sol_bas), 1), sol_haut_m=round(float(sol_haut), 1),
             sommet_alt_m=round(float(sommet), 1), sommet_depuis_sol_bas_m=round(float(sommet - sol_bas), 1),
             sommet_depuis_sol_haut_m=round(float(sommet - sol_haut), 1),
             faitage_m=round(float(faite - np.median(sol)), 1), bas_toit_m=round(float(bas - np.median(sol)), 1),
             points_toit=int(len(toit)))
    p['lidar'] = v
    lignes.append(dict(nom=p.get('nom'), surface_m2=p.get('surface_m2'), **v))

lignes.sort(key=lambda l: -l['sommet_depuis_sol_bas_m'])
with open(CSV, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0]))
    w.writeheader(); w.writerows(lignes)
with open(SITE, 'w', encoding='utf-8') as f:
    json.dump(site, f, ensure_ascii=False, separators=(',', ':'))
for l in lignes:
    print(l)
