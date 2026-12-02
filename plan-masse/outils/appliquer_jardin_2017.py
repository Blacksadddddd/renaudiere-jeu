# -*- coding: utf-8 -*-
"""Reporte le plan 2D validé du jardin de l'été 2017 (plan-jardin-2017-v3) dans plan-masse/zones.json.

Pourquoi : zones.json est la référence de la maquette et du jeu. Le plan v3 a été validé par Hugues
le 20 nov. 2026 ; ce script en recopie les éléments, une fois, de façon relançable sans doublon
(chaque élément ajouté porte origine = ORIGINE et est remplacé à chaque passage).

Ce qu'il fait :
- allée le long des Écuries (z246) élargie jusqu'au pied du bâtiment ;
- allée nord continue (des Écuries jusqu'à l'allée du mur nord z018) ;
- pelouse qui comble les vides de la partie est (entre l'allée de la pergola et la pelouse sud) ;
- haie de buis de la piscine (z113) en U ouvert au nord, refermée au nord avec un passage pour le portillon ;
- portillon de la piscine ;
- anciennes bordures (z248-z256, z417, z418) remplacées par des bordures buis / lavande / oreilles de lapin ;
- rangs du potager (courgettes, persil, potirons, rhubarbe, groseilliers, framboisiers) ;
- notes des arbres : pommiers le long de la pergola est, arbres d'ombrage taillés en ombrelle (z198-z203).

Usage (depuis la racine du projet) :
    py plan-masse/outils/appliquer_jardin_2017.py
puis la chaîne habituelle : zones_vers_site.py, geojson_vers_js.py, sols_v1.py, maquette-3d/outils/preparer_donnees.py
"""
import io, json, math, os

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHEMIN = os.path.join(ICI, 'zones.json')
ORIGINE = 'plan 2D jardin été 2017 v3 (validé par Hugues le 20 nov. 2026)'
SOURCE_ID = 'user-decision-renaudiere-jardin-2017-v3-2026-11-20'

# Même repère local que plan_jardin_2017.py
LON0, LAT0 = -0.00425, 48.06005
KX = math.cos(math.radians(LAT0)) * 111320.0
KY = 110574.0
def ll(x, y):
    return [round(LON0 + x / KX, 7), round(LAT0 + y / KY, 7)]

brut = io.open(CHEMIN, encoding='utf-8', newline='').read()
crlf = '\r\n' in brut
zones = json.loads(brut)
F = zones['features']
parid = {f['properties']['id']: f for f in F}

# 1. On retire ce qu'un passage précédent avait ajouté, et les anciennes bordures remplacées
REMPLACEES = {'z248', 'z249', 'z250', 'z251', 'z252', 'z253', 'z254', 'z255', 'z256', 'z417', 'z418'}
F[:] = [f for f in F if f['properties'].get('origine') != ORIGINE and f['properties']['id'] not in REMPLACEES]
parid = {f['properties']['id']: f for f in F}

def prochain_id():
    n = max(int(f['properties']['id'][1:]) for f in F if f['properties']['id'][1:].isdigit())
    return f'z{n + 1:03d}'

def ajouter(geom_type, pts, **props):
    coords = [ll(*q) for q in pts]
    if geom_type == 'Polygon':
        if coords[0] != coords[-1]:
            coords.append(coords[0])
        coords = [coords]
    p = dict(id=prochain_id(), nom='', type='autre', statut='à vérifier', origine=ORIGINE, notes='')
    p.update(props)
    F.append({'type': 'Feature', 'geometry': {'type': geom_type, 'coordinates': coords}, 'properties': p})

def poly(fid, pts):
    c = [ll(*q) for q in pts]
    c.append(c[0])
    parid[fid]['geometry'] = {'type': 'Polygon', 'coordinates': [c]}

# 2. Allée le long des Écuries jusqu'au pied du bâtiment, puis jusqu'aux haies z401 / z399 au sud
poly('z246', [(6.7, 19.4), (11.2, 19.4), (11.2, -46.2), (7.6, -46.2), (7.4, -32.3), (7.3, -3.0), (7.2, -0.8), (6.6, 21.0)])
parid['z246']['properties']['notes'] = ("Hugues, 10 nov. 2026 : elle longe les écuries jusqu'en bas. 20 nov. 2026 : va jusqu'au pied "
                                        "des Écuries ; lavandes côté est [Source: " + SOURCE_ID + "].")

# 3. Allée nord continue, au pied de la Maison du jardinier, du mur et des annexes, jusqu'à z018
ajouter('Polygon', [(6.6, 21.5), (17.1, 22.1), (17.7, 22.9), (32.5, 24.1), (41.7, 24.7), (41.8, 26.1), (46.6, 25.9),
                    (46.6, 23.9), (47.9, 21.4), (32.4, 20.2), (31.5, 18.8), (28.6, 17.7), (11.2, 16.4), (11.2, 19.4), (6.7, 19.4)],
        type='allee', nom='Allée nord du jardin (des Écuries à la piscine)',
        notes="Gravier jusqu'au pied de la Maison du jardinier, du mur et des annexes ; buis des deux côtés à l'ouest (Hugues, 20 nov. 2026).")

# 4. Pelouse qui comble les vides de la partie est
ajouter('Polygon', [(31.5, -16.3), (67.0, -13.6), (67.0, -10.3), (71.8, -10.9), (71.8, -16.5), (43.5, -18.7), (32.7, -19.2),
                    (31.8, -32.5), (31.9, -46.9), (31.5, -47.0)],
        type='pelouse', nom="Pelouse entre l'allée des arceaux est et la pelouse sud")

