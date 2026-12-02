# Documents à rassembler

Liste à cocher : remplacez `[ ]` par `[x]` quand c'est fait. Les priorités
suivent l'étape 1 du projet (volumétrie extérieure et promenade dans le parc).

## Priorité 1 — pour les volumes

### Je (Claude) peux les récupérer moi-même

- [ ] Cadastre actuel en format numérique (contours exacts des bâtiments), sur cadastre.gouv.fr ou data.gouv.fr
- [ ] Vue aérienne (orthophoto) IGN du domaine
- [ ] Relief du terrain (IGN, RGE ALTI)
- [ ] LiDAR HD de l'IGN, si la commune est couverte : hauteurs des toits et des arbres
- [ ] Fiche de la base Mérimée (inscription ISMH de 1991)
- [ ] Photos aériennes anciennes (« Remonter le temps », IGN)

### À chercher dans les archives de la famille ou de la SCI

- [ ] Plans d'architecte ou de géomètre **du château** (travaux, toiture, ravalement)
- [ ] Plans des **communs** et de la **chapelle**
- [ ] Plans de la **Maison de la Grille**
- [ ] Dossier de protection ISMH de 1991 (DRAC Pays de la Loire), qui contient souvent des plans et des photos
- [ ] Diagnostics immobiliers ou plans d'assurance avec des plans (seulement les pages de plans)
- [ ] Plan ou croquis du parc : allées, murs, étangs, potager, grands arbres

### À mesurer sur place (un télémètre laser suffit)

- [ ] Longueur et largeur extérieures : château, chapelle, communs, Maison de la Grille
- [ ] Hauteur à la gouttière et au faîtage de chaque bâtiment (à défaut : nombre de niveaux)
- [ ] Diamètre des deux tours rondes et de la tour octogonale

## Priorité 2 — photos extérieures

Pour chaque bâtiment : chaque façade **de face et en entier**, chaque angle
**à 45°**, et les toits. Si possible avec une personne dans l'image pour
l'échelle. Nommer les fichiers ainsi : `chateau-facade-sud.jpg`,
`chapelle-angle-nord-ouest.jpg`…

- [ ] Château : façades nord, sud, est, ouest + angles + tours
- [ ] Chapelle
- [ ] Communs
- [ ] Basse Cour : façades actuelles (on a déjà les photos de 2015)
- [ ] Maison de la Grille et la grille d'entrée
- [ ] Murs d'enceinte, portails
- [ ] Douve et étangs
- [ ] Potager, allées, arbres remarquables
- [ ] Photos de drone, si quelqu'un en a
- [ ] Fichiers d'origine des vues aériennes de l'album Blurb (pages 3, 5, 6, 65, 84)

Déjà fait le 5 novembre 2026 : 66 photos extérieures tirées du dossier
« selection Renaudière » et de l'album Blurb (voir `INVENTAIRE.md`).

## Prochaine étape technique — pour Hugues ?

- [x] **Convertir le fichier AutoCAD de la Basse Cour en DXF** (fait le
  8 nov. 2026 avec ODA File Converter 27.10.0). Fichier :
  `sources/plans/basse-cour/2015-projet-basse-cour-autocad.dxf` (DXF ASCII
  AutoCAD 2018, 15,2 Mo, généré à partir du `.dwg` AutoCAD 2007).
- [x] **Télécharger le nuage de points LiDAR HD brut** (fichiers `.laz`) de la
  zone, pour avoir la forme exacte des toits et des arbres. Fait par Hugues le
  6 novembre 2026 : les fichiers sont sur son ordinateur seulement, à
  partager ou à retélécharger pour les avoir ailleurs.
  - Où : le catalogue IGN sur <https://data.geopf.fr> (couche
    `IGNF_LIDAR-HD_METADONNEE:metadata`) donne les liens directs :
    - <https://data.geopf.fr/telechargement/download/LiDARHD-NUALID/NUALHD_1-0__LAZ_LAMB93_GG_2024-12-20/LHD_FXX_0475_6778_PTS_LAMB93_IGN69.copc.laz>
    - <https://data.geopf.fr/telechargement/download/LiDARHD-NUALID/NUALHD_1-0__LAZ_LAMB93_GG_2024-12-20/LHD_FXX_0476_6778_PTS_LAMB93_IGN69.copc.laz>
  - Zone : longitude −0,0090 à −0,0012, latitude 48,0558 à 48,0620
    (Lambert 93 : X 475 880 à 476 490, Y 6 777 095 à 6 777 760). La zone
    franchit la limite X = 476 000 : il faut donc **deux dalles** d'1 km²,
    nommées par leur coin nord-ouest en km : **0475_6778** (une petite partie
    ouest) et **0476_6778** (l'essentiel du domaine).
  - Poids : 111 Mo et 171 Mo → **ne pas les mettre sur GitHub**.
    Les ranger dans `prive/lidar/` (dossier ignoré par git).
  - Outil pour les regarder : CloudCompare (gratuit) ou
    <https://viewer.copc.io> dans le navigateur.
  - Ce qu'on en tirera : hauteurs à la gouttière et au faîtage de chaque
    bâtiment, pente des toits, hauteur des tours, position et hauteur des
    grands arbres.

## Priorité 3 — plus tard (intérieurs, détails)

- [ ] Photos de chaque pièce
- [ ] Cartes postales anciennes, gravures
- [ ] Cadastre napoléonien en entier (Archives départementales de la Sarthe)
- [ ] Conversion du fichier AutoCAD de la Basse Cour (`.dwg`)

## Règles

- Pas de données financières ni de données personnelles.
- Pas de fichier de plus de 100 Mo (limite de GitHub) : pas de vidéos lourdes.
