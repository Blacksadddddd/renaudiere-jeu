# Prompt pour Mistral Large 4 : refaire les designs 3D du jeu de kart

> À coller dans une nouvelle session qui a accès au dépôt `renaudiere-3d` (dossier `jeux/kart/`).
> Rédigé le 19 nov. 2026, état du jeu : maquette `v2.10.0`.

---

Tu travailles sur un petit jeu de kart multijoueur en navigateur, fait en **Three.js** (modules ES, sans outil de
compilation), dans le dossier `jeux/kart/` du dépôt `renaudiere-3d`. La carte est un vrai domaine (un château, son parc, ses
dépendances). Tous les objets du jeu sont **dessinés dans le code** avec des formes simples (boîtes, boules,
cylindres, cônes) : il n'y a aucun modèle 3D ni aucune image externe, à part les bâtiments (fichiers GLB).

**Ta mission :** rendre ces designs plus beaux et plus reconnaissables, **sans changer le comportement du jeu**.

## Règles à respecter (obligatoires)

1. **Ne touche qu'au dessin.** Ne modifie pas les vitesses, rayons de collision, promenades, sons, règles ni
   réseau. Chaque fonction de dessin doit garder sa signature et renvoyer le même genre d'objet (voir la liste).
2. **Repères :** 1 unité = 1 mètre. L'avant de chaque animal, véhicule et objet est vers **+z**, le haut vers +y. Le sol
   est à y = 0 dans le repère de l'objet.
3. **Animations existantes :** les animaux ont des `pattes` (des pivots `THREE.Group` placés à la hanche, que le jeu fait
   tourner autour de x), et l'abeille a des `ailes` (des pivots tournés autour de z). Garde ces pivots, au même
   endroit et dans le même ordre (avant gauche, avant droite, arrière gauche, arrière droite).
4. **Matériaux :** `THREE.MeshStandardMaterial` avec des couleurs unies. Pas de textures téléchargées ; une texture
   dessinée dans un `<canvas>` est permise (comme le damier de l'arche ou le logo des tracteurs). Mets
   `castShadow` sur les pièces quand le paramètre `ombres` (ou `o`) est vrai.
5. **Performance :** le jeu tourne aussi sur téléphone. Vise **moins de 40 pièces et moins de 3 000 triangles par
   objet**, avec des sphères à 12 × 8 segments au plus. Réutilise les géométries et les matériaux quand c'est possible.
6. **Style :** low-poly propre et lisible, couleurs franches, silhouettes reconnaissables de loin (la caméra suit le
   kart à environ 4 m). Pas de reproduction de personnages ou d'éléments d'un jeu existant.
7. **Marques :** les tondeuses et tracteurs portent des logos John Deere et Kubota déjà dessinés dans `vehicules.js`
   (fonction `logo`). Garde l'idée (couleurs vert/jaune et orange) mais ne cherche pas à recopier un logo officiel au
   pixel près.
8. Commente en **français** comme le reste du code. Ne crée pas de nouvelle dépendance.
9. **Vérifie** chaque design en lançant `node jeux/kart/serveur.js 8091`, puis en ouvrant `http://localhost:8091/`.
   La console `window.jeu` permet de placer le kart (`jeu.kart.reinitialiser(x, z, cap)`) et de dessiner une image
   (`jeu.simuler(0.1)`). Fais une capture avant et après pour chaque objet.
10. Livre un commit par famille (animaux, véhicules, objets, fruits, décor du circuit), avec un message clair, et ajoute
    une ligne par famille dans `VERSIONS.md` (nouvelle version correctif, voir la convention en tête du fichier).

## Les designs à faire

### A. Animaux — `jeux/kart/animaux.js`
Chaque fonction reçoit `o` (ombres) et renvoie `{ g, pattes, rayon, vitesse, pas, amplitude, ... }`. Ne change que `g`
et les pivots `pattes`/`ailes`. **Garde `rayon`, `vitesse`, `pas`, `amplitude`, `diagonale` et `dandine` tels quels.**

1. **Coq** (`coq`) — coq gaulois roux, queue noire en panache vert-bleu, crête et
   barbillons rouges, pattes jaunes.
2. **Canard colvert** (`canard`) — tête vert bouteille, collier blanc, bec jaune-orange, corps gris-brun, miroir bleu sur l'aile.
3. **Cheval** (`cheval`) — cheval de selle bai (le deuxième est plus sombre : `robe` remplace la couleur `0x6b3f22`,
   **garde cette couleur pour le corps** pour que ce remplacement marche). Encolure, tête, crinière, queue, sabots.
4. **Âne** (`ane`) — âne gris, ventre et museau clairs, grandes oreilles, croix sombre sur le dos.
5. **Vache** (`vache`) — Prim'Holstein (pie noire), cornes courtes, pis rose, queue avec un toupet.
6. **Abeille géante** (`abeille`) — environ 0,8 m de long, « taille d'un gros oiseau » : abdomen rayé jaune et noir, thorax
   velu brun, tête noire, gros yeux, antennes, **4 ailes translucides sur pivots** (`ailes`, `pivot.userData.cote` = −1 ou 1).
   Elle vole : pas de pattes qui marchent (petites pattes repliées permises).
7. **Ragondin** (`ragondin`) — gros rongeur brun d'environ 0,6 m sans la queue, **grandes incisives orange** bien
   visibles, moustaches, petites oreilles, longue queue de rat rose-gris, pattes arrière palmées.

### B. Véhicules — `jeux/kart/vehicules.js`, fonction `creerVehicule(type, couleur)`
Elle renvoie un `THREE.Group` avec `roues` (liste de `{ pivot, axe, avant, rayon }`), `caisse` (le matériau dont la
couleur est celle du joueur) et le pilote. **Garde ces propriétés** : le jeu fait tourner `axe` et braquer `pivot`.
Garde aussi les tailles actuelles, pour que les collisions restent justes.
8. **Kart** — kart de loisir avec un châssis tubulaire, un pare-chocs, un siège baquet, un volant et un pilote casqué.
9. **Tondeuse John Deere** et 10. **Tondeuse Kubota** — tondeuses autoportées (capot, siège, plateau de coupe sous le
   châssis), aux couleurs de chaque marque.
11. **Tracteur John Deere** et 12. **Tracteur Kubota** — petits tracteurs agricoles modernes (grandes roues arrière,
    cabine ou arceau, échappement vertical).
13. **Tracteur Ford des années 60** (`taille: 1.2`) — tracteur ancien gris et rouge, capot arrondi, garde-boue ronds,
    échappement, siège en tôle.

### C. Objets des boîtes « ? » — `jeux/kart/cadeaux.js`
14. **Boîte « ? »** (`textureBoite` et le cube) — cube translucide qui tourne, point d'interrogation lisible.
15. **Peau de banane** (`geoBanane`) — peau ouverte en étoile, posée au sol.
16. **Noix** (`dessinProjectile('noix')`) — coque beige ridée, avec l'arête entre les deux moitiés (déjà amélioré en
    v2.8.4 : à peaufiner seulement).
