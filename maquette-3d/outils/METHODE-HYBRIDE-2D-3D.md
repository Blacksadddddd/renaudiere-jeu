# Méthode hybride 2D → 3D pour les détails sculptés du château

*Validée le 19 nov. 2026 sur la porte d'entrée nord (`v2.0.0`, commit `6b7c969`). Réutilisable pour les lucarnes, frontons, balcons, chambranles sculptés, etc.*

---

## Principe général : ne pas tout vectoriser, hybrider !

Transformer une planche 2D entière en prismes extrudés (`vectoriser_planche.py` → `relief_planche.py`) donne vite ~45 000 triangles, des « miettes » là où le lavis d'ombre coupe les moulures, et des volumes plats sur des éléments qui sont en réalité en ronde-bosse (culots, pinacles, colonnes).

L'**approche hybride** sépare proprement les deux familles :
1. **En procédural Blender (`maquette-3d/blender/fenetres.py`)** : toute la **structure géométrique** (ouvertures, voussures cintrées, corniches, marches, vantaux/vitres/petits bois droits, culots tournés par `revolution()`, corps pyramidaux des pinacles, crochets 3D).
2. **En bas-relief 2,5D vectorisé (JSON léger chargé par `fenetres.py`)** : uniquement les **sculptures plates ou gravées/évidées** impossibles à approcher proprement en boîtes (arcatures trilobées, accolades, lancettes aveugles, écus, frontons sculptés, tympans, réseaux gothiques).

Résultat mesuré sur la porte nord : **~2 350 triangles (`59,7 Ko` JSON)** au lieu de `46 613` triangles, tout en gardant exactement le tracé de la planche 2D validée.

---

## Les 6 étapes reproductibles

### 1. Partir d'une planche 2D validée + vectorisation de face
- Produire / valider la planche 2D de face (`plans-2d/dessins-ia/<cle>-face.jpg`) et de profil (`<cle>-profil.jpg`) avec Hugues avant toute 3D.
- Lancer `py maquette-3d/outils/vectoriser_planche.py <cle>` : sort `prive/rendu/test-fenetre/vecto/<cle>-face.json` (polygones fermés en mètres, symétrie gauche-droite imposée) et `<cle>-face-zones.png`.

### 2. Contrôle métrique obligatoire sur une vraie photo de face (jamais aveugle !)
- Une planche IA, même calée sur une cote horizontale (ex. largeur baie `1,46 m`), présente souvent un tassement ou étirement vertical uniforme de 5–10 %.
- **Toujours mesurer 4 à 6 repères verticaux sur une photo de face** (`chateau-nord-face.jpg`, `2026-hugues-nord-face-printemps.webp`, etc.) et calculer le facteur `SCALE_Y = H_photo / H_planche`.
  - Exemple porte nord : `SCALE_Y = 1,0605` (+6,1 %) a ramené tous les étages (culots, traverse, arc, voussures, frise, corniche, pinacles) à ±2–6 cm de la photo.
- **Ne pas automatiser la lecture des profondeurs depuis la coupe de profil par hauteur $y$** : à une même hauteur $y$, plusieurs plans se superposent. Lire les 5–8 cotes de profondeur clés sur `<cle>-profil.jpg` et les affecter par famille de zones dans le script d'extraction.

### 3. Sélectionner uniquement les zones de bas-relief (et ignorer le bruit)
- Afficher les IDs des zones sur une image de contrôle et lister uniquement les zones sculptées utiles (typiquement 20 à 50 zones par détail).
- **Ne jamais déduire une profondeur de la couleur d'ombre (lavis bleu)** de l'aquarelle : les ombres peintes ne sont pas des creux géométriques.
- Simplifier chaque contour avec `cv2.approxPolyDP(..., eps_m)` (`eps_m = 0,006` à `0,008 m` pour les grands motifs, `0,004 m` pour les petits reliefs) pour diviser le poids par 4 sans perte visible.
- Pour les très petits motifs bruités par l'aquarelle (ex. fleur de lys sur l'écu), ignorer les trous bruités de la zone support et modéliser le petit motif proprement en `pierre.lames()`.

### 4. Générer un solide fermé étanche (CRITIQUE pour le bake Cycles)
**Piège rencontré et corrigé le 19 nov. 2026** : si on exporte des triangles isolés sans face arrière ou avec des sommets dupliqués, `bmesh.ops.recalc_face_normals()` + `smart_project` + cuisson Cycles dans `chateau.py` produisent des **facettes noires / grises cassées** sur la maquette (invisibles dans le banc `elements-3d.html` non cuit !).

Règles impératives dans le script d'extraction (voir modèle `maquette-3d/outils/extraire_sculpture_porte_nord.py`) :
1. Orienter chaque anneau 2D : extérieur en **CCW** (aire signée positive), trous en **CW** (aire signée négative).
2. Trianguler la face avant avec `mapbox_earcut`, vérifier que chaque triangle avant est CCW (`cross > 0`), et créer la **face arrière** avec les mêmes sommets inversés (`[a, c, b]`).
3. Souder les **parois latérales** entre les sommets avant et arrière partagés (`z_av` → `z_ar`).
4. Dans `fenetres.py`, créer les sommets **une seule fois** dans `pierre.bm.verts.new(...)` et construire les faces à partir de ces références (ne pas passer par `pierre.face()` qui duplique 3 sommets par triangle).

### 5. Assembler avec la structure procédurale + vérifier les découpes de mur
- Recaler la structure procédurale dans `fenetres.py` sur les cotes mesurées de la photo.
- **Vérifier aussi la découpe du mur (`coupes[...]`) dans `chateau.py`** : si la hauteur d'une baie change, mettre à jour la découpe correspondante dans `chateau.py` pour éviter qu'un trou ou un pan de mur ne dépasse.

### 6. Validation en deux temps + versionnage
1. **Banc 3D rapide** (`blender -b -P maquette-3d/blender/fenetres.py -- prive/rendu/test-fenetre`) + réintégration de `elements.glb` dans `elements-3d.html` → contrôle visuel face et 3/4.
2. **Cuisson maquette complète** (`blender -b -P maquette-3d/blender/chateau.py -- prive/rendu/test-fenetre --cuire maquette-3d/blender/chateau.glb`) + `py maquette-3d/outils/glb_vers_js.py` → **toujours vérifier dans `maquette-3d/index.html`** après cuisson Cycles (pour attraper d'éventuels défauts de normales ou d'UV invisibles sur le banc).
3. Incrémenter `maquette-3d/VERSION`, noter l'entrée dans `VERSIONS.md`, relancer `py maquette-3d/outils/assembler.py`, commiter et poser le tag Git `vX.Y.Z`.
