# Projet : La Renaudière en 3D

## Objectif

Créer une visualisation 3D navigable de la propriété de La Renaudière
(72240 Bernay-Neuvy-en-Champagne, Sarthe) : château, chapelle, communs,
Basse Cour, Maison de la Grille, parc, jardins, étangs.

**Étape 1 (en cours) : la volumétrie.** Des volumes justes en proportions,
et une promenade simple à pied dans le parc et autour des bâtiments.
L'intérieur viendra plus tard, pièce par pièce.

## Qui je suis et comment travailler avec moi

- Je suis Laure, gérante de la SCI de la Renaudière, propriétaire du lieu.
- J'ai été informaticienne en développement logiciel il y a 30 ans. Je ne suis
  plus développeuse et je débute avec Claude Code.
- Réponds-moi en français.
- Avance pas à pas et explique *pourquoi* chaque étape est nécessaire.
- Préfère des solutions simples et faciles à maintenir à des solutions
  sophistiquées.
- Avant d'installer un outil ou de changer l'organisation des fichiers,
  dis-moi ce que tu vas faire.
- Le résultat doit pouvoir s'ouvrir dans un navigateur, idéalement aussi sur
  téléphone.

## Le site (d'après le texte de visite guidée)

Bâtiments (adresses route de Saint-Julien) :
- **Château**, n° 1175. Manoir reconstruit vers 1540 : corps de logis,
  pavillon est, tour d'escalier au sud. Rénové en 1830-1842 par l'architecte
  Delarue : deux tours rondes à l'ouest, une tour octogonale, nouvelles
  fenêtres, fausses meurtrières, gargouille, faux mâchicoulis. Douve réduite
  au XVIIe siècle. Inscrit ISMH en 1991 (façades, toiture, chapelle).
- **Chapelle** néo-romane, 1840, dédiée à saint Louis et saint René. Cloche
  Bollée. Vitraux de l'école du Mans.
- **Communs**, 1840 : écurie, sellerie, garage à voitures. Enduit coloré
  par le sable rouge local (pierre de roussard).
- **Basse Cour**, n° 1173 : longère du XVe siècle, four à pain.
- **Maison de la Grille**, n° 1171.
- **Parc** arboré clos de murs, **étangs** alimentés par des sources,
  **potager** avec arbres fruitiers.

Les orientations (ouest, sud, est) et la liste des bâtiments sont à
confirmer par Laure au début du travail.

## Sources disponibles

À ranger dans `sources/` au fur et à mesure :
- `sources/plans/` : plans, dont le PowerPoint « Schémas Renaudière », qui
  contient un plan schématique par étage du château (5 niveaux).
- `sources/photos/` : photos extérieures et intérieures.
- `sources/textes/` : texte de visite guidée, notes.
- Le carnet technique publié contient aussi des plans des 5 étages :
  https://claude.ai/code/artifact/4eace350-d2eb-4717-8d34-fc33965a2e58

Sources publiques à exploiter :
- le cadastre (cadastre.gouv.fr) pour l'emprise au sol des bâtiments ;
- Géoportail / IGN pour les vues aériennes, le relief et, si la zone est
  couverte, les données LiDAR HD, qui donnent les hauteurs des bâtiments et
  des arbres.

Google Maps et Street View servent seulement de référence visuelle. On
n'extrait pas leurs données 3D, car leurs conditions d'utilisation
l'interdisent.

## Confidentialité

Ce dépôt reste **privé**. Les plans et les photos montrent une habitation
familiale. On n'y met ni données financières ni données personnelles des
associés de la SCI.

Les cartouches de certains plans portent des noms. Cela ne pose pas de problème
tant que le dépôt reste privé, mais **il faudra les masquer avant tout partage
du résultat**, y compris dans l'historique du dépôt.

## Pages à garder à jour (à faire par Claude, sans attendre qu'on le demande)

Les pages s'ouvrent d'un double-clic (sans serveur) : elles contiennent une copie des données.
Après toute modification, Claude relance lui-même la recopie :
- `maquette-3d/blender/*.glb` modifié → `py maquette-3d/outils/glb_vers_js.py`
- `prive/rendu/test-fenetre/plans-2d/donnees.json`, `maquette-3d/elevations/photos-calage.json`
  modifié → `py prive/rendu/test-fenetre/plans-2d/integrer_donnees.py`
- `maquette-3d/blender/fenetres.py` modifié → régénérer le banc
  (`blender --background --python maquette-3d/blender/fenetres.py -- prive/rendu/test-fenetre`)
  puis réintégrer `elements.glb` dans `prive/rendu/test-fenetre/elements-3d.html` (constante `b64`).

## Numérotation des versions (obligatoire)

La maquette 3D est versionnée en `MAJEUR.MINEUR.CORRECTIF` dans `maquette-3d/VERSION` et documentée dans `VERSIONS.md` :
- **Petite modification / retouche / correctif** → incrémenter le 3e chiffre (`2.0.0` → `2.0.1`, `2.0.2`…).
- **Nouveau lot de détails ou fonctionnalité validée** → incrémenter le 2e chiffre (`2.0.x` → `2.1.0`).
- **Changement de cap majeur** (ex. intérieurs) → incrémenter le 1er chiffre (`2.x.x` → `3.0.0`).
- À chaque incrément : mettre à jour `maquette-3d/VERSION`, ajouter une entrée dans `VERSIONS.md`, relancer `py maquette-3d/outils/assembler.py` (qui met à jour le titre de `maquette-3d/index.html`) et poser le tag Git `vX.Y.Z` sur le commit correspondant.
