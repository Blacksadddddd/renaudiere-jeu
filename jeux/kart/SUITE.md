# Jeu de kart — où on en est et la suite (19 nov. 2026)

## Fait
- Prototype jouable dans le navigateur (`jeux/kart/`), sur le terrain LiDAR et les bâtiments de la maquette,
  sans rien modifier dans `maquette-3d/`.
- Physique arcade : gravier plus rapide, herbe qui glisse, dérapage, sauts, plouf dans l'eau.
- Multijoueur (relais WebSocket dans `serveur.js`), noms, couleurs, chocs façon auto-tamponneuse.
- Téléphone : joystick progressif + bouton Déraper.
- **Réglages du 19 nov. (fin d'après-midi)** : boing plus discret ; temps du tour en grand (avec dernier et meilleur
  tour) ; la cloche de la chapelle sonne le top départ ; véhicule par défaut selon l'ordre d'arrivée sur le serveur
  (tondeuse John Deere, tracteur John Deere, tondeuse Kubota, tracteur Kubota, kart ; un choix déjà fait par le
  joueur est gardé) ; toits simples sur les bâtiments sans modèle Blender.
- **Arrivée de course : le P'tit Quinquin** (~5 s, `QUINQUIN` dans `bruitages.js`), d'après la partition « Thème n° 1 » de
  Hugues (2/4, do-sol-sol-sol ×2, do-sol-sol-fa, mi), joué une fois avec basse et batterie (Hugues : 5 s suffisent) ; musique de fond
  baissée pendant qu'il joue.
- **Routes** : largeur IGN (5 m / 3 m, au plus +1 m) ; la mesure sur la photo n'est gardée que si elle est plausible
  (les champs moissonnés sont aussi gris que l'asphalte et élargissaient les routes).
- **Véhicules au choix** (`vehicules.js`, 19 nov.) : kart, tondeuses autoportées et petits tracteurs John Deere et
  Kubota, logos peints sur le capot (demande de Hugues : « garde les logos »), conducteur à la couleur du joueur ;
  le choix est envoyé aux autres joueurs. Pas de modèle gratuit fidèle trouvé en ligne (les modèles des marques sont
  payants ou à usage éditorial) ; piste : le tracteur low-poly CC0 de Rubik Fish (itch.io) si on veut plus de détail.
  La conduite est la même pour tous (à différencier plus tard : tracteur lent mais lourd, tondeuse agile…).
- Partage : `serveur.js` ne sert qu'une liste blanche de fichiers ; tunnel Cloudflare
  (`"C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --no-autoupdate --url http://localhost:8090`).
  loca.lt est trop instable (erreurs 502, jeu bloqué au chargement sur téléphone).
- Capacité mesurée : 8 joueurs sans souci, ~16 sur une fibre ; chaque arrivée télécharge 17,5 Mo depuis le PC.
- **Circuit « Grand tour du parc »** (`circuit.js`, 50 portes, départ dans la cour côté est vers le nord) :
  rond-point (passage étroit entre les murets), grande allée nord, virage du haut, allée ouest, bretelle
  sud-ouest, épingle sur l'allée est-ouest, puis **le tour du château par derrière** (allée ouest, chemin entre
  les ifs au sud, épingle au pied du jardin, remontée à l'est du château, entrée dans la cour entre les petits ifs et le
  massif rond, qu'on contourne par l'ouest avant de repartir vers la ligne devant les écuries).
  Tracé derrière le château puis par la gauche du massif demandés par Hugues le 19 nov. ; pilote automatique
  (qui freine dans les virages) : un tour en 40 à 41 s sans choc. Le record de 29,36 s date du premier tracé. Portes à banderole (la suivante en jaune), flèche de guidage,
  touche R = retour à la dernière porte.
  - Contre la montre : passer sous l'arche lance le chrono ; chaque tour complet part au classement.
  - Course en direct : bouton « Lancer une course » (ou L) ; tous les joueurs connectés vont sur la grille,
    décompte 5 s, 3 tours, classement en direct, résultats ; les retardataires ont 60 s après le premier.
  - Classement des meilleurs tours (un temps par nom, 20 max) gardé par le serveur dans `prive/kart-records.json`.

