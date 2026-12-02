# Maquette 3D

Premier essai : terrain LiDAR, photo IGN, volumes simples, arbres, eau et
promenade à pied. Pour l'ouvrir : double-clic sur `index.html`, avec une
connexion internet pour charger Three.js.

## Règles

- **Les données commandent.** `plan-masse/site.geojson` et les grilles LiDAR
  restent la référence. On ne corrige rien à la main dans la scène 3D : on
  corrige la source, puis on relance `outils/preparer_donnees.py`.
- **Quelle source pour quoi.** LiDAR pour les mesures, photos pour l'apparence,
  cadastre en dernier.
- **Sortie de secours.** Le bouton « Exporter en glTF » produit un fichier `.glb`
  lisible par d'autres logiciels. Le code de la promenade, lui, serait à réécrire
  dans un autre moteur.
- **Confidentialité.** Le dépôt et la maquette restent privés. Avant tout partage,
  retirer l'adresse et les coordonnées, et masquer les noms sur les plans.

## Fichiers

- `maquette.js`, `chateau.js`, `materiaux.js`, `outils/page.html` : les sources. Après une modification, relancer `outils/assembler.py`, qui produit `index.html`.
- `donnees.js`, `photo.js` : générés par `outils/preparer_donnees.py`.

## Limites de cet essai

- Le château est simplifié et les autres bâtiments restent de simples volumes.
- De près, le sol reste une photo aérienne de 25 cm, avec de l'herbe ajoutée autour du promeneur.
- Les arbres sont placés sur les sommets du LiDAR, mais tous ont la même forme de feuillus.

## Vues de contrôle

Pour comparer la maquette aux photos, on peut ouvrir directement un point de vue :
`index.html?vue=sud`, `?vue=sud-ouest`, `?vue=nord`, `?vue=chapelle`, `?vue=basse-cour` ou `?vue=ciel`.

## Le château

`chateau.js` le construit pièce par pièce : emprise IGN, hauteurs mesurées au LiDAR,
formes et matériaux d'après les photos. Les textures sont dessinées par le code
(`materiaux.js`) : aucune image à télécharger.

## Fluidité

La qualité baisse toute seule si l'image devient saccadée (moins d'herbe, moins de feuillage
proche, puis ni ombres ni reflets). `index.html?mesure=1` écrit le nombre d'images par seconde
dans le titre de la page au bout de 12 secondes. Sur un PC à deux cartes graphiques, vérifier
que le navigateur utilise la plus puissante (`edge://gpu`).

## Le château vient de Blender

`blender/chateau.py` construit le château par script : mesures, baies creusées, moulures, matières.
Pour le refaire (Blender 5.2, gratuit, plusieurs minutes de cuisson) :

    blender --background --python maquette-3d/blender/chateau.py -- <dossier> --cuire maquette-3d/blender/chateau.glb
    py maquette-3d/outils/glb_vers_js.py
    py maquette-3d/outils/assembler.py

Sans `--cuire`, le script rend seulement des vues de contrôle dans `<dossier>`, en moins d'une minute.

**Mode volumes (7 nov. 2026).** Pour travailler les formes, on ajoute `--volumes` : couleurs unies, pas de
matières ni de cuisson. Les sept vues de contrôle sortent en une dizaine de secondes, et l'export pour le
navigateur (`--volumes --cuire …`) en quelques secondes au lieu de cinq minutes. Deux vues reprennent le
point de vue des photos de Hugues (`bl-photo-ouest-tours.png`, `bl-photo-tourelle.png`) pour comparer.
On ne cuit les matières qu'une fois les volumes validés.

**Élévations « papier » (7 nov. 2026).** Pour placer et dimensionner les fenêtres, on compare la maquette aux
photos sur des dessins à plat : vues orthographiques (sans perspective) des quatre façades, à 50 px par mètre,
avec un quadrillage d'un mètre (altitudes à gauche), plus quatre vues de trois quarts. Elles sont dans
`maquette-3d/elevations/` ; `comparaison-nord-photo.png` superpose la photo de face de la façade nord à
l'élévation nord, à la même échelle. Pour les refaire (environ une minute et demie) :

    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --elevations
    py maquette-3d/outils/grille_elevations.py maquette-3d/elevations
On ne retouche jamais le château dans Blender à la main : on corrige le script. `chateau.js` reste
la version de secours, utilisée seulement si `chateau-glb.js` est absent.

**Calage (7 nov. 2026).** Les mesures du château viennent du contour IGN des bâtiments, qui est décalé
d'environ 1,1 m vers l'ouest et 1,0 m vers le sud par rapport au LiDAR et à la photo aérienne (le sol,
les arbres, les allées et les ifs viennent de ces deux sources). Plutôt que de changer chaque mesure,
`chateau.py` et `chateau.js` déplacent tout le château d'un bloc (`DECALAGE`). Les positions relevées
sur le LiDAR (la tourelle de brique, par exemple) sont donc ramenées dans le repère du contour avant d'être
écrites dans le script.

**Plan refait sur la vidéo de drone (9 nov. 2026).** Une vidéo de drone (Route 72, partagée avec la famille) a donné
un nuage de points dense (COLMAP, 8,1 millions de points), recalé sur le LiDAR. Les murs et les pans de toit y ont été mesurés
face par face (scripts dans `prive/drone/test1/calage/`, hors Git). Le contour IGN suivait le bord des toits : le corps de logis
fait 7,7 m de profondeur (et non 9,9 m), le pavillon Est 8,6 m du nord au sud ; le château tourne de -1,4° par rapport au contour ;
la tour d'escalier est parallèle au corps ; les toits sont plus raides (corps 52-53°, pavillon 60-62°) et les égouts plus bas
(corps 130,75 m au sud et 131,3 m au nord, pavillon 133,0 m). Les murs que le drone ne voit pas (ouest du corps, ouest du
pavillon) sont gardés et remis d'équerre.

## La Basse Cour vient aussi de Blender (8 nov. 2026)

`blender/basse_cour.py` construit la Basse Cour à l'échelle 1:1 d'après le fichier AutoCAD DXF de 2015
(`sources/plans/basse-cour/2015-projet-basse-cour-autocad.dxf`), recalé sur le nuage LiDAR HD brut
(sol terrasse ouest à `124,72 m`, cour est à `124,12 m`, faîtage principal à `132,37 m`, souche sud à `133,49 m`)
et les photos (`sources/photos/basse-cour/`) : corps principal sud (`21,66 × 7,33 m`), four à pain au pignon sud
(`2,80 × 3,27 m`), aile nord basse chaufferie/buanderie (`10,45 × 3,76 m`), lucarnes passantes à fronton,
chaînes d'angle harpées en pierre blanche et roussard, muret de terrasse ouest.

    blender --background --python maquette-3d/blender/basse_cour.py -- <dossier> --volumes --cuire maquette-3d/blender/basse-cour.glb
    blender --background --python maquette-3d/blender/basse_cour.py -- maquette-3d/elevations --elevations
    py maquette-3d/outils/grille_elevations.py maquette-3d/elevations
    py maquette-3d/outils/glb_vers_js.py
    py maquette-3d/outils/assembler.py

