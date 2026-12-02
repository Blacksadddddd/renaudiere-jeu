# Versions de la maquette 3D — La Renaudière

Convention (**SemVer** : `MAJEUR.MINEUR.CORRECTIF`, ex. `2.0.0`) :
- **MAJEUR (`X.0.0`)** : changement de cap du projet (ex. `1.0.0` volumétrie du domaine, `2.0.0` architecture détaillée du château, `3.0.0` intérieurs pièce par pièce).
- **MINEUR (`2.X.0`)** : nouveau lot fonctionnel ou architectural validé (ex. nouvelle série de détails sculptés, nouvelle interface web / visite guidée, nouvel ensemble du parc).
- **CORRECTIF (`2.0.X`)** : chaque petite modification, ajustement, retouche ou correction sur la maquette.

Le numéro actif est lu dans `maquette-3d/VERSION` par `maquette-3d/outils/assembler.py` et affiché dans `maquette-3d/index.html`.

---

## Historique

### v2.17.2 — 2026-11-22 (maquette & kart : arbre déplacé hors de l'allée nord, chevreuils, caméra arrière et panneaux 20 km/h)
- **Arbre sur l'allée nord du château** (`preparer_donnees.py`, `donnees.js`, `index.html`) : le sommet LiDAR (`−19,99 ; −18,77`, h = 19,8 m) dont le tronc tombait dans le gravier de l'allée au nord du château est reculé hors de l'allée (`−20,3 ; −21,0`), sur la pelouse au nord du bord.
- **Kart** (`animaux.js`, `bruitages.js`, `son.js`, `jeu.js`, `index.html`, `decor.js`) : ajout de 3 chevreuils près des vaches (brocard, chevrette et faon + aboiement), caméra arrière (`X` sur PC, bouton `👀` sur téléphone, et 4e mode `Vue : arrière`), et deux panneaux décoratifs de limitation à 20 km/h dans les deux sens de l'allée entre la Maison de la Grille et la Chapelle.

### v2.17.1 — 2026-11-21 (kart : visuels SVG 2.5D soignés pour les commandes mobiles)
- **Commandes mobiles** (`index.html`) : remplacement des ronds gris et textes bruts par 4 visuels SVG 2.5D en relief (système tactile `tactile.js` inchangé) : boutons ronds de direction à cerclage chrome brossé + flèches dorées, pédale d'accélérateur trapézoïdale vert émeraude à double chevron et stries, pédale de frein rouge rubis à chevron + barre d'arrêt, avec halo lumineux au toucher (`.appuye`).

### v2.17.0 — 2026-11-21 (kart : commandes à boutons sur téléphone, aide des touches sur PC)
- **Téléphone, commandes à boutons** (`tactile.js`, `index.html`), formule choisie par Hugues : ◀ ▶ sous le pouce gauche ; « accélérer » et « frein » sous le pouce droit. Le frein freine ; à l'arrêt, il fait reculer ; maintenu dans un virage au-dessus de 15 km/h, il fait déraper. On peut glisser le pouce d'un bouton à l'autre (◀ ↔ ▶, frein ↔ accélérer) sans le lever. Le joystick reste disponible dans Paramètres (« 🕹 Commandes »), et le choix est gardé sur l'appareil. Klaxon, banane et discussion sont déplacés au-dessus des pédales. Vérifié en paysage et en portrait : on accélère jusqu'à 45 km/h, on glisse de ◀ à ▶, on dérape en virage, on freine puis on recule, et chaque bouton reçoit bien les touchers.
- **PC, aide des touches** (`index.html`, `jeu.js`) : le long paragraphe est remplacé par un pavé de touches en transparence (flèches avec ZQSD, Espace, E), avec ce que fait chaque touche ; la touche appuyée s'allume en jaune. Les autres raccourcis sont en deux colonnes à côté. Le tout est en bas à droite, parce que le compteur et la carte sont en bas à gauche. H cache toujours l'aide.

### v2.16.3 — 2026-11-21 (kart : petit rebond contre arbres et buissons ; menu Paramètres sur téléphone)
- **Arbres, buissons, animaux** (`kart.js`) : le kart ne reste plus collé contre un tronc pris de face. Il ressort à au moins 1,2 m/s (environ 4 km/h) avec un léger glissement de côté qui fait contourner l'obstacle. Testé sur 4 obstacles près du départ, accélérateur enfoncé sans tourner : le kart se dégage en 1 à 1,5 s. Murs et bâtiments inchangés.
- **Panneau Paramètres sur téléphone** (`index.html`) : la zone invisible du joystick passait par-dessus le panneau ouvert et prenait les touchers (choix du véhicule, son, musique, abeille, tondeuse). Le cadre du panneau passe maintenant au premier plan quand il est ouvert. Vérifié en paysage et en portrait : tous les boutons répondent.

### v2.16.2 — 2026-11-21 (kart : on réapparaît toujours sur la pelouse au nord du château)
- **Point d'apparition** (`reseau.js`) : la place de départ venait du numéro de joueur, qui ne fait que monter tant que le serveur tourne (98 le 20 nov.) ; chaque rangée de 4 reculait de 3 m sans fin, jusqu'au bord de la carte, et une reconnexion reculait encore depuis la place déjà reculée. Maintenant 8 places (2 rangées de 4) qui tournent, toujours comptées depuis la pelouse au nord du château (0, −45) : vérifié pour les joueurs 98, 99, 5 et une reconnexion.

### v2.16.1 — 2026-11-20 (routes recalées : les retouches de Hugues sont gardées)
- **Retouches des routes calculées** (`plan-masse/outils/routes_v1.py`, nouveau `plan-masse/routes-retouches.json`) : une zone « route (recalée) » que Hugues redessine dans l'éditeur est reconnue (sa forme n'est plus celle produite au passage précédent), gardée, et la route recalée prend ses bords à chaque calcul : milieu et largeur mesurés perpendiculairement à l'axe, lissés sur 5 points. Avant, la retouche était ignorée par le jeu puis effacée au calcul suivant. Deux retouches reprises : le bout du **chemin de la Miotière** évasé en entonnoir au carrefour (3 → 14,5 m) et le bout de la route **« La Renaudière »** vers l'allée des vaches (forme suivie à 5 cm près en médiane). Les 15 autres routes sont inchangées (vérifié point par point) ; un second calcul ne détecte aucune fausse retouche.
- **Jeu** (`monde.js`, `preparer_donnees.py`) : là où Hugues a vraiment redessiné les bords (plus de 30 cm d'écart avec le calcul ; `exactes` dans `D.routes`), la largeur est prise telle quelle au lieu d'être réduite et plafonnée à 4,2 m. L'évasement est bien reconnu comme asphalte par la conduite.

### v2.16.0 — 2026-11-20 (zones de Hugues reprises + murets de la place Saint-Pierre symétriques et de niveau)
- **Zones de Hugues jamais importées** (`plan-masse/zones.json`, `zones.js`) : ses exports `zones (30).json` (13 h 57) et `zones (31).json` (18 h 03) étaient restés dans Téléchargements, et `zones.json` avait été retravaillé entre-temps (jardin 2017, arbres LiDAR). Seules ses vraies modifications sont reprises, mesurées par rapport à son export précédent : formes de l'allée des vaches, du chemin nord-ouest, de l'allée d'arrivée, de la cour d'honneur, du massif et de sa haie, des chemins vers la douve et à l'est du château, de la place Saint-Pierre et de deux routes ; z044 en haie (« Faire apparaître sur la carte ») ; rayon de z194 à 6,17 m ; 47 arbres ajoutés (renumérotés z497 à z543, z450 à z496 étant déjà pris). Ses fichiers avaient perdu 121 hauteurs et 116 rayons LiDAR (son éditeur lisait un `zones.js` resté à la version de la veille, 17 h 35) : les mesures LiDAR sont gardées. `zones.js` est de nouveau à jour.
- **Murets de la place Saint-Pierre** (z171, z172) : forme symétrique (axe ajusté sur les deux tracés, chaque muret = moyenne de lui-même et du reflet de l'autre ; ils s'écartaient de 0,85 m en moyenne) et sommet de niveau à 125,96 m NGF (sol LiDAR 125,16 m + 0,80 m) au lieu de suivre le sol, qui varie de 124,69 à 125,49 m dessous. Nouvelle propriété de zone `altitude_sommet` (m NGF), suivie par `zones_vers_site.py`, `preparer_donnees.py` (`sommet` des lignes), `maquette.js` et le jeu (`monde.js`). Collisions inchangées (hauteur nominale 0,80 m).
- Chaîne relancée : `zones_vers_site.py`, `geojson_vers_js.py`, `sols_v1.py`, `preparer_donnees.py`.

### v2.15.1 — 2026-11-20 (château : supports de la cloche du pavillon Est en barres droites)
- **Jambes de force de la cloche** (`fenetres.py` `cloche_pavillon`, nouvelle fonction `barre`) : chaque support était fait de 6 petits bâtons verticaux posés en escalier le long de la diagonale, ce qui dessinait un trait cassé (remarque de Hugues). C'est maintenant une seule barre carrée de 2,4 cm, droite, de la patte scellée au mur (1,05 m sous l'auvent) jusque sous l'auvent (0,49 m du mur). Pièces en fer : 4 280 → 4 160 triangles. `chateau.glb` recuit sous Cycles, `chateau-glb.js` et `index.html` régénérés.

