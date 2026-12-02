# Zones du jardin — réponses de Hugues à intégrer plus tard

Réponses données par Hugues le 10 novembre 2026, après la troisième série de corrections dans l'éditeur de
zones (`zones.html`). **Elles ne sont pas encore tracées** : ni dans `zones.json`, ni dans le plan de masse, ni
dans la maquette 3D. Ce fichier sert de liste de travail pour la prochaine séance.

## À tracer

1. **Seconde allée nord-sud du jardin.** Elle va de l'ouest de la Maison du jardinier jusqu'au chemin à l'est
   du château. (La première, déjà tracée, passe entre les carrés du potager et la piscine.)
   Reste à voir sur la photo : est-ce l'« Allée le long des écuries » déjà tracée, ou une allée distincte ?
2. **Bordures de buis ou de lavande.** Le côté ouest de l'allée des écuries n'a pas de bordure : c'est bien ce
   qui est tracé aujourd'hui, rien à changer. Les nouvelles allées (points 1 et 6) seront à border aussi.
3. **Buis ou lavande, lequel est où :** Hugues le précisera une autre fois. En attendant, toutes les bordures
   sont identiques (0,4 m de haut, hauteur supposée).
4. **Sept points de type « Autre »** le long de l'allée d'arrivée, près de la Maison de la Grille (zones z231
   à z237) : ce sont des **arbustes d'osier**. À faire : créer un type « Osier » dans l'éditeur, y passer ces
   sept points, et les dessiner en 3D (ils n'y apparaissent pas aujourd'hui). Taille à demander ou à mesurer.
5. **Haie autour du massif de fleurs au nord-est de la cour** (zone z011) : une haie taillée de **1,50 m** de
   haut, qui fait le tour du massif. Ce n'est pas la haie de 4 m du bord de la pelouse nord (z181), qui reste.
6. **Entre le carré nord et le carré du milieu du potager :** c'est une allée. À tracer en surface, comme
   l'allée centrale est-ouest, et à border.

## Toujours ouvert

- « Forêt de feuillus » (z178) : à revoir, non prioritaire.
- Noms à donner : cinq pelouses (z146, z170, z173, z174, z220) et deux allées (z147, z176) sans nom ;
  « Chemin nord-ouest » (z003).
- Hauteur des murs nord et est du potager (2,5 m supposés).
- Rayon et essence des arbres ajoutés à la main (rayon par défaut de 4 m pour presque tous).
- Hauteur de la haie de la piscine (1,8 m supposé).

## Pour reprendre

Après avoir tracé, relancer la chaîne depuis la racine du projet :

```
py plan-masse/outils/zones_vers_site.py
py plan-masse/outils/geojson_vers_js.py
py plan-masse/outils/sols_v1.py
py maquette-3d/outils/preparer_donnees.py
```
