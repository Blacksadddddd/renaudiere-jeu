"""Recopie plan-masse/site.geojson dans plan-masse/site.js.

Pourquoi : un navigateur qui ouvre index.html par un double-clic (adresse
file://) n'a pas le droit de lire site.geojson directement, mais il peut
charger un fichier .js. site.js n'est donc qu'une copie : on modifie
toujours site.geojson, puis on relance ce script.

Usage (depuis la racine du projet) :  py plan-masse/outils/geojson_vers_js.py
"""
import os
ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ici, 'site.geojson'), encoding='utf-8') as f:
    donnees = f.read()
with open(os.path.join(ici, 'site.js'), 'w', encoding='utf-8') as f:
    f.write('// Copie automatique de site.geojson : ne pas modifier ce fichier à la main.\n')
    f.write('window.SITE = ' + donnees + ';\n')
print('site.js mis à jour')