### v2.15.0 — 2026-11-20 (kart : performances — téléchargement, carte graphique, latence, à qualité égale)
- **Téléchargement** (`serveur.js`) : code et modèles 3D envoyés compressés en Brotli (niveau 5 tout de suite, niveau 11 préparé en tâche de fond) et gardés par le navigateur grâce à l'ETag (avant : bruts et « no-store »). Modèles + données : 18,6 Mo → 5,07 Mo à la première visite ; revisite : ~11 Ko transférés, jeu prêt en 0,6 s en local. Contenu identique après décompression (vérifié octet par octet sur `chateau.glb`).
- **Rendu** (`monde.js`, `circuit.js`) : les morceaux des modèles Blender de même matière sont fusionnés par case de 30 m (écuries : 1 102 objets, Basse Cour : 435) ; les 50 portes du circuit passent de 250 objets à 4 commandes de dessin (piquets fusionnés, banderoles et fanions instanciés, porte jaune à part). Appels de dessin au départ : ~2 640 → ~850 par image, triangles inchangés, images identiques à moins de 0,7 % près (animaux et eau en mouvement). `?sansfusion` dans l'adresse rend l'ancien dessin des bâtiments pour comparer.
- **Latence** (`reseau.js`, `serveur.js`, `cadeaux.js`) : envois à pas fixe de 50 ms (avant ~17/s irréguliers), heure d'envoi jointe à chaque état et relayée par le serveur, retard d'affichage des autres ajusté à la connexion (minimum 55 ms au lieu de 100 ms fixes), trajectoire prolongée jusqu'à 150 ms si un état tarde, état non renvoyé quand le kart est arrêté (2 fois/s seulement). Simulation à mêmes conditions : retard vu 105 → 72 ms en local, 130 → 90 ms pour un téléphone à 30 images/s, 160 → 117 ms via tunnel (± 40 ms), avec 0 à-coup au lieu de 61. Compatible avec une page restée sur l'ancienne version.

### v2.14.10 — 2026-11-20 (château : appuis du retour ouest du pavillon alignés sur la façade nord)
- **Retour Ouest du pavillon Est** (`chateau.py`) : appuis recalés à la **même hauteur** que ceux de la façade nord (mesuré sur `chateau-pavillon-est.jpg`), avec des baies moins hautes au RDC (`2,45 m` depuis `123,48 m`, grille en fer forgé sur toute la hauteur) et au R+1 (`1,90 m` depuis `127,49 m`), et `1,40 m` au R+2 depuis `131,15 m` sous la corniche. `chateau.glb` recuit sous Cycles, `chateau-glb.js` et `index.html` régénérés.

### v2.14.9 — 2026-11-20 (kart : l'herbe tondue repousse en 5 minutes)
- **Repousse du gazon** (`tonte.js`, `jeu.js`) : chaque bande tondue reste bien claire 4 minutes, puis s'efface doucement pendant la 5e minute ; au bout de 5 minutes l'herbe a repoussé. Chaque bande garde son heure de tonte (attribut `aNaissance`) et le shader la rend transparente avec l'âge ; toutes les 2 s, les bandes tout à fait repoussées sont réduites à rien. L'herbe repousse aussi quand on n'est plus en tondeuse.

### v2.14.8 — 2026-11-20 (kart : le « Tracteur Ford » est en fait un vieux Deutz)
- **Tracteur Deutz** (`vehicules.js`, `bruitages.js`, `jeu.js`) : le vieux tracteur bleu-vert s'appelle maintenant « Tracteur Deutz », avec le **vieux logo Deutz** peint sur le capot (le « M » de Magirus dont le milieu monte en flèche, repris par KHD vers 1964, puis « DEUTZ » en capitales ; dessin simplifié). Couleurs, taille, conduite et klaxon inchangés. L'identifiant interne `tracteur-ford` est gardé exprès : les choix de véhicule enregistrés et les meilleurs temps déjà faits avec ce tracteur restent valables et s'affichent sous le nouveau nom.

### v2.14.7 — 2026-11-20 (château : correction normale retour ouest du pavillon + cloche sous auvent côté est)
- **Retour Ouest du pavillon remis à l'endroit** (`chateau.py`) : `rep(P3, P0)` testait la normale par rapport au `CENTRE` global du château (à l'ouest du pavillon), ce qui retournait les 3 baies ouest vers l'intérieur ; `centre=PV_CENTRE` rétablit la normale vers l'ouest (chambranles, larmiers à blocs latéraux, menuiseries et grille basse RDC désormais orientés côté cour nord).
- **Cloche côté Est** (`fenetres.py` `cloche_pavillon`, `chateau.py`) : ajout de la cloche sous petit auvent d'ardoise à 3 pans (`0,68 × 0,60 × 0,85 m`), cloche en révolution, battant/tringle et 2 consoles en fer à `t = 0,65` entre R+1 et RDC (`127,00 m`), d'après les photos d'hiver. `chateau.glb` recuit sous Cycles, `chateau-glb.js` et `index.html` régénérés.

### v2.14.6 — 2026-11-20 (kart : la tondeuse devient un vrai bouton, comme l'abeille)
- **Bouton « 🌱 Tondeuse (J) »** (`index.html`, `jeu.js`) à côté de « Abeille (V) », touche **J**, et bouton vert **« 🌱 Arrêter de tondre »** en haut de l'écran pendant la tonte (utile sur téléphone). Le déclenchement caché par 3 coups de klaxon (v2.14.4) est retiré. Pas de tonte pendant une partie (« Pas pendant une partie ») ; si une course ou un mini-jeu commence, on quitte la tondeuse et on reprend son véhicule. Ligne ajoutée dans l'aide.

### v2.14.5 — 2026-11-20 (château : faces latérales du pavillon Est en 3D d'après planches 2D Nano Banana)
- **Planches 2D Beaux-Arts** (`prive/rendu/test-fenetre/plans-2d/dessins-ia/pavillon_est-face.jpg`, `pavillon_ouest-face.jpg`, `pavillon_baie_detail-face_profil.jpg`) : élévation face Est, élévation retour Ouest et détail face + coupe verticale d'une demi-croisée, validés par Hugues.
- **Face Est du pavillon** (`chateau.py`, `fenetres.py`) : 2 colonnes de baies simples repositionnées à `23 %` et `80 %` depuis le sud (`0,65 × 1,60 m` au R+2, demi-croisées `0,72 × 2,20 m` au R+1 et `0,72 × 2,50 m` au RDC avec traverse de pierre, larmier mouluré à retours verticaux et blocs latéraux saillants), soupirail barreaudé `0,72 × 0,90 m` au sous-sol sud, et **petite porte en bois plein** `0,90 × 1,95 m` (`porte_bois`, matériau `bois`) au sous-sol nord.
- **Retour Ouest du pavillon (cour nord)** (`chateau.py`, `fenetres.py`) : 3 baies étroites `0,55 m` placées à `1,90 m` de l'angle nord-ouest (R+2 `1,80 m`, R+1 `2,10 m` décalé à `129,00 m`, RDC `2,65 m` décalé à `125,35 m` avec traverse à blocs latéraux et grille basse en fer forgé `1,10 m`). `chateau.glb` recuit sous Cycles, `chateau-glb.js` et `index.html` régénérés.

### v2.14.4 — 2026-11-20 (kart : mode caché « tondeuse », easter egg façon abeille)
- **Mode tondeuse** (`tonte.js`, `jeu.js`) : klaxonner 3 fois en moins de 2,5 s, à l'arrêt sur le gazon, fait passer en tondeuse John Deere (on garde la sienne si l'on roule déjà en tondeuse) ; même geste pour en sortir et retrouver son véhicule. Vue haute et plongeante pendant la tonte. Là où passe le plateau de coupe (1,05 m), le gazon devient vert plus clair (voile `#a8dc5c` à 30 %, un seul `InstancedMesh` de 20 000 bandes au plus) ; l'herbe haute des bois et le gravier ne se tondent pas. Les bandes restent jusqu'au rechargement de la page et ne sont visibles que chez soi ; les autres joueurs voient notre véhicule habituel.