## Les Écuries et la Maison du jardinier en détail (11-12 nov. 2026)

`blender/ecuries.py` est réécrit au niveau du détail d'architecture. Les mesures ont été relues sur le LiDAR HD
brut (tous les points), et les baies sur la photo aérienne de face (`2026-hugues-ecuries-depuis-toit-basse-cour`),
redressée sur les angles et les gouttières mesurés au LiDAR.

- **Calage.** Le bâtiment est 0,40 m plus à l'ouest et 0,43 m plus au nord que le contour BD TOPO. Le corps
  mesure 27,70 × 7,70 m, le pavillon 6,70 m de large avec 2,28 m de saillie sur la cour.
- **Toits.** Ailes à 50°, faîtage 9,72 m. Pavillon à faîtage est-ouest de 3,30 m (12,12 m), à 60° avec un coyau
  et un égout à 6,6 m. Tourelle à poivrière concave. Maison du jardinier avec **deux croupes** (et non un pignon) :
  à l'est, et à l'ouest contre le toit des Écuries, dont les noues sont formées par la rencontre des deux toits.
- **Baies.** Arcs segmentaires appareillés, jambages harpés, appuis. Porche en anse de panier
  (2,74 m, clef 3,16 m) qui ouvre sur une remise sombre. Portes charretières du pignon nord (3 m) et de l'aile nord.
- **Lucarnes passantes.** Gâble en pierre à rampants, crossettes, pierre de faîte et tympan, petit toit pénétrant
  le grand toit. La corniche et la gouttière s'arrêtent de part et d'autre, et la baie descend sous l'égout.
- **Pavillon.** Corniche à modillons, chaînes d'angle larges, lucarne à meneau et traverse, fentes.
- **Raccords et dépendances.** Rampants des pignons à redents et crossettes, treillage de bois côté potager,
  mur du potager avec sa porte de planches. L'**auvent** est un toit à un pan, adossé au mur est de la Maison du
  jardinier (de 2,74 m à 1,58 m) : lisse au mur, sablière sur trois poteaux, aisseliers, chevrons.
- **À vérifier sur place.** La charpente de l'auvent est une restitution (elle n'est sur aucune photo). Les baies
  de la Maison du jardinier, la fenêtre est du pavillon, les baies basses du pignon sud (derrière la haie) et le
  décor des tympans sont placés à l'œil.

Vues : `elevations/ec-elevation-*.png` (quadrillées) et `ec-axo-sud-ouest.png`, `ec-axo-nord-est.png`.

    blender --background --python maquette-3d/blender/ecuries.py -- maquette-3d/elevations --elevations
    py maquette-3d/outils/grille_elevations.py maquette-3d/elevations ec-elevations.json
    blender --background --python maquette-3d/blender/ecuries.py -- <dossier> --volumes --cuire maquette-3d/blender/ecuries.glb
    py maquette-3d/outils/glb_vers_js.py
    py maquette-3d/outils/assembler.py

La Basse Cour n'a pas été changée : ses baies sont rectangulaires, à chambranle plat et linteau droit (photo
de la cour est), sans arcs ni harpes.

## Prochaines étapes (retours de Hugues, 6 nov. 2026)

1. ~~Tourelle de brique : la recoller dans l'angle, d'après la photo `2026-hugues-sud-est-soleil-tourelle` : cul-de-lampe en pierre vers mi-hauteur, 2 fenêtres, toit pointu au-dessus du toit voisin.~~ Fait le 7 nov. 2026 d'après `2026-hugues-tourelle-brique-coucher` : dans l'angle, cul-de-lampe, deux baies harpées, bandeau, meurtrière.
2. ~~Hauteurs : mesurer chaque tour et chaque toit sur le LiDAR brut, tous les points et pas seulement la classe « bâtiment » (certaines tours sont classées en végétation).~~ Fait le 7 nov. 2026 : `plan-masse/outils/hauteurs_tours_lidar.py`, sommets reportés dans le script, château recalé sur le LiDAR.
3. Tour d'escalier : toit plus haut, plus pointu et plus large ; réduire le débord de corniche, ici et sur le pavillon. *Le 7 nov. 2026 : toit en pointe unique avec épi, sommet LiDAR 139,4 m ; largeur et corniche restent à faire.*

**7 nov. 2026, façade ouest :** le mur relie maintenant les deux tours (photo `2026-hugues-ouest-tours-brume-recreee`,
contour IGN) ; porte à imposte et larmier, perron jusqu'au sol, buis autour du pied des tours, fenêtre et lucarne
au-dessus, troisième niveau de baies et larmiers sur les tours. La tour sud-ouest est déplacée de 1,4 m vers l'est
(contour IGN et LiDAR). À partir de maintenant, on travaille surtout les volumes (Hugues).

**7 nov. 2026, façade nord** (photo de face `2026-hugues-nord-face-printemps`) : fenêtres ramenées à 1,42 m de large
(3,0 m de haut au rez-de-chaussée, 2,5 m à l'étage) ; encadrements au nu du mur, seules de petites pierres
saillent au-dessus du meneau et aux bouts de la traverse ; lucarnes affinées (1,78 m de large, appui 0,5 m
au-dessus de la corniche) ; porte d'entrée de 1,46 m, menuiseries en retrait. Les deux tours rondes ont la même
corniche (134 m) et la même flèche, plus pointue (139,6 m). La tour d'escalier garde un court faîtage avec deux épis,
comme le pavillon.

**Pour la façade sud** : Hugues a montré une photo d'hiver prise du sud-est qui montre bien les volumes ; les ifs
ont grandi depuis, ne pas s'y fier pour leur taille.

**8 nov. 2026, première passe de correction des 4 plans 2D du château (`chateau.py` / `elevations/`)** :
- **Façade Nord** : recul des buis sur le flanc ouest ; tour NO avec porte étroite à imposte et fronton triangulaire au RDC, fenêtre à meneau et fronton au R+1, fenêtre à meneau sur bandeau au R+2 et lucarne à fronton à redents ; 4e travée NO avec fenêtre étroite à fronton au RDC et petite lucarne ; 3 grandes lucarnes Nord à fronton chantourné sculpté et double corniche ; souche de cheminée élargie (`1,25 m`) ; suppression du trou de toiture à la jonction du pavillon Est ; fenêtre basse du pavillon Est descendue de `50 cm`.
- **Façade Sud** : suppression du relief des chaînes d'angle de la tour d'escalier carrée, élargissement de son faîtage à deux épis et ajout de sa 3e fenêtre basse grillagée ; tourelle en brique moins saillante (`r = 0,88 m`) à toit plus pointu ; ajout de la porte basse sous la travée gauche Sud-Ouest et de la petite lucarne basse au pied Sud de la tour SO ; ajout des 2 soupiraux et du balcon gothique en pierre taillée sur le logis central Sud ; rotation de la tour octogonale (`22,5°`, faces alignées Sud et Est avec 4 fenêtres centrées, fausses meurtrières sur les pans biseautés) ; ajout de la travée Sud du pavillon Est.
- **Façades Est et Ouest** : colonne de 4 fenêtres centrées sur la face Est de la tour octogonale ; pente symétrique des buis de part et d'autre du perron Ouest.

**À faire en priorité à la reprise sur les plans 2D du château (retours de Hugues + 2 vues de drone, 8 nov. 2026)** :
- **Tour octogonale plus large et beaucoup plus saillante vers le sud** (commentaire sur `elevation-est.png` + vues de drone `2026-hugues-drone-toits-sud-1.png` et `2026-hugues-drone-toits-sud-octogonale-2.png`) : elle est plus large que `r = 2,02 m` et ressort beaucoup plus vers le sud, environ au même niveau d'avancée que la tour d'escalier carrée ; son toit porte **deux lucarnes** (une côté Sud et une côté Est / Sud-Est).
- **Alignement des niveaux d'étages** (commentaire sur `elevation-est.png`) : les étages (et donc les niveaux d'appui/linteau des fenêtres au sous-sol, RDC, R+1, R+2 et combles) du pavillon Est, de la tour octogonale, de la tour d'escalier et du reste du château sont **au même niveau**.
- **Lucarnes et cheminées de la façade Sud d'après les 2 vues de drone (`2026-hugues-drone-toits-sud-1.png` et `2026-hugues-drone-toits-sud-octogonale-2.png`)** :
  - Entre la tour SO et la tour d'escalier : lucarne gauche à fronton carré/épaulé en pierre, lucarne droite à pignon à redents, et **haute cheminée en brique posée sur le mur gouttereau sud** entre ces deux lucarnes.
  - Sur la tour d'escalier carrée : lucarne sud à **pignon à redents** (pas de moineaux), et souche de cheminée à l'arrière nord-ouest du toit.
  - Entre la tourelle en brique et la tour octogonale : **grande lucarne gothique flamboyante sculptée** (à crochets, fleuron et meneau/traverse en pierre).
