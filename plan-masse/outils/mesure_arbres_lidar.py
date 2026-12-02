"""Mesure la hauteur et la largeur de couronne réelles de chaque arbre du domaine sur le LiDAR HD brut.

Entrées :
- Les dalles LiDAR HD (.copc.laz) dans prive/lidar/ (classes 2 sol, 3/4/5 végétation).
- Les arbres et ifs de plan-masse/zones.json et plan-masse/site.geojson.

Sorties :
- plan-masse/hauteurs-arbres-lidar.csv : mesures détaillées par arbre (altitudes, hauteurs, rayons, tronc libre).
- Mise à jour de plan-masse/site.geojson : propriétés hauteur, rayon_couronne, altitude_sol, altitude_apex, tronc_libre, lidar.
- Mise à jour de plan-masse/zones.json : propriétés hauteur et rayon calibrées pour chaque arbre et if.

Méthode pour chaque arbre :
1. Projection Lambert 93 exacte (IGN) des coordonnées de l'arbre.
2. Altitude sol au pied de l'arbre : médiane des points de classe 2 (sol) dans un rayon de 2,5 à 3 m.
3. Détection de l'apex (sommet réel Zmax) : point le plus haut de végétation dans le cône central de l'arbre.
   Hauteur réelle H = Zmax - Zsol.
4. Rayon et diamètre du houppier : dispersion réelle des points de canopée appartenant à l'arbre
   (partition de Voronoï entre arbres voisins, percentile 90 des distances horizontales au tronc).
5. Tronc libre (hauteur sous houppier) : profil vertical de densité de points sous la canopée.

Usage (depuis la racine du projet) :
    py plan-masse/outils/mesure_arbres_lidar.py
    py plan-masse/outils/geojson_vers_js.py
"""

import csv
import glob
import json
import math
import os
import numpy as np
import laspy
from scipy.spatial import cKDTree

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
ZONES_JSON = os.path.join(ICI, 'zones.json')
SITE_GEOJSON = os.path.join(ICI, 'site.geojson')
CSV_SORTIE = os.path.join(ICI, 'hauteurs-arbres-lidar.csv')
LIDAR_DIR = os.path.join(RACINE, 'prive', 'lidar')

# Constantes de projection Lambert 93 (IGN)
N = 0.7256077650
C = 11754255.426
XS = 700000.0
YS = 12655612.050
E = 0.0818191910435


