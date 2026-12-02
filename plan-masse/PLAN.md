# Plan de masse 2D — comment on le construit

## Le but

Un plan vu du dessus, juste et à l'échelle, de tout le domaine clos :
bâtiments, murs, allées, douve, étangs, potager, pelouses, bois et grands
arbres. Il s'ouvre dans le navigateur, sur ordinateur comme sur téléphone.

Le plan de masse est **la fondation de la 3D** : les mêmes contours,
« montés » à la bonne hauteur, donneront les volumes de l'étape suivante.
C'est pourquoi on soigne la précision dès maintenant.

## Le principe : un seul fichier de données

Tout le contenu du plan tient dans **un fichier, `site.geojson`**. C'est un
format texte standard qui liste des formes (polygones, lignes, points) en
coordonnées GPS, chacune avec ses informations :

```
Château — polygone — hauteur gouttière 10,6 m — faîtage 21 m — toit ardoise
Allée principale — ligne — largeur 4 m — gravier
Grand étang — polygone — eau
```

La page web (`index.html`) ne fait que **dessiner** ce fichier. Pour corriger
le plan, on corrige le fichier, et la 3D le réutilisera tel quel.

## Les étapes

### 1. Rassembler les couches publiques (fait en partie)

- Bâtiments : BD TOPO (contours + hauteurs) et cadastre ✅
- Photos aériennes IGN actuelle et 1950-1965 ✅, LiDAR HD ombré ✅
- À ajouter : les autres couches de la BD TOPO, qui décrivent déjà une bonne
  partie du parc :
  - `construction_lineaire` → **murs** d'enceinte et du potager
  - `surface_hydrographique` / `plan_d_eau` → **douve et étangs**
  - `troncon_de_route` → **allées et chemins**
  - `zone_de_vegetation` → **bois**, vergers
  - `haie` → haies

### 2. Nommer et compléter les bâtiments

Pour chaque bâtiment du domaine : son nom (château, chapelle, communs,
Basse Cour, Maison de la Grille, chenil, abri de l'âne…), sa hauteur à la
gouttière (BD TOPO) et au point le plus haut (LiDAR), le matériau du toit.
Les bâtiments voisins (la ferme au nord, le hameau) restent en gris clair,
pour le décor.

### 3. Dessiner le parc

En partant des couches BD TOPO, puis en **corrigeant à l'œil sur la photo
aérienne IGN** :

- le mur d'enceinte et les grilles ;
- les allées (gravier, herbe) avec leur largeur ;
- la douve et chaque étang ;
- le potager : carrés, allées, pergola, piscine ;
- les pelouses et les alignements d'ifs taillés de la façade nord ;
- les bois et les **grands arbres isolés**, repérés sur le LiDAR (chaque
  arbre = un point avec sa hauteur et le diamètre de sa couronne).

### 4. Ajouter le relief

À partir du LiDAR « sol nu » : des courbes de niveau tous les 1 m. Le
terrain descend d'environ 120 m d'altitude au château vers les étangs, au
sud-ouest : c'est important pour la promenade en 3D.

### 5. Construire la page

Une seule page HTML, sans installation :

- fond au choix : photo aérienne IGN actuelle, photo de 1950-1965, relief
  LiDAR, ou fond blanc « plan d'architecte » ;
- couches qu'on affiche ou masque : bâtiments, murs, allées, eau,
  végétation, relief, numéros de parcelles ;
- un clic sur un élément ouvre sa fiche (nom, dimensions, hauteur, photos) ;
- règle graphique, flèche du nord, légende ;
- lisible sur téléphone.

Outil : **Leaflet**, une petite bibliothèque de cartes très répandue, chargée
depuis Internet. Rien à installer.

### 6. Vérifier et corriger avec Laure et Hugues

- Comparer avec les photos et les vues aériennes de l'album.
- Lister ce qui manque ou ce qui est faux dans `QUESTIONS.md`.
- Corriger `site.geojson`, recommencer jusqu'à validation.

### 7. Préparer la 3D

Une fois le plan validé, on vérifie que chaque bâtiment a une hauteur, une
forme de toit et une pente : c'est tout ce qu'il faut pour monter les
volumes.

## État d'avancement (6 novembre 2026)

- ✅ Étape 1 : couches publiques rassemblées.
- ✅ Étape 2 (1re passe) : bâtiments nommés, hauteurs IGN et LiDAR.
- 🟡 Étape 3 : tracés sur la photo IGN (`outils/traces_photo_v1.py`) : murs
  nord et est du potager, mur de la terrasse sud, mur le long de la route
  (approximatif), cour d'honneur, terrasse et ifs, plates-bandes et allées du
  potager, piscine et sa haie. **Reste à faire** : mur d'enceinte complet,
  grilles, allées du parc, alignements d'arbres, verger.
- ✅ Étape 4 (version simple) : courbes de niveau tous les 1 m.
- ✅ Étape 5 : page `index.html`.
- 🟡 Étape 6 : corrections faites (noms, Maison de la Grille, mur est du
  potager, étangs : `outils/noms_confirmes_v1.py`). Murs ouest et nord tracés
  d'après le LiDAR ; hauteurs mesurées (`outils/hauteurs_lidar_v1.py`,
  `hauteurs-lidar.csv`). Limites sud et est sans importance : le domaine s'arrête
  en gros là où commencent les maisons, l'essentiel est d'avoir les étangs.

Comment les fichiers s'enchaînent :

```
données publiques ──generer_site_v1.py──► site.geojson
photo IGN (à l'œil) ──traces_photo_v1.py──► site.geojson (ajouts)
site.geojson ──geojson_vers_js.py──► site.js ──► index.html
```

## Ce qui ne sera pas dans cette première version

- Les détails des façades (fenêtres, lucarnes) : ce sera pour la 3D.
- L'intérieur des bâtiments.
- Les champs et les bois hors du parc clos (seulement en décor).

## Fichiers

```
plan-masse/
  PLAN.md         ← ce document
  site.geojson    ← toutes les formes du domaine (la référence)
  index.html      ← la page qui dessine le plan
```