### v2.14.3 — 2026-11-20 (kart : animation du champignon corrigée + vrai turbo dès le 1er champignon)
- **Turbo du champignon réparé** (`kart.js`) : `turboT` n'était pas initialisé, donc `Math.max(undefined, 1,5)` donnait `NaN` et le 1er champignon (avant tout choc) ne donnait que la poussée initiale, sans le ×1,5 de vitesse de pointe. Mesuré sur une ligne droite : 35 km/h sans turbo, 56 km/h avec l'ancien bug, 78 km/h maintenant.
- **Animation du champignon** (`cadeaux.js`, `jeu.js`) : le champignon est placé **après** la physique et le dessin du kart (il traînait d'une image derrière le kart lancé), à la hauteur réelle du véhicule (+0,45 m au lieu de +2 m fixes), apparaît en « pop » avec un petit rebond, rétrécit pendant les 0,25 dernières secondes, et suit le vrai minuteur du turbo (il disparaît si une banane ou une explosion coupe le turbo).

### v2.14.2 — 2026-11-20 (kart : synchronisation carte avec le jardin été 2017 v2.14.0)
- **Carte du kart synchronisée** (`monde.js`, `decor.js`) : bordures du jardin teintées selon la plante (`buis`, `lavande`, `oreilles de lapin`), arbres d'ombrage taillés en **ombrelle** (couronne plate pour passer dessous), rangs de cultures du potager (`courgettes`, `persil`, `potirons`, `rhubarbe`, `groseilliers`, `framboisiers`, en `InstancedMesh` léger et traversable), **portillon** en bois au nord de la haie de la piscine, et hauteurs variées des rosiers sur les pergolas.

### v2.14.1 — 2026-11-20 (kart : meilleurs temps toujours visibles + menu « Mini-jeux » sous les temps)
- **Panneau `#course`** (`index.html`, `jeu.js`) : les **meilleurs tours** (et le podium) restent toujours affichés à l'écran ; seuls les 5 boutons de lancement sont rangés par défaut dans le bouton déroulant `🎮 Mini-jeux ▾` juste en dessous.

### v2.14.0 — 2026-11-20 (jardin et potager clos dans leur état de l'été 2017)
- **Plan validé par Hugues reporté dans `zones.json`** (`plan-masse/outils/appliquer_jardin_2017.py`, relançable) :
  - allée des Écuries (`z246`) jusqu'au pied du bâtiment, allée nord continue en gravier jusqu'à la Maison du jardinier, au mur et aux annexes, pelouse qui comble les vides de la partie est ;
  - haie de buis de la piscine (`z113`) en U, refermée au nord avec un **portillon** de bois à deux vantaux ;
  - bordures `z248`–`z256`, `z417`, `z418` remplacées par des bordures **buis** (allées des arceaux, croix sur l'allée centrale, allée nord), **lavande** (côté est de l'allée des Écuries, double bordure du carré sud) et **oreilles de lapin** (allée centrale) ;
  - **potager** en rangs : courgettes et persil, potirons, rhubarbe, groseilliers, framboisiers (du nord au sud) ;
  - **pommiers** le long de la pergola est, **arbres d'ombrage taillés en ombrelle** (`z198`–`z203`).
- **Rendu** (`maquette.js`, `preparer_donnees.py`, `zones_vers_site.py`) : propriétés `plante` et `culture` transmises ; matières par plante pour les bordures ; rangs de plants avec fruits (courgettes, potirons, groseilles, framboises, tiges de rhubarbe) ; couronne plate et haute pour les ombrelles ; rosiers des pergolas de ~1 m à ~2,4 m selon l'âge ; portillons. Le jeu de kart lit les mêmes données sans changement (bordures basses non bloquantes, haie de la piscine bloquante sauf au portillon).

### v2.13.3 — 2026-11-20 (kart : suggestion plein écran centrée sur mobile, menu « Mini-jeux » fermé par défaut, icône de noix)
- **Plein écran sur mobile** (`index.html`, `ecran.js`) : suggestion centrée au milieu de l'écran (`⛶ Passer en plein écran` + `✕`) tant que le mode plein écran n'est pas actif (disparaît dès le passage en plein écran ou si on la ferme).
- **Menu « Mini-jeux »** (`jeu.js`) : panneau `#course` fermé par défaut sur ordinateur comme sur mobile derrière un petit bouton `🎮 Mini-jeux ▾` (ou `🏁 Classement ▾` en partie) en haut à droite.
- **Icône de noix** (`cadeaux.js`) : remplacement de l'émoji châtaigne `🌰` par une icône SVG de vraie noix (coque beige ovale, couture centrale et rainures).

### v2.13.2 — 2026-11-20 (arbres recalés sur le LiDAR + plan 2D du jardin de l'été 2017)
- **Arbres** (`zones.json` → `site.geojson`, `site.js`, `donnees.js`) : `mesure_arbres_lidar.py` relancé sur les 300 arbres et ifs (`hauteurs-arbres-lidar.csv`) ; appliqué aux **arbres** seulement (les ifs gardent les hauteurs données par Hugues) : 88 hauteurs et 97 rayons corrigés. Dans le jardin, `z194` (pelouse sud) passe de 12 à 8,3 m de rayon et les arbres d'ombrage `z198`–`z203` sont resserrés. Hors jardin, 46 rayons LiDAR très différents (souvent gonflés dans les bois) ne sont pas appliqués ; `z379` (8 points, planté après le vol) est inchangé.
- **Plan 2D du jardin, été 2017, v3 à valider** (`plan-masse/outils/plan_jardin_2017.py`, `plan-masse/jardin-2017/`) : structure des zones, drone de juillet 2017 et réponses de Hugues (bordures buis / lavande / oreilles de lapin, croix de buis, rosiers sur la pergola est, pommiers, arbres d'ombrage en parasol, cultures, buis de la piscine en U avec porte au nord, allées jusqu'aux bâtiments). Rien n'est encore passé en 3D.

### v2.13.1 — 2026-11-20 (kart : petite couronne dorée pour le vainqueur de la dernière course)
- **Couronne du champion** (`jeuxfamille.js`, `jeu.js`, `reseau.js`) : le gagnant de la dernière course ou du dernier mini-jeu (`dernierPodium.podium[0]`) se balade ensuite avec une petite couronne dorée qui flotte au-dessus de sa tête, ajustée à la hauteur du véhicule (et masquée temporairement s'il porte un gyrophare ou vole en abeille).

### v2.13.0 — 2026-11-20 (kart : nouveau mode Policiers / Voleurs en Contagion)
- **Policiers / Voleurs (Contagion)** (`serveur.js`, `jeuxfamille.js`, `jeu.js`, `kart.js`, `bruitages.js`, `son.js`, `minicarte.js`, `reseau.js`, `index.html`) :
  - Touche `G` ou bouton *Policiers / Voleurs* (≥ 2 joueurs en ligne) : 1 policier au départ (2 si ≥ 5 joueurs), 8 s d'avance pour les voleurs ; chaque voleur touché (< 2,1 m) devient policier. Victoire des voleurs s'il reste au moins un survivant au bout de 3 min, sinon victoire des policiers.
  - **Conduite asymétrique** : policiers plus rapides en pointe (`×1,24`) mais accélération plus lente (`×0,62`) ; voleurs plus vifs en relance (`×1,15`).
  - **Gyrophares 3D & sirènes spatialisées** : rampe bleu/rouge clignotante au-dessus de chaque policier, sirène deux-tons *pin-pon* (435 / 580 Hz) audible jusqu'à 95 m, points bleu/rouge clignotants sur la mini-carte, flèche de guidage et musique du **Barbier de Séville** (Rossini).

### v2.12.16 — 2026-11-20 (kart : police des messages sur mobile + musiques Rossini)
- **Messages sur mobile** (`index.html`, `messagerie.js`) : taille de `#message` ramenée de `56px` à `26px` sur écran tactile (avec marges latérales), et messages du tchat (`#chat`) ramenés de `17px` à `14px`.
- **Musiques Rossini** (`son.js`, `sons/musique-guillaume-tell.ogg`, `sons/musique-barbier.ogg`) : **Guillaume Tell** (Finale de l'ouverture) joue maintenant pendant les courses ; **Le Barbier de Séville** (Allegro de l'ouverture, dir. L. Bernstein) est prêt dans `son.js` pour le mode Policiers / Voleurs.

### v2.12.15 — 2026-11-20 (kart : départ turbo Mario Kart sans malus + feu tricolore de départ)
- **Départ turbo** (`circuit.js`, `kart.js`, `jeu.js`) : appuyer sur accélérer (`Z`/`↑` ou joystick) pendant les bips `3, 2, 1` d'une course fait vrombir le moteur sur la grille et déclenche un boost au « Partez ! » (flammes + impulsion, jusqu'à ~0,95 s de turbo), sans aucun malus si on appuie tôt ou pas du tout.
- **Feu tricolore** (`index.html`, `jeu.js`) : feu tricolore centré en haut au départ de course (rouge à 3, rouge+orange à 2, orange à 1, vert au départ pendant 1,5 s) avec bordure lumineuse et repère `🔥 Départ turbo prêt !` quand le turbo est armé.

### v2.12.14 — 2026-11-20 (kart : Chat perché renommé en Mistigri + clignotement rouge)
- **Mistigri** (`jeuxfamille.js`, `jeu.js`, `minicarte.js`, `index.html`, `serveur.js`) : « Chat perché » renommé en **Mistigri** dans l'interface, les annonces, le classement, le podium et le serveur ; la couronne dorée (qui donnait l'impression de gagner) est remplacée par un **clignotement rouge** sur le véhicule du mistigri et un point rouge clignotant sur la mini-carte.

### v2.12.13 — 2026-11-20 (kart : bouton plein écran mis en évidence, panneau courses masquable)
- **Plein écran** (`index.html`, `ecran.js`) : bouton `⛶ Plein écran` sorti du menu *Paramètres* et placé directement en haut à gauche en jaune vif (`#ffd21f`), visible sur mobile comme sur ordinateur ; passe en style discret (`⛶ Quitter`) une fois en plein écran.
- **Panneau courses** (`index.html`, `jeu.js`) : bouton `✕` en haut à droite du panneau `#course` pour masquer le panneau et les boutons de lancement de courses ; se replie en un bouton compact `🏁 Courses ▸` (ou `🏁 Classement ▸` en cours de partie) pour le réafficher.

