"""Reverse les zones de l'éditeur (plan-masse/zones.json) dans le plan de masse (plan-masse/site.geojson).

Pourquoi : l'éditeur de zones (zones.html) est l'endroit où Hugues corrige les pelouses, allées, plates-bandes,
murs, ifs, arbres, eau et bois. Le plan de masse et la maquette 3D, eux, lisent site.geojson. Ce script fait le
lien : pour ces éléments-là, zones.json devient la référence et remplace ce que site.geojson contenait.

Ce qui est remplacé dans site.geojson : les couches sol, allee, mur, if, haie_taillee, arbre, eau, les haies
tracées à la main, et les bois entièrement dans la photo (les seuls que l'éditeur connaît).
Ce qui n'est pas touché : bâtiments, parcelles, courbes de niveau, chemins et haies IGN, grandes forêts.

Les arbres ajoutés dans l'éditeur n'ont pas de hauteur : on la mesure sur le LiDAR (point le plus haut dans le
rayon de la couronne), si numpy est disponible.

On peut le relancer après chaque enregistrement de l'éditeur. Chaîne complète (depuis la racine du projet) :
    py plan-masse/outils/zones_vers_site.py
    py plan-masse/outils/geojson_vers_js.py
    py plan-masse/outils/routes_v1.py          (routes IGN recalées sur la photo ; numpy et Pillow)
    py plan-masse/outils/sols_v1.py
    py maquette-3d/outils/preparer_donnees.py
"""
import json, os

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
DP = os.path.join(RACINE, 'sources', 'donnees-publiques')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
GW, GH = 1162, 1380                                   # grille LiDAR : 0,5 m par pixel
SOURCE = 'éditeur de zones'
# type de l'éditeur -> (couche du plan de masse, revêtement)
SURFACES = {'pelouse': ('sol', 'pelouse'), 'allee': ('sol', 'gravier'), 'plate_bande': ('sol', 'plate-bande'),
            'potager': ('sol', 'potager'), 'haie_taillee': ('haie_taillee', None), 'haie': ('haie_taillee', None),
            'bois': ('vegetation', None), 'eau': ('eau', None), 'batiment': ('batiment', None)}
LIGNES = {'mur': 'mur', 'haie': 'haie', 'allee': 'allee', 'bordure': 'haie', 'haie_taillee': 'haie', 'autre': 'autre'}     # une bordure basse : une petite haie

with open(os.path.join(ICI, 'zones.json'), encoding='utf-8') as f:
    zones = json.load(f)
with open(os.path.join(ICI, 'site.geojson'), encoding='utf-8') as f:
    site = json.load(f)
noms_types = {t['id']: t['nom'] for t in zones['types']}

try:
    import numpy as np
    mnh = np.clip(np.fromfile(os.path.join(DP, 'lidar-hd-mns-altitudes.bil'), '<f4').reshape(GH, GW)
                  - np.fromfile(os.path.join(DP, 'lidar-hd-mnt-altitudes.bil'), '<f4').reshape(GH, GW), 0, None)
except (ImportError, OSError):
    mnh = None


def hauteur_lidar(lon, lat, rayon):
    """Point le plus haut du LiDAR dans le rayon de la couronne (au moins 1,5 m autour du point)."""
    if mnh is None:
        return None
    x, y, r = (lon - O) / (E - O) * GW, (N - lat) / (N - S) * GH, max(3, round(rayon * 2))
    fen = mnh[max(0, int(y) - r):int(y) + r + 1, max(0, int(x) - r):int(x) + r + 1]
    return round(float(fen.max()), 1) if fen.size else None


dans_photo = lambda c: O <= c[0] <= E and S <= c[1] <= N


def remplace(f):
    p, g = f['properties'], f['geometry']
    c = p.get('couche')
    if p.get('source') == SOURCE or c in ('sol', 'allee', 'mur', 'if', 'buisson', 'haie_taillee', 'arbre', 'eau'):
        return True
    if c == 'haie' and p.get('source') == 'tracé photo IGN':
        return True
    if c == 'vegetation':                             # mêmes bois que ceux envoyés à l'éditeur par zones_initiales.py
        parties = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        return all(dans_photo(q) for part in parties for q in part[0])
    return False


avant = len(site['features'])
site['features'] = [f for f in site['features'] if not remplace(f)]
retires = avant - len(site['features'])

compte, mesures = {}, 0
for z in zones['features']:
    p, g = z['properties'], z['geometry']
    t, forme = p['type'], g['type']
    q = dict(nom=p.get('nom') or noms_types.get(t, t), zone=p['id'], source=SOURCE,
             certitude='validé par Hugues' if p.get('statut') == 'validé' else 'à vérifier')
    if p.get('notes'):
        q['notes'] = p['notes']
    if p.get('hauteur') is not None:
        q['hauteur'] = p['hauteur']
    for cle in ('plante', 'culture', 'altitude_sommet'):   # bordures, rangs du potager, murs de niveau (m NGF)
        if p.get(cle):
            q[cle] = p[cle]
    if forme == 'Polygon':
        q['couche'], rev = SURFACES.get(t, ('sol', noms_types.get(t, t)))     # type créé dans l'éditeur : un sol
        if rev:
            q['revetement'] = rev
    elif forme == 'LineString':
        q['couche'] = LIGNES.get(t, 'mur')
        if p.get('largeur_m') is not None:
            q['largeur_m'] = p['largeur_m']
        if q['couche'] == 'allee':
            q['revetement'] = 'gravier'
    else:
        # un point d'un autre type (« Autre »…) n'est pas un arbre : il reste au plan de masse, sans effet en 3D
        q['couche'] = t if t in ('if', 'arbre', 'osier', 'buisson') else 'point_' + t
        q['rayon_couronne'] = p.get('rayon') or (1 if t == 'if' else (1.5 if t == 'buisson' else (2 if t == 'osier' else 4)))
        if 'ajout' in (p.get('origine') or '') or t == 'osier':
            q['ajout_editeur'] = True                 # la maquette vérifie que le LiDAR a bien vu cet arbre
        if 'hauteur' not in q and t != 'buisson':
            h = hauteur_lidar(*g['coordinates'], q['rayon_couronne'])
            if h is not None:
                q['hauteur'], q['hauteur_source'] = h, 'LiDAR HD'
                mesures += 1
    site['features'].append({'type': 'Feature', 'geometry': g, 'properties': q})
    cle = q['couche'] + (' / ' + q['revetement'] if q.get('revetement') else '')
    compte[cle] = compte.get(cle, 0) + 1

site['metadata']['zones'] = 'zones.json, version ' + str(zones.get('version'))
with open(os.path.join(ICI, 'site.geojson'), 'w', encoding='utf-8') as f:
    json.dump(site, f, ensure_ascii=False, separators=(',', ':'))
print(retires, 'éléments retirés de site.geojson,', len(zones['features']), 'zones ajoutées')
for cle in sorted(compte):
    print(f'  {cle:22s} {compte[cle]}')
print('hauteurs mesurées sur le LiDAR :', mesures if mnh is not None else 'aucune (numpy ou LiDAR absent)')