- Régénérer le modèle 3D (`chateau.glb` / `index.html`) uniquement une fois les 4 plans 2D validés par Hugues.

4. Fenêtres : vérifier le dernier calage des étages sur le pavillon et les lucarnes sud.
5. Lumière : couleurs de plein soleil, enduit chaud ocre, ciel bleu ; aujourd'hui l'ensemble est trop gris.
6. Matières : réduire l'échelle des taches, surtout sur les toits : elles font paraître le château tout petit.
7. Ensuite : muret sud trop haut, sculptures des lucarnes et de la porte, autres bâtiments, arbres, essai sur téléphone.

## 10 nov. 2026 : murs dessinés, fenêtres détaillées, sols, arbres

**Murs dessinés à plat (`outils/dessin_murs.py`).** Les défauts des murs (enduit tombé, pierres apparentes, chaînes
d'angle, pied humide) sont un dessin, pas des volumes. Chaque mur est déroulé comme une bande (longueur le long du
mur, altitude), à 60 px par mètre. Le même dessin sert aux élévations (version « papier », `blender/murs-papier.png`)
et à la maquette 3D (version couleur, `blender/murs-couleur.jpg`). Ordre des commandes :

    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --geometrie
    py maquette-3d/outils/dessin_murs.py
    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --elevations
    py maquette-3d/outils/grille_elevations.py maquette-3d/elevations

- **Relevé sur photo : façade nord seulement** (corps de logis et pavillon). La photo de face `chateau-nord-face.jpg`
  est redressée à l'échelle des élévations (44,2 px par mètre, calée sur l'angle du pavillon et le linteau du premier
  étage) ; les zones plus sombres ou plus rousses que l'enduit voisin deviennent des pierres apparentes.
- **Estimé à l'œil : tous les autres murs.** La part de pierre apparente de chaque mur est dans la table `MURS` du
  script ; la place exacte des plaques est tirée au hasard. À reprendre mur par mur avec des photos de face.

**Fenêtres (photo de face nord redressée).** Baies du corps de 1,52 m de large ; 2,42 m de haut à l'étage, 2,80 m au
rez-de-chaussée à gauche de la porte, 2,40 m pour les deux travées de droite (menuiserie bois, sans croisée de pierre).
Pavillon nord : 2,77 m et 2,36 m. Petits carreaux d'environ 30 × 45 cm, chambranle mouluré, appui sur deux consoles.
Lucarnes nord : gâble en accolade à crochets, écu, pinacles. Gargouille à l'angle sud-est du pavillon.

**Sols (`plan-masse/outils/sols_v1.py`).** Pelouses et allées délimitées en croisant la photo infrarouge IGN, la photo
IGN 2006-2010 (herbe verte), la photo actuelle et le LiDAR. `outils/preparer_donnees.py` repeint ensuite la photo du sol
de la maquette : pelouse verte, allées et cours en gravier clair. Les allées étroites sous les arbres ne sont pas vues.

**Arbres (ez-tree).** Bibliothèque : ez-tree 1.1.0 (Daniel Greenheck, licence MIT), téléchargée dans `prive/arbres/`
(hors Git). `outils/generer_arbres.mjs` en tire des modèles allégés (chêne, frêne, tremble, pin, en petit, moyen et
grand) ; `outils/arbres_vers_js.py` les réunit avec les images de feuilles et d'écorce dans `arbres.js`. De près, chaque
arbre du LiDAR devient un de ces modèles, choisi selon sa sorte (feuillu ou conifère) et sa hauteur ; de loin, il garde sa
couronne simple. L'espèce est tirée au hasard : le LiDAR ne dit pas si un feuillu est un chêne ou un frêne. Les pins
parasols, les marronniers et les châtaigniers n'existent pas dans ez-tree ni en modèle libre et léger sur internet
(recherche du 10 nov. 2026 : uniquement des modèles payants de 100 000 polygones et plus) : ils sont fabriqués avec des
réglages maison dans `generer_arbres.mjs`, et leurs feuilles sont dessinées par `outils/feuilles_maison.py`. Formes
réglées à l'œil, à corriger sur photos.

**Périmètre détaillé (10 nov. 2026, demande de Hugues : trois fois plus large).** Herbe : 57 m sur ordinateur, 30 m sur
téléphone, dense dans le tiers central puis plus clairsemée. Arbres complets : jusqu'à 285 m sur ordinateur et 84 m sur
téléphone, mais seuls les plus proches le deviennent (200 en qualité haute, 120 en moyenne, 60 en basse ; le quart sur
téléphone), sinon l'affichage chute. À pied, le disque détaillé est poussé vers l'avant, dans l'axe du regard.

    cd prive/arbres
    node ../../maquette-3d/outils/generer_arbres.mjs
    cd ../..
    py maquette-3d/outils/arbres_vers_js.py
    py maquette-3d/outils/assembler.py

## Relecture et corrections (12 nov. 2026)

Relecture des commits du 10 au 11 nov. 2026 ; corrections validées par Hugues :
- **Zones** : les trois étangs reprennent le tracé de Hugues du 11 nov. (le contour BD TOPO remis entre-temps est
  abandonné) ; 23 zones marquées « validé » sans validation repassent « à vérifier » (potager, allées du jardin,
  osiers, allée z266, haie z267).
- **Basse Cour** : hauteurs d'avant le 11 nov. (égout 3,51 m, faîtage 7,65 m, aile nord 3,35 m) ; les valeurs
  remontées n'avaient pas de source et le LiDAR donne un faîtage vers 7,63 m et l'aile nord au plus à 3,25 m.
