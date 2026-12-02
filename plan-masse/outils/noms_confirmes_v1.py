"""Applique à plan-masse/site.geojson les noms confirmés par la famille.

Réponses de Hugues du 6 novembre 2026 (voir QUESTIONS.md). Le script ne change
pas les contours, seulement les noms et les notes. On peut le relancer sans
risque.

Usage (depuis la racine du projet) :
    py plan-masse/outils/noms_confirmes_v1.py
    py plan-masse/outils/geojson_vers_js.py
"""
import json, os

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER = os.path.join(ICI, 'site.geojson')
CONFIRME = 'nom confirmé par Hugues, 6 nov. 2026'


def anneau(g):
    if g['type'] == 'MultiPolygon':
        return g['coordinates'][0][0]
    return g['coordinates'][0]


def centre(g):
    a = anneau(g)
    return sum(p[0] for p in a) / len(a), sum(p[1] for p in a) / len(a)


def batiment(site, lon, lat):
    """Le bâtiment dont le centre est le plus proche de ce point."""
    bats = [f for f in site['features'] if f['properties'].get('couche') == 'batiment']
    return min(bats, key=lambda f: (centre(f['geometry'])[0] - lon) ** 2 + (centre(f['geometry'])[1] - lat) ** 2)


with open(FICHIER, encoding='utf-8') as f:
    site = json.load(f)

# Maison de la Grille : le bâtiment « B » de 116 m², pas le petit de 31 m²
p = batiment(site, -0.00811, 48.06021)['properties']
p.update(nom='Maison de la Grille', domaine=True, certitude=CONFIRME + ' ; parcelle à vérifier')
p = batiment(site, -0.00792, 48.06049)['properties']
p.update(nom='Petit abri près de la Maison de la Grille', certitude='contour sûr ; usage incertain', note='Peut-être un abri pour poules ou moutons (Hugues)')

# Dépendance-caves : bâtiment en L à l'est de la Basse Cour
p = batiment(site, -0.00432, 48.06058)['properties']
p.update(nom='Dépendance-caves', domaine=True, certitude=CONFIRME + ' ; parcelle à préciser',
         note="Vieux bâtiment de ferme : bergerie en haut du L, auvent à droite, cave sous la partie centrale de l'angle")

# Château : la tour octogonale est au sud-est, sous le pavillon
for f in site['features']:
    if f['properties'].get('couche') == 'batiment' and f['properties'].get('nom') == 'Château':
        f['properties']['note'] = ('Tour octogonale du XIXe siècle (plans de Delarue) au sud-est, sous le pavillon, '
                                   "pas exactement à l'angle")

# Écuries : la partie qui sort en haut à droite s'appelle la maison du jardinier
p = batiment(site, -0.00409, 48.060275)['properties']
p.update(nom='Maison du jardinier', certitude=CONFIRME, note='Partie des écuries')
p = batiment(site, -0.00422, 48.06017)['properties']
p.update(certitude=CONFIRME, note="Anciennes écuries du XIXe siècle, garage aujourd'hui")

# Annexes du jardin
for lon, lat in ((-0.003715, 48.060295), (-0.003775, 48.06029)):
    p = batiment(site, lon, lat)['properties']
    p.update(nom='Annexe de jardin (grange ou cabane du jardinier)', certitude=CONFIRME + ' ; détail à préciser')

# Étangs : noms vus depuis le château, en regardant vers le sud
NOMS_ETANGS = ((-0.00497, 48.05811, 'Étang droit'), (-0.00398, 48.05784, 'Étang du milieu'),
               (-0.00271, 48.0576, 'Étang gauche'))
eaux = [f for f in site['features'] if f['properties'].get('couche') == 'eau'
        and f['properties'].get('nom') in ('Étang', 'Étang droit', 'Étang du milieu', 'Étang gauche')]
for lon, lat, nom in NOMS_ETANGS:
    f = min(eaux, key=lambda f: (centre(f['geometry'])[0] - lon) ** 2 + (centre(f['geometry'])[1] - lat) ** 2)
    f['properties'].update(nom=nom, certitude=CONFIRME)
for f in site['features']:
    p = f['properties']
    if p.get('couche') == 'eau' and p.get('nom') == 'Douve':
        p.update(certitude=CONFIRME, note="Étang à côté de la chapelle ; il n'y a pas de fossés autour du château")
    if p.get('couche') == 'parcelle' and p.get('nom') == 'D 210':
        p['usage'] = 'prés, étang du milieu, étang gauche'

with open(FICHIER, 'w', encoding='utf-8') as f:
    json.dump(site, f, ensure_ascii=False, separators=(',', ':'))
print('noms mis à jour')
