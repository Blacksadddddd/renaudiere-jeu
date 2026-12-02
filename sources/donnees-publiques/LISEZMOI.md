# Données publiques (IGN, cadastre)

Téléchargées le 5 novembre 2026. Toutes sont sous **Licence Ouverte Etalab
2.0** : on peut les réutiliser librement, en citant la source (« IGN » ou
« DGFiP – cadastre Etalab »).

## Zone couverte

Rectangle en coordonnées GPS (WGS84) :
longitude **−0,0090 à −0,0012**, latitude **48,0558 à 48,0620**,
soit environ **580 m (est-ouest) × 690 m (nord-sud)**. Toutes les images
ci-dessous couvrent exactement ce rectangle, nord en haut.

## Fichiers

| Fichier | Source | Contenu |
|---|---|---|
| `cadastre-parcelles-domaine.geojson` | API Carto IGN (cadastre) | Contours des 19 parcelles du domaine (section D) |
| `cadastre-batiments-zone.geojson` | cadastre.data.gouv.fr (Etalab) | 73 contours de bâtiments ; type 01 = bâti en dur, 02 = bâti léger |
| `bdtopo-troncon-de-route-elargi.geojson` | IGN BD TOPO v3 (WFS Géoplateforme, téléchargé le 19 nov. 2026) | 61 tronçons de route sur une zone élargie jusqu'au village (lat 48,0488–48,0643, lon −0,0207–0,0008), pour recaler les tracés de route de Hugues (`plan-masse/outils/routes_v1.py`) |
| `bdtopo-batiments-zone.geojson` | IGN BD TOPO v3 (WFS) | 71 bâtiments avec **hauteur à la gouttière**, altitudes du sol et du toit, parfois nature (« Château », « Chapelle ») et date estimée |
| `ortho-ign-actuelle-25cm.jpg` | IGN, photo aérienne actuelle | 2324 × 2760 px, 25 cm par pixel |
| `ortho-ign-infrarouge-25cm.jpg` | IGN, photo aérienne infrarouge couleur (WMS `ORTHOIMAGERY.ORTHOPHOTOS.IRC`), téléchargée le 10 nov. 2026 | Même rectangle, 2324 × 2760 px ; la végétation vivante est rouge, le gravier et la terre nue gris-bleu |
| `ortho-ign-2006-2010.jpg` | IGN, photo aérienne 2006-2010 (WMS `ORTHOIMAGERY.ORTHOPHOTOS2006-2010`), téléchargée le 10 nov. 2026 | Même rectangle ; herbe verte, allées beiges bien visibles |
| `ortho-ign-2000-2005.jpg` | IGN, photo aérienne 2000-2005 (WMS `ORTHOIMAGERY.ORTHOPHOTOS2000-2005`), téléchargée le 10 nov. 2026 | Même rectangle, plus floue ; montre les allées du parc avant 2006 |
| `ortho-ign-1950-1965.jpg` | IGN, photos aériennes anciennes | Noir et blanc, 50 cm par pixel |
| `lidar-hd-mns-ombrage.jpg` | IGN LiDAR HD | Relief ombré **avec** bâtiments et arbres |
| `lidar-hd-mnt-ombrage.jpg` | IGN LiDAR HD | Relief ombré du **sol nu** |
| `lidar-hd-mnh-ombrage.jpg` | IGN LiDAR HD | Hauteur des objets au-dessus du sol |
| `lidar-hd-mns-altitudes.bil` / `-mnt-altitudes.bil` | IGN LiDAR HD | Altitudes chiffrées, grille 1162 × 1380, nombres réels 32 bits (little-endian), en mètres. MNS − MNT = hauteur des toits et des arbres |
| `controle-superposition-cadastre-ortho.jpg` | Fabriqué ici | Photo aérienne + parcelles (jaune) + bâtiments BD TOPO (rouge) : le calage est bon à environ 1 m près |

## Premières mesures

BD TOPO (hauteur à la gouttière) : château 10,6 m ; chapelle 5,5 m.

LiDAR (point le plus haut dans la parcelle, au-dessus du sol) : château
(D 306) 20,8 m, soit probablement les flèches des tours ; communs (D 307)
13,4 m ; sol au pied du château ≈ 120 m d'altitude, terrain qui descend vers
le sud et les étangs.

## Monument historique

Base Mérimée : **PA00110010**, « Château de la Renaudière ». Façades et
toitures du château et de la chapelle (cadastre D 87 à l'époque) inscrites
par arrêté du 29 novembre 1991. Fiche :
<https://pop.culture.gouv.fr/notice/merimee/PA00110010>

## Pour aller plus loin

- **Nuage de points LiDAR brut** (fichiers `.laz`) : il donne la forme exacte
  des toits. Ce sont des fichiers lourds (environ 200 Mo par dalle d'un km²).
  On les gardera hors de GitHub.
- Le parc figure dans l'inventaire des jardins de la Sarthe (pré-inventaire
  des jardins remarquables, fiche J27).
