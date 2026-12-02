# -*- coding: utf-8 -*-
"""Analyse détaillée des points LiDAR de la Maison de la Grille et des clôtures."""

import math, os, json
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Référence locale
LON0, LAT0 = -0.00464, 48.05974
KX, KZ = 111320 * math.cos(math.radians(48.06)), 111320

# Formules L93 directes et approchées pour conversion inverse
N, C, XS, YS, E = 0.7256077650, 11754255.426, 700000, 12655612.050, 0.0818191910435
def l93(lon, lat):
    p = math.radians(lat); s = math.sin(p)
    L = math.log(math.tan(math.pi / 4 + p / 2) * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    r = C * math.exp(-N * L); g = N * math.radians(lon - 3)
    return XS + r * math.sin(g), YS - r * math.cos(g)

# Calibrons la matrice jacobienne locale L93 -> (x, z)
p0_lon, p0_lat = -0.0081, 48.0602
l93_0x, l93_0y = l93(p0_lon, p0_lat)
l93_dx, _ = l93(p0_lon + 1e-4, p0_lat)
_, l93_dy = l93(p0_lon, p0_lat + 1e-4)
dl93_dlon = (l93_dx - l93_0x) / 1e-4
dl93_dlat = (l93_dy - l93_0y) / 1e-4

def l93_vers_monde(lx, ly):
    # dx_l93 = (lx - l93_0x)
    # dy_l93 = (ly - l93_0y)
    lon = p0_lon + (lx - l93_0x) / dl93_dlon
    lat = p0_lat + (ly - l93_0y) / dl93_dlat
    x = (lon - LON0) * KX
    z = (LAT0 - lat) * KZ
    return x, z

# Chargement des points extraits
# Points LiDAR bruts autour de la Maison de la Grille (extraits des dalles de prive/lidar/, hors Git car volumineux)
csv_path = os.path.join(RACINE, 'prive', 'lidar', 'pts_grille_lidar.csv')
data = np.loadtxt(csv_path, delimiter=',', skiprows=1)
lx, ly, lz, cl = data[:, 0], data[:, 1], data[:, 2], data[:, 3]

# Conversion en coordonnées locales (x, z, h)
wx, wz = l93_vers_monde(lx, ly)
wh = lz

# Chargement du polygone exact de la Maison de la Grille
with open(os.path.join(RACINE, 'plan-masse', 'site.geojson'), encoding='utf-8') as f:
    site = json.load(f)

maison_poly = None
for feat in site['features']:
    if feat.get('properties', {}).get('nom') == 'Maison de la Grille':
        maison_poly = feat['geometry']['coordinates'][0][0]
        break

# Polygone en local
poly_local = [l93_vers_monde(*l93(p[0], p[1])) for p in maison_poly]

def point_dans_poly(x, y, poly):
    n = len(poly)
    inside = False
    p1x, p1y = poly[0]
    for i in range(n + 1):
        p2x, p2y = poly[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside

# Filtrage des points dans et autour du polygone
in_poly = np.array([point_dans_poly(x, z, poly_local) for x, z in zip(wx, wz)])

# Points du bâtiment Maison de la Grille
m_bat = in_poly & (cl == 6)
mb_x, mb_z, mb_h = wx[m_bat], wz[m_bat], wh[m_bat]

print(f"\n=======================================================")
print(f"POINTS DU TOIT DE LA MAISON DE LA GRILLE (STRICT: {len(mb_x)} points)")
print(f"=======================================================")
print(f"X local: [{mb_x.min():.2f}, {mb_x.max():.2f}], moy = {mb_x.mean():.2f}")
print(f"Z local: [{mb_z.min():.2f}, {mb_z.max():.2f}], moy = {mb_z.mean():.2f}")
print(f"H altitude: min={mb_h.min():.2f}, max={mb_h.max():.2f}")
print(f"H 10% (égout) = {np.percentile(mb_h, 10):.2f} m")
print(f"H 25% = {np.percentile(mb_h, 25):.2f} m")
print(f"H 50% = {np.percentile(mb_h, 50):.2f} m")
print(f"H 90% = {np.percentile(mb_h, 90):.2f} m")
print(f"H 98% (faîtage) = {np.percentile(mb_h, 98):.2f} m")
print(f"H max = {mb_h.max():.2f} m")

# Sol sous et immédiatement autour (tampon 3m)
# Rayon 3m du polygone
sol_bat = (cl == 2) & np.array([any(math.hypot(x - px, z - pz) < 5.0 for px, pz in poly_local) for x, z in zip(wx, wz)])
ms_h = wh[sol_bat]
print(f"\nSol au pied des murs: min={ms_h.min():.2f}, max={ms_h.max():.2f}, méd={np.median(ms_h):.2f}, moy={ms_h.mean():.2f}")

# Géométrie du contour
print("\nSommets du contour local (x, z):")
for i, (px, pz) in enumerate(poly_local):
    print(f"  P{i}: x={px:.2f}, z={pz:.2f} (Blender X={px:.2f}, Y={-pz:.2f})")

# Longueurs des segments du contour
print("\nLongueurs des façades:")
for i in range(len(poly_local) - 1):
    p1 = poly_local[i]
    p2 = poly_local[i+1]
    dx = p2[0] - p1[0]
    dz = p2[1] - p1[1]
    dist = math.hypot(dx, dz)
    angle = math.degrees(math.atan2(dz, dx))
    print(f"  P{i}->P{i+1}: longueur = {dist:.2f} m, angle = {angle:.1f}°")


# Regardons aussi les points de la grille et des piliers d'entrée !
# Les piliers se trouvent au bout de l'allée d'arrivée (vers x ~ -265 à -255, z ~ -45 à -35)
print("\n--- ANALYSE DE LA ZONE D'ENTRÉE ET DU PORTAIL ---")
# Transformons les points du toit dans le repère Blender :
bx_bl = mb_x
by_bl = -mb_z
bh_bl = mb_h

# Centre approximatif
cx, cy = np.mean(bx_bl), np.mean(by_bl)
theta = math.radians(80.0) # axe longitudinal vers le nord
cos_t, sin_t = math.cos(theta), math.sin(theta)

u_pts = (bx_bl - cx) * cos_t + (by_bl - cy) * sin_t
v_pts = -(bx_bl - cx) * sin_t + (by_bl - cy) * cos_t

print(f"\nDans le repère aligné sur le faîtage :")
print(f"Centre : X={cx:.2f}, Y={cy:.2f}")
print(f"Étendue longitudinale u : [{u_pts.min():.2f}, {u_pts.max():.2f}], longueur = {u_pts.max() - u_pts.min():.2f} m")
print(f"Étendue transversale v : [{v_pts.min():.2f}, {v_pts.max():.2f}], largeur = {v_pts.max() - v_pts.min():.2f} m")

# Profil transversal du toit (v_pts vs bh_bl)
print("\nProfil transversal précis du toit (v en m vs altitude H en m) :")
for v_slice in np.arange(math.floor(v_pts.min()), math.ceil(v_pts.max()), 0.5):
    m_sl = (v_pts >= v_slice) & (v_pts < v_slice + 0.5)
    if np.any(m_sl):
        print(f"  v in [{v_slice:+.1f}, {v_slice+0.5:+.1f}]: H max={bh_bl[m_sl].max():.2f}, H med={np.median(bh_bl[m_sl]):.2f}, H 10%={np.percentile(bh_bl[m_sl], 10):.2f}, n={np.sum(m_sl)}")

# Mur d'enceinte ouest
mur_coords = None
allee_coords = None
for feat in site['features']:
    nom = feat.get('properties', {}).get('nom')
    if nom == "Mur d'enceinte ouest":
        mur_coords = feat['geometry']['coordinates']
    elif nom == "Allée d'arrivée, depuis l'ouest":
        allee_coords = feat['geometry']['coordinates'][0]

mur_l93 = [l93(p[0], p[1]) for p in mur_coords]
mur_monde = [l93_vers_monde(*lp) for lp in mur_l93]
mur_bl = [(x, -z) for x, z in mur_monde]
print("\nCoordonnées Blender du mur d'enceinte ouest :")
for i, (bx, by) in enumerate(mur_bl):
    print(f"  M{i}: X={bx:.2f}, Y={by:.2f}")

# Allée d'arrivée
allee_bl = [(x, -z) for x, z in [l93_vers_monde(*l93(p[0], p[1])) for p in allee_coords]]
print("\nCoordonnées Blender de l'allée d'arrivée (début ouest) :")
for i, (bx, by) in enumerate(allee_bl[:3]):
    print(f"  A{i}: X={bx:.2f}, Y={by:.2f}")
for i, (bx, by) in enumerate(allee_bl[-2:]):
    print(f"  A{len(allee_bl)-2+i}: X={bx:.2f}, Y={by:.2f}")