- **Château** : toit sans taches (demande de Hugues du 10 nov.) ; modèle et élévations recuits avec les retouches
  du 11 nov. (fenêtres ouest du pavillon, cheminées, corniche). L'égout du pavillon à 132,85 m suit la remarque de Hugues
  (« son toit descend plus bas ») mais n'est pas mesuré. `chateau.js` (secours) : souche ouest nord rectangulaire,
  sud carrée.
- **Chapelle** : en-tête des sources rétabli, débord du toit 0,25 m (LiDAR).
- **Maison de la Grille** : murs en moellon ocre comme sur la photo (et non en brique rouge), chaînes d'angle droites,
  petite souche au faîte du pignon sud au lieu d'une grande cheminée sur le versant (le LiDAR n'en voit pas ; hauteur
  estimée), pas de vantaux au portail (option `--grille` pour les remettre).
- **Arbres** : les rectangles qui forçaient les pins parasols et les feuillus sont retirés ; la sorte vient du LiDAR
  seul, en attendant que Hugues pointe les essences dans l'éditeur.
- Vues `vue-*.png` ignorées par Git ; `pts_grille_lidar.csv` rangé dans `prive/lidar/`.

## Toits et niveaux d'étage remesurés dans les nuages (12 nov. 2026)

Remarque de Hugues sur la photo nord lointaine : « le pavillon a un angle différent et son toit descend plus bas, ainsi
que le toit principal ». Mesure dans le nuage de la vidéo Route 72 et le LiDAR (plans ajustés pan par pan, coupes au
droit des murs ; scripts `prive/drone/test1/calage/t4_*.py`, hors Git). Le nuage Bebop n'est pas utilisable ici (il ne
suit aucun pan de toit sur ces coupes).
- **Pentes justes** : corps 53,5°, pavillon 61,6° au nord et au sud, croupe est ~66°.
- **Débord** : le toit sort d'environ 0,4 m (corps) à 0,45 m (pavillon) au-delà du mur. Bord bas : corps 130,4 m au nord
  et 130,3 m au sud (la maquette s'arrêtait au mur, à 131,3 m au nord) ; pavillon 132,6 m au nord et à l'est, 132,5 m au
  sud. Le pan sud du corps coupe le mur à 130,55 m (et non 130,75 m) ; celui du pavillon est plus bas que le nord : son
  faîtage est décalé de 0,15 m vers le nord. Les corniches passent sous le bord du toit.
- **Niveaux d'étage descendus de 0,45 m** (RDC 126,25 ; 1er 129,85 ; R+2 132,15 m ; sous-sol inchangé), ainsi que les
  lucarnes nord du corps et du pavillon. Le linteau du 1er étage (130,3 m) servait à caler la photo de face nord sans avoir
  été mesuré. Le nuage montre les baies du sud plus bas (haut du 1er étage vers 129,6 m) et la photo lointaine, calée sur
  le bord du toit mesuré, met le haut des baies du 1er étage ~0,5 m sous ce bord. La photo de face est recalée d'autant
  (`dessin_murs.py`, `alt_y0`).
- Contrôle : la photo nord lointaine superposée à l'élévation nord (`t4_compar-nord.jpg`) tombe sur le bord du toit, le
  faîtage, les fenêtres, les lucarnes et la porte. Les souches de cheminée ne tombent pas toutes au même endroit (à revoir).
- Les élévations sont refaites ; `chateau.glb` n'est pas recuit (en attente de la validation de Hugues).

## Rendus depuis le point de vue des photos, et retours de Hugues (13 nov. 2026)

**Pourquoi.** Une élévation est une vue sans perspective ; sur une photo, ce qui est plus loin paraît plus petit et se
rapproche du centre de l'image. Sur la superposition du 12 nov., les tours sud semblaient « décalées vers l'est » : c'était
la perspective (elles sont 6 à 10 m derrière la façade nord). `outils/caler_photo.py` calcule la position, l'orientation
et la focale de l'appareil à partir de points connus en 3D (cheminées et sommets au LiDAR, coins de murs du nuage du
drone), repérés à la main sur la photo (`outils/photos-points.json`) ; l'appareil est supposé tenu à 1,6 m du sol LiDAR.
`chateau.py --photos` rend alors la maquette depuis ce point de vue, et `caler_photo.py --superposer` en trace les traits
en rouge sur la photo (`elevations/photo-*-superpose.jpg`). Écart moyen des points de calcul : 2,7 à 3,4 px.

    py maquette-3d/outils/caler_photo.py
    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --photos maquette-3d/elevations/photos-calage.json
    py maquette-3d/outils/caler_photo.py --superposer

Photos calées : nord lointaine (allée) et sud lointaine (prairie, grise). La photo de l'étang
(`2026-hugues-sud-lointain-etang-reflet.webp`) est trop petite pour un calage (château ~110 px de large).

Corrections (retours de Hugues et mesures) :
- **Largeurs** : vues de dessus, les murs du nuage Route 72 tombent sur le plan (tour d'escalier 5,4-5,5 m de large côté
  sud, face sud du pavillon, tour octogonale). Rendues avec la perspective, les deux photos concordent.
- **Faîtage du pavillon** prolongé vers l'est (~0,7 m) : les deux photos placent son bout est plus loin ; la croupe est
  passe à ~66,5°, la pente mesurée dans le nuage.
- **Tour d'escalier** : égout ramené à 132,8 m (nuage : mur vertical jusqu'à 132,0 m, corniche 132,25-132,75 m, pan à
  66-68°). Toit plus haut et plus pointu. La photo sud la place encore ~0,5 m plus bas (précision du calage).
- **Tour octogonale** : une seule lucarne, au sud (celle de la face est est retirée), baie juste au-dessus des mâchicoulis.
- **Pavillon** : lucarne sud à l'aplomb des fenêtres, au nu du mur, même dessin que la lucarne nord.
- **Cheminées** : les deux souches ouest inversées (la carrée au nord, la rectangulaire nord-sud au sud) ; centres recalés
  sur le LiDAR ; hauts de brique = sommet LiDAR - 0,3 m (le couronnement ajoute 0,31 m) ; souche est du pavillon plus basse
  et moins large (couronnement ~139,55 m) ; nouvelle souche sur le cône de la tour sud-ouest, côté est (LiDAR ~136,3 m).
- **Tourelle de brique** : pointe à 139,2 m (photo sud calée).

**Photo de l'étang recadrée (13 nov. 2026, soir).** Recadrage par Hugues de la photo prise quelques mètres au sud de
l'étang du milieu (`2026-hugues-sud-etang-recadre-facade.webp`, ~36 px/m). Le calage place l'appareil en (46 E ; -250 N),
sur cette berge (contrainte de lieu de 15 m, `lieu` dans `photos-points.json`). Avec le LiDAR :
- **Tour d'escalier** 5,25 m de large au lieu de 5,5 m (face ouest rentrée de 0,25 m ; face est en place dans le nuage) ;
  faîtage de 1,7 m (LiDAR 1,69 m) à 139,35 m (LiDAR 139,44 m couvre-faîtage compris).
