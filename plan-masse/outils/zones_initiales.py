"""Prépare les zones de départ de l'éditeur de zones (plan-masse/zones.html).

Pourquoi : pour délimiter les pelouses, allées, plates-bandes, ifs, arbres… autour du château, on travaille
dans une page d'édition à part. Ce script fabrique son fichier de départ, plan-masse/zones.json, à partir de :
- ce que le plan de masse connaît déjà (site.geojson) : eau, murs, haies, ifs, grands arbres, bois ;
- les tracés faits à la main par Hugues le 10 nov. 2026 sur la photo aérienne, relus à l'œil après calage de
  sa capture d'écran sur la photo IGN (échelle 0,666, décalage 901 ; 494 pixels, trouvés par corrélation).

Les points sont notés en PIXELS de la photo IGN (1 pixel ≈ 25 cm), comme dans traces_photo_v1.py.

Ce script ne touche NI à site.geojson NI à la maquette 3D. Une fois lancé, zones.json devient le fichier de
référence, modifié par l'éditeur : le script refuse donc de l'écraser, sauf avec l'option --ecraser.

Usage (depuis la racine du projet) :
    py plan-masse/outils/zones_initiales.py              crée zones.json et zones.js (première fois)
    py plan-masse/outils/zones_initiales.py --js         refait seulement zones.js à partir de zones.json
    py plan-masse/outils/zones_initiales.py --ecraser    repart de zéro (perd les modifications de l'éditeur)
"""
import datetime, json, os, sys

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
F_JSON, F_JS = os.path.join(ICI, 'zones.json'), os.path.join(ICI, 'zones.js')
CAPTURE = os.path.join(RACINE, 'sources', 'plans', 'site', '2026-11-10-traces-hugues-photo-aerienne.webp')
F_TRACES = os.path.join(ICI, 'traces-hugues-2026-11-10.png')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
W, H = 2324, 2760
# Calage de la capture d'écran de Hugues (1488 × 1030 px) dans la photo IGN
ECH, X0, Y0, CW, CH = 0.666, 901, 494, 1488, 1030


