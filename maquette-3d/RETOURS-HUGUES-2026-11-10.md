# Retours de Hugues du 10 nov. 2026

Recopiés tels quels (fautes d'origine conservées dans les citations). « A picture of the sky » = la photo prise depuis le
ciel (photo aérienne IGN plaquée au sol).

## Arbres

- [ ] L'arbre directement à l'ouest du château est aussi un pin parasol.
- [ ] Pour les pins parasols, leur « feuillage » (leurs épines) doit être beaucoup plus sombre, idem pour leurs troncs.
- [ ] Les arbres au nord de l'allée (celle qui part de l'ouest du château et va vers l'ouest) sont tous des feuillus. Ceux côté nord proche du château sont une allée de marronniers, et entre le château et la chapelle ce sont des pins.
- [ ] « If you have to choose between the trees and the grasss, I think the grass really doesn't add that much » (priorité aux arbres plutôt qu'à l'herbe).
- [ ] « Also in many places the ground is just a picture of the sky but clearly that means in some places there's a tree sitting on a picture of itself from above so at some point we'll need to fix that. » (à corriger à un moment).
- [ ] Mais on peut aussi utiliser cette photo du sol pour avoir une idée de la taille du feuillage qu'il faut : la plupart des arbres manquent de feuilles / d'épines. Ils sont trop fins.
- [ ] Les feuilles des feuillus doivent descendre plus bas quand ils ne sont pas entourés d'autres arbres.
- [ ] Cela aidera aussi à placer de nombreux arbres manquants, notamment dans les bois.

## Sol et pelouses

- [ ] L'emplacement des pelouses autour du château ne va pas, notamment côté nord mais aussi sud-est.

## Murs et enduit

- [ ] Pour les endroits sur la façade où l'enduit est un peu abîmé, les textures choisies ne sont pas les bonnes : ce sont juste des endroits où l'enduit est plus sombre et, selon la lumière, ça donne plus ou moins gris ou jaune, voire des reflets roux ; il ne faut pas mettre de pierre apparente en dessous avec des grosses pierres visibles.

## Lucarnes et fenêtres

- [ ] Les lucarnes côté nord du château sont beaucoup trop grandes, ou alors trop hautes (à préciser avec Hugues : laquelle des deux dimensions ?).
- [ ] Elles n'ont pas de gouttière entre elles et les fenêtres en dessous.
- [ ] Vérifier qu'elles correspondent au plan qui correspond aux photos de face ou au scan via drone.
- [ ] La fenêtre nord du pavillon doit être directement au-dessus de celles des étages en dessous.
- [ ] Les couleurs des contours de fenêtres doivent être beaucoup plus claires.
- [ ] Il y a des fenêtres sur la façade ouest du pavillon aussi.

## Toits, tours et cheminées

- [ ] Les deux tours ouest n'ont pas de pointe de faîtage.
- [ ] Les cheminées du château ne sont pas de base carrée mais rectangulaires, perpendiculaires au château (beaucoup plus fines depuis les vues nord et sud), sauf les deux cheminées symétriques côté ouest.
- [ ] La cheminée la plus à l'ouest est beaucoup plus petite.
- [ ] Je n'aime pas trop le rendu actuel de la texture du toit. Pour l'instant n'ajoutons pas les taches ; nous les ajouterons plus tard, verticales (elles descendent car elles sont faites par la pluie).

## Étangs

- [ ] Les trois étangs sud n'ont pas la bonne forme non plus.

## Autres bâtiments

- [ ] (Priorité faible, mais à faire quand même) le bâtiment « caves » en face de la basse cour, et le jardin.

## Plus tard

- [ ] À un moment, faire un mode été / printemps, un mode automne et un mode hiver.
- [ ] Les taches de toit, verticales (voir Toits).
- [ ] Corriger les arbres posés sur leur propre photo aérienne (voir Arbres).
- [ ] Bâtiment « caves » et jardin (voir Autres bâtiments).

---

# Proposition d'ordre de travail

Critère de Hugues : coûter peu de tokens à l'assistant, quitte à demander du temps à Hugues ou à la carte graphique
(RTX 3050 portable, 4 Go). Tout ce qui suit est une lecture rapide du code, pas un test : rien n'a été exécuté ni
regardé dans le navigateur ou dans Blender.

Repères de coût GPU : « recuisson » = relancer `chateau.py --geometrie`, `dessin_murs.py`, puis la cuisson `.glb` dans
Blender, et `glb_vers_js.py` + `assembler.py` ; « rendu élévations » = `--elevations` + `grille_elevations.py` ;
« données » = `preparer_donnees.py` puis `assembler.py` (calcul sur le processeur, pas de rendu Blender).

| Retour | Quoi changer, et où | Coût tokens IA | Ce que Hugues peut fournir | Carte graphique |
|---|---|---|---|---|
| Herbe moins importante que les arbres | `maquette.js` : constante `HERBES` (ligne 14, 68 000 sur ordinateur, 12 000 sur téléphone) et le champ `herbe` de chaque entrée de `NIVEAUX` (lignes 783-786) ; on peut aussi mettre `herbes.visible = false` (ligne 864). | Faible : une ou deux valeurs. | Dire « herbe à zéro » ou « à moitié », et si le gain de fluidité se voit. | Rien (affichage seulement, plus léger ensuite). |
| Arbres trop fins, manquent de feuilles et d'épines ; feuilles des feuillus plus basses quand l'arbre est isolé | `outils/generer_arbres.mjs` : réglages `leaves` (`count`, `size`, `start`) dans `MAISON` pour parasol, marronnier, châtaignier, et réglages ez-tree pour chêne, frêne, tremble, pin. Pour les couronnes de loin : `QUADS_ARBRE` et `taille` de `ESPECES` dans `maquette.js` (lignes 14 et 399-401), multiplicateurs de rayon `rv` (ligne 456 environ). Le fait que les feuilles descendent plus bas quand l'arbre est isolé n'existe pas aujourd'hui : il faudrait mesurer l'isolement de chaque arbre dans `preparer_donnees.py` (non vérifié, je ne l'ai pas vu). | Faible pour grossir globalement (constantes) ; moyen pour « plus bas si isolé » (nouveau calcul + nouveau champ dans `donnees.js`). | Une photo d'un arbre isolé de face, et dire lequel est le mieux (ou le pire) ; un coefficient « +30 % de feuilles » à essayer. | Un peu plus de triangles : peut ralentir l'affichage ; rien à recuire. |
| Pins parasols plus sombres (épines et troncs) | `outils/generer_arbres.mjs`, `MAISON.parasol` : `o.bark.tint` et `o.leaves.tint` sont à `0xffffff` ; la couleur des épines vient aussi de l'image dessinée par `outils/feuilles_maison.py` ; couleur des couronnes lointaines : `h/s/l` de la 3e entrée de `ESPECES` (`maquette.js` ligne 401). | Faible : changer 2 à 3 valeurs de teinte. | Une photo d'un pin parasol avec la teinte exacte (ou « vert presque noir »). | Rien. |
| L'arbre à l'ouest du château est un pin parasol | La sorte d'un arbre (0 feuillu, 1 conifère, 2 parasol) est calculée automatiquement d'après le LiDAR (`preparer_donnees.py` ligne 153) ; **il n'existe pas de liste de corrections à la main**. Il faut en ajouter une (position -> sorte). | Moyen la première fois (créer le mécanisme de liste dans `preparer_donnees.py`), puis faible par arbre. | Une liste d'arbres par repères sur la photo aérienne (ou des coordonnées), avec la sorte : « pin parasol », « marronnier », « feuillu », « pin ». | Rien (relancer `preparer_donnees.py` et `assembler.py`). |
| Arbres au nord de l'allée : feuillus ; allée de marronniers au nord près du château ; pins entre château et chapelle | Même liste de corrections que ci-dessus. Les marronniers existent déjà comme modèle (`Marronnier`, sorte 0 dans `generer_arbres.mjs`) mais `choisirModele` (`maquette.js` ligne 449) choisit au hasard parmi les feuillus : il faudrait un champ « espèce » par arbre (non vérifié : je n'ai pas lu la suite de cette fonction). | Moyen : zones à définir + champ espèce dans les données et le choix du modèle. | Un polygone ou une ligne tracés sur la photo aérienne pour chaque zone (allée de marronniers, bande de pins), ou la liste des arbres de l'allée. | Rien. |
| Photo du sol : « arbre posé sur sa propre photo aérienne » | `outils/preparer_donnees.py` (lignes 175-190) ne repeint que les classes 1 (pelouse) et 2 (allée) du plan `plan-masse/sols.png` ; la classe 3 (arbres, `sols_v1.py` ligne 33) est laissée à la photo brute. Repeindre la classe 3 en teinte sombre unie (sol de sous-bois) est une extension de quelques lignes. | Faible à moyen : une couleur et un masque, mais effet à vérifier à l'écran. | Dire si « sous-bois sombre uni » convient ; éventuellement une photo de sous-bois. | Rien (CPU). Une fois réglé, la photo sert de guide pour la taille des couronnes, comme Hugues le suggère : cela se fait sans code, à l'œil. |
| Pelouses mal placées (nord, sud-est) | `plan-masse/outils/sols_v1.py` (croisement IR, photo 2006-2010, photo actuelle, LiDAR ; écrit `plan-masse/sols.png`, classes dans `CLASSES`/`COULEURS`) puis `preparer_donnees.py`. Je n'ai pas lu le détail de la méthode de `sols_v1.py`. | Moyen à fort si on tâtonne sur l'algorithme ; faible si Hugues donne les formes. | **Le plus rentable** : un tracé des pelouses (nord et sud-est) dessiné sur la photo aérienne, ou un `sols.png` retouché à la main avec les couleurs de `COULEURS` (non vérifié : je n'ai pas pu ouvrir l'image, Pillow n'est pas installé dans l'interpréteur que j'ai utilisé). | Rien. |
| Enduit abîmé : pas de grosses pierres visibles, juste de l'enduit plus sombre, gris/jaune/roux | `outils/dessin_murs.py` : table `MURS` (part de pierre `pierre=` par face, couleur d'enduit), liste `PIERRES` (ligne 164) et `pierre_au_hasard` (ligne 168) qui dessinent les pierres. Le plus simple : mettre `pierre=0` partout, ou faire dessiner une plaque d'enduit sombre unie à la place des pierres. | Faible à moyen : constantes d'abord ; une plaque « enduit plus sombre » demande de lire `dessin_murs.py` lignes 190-280. | Une photo de face d'un mur abîmé (nord, c'est déjà relevé sur photo ; sud, ouest et est sont « à l'œil ») et la couleur voulue. | Chaîne d'ordre dans `LISEZMOI.md` : `--geometrie`, `dessin_murs.py`, `--elevations` ; recuisson et rendu des élévations (le gros du temps de la carte). |
| Contours de fenêtres beaucoup plus clairs | `blender/chateau.py` : la fonction `fenetre` (ligne 354) utilise la matière `pierre` (et `UNIES['pierre']` dans le mode volumes, ligne 270). Il n'y a pas de matière dédiée. Deux solutions : éclaircir `pierre` (mais cela éclaircit aussi tout ce qui l'utilise), ou créer une matière `pierre_claire` et l'utiliser dans `fenetre` et `porte`. | Faible (matière unique éclaircie) à moyen (nouvelle matière, plusieurs fonctions). | Une couleur de référence ou une photo du contour d'une fenêtre. | Recuisson + rendu des élévations. |
| Lucarnes nord trop grandes ou trop hautes ; pas de gouttière entre elles et les fenêtres ; accord avec plan, photos de face, drone | `chateau.py` : fonction `lucarne` (ligne 452, paramètres `l`, `h`, `large`, `haut`, `base`) et appels de la boucle `for t in TRAVEES` (lignes 664-668 environ : `GOUT_N - 0.25`, 1,26 × 1,92 m) et celle du pavillon (ligne 687). Les cotes actuelles viennent d'un « gros plan » ; je n'ai pas pu vérifier laquelle (taille ou altitude de `base`) est fausse. Les gouttières en zinc existent (`zinc.cone` des descentes, ligne 1097) mais pas de chéneau entre lucarne et fenêtre. | Moyen à fort : il faut comparer plusieurs sources (plan, photo de face, drone) et plusieurs paramètres. | Une **mesure** : hauteur du sommet de la lucarne au-dessus de la corniche, et largeur, relevées sur la photo de face redressée (échelle 44,2 px/m, `PHOTO_NORD`) ; ou une photo de face rapprochée d'une seule lucarne. | Recuisson + rendu des élévations. |
| Fenêtre nord du pavillon pile au-dessus de celles des étages | `chateau.py` lignes 679-687 : colonne de 4 baies du pavillon à `cx, cz = mil(PV[1], PV[0], 0.384)`, et lucarne placée à `cx - pnx*1.15`. La lucarne est décalée de 1,15 m vers l'intérieur : à vérifier si c'est elle qui n'est pas dans l'axe (non vérifié visuellement). | Faible : une constante (position `0.384` ou décalage `1.15`). | Dire quelle fenêtre est décalée (celle de la lucarne ou celle du R+2) et de combien environ. | Recuisson + rendu élévations. |
| Fenêtres sur la façade ouest du pavillon | `chateau.py` : aucune boucle `fenetre('pavillon', ...)` pour la face ouest (seule la face nord est faite, ligne 686). Une boucle sur le modèle de la colonne nord, avec l'axe de la face ouest `PV[0]-PV[3]`. | Moyen : écrire la boucle, choisir nombre et niveaux (communs `niv(...)`). | Une photo de face de cette façade ouest (ou compte et positions des fenêtres). | Recuisson + rendu élévations. |
| Pointe de faîtage des deux tours ouest | `chateau.py` lignes 982-983 et 1019-1020 : un épi `zinc.cone` de 1,4 m, de rayon 0,07 m à la base, est déjà prévu sur `TOUR` et `TOUR_SO`. Il est donc soit trop fin pour se voir, soit absent à l'affichage : **non vérifié**. Corriger = grossir le rayon (0,07) ou allonger l'épi, ou ajouter une boule/fleuron. | Faible : constantes. | Une photo de la pointe d'une tour (forme exacte : épi simple, boule, girouette ?). | Recuisson. |
| Cheminées : rectangulaires, perpendiculaires au château, plus fines vu du nord et du sud, sauf les deux symétriques ouest ; la plus à l'ouest beaucoup plus petite | `chateau.py` : fonction `cheminee(x, z, l, p_, sommet, ux, uz)` (ligne 633, `l` largeur et `p_` profondeur) et sa liste d'appels ligne 1093 (six cheminées : `l` 0,75 à 1,18, `p_` 1,0 à 2,5), plus la cheminée de la ligne 776. L'axe par défaut `ux=0.99, uz=-0.14` est le long du château : pour des souches perpendiculaires, il faut permuter `l` et `p_` (ou tourner l'axe). Je ne sais pas **lesquelles** sont « les deux symétriques côté ouest » (probablement celles à `x = -13.6` et la ligne 776, non vérifié). | Faible à moyen : changer des paires de nombres dans une liste de six entrées ; la liste d'exceptions dépend de la réponse de Hugues. | Dire lesquelles sont les deux cheminées ouest symétriques ; donner la largeur approximative d'une souche vue du nord (par exemple 0,6 m). | Recuisson + rendu élévations. |
| Texture du toit : ne plus ajouter de taches | `chateau.py`, `m_appareil` (ligne 237-239) : le bloc « Taches et coulures » multiplie la couleur par une rampe de bruit entre 0,5 et 1,15. Mettre les deux valeurs de la rampe à 1,0 (ou supprimer ce multiplicateur) les enlève. Ce code sert aussi à la **brique**. | Faible : une ligne ou deux. | Dire si les briques gardent leurs taches. Plus tard : choisir l'aspect des coulures verticales (pluie). | Recuisson. |
| Trois étangs sud : mauvaise forme | Contours des étangs : couche `eau` de `plan-masse/site.geojson` (noms confirmés : « Étang droit », « Étang du milieu », « Étang gauche », issus de BD TOPO) lue par `preparer_donnees.py` (variable `eaux`) et dessinée dans `maquette.js` (tableau `ETANGS`, ligne 285). À noter : le cadastre cite aussi « 2 nouveaux étangs » (parcelle 0210, `generer_site_v1.py`) : il est possible que les étangs récents ne soient pas dans BD TOPO (non vérifié). | Moyen à fort si on cherche les formes à partir des photos ; faible si Hugues trace. | Un tracé de chaque étang sur la photo aérienne actuelle (fichier `ortho-ign-actuelle-25cm.jpg`), ou une capture annotée. | Rien. |
| Bâtiment « caves » (face à la basse cour) et jardin | Les bâtiments voisins viennent de BD TOPO dans `site.geojson`, un fichier Blender par bâtiment (`basse_cour.py`, `chapelle.py`, `ecuries.py`). « Caves » n'a pas de script ni de modèle : à créer. Je n'ai pas cherché s'il est déjà dans `site.geojson` sous un autre nom (non vérifié). | Fort : nouveau bâtiment complet. | Photos des quatre faces, dimensions principales, matériau ; pour le jardin, un plan ou un tracé sur la photo aérienne. | Cuisson Blender d'un nouveau `.glb`. |
| Modes été / automne / hiver (plus tard) | Pas de mécanisme aujourd'hui : teintes par sorte dans `ESPECES` (`maquette.js`) et feuilles/écorce dans `arbres.js`. Un mode = une table de teintes + densité de feuilles + herbe. | Fort si fait entier ; faible si on se contente d'une teinte par saison. | Photos de référence par saison. | Rien, ou très peu. |