- **Pavillon** : faîtage à 141,3 m (LiDAR hors épis 141,2-141,4 m), de x = 12,5 à 16,2 m (LiDAR 12,48-16,32 m) :
  plus long vers l'est qu'avant. Écart moyen des trois calages : 1,6 à 4 px.

**Façade sud recalée point par point, et photo du toit de la Basse Cour (13 nov. 2026, soir).** Sur la photo de l'étang
(façade quasi parallèle à l'image, 36 px/m), chaque baie de la photo est comparée à celle de la maquette :
- colonne sud du pavillon (fenêtres et lucarne) ~0,4 m plus à l'ouest (`T_PAV_SUD` 0,68 -> 0,64) ;
- travée du balcon (soupirail, balcon, 1er étage, lucarne gothique) ~0,6 m plus à l'est (`T_BALCON` 0,39 -> 0,47) ;
- baies de la tour d'escalier ~0,75 m plus bas (122,95 / 126,65 / 130,45 m) ;
- baies de la partie ouest plus grandes (1er étage 2,35 m, rez-de-chaussée 2,6 m, travée est 1,55 m de large) ;
- tour octogonale plus large (rayon 2,75 m, ~5,1 m entre faces), faces sud et est gardées en place (nuage du drone) ;
- tourelle de brique plus large (rayon 0,9 m, demande de Hugues ; la photo ne permet pas de la mesurer, elle est dans l'angle).
La photo prise du toit de la Basse Cour (`2026-hugues-nord-depuis-toit-basse-cour.webp`) est calée sur les cheminées du
château (LiDAR), les lucarnes nord et la souche centrale de la Basse Cour (repère `monde`, contrainte de sol retirée :
`"sol": false`) ; l'appareil est retrouvé en (3,3 E ; 86,1 N ; 132,1 m), au faîtage de la Basse Cour. Contrôles : hauts
des fenêtres nord du 1er étage à 1-3 px (confirme les étages descendus de 0,45 m) ; pointes des tours rondes ouest
ramenées à 139,0 m (photos et LiDAR concordent). Reste ~0,3 m d'écart sur la position de la pointe de la tourelle.

## Les ifs de l'allée des vaches mesurés au LiDAR (13 nov. 2026)

Les 14 ifs (anciens buis, remplacés à la même place vers 2025) sont visibles dans le LiDAR HD : quelques points de 0,6 à
1 m au-dessus du sol. Leurs centres (`maquette-3d/outils/ifs-lidar.json`, reportés dans `plan-masse/zones.json`, statut
« validé ») forment deux rangées droites à 0,1 m près, avec un pas de 5,49 m, à 6,0-6,3 m l'une de l'autre. L'allée est
orientée à -16° du nord : son axe passe par la porte nord, mais elle n'est pas perpendiculaire à la façade (~7,5°).
La rangée est du plan était juste à 0,2 m près ; la rangée ouest était 1 à 1,5 m trop à l'ouest.

Contrôle : la photo de groupe (`2026-hugues-groupe-ifs-5e-rang-facade-nord.webp`) est calée sur la façade nord ; avec une
focale de téléphone (~1000 px ± 7 %, sinon distance et focale se compensent : option `focale` de `photos-points.json`),
l'appareil se place en (-8,6 E ; 44,1 N), à la 5e rangée, à 2 m de l'if est, comme le disait Hugues. Les ifs du LiDAR,
projetés en cyan sur la superposition, tombent sur les buis de la photo.

Vidéo Bebop de 18 s (12 oct. 2019, allée des buis et écuries) : elle n'avait pas servi au nuage Bebop (fait sur la
vidéo de 83 s). Essai COLMAP le 13 nov. (72 images à 4 par seconde, `prive/drone/bebop18/`) : seulement 6 images
assemblées, inutilisable en l'état.

**Ifs : rangées rapprochées d'après les photos du perron et de la lucarne (13 nov. 2026).** Calées avec l'appareil à
sa place (perron de la porte nord ; lucarne nord de la travée de la porte : options `lieu` et `altitude`), les deux
photos de Hugues ne tombent juste qu'avec des rangées ~1,2 m plus serrées que le LiDAR (écart 9,2 -> 2,6 px ; recherche
par `outils/ecart_rangees_ifs.py`, à lancer depuis `maquette-3d/outils`) ; la photo aérienne 2006-2010 donne le même écart (~1,15 m). Les photos ne
disent pas laquelle des rangées bouge : le décalage est partagé (0,6 m chacune vers l'axe), ce qui garde l'allée dans
l'axe de la porte. Rangées à ~4,9-5,0 m l'une de l'autre ; position latérale absolue à ~0,4 m près. `ifs-lidar.json`
garde les centres LiDAR bruts (`lidar_est`, `lidar_nord`). Appareils retrouvés : perron (1,2 E ; 7,7 N ; 124,1 m),
lucarne (1,3 E ; 6,4 N ; 131,7 m). Les anciens buis faisaient ~1,2 m de haut (le LiDAR les voyait à 0,6-1 m).

## Méthode : caler une photo sur la maquette (récapitulatif, 13 nov. 2026)

But : comparer la maquette à une photo avec la même perspective, et mesurer sur la photo ce qui manque (positions de
baies, hauteurs, ifs). Outils : `outils/caler_photo.py`, `outils/photos-points.json`, `blender/chateau.py --photos`.

1. **Archiver la photo** dans `sources/photos/chateau/` (nom parlant, `2026-hugues-…`). Garder l'image entière si possible
   (sa focale est alors celle du téléphone) ; un recadrage marche aussi s'il est net.
2. **Repérer des points connus en 3D** et leurs pixels (agrandir la photo avec une règle en pixels). Par ordre de
   fiabilité : sommets de cheminées et faîtages au LiDAR (centre des points à moins de 0,3 m du plus haut, dans 1,2 m),
   coins de murs et bords de toit du nuage Route 72, axes des lucarnes, ifs (`outils/ifs-lidar.json`), bâtiments voisins
   en repère `monde` (Basse Cour : `uv_vers_monde` de `basse_cour.py`). Coordonnées : `maquette` = repère de chateau.py
   (x est, z sud) ; `monde` = repère LiDAR (est, nord, altitude). `px` = (colonne, ligne) ; `null` pour n'utiliser
   qu'une coordonnée (une arête verticale ne donne que la colonne). Ce qu'on veut tester est marqué `controle` : il ne
   sert pas au calcul, on regarde seulement où la caméra calée le place.
3. **Contraindre ce qui est ambigu** (dans `depart`) : photo à la main = appareil 1,6 m au-dessus du sol LiDAR (par
   défaut) ; `"sol": false` pour un toit ou une fenêtre ; `lieu` [est, nord, rayon] si l'endroit est connu (berge d'un
   étang, perron) ; `altitude` [m, tolérance] (lucarne) ; `focale` [px, tolérance %] pour une photo entière de
   téléphone (~1000 px pour 1260 px de large). Sans ces contraintes, une photo lointaine ou de face peut « reculer en
   zoomant » : deux solutions presque équivalentes (étang, photo de groupe).
