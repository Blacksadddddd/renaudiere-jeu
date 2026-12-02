"""Extrait le maillage de bas-relief sculpté de la grande lucarne nord depuis la planche vectorisée.

Entrée :  prive/rendu/test-fenetre/vecto/lucarne-face.json (produit par vectoriser_planche.py)
Sortie :  maquette-3d/blender/lucarne_nord_sculpture.json (sommets [u, h, prof] en mètres + triangles)

Approche hybride (19 nov. 2026) :
- Repère local : u = axe horizontal (0 = axe de la lucarne, largeur hors-tout pilastres = 1,86 m),
  h = hauteur au-dessus du haut de la baie vitrée (y = 476 px sur lucarne-face.jpg),
  prof = profondeur par rapport au nu de façade (0 = nu du mur, positif = saillie extérieure).
- La structure géométrique et les volumes en ronde-bosse (allège, appui mouluré, console sous meneau,
  pilastres latéraux, petits pinacles latéraux en 3D, croisée + menuiserie vitrée, fleuron sommital
  tourné en 3D, toit arrière et jouées d'ardoise) sont construits en procédural dans fenetres.lucarne.
- Le gâble en accolade à 3 moulures concentriques, le tympan plein, l'écusson sur sa console moulurée
  et les 3 paires de crochets (épaissis en 3D selon la note A-CORRIGER.md) sont extraits de la planche
  2D validée en solides fermés étanches, recalés verticalement sur chateau-nord-face.jpg (SCALE_Y = 1,07).

Usage :  .venv/Scripts/python.exe maquette-3d/outils/extraire_sculpture_lucarne_nord.py
"""
import json
import os

import cv2
import mapbox_earcut as earcut
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, '..', '..'))
ENTREE = os.path.join(RACINE, 'prive', 'rendu', 'test-fenetre', 'vecto', 'lucarne-face.json')
SORTIE = os.path.join(RACINE, 'maquette-3d', 'blender', 'lucarne_nord_sculpture.json')

# Facteur vertical mesuré le 19 nov. 2026 sur chateau-nord-face.jpg (60 px = 1,36 m sur la lucarne centrale) :
# aligne le sommet du gâble (~1,53 m au-dessus de la baie) et l'écusson (~0,29..0,73 m) à ±3–5 cm de la photo.
SCALE_Y = 1.07

# Profondeurs (mètres, 0 = nu du mur, -0,26 = face arrière pierre selon lucarne-profil.jpg « épaisseur ≈ 0,28 m ») :
SPEC = [
    # --- Tympan plein du gâble (trous ignorés : l'écusson et sa console sont posés en relief devant) ---
    ([52], +0.005, -0.260, 0.008, 'tympan_fond'),

    # --- Gâble en accolade : 3 moulures concentriques (épaisseur totale ~31 cm jusqu'au dos du mur) ---
    ([37], +0.055, -0.260, 0.006, 'gable_moulure_ext'),
    ([38, 104, 105, 57, 58, 59, 60, 102, 103], +0.030, -0.260, 0.006, 'gable_moulure_med'),
    ([47], +0.048, -0.260, 0.006, 'gable_moulure_int'),

    # --- Écusson central et sa console moulurée ---
    ([63], +0.055, -0.015, 0.005, 'ecusson'),
    ([130], +0.072, -0.015, 0.005, 'ecusson_tablette'),
    ([131], +0.052, -0.015, 0.005, 'ecusson_culot'),
    # Note (19 nov. 2026) : les 3 paires de fleurs/crochets ne sont PAS extrudées à plat depuis la 2D ;
    # elles sont modélisées en ronde-bosse arrondie 3D (fleur_crochet_3d) dans fenetres.py.
]


def simplifier(pts, eps_m):
    arr = np.array(pts, dtype=np.float32).reshape(-1, 1, 2)
    sim = cv2.approxPolyDP(arr, eps_m, True)[:, 0, :]
    return sim.tolist() if len(sim) >= 3 else pts