def l93(lon, lat):
    """Convertit coordonnées WGS84 (lon, lat) en Lambert 93 métrique."""
    p = math.radians(lat)
    s = math.sin(p)
    l_val = math.log(math.tan(math.pi / 4 + p / 2) * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    r = C * math.exp(-N * l_val)
    g = N * math.radians(lon - 3)
    return XS + r * math.sin(g), YS - r * math.cos(g)


def charger_points_lidar(x_min, x_max, y_min, y_max):
    """Charge les points sol (classe 2) et végétation (classes 3, 4, 5) dans l'emprise."""
    fichiers = sorted(glob.glob(os.path.join(LIDAR_DIR, '*.laz')))
    if not fichiers:
        raise SystemExit(f"Aucune dalle LiDAR (.laz) trouvée dans {LIDAR_DIR}")

    sol_list = []
    veg_list = []
    for chemin in fichiers:
        nom = os.path.basename(chemin)
        print(f"  Lecture {nom}...")
        with laspy.open(chemin) as reader:
            for ch in reader.chunk_iterator(3_000_000):
                x = np.asarray(ch.x)
                y = np.asarray(ch.y)
                m = (x >= x_min) & (x <= x_max) & (y >= y_min) & (y <= y_max)
                if not m.any():
                    continue
                xm = x[m]
                ym = y[m]
                zm = np.asarray(ch.z)[m]
                cm = np.asarray(ch.classification)[m]

                m_sol = (cm == 2)
                if m_sol.any():
                    sol_list.append(np.column_stack([xm[m_sol], ym[m_sol], zm[m_sol]]))

                m_veg = np.isin(cm, [3, 4, 5])
                if m_veg.any():
                    veg_list.append(np.column_stack([xm[m_veg], ym[m_veg], zm[m_veg], cm[m_veg]]))

    if not sol_list or not veg_list:
        raise SystemExit("Aucun point sol ou végétation extrait.")

    sol = np.vstack(sol_list)
    veg = np.vstack(veg_list)
    return sol, veg


def mesurer_arbres():
    print("Chargement des arbres et ifs...")
    with open(ZONES_JSON, encoding='utf-8') as f:
        zones = json.load(f)

    # Récupérer tous les arbres et ifs
    features_arbres = [
        z for z in zones['features']
        if z['properties'].get('type') in ('arbre', 'if') and z['geometry']['type'] == 'Point'
    ]
    print(f"  {len(features_arbres)} sujets trouvés dans zones.json (dont "
          f"{sum(1 for a in features_arbres if a['properties']['type'] == 'arbre')} arbres et "
          f"{sum(1 for a in features_arbres if a['properties']['type'] == 'if')} ifs).")

    # Calcul des coordonnées Lambert 93
    coords_l93 = np.array([
        l93(f['geometry']['coordinates'][0], f['geometry']['coordinates'][1])
        for f in features_arbres
    ])

    # Emprise de recherche avec marge de 50 m
    x_min = coords_l93[:, 0].min() - 50.0
    x_max = coords_l93[:, 0].max() + 50.0
    y_min = coords_l93[:, 1].min() - 50.0
    y_max = coords_l93[:, 1].max() + 50.0

    print(f"Extraction LiDAR sur l'emprise [{x_min:.0f}, {x_max:.0f}] x [{y_min:.0f}, {y_max:.0f}]...")
    sol_pts, veg_pts = charger_points_lidar(x_min, x_max, y_min, y_max)
    print(f"  Points sol (classe 2) : {len(sol_pts):,}")
    print(f"  Points végétation (classes 3, 4, 5) : {len(veg_pts):,}")

    print("Indexation spatiale (k-d trees)...")
    sol_tree = cKDTree(sol_pts[:, :2])
    tree_kdt = cKDTree(coords_l93)
    veg_dists, veg_tree_idx = tree_kdt.query(veg_pts[:, :2], k=1)

    # Distances au voisin le plus proche pour chaque sujet
    nn_dists, _ = tree_kdt.query(coords_l93, k=2)
    d_nn = nn_dists[:, 1]

    lignes_csv = []
    stats = {'arbres_mesures': 0, 'ifs_mesures': 0, 'non_resolus': 0}

    dict_mesures = {}

    for i, feat in enumerate(features_arbres):
        p = feat['properties']
        tid = p['id']
        nom = p.get('nom') or ('Arbre' if p['type'] == 'arbre' else 'If')
        t_type = p['type']
        tx, ty = coords_l93[i]
        dnn = float(d_nn[i])
        is_if = (t_type == 'if')

        # 1. Altitude sol au pied de l'arbre
        r_sol = 2.0 if is_if else 3.0
        sol_idx = sol_tree.query_ball_point([tx, ty], r=r_sol)
        if len(sol_idx) < 10:
            sol_idx = sol_tree.query_ball_point([tx, ty], r=5.0)

        if len(sol_idx) > 0:
            z_sol_vals = sol_pts[sol_idx, 2]
            z_sol = float(np.median(z_sol_vals))
            z_sol_min = float(z_sol_vals.min())
            z_sol_max = float(z_sol_vals.max())
            nb_sol = len(sol_idx)
        else:
            z_sol = 0.0
            z_sol_min, z_sol_max = 0.0, 0.0
            nb_sol = 0

        # 2. Points attribués au sujet (cellule de Voronoï bornée)
        r_cap = min(15.0, dnn * 0.8) if not is_if else min(2.5, dnn * 0.6)
        m_tree = (veg_tree_idx == i) & (veg_dists <= r_cap)

        pts_t = veg_pts[m_tree]
        d_t = veg_dists[m_tree]

        # 3. Détection de l'apex
        # Recherche dans un rayon centré sur le tronc
        r_apex = min(1.2, dnn * 0.4) if is_if else min(4.0, max(2.0, dnn * 0.45))
        m_apex = d_t <= r_apex

        h_rel = (pts_t[:, 2] - z_sol) if len(pts_t) else np.array([])

        if is_if:
            # Pour un if taillé, la hauteur ne dépasse pas 4 m (évite les branches d'arbres surplombants)
            m_apex &= (h_rel >= 0.2) & (h_rel <= 4.0)
        else:
            m_apex &= (h_rel >= 0.3)

        if not m_apex.any():
            # Sujet non résolu au LiDAR (ex: petits ifs récents ou taillés ras du sol < 40 cm)
            stats['non_resolus'] += 1
            h_nom = p.get('hauteur') or (1.0 if is_if else 5.0)
            r_nom = p.get('rayon') or (0.4 if is_if else 2.5)
            mes = {
                'id': tid, 'nom': nom, 'type': t_type,
                'statut': 'non_resolu_lidar',
                'altitude_sol_m': round(z_sol, 2),
                'altitude_apex_m': round(z_sol + h_nom, 2),
                'hauteur_m': round(float(h_nom), 1),
                'rayon_couronne_m': round(float(r_nom), 1),
                'diametre_couronne_m': round(float(r_nom * 2), 1),
                'tronc_libre_m': 0.0,
                'decalage_apex_m': 0.0,
                'points_canopee': 0,
                'distance_voisin_m': round(dnn, 1),
                'source': 'estimation nominale'
            }
            dict_mesures[tid] = mes
            lignes_csv.append(mes)
            continue

        # Apex trouvé
        idx_max = np.argmax(np.where(m_apex, h_rel, -999.0))
        apex_x, apex_y, apex_z = pts_t[idx_max, :3]
        h_max = float(h_rel[idx_max])
        apex_offset = float(d_t[idx_max])

        # 4. Points de canopée pour le calcul de la couronne
        h_canopy_min = max(0.5, 0.25 * h_max) if not is_if else 0.2
        m_canopy = (h_rel >= h_canopy_min)
        if is_if:
            m_canopy &= (h_rel <= h_max + 0.3)

        d_canopy = d_t[m_canopy]
        h_canopy = h_rel[m_canopy]

        # Détection de décrochement / col de hauteur pour les arbres (évite d'englober les bois voisins)
        d_from_apex = np.hypot(pts_t[m_canopy, 0] - apex_x, pts_t[m_canopy, 1] - apex_y)
        r_lim = r_cap
        if not is_if:
            r_bins = np.arange(0, r_cap + 0.5, 0.5)
            max_hs = [
                h_canopy[(d_from_apex >= r_bins[b]) & (d_from_apex < r_bins[b + 1])].max()
                if ((d_from_apex >= r_bins[b]) & (d_from_apex < r_bins[b + 1])).any() else 0.0
                for b in range(len(r_bins) - 1)
            ]
            for b in range(1, len(max_hs) - 2):
                if r_bins[b] >= 3.0 and max_hs[b] < 0.65 * h_max:
                    if max(max_hs[b:]) > max_hs[b] + 1.5:
                        r_lim = float(r_bins[b])
                        break

        m_core = d_from_apex <= r_lim
        d_valid = d_from_apex[m_core]
        h_valid = h_canopy[m_core]

        if len(d_valid) < 5:
            d_valid = d_canopy
            h_valid = h_canopy

        r_p50 = float(np.percentile(d_valid, 50))
        r_p90 = float(np.percentile(d_valid, 90))
        r_p95 = float(np.percentile(d_valid, 95))
        r_max = float(d_valid.max())

        # 5. Tronc libre (Crown Base Height)
        # Profil vertical de densité sous la canopée
        h_base = 0.0
        if not is_if and len(h_valid) >= 15:
            m_inner = (d_valid <= r_p90) & (h_valid >= 0.2)
            h_inner = h_valid[m_inner]
            if len(h_inner) >= 15:
                bins_v = np.arange(0, h_max + 0.5, 0.5)
                hist_v, bin_edges = np.histogram(h_inner, bins=bins_v)
                max_b = hist_v.max()
                for b in range(len(hist_v)):
                    mid = (bin_edges[b] + bin_edges[b + 1]) / 2.0
                    if mid > 0.5 * h_max:
                        break
                    if hist_v[b] >= 0.12 * max_b and mid >= 1.0:
                        h_base = float(bin_edges[b])
                        break

        if is_if:
            stats['ifs_mesures'] += 1
        else:
            stats['arbres_mesures'] += 1

        mes = {
            'id': tid,
            'nom': nom,
            'type': t_type,
            'statut': 'mesure_lidar',
            'altitude_sol_m': round(z_sol, 2),
            'altitude_apex_m': round(apex_z, 2),
            'hauteur_m': round(h_max, 1),
            'rayon_couronne_m': round(r_p90, 1),
            'diametre_couronne_m': round(2 * r_p90, 1),
            'tronc_libre_m': round(h_base, 1),
            'decalage_apex_m': round(apex_offset, 2),
            'points_canopee': int(len(d_valid)),
            'distance_voisin_m': round(dnn, 1),
            'source': 'LiDAR HD brut IGN'
        }
        dict_mesures[tid] = mes
        lignes_csv.append(mes)

    # Écriture du fichier CSV de calibration
    champs = [
        'id', 'nom', 'type', 'statut', 'hauteur_m', 'rayon_couronne_m', 'diametre_couronne_m',
        'tronc_libre_m', 'altitude_sol_m', 'altitude_apex_m', 'decalage_apex_m',
        'points_canopee', 'distance_voisin_m', 'source'
    ]
    with open(CSV_SORTIE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=champs)
        writer.writeheader()
        writer.writerows(lignes_csv)
    print(f"Fichier CSV enregistré : {CSV_SORTIE}")

    # Mise à jour de site.geojson
    print("Mise à jour de site.geojson...")
    with open(SITE_GEOJSON, encoding='utf-8') as f:
        site = json.load(f)

    maj_site = 0
    for feat in site['features']:
        p = feat['properties']
        couche = p.get('couche')
        zid = p.get('zone')
        if couche in ('arbre', 'if') and zid in dict_mesures:
            m = dict_mesures[zid]
            p['hauteur'] = m['hauteur_m']
            p['rayon_couronne'] = m['rayon_couronne_m']
            p['altitude_sol'] = m['altitude_sol_m']
            p['altitude_apex'] = m['altitude_apex_m']
            p['tronc_libre'] = m['tronc_libre_m']
            p['hauteur_source'] = m['source']
            p['lidar'] = {
                'altitude_sol_m': m['altitude_sol_m'],
                'altitude_apex_m': m['altitude_apex_m'],
                'hauteur_m': m['hauteur_m'],
                'rayon_couronne_m': m['rayon_couronne_m'],
                'diametre_couronne_m': m['diametre_couronne_m'],
                'tronc_libre_m': m['tronc_libre_m'],
                'decalage_apex_m': m['decalage_apex_m'],
                'points_canopee': m['points_canopee'],
                'statut': m['statut']
            }
            maj_site += 1

    site['metadata']['arbres_lidar'] = 'Calibré sur nuages de points LiDAR HD IGN (.copc.laz)'
    with open(SITE_GEOJSON, 'w', encoding='utf-8') as f:
        json.dump(site, f, ensure_ascii=False, separators=(',', ':'))
    print(f"  {maj_site} entités mises à jour dans site.geojson.")

    # Mise à jour de zones.json
    print("Mise à jour de zones.json...")
    maj_zones = 0
    for feat in zones['features']:
        p = feat['properties']
        zid = p.get('id')
        if p.get('type') in ('arbre', 'if') and zid in dict_mesures:
            m = dict_mesures[zid]
            p['hauteur'] = m['hauteur_m']
            p['rayon'] = m['rayon_couronne_m']
            maj_zones += 1

    with open(ZONES_JSON, 'w', encoding='utf-8') as f:
        json.dump(zones, f, ensure_ascii=False, indent=1)
    print(f"  {maj_zones} entités mises à jour dans zones.json.")

    # Affichage du bilan statistique complet
    arbres_mes = [l for l in lignes_csv if l['type'] == 'arbre' and l['statut'] == 'mesure_lidar']
    ifs_mes = [l for l in lignes_csv if l['type'] == 'if' and l['statut'] == 'mesure_lidar']
    non_res = [l for l in lignes_csv if l['statut'] != 'mesure_lidar']

    print("\n" + "=" * 60)
    print("BILAN DES MESURES LIDAR DES ARBRES ET IFS")
    print("=" * 60)
    print(f"Total sujets traités : {len(lignes_csv)}")
    print(f"  - Arbres mesurés au LiDAR : {len(arbres_mes)}")
    print(f"  - Ifs mesurés au LiDAR : {len(ifs_mes)}")
    print(f"  - Sujets non résolus (petits ifs allée) : {len(non_res)}")

    if arbres_mes:
        h_a = [m['hauteur_m'] for m in arbres_mes]
        r_a = [m['rayon_couronne_m'] for m in arbres_mes]
        d_a = [m['diametre_couronne_m'] for m in arbres_mes]
        b_a = [m['tronc_libre_m'] for m in arbres_mes]
        off_a = [m['decalage_apex_m'] for m in arbres_mes]
        pts_a = [m['points_canopee'] for m in arbres_mes]

        print("\n--- STATISTIQUES ARBRES (133 sujets) ---")
        print(f"Hauteur réelle (m)          : min={min(h_a):.1f} | max={max(h_a):.1f} | méd={np.median(h_a):.1f} | moy={np.mean(h_a):.1f}")
        print(f"Rayon couronne p90 (m)      : min={min(r_a):.1f} | max={max(r_a):.1f} | méd={np.median(r_a):.1f} | moy={np.mean(r_a):.1f}")
        print(f"Diamètre couronne (m)       : min={min(d_a):.1f} | max={max(d_a):.1f} | méd={np.median(d_a):.1f} | moy={np.mean(d_a):.1f}")
        print(f"Tronc libre / sous-bois (m) : min={min(b_a):.1f} | max={max(b_a):.1f} | méd={np.median(b_a):.1f} | moy={np.mean(b_a):.1f}")
        print(f"Décalage apex / tronc (m)   : min={min(off_a):.2f} | max={max(off_a):.2f} | méd={np.median(off_a):.2f} | moy={np.mean(off_a):.2f}")
        print(f"Points de canopée par arbre : min={min(pts_a)} | max={max(pts_a)} | méd={int(np.median(pts_a))} | total={sum(pts_a):,}")

    if ifs_mes:
        h_i = [m['hauteur_m'] for m in ifs_mes]
        r_i = [m['rayon_couronne_m'] for m in ifs_mes]
        d_i = [m['diametre_couronne_m'] for m in ifs_mes]
        off_i = [m['decalage_apex_m'] for m in ifs_mes]
        pts_i = [m['points_canopee'] for m in ifs_mes]

        print(f"\n--- STATISTIQUES IFS MESURÉS ({len(ifs_mes)} sujets) ---")
        print(f"Hauteur réelle (m)          : min={min(h_i):.1f} | max={max(h_i):.1f} | méd={np.median(h_i):.1f} | moy={np.mean(h_i):.1f}")
        print(f"Rayon couronne (m)          : min={min(r_i):.1f} | max={max(r_i):.1f} | méd={np.median(r_i):.1f} | moy={np.mean(r_i):.1f}")
        print(f"Diamètre couronne (m)       : min={min(d_i):.1f} | max={max(d_i):.1f} | méd={np.median(d_i):.1f} | moy={np.mean(d_i):.1f}")
        print(f"Décalage apex / tronc (m)   : min={min(off_i):.2f} | max={max(off_i):.2f} | méd={np.median(off_i):.2f} | moy={np.mean(off_i):.2f}")
        print(f"Points de canopée par if    : min={min(pts_i)} | max={max(pts_i)} | méd={int(np.median(pts_i))}")


if __name__ == '__main__':
    mesurer_arbres()