4. **Calculer** : `py maquette-3d/outils/caler_photo.py` (écart moyen visé : quelques px). Un écart qui suit un
   schéma (une rangée toujours à droite, un étage toujours trop haut) signale une erreur de la maquette, pas du calage.
5. **Rendre et superposer** : `blender … chateau.py -- maquette-3d/elevations --photos maquette-3d/elevations/photos-calage.json`,
   puis `py maquette-3d/outils/caler_photo.py --superposer` : traits de la maquette en rouge, ifs en cyan
   (`elevations/photo-<nom>-superpose.jpg`). Corriger `chateau.py`, refaire les élévations, recommencer.

Pièges rencontrés : Blender ne signale pas une erreur de syntaxe dans le script (il sort normalement) : vérifier
« PHOTOS TERMINEES » ou « ELEVATIONS TERMINEES » dans la sortie. Les imports de l'éditeur de zones réécrivent
`zones.json` en entier : recharger l'éditeur avant d'enregistrer, et repérer les zones par leur identifiant.

## Pelouses de l'allée des vaches recalées sur les photos redressées (13 nov. 2026)

Les photos de la lucarne et du perron, déjà calées pour les ifs, sont « redressées » sur le sol LiDAR
(`outils/redresser_photo.py` → `elevations/photo-<nom>-redressee.jpg`, et `-redressee-zones.jpg` avec les zones et une
grille de 5 m) : vue du dessus à l'échelle, où l'on mesure les bords en mètres. Seul le sol est juste (ifs, murets et
arbres sont étirés vers le fond). Les ifs LiDAR tombent sur leurs pieds, ce qui valide le redressement.

- **Allée des vaches (z002)** : gravier de **3,1 m** de large (lucarne, 23 mesures de N 22 à N 55 ; perron : 2,9-3,4 m),
  centré sur l'axe des ifs à 0,1-0,3 m près (axe E = 2,764 − 0,2876 N, cap −16°). La zone faisait 5-6 m et passait
  sur les ifs ; les ifs sont maintenant dans les pelouses, à ~1 m du gravier.
- **Limite pelouses / cour** (z001, z146, z004, z005) : 1 à 1,5 m plus au nord qu'avant ; passe par les deux bornes
  de pierre de l'entrée (−5,0 ; 21,1) et (−1,75 ; 21,75). Les deux photos s'accordent à ~0,3 m. Au-delà de E +5 et
  en deçà de E −20, pas vu : anciens sommets gardés.
- **Place Saint-Pierre** : marches entre N ≈ 54,6 et 56 ; le muret est (z171, LiDAR) tombe sur le muret de la photo,
  pas de correction. Le muret ouest et le côté ouest de la place sont cachés par les arbres. Pointe parasite (sommets
  répétés) retirée du contour z145.
- Non corrigé : bord ouest de la pelouse z146 côté bois (feuilles mortes, limite floue) ; z001 au-delà du champ des photos.

## Prochaine étape : caler finement les façades nord et ouest (préparé le 13 nov. 2026)

Méthode : celle du récapitulatif ci-dessus (`caler_photo.py`, `photos-points.json`, rendu `--photos`, `--superposer`),
appliquée photo par photo. On cale d'abord l'appareil sur des points sûrs, puis on lit les écarts de la maquette.
Une erreur de la maquette se voit à un écart régulier (même sens sur toute une rangée de baies), pas à un point isolé.