def aire_signee(pts):
    """Aire signée 2D (positive si sens anti-horaire / CCW en (u, h))."""
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def trianguler_zone(anneaux, z_av, z_ar, eps_m, ignorer_trous=False):
    """Construit un solide fermé et étanche (face avant + face arrière + parois latérales, sommets partagés,
    normales strictement sortantes en repère droit (u, h, prof)) pour éviter tout artefact de normales au bake."""
    ext = [a for a in anneaux if a['exterieur']]
    trous = [] if ignorer_trous else [a for a in anneaux if not a['exterieur']]
    V, T = [], []

    def tx(pts, ccw):
        p = simplifier([[q[0], q[1] * SCALE_Y] for q in pts], eps_m)
        if len(p) < 3:
            return p
        propre = [p[0]]
        for q in p[1:]:
            if (q[0] - propre[-1][0]) ** 2 + (q[1] - propre[-1][1]) ** 2 > 1e-8:
                propre.append(q)
        if len(propre) >= 3 and (propre[0][0] - propre[-1][0]) ** 2 + (propre[0][1] - propre[-1][1]) ** 2 <= 1e-8:
            propre.pop()
        if len(propre) < 3:
            return propre
        s = aire_signee(propre)
        if (ccw and s < 0) or (not ccw and s > 0):
            propre.reverse()
        return propre

    trous_s = [t_ for t in trous if len(t_ := tx(t['pts'], ccw=False)) >= 3]
    for e in ext:
        e_s = tx(e['pts'], ccw=True)
        if len(e_s) < 3:
            continue
        rings = [e_s] + trous_s
        pts = np.array([p for r in rings for p in r], dtype=np.float64)
        n_pts = len(pts)
        fins = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        tri = earcut.triangulate_float64(pts, fins).reshape(-1, 3)
        if len(tri) == 0:
            continue
        for k in range(len(tri)):
            a, b, c = tri[k]
            cross = (pts[b, 0] - pts[a, 0]) * (pts[c, 1] - pts[a, 1]) - (pts[b, 1] - pts[a, 1]) * (pts[c, 0] - pts[a, 0])
            if cross < 0:
                tri[k] = [a, c, b]

        base_i = sum(len(v) for v in V)
        V.append(np.r_[np.c_[pts, np.full(n_pts, z_av)], np.c_[pts, np.full(n_pts, z_ar)]])
        T.append(tri + base_i)
        T.append(tri[:, [0, 2, 1]] + base_i + n_pts)
        off_r = 0
        for r in rings:
            nr = len(r)
            idx = np.arange(nr)
            nxt = (idx + 1) % nr
            a_av = base_i + off_r + idx
            b_av = base_i + off_r + nxt
            a_ar = a_av + n_pts
            b_ar = b_av + n_pts
            T.append(np.r_[np.c_[a_av, a_ar, b_ar], np.c_[a_av, b_ar, b_av]])
            off_r += nr
        trous_s = []
    if not V:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int32)
    return np.vstack(V), np.vstack(T)


def main():
    D = json.load(open(ENTREE, encoding='utf-8'))
    zones = {z['id']: z for z in D['zones']}
    all_V, all_T = [], []
    off = 0
    for ids, zav, zar, eps, nom in SPEC:
        for zid in ids:
            if zid not in zones:
                raise KeyError(f'Zone {zid} absente de {ENTREE}')
            V, T = trianguler_zone(zones[zid]['anneaux'], zav, zar, eps, ignorer_trous=(nom in ('tympan_fond', 'ecusson')))
            if len(V) == 0:
                continue
            all_V.append(V)
            all_T.append(T + off)
            off += len(V)
    Vtot = np.vstack(all_V)
    Ttot = np.vstack(all_T)
    data = {
        'source': 'lucarne-face.json',
        'scale_y': SCALE_Y,
        'largeur_ref': 1.86,
        'sommets': [[round(float(x), 4), round(float(y), 4), round(float(z), 4)] for x, y, z in Vtot],
        'triangles': [[int(a), int(b), int(c)] for a, b, c in Ttot],
    }
    with open(SORTIE, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'))
    taille_ko = os.path.getsize(SORTIE) / 1024
    print(f'OK : {SORTIE} ({taille_ko:.1f} Ko, {len(Vtot)} sommets, {len(Ttot)} triangles)')


if __name__ == '__main__':
    main()
