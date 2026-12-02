"""Ajoute à plan-masse/site.geojson les éléments tracés à l'œil sur la photo
aérienne IGN (sources/donnees-publiques/ortho-ign-actuelle-25cm.jpg).

Les points sont notés en PIXELS de cette photo (1 pixel ≈ 25 cm), ce qui
permet de les relire et de les corriger facilement en ouvrant la photo dans
n'importe quel logiciel d'images qui affiche la position de la souris.

Le script remplace les tracés précédents (source = « tracé photo IGN ») :
on peut donc le relancer après chaque correction.

Usage (depuis la racine du projet) :
    py plan-masse/outils/traces_photo_v1.py
    py plan-masse/outils/geojson_vers_js.py
"""
import json, os

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHIER = os.path.join(ICI, 'site.geojson')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
W, H = 2324, 2760
SOURCE = 'tracé photo IGN'


def ll(x, y):
    return [round(O + x / W * (E - O), 7), round(N - y / H * (N - S), 7)]


def ligne(pts):
    return {'type': 'LineString', 'coordinates': [ll(*p) for p in pts]}


def poly(pts):
    pts = list(pts) + [pts[0]]
    return {'type': 'Polygon', 'coordinates': [[ll(*p) for p in pts]]}


def point(x, y):
    return {'type': 'Point', 'coordinates': ll(x, y)}


T = []   # (géométrie, propriétés)

# --- Murs ---------------------------------------------------------------------
T.append((ligne([(1452, 770), (1550, 768)]), dict(couche='mur', nom='Mur nord du potager', hauteur=2.5,
          certitude='tracé visible sur la photo ; hauteur supposée')))
T.append((ligne([(1582, 766), (1704, 761)]), dict(couche='mur', nom='Mur nord du potager (suite)', hauteur=2.5,
          certitude='tracé visible sur la photo ; hauteur supposée')))
T.append((ligne([(1704, 761), (1704, 1046)]), dict(couche='mur', nom='Mur est du potager', hauteur=2.5,
          certitude='position confirmée par Hugues le 6 nov. 2026 ; hauteur supposée')))
T.append((ligne([(1243, 1100), (1459, 1085)]), dict(couche='mur', nom='Muret de la terrasse sud', hauteur=1.0,
          certitude='ligne du LiDAR (segments visibles), photo aérienne')))
# Murs d'enceinte repérés sur le LiDAR brut (voir QUESTIONS.md)
T.append((ligne([(320, 413), (295, 531), (278, 649), (261, 768), (233, 886), (219, 1005), (214, 1109), (216, 1169),
                 (235, 1288), (237, 1469), (255, 1648), (265, 1780)]), dict(couche='mur', nom="Mur d'enceinte ouest",
          hauteur=2.0, certitude='tracé LiDAR, présent sur environ 70 % de la longueur ; hauteur approximative')))
T.append((ligne([(313, 412), (492, 398), (672, 391), (828, 384)]), dict(couche='mur', nom="Mur d'enceinte nord",
          hauteur=1.5, certitude='tracé LiDAR ; hauteur approximative')))
T.append((ligne([(914, 320), (989, 293), (1044, 267), (1120, 290), (1167, 302), (1219, 364), (1252, 437), (1293, 520),
                 (1318, 596)]), dict(couche='haie', nom='Haie en arc', hauteur=1.5,
          certitude='haie confirmée par Hugues le 6 nov. 2026 ; hauteur approximative')))

# --- Sols : cour, terrasse, potager, piscine ------------------------------------------
T.append((poly([(1240, 960), (1245, 930), (1290, 912), (1330, 890), (1340, 860), (1340, 830),
                (1355, 800), (1340, 770), (1360, 760), (1380, 790), (1375, 840), (1400, 870),
                (1440, 872), (1440, 895), (1395, 905), (1370, 935), (1350, 955), (1300, 965)]),
          dict(couche='sol', nom="Cour d'honneur (gravier)", revetement='gravier',
               certitude='contour approximatif')))
T.append((poly([(1235, 1040), (1435, 1036), (1440, 1066), (1235, 1074)]),
          dict(couche='sol', nom='Terrasse sud, parterre des ifs', revetement='pelouse',
               certitude='contour approximatif')))
T.append((poly([(1455, 878), (1612, 876), (1615, 962), (1455, 962)]),
          dict(couche='sol', nom='Plates-bandes du potager', revetement='terre cultivée',
               certitude='contour approximatif')))
T.append((poly([(1548, 783), (1610, 783), (1610, 848), (1548, 848)]),
          dict(couche='haie_taillee', nom='Haie autour de la piscine', hauteur=1.8,
               certitude='hauteur supposée')))
