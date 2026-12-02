"""Génère une première version de plan-masse/site.geojson à partir des
données publiques rangées dans sources/donnees-publiques/.

Ce script ne sert qu'une fois (ou pour repartir de zéro) : ensuite,
site.geojson est corrigé à la main et devient la référence.

Usage (depuis la racine du projet) :
    py plan-masse/outils/generer_site_v1.py
Bibliothèques : numpy, contourpy  (py -m pip install --user numpy contourpy)
"""
import json, math, os
import numpy as np
import contourpy

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DP = os.path.join(RACINE, 'sources', 'donnees-publiques')
SORTIE = os.path.join(RACINE, 'plan-masse', 'site.geojson')

# Emprise commune à toutes les images et grilles téléchargées
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
GW, GH = 1162, 1380            # taille des grilles LiDAR


def lire(nom):
    with open(os.path.join(DP, nom), encoding='utf-8') as f:
        return json.load(f)['features']


def anneaux(g):
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    return [p[0] for p in polys]


def dans(pt, anneau):
    x, y = pt
    c = False
    for i in range(len(anneau)):
        x1, y1 = anneau[i][:2]
        x2, y2 = anneau[i - 1][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def centre(g):
    a = anneaux(g)[0]
    return (sum(p[0] for p in a) / len(a), sum(p[1] for p in a) / len(a))


def arrondir(g, n=6):          # 6 décimales ≈ 10 cm : largement assez précis
    def r(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], n), round(c[1], n)]
        return [r(k) for k in c]
    return {'type': g['type'], 'coordinates': r(g['coordinates'])}


# --- Parcelles du domaine -------------------------------------------------
NOMS_PARCELLES = {
    '0306': 'château', '0307': 'écuries', '0308': 'chapelle', '0309': "abri de l'âne",
    '0310': 'chenil', '0216': 'Basse Cour', '0262': 'Basse Cour', '0082': 'Maison de la Grille',
    '0083': 'Maison de la Grille', '0312': 'Maison de la Grille', '0213': 'parc', '0091': 'jardin potager',
    '0095': 'douve', '0097': 'le long du mur vers Saint-Julien', '0099': 'étang droit',
    '0210': 'prés, 2 nouveaux étangs', '0094': 'bois rond', '0085': 'bois des ruches',
    '0096': "champ de l'allée principale",
}
parcelles = lire('cadastre-parcelles-domaine.geojson')

# --- Grilles LiDAR -----------------------------------------------------------
mns = np.fromfile(os.path.join(DP, 'lidar-hd-mns-altitudes.bil'), '<f4').reshape(GH, GW)
mnt = np.fromfile(os.path.join(DP, 'lidar-hd-mnt-altitudes.bil'), '<f4').reshape(GH, GW)
mnh = np.clip(mns - mnt, 0, None)


def lonlat(ix, iy):
    return O + (ix + .5) / GW * (E - O), N - (iy + .5) / GH * (N - S)


def pixel(lon, lat):
    return int((lon - O) / (E - O) * GW), int((N - lat) / (N - S) * GH)


PIX_M = (E - O) * 111320 * math.cos(math.radians(48.06)) / GW   # ≈ 0,5 m


def masque(anneau):
    """Pixels de la grille à l'intérieur d'un polygone."""
    xs = [p[0] for p in anneau]; ys = [p[1] for p in anneau]
    x0, y0 = pixel(min(xs), max(ys)); x1, y1 = pixel(max(xs), min(ys))
    out = []
    for iy in range(max(y0, 0), min(y1 + 1, GH)):
        for ix in range(max(x0, 0), min(x1 + 1, GW)):
            if dans(lonlat(ix, iy), anneau):
                out.append((iy, ix))
    return out


features = []


def ajouter(geom, **prop):
    features.append({'type': 'Feature', 'geometry': arrondir(geom), 'properties': prop})


# --- Bâtiments ---------------------------------------------------------------
NOMS = {'château': 'Château', 'chapelle': 'Chapelle', 'écuries': 'Écuries',
        'Basse Cour': 'Basse Cour', 'Maison de la Grille': 'Maison de la Grille',
        'chenil': 'Chenil', "abri de l'âne": "Abri de l'âne"}
for f in lire('bdtopo-batiments-zone.geojson'):
    p = f['properties']; g = f['geometry']; c = centre(g)
    parc = next((q['properties']['numero'] for q in parcelles
                 if any(dans(c, a) for a in anneaux(q['geometry']))), None)
    role = NOMS_PARCELLES.get(parc)
    nom = NOMS.get(role)
    a0 = anneaux(g)[0]
    surface = abs(sum((a0[i][0] - a0[i - 1][0]) * (a0[i][1] + a0[i - 1][1]) for i in range(len(a0)))) / 2 \
        * 111320 ** 2 * math.cos(math.radians(48.06))
    if role == 'Basse Cour' and surface < 60:
        nom = 'Annexe (à identifier)'
    if p.get('nature') == 'Château': nom = 'Château'
    if p.get('nature') == 'Chapelle': nom = 'Chapelle'
    px = [mnh[iy, ix] for iy, ix in masque(anneaux(g)[0])]
    h_max = round(float(np.percentile(px, 98)), 1) if px else None
    sol = p.get('altitude_minimale_sol')
    ajouter(g, couche='batiment', nom=nom or ('Annexe' if parc else 'Bâtiment voisin'),
            domaine=bool(parc), parcelle=('D ' + parc.lstrip('0')) if parc else None,
            surface_m2=round(surface), hauteur_gouttiere=p.get('hauteur'), hauteur_max_lidar=h_max,
            altitude_sol=sol, nature_bdtopo=p.get('nature'), usage=p.get('usage_1'),
            date_estimee=(p.get('date_d_apparition') or '')[:4] or None,
            source='IGN BD TOPO + LiDAR HD', certitude='contour sûr, nom à vérifier' if nom is None and parc else 'sûr')