17. **Marron** (`dessinProjectile('marron')`) — marron brillant brun-rouge avec sa tache claire (le projectile à tête chercheuse).
18. **Châtaigne** (`dessinProjectile('chataigne')`) — bogue verte piquante qui laisse voir la châtaigne ; elle est **bleue**
    dans le jeu (objet du dernier), garde un bleu bien visible.
19. **Champignon** (turbo) — cèpe ou champignon rouge à pois blancs, au choix ; c'est une icône 🍄 aujourd'hui : propose
    un petit modèle 3D si tu le juges utile, **sans changer l'effet** (`k.turbo()`).

### D. Fruits (points de vie) — `jeux/kart/fruits.js`, fonction `dessin(sorte, ombres)`
Ils sont volontairement un peu plus gros que nature pour être vus depuis le kart ; garde à peu près ces tailles.
20. **Pomme** — pomme rouge (rayon ~0,16 m) avec queue et feuille.
21. **Poire** — poire jaune-vert (~0,45 m de haut) avec queue.
22. **Framboisier** — petit buisson (~0,6 m) avec des framboises rouges bien visibles.

### E. Décor du jeu
23. **Portails** (`portails.js`, `textureSpirale` et le voile) — spirale lumineuse violette qui tourne ; garde le cercle
    sans anneau autour (choix du propriétaire).
24. **Circuit** (`circuit.js`, méthode `construire`) — arche de départ à damier, portes à deux piquets avec banderole
    (celle de la prochaine porte devient jaune : garde `matSuivante`), flèche de guidage au-dessus du kart.
25. **Cœurs des points de vie** (`index.html`, `#vie`, et `vie.js`, méthode `afficher`) — aujourd'hui des caractères ❤.
    Tu peux proposer de petits cœurs en CSS ou en SVG en ligne (pleins rouges, vides gris), lisibles sur téléphone.

## À rendre
- Le code modifié, en commits séparés par famille (A à E).
- Pour chaque design, une capture avant et après, et une phrase sur ce qui a changé.
- La liste de ce que tu n'as pas pu faire, ou de ce qui demande l'avis du propriétaire.