### v2.12.12 — 2026-11-20 (kart : mini-carte masquée sur mobile)
- **Mini-carte / radar** (`index.html`, `minicarte.js`) : masquée en mode tactile (`body.tactile #minicarte { display: none; }`) et non calculée sur mobile (pré-rendu du fond différé au premier affichage sur ordinateur).

### v2.12.11 — 2026-11-20 (kart : mini-carte / radar et effets visuels de conduite)
- **Mini-carte / radar** (`minicarte.js`, `index.html`, `jeu.js`) : carte du domaine pré-rendue une fois (bois, étangs, piscine, allées, routes, bâtiments, tracé du circuit) avec joueurs en temps réel (et couronne dorée sur le chat en Chat perché), flèches au bord si hors champ, prochaine porte jaune pulsante, portails et fruits quand on est blessé ou en bataille de cœurs. Clic sur la carte pour basculer *Radar* / *Parc entier*, touche `N` pour masquer/afficher. Placée au-dessus du compteur sur ordinateur, centrée en bas sur téléphone.
- **Effets visuels de conduite** (`particules.js`) : un seul `InstancedMesh` (220 particules max sur ordinateur, 90 sur téléphone) pour la poussière de gravier, les touffes d'herbe, la fumée de dérapage sur asphalte, les flammes de turbo (`champignon`) et les gerbes d'eau au plouf / gros atterrissages, visibles pour tous les joueurs sans trafic réseau supplémentaire.

### v2.12.10 — 2026-11-20 (kart : flèche au-dessus de la tête du pilote)
- La flèche de guidage était à 0,95 m pour tous les véhicules ; les tracteurs mesurent 1,13 à 1,19 m avec leur pilote, et elle passait dans sa tête (Hugues). Elle se place maintenant 35 cm au-dessus du véhicule choisi, mesuré à chaque changement : kart 1,10 m, tondeuses 1,19 m, tracteurs 1,48 m, Ford 1,54 m.

### v2.12.9 — 2026-11-20 (kart : retour aux designs véhicules v2.12.0)
- **Véhicules** (`vehicules.js`, `kart.js`) : retour aux designs d'avant la session Mistral (`v2.12.0`, commit `2cffd81`) à la demande de Hugues (le tracteur Ford redessiné ne faisait plus vieux tracteur Ford). Les autres familles (animaux, objets, fruits, décor + correctifs `v2.12.7`) sont conservées.