T.append((poly([(1561, 791), (1591, 791), (1591, 842), (1561, 842)]),
          dict(couche='eau', nom='Piscine', certitude='sûr')))

# --- Allées ----------------------------------------------------------------------------
T.append((ligne([(1452, 935), (1530, 928), (1612, 919)]),
          dict(couche='allee', nom='Allée centrale du potager (est-ouest)', largeur_m=1.5, revetement='gravier')))
T.append((ligne([(1532, 850), (1532, 928), (1534, 985)]),
          dict(couche='allee', nom='Allée centrale du potager (nord-sud), pergola ?', largeur_m=1.5,
               revetement='gravier', certitude='la pergola des photos est-elle ici ?')))
T.append((ligne([(1395, 995), (1405, 1025), (1425, 1052), (1440, 1062)]),
          dict(couche='allee', nom="Allée à l'est du château", largeur_m=3, revetement='gravier')))

# --- Ifs de la terrasse sud : deux rangs de 7, positions mesurées sur le LiDAR, 4 m de haut (Hugues) ---
for x, y in ((1243, 1065), (1268, 1062), (1295, 1061), (1323, 1060), (1349, 1057), (1375, 1056), (1402, 1053), (1271, 1085), (1297, 1082), (1324, 1080), (1352, 1078), (1378, 1076), (1403, 1074), (1429, 1073)):
    T.append((point(x, y), dict(couche='if', nom='If taillé en cône, terrasse sud', hauteur=4.0, rayon_couronne=1.2,
              certitude='position LiDAR ; hauteur donnée par Hugues')))

# --- Allées de gravier autour du château : tracés estimés sur les photos aériennes ---------------
for nom, pts in (("Chemin de la terrasse sud", [(1191, 1038), (1211, 1067), (1243, 1075), (1299, 1072), (1351, 1068), (1403, 1064), (1443, 1060)]),
                 ("Chemin à l'ouest du château", [(1191, 1038), (1185, 990), (1199, 954), (1235, 934)]),
                 ("Chemin à l'est du château", [(1443, 1060), (1423, 1030), (1407, 990), (1387, 946), (1355, 938)]),
                 ("Allée d'arrivée, depuis l'ouest", [(660, 905), (1075, 950), (1240, 952)])):
    T.append((ligne(pts), dict(couche='allee', nom=nom, largeur_m=3, revetement='gravier', certitude='tracé approximatif')))


# --- Côté nord ---------------------------------------------------------------------------
# Laure (6 nov. 2026) : il y a aussi des ifs côté nord, « comme côté sud mais beaucoup plus
# petits » ; ce sont d'anciens buis en cônes, remplacés par des ifs vers 2025.
# Trop petits pour être vus sur la photo IGN : position à préciser.
T.append((poly([(1255, 835), (1340, 835), (1340, 905), (1258, 905)]),
          dict(couche='sol', nom='Pelouse nord', revetement='pelouse',
               certitude='contour approximatif ; les petits ifs (ex-buis) sont-ils ici ?')))
T.append((ligne([(1185, 460), (1195, 600), (1215, 760), (1240, 880)]),
          dict(couche='allee', nom='Grande allée nord (herbe)', largeur_m=10, revetement='herbe',
               certitude="à vérifier : bande d'herbe visible entre les arbres, est-ce l'allée des photos ?")))

# Hugues (6 nov. 2026) : 14 ifs, 7 de chaque côté de l'allée, dans l'axe de la porte nord
# (photo chateau-nord-face.jpg). Position et espacement estimés sur cette photo.
T.append((ligne([(1295, 952), (1280, 841)]), dict(couche='allee', nom='Allée des vaches', largeur_m=3.4, revetement='gravillon',
          certitude="axe d'après la photo de face ; à confirmer sur le terrain")))
for x, y in ((1279, 926), (1277, 914), (1276, 902), (1274, 889), (1272, 877), (1270, 865), (1269, 853), (1304, 923), (1302, 910), (1300, 898), (1299, 886), (1297, 874), (1295, 861), (1293, 849)):
    T.append((point(x, y), dict(couche='if', nom='Petit if, allée des vaches', hauteur=1.0, rayon_couronne=0.4,
              certitude='nombre sûr ; position et hauteur approximatives')))

# -------------------------------------------------------------------------------------
with open(FICHIER, encoding='utf-8') as f:
    site = json.load(f)
site['features'] = [f for f in site['features'] if f['properties'].get('source') != SOURCE]
for g, p in T:
    p.setdefault('certitude', 'à vérifier')
    p['source'] = SOURCE
    site['features'].append({'type': 'Feature', 'geometry': g, 'properties': p})
with open(FICHIER, 'w', encoding='utf-8') as f:
    json.dump(site, f, ensure_ascii=False, separators=(',', ':'))
print(len(T), 'tracés ajoutés')