- **Portails et animaux (v2.2.0, 19 nov.)** : `portails.js` (bouts de route reliés, 5 portails de bâtiments vers un
  portail au hasard, plouf vers un portail au hasard, portails des bâtiments éteints en course en direct) ; `animaux.js`
  (coq, canard, cheval, vache qui se promènent selon l'heure, crient quand on les bouscule). À confirmer par Hugues :
  « haut vent de la basse cour » = auvent est de la Dépendance-caves. Canard pas encore vu à l'écran.

- **Peaux de banane (v2.3.0, 19 nov.)** : boîtes « ? » sur le circuit, E / bouton 🍌 pour poser, tête-à-queue,
  partagées par le serveur. Suite prévue : la châtaigne à lancer (rebondit sur les murs), puis tirage au hasard
  des objets (plus de châtaignes pour les derniers, façon Mario Kart).

- **Course aux portails, pause au retour, sortie après 1 min sans porte (v2.9.0, 19 nov.)** : `minijeu.js`
  (premier à 10 portails, touche P), `circuit.js` (`pauseRetour` 0,5 s, `sansPorte` 60 s), messages serveur
  `lancer-chasse` / `portail` / `abandon`. Le serveur en ligne (port 8090) doit être relancé pour le mini-jeu.

- **Performances (v2.15.0, 20 nov.)**, à qualité égale (images comparées pixel par pixel), pour garder de la marge
  avant d'ajouter des détails :
  - *Téléchargement* : `serveur.js` compresse (Brotli) et laisse le navigateur garder ce qu'il a déjà (ETag).
    Première visite 19 Mo → ~5,1 Mo pour modèles et données ; visites suivantes ~11 Ko (tout répond « 304 »).
  - *Carte graphique / processeur* : `monde.js` (`fusionnerParMatiere`) regroupe les ~1 900 petits objets des modèles
    Blender par matière et par case de 30 m ; `circuit.js` dessine les 50 portes en 4 commandes au lieu de 250.
    Appels de dessin au départ : ~2 640 → ~850 par image ; mêmes triangles, image identique.
    Pour comparer : `?sansfusion` dans l'adresse désactive la fusion des bâtiments.
  - *Latence* (`reseau.js`) : envois vraiment à 20/s (la condition « > 50 ms » n'en faisait que ~17, irréguliers),
    heure d'envoi jointe à chaque état, retard d'affichage ajusté à la connexion (au lieu de 100 ms fixes),
    trajectoire prolongée si un état tarde, rien de renvoyé pour un kart arrêté. Mesuré en simulation (horloge
    virtuelle, mêmes conditions) : un autre joueur est vu avec 72 ms de retard au lieu de 105 en local, 117 au lieu
    de 160 via un tunnel irrégulier (± 40 ms), et sans aucun des 61 à-coups de l'ancienne version.
  - *Essayé et abandonné (20 nov.)* : alléger `chateau.glb` avec gltf-transform (Meshopt). Il aurait pesé 3,1 Mo au
    lieu de 4,4 Mo compressé (les 2,6 Mo de photos de texture ne bougent pas), mais arrondir les positions, même au
    plus fin (16 bits, ~0,6 mm), fait disparaître les lames des persiennes : elles sont à une fraction de millimètre
    devant le volet. Perte visible, donc non. Ne pas « souder » les sommets non plus (même effet).
  - Le serveur en ligne (port 8090) doit être relancé pour profiter de la compression.

## Suite — jeux
0. **Joueurs plus rebondissants entre eux** (Hugues, 20 nov., prochaine étape) : chocs plus francs et plus amusants.
   Pistes : régler `CHOC` dans `reseau.js` (rebond, poussée minimale) ; tester les chocs sur la position *prédite*
   de l'autre kart (position affichée + vitesse × retard d'affichage) pour qu'ils tombent au bon moment malgré la
   latence ; éviter que les deux joueurs rebondissent deux fois ou pas du tout.
1. ~~Mini circuit~~ : fait (voir plus haut). Pistes : d'autres tracés (petit tour de la cour), choix du nombre de tours.
2. **Mini jeu de tir** : les joueurs apparaissent et se tirent dessus avec des balles simplifiées.
3. **Son** (en cours, 19 nov.) : bruitages fabriqués et code des lieux sonores faits ; page `ecoute.html`.
   Reste : télécharger les fichiers listés dans `sons/SOURCES.md` (BigSoundBank refuse les téléchargements
   automatiques, Wikimedia Commons limitait les requêtes) — fait le 19 nov. par Hugues, sauf les 3 chocs ; mélodie du P'tit Quinquin à l'arrivée, façon jeu vidéo
   (lecteur prêt : `melodie()` dans `bruitages.js`, il manque les notes).
4. **Mode spectateur « abeille »** (idée de Hugues) : se promener librement comme une abeille, avec une petite
   abeille à l'écran qui bouge et tourne avec nous ; musique : Le Printemps de Vivaldi.
5. **Animaux sur la carte** (canards, cheval, chien, âne, coq, abeilles) qui crient quand on les bouscule.
6. Moines près de la chapelle : pas le son d'Age of Empires (protégé) ; un chant grégorien sous licence libre, ou
   un « wololo » enregistré par la famille.

## Suite — décor (dans la maquette, profite aussi au jeu)
4. Réparer les murs d'enceinte et **ouvrir la porte du portail**.
5. **Routes en asphalte** au bout de l'allée, pour aller vers le village.
   **Surfaces du jeu (faites le 19 nov., maquette v2.0.5)** : asphalte (jusqu'à ~99 km/h) sur les routes,
   herbe haute (~32 km/h) dans les bois. Pas d'agrandissement du terrain (Hugues, 19 nov.). Routes = seulement celles que Hugues trace (même grossièrement) dans l'éditeur de zones, recalées sur l'axe IGN et la photo aérienne par
   `plan-masse/outils/routes_v1.py` (méthode générale, toutes les routes goudronnées de la carte) ; bois = bois de
   l'éditeur de zones et forêts IGN. Le tracé de route de Hugues (`z380`) sert de contrôle : il part vers le
   village jusqu'à ~1,2 km, bien au-delà du terrain LiDAR et de la photo (environ 580 × 690 m).
   **Suite pour aller au village** : agrandir le terrain (LiDAR HD et photo IGN de la zone, téléchargements
   publics), télécharger les tronçons IGN au-delà (Géoplateforme, Licence Ouverte), relancer `routes_v1.py`.
6. Améliorer la **grange à bois**.
7. Refaire les **buis ronds** et les **arbres autour de la maison**, au bon endroit et à la bonne taille.
   Arbres du jeu : mêmes données que la maquette (`donnees.js` → `arbres` : x, z, hauteur LiDAR, rayon de couronne,
   sorte). Le jeu ne change que le dessin (une seule boule, cône ou demi-sphère par arbre, dans `monde.js`) pour
   rester fluide. Corriger un arbre (place, taille, sorte) : dans l'éditeur de zones (`plan-masse/zones.html`),
   puis régénérer `donnees.js` ; la maquette et le jeu suivent tous les deux.
8. Bien replacer toutes les **zones de chemins / gravier**.

## Idées pour rendre le jeu fun (discussion de Hugues avec son frère, 19 nov. 2026)
Objectif de Hugues : des mini-jeux pour faire rire la famille. Mario Kart marche grâce au **chaos**
(la carapace bleue permet une remontada rapide) : s'en inspirer, comme des batailles de Mario Kart.

**Modes de jeu**
- Circuits avec **classement des temps** (leaderboard) + **courses en direct**.
- Une arme pour se tirer dessus.
- Plus tard : une carte façon *Rome Total War* ; un jeu de tir où l'on se balade librement façon *Far Cry*.
- Penser la difficulté et la profondeur de jeu (un proche y a beaucoup réfléchi : lui demander).

**« Fantaisie topologique » (idées du frère)**
1. Changer de taille selon le lieu (dans le château on devient minuscule) — suppose l'intérieur du château, pas encore modélisé.
2. Ajouter de la **courbure** à l'univers — à préciser avec lui (Hugues a posé la question).
3. **Recoller des bords / portails** : on entre dans le château et on ressort par la cheminée ; on plonge dans
   l'étang et on ressort par la piscine (aujourd'hui, tomber à l'eau ramène juste sur le bord). Variante :
   des portails aléatoires, pour créer du chaos.

**Ambiance**
- Une **bande-son** (en plus des bruitages) ; cacher des **easter eggs** sur la carte.

**Créer et modifier le monde**
- Laisser les joueurs construire, façon *Minecraft*.
- Modifications en direct, ou par sessions de 20 minutes qui s'effacent ensuite : laisser des traces / dessiner,
  planter des arbres, en couper d'autres.
- Motiver les cousins à venir modifier des détails dans le dépôt.

**Partage**
- Hugues veut envoyer le lien à des proches le 19/11 dans la journée : relancer d'abord le serveur et le tunnel
  (l'adresse change à chaque lancement).
- À savoir : quand le tunnel est coupé, une page déjà ouverte continue de marcher car tout est en mémoire
  (17,5 Mo mesurés, pas « quelques mégas »), mais seul, sans multijoueur ; un rechargement de la page échoue.

## À savoir
- Les réglages de conduite sont en haut de `kart.js` (`REGLAGES`, `SOLS`), ceux des chocs en haut de `reseau.js` (`CHOC`).
- Pour tester sans couper une partie en cours : lancer un second serveur (`node jeux/kart/serveur.js 8091`).
- `jeu.simuler(secondes, commandes)` dans la console fait rouler le kart même onglet caché (tests).
  `commandes` peut être une fonction appelée à chaque pas (pilote automatique) ; `jeu.lancerCourse()` lance une course.
- Le tracé du circuit (portes, ligne, nombre de tours) est en haut de `circuit.js` (`CIRCUIT`).

## Suivre les versions de la maquette (VERSIONS.md, maquette-3d/VERSION)
Le jeu ne copie rien : il lit `maquette-3d/donnees.js` et les `.glb` tels quels, et affiche la version de la carte
(« Carte de la maquette vX.Y.Z », en bas de l'aide). Une nouvelle version de la maquette arrive donc dans le jeu
au prochain rechargement de la page (relancer `serveur.js` n'est utile que si le code du serveur a changé).
- Suivent tout seuls : terrain, bâtiments, murs, haies, arbres, eaux, allées en gravier, et les lieux sonores
  (écuries, chenil, grange, étangs retrouvés par leur nom dans `donnees.js`).
- À vérifier après une version qui touche les allées ou le relief : les portes du circuit (`CIRCUIT` dans `circuit.js`,
  coordonnées écrites à la main) et la zone « jardin » de la musique (`musiqueDuLieu` dans `son.js`).
  Test rapide : pilote automatique, voir `jeu.simuler` plus bas.
- Si un bâtiment change de nom dans la maquette, mettre à jour `LIEUX` dans `son.js`.