# --- Parcelles (contours) ------------------------------------------------------
for q in parcelles:
    n = q['properties']['numero']
    ajouter(q['geometry'], couche='parcelle', nom='D ' + n.lstrip('0'),
            usage=NOMS_PARCELLES.get(n), surface_m2=q['properties']['contenance'], source='cadastre')

# --- Eau -------------------------------------------------------------------------
def dans_emprise(c):
    return O < c[0] < E and S < c[1] < N


for f in lire('bdtopo-surface-hydrographique.geojson'):
    c = centre(f['geometry'])
    if not dans_emprise(c):
        continue          # grandes surfaces d'eau lointaines : inutiles et lourdes
    nom = 'Douve' if any(dans(c, a) for q in parcelles if q['properties']['numero'] == '0095'
                         for a in anneaux(q['geometry'])) else 'Étang'
    if f['properties'].get('nature') == 'Réservoir-bassin': nom = 'Bassin'
    ajouter(f['geometry'], couche='eau', nom=nom, nature_bdtopo=f['properties'].get('nature'),
            source='IGN BD TOPO', certitude='à vérifier')
for f in lire('bdtopo-troncon-hydrographique.geojson'):
    ajouter(f['geometry'], couche='ruisseau', nom='Écoulement', nature_bdtopo=f['properties'].get('nature'),
            source='IGN BD TOPO')

# --- Chemins -----------------------------------------------------------------------
for f in lire('bdtopo-troncon-de-route.geojson'):
    p = f['properties']
    ajouter(f['geometry'], couche='chemin', nom=p.get('cpx_toponyme_route_nommee') or p.get('nature'),
            nature_bdtopo=p.get('nature'), largeur_m=p.get('largeur_de_chaussee'), source='IGN BD TOPO')

# --- Végétation -----------------------------------------------------------------------
for f in lire('bdtopo-zone-de-vegetation.geojson'):
    ajouter(f['geometry'], couche='vegetation', nom=f['properties'].get('nature'), source='IGN BD TOPO')
for f in lire('bdtopo-haie.geojson'):
    ajouter(f['geometry'], couche='haie', nom='Haie', source='IGN BD TOPO')

# --- Grands arbres isolés (sommets du LiDAR) ----------------------------------------------
bois = [a for f in lire('bdtopo-zone-de-vegetation.geojson') if f['properties'].get('nature') != 'Haie'
        for a in anneaux(f['geometry'])]
bati = [a for f in lire('bdtopo-batiments-zone.geojson') for a in anneaux(f['geometry'])]
R = int(5 / PIX_M)                     # un sommet = le plus haut dans un rayon de 5 m
arbres = 0
for iy in range(R, GH - R, 2):
    for ix in range(R, GW - R, 2):
        h = mnh[iy, ix]
        if h < 8: continue
        fen = mnh[iy - R:iy + R + 1, ix - R:ix + R + 1]
        if h < fen.max(): continue
        pt = lonlat(ix, iy)
        if any(dans(pt, a) for a in bois) or any(dans(pt, a) for a in bati): continue
        couronne = int((fen > 0.5 * h).sum())
        rayon = round(math.sqrt(couronne / math.pi) * PIX_M, 1)
        ajouter({'type': 'Point', 'coordinates': list(pt)}, couche='arbre', nom='Arbre',
                hauteur=round(float(h), 1), rayon_couronne=rayon, source='LiDAR HD (détection automatique)',
                certitude='à vérifier')
        arbres += 1

# --- Courbes de niveau (sol nu, tous les 1 m) ------------------------------------------------
gen = contourpy.contour_generator(z=mnt.astype(float), name='serial')
for niveau in range(int(mnt[mnt > 0].min()) + 1, int(mnt.max()) + 1):
    for ligne in gen.lines(niveau):
        if len(ligne) < 30: continue                       # petites boucles : bruit
        coords = [list(lonlat(x, y)) for x, y in ligne[::8]]  # un point tous les ~4 m suffit
        ajouter({'type': 'LineString', 'coordinates': coords}, couche='courbe', altitude=niveau,
                maitresse=(niveau % 5 == 0), source='LiDAR HD')

out = {'type': 'FeatureCollection',
       'metadata': {'titre': 'La Renaudière — plan de masse', 'version': 'v1 (générée automatiquement)',
                    'emprise': [O, S, E, N],
                    'sources': 'IGN BD TOPO, IGN LiDAR HD, cadastre Etalab — Licence Ouverte 2.0'},
       'features': features}
with open(SORTIE, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
import collections
print(collections.Counter(f['properties']['couche'] for f in features))
print('arbres isolés :', arbres, '| taille :', os.path.getsize(SORTIE) // 1024, 'ko')