# 5. Haie de buis de la piscine : U ouvert au nord, refermé au nord avec un passage de 1,8 m pour le portillon
h113 = parid['z113']['properties']
parid['z113']['geometry'] = {'type': 'LineString', 'coordinates': [ll(*q) for q in
                             [(39.4, 20.7), (32.4, 20.2), (34.0, 3.5), (48.9, 4.8), (47.9, 21.4), (41.2, 20.9)]]}
h113['nom'] = 'Haie de buis autour de la piscine'
h113['largeur_m'] = 0.9
h113['plante'] = 'buis'
h113['notes'] = ("Hugues, 20 nov. 2026 : les buis font un U autour de la piscine ; au nord, le buis de l'allée nord ferme "
                 "l'accès avec un portillon [Source: " + SOURCE_ID + "]. Hauteur supposée.")
ajouter('LineString', [(39.4, 20.7), (41.2, 20.9)], type='autre', nom='Portillon de la piscine', hauteur=1.2, largeur_m=0.1,
        notes='Deux vantaux de bois dans la haie de buis nord de la piscine.')

# 6. Bordures basses
BUIS = dict(plante='buis', hauteur=0.45, largeur_m=0.45)
LAV = dict(plante='lavande', hauteur=0.55, largeur_m=0.6)
OREI = dict(plante='oreilles de lapin', hauteur=0.25, largeur_m=0.4)
def bordure(a, b, style, nom):
    ajouter('LineString', [a, b], type='bordure', nom=nom, **style)
bordure((11.2, -14.5), (28.6, -13.2), BUIS, "Bordure de buis, allée des arceaux du potager (nord)")
bordure((11.2, -17.8), (28.6, -16.5), BUIS, "Bordure de buis, allée des arceaux du potager (sud)")
bordure((31.5, -12.9), (67.0, -10.3), BUIS, "Bordure de buis, allée des arceaux est (nord)")
bordure((31.5, -16.3), (67.0, -13.6), BUIS, "Bordure de buis, allée des arceaux est (sud)")
for x in (28.6, 31.5):
    bordure((x, -12.9), (x, -9.4), BUIS, "Croix de buis sur l'allée centrale (nord)")
    bordure((x, -16.3), (x, -19.8), BUIS, "Croix de buis sur l'allée centrale (sud)")
    bordure((x, 18.8), (x, -9.4), OREI, "Oreilles de lapin, allée centrale nord-sud (nord)")
    bordure((x, -19.8), (x, -47.0), OREI, "Oreilles de lapin, allée centrale nord-sud (sud)")
for a, b in ((19.4, 2.4), (-0.6, -14.5), (-17.8, -46.2)):
    bordure((11.2, a), (11.2, b), LAV, "Lavandes, côté est de l'allée des Écuries")
bordure((11.2, 16.4), (28.6, 17.7), BUIS, "Bordure de buis, allée nord (sud)")
bordure((11.2, 19.4), (31.5, 20.9), BUIS, "Bordure de buis, allée nord (nord)")
bordure((46.6, 23.9), (66.1, 25.4), BUIS, "Bordure de buis, allée du mur nord (côté mur)")
for yy in (-25.2, -26.8):
    bordure((11.7, yy), (28.1, yy + 1.25), LAV, 'Double bordure de lavande, carré sud du potager')

# 7. Rangs du potager, du nord au sud (est-ouest, comme sur le plan v3)
def rangs(ya, yb, n, cultures, h, larg):
    pas = (ya - yb) / n
    for i in range(n):
        y = ya - pas * (i + 0.5)
        c = cultures[i % len(cultures)]
        ajouter('LineString', [(12.0, y), (27.8, y + (27.8 - 11.2) * 0.075)], type='autre', culture=c, hauteur=h[c],
                largeur_m=larg, nom=f'Rang de {c} (potager, été 2017)')
H = {'courgettes': 0.5, 'persil': 0.3, 'potirons': 0.45, 'rhubarbe': 0.75, 'groseilliers': 1.2, 'framboisiers': 1.6}
rangs(-1.3, -9.8, 6, ['courgettes', 'persil'], H, 1.0)
rangs(-10.2, -13.6, 2, ['potirons'], H, 1.5)
rangs(-18.6, -24.4, 4, ['rhubarbe'], H, 1.1)
rangs(-27.6, -33.2, 4, ['groseilliers'], H, 1.0)
rangs(-34.4, -46.2, 7, ['framboisiers'], H, 0.6)

# 8. Arbres
for z in ('z191', 'z192', 'z193', 'z222', 'z226', 'z227', 'z228'):
    p = parid[z]['properties']
    p['nom'] = 'Pommier'
    p['notes'] = 'Pommier le long de la pergola est (Hugues, 20 nov. 2026).'
for z in ('z198', 'z199', 'z200', 'z201', 'z202', 'z203'):
    p = parid[z]['properties']
    p['nom'] = "Arbre d'ombrage"
    p['notes'] = ("Arbre d'ombrage taillé en ombrelle : branches basses coupées pour passer dessous "
                  "(Hugues, 20 nov. 2026 ; ce n'est pas un fruitier).")
parid['z014']['properties']['nom'] = "Carré nord du potager (6 arbres d'ombrage en ombrelle)"

texte = json.dumps(zones, ensure_ascii=False, indent=2)
if crlf:
    texte = texte.replace('\n', '\r\n')
if brut.endswith(('\n', '\r\n')):
    texte += '\r\n' if crlf else '\n'
io.open(CHEMIN, 'w', encoding='utf-8', newline='').write(texte)
print('zones.json :', len(F), 'zones,', sum(f['properties'].get('origine') == ORIGINE for f in F), 'ajoutées par le plan v3')