### v2.12.8 — 2026-11-20 (kart : le jeu rattrape les mises à jour de la maquette)
- **Reflets de l'eau** (maquette v2.12.6) : sur ordinateur, les 2 étangs les plus proches (à moins de 250 m) reflètent vraiment le décor, avec le shader ondulé de la maquette (512 × 512, une image sur deux par étang). Sur téléphone, l'eau reste simple pour ne pas ralentir. La piscine est bleue comme dans la maquette.
- **Arbres** : couronnes aux proportions de la maquette (feuillus plus larges, conifères — dont les cèdres et sapins de l'import zones (27) — de 0,12 h jusqu'au sommet) et tronc plus sombre pour les conifères et les pins parasols ; hauteurs et rayons LiDAR de l'import zones (28) pris en compte.
- **Toits du village** (maquette v2.12.6) : deux tiers en ardoise, un tiers en tuile, même règle que la maquette.
- Écran de chargement : « … / 12 » bâtiments (il en restait à 7 alors que le jeu charge maintenant le pavillon de la piscine, les deux granges, l'église et la ferme nord).
- Déjà dans le jeu, sans rien à faire : pavillon de la piscine, grange nord, grange à bois, église, ferme nord en 3 nefs, routes goudronnées, haie z449 et arbre z450 (le jeu lit la carte de la maquette telle quelle).

### v2.12.7 — 2026-11-20 (kart : correctifs visuels et perf des designs Mistral v2.12.1–v2.12.5)
- **Animaux** (`animaux.js`) : abeille ramenée de 9 à 6 pattes (3 paires sous le thorax), bout de l'antenne gauche et poils du thorax rendus symétriques ; croix dorsale de l'âne plaquée sur le dos (ne flotte plus devant les épaules).
- **Véhicules** (`vehicules.js`) : bras des pilotes de tondeuses et tracteurs orientés vers le volant et reliés aux gants (ils pointaient en l'air) ; logo du dessus de capot des tondeuses posé à plat entre les bandes (était vertical) ; pare-chocs avant des tondeuses ramené à `0,90 m` (au lieu de `1,40 m`).
- **Objets** (`cadeaux.js`) : bogue de la châtaigne fermée en dessous (`phiStart = 1,05`, `phiLength = π - 1,05`, `DoubleSide`) ; pois blancs du champignon remontés sur le chapeau (`+ 0,2` en `y`) ; tache claire du marron visible en 3D ; peau de banane sans doublon de cœur et avec géométrie/matériau de chair partagés.
- **Fruits** (`fruits.js`) : 12 framboises posées sur la surface extérieure des 3 boules vertes (plus aucune ne flotte) ; reflet de la pomme remplacé par une brillance de matériau (`roughness: 0.3`).
- **Circuit** (`circuit.js`) : géométrie (`6×5`) et matériau `matFanion` partagés entre les 68 fanions de portes (plus de matériaux clonés perdus) ; ombre désactivée sur la flèche transparente.
- Vérifié sur les 25 designs en vrai rendu WebGL (Chrome headless).

### v2.12.6 — 2026-11-20 (kart : roues du Ford, traces sur le gravier)
- **Tracteur Ford** : le garde-boue arrondi des roues arrière (redessiné en v2.12.2) était un demi-disque plein gris clair, retourné vers le bas et plus grand que la roue : il dépassait dessous en cercle clair (Hugues). C'est maintenant une demi-coque ouverte au-dessus de la roue.
- **Traces de dérapage** : elles étaient posées à 4 cm au-dessus du terrain, sous le gravier et l'asphalte (5–6 cm) ; elles ne se voyaient donc que sur l'herbe, pas devant le château. Remontées à 10 cm.

### v2.12.5 — 2026-11-20 (kart : décor redessiné — portails, circuit, cœurs — prompt Mistral)
- **Portails** (`portails.js`, `textureSpirale`) : spirale violette à **4 bras** (halo large + trait fin lumineux), cœur blanc très lumineux, étincelles entre les bras. Voile circulaire sans anneau, rotation conservée (`majPortails`).
- **Portes du circuit** (`circuit.js`) : fanion (boule) au sommet de chaque piquet, passé en jaune avec la banderole quand la porte devient la suivante (`matSuivante` conservé). **Arche de départ** : poteaux rouges à boule dorée au sommet, banderole damier, ligne au sol damier (inchangés). **Flèche de guidage** : en relief (extrudée) avec chanfrein.
- **Cœurs de vie** (`vie.js`, `index.html`) : petits cœurs **SVG en ligne** — pleins rouges, vides au contour clair — à la place des caractères ❤, lisibles sur téléphone.

### v2.12.4 — 2026-11-20 (kart : fruits redessinés, prompt Mistral)
- **Pomme** (`fruits.js`) : rouge vif aplatie avec creux du sommet, queue, feuille et reflet clair (taille ~0,16 m conservée).
- **Poire** : jaune-vert, deux boules (bas/haut), queue courbée et feuille (~0,45 m de haut conservé).
- **Framboisier** : buisson de 3 boules vertes sur tiges avec 12 framboises rouges bien visibles (~0,6 m conservé).
- Tailles et comportement (mangés en roulant dessus, repousse 25 s) inchangés.

### v2.12.3 — 2026-11-20 (kart : objets des boîtes « ? » redessinés, prompt Mistral)
- **Boîte « ? »** (`cadeaux.js`, `textureBoite`) : dégradé vertical vif à coins arrondis, cadre blanc avec 4 rivets lumineux, « ? » bien lisible avec ombre portée et étincelles.
- **Peau de banane** : ouverte en étoile à 4 lambeaux (au lieu de 3) avec le cœur de chair blanche au centre.
- **Marron** : forme de goutte brun-rouge brillant avec pointe en haut et tache claire à la base.
- **Châtaigne** : bogue verte à piquants **fusionnés en une seule géométrie** (122 → 3 pièces), ouverte en haut, avec la châtaigne **bleue** bien visible qui dépasse.
- **Noix** : peaufinée (petite tache à la base en plus de la coque ridée de la v2.8.4).
- **Champignon turbo** : petit modèle 3D (chapeau rouge à pois blancs, pied crème) qui flotte et tourne au-dessus du kart pendant les 1,5 s du turbo — visuel uniquement, l'effet `k.turbo()` inchangé.

### v2.12.2 — 2026-11-20 (kart : véhicules redessinés, prompt Mistral)
- **Kart** (`kart.js`) : châssis tubulaire (2 tubes latéraux), pare-chocs arrière, siège baquet à rebords, petit aileron, pilote casqué avec visière et bras vers le volant, jantes grises. Mêmes roues (pivots/axes/rayons) et même `caisse`.
- **Tondeuses** (`vehicules.js`) : capot à dessus bombé avec 2 bandes de la couleur de la marque, pare-chocs tubulaire avant, phares ronds, logo aussi sur le dessus du capot.
- **Tracteurs modernes** : nez de capot arrondi (demi-cylindre), échappement vertical, phares, arceau complété d'une traverse et d'un gyrophare orange.
- **Tracteur Ford années 60** : capot arrondi, grosse calandre grise, garde-boue ronds au-dessus des grandes roues arrière.
- Pilote commun : bras et gants ajoutés (combinaison/casquette toujours à la couleur du joueur). Logos conservés. Tous sous 40 pièces et 3 000 triangles ; tailles et rayons de roues inchangés.

### v2.12.1 — 2026-11-20 (kart : les animaux redessinés, prompt Mistral)
- **Animaux plus reconnaissables** (`animaux.js`, 7 espèces ; mêmes pivots de pattes/ailes, mêmes rayon, vitesse, pas, amplitude) : coq à crête de 3 dents, barbillons, ailes et panache de plumes vert-bleu, pattes à 3 doigts ; canard colvert à bec plat, miroir bleu sur les ailes, pattes palmées ; cheval à museau, yeux et queue à touffe (robe `0x6b3f22` conservée pour le remplacement du cheval sombre) ; âne avec croix sombre sur le dos, grandes oreilles et toupet de queue ; vache avec taches sur les flancs, oreilles, yeux, pis à 4 trayons et toupet ; abeille à 4 rayures, thorax à poils, gros yeux, antennes à bout rond et 4 ailes translucides sur pivots ; ragondin à 2 incisives orange, 6 moustaches, oreilles rondes et pattes arrière palmées. Tous sous 40 pièces et 3 000 triangles.

### v2.12.0 — 2026-11-20 (kart : bataille de cœurs, chat perché, fantôme du record, abeille spectatrice)
- **Bataille de cœurs** (touche B, `jeuxfamille.js`) : tout le monde part de la grille avec 5 cœurs ; un objet reçu, un gros choc ou un ragondin en retire un. Plus de cœurs : éliminé, on regarde la suite en abeille. Le dernier en vie gagne ; au bout de 4 minutes, celui qui a le plus de cœurs.
- **Chat perché** (touche T, à partir de 2 joueurs) : un chat tiré au sort, avec une couronne dorée ; il attend 5 s puis touche quelqu'un (moins de 1,9 m), et c'est l'autre qui devient le chat (2 s de répit). La flèche montre le chat à ceux qui fuient, et au chat le pilote le plus proche. Au bout de 3 minutes, celui qui a été chat le moins longtemps gagne.
- **Fantôme du record** (`fantome.js`) : en contre-la-montre, un kart transparent rejoue le meilleur tour (20 points par seconde). Un tour qui le bat devient le nouveau fantôme, gardé par le serveur (`prive/kart-fantome.json`) et envoyé à tout le monde.
- **Mode abeille** (touche V, bouton « 🐝 Abeille » dans les paramètres) : survoler le domaine en abeille ; Déraper (Espace) pour monter, on redescend sinon ; musique du Printemps ; « Revenir au kart » en haut. Pas pendant une partie, sauf les éliminés de la bataille.
- Panneau : quatre boutons de jeu (Course, Portails, Bataille de cœurs, Chat perché) ; podium et résultats pour les nouveaux jeux.

### v2.11.3 — 2026-11-20 (kart : pommes le long du mur ouest)
- Les pommes ne sont plus au chemin nord-ouest mais « beaucoup plus à l'ouest » (Hugues) : 3 au pied de chacun des 7 arbres d'une bande de 20 m à l'est du mur d'enceinte ouest, au nord de la Maison de la Grille (21 pommes).

### v2.11.2 — 2026-11-20 (kart : paramètres derrière ⚙ sur téléphone, vue lointaine, son qui saute)
- **Téléphone : paramètres derrière un bouton ⚙** (Hugues) : nom, véhicule, son, musique, vue et plein écran s'ouvrent dans un panneau au milieu (✕ ou un toucher à côté pour fermer). La liste des pilotes et les boutons de course restent visibles. Sur ordinateur, rien ne change.
- **Vue lointaine par défaut sur téléphone** (la deuxième vue) ; nouveau bouton « 🎥 Vue » dans les paramètres (touche C sur ordinateur).
- **Son qui saute ou sature sur téléphone** :
  - fuite corrigée : le moteur d'un autre kart qui s'éloignait était coupé mais pas arrêté ; ses oscillateurs tournaient en silence et s'accumulaient au fil de la partie (`arreter()`, `bruitages.js`) ;
  - limiteur en sortie (`DynamicsCompressor`) : quand beaucoup de sons s'additionnent, le volume baisse au lieu de saturer ; volume général à 0,85 ;
  - sur téléphone, tampon audio plus long (`latencyHint: 'playback'`) pour que le son ne coupe pas quand l'image rame.

### v2.11.1 — 2026-11-19 (kart : téléphone en paysage)
- **Paysage sur téléphone** (`ecran.js`, Hugues) : bouton ⛶ en bas au milieu pour passer en plein écran ; sur Android l'écran se bloque alors en paysage (un site ne peut verrouiller l'orientation qu'en plein écran, et l'iPhone ne le permet pas). Tenu en portrait, un message propose « Plein écran en paysage » ou « Jouer quand même » (retenu jusqu'à la fermeture de l'onglet).
- **Disposition** : en paysage, vitesse, cœurs et chrono passent en haut au milieu (ils cachaient le kart) et le panneau des pilotes se resserre ; en portrait, cœurs, vitesse et klaxon remontent au-dessus du joystick et du bouton Déraper, et les deux panneaux du haut ne se touchent plus. Vérifié sans chevauchement en 375 × 812 et 812 × 375 (émulation, pas sur un vrai téléphone).

### v2.11.0 — 2026-11-19 (kart : fruits partagés, traces de dérapage)
- **Fruits partagés** entre joueurs (Hugues) : le serveur décide qui mange un fruit (le premier qui le demande) ; il disparaît chez tout le monde et revient 25 s plus tard. Ceux qui arrivent en cours de partie voient les fruits déjà mangés. Hors ligne, chacun mange les siens.
- **Traces de dérapage** (`traces.js`) : quand un kart glisse de côté (plus de 1,6 m/s), ses roues arrière laissent des bandes sombres qui restent **5 minutes**. On voit aussi celles des autres karts (calculées à partir de leur position, sans message réseau en plus). Au plus 12 000 marques ; les plus anciennes partent d'abord.

### v2.10.0 — 2026-11-19 (kart : points de vie, ragondins, fruits, abeille géante, animaux en double)
- **Points de vie** (`vie.js`) : 5 cœurs au départ (affichés au-dessus de la vitesse, et à côté de chaque pilote dans la liste). On en perd un quand un ragondin mord ou quand un autre kart nous percute fort (poussée > 4 m/s) ; 1,5 s sans en reperdre ensuite. À zéro : K.O., 3 s d'arrêt, puis 5 cœurs. Remis à 5 au départ d'une course.
- **Fruits** (`fruits.js`) : rouler dessus rend un cœur (s'il en manque) ; ils reviennent 25 s plus tard. Pommes au pied des arbres du chemin nord-ouest (28), poires dans l'allée du mur nord du jardin (8), framboisiers au sud du carré sud du potager (6). Chacun a ses fruits (pas partagés).
- **Ragondins** sur les berges des trois étangs du bas (4, dont 2 à l'étang gauche) : ils mordent (« couic »).
- **Abeille géante** (~0,8 m) qui vole en rond autour de la grange au nord de la jeune forêt de feuillus ; le bourdonnement la suit.
- **Un deuxième cheval** (robe plus sombre), âne, vache et canard, décalés dans le temps sur la même promenade.
- **Touche R** : la demi-seconde d'arrêt vaut maintenant partout (avant : seulement chrono lancé), avec le message « Retour… attendez » (`kart.revenir`).
- Sons fabriqués : croc (manger), aïe (perdre un cœur), couic (ragondin).

### v2.9.2 — 2026-11-19 (kart : 6 portails différents, podium de la dernière course)
- **Course aux portails** : un même portail ne compte qu'une fois ; comme il n'y a que 8 portails, le but passe de 10 portails à **6 portails différents** (choix de Hugues). La flèche montre le portail pas encore pris le plus proche.
- **Podium de la dernière course** (circuit ou portails) dans le panneau : 🥇🥈🥉, temps ou nombre de portails, et l'engin conduit. Le serveur le garde en mémoire et l'envoie aussi à ceux qui arrivent après (perdu si le serveur redémarre).

### v2.9.1 — 2026-11-19 (kart : l'engin à côté de chaque meilleur temps)
- Chaque meilleur tour garde l'engin avec lequel il a été fait (`vehicule` dans `prive/kart-records.json`), affiché en petit sous le nom dans le classement (« Tracteur Ford », « Tondeuse Kubota »…).
- Classement remis à zéro (Hugues) ; l'ancien est gardé dans `prive/kart-records-avant-2026-11-19.json`.

### v2.9.0 — 2026-11-19 (kart : course aux portails, pause au retour, sortie après 1 minute sans porte)
- **Course aux portails** (nouveau mini-jeu, `minijeu.js`) : bouton « Course aux portails » ou touche **P** ; tout le monde part de la grille, 3, 2, 1, partez, et le premier à franchir dix portails gagne. Le portail dont on vient de ressortir ne compte pas (faire demi-tour pour y replonger ne marche pas) ; le plouf dans l'eau ne compte pas. La flèche montre le portail le plus proche ; le chrono affiche « 3 / 10 ». Le serveur tient les scores ; fin au bout de 5 minutes (le meilleur score gagne) ou quand il ne reste qu'un pilote (Hugues).
- **Retour à la porte** (touche R) : le kart reste arrêté une demi-seconde avant de pouvoir repartir (`CIRCUIT.pauseRetour`) ; le chrono continue de tourner (Hugues).
- **Une minute sans porte** (`CIRCUIT.sansPorte`) : en course, on sort de la course (les autres continuent, le serveur est prévenu) ; en contre-la-montre, le chrono s'arrête (Hugues).

### v2.8.4 — 2026-11-19 (kart : la noix ressemble à une noix)
- La noix n'était qu'une boule lisse avec un anneau (« on dirait une noisette », Hugues) : coque beige ridée de sillons profonds, un peu allongée avec une pointe, et l'arête saillante entre les deux moitiés (`dessinProjectile`, `cadeaux.js`).

### v2.8.2 — 2026-11-19 (kart : portail au bout des arcades du jardin)
- Nouveau portail au bout est de l'allée des arcades (x ≈ 96,6, z ≈ -22,6) : il envoie vers un autre portail tiré au hasard, et on y arrive en repartant dans l'allée vers l'ouest. Il fait aussi partie des arrivées possibles après un plouf (Hugues).

### v2.8.1 — 2026-11-19 (kart : un moteur plus ou moins grave selon la taille du véhicule)
- Hauteur du moteur par véhicule (`PROFILS.son`), du plus petit (aigu) au plus gros (grave) : kart 74 Hz au ralenti / 297 Hz à fond, tondeuse Kubota 69 / 275, tondeuse Deere 62 / 246, tracteur Kubota 52 / 207, tracteur Deere 46 / 185, Ford 41 / 163. Aussi pour les moteurs des autres joueurs qu'on entend passer. Le bas de l'échelle est resserré pour que le Ford s'entende encore sur un téléphone.

### v2.8.0 — 2026-11-19 (kart : fin de course, klaxons)
- **Fin de course** (`serveur.js`) : la course s'arrête dès qu'il ne reste plus qu'un pilote en piste (une course lancée seul va jusqu'à l'arrivée), et au plus tard 5 minutes après le départ (au lieu de 10).
- **Klaxons** : touche **K** (bouton 📯 sur téléphone), un son par véhicule, fabriqué par le jeu : kart « bip-bip » aigu, tondeuses en petite trompe (Kubota plus aiguë), tracteurs en deux tons graves (Kubota plus clair), Ford des années 60 en « aouga » de vieux klaxon. Les autres joueurs l'entendent à la place du véhicule (jusqu'à 80 m) ; un klaxon toutes les 0,4 s au plus.

### v2.7.4 — 2026-11-19 (kart : messagerie plus lisible)
- Messages en plus gros (20 px sur ordinateur, 17 px sur téléphone), bandeaux plus larges ; ils se placent juste au-dessus de la vitesse et du chrono, même quand le chrono grandit pendant un tour.
- Petit « ding-dong » (deux notes de clochette) à chaque message reçu (Hugues).

### v2.7.3 — 2026-11-19 (kart : noix, marrons et châtaignes arrêtent net)
- Touché par une noix ou un marron : arrêt net à 0 km/h, sans commandes, pendant 1,2 s (noix) ou 1,5 s (marron), avec le salto ; châtaigne : 2 s (Hugues : « les marrons ne font quasiment rien »). Vérifié en simulation : aucun déplacement pendant l'arrêt.
- Le marron tourne plus vite vers sa cible (5 rad/s au lieu de 3) pour moins la rater.

### v2.7.2 — 2026-11-19 (kart : tunnel végétal et arcades de la v2.7.1)
- **Tunnel végétal** (`jeux/kart/decor.js`) : même coupe que la maquette v2.7.1 (extérieur taillé plat, arche intérieure) ; ses deux côtés sont des murs (on roule dedans, on ne passe plus au travers).
- **Arcades du jardin** : les 11 arceaux de `z426` apparaissent dans le jeu (lus depuis les données, avec leurs rosiers ; leurs pieds sont des obstacles).

### v2.7.1 — 2026-11-19 (tunnel végétal à extérieur plat / arche intérieure + suite est des arcades)
- **Tunnel végétal de l'allée du jardin (`maquette.js`)** : remplacé par un volume extrudé taillé plat sur les côtés et le toit (`h = 3,9 m`, épaisseur `0,85 m`, même matière `haieM` que `z400`/`z402`) et creusé en arche voûtée arrondie à l'intérieur (piédroits `1,65 m`, clef de voûte `3,0 m`).
- **Arcades du jardin (`z426`, `zones.json`)** : prolongation des arceaux métalliques indépendants avec rosiers grimpants de l'autre côté de l'allée nord-sud (`z245`), tout le long de l'allée est-ouest `z017` (`x = 61,0 → 95,2`, 11 arceaux supplémentaires).

### v2.7.0 — 2026-11-19 (kart : tracteur Ford, véhicules tous différents, châtaigne de zone)
- **Tracteur Ford des années 60** (`vehicules.js`) : bleu et gris, grosse calandre et phares ronds, sans arceau, 20 % plus gros ; le plus lourd (masse 2,3), le plus lent à accélérer (×0,45) et le plus rapide en pointe (×1,28).
- **Tous les véhicules différents** (profil par véhicule) : à forme égale, Kubota accélère plus mais va moins vite que John Deere. Après 1,5 s sur le gravier : tondeuse Kubota 44 km/h, tondeuse Deere 42, kart 39, tracteur Kubota 34, tracteur Deere 28, Ford 21 ; vitesse de pointe sur le gravier : 60, 66, 70, 76, 83 et 90 km/h.
- **Touches plus dures** : noix (on garde la moitié de sa vitesse, puis arrêt en 1,1 s), marron (30 %, 1,4 s), châtaigne (10 %, 2,8 s sans pouvoir repartir).
- **Châtaigne de zone** : elle touche tous les joueurs à moins de 3 m du point d'impact (le lanceur compris).
- **Tirage** : en course, le premier ne gagne jamais de châtaigne, même seul ou après l'arrivée (ces cas tombaient sur le tirage hors course).

### v2.6.1 — 2026-11-19 (kart : une animation par objet quand on est touché)
- **Noix, marron** : petit salto vers l'avant ; on garde un peu d'élan puis le kart s'arrête (1 s, commandes coupées).
- **Châtaigne** : en plus de la grosse explosion, le kart est projeté en l'air et tourne de 540° : il retombe dans l'autre sens, arrêté, et doit attendre 2,2 s avant de repartir.
- **Banane** : tête-à-queue inchangé. Les autres joueurs voient ces animations (le dessin du kart est envoyé tel quel).

### v2.6.0 — 2026-11-19 (kart : champignon, explosions, noix et marrons qui touchent vraiment)
- **Noix et marrons qui traversaient les autres** (remarque de Hugues) : chacun voit les autres karts avec un peu de retard (affichage lissé + réseau) ; la victime, qui décidait seule, était déjà plusieurs mètres plus loin. C'est maintenant **le lanceur qui décide** d'après ce qu'il voit (comme pour les chocs entre karts) ; la victime garde sa propre vérification, la première qui conclut l'emporte. Rayon de touche 1,1 m.
- **Noix et marrons explosent sur une peau de banane**, qui disparaît chez tout le monde (message serveur `banane-detruite`).
- **Explosions** : petite pour une noix ou un marron qui touche ; **grosse pour la châtaigne** (dôme bleu, colonne de flammes, onde de choc au sol, boum), la victime est projetée en l'air. Tout le monde la voit.
- **Champignon** 🍄 (nouvel objet des boîtes) : 1,5 s de turbo (vitesse de pointe ×1,5, accélération ×3, coup de pouce immédiat). Plus fréquent pour les derniers.

### v2.5.0 — 2026-11-19 (jeu de kart : noix, marrons, châtaignes, messagerie, véhicules différents)
- **Cadeaux** (`cadeaux.js`) : les boîtes « ? » donnent maintenant au hasard une peau de banane, une **noix** (carapace verte : tout droit, rebondit sur les murs), un **marron** (carapace rouge : file vers le kart le plus proche devant soi) ou une **châtaigne** (carapace bleue : vole au-dessus de tout et tombe sur le premier de la course, ou sur un autre joueur hors course). En course, les derniers tirent plus souvent marrons et châtaignes. Le lanceur calcule la trajectoire et l'envoie 20 fois/s ; celui qui est touché le signale (détection le long du trajet, pas seulement au point reçu).
- **Tout le monde entend et voit** quand un joueur glisse sur une banane ou est touché (« Gabriel glisse ! »).
- **Messagerie** (`messagerie.js`) : Entrée pour écrire aux autres joueurs (bouton 💬 sur téléphone), messages en bas à gauche pendant 12 s.
- **Véhicules différents** (`vehicules.js`, `PROFILS`) : tracteurs plus rapides en pointe (×1,15) mais accélération ×0,65 et lourds (masse 1,8 dans les chocs) ; tondeuses vives (accélération ×1,2) mais un peu moins rapides et légères (0,8) ; kart au milieu.
- **Décor de la maquette v2.4.0 repris dans le jeu** (`decor.js`) : buissons, bordures de boules du potager, pergola à arceaux et rosiers, tunnel végétal ; ifs en boule à leurs vraies dimensions.
- **Âne** dans le champ au nord du jardin (là où on l'entendait braire).
- **Son** : roulement refait (plus de souffle aigu sur le gravier et dans l'herbe haute : roulement sourd, craquements graves, froissement qui ondule).
- **Correctif** : les roues des autres joueurs pouvaient disparaître pour de bon après une valeur invalide reçue (NaN).

### v2.4.1 — 2026-11-19 (buis des tours ouest refaits en continu + zones.html nettoyé)
- **Buis au pied des tours ouest & perron ouest (`chateau.py`)** : remplacement de l'ancien ruban de boîtes flottantes par une haie continue chanfreinée ancrée dans la pente du terrain, avec rampes longeant les deux côtés des marches du perron ouest et teinte vert buis sombre dédiée (`MAT['buis']`). Cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,65 Mo`, `buis` : `880` triangles) et élévations Blender régénérées.
- **Éditeur de zones (`zones.html`, `zones.json`)** : suppression définitive du calque « Tracés de Hugues (10 nov.) » et intégration des retouches de Hugues (`zones (25).json` : `z420`, `z423`–`z425` retirés).

### v2.4.0 — 2026-11-19 (buissons, haies, tunnel végétal, potager, chemins lissés & pins parasols)
- **Côté ouest & nord-est (`zones.json`, `maquette.js`)** : hauteurs et rayons corrigés sur les boules d'ifs/buis (`z257`–`z265`, `z362`–`z367` + `z420` au pied sud du perron ouest) ; rendu respectant leurs vraies dimensions `(h, r)` avec silhouette organique et teinte vert if sombre (`0x3c6238`). Ajout des buissons/arbustes ouest & sud-ouest (`z421`–`z425`) d'après `chateau-sud-ouest-tours-rondes.jpg` et `2026-hugues-travee-nord-ouest-detail.png`.
- **Pins parasols (`z079`, `z215`)** : `preparer_donnees.py` reprend désormais leur rayon réel (`6,9 m` et `7,4 m`) depuis `zones.json` ; `maquette.js` élargit leur houppier en ombrelle (6 lobes étalés, vert pin plus soutenu).
- **Transition château ↔ jardin / potager (est & sud-est)** : nouveau type `buisson` dans `zones.json`/`zones.html` (`zones_vers_site.py`, `preparer_donnees.py`, `maquette.js` en `InstancedMesh` multi-lobes) ; 4 haies taillées (`z399`–`z402`), 11 buissons/massifs côté est et sud-est ajustés par Hugues (`z403`–`z406`, `z409`–`z412`, `z414`–`z416`) et **tunnel végétal** au-dessus de l'allée du jardin (`z239`, voûte feuillue en berceau).
- **Potager** : deux alignements de boules basses (`z417`–`z418`, 42 boules) et pergola à arceaux métalliques indépendants (`z419`) avec rosiers grimpants aux pieds (`~1,50 m`).
- **Chemins lissés (`zones.json`, `sols.png`, `photo.js`)** : contours arrondis et largeur stabilisée dans les virages pour `z002`, `z003`, `z004`, `z006` (`3,1 m`) et `z008` (`3,0 m`).

### v2.3.1 — 2026-11-19 (moteur du kart +20 %)
- Moteur encore 20 % plus fort (Hugues) : 0,096 au ralenti, environ 0,2 à fond.

### v2.3.0 — 2026-11-19 (jeu de kart : peaux de banane, moteur plus audible)
- **Cadeaux, première étape** (`jeux/kart/cadeaux.js`) : 4 rangées de 3 boîtes « ? » sur les lignes droites du circuit (propres à chaque joueur, elles reviennent au bout de 5 s). Une boîte donne une peau de banane, affichée en haut de l'écran ; **E** (ou le bouton 🍌 sur téléphone) la pose derrière soi. Rouler dessus : tête-à-queue de 1,1 s (deux tours), commandes coupées, l'élan fond.
- **Multijoueur** : le serveur garde les bananes posées (40 au plus), les donne aux nouveaux arrivants, relaie poses et retraits, et nettoie la piste au lancement d'une course. Les autres joueurs voient les tête-à-queue. Le serveur doit être redémarré pour cela.
- **Moteur** : volume remonté (0,08 au ralenti au lieu de 0,03) et son un peu moins grave, pour qu'on l'entende sur des haut-parleurs d'ordinateur ou de téléphone (remarque de Hugues).

### v2.2.2 — 2026-11-19 (murets solides dans le jeu de kart)
- Les murets qui n'existent que dans les modèles Blender (cour de la Basse Cour, mur nord-est de la cour, muret sud vers le jardin, deux murets de la Maison de la Grille) deviennent des obstacles dans le jeu : on passait au travers (remarque de Hugues). Lus au chargement des modèles (`mursDuModele`, `monde.js`) ; les murets de moins de 0,8 m (parc du chenil) restent franchissables.
- Portail de l'auvent : on ressort tourné vers le passage entre les murets de la cour.

### v2.2.1 — 2026-11-19 (portails sans anneau)
- Jeu de kart : l'anneau violet autour des portails est retiré (demande de Hugues) ; il reste le voile en spirale qui tourne.

### v2.2.0 — 2026-11-19 (jeu de kart : portails et animaux)
- **Portails** (`jeux/kart/portails.js`) : anneaux violets lumineux. Les deux bouts de la route (village au sud, bout au nord-ouest de la carte) sont reliés ; cinq portails de bâtiments (porche des écuries, auvent est de la Dépendance-caves, perron nord du château, portail de la chapelle, porte du chenil) envoient vers un autre portail tiré au hasard. On ressort avec son élan, son « pouf ». Les portails des bâtiments sont éteints pendant une course en direct (le porche des écuries est sur la ligne de départ).
- **Plouf** : tomber dans l'eau renvoie maintenant vers un portail tiré au hasard (demande de Hugues).
- **Animaux** (`jeux/kart/animaux.js`) en formes simples, qui se promènent selon l'heure (mêmes positions chez tous les joueurs, sans réseau) : coq dans la cour de la Basse Cour, canard autour de la douve, cheval dans le champ au sud de l'allée ouest, vache dans le champ au sud du mur sud du château. On rebondit dessus ; ils sautent et crient (meuh fabriqué, faute d'enregistrement).

### v2.1.3 — 2026-11-19 (routes à la bonne largeur)
- **Routes trop larges** (remarque de Hugues) : la mesure sur la photo débordait sur les champs moissonnés, aussi gris que l'asphalte, jusqu'à la limite de 7,5 m. `routes_v1.py` écarte maintenant une bande plus large que la route IGN + 1,5 m et borne la largeur entre IGN − 0,5 m et IGN + 1 m : 5 à 6 m pour la route de Saint-Julien, 3 m pour les petites routes.

### v2.1.2 — 2026-11-19 (alignement exact à 90° des baies des tours rondes NO & SO)
- **Tours rondes NO et SO (`chateau.py`)** : `CAP_NO_NORD`, `CAP_NO_OUEST` et `CAP_SO_SUD` calculés directement depuis la normale exacte des façades (`-1,737`, `+2,976` et `+1,405 rad`, strictement à `90,0°` entre elles) — corrige le biais de `+18,6°` (`3,3 rad`) sur la colonne ouest de la tour NO et de `+7,1°` (`3,1 rad`) sur celle de la tour SO.
- **Synchronisation** : cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,65 Mo`) et `maquette-3d/index.html` (`v2.1.2`) mis à jour.

### v2.1.1 — 2026-11-19 (arbre trop bas au nord de l'allée des vaches)
- **Arbre `z293`** (rangée ajoutée par Hugues à l'est du nord de l'allée des vaches) : le LiDAR ne mesurait que 6,2 m, sa couronne de 4 m de rayon descendait au sol et cachait la vue ; hauteur fixée à 12,5 m, médiane des arbres voisins de la même rangée (`z290`, `z292`, `z296`).
- Jeu de kart : les bâtiments sans modèle Blender (grange du jardin, abris, maisons voisines) ont maintenant le même toit simple que dans la maquette.

### v2.1.0 — 2026-11-19 (lot complet des lucarnes nord, sud & tour octogonale en 3D détaillée)
- **Lucarnes de la façade sud (`fenetres.lucarne_sud`, `chateau.py`)** : refonte complète d'après les vues drone (`2026-hugues-drone-toits-sud-1`, `-octogonale-2`) et photos au sol (`sud-escalier-tourelle-octogonale`, `sud-vue-ensemble-hiver`) :
  - **Lucarne sud-ouest gauche (`epaule`)** : fronton carré plat à deux épaulements débordants (sans vase) et tympan triangulaire en creux, baie `2×4` carreaux blancs, recalée sur `(D, C)`.
  - **Lucarne sud-ouest droite & tour d'escalier (`redents_vitre`)** : deux épaulements carrés débordants + pignon triangulaire aigu à 4 paires de crochets/fleurs arrondis en ronde-bosse 3D (`fleur_crochet_3d`) + petit fleuron court, baie `2×4` carreaux blancs, recalées au nu de la façade / de l'égout.
  - **Grande lucarne gothique sud (`gothique`)** : allège passante avec console sous meneau, 2 petits amortissements d'angle bas arrondis (suppression des grandes aiguilles pointues), gâble en accolade à 3 paires de fleurs 3D et grand fleuron floral à 4 pétales, faîtage horizontal (`0°`).
- **Récapitulatif du lot `v2.1.0`** : intègre les grandes lucarnes nord hybrides (`v2.0.1`–`v2.0.2`), la lucarne passante de la tour octogonale + découpe mâchicoulis sud + flèche droite 80 % / effilée 20 % (`v2.0.3`–`v2.0.6`) et l'ensemble des lucarnes sud.
- **Synchronisation** : banc 3D (`elements-3d.html`), cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,75 Mo`, zéro artefact) et `maquette-3d/index.html` (`v2.1.0`) mis à jour.

### v2.0.7 — 2026-11-19 (routes : seulement celles tracées par Hugues, recalées jusqu'au village)
- **Sélection des routes** : l'IGN classe en « route » des allées privées du domaine (en gravier) ; `routes_v1.py` ne retient plus que les routes IGN proches d'un tracé de Hugues (type « route » de l'éditeur, à moins de 8 m). Plus d'asphalte dans l'enceinte au nord du château.
- **Tracé `z380` recalé jusqu'au village** : axes IGN téléchargés sur une zone élargie (`sources/donnees-publiques/bdtopo-troncon-de-route-elargi.geojson`, 61 tronçons) ; 17 morceaux, environ 3,5 km, recalés sur la photo dans l'emprise du terrain et sur l'axe IGN au-delà. Dans `zones.json`, le tracé d'origine est remplacé par les routes recalées ; il est gardé dans `plan-masse/routes-traces.json`.
- **Données** : 8 morceaux de route sur le terrain dans `donnees.js`.

### v2.0.6 — 2026-11-19 (flèche octogonale droite sur 80 % puis effilée sur les 20 % supérieurs)
- **Flèche de la tour octogonale (`chateau.py`)** : arête strictement droite sur les 80 % inférieurs (`t <= 0,80`), puis prise d'angle progressive en raccord C¹ sur les 20 % supérieurs (`0,92*t + 0,08*((t-0,80)/0,20)²`, sans inflexion) ; découpe sud `k < 5`.
- **Synchronisation** : cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,17 Mo`) et `maquette-3d/index.html` (`v2.0.6`) mis à jour.

### v2.0.5 — 2026-11-19 (zones de Hugues, routes recalées, portail, haie, ifs)
- **Zones de Hugues** (`plan-masse/zones.json`, export du 19 nov.) : couronnes de trois arbres de l'allée ouest réduites (`z211`, `z212`, `z213` : 5,9 → 3,3 m, 7,7 → 3,1 m, 11,7 → 4,1 m) ; nouveau type « route » et premier tracé de route (`z380`).
- **Routes** : nouveau `plan-masse/outils/routes_v1.py` — réseau IGN BD TOPO (« Route à 1 chaussée ») recalé sur la photo IGN 25 cm (bande d'asphalte cherchée tous les 2 m, largeur bornée autour de la valeur IGN) → `plan-masse/routes.geojson` ; `preparer_donnees.py` exporte `routes` (11 tronçons sur le terrain) et `bois` (8 contours) dans `donnees.js`, utilisés par le jeu de kart (asphalte rapide, herbe haute lente).
- **Portail de la Maison de la Grille** : le mur d'enceinte ouest (`z110`) est coupé au portail, ouverture calée sur la photo aérienne (z −45,6 à −38,5) ; le tronçon sud devient `z381`.
- **Haie IGN retirée** au nord du chemin nord-ouest, en travers du passage (`HAIES_IGN_RETIREES` dans `preparer_donnees.py`).
- **Synchronisation** : `zones_vers_site.py`, `geojson_vers_js.py`, `routes_v1.py`, `sols_v1.py`, `preparer_donnees.py`, `assembler.py`.

### v2.0.4 — 2026-11-19 (flèche octogonale effilée sans inflexion + alignement lucarne gothique sud)
- **Flèche de la tour octogonale (`chateau.py`)** : remplacement de l'ancien profil en S (`_prof_oc`) par une courbe strictement monotone (`0,75*t + 0,25*t³`, sans inflexion, droite à la base et s'effilant régulièrement jusqu'à l'épi de faîtage) ; ajustement de la découpe sud (`k < 6`).
- **Lucarne gothique sud (à l'ouest de la tour octogonale)** : projection et orientation recalées exactement sur la droite de la façade sud `(D, C)` (corrige le retrait de `13 cm` et l'inclinaison de `+1,85°` dus à `ES1`).
- **Synchronisation** : cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,17 Mo`) et `maquette-3d/index.html` (`v2.0.4`) mis à jour.

### v2.0.3 — 2026-11-19 (lucarne passante de la tour octogonale + mâchicoulis sud coupés)
- **Lucarne de la tour octogonale (`fenetres.lucarne_octogonale`)** : recalée sur les photos de détail (`2026-hugues-octogonale-machicoulis-detail`, `pavillon-sud-gargouille`, `drone-toits-sud-octogonale-2`) et la planche 2D `lucarne_octogonale.jpg` — baie `0,72 × 1,30 m` à menuiserie blanche `2×4` carreaux ajourés (suppression de la fausse traverse de pierre et des panneaux opaques), allège passante en pierre coupant la couronne de mâchicoulis, tympan lisse, bordure en accolade moulurée, 1 paire de crochets arrondis (`fleur_crochet_3d`), 2 amortissements d'angle arrondis bas (`+0,45 m`), fleuron trapu à 4 côtes (`+0,42 m`), petit toit à 2 pans courts à faîtage horizontal (`0°`).
- **Intégration mâchicoulis & flèche (`chateau.py`)** : interruption réelle des mâchicoulis sur la face sud de la tour octogonale (2 consoles + 1 arche trilobée de chaque côté de la lucarne) et découpe du pied du pan sud de la flèche octogonale (`toit_courbe(..., coupe=(7, 0.27, 0.73, 5))`).
- **Synchronisation** : banc 3D (`elements-3d.html`), cuisson Cycles (`chateau.glb` / `chateau-glb.js`, `17,18 Mo`, zéro artefact) et `maquette-3d/index.html` mis à jour.

### v2.0.2 — 2026-11-19 (fleurs décoratives et fleuron en ronde-bosse 3D sur lucarnes nord)
- **Fleurs/crochets arrondis en 3D** : remplacement des crochets extrudés à plat du bas-relief (`lucarne_nord_sculpture.json` allégé à `22,4 Ko`, `912` triangles pour le gâble, le tympan et l'écusson uniquement) par de vraies fleurs/crochets sculptés arrondis en ronde-bosse 3D (`fleur_crochet_3d` dans `fenetres.py`, centrés sur l'épaisseur du rampant) et ajout de 4 pétales en relief autour du fleuron sommital.
- **Synchronisation** : banc 3D (`elements-3d.html`), cuisson Cycles (`chateau.glb` / `chateau-glb.js`) et `maquette-3d/index.html` mis à jour.

### v2.0.1 — 2026-11-19 (grandes lucarnes nord hybrides)
- **Grandes lucarnes nord hybrides** : structure géométrique recalée sur [chateau-nord-face.jpg](sources/photos/chateau/chateau-nord-face.jpg) (`SCALE_Y = 1,07`, pilastres rectangulaires moulurés remplaçant les colonnettes rondes, petits pinacles 3D en ronde-bosse à `+0,70 m`, fleuron sommital tourné à `+2,21 m`, console sous meneau) + bas-relief étanche vectorisé depuis `lucarne-face.jpg` (`lucarne_nord_sculpture.json` : `47,2 Ko`, `1 872` triangles — gâble en accolade à 3 moulures concentriques, tympan, écusson sur console et 3 paires de crochets épaissis à `22,2 cm`).
- **Synchronisation** : banc 3D (`elements-3d.html`), cuisson Cycles (`chateau.glb` / `chateau-glb.js`, zéro artefact de normales) et `maquette-3d/index.html` mis à jour.

### v2.0.0 — 2026-11-19 (architecture détaillée du château)
- **Porte d'entrée nord hybride** : structure géométrique recalée sur la photo de face (`traverse 2,65 m`, `arc 3,33 m`, pilastres posés sur culots moulurés à mi-hauteur, gâbles triangulaires et pinacles à crochets) + frise sculptée vectorisée depuis la planche 2D (4 arcatures trilobées, accolade, écu, fleur de lys, lancettes des pilastres).
- **Détails sculptés du château** : mâchicoulis octogonaux (7 consoles à cavets, 6 arcs trilobés), balcon gothique sud ajouré, gargouille SE, souches de cheminées type A et B, baies des tours rondes à frontons, insertion des lucarnes nord.
- **Toit nord** : débord aligné exactement dans le plan du versant (suppression de la cassure entre les lucarnes).
- **Matières & cuisson** : correction des reflets noirs sur les fenêtres (remplissage du fond cuit).

### v1.0.0 — 2026-11-13 (volumétrie & domaine calés)
- Tous les bâtiments du domaine modélisés et recalés sur LiDAR HD, photos et nuages de points drone (Route 72 & Bebop 2) : château, chapelle, écuries & Maison du jardinier, Basse Cour (DXF), Maison de la Grille, Dépendance-caves, Chenil.
- Sols, pelouses, allées, étangs, ifs et 232 arbres mesurés au LiDAR HD, éditeur de zones (`plan-masse/zones.html`), navigation web & mobile fluide.