def ecrire_js(donnees):
    with open(F_JS, 'w', encoding='utf-8') as f:
        f.write('// Fichier généré à partir de zones.json : ne pas modifier à la main.\nwindow.ZONES = ')
        json.dump(donnees, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')


if '--js' in sys.argv:
    with open(F_JSON, encoding='utf-8') as f:
        ecrire_js(json.load(f))
    print('zones.js refait à partir de zones.json')
    sys.exit()
if os.path.exists(F_JSON) and '--ecraser' not in sys.argv:
    sys.exit("zones.json existe déjà : je ne l'écrase pas (option --ecraser pour repartir de zéro).")


def ll(x, y):
    return [round(O + x / W * (E - O), 7), round(N - y / H * (N - S), 7)]


TYPES = [
    dict(id='pelouse', nom='Pelouse', couleur='#7eb056'),
    dict(id='allee', nom='Allée, cour (gravier)', couleur='#e0c98f'),
    dict(id='plate_bande', nom='Plate-bande, massif', couleur='#c0569b'),
    dict(id='potager', nom='Potager', couleur='#9a7440'),
    dict(id='haie_taillee', nom='Haie taillée', couleur='#2f6b2a'),
    dict(id='bois', nom="Bois, zone d'arbres", couleur='#3f7a35', masque=True),
    dict(id='eau', nom='Eau (douve, étangs, piscine)', couleur='#3a7fc1'),
    dict(id='mur', nom='Mur', couleur='#d0342c'),
    dict(id='haie', nom='Haie libre', couleur='#5b8f3e'),
    dict(id='if', nom='If taillé', couleur='#1f4f1c'),
    dict(id='arbre', nom='Grand arbre', couleur='#57b04a'),
    dict(id='autre', nom='Autre', couleur='#8d8d8d'),
]
HUGUES = 'tracé de Hugues du 10 nov. 2026'
Z = []


def zone(geom, type_, nom, origine, notes='', **plus):
    p = dict(id='z%03d' % (len(Z) + 1), nom=nom or '', type=type_, statut='à vérifier', origine=origine, notes=notes)
    p.update({k: v for k, v in plus.items() if v is not None})
    Z.append({'type': 'Feature', 'geometry': geom, 'properties': p})


def poly(pts):
    return {'type': 'Polygon', 'coordinates': [[ll(*q) for q in list(pts) + [pts[0]]]]}


def ligne(pts):
    return {'type': 'LineString', 'coordinates': [ll(*q) for q in pts]}


# --- 1. Zones relues sur les tracés de Hugues (pixels de la photo IGN) -------------------------------------
A_FERMER = "Contour fermé par Claude là où le tracé de Hugues s'arrête : à corriger."
zone(poly([(1254, 782), (1365, 779), (1367, 820), (1369, 860), (1366, 880), (1358, 895), (1345, 907), (1293, 925)]),
     'pelouse', 'Pelouse nord', HUGUES, 'Remplace le rectangle approximatif du plan de masse.')
zone(poly([(1176, 579), (1193, 579), (1240, 754), (1254, 782), (1293, 925), (1278, 926), (1233, 787), (1229, 757)]),
     'allee', 'Allée nord', HUGUES,
     "Est-ce l'Allée des vaches ? Le plan de masse la plaçait un peu plus à l'est, avec ses 14 petits ifs.")
zone(poly([(1024, 494), (1037, 494), (1059, 670), (1047, 674)]), 'allee', 'Chemin nord-ouest', HUGUES,
     'Nom à donner. Le tracé continue au nord, hors de la capture.')
zone(poly([(901, 939), (1077, 943), (1159, 930), (1278, 927), (1234, 951), (1129, 954), (1101, 962), (1075, 983),
           (1065, 980), (1061, 955), (988, 954), (901, 951)]),
     'allee', "Allée d'arrivée, depuis l'ouest", HUGUES, A_FERMER + ' Inclut le départ vers la chapelle.')
zone(poly([(1278, 927), (1293, 925), (1345, 907), (1358, 895), (1366, 880), (1369, 860), (1367, 820), (1365, 779),
           (1344, 768), (1373, 735), (1401, 740), (1403, 873), (1400, 960), (1369, 965), (1333, 970), (1335, 979),
           (1244, 992), (1242, 980), (1234, 951)]),
     'allee', "Cour d'honneur", HUGUES, A_FERMER + ' Limites nord et est devinées sur la photo.')
zone(poly([(1101, 962), (1157, 977), (1194, 1020), (1212, 1080), (1200, 1125), (1187, 1160), (1177, 1180), (1190, 1180),
           (1200, 1160), (1214, 1125), (1226, 1080), (1207, 1007), (1170, 967), (1129, 954)]),
     'allee', "Chemin vers la douve, à l'ouest du château", HUGUES, 'Tracé en pointillé sous les arbres : approximatif.')
zone(poly([(1231, 1070), (1414, 1059), (1440, 1070), (1214, 1087)]), 'allee', 'Chemin de la terrasse sud', HUGUES)
zone(poly([(1387, 1003), (1392, 1030), (1414, 1059), (1440, 1070), (1448, 1054), (1420, 1040), (1407, 1020),
           (1400, 987), (1407, 959), (1400, 960), (1376, 1005)]),
     'allee', "Chemin à l'est du château", HUGUES, A_FERMER)
zone(poly([(1235, 1040), (1252, 1032), (1290, 1026), (1294, 1044), (1312, 1042), (1311, 1024), (1340, 1020), (1360, 1020),
           (1376, 1005), (1387, 1003), (1392, 1030), (1414, 1059), (1231, 1070)]),
     'pelouse', 'Terrasse sud, parterre des ifs', HUGUES,
     'Entre la façade sud et le chemin de la terrasse. Côté château : contour du bâtiment (IGN).')
zone(poly([(1403, 873), (1445, 870), (1448, 1054), (1420, 1040), (1407, 1020), (1400, 987), (1407, 959), (1400, 960)]),
     'plate_bande', "Massif arboré à l'est du château", HUGUES, 'Nature à préciser (arbres, arbustes ?). ' + A_FERMER)
zone(poly([(1359, 912), (1368, 906), (1396, 905), (1397, 935), (1372, 936), (1358, 928)]),
     'plate_bande', 'Massif au nord-est de la cour', HUGUES, 'Nom et nature à préciser.')
zone(poly([(1328, 960), (1340, 955), (1383, 953), (1384, 965), (1369, 965), (1333, 970)]),
     'plate_bande', 'Plate-bande au pied du château, côté nord', HUGUES, 'Trait fin et discontinu : contour approximatif.')
zone(poly([(1445, 789), (1545, 780), (1542, 921), (1543, 1057), (1449, 1054)]),
     'potager', 'Potager (ensemble)', HUGUES,
     "Entre les deux grands traits nord-sud. Pas de trait au sud : limite sud devinée. Est-ce bien une seule zone ?")
zone(poly([(1461, 802), (1528, 796), (1529, 852), (1462, 859)]), 'plate_bande', 'Carré nord du potager', HUGUES,
     'Arbres sur la photo : verger ?')
zone(poly([(1461, 871), (1526, 866), (1530, 927), (1461, 934)]), 'plate_bande', 'Carré du milieu du potager', HUGUES)
zone(poly([(1460, 941), (1529, 935), (1530, 1001), (1459, 1003)]), 'plate_bande', 'Carré sud du potager', HUGUES)
zone(poly([(1542, 921), (1680, 913), (1684, 921), (1546, 932)]), 'allee', 'Allée est-ouest du jardin', HUGUES,
     "Prolonge vers l'est l'allée centrale du potager.")
zone(poly([(1602, 772), (1680, 766), (1677, 776), (1607, 782)]), 'plate_bande', 'Plate-bande le long du mur nord', HUGUES,
     "Deux traits verts parallèles à l'est de la piscine : plate-bande ? À confirmer.")
zone(ligne([(1486, 776), (1703, 752)]), 'mur', 'Mur nord du potager', HUGUES + ' (trait rouge)',
     'Remplace les deux tronçons du plan de masse. Hauteur supposée.', hauteur=2.5)
zone(ligne([(1703, 752), (1703, 1052)]), 'mur', 'Mur est du potager', HUGUES + ' (trait rouge)',
     'Remplace le tronçon du plan de masse. Hauteur supposée.', hauteur=2.5)

# --- 2. Ce que le plan de masse connaît déjà ---------------------------------------------------------------
with open(os.path.join(ICI, 'site.geojson'), encoding='utf-8') as f:
    site = json.load(f)
PLAN = 'plan de masse (site.geojson)'
# éléments du plan de masse que les tracés de Hugues ci-dessus remplacent
REMPLACES = {"Cour d'honneur (gravier)", 'Terrasse sud, parterre des ifs', 'Plates-bandes du potager', 'Pelouse nord',
             'Mur nord du potager', 'Mur nord du potager (suite)', 'Mur est du potager', 'Chemin de la terrasse sud',
             "Chemin à l'ouest du château", "Chemin à l'est du château", "Allée à l'est du château",
             "Allée d'arrivée, depuis l'ouest", 'Grande allée nord (herbe)', 'Allée des vaches'}
reperes, remplaces = [], []
arrondi = lambda c: [round(c[0], 7), round(c[1], 7)]
dans_photo = lambda c: O <= c[0] <= E and S <= c[1] <= N
for f in site['features']:
    p, g = f['properties'], f['geometry']
    c, nom = p.get('couche'), p.get('nom')
    if nom in REMPLACES and c in ('sol', 'mur', 'allee'):
        remplaces.append(nom)
        continue
    note = p.get('certitude') if p.get('certitude') not in (None, 'sûr', 'à vérifier') else ''
    if c == 'batiment' and p.get('domaine'):
        reperes.append({'type': 'Feature', 'geometry': g, 'properties': {'nom': nom}})
    elif c in ('eau', 'vegetation', 'sol', 'haie_taillee'):
        parties = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for part in parties:
            if c == 'vegetation' and not all(dans_photo(q) for q in part[0]):
                continue                       # les grandes forêts qui débordent de la photo restent hors de l'éditeur
            t = {'eau': 'eau', 'vegetation': 'bois', 'haie_taillee': 'haie_taillee'}.get(c, 'pelouse')
            zone({'type': 'Polygon', 'coordinates': [[arrondi(q) for q in r] for r in part]}, t,
                 nom or p.get('nature_bdtopo') or '', PLAN, note, hauteur=p.get('hauteur'))
    elif c in ('mur', 'allee') or (c == 'haie' and p.get('source') == 'tracé photo IGN'):
        zone({'type': 'LineString', 'coordinates': [arrondi(q) for q in g['coordinates']]},
             {'mur': 'mur', 'allee': 'allee', 'haie': 'haie'}[c], nom, PLAN, note,
             hauteur=p.get('hauteur'), largeur_m=p.get('largeur_m'))
    elif c in ('if', 'arbre'):
        zone({'type': 'Point', 'coordinates': arrondi(g['coordinates'])}, c, nom, PLAN, note,
             hauteur=p.get('hauteur'), rayon=p.get('rayon_couronne'))

# --- 3. Les traits de Hugues, détourés, pour les afficher par-dessus n'importe quel fond --------------------
if os.path.exists(CAPTURE):
    try:
        import numpy as np
        from PIL import Image, ImageFilter
        a = np.asarray(Image.open(CAPTURE).convert('RGB')).astype(int)
        r, v, b = a[..., 0], a[..., 1], a[..., 2]
        vert, rouge = (v > 150) & (r < 120) & (b < 130), (r > 200) & (v < 80) & (b < 80)
        im = np.zeros(a.shape[:2] + (4,), np.uint8)
        im[vert], im[rouge] = (0, 255, 90, 255), (255, 40, 40, 255)
        Image.fromarray(im).save(F_TRACES, optimize=True)
        print('traits de Hugues détourés :', os.path.basename(F_TRACES))
    except ImportError:
        print('numpy ou Pillow absent : image des traits de Hugues non refaite')

donnees = dict(
    titre='La Renaudière — zones autour du château',
    version=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
    emprise_photo=[O, S, E, N],
    emprise_traces=[ll(X0, Y0 + CH * ECH), ll(X0 + CW * ECH, Y0)],      # coin sud-ouest, coin nord-est
    types=TYPES, reperes=reperes, features=Z)
with open(F_JSON, 'w', encoding='utf-8') as f:
    json.dump(donnees, f, ensure_ascii=False, indent=1)
ecrire_js(donnees)
print(len(Z), 'zones écrites dans zones.json et zones.js ;', len(reperes), 'bâtiments en repère')
compte = {}
for z in Z:
    cle = (z['properties']['type'], z['geometry']['type'])
    compte[cle] = compte.get(cle, 0) + 1
for (t, g), n in sorted(compte.items()):
    print(f'  {t:13s} {g:11s} {n}')
print('éléments du plan de masse remplacés par les tracés de Hugues :', len(remplaces), sorted(remplaces))
