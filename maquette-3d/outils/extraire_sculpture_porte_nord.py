"""Extrait le maillage de bas-relief sculpté de la porte nord depuis la planche vectorisée.

Entrée :  prive/rendu/test-fenetre/vecto/porte_nord-face.json (produit par vectoriser_planche.py)
Sortie :  maquette-3d/blender/porte_nord_sculpture.json (sommets [u, h, prof] en mètres + triangles)

Approche hybride (19 nov. 2026) :
- La structure géométrique (perron 3 marches, voussures cintrées, menuiserie, vitres, corniche,
  culots tournés et corps pyramidaux des pinacles) reste construite en procédural dans fenetres.porte_nord.
- Les sculptures en bas-relief 2,5D (frise à 4 arcatures trilobées, panneau central à accolade,
  écu à fleur de lys, et lancettes aveugles des 2 pilastres) sont extraites de la planche 2D validée,
  recalées verticalement par le facteur mesuré sur la photo de face chateau-nord-face.jpg (1,0605),
  et simplifiées (~1 900 triangles au lieu de 46 600).

Usage :  .venv/Scripts/python.exe maquette-3d/outils/extraire_sculpture_porte_nord.py
"""
import json
import os

import cv2
import mapbox_earcut as earcut
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, '..', '..'))
ENTREE = os.path.join(RACINE, 'prive', 'rendu', 'test-fenetre', 'vecto', 'porte_nord-face.json')
SORTIE = os.path.join(RACINE, 'maquette-3d', 'blender', 'porte_nord_sculpture.json')

# Facteur vertical mesuré le 19 nov. 2026 sur chateau-nord-face.jpg (66,0 px = 1,46 m) :
# la planche IA est tassée uniformément de 6,1 % en hauteur ; × 1,0605 aligne tous les étages à ±2–6 cm.
SCALE_Y = 1.0605

# Profondeurs (mètres, 0 = nu du mur, positif = en saillie vers l'extérieur) lues sur porte_nord-profil.jpg
# (« Entablement sculpté en saillie ~8 cm ») et 2026-hugues-detail-porte-nord.webp :
SPEC = [
    # --- Frise principale (entre l'extrados des voussures et la corniche haute) ---
    ([116], +0.080, -0.020, 0.008, 'frise_cadre'),
    ([117, 118, 120, 121, 126, 127], +0.055, -0.020, 0.008, 'frise_ecoincons'),
    ([122, 123, 124, 125], +0.062, -0.020, 0.008, 'arcature_moulure'),
    ([129, 130, 131, 132], +0.042, -0.020, 0.008, 'arcature_fond'),
    ([119, 142, 143], +0.042, -0.020, 0.008, 'panneau_central_fond'),
    ([128, 138, 141, 145, 146, 147, 148, 150, 151, 153], +0.072, -0.020, 0.008, 'panneau_central_moulure'),
    ([133], +0.095, +0.040, 0.004, 'ecu'),
    ([156, 157], +0.065, -0.020, 0.008, 'frise_bas_lateral'),

    # --- Pilastres latéraux et leurs 2 étages de lancettes aveugles ---
    ([91, 92], +0.130, -0.020, 0.008, 'pilastre_cadre'),
    ([111, 112, 165, 166], +0.108, -0.020, 0.008, 'pilastre_lancette_moulure'),
    ([104, 105, 180, 183], +0.088, -0.020, 0.008, 'pilastre_lancette_fond'),
    ([114, 115, 136, 137, 230, 231, 259, 262, 174, 179], +0.115, -0.020, 0.008, 'pilastre_bordure'),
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
        # Supprimer les points consécutifs quasi-identiques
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
        # Vérifier l'orientation de chaque triangle de face avant (doit être CCW en (u, h) -> normale +prof)
        for k in range(len(tri)):
            a, b, c = tri[k]
            cross = (pts[b, 0] - pts[a, 0]) * (pts[c, 1] - pts[a, 1]) - (pts[b, 1] - pts[a, 1]) * (pts[c, 0] - pts[a, 0])
            if cross < 0:
                tri[k] = [a, c, b]

        base_i = sum(len(v) for v in V)
        # Sommets partagés : [0..n_pts-1] = face avant (z_av), [n_pts..2*n_pts-1] = face arrière (z_ar)
        V.append(np.r_[np.c_[pts, np.full(n_pts, z_av)], np.c_[pts, np.full(n_pts, z_ar)]])
        # Face avant (+prof)
        T.append(tri + base_i)
        # Face arrière (-prof, sens inversé)
        T.append(tri[:, [0, 2, 1]] + base_i + n_pts)
        # Parois latérales soudées sur les mêmes sommets
        off_r = 0
        for r in rings:
            nr = len(r)
            idx = np.arange(nr)
            nxt = (idx + 1) % nr
            a_av = base_i + off_r + idx
            b_av = base_i + off_r + nxt
            a_ar = a_av + n_pts
            b_ar = b_av + n_pts
            # En CCW pour l'extérieur (et CW pour les trous), (a_av, a_ar, b_ar) et (a_av, b_ar, b_av) pointent vers l'extérieur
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
            V, T = trianguler_zone(zones[zid]['anneaux'], zav, zar, eps, ignorer_trous=(nom == 'ecu'))
            if len(V) == 0:
                continue
            all_V.append(V)
            all_T.append(T + off)
            off += len(V)
    Vtot = np.vstack(all_V)
    Ttot = np.vstack(all_T)
    data = {
        'source': 'porte_nord-face.json',
        'scale_y': SCALE_Y,
        'sommets': [[round(float(x), 4), round(float(y), 4), round(float(z), 4)] for x, y, z in Vtot],
        'triangles': [[int(a), int(b), int(c)] for a, b, c in Ttot],
    }
    with open(SORTIE, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'))
    taille_ko = os.path.getsize(SORTIE) / 1024
    print(f'OK : {SORTIE} ({taille_ko:.1f} Ko, {len(Vtot)} sommets, {len(Ttot)} triangles)')


if __name__ == '__main__':
    main()