## Prochaines étapes proposées (de la moins chère à la plus chère)

Chaque étape commence par un changement d'une ligne ou d'une constante, ou par une information que Hugues me donne
avant que je lise du code.

1. **Herbe réduite** (`HERBES` et `NIVEAUX[].herbe` dans `maquette.js`). Une valeur à changer, aucun rendu. J'attends : Hugues me dit « moitié » ou « zéro ».
2. **Pins parasols plus sombres** (`tint` et `h/s/l`, ou la teinte de l'image de `feuilles_maison.py`). Deux ou trois valeurs, puis relancer `generer_arbres.mjs`, `arbres_vers_js.py`, `assembler.py` (CPU, pas de Blender). J'attends : une photo ou une couleur ciblée pour les épines et le tronc.
3. **Toit sans taches** (rampe de `m_appareil` à 1,0) et **pointe des tours ouest** (rayon et longueur de l'épi). Quelques constantes, une seule recuisson Blender pour les deux. J'attends : dire si les briques gardent leurs taches, et une photo de la pointe voulue.
4. **Cheminées** (paires `l` / `p_` dans la liste de `cheminee`, et la plus à l'ouest plus petite). Une liste de six lignes, recuisson au passage de l'étape 3. J'attends : lesquelles sont « les deux symétriques ouest », et une largeur vue du nord.
5. **Contour des fenêtres plus clair** (matière `pierre`, ou `pierre_claire` pour `fenetre` et `porte`) et **fenêtre nord du pavillon alignée** (une constante). Même recuisson que 3 et 4. J'attends : une couleur de référence, et quelle fenêtre du pavillon est décalée.
6. **Enduit abîmé sans grosses pierres** (`pierre=0` dans `MURS` de `dessin_murs.py`, puis régénérer le dessin et recuire). Ce sera la plus longue pour la carte graphique, donc à grouper avec 3, 4 et 5 en une seule recuisson. J'attends : la couleur de l'enduit sombre voulue, et une photo d'un mur sud ou ouest si possible.
7. **Corrections d'arbres à la main** : une liste position -> espèce (pin parasol à l'ouest du château, allée de marronniers au nord, pins entre château et chapelle, feuillus au nord de l'allée). Un petit mécanisme à créer une fois (moyen), puis la liste coûte presque rien. J'attends : une liste ou des tracés sur la photo aérienne.
8. **Pelouses et étangs à partir de tracés de Hugues** (retouche de `sols.png` ou polygones dans `site.geojson`). Je n'écris que la lecture de ses tracés, et ne tâtonne pas sur l'algorithme de `sols_v1.py`. J'attends : les tracés des pelouses (nord et sud-est) et des trois étangs sur la photo aérienne.

Laissés pour plus tard à cause du coût : lucarnes nord (il faut une mesure de Hugues d'abord), fenêtres ouest du pavillon
(photo de face d'abord), bâtiment caves et jardin, arbres plus feuillus selon l'isolement, modes de saisons.

## Ce que je n'ai pas pu vérifier

- Aucun rendu : je n'ai ouvert ni la page, ni Blender, ni les images.
- Si l'épi des tours ouest est bien dessiné mais trop fin, ou absent.
- Laquelle des deux dimensions (taille ou hauteur) des lucarnes nord est fausse.
- Quelles cheminées sont « les deux symétriques ouest ».
- Le contenu de `sols.png` (image à palette) : Pillow n'est pas installé dans l'interpréteur utilisé.
- Les détails de `sols_v1.py`, `traces_photo_v1.py` et la fin de `choisirModele` (choix d'espèce par arbre).
- Si « caves » et le jardin existent déjà dans `site.geojson` sous un autre nom.

---

# Réponses de Hugues et suite (10 nov. 2026, soir)

Photo ajoutée : `sources/photos/chateau/2026-hugues-nord-lointain-allee-printemps.webp` (façade nord vue de loin, dans l'axe de l'allée).

Réponses aux questions courtes :
1. Faîtage du corps à 136,35 m (LiDAR) : oui. **Fait.**
2. Herbe en brins : à zéro. **Fait.**
3. Lucarnes nord : trop hautes, « mais peut-être juste que toute la cour nord est un peu trop haute ». **Fait pour les lucarnes** (allège baissée de 0,5 m, corniche coupée) ; la hauteur de la cour reste à vérifier.
4. Cheminées : les deux souches ouest ne sont pas symétriques ; elles se font face nord-sud, la nord est carrée, la sud rectangulaire orientée nord-sud. La « cheminée » entre les tours ouest est une pierre décorative. Le toit n'est pas biseauté vers les deux tours : le haut de la façade est un triangle surmonté de cette pierre (Hugues a écrit « côté nord » ; compris comme la façade ouest, entre les tours : **à confirmer**). **Fait** : pignon ouest et pierre, souches du faîtage rectangulaires. **Reste** : placer les deux souches ouest.
5. Lucarne nord du pavillon : à la verticale des fenêtres, pas renfoncée dans le toit. **Fait.**
6. Briques : gardent leurs taches.
7. Teintes : réglées sur les photos pour l'instant. **Fait** : contours de fenêtres éclaircis, épines et troncs des pins parasols assombris, enduit abîmé en zones sombres sans pierres apparentes, toit sans taches, épis des tours ouest retirés.

Nouveau retour, sur la photo de loin : « On voit bien que le pavillon a un angle différent et son toit descend plus bas, ainsi que le toit principal. À corriger donc, mais commençons par les éléments identifiés. »
- [ ] Pavillon : angle du toit différent, et son toit descend plus bas.
- [ ] Toit principal : descend plus bas aussi (égout plus bas que dans le plan).

## Suite (10 nov. 2026, après la photo nord-ouest dans la brume)

Photo ajoutée : `sources/photos/chateau/2026-hugues-nord-ouest-allee-brume-hiver.webp`.
- Pignon ouest : « il doit être bien centré sur les tours ». **Fait** (pointe au milieu du mur entre les tours).
- Les deux souches ouest : c'est l'inverse de ce qui était noté. **La souche nord est rectangulaire (orientée nord-sud), la souche sud est carrée.** Reste à les placer.
- Repère de hauteur : le rez-de-chaussée. On entre par la porte au centre de la façade nord ; côté sud, les fenêtres à balcon sont au même niveau : celle du pavillon et celle entre la tour octogonale et la tour d'escalier, identiques. **Fait** : les deux baies descendent au plancher (122,95 m), 3,75 m de haut, garde-corps de pierre dans le bas de la baie.
- Hugues soupçonne que toute la façade nord est trop haute et que les fenêtres des deux côtés devraient être à la même hauteur ; peut-être que les hortensias ont faussé le LiDAR. **Mesuré** : la cour nord est plate à 122,3 m au LiDAR (points classés « sol », de 2 à 14 m du mur) et 122,35 m au pied du mur sous les hortensias : ils ne faussent pas le sol. Pied de la façade sud : 120,1 à 120,4 m.
- [ ] Hugues va tracer la cour nord, les pelouses, les trois étangs et les zones d'arbres sur `prive/a-tracer-*.jpg`.