**Points sûrs disponibles côté nord** (à mettre en `calcul`) : sommets de cheminées et faîtages (LiDAR,
`plan-masse/hauteurs-tours-lidar.csv`), pieds des 14 ifs ou anciens buis (`outils/ifs-lidar.json`, mêmes places), les
deux bornes de pierre de l'entrée de l'allée (−5,0 ; 21,1) et (−1,75 ; 21,75), les bords du gravier de l'allée
(3,1 m, axe E = 2,764 − 0,2876 N), le muret est de la place Saint-Pierre (z171). Sur la façade, en `controle` :
axes des baies et des lucarnes, appuis et linteaux, corniche, porte nord (axe de l'allée), arêtes des tours.

**Photos de la façade nord, dans l'ordre conseillé :**
1. `2026-hugues-nord-face-printemps.webp` (1260 × 945, photo entière de téléphone : focale ~1000 px, appareil à
   1,6 m). Prise depuis la place Saint-Pierre, axe de l'allée : façade presque de face, jeunes ifs, piliers à boule
   des murets au premier plan. **La meilleure pour les hauteurs** (baies, corniche, lucarnes). Piliers à mesurer au
   LiDAR pour en faire des points sûrs.
2. `2026-gmaps-nord-recul-allee-buis.webp` (Google Maps, recadrage d'un panorama : **focale libre**). Haut de l'allée,
   anciens buis : les 14 buis donnent une perspective connue, donc un calage solide.
3. `2026-gmaps-2020-nord-milieu-allee-buis.webp` (Google Maps, sept. 2020, focale libre). Milieu de l'allée, plus
   près : détails des lucarnes, cheminées, tour ronde nord-ouest, massifs d'hortensias.
4. Déjà calées, pour contrôle : `nord-lointain`, `nord-toit-basse-cour`, `groupe-ifs`, `ifs-perron`, `ifs-lucarne`.
   Autres vues utiles : `aerien/aerien-vue-haute-facade-nord-et-cour.jpg` (vue de drone, toits et cour),
   `2026-hugues-lucarne-nord-detail.png`, `2026-hugues-detail-porte-nord.webp`,
   `2026-hugues-travee-nord-ouest-detail.png`.
   Ce qu'on vérifie : position en largeur de chaque travée (déjà faite pour le sud, à faire au nord), hauteurs
   d'appui et de linteau à chaque étage, hauteur de corniche, forme et hauteur de chaque lucarne, cheminées. Au sol
   (`redresser_photo.py`) : bord de la cour gravillonnée au pied de la façade, plate-bande z012, massifs.

**Façade ouest (deux tours rondes et pavillon) :**
- `2026-gmaps-2023-nord-ouest-enfilade-tour-ronde.webp` (Google Maps, sept. 2023, focale libre) : tour ronde
  nord-ouest au premier plan et façade nord en enfilade, avec ses deux cordons, ses baies et sa lucarne de toit.
  Bonne pour la tour NO et la profondeur des travées nord.
- `2026-gmaps-tours-ouest-contre-plongee.webp` (même vue que la photo envoyée le 13 nov.) : les deux tours rondes et
  le pavillon carré en forte contre-plongée. La perspective verticale, très marquée, fixe bien la focale : on en tire
  les hauteurs des cordons, de l'égout et des pointes des cônes. Points sûrs : pointes des cônes et cheminées
  (LiDAR), pied des tours (sol LiDAR).
- Autres : `2026-hugues-ouest-depuis-allee-hiver.webp`, `2013-tours-ouest.jpg`, `chateau-tours-ouest-ifs.jpg`,
  `chateau-ouest-depuis-allee.jpg`, `chateau-sud-ouest-*.jpg`, `2026-hugues-tour-nord-ouest-*`.
  `2026-hugues-ouest-tours-brume-recreee.webp` : son nom dit « recréée » ; demander à Hugues si elle est retouchée avant de mesurer dessus.
- Ce qu'on vérifie : rayon et centre des deux tours (à croiser avec le LiDAR), hauteur des cordons et des
  corniches de tour, pente et hauteur des cônes, baies des tours (nombre, axes, hauteurs), muret de terrasse ouest.

**Pièges :** sur les photos Google Maps, ne pas imposer de focale, et vérifier qu'il n'y a pas de recadrage
asymétrique (le centre optique peut ne pas être au milieu de l'image) ; si l'écart reste grand, ajouter le centre
optique aux inconnues de `caler_photo.py`. Photos à la main : laisser la contrainte « 1,6 m au-dessus du sol ».
Renseigner `lieu` quand l'endroit est connu (place Saint-Pierre, tel rang de buis).

## Façade nord calée finement : photo de face et vue Google du haut de l'allée (13 nov. 2026)

**Photo de face** (`2026-hugues-nord-face-printemps.webp`, point `nord-face` de `photos-points.json`). Calée sur les
cheminées et faîtages (LiDAR), les axes des lucarnes et les deux bornes de l'entrée de l'allée (écart moyen 3,05 px).
Les jeunes ifs ne servent pas au calage (voir plus bas). La focale n'est pas celle d'un téléphone en grand-angle :
1836 px, soit un zoom ×1,8 environ. L'appareil se retrouve en (-17,6 E ; 72,7 N), environ 8 m au nord des murets de la
place Saint-Pierre. Les **piliers à boule** sont donc aux bouts des murets (N 63-64). Le LiDAR ne les voit pas (aucun
point isolé à 1,5-2 m au-dessus du sol à cet endroit, sans doute à cause du feuillage) : ils ne servent pas de points sûrs.
Mesures sur la photo, reportées sur le plan de la façade (~26 px/m) :
- 1er étage : linteaux 129,73-129,82 m (maquette 129,85), appuis 127,43-127,54 (127,43) ; rez-de-chaussée : linteaux
  126,29-126,39 (126,25), appuis 123,56 / 123,87 / 123,99 (123,45 / 123,85 / 123,85) ; bord du toit 130,5 (130,4).
- Lucarnes : baie de 130,9 à 132,75 m (maquette 130,82-132,63), soit 0,1 m plus haut, à la limite de la précision.
- Pavillon : linteaux et appuis à 0,15 m près ; soupirail haut à 121,9 m (122,25).
- Travées en largeur : écarts de 0,02 à 0,2 m réguliers d'est en ouest (effet d'échelle du calage) : rien à corriger.
- **Porte nord corrigée** : l'arc est surbaissé (flèche 0,57 m) et non en plein cintre ; naissance à 125,49 m, haut
  du vitrage à 126,06 m (la maquette l'avait 0,5 m trop haut). `chateau.py` : `PO_NAIS`, `PO_FLECHE`.

**Vue Google du haut de l'allée** (`2026-gmaps-nord-recul-allee-buis.webp`, `nord-recul-buis`). Focale libre (829 px)
et hauteur d'appareil libre. Calée sur les cheminées, les faîtages, les axes des lucarnes et les pieds des buis des
rangs 6 à 4 (écart moyen 3,2 px). L'appareil se retrouve en (-13,4 E ; 57,1 N ; 126,4 m), au bout de l'allée. Le gros
buis coupé au premier plan est au rang 7 (l'hypothèse « rang 5 » donnait 100 px d'écart sur ce buis). Les buis tombent
juste avec les positions rapprochées de `ifs-lidar.json` (`est`/`nord`), et les baies tombent sur la maquette.

**Jeunes ifs plus écartés que les anciens buis** (remarque de Hugues). Pieds des jeunes ifs de la photo de face
reportés sur le sol LiDAR : **3,0-3,2 m de l'axe** de l'allée de chaque côté (rangées à ~6,2 m l'une de l'autre). Les
anciens buis (photos du perron, de la lucarne, Google 2020, photo aérienne 2006-2010) sont à ~2,5 m de l'axe (~5,0 m
entre rangées). Les ifs ont donc été écartés d'environ 0,6 m de chaque côté lors de la replantation. Les centres
**bruts** du LiDAR (`lidar_est`/`lidar_nord`, 2,9-3,1 m de l'axe) tombent sur les jeunes ifs et non sur les buis :
le LiDAR HD a peut-être été relevé après la replantation (date du relevé à vérifier). La position le long de l'allée ne
se mesure pas sur cette photo (vue rasante).

**Toits du pavillon et de la tour d'escalier « épatés »** (remarques de Hugues). Les pans ne sont pas plats : une
courbe douce et continue, plus raide en haut, qui s'adoucit vers le bord bas. Arête nord-est du pavillon mesurée sur la
vue Google (sur fond de ciel) : sur la droite égout-faîtage en haut, 0,5-0,6 m dessous dans la moitié basse. Tour
d'escalier (photo de l'étang) : arêtes à 2,8-3,1 m/m entre 138,7 et 135,4 m, plus raides que la droite (2,2 m/m) ; le
bas est caché par le toit du corps. `chateau.py`, `toit_courbe()` : hauteur = t - 0,67 t (1 - t)^3, avec t = 0 au bord
bas et t = 1 au faîtage (pente au bord bas ~1/3 de la pente moyenne, sans angle). Bord bas, débord et faîtage inchangés.
L'arête calculée du pavillon passe à 0,1 m près des mesures, sauf dans le dernier demi-mètre : la pointe du bord bas de
la photo est 0,3 m plus bas et plus près du faîtage que celle de la maquette (5 px, précision du calage). Un premier
essai avec une cassure (deux pans plats) a été abandonné : les photos montrent une courbe. Le côté ouest du pavillon
n'est pas vérifié (sa silhouette se détache mal sur le toit du corps).

**Tour d'escalier et tour octogonale, photo du sud-est** (`2026-hugues-sud-escalier-tourelle-octogonale.webp`,
envoyée par Hugues le 13 nov. 2026, `sud-escalier`). Photo entière de téléphone (focale 661 px), contre-plongée ; calée
sur les bouts du faîtage de la tour d'escalier, la pointe de la tour octogonale, le pied de l'arête sud-est de la tour
d'escalier (sol LiDAR 120,1 m) et les coins de sa corniche (3,4 px). Appareil en (11,9 E ; -20,4 N).
- Tour d'escalier : l'arête sud-ouest, sur fond de ciel, passe jusqu'à 0,35 m sous la droite et s'aplatit au bord bas,
  qui déborde d'environ 0,1 m. Cela correspond à une courbure de 0,5-0,6, proche du 0,67 du pavillon : même courbe gardée.
- **Tour octogonale** (profil remplacé, voir plus bas) (Hugues : « la pointe prend un angle plus fin en haut ») : l'arête ouest-sud-ouest passe 0,4 m sous
  la droite à 0,2 m de la pointe et ~1 m dessous à mi-hauteur. Pans courbes, hauteur = t^1,6 (raides près de la pointe,
  évasés sur les mâchicoulis), qui suit la mesure à 0,03 près en fraction de hauteur.
- Corniche de la tour d'escalier (Hugues : « de grosses corniches ») : la corniche générique (0,66 m de profondeur)
  sortait au-dessus du toit courbe, plus plat en bas. D'après la photo, c'est une bande mince (~0,2 m) et le toit
  déborde par-dessus d'environ 0,2 m : `ES_DEB`, corniche propre à la tour.
- Silhouette de la maquette tracée sur la photo : les deux toits sont courbes comme sur la photo ; il reste ~5 px
  d'écart (maquette un peu plus large à mi-hauteur), de l'ordre de l'erreur du calage (5-7 px aux coins de la corniche).

`chateau.glb` n'est pas recuit (en attente de la validation des superpositions).

## Vue Google 2020 et façade ouest (13 nov. 2026)

**Vue Google 2020 du milieu de l'allée** (`nord-milieu-2020`, 4,1 px ; appareil en (-11,0 E ; 51,2 N), focale 1358 px).
Baies, porte et petite lucarne ouest tombent sur la maquette : rien à corriger. La pointe de la tour sud-ouest y paraît
décalée de 10 px, mais trois autres photos la placent à 2 px près (identification douteuse sur cette vue) : non corrigé.

**Vue en contre-plongée du sud-ouest** (`2026-gmaps-tours-ouest-contre-plongee.webp`, `ouest-contre-plongee`, 4,9 px ;
appareil en (-28,2 E ; -21,1 N), focale 916 px). Calée sur la pointe de la tour nord-ouest, les bouts du faîtage et les
coins du bord du toit de la tour d'escalier, et l'angle rentrant tour d'escalier / façade sud au sol (sol LiDAR 120,4 m).
La cheminée de brique visible à droite de la tour sud-ouest n'est ni la souche ouest sud ni celle du cône (non identifiée).
**Vue 2023 du nord-ouest** (`2026-gmaps-2023-nord-ouest-enfilade-tour-ronde.webp`, `nord-ouest-2023`, 6 px ; appareil
en (-37,2 E ; 12,7 N), focale 1396 px) : calage moins bon (presque tous les points sûrs sont loin, la tour est au
premier plan). Points utiles : souche du pignon ouest (LiDAR 137,2 m vers (-13,95 ; 1,95)).
- **Tour sud-ouest** : baies (colonnes à 3,05 et 1,42 rad, maquette 3,10 et 1,43), cordon (130,5-130,97 m) et corniche
  (133,15-134,25 m) tombent sur la maquette. Sert de contrôle du calage.
- **(Annulé, voir plus bas.) Baies de la tour nord-ouest tournées de 0,32 rad (18°) vers le sud-ouest** : colonne ouest à 2,97-3,01 rad
  (contre-plongée) et 2,87-2,93 (vue 2023), colonne nord à -2,03 (vue 2023), au lieu de 3,30 et -1,72. `chateau.py` :
  `CAP_NO_NORD`, `CAP_NO_OUEST` (la lucarne du cône suit la colonne nord). Après correction : 1,6 px sur la contre-plongée.
- **Hauteurs de la tour nord-ouest : maquette gardée.** Lues au droit de la tour, les deux photos la mettaient 0,5 à
  0,9 m plus bas que la tour sud-ouest (cordon 130,1-130,6 m, corniche 132,5-133,3 m, au lieu de 130,85-131,05 et
  133,7-134,05 m). Hugues confirme le 13 nov. que les deux tours sont symétriques et de même taille (sauf les portes et
  les cheminées) : l'écart vient du calage (tour lointaine sur la contre-plongée, vue 2023 mal calée).
- **(Annulé, voir plus bas.) Cônes des tours rondes courbes** (Hugues : toits légèrement bombés, plus pointus au sommet). Silhouette du cône
  nord-ouest sur la contre-plongée : rayon 0,3-0,5 m plus petit que le cône droit à mi-hauteur, base évasée sur la
  corniche. `chateau.py`, `cone_courbe()` : hauteur = t^1,5 (exposant mesuré 1,1 à 2,0 selon les points), même toit pour
  les deux tours. La silhouette rendue suit celle de la photo.
- Rayon et centre : les silhouettes de la tour sud-ouest tombent juste ; celle de la tour nord-ouest aussi à gauche, mais
  la vue 2023 la montre ~19 px plus large à droite (rayon ~2,6 m au lieu de 2,49 ?), non confirmé.
- Non vérifié : muret de la terrasse ouest (caché par les haies). Façade ouest entre les tours : la vue 2023 montre un
  pignon de pierre avec sa souche, une petite fenêtre haute, une fenêtre au 1er étage et une porte ; la maquette a une
  lucarne à la place de la petite fenêtre haute (à vérifier sur une vue de face).
- Photo `2026-hugues-ouest-tours-brume-recreee.webp` non utilisée (peut-être retouchée : demander à Hugues).

`chateau.glb` n'est toujours pas recuit (en attente de la validation des superpositions).

**Retours de Hugues sur le rendu (13 nov. 2026, fin d'après-midi) : corrections annulées.** Une des photos proches
(sans doute la contre-plongée Google, prise au grand-angle) déforme l'image et a faussé deux mesures :
- **Cônes des tours rondes** : « beaucoup trop convexes » ; retour au cône droit (pointe simplement triangulaire).
- **Tour octogonale** : pans droits, seule la pointe s'affine un peu (dernier tiers, au plus ~0,17 m sous la droite),
  au lieu du profil t^1,6.
- **Baies de la tour nord-ouest** : la colonne nord doit être dans l'axe des fenêtres de la façade nord ; retour aux
  caps d'origine (-1,72 et 3,3 rad). La rotation de 0,32 rad est abandonnée.
Leçon : sur une photo proche prise au grand-angle (contre-plongée, téléphone près du mur), les bords de l'image sont
déformés ; `caler_photo.py` suppose une image sans distorsion. Ne pas en tirer de mesures aux bords de l'image, ou
ajouter la distorsion aux inconnues du calage.

**Tours rondes : corniche et toit plus bas (13 nov. 2026, Hugues).** Nouvelle photo calée, lointaine et nette :
`chateau-sud-depuis-prairie.jpg` (`sud-prairie`, 9,8 px ; appareil en (-2,9 E ; -50,6 N)), calée sur la tour d'escalier,
les pointes des tours sud-ouest et octogonale et la souche du cône sud-ouest. Corniche de la tour sud-ouest vers
132,3-133,1 m et cordon vers 130,0 m, comme les deux vues ouest pour la tour nord-ouest (corniche 132,5-133,3 m ; cordon
130,1-130,6 m), écart écarté à tort plus haut. `chateau.py` : égout des cônes 134,0 -> 133,0 m (pointe 139,0 m
inchangée : cône plus haut et plus raide), cordon 130,1-130,3 m (`TR_CORDON`), baies du 2e étage posées sur le cordon
(`TR_R2` 131,1 m, -0,75 m) et du 1er étage -0,5 m (`TR_R1` 127,95 m). Tour octogonale : sur la même photo, la base du
toit tombe à ~0,4 m près (précision du calage), pente gardée.
Note : les élévations « papier » doivent être refaites avec `--elevations` après chaque changement de `chateau.py`
(le rendu `--photos` ne les met pas à jour).
