"""Assemble maquette-3d/index.html pour qu'un double-clic suffise à l'ouvrir.

Pourquoi : un navigateur refuse de charger des modules JavaScript locaux quand
une page est ouverte avec une adresse file://. On réunit donc materiaux.js,
chateau.js et maquette.js dans la page elle-même. On modifie toujours ces
fichiers ou outils/page.html, puis on relance ce script.

Usage (depuis la racine du projet) :  py maquette-3d/outils/assembler.py
"""
import os, re

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lire(nom):
    with open(os.path.join(ICI, nom), encoding='utf-8') as f:
        return f.read()


def nettoyer(code):
    code = re.sub(r"^import \* as THREE from 'three';\n", '', code, flags=re.M)
    code = re.sub(r"^import \{[^}]*\} from '\./[^']*';\n", '', code, flags=re.M)
    return re.sub(r'^export ', '', code, flags=re.M)


code = lire('maquette.js')
entetes = re.findall(r"^import \{[^}]*\} from 'three/addons/[^']*';\n", code, flags=re.M)
for e in entetes:
    code = code.replace(e, '')
tout = "import * as THREE from 'three';\n" + ''.join(entetes) + '\n'.join(
    nettoyer(c) for c in (lire('materiaux.js'), lire('chateau.js'), code))
version = lire('VERSION').strip()
page = lire('outils/page.html').replace('__VERSION__', version)
marque = '<script type="module" src="maquette.js"></script>'
assert marque in page and '</script' not in tout
page = page.replace(marque, '<script type="module">\n' + tout + '</script>')
with open(os.path.join(ICI, 'index.html'), 'w', encoding='utf-8') as f:
    f.write(f'<!-- Fichier assemblé par outils/assembler.py (v{version}) : ne pas modifier à la main. -->\n' + page)
print(f'index.html assemblé (v{version}),', len(page) // 1024, 'ko')
