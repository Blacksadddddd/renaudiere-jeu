"""Relief 3D d'une planche vectorisée (sortie de vectoriser_planche.py) — prototype du 18 nov. 2026.

Chaque zone reçoit une profondeur (en mètres, 0 = nu de la pierre, négatif = en retrait), puis devient un prisme :
sa face avant est triangulée (earcut, trous compris) et ses bords descendent jusqu'au fond, ce qui dessine les ressauts
entre zones voisines. Les profondeurs viennent :
  1. de règles provisoires (vitre, menuiserie, mur de fond, ombres du lavis), en attendant de les lire sur le profil ;
  2. puis des corrections à la main dans vecto/<cle>-profondeurs.json ({"numéro de zone": profondeur}), prioritaires.

Usage :  py maquette-3d/outils/relief_planche.py porte_nord
Sortie : vecto/<cle>-relief.js (maillage pour la page) et vecto/<cle>-relief.obj (pour Blender).
"""
import base64
import json
import os
import sys

import mapbox_earcut as earcut
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, '..', '..'))
VECTO = os.path.join(RACINE, 'prive', 'rendu', 'test-fenetre', 'vecto')
FOND = -0.30                                  # les prismes descendent jusque-là (derrière tout le reste)

# Règles provisoires propres à la porte nord (cotes de maquette-3d/blender/fenetres.porte_nord)
BAIE_DEMI, BAIE_NAIS, BAIE_FLECHE = 0.73, 2.99, 0.57


def dans_baie(x, y):
    if abs(x) >= BAIE_DEMI or y <= 0:
        return False
    if y <= BAIE_NAIS:
        return True
    return (x / BAIE_DEMI) ** 2 + ((y - BAIE_NAIS) / BAIE_FLECHE) ** 2 < 1


def profondeur_auto(z, fond_id):
    r, g, b = z['couleur']
    ext = next(a['pts'] for a in z['anneaux'] if a['exterieur'])
    cx, cy = np.mean([p[0] for p in ext]), np.mean([p[1] for p in ext])
    if z['id'] == fond_id:
        return -0.12, 'mur de fond'
    if dans_baie(cx, cy):
        if b > r + 12:
            return -0.24, 'vitre'
        return -0.20, 'menuiserie'
    if b > r + 8:
        return -0.06, 'pierre dans l\'ombre (chanfrein, gorge)'
    return 0.0, 'pierre au nu'


def trianguler(anneaux, z):
    """Face avant (earcut, trous compris) + bords jusqu'au fond. Renvoie sommets (N, 3) et triangles (M, 3)."""
    ext = [a for a in anneaux if a['exterieur']]
    trous = [a for a in anneaux if not a['exterieur']]
    V, T = [], []
    for e in ext:
        anneaux_ = [e['pts']] + [t['pts'] for t in trous]
        pts = np.array([p for a in anneaux_ for p in a], dtype=np.float64)
        fins = np.cumsum([len(a) for a in anneaux_]).astype(np.uint32)
        tri = earcut.triangulate_float64(pts, fins).reshape(-1, 3)
        base = sum(len(v) for v in V)
        V.append(np.c_[pts, np.full(len(pts), z)])
        T.append(tri + base)
        trous = []                             # les trous ne servent qu'une fois
    # bords : chaque arête de chaque anneau devient un quadrilatère vertical jusqu'au fond
    for a in anneaux:
        p = np.array(a['pts'])
        q = np.roll(p, -1, axis=0)
        n = len(p)
        base = sum(len(v) for v in V)
        V.append(np.r_[np.c_[p, np.full(n, z)], np.c_[p, np.full(n, FOND)]])
        i = np.arange(n)
        j = (i + 1) % n
        T.append(np.r_[np.c_[base + i, base + j, base + n + j], np.c_[base + i, base + n + j, base + n + i]])
    return np.vstack(V), np.vstack(T)


def relief(cle):
    with open(os.path.join(VECTO, f'{cle}-face.json'), encoding='utf-8') as f:
        D = json.load(f)
    zones = D['zones']
    fond_id = max(zones, key=lambda z_: z_['aire_m2'])['id']          # la plus grande zone : le mur autour
    corr_p = os.path.join(VECTO, f'{cle}-profondeurs.json')
    corr = json.load(open(corr_p, encoding='utf-8')) if os.path.exists(corr_p) else {}
    Vs, Ts, Cs, infos = [], [], [], []
    n = 0
    for z in zones:
        prof, regle = profondeur_auto(z, fond_id)
        if str(z['id']) in corr:
            prof, regle = float(corr[str(z['id'])]), 'corrigée à la main'
        V, T = trianguler(z['anneaux'], prof)
        Vs.append(V)
        Ts.append(T + n)
        Cs.append(np.tile(np.array(z['couleur'], dtype=np.float32) / 255, (len(V), 1)))
        n += len(V)
        infos.append(dict(id=z['id'], profondeur=prof, regle=regle))
    V = np.vstack(Vs).astype(np.float32)
    T = np.vstack(Ts).astype(np.uint32)
    C = np.vstack(Cs).astype(np.float32)
    b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
    with open(os.path.join(VECTO, f'{cle}-relief.js'), 'w', encoding='utf-8') as f:
        f.write('window.RELIEF = ' + json.dumps(dict(positions=b64(V), indices=b64(T), couleurs=b64(C),
                                                      zones=infos, sommets=len(V), triangles=len(T))) + ';\n')
    with open(os.path.join(VECTO, f'{cle}-face.js'), 'w', encoding='utf-8') as f:     # le tracé, lisible en file://
        f.write('window.VECTO = ' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';\n')
    with open(os.path.join(VECTO, f'{cle}-relief.obj'), 'w', encoding='utf-8') as f:
        f.write(f'# {cle} : relief issu de la planche vectorisée ; x vers la droite, y vers le haut, z vers l\'avant (m)\n')
        f.writelines(f'v {x:.5f} {y:.5f} {z:.5f}\n' for x, y, z in V)
        f.writelines(f'f {a + 1} {b + 1} {c + 1}\n' for a, b, c in T)
    comptes = {}
    for i in infos:
        comptes[i['regle']] = comptes.get(i['regle'], 0) + 1
    print(f'{cle} : {len(zones)} zones, {len(V)} sommets, {len(T)} triangles ; règles : {comptes}')


if __name__ == '__main__':
    for cle in (sys.argv[1:] or ['porte_nord']):
        relief(cle)
