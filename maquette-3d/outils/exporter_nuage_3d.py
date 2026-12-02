"""Exporte le nuage de points dense calé du château pour :
1. Fichier standard PLY (chateau-dense.ply) pour CloudCompare, Blender, MeshLab.
2. Visualiseur 3D interactif dans le navigateur (nuage-3d.html + nuage_donnees.js).
"""
import os, sys, json, base64
import numpy as np

RACINE = r"C:/Users/hugue/Projets/renaudiere-3d"
CALAGE = os.path.join(RACINE, "prive/drone/test1/calage")
SORTIE = os.path.join(RACINE, "maquette-3d")

print("Chargement de t3_nuage.npz et t1_dense_cale2.npy...")
T = np.load(os.path.join(CALAGE, "t3_nuage.npz"))
X = T["X"]
N = T["N"]
cale = np.load(os.path.join(CALAGE, "t1_dense_cale2.npy"), mmap_mode="r")
C = cale[:, 3:6].astype(np.uint8)

# Zone du château élargie aux façades et abords immédiats
# X: Est (+), Ouest (-)
# Y: Nord (+), Sud (-)
# Z: Altitude NGF
mask = (X[:, 0] > -26) & (X[:, 0] < 26) & (X[:, 1] > -22) & (X[:, 1] < 22) & (X[:, 2] > 118.0) & (X[:, 2] < 144.5)
pts_chateau_x = X[mask]
pts_chateau_n = N[mask]
pts_chateau_c = C[mask]
nb_total = len(pts_chateau_x)
print(f"Points extraits sur le château : {nb_total}")

# 1. Export PLY binaire complet (standard CloudCompare / Blender)
ply_path = os.path.join(SORTIE, "chateau-dense.ply")
print(f"Écriture de {ply_path}...")
header = f"""ply
format binary_little_endian 1.0
element vertex {nb_total}
property float x
property float y
property float z
property float nx
property float ny
property float nz
property uchar red
property uchar green
property uchar blue
end_header
"""
with open(ply_path, "wb") as f:
    f.write(header.encode("ascii"))
    dt = np.dtype([
        ("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
        ("nx", "<f4"), ("ny", "<f4"), ("nz", "<f4"),
        ("r", "u1"), ("g", "u1"), ("b", "u1")
    ])
    arr = np.zeros(nb_total, dtype=dt)
    arr["x"] = pts_chateau_x[:, 0]
    arr["y"] = pts_chateau_x[:, 1]
    arr["z"] = pts_chateau_x[:, 2]
    arr["nx"] = pts_chateau_n[:, 0]
    arr["ny"] = pts_chateau_n[:, 1]
    arr["nz"] = pts_chateau_n[:, 2]
    arr["r"] = pts_chateau_c[:, 0]
    arr["g"] = pts_chateau_c[:, 1]
    arr["b"] = pts_chateau_c[:, 2]
    arr.tofile(f)
print(f"PLY écrit ({os.path.getsize(ply_path) / 1024 / 1024:.1f} Mo)")

# 2. Export nuage_donnees.js pour le visualiseur WebGL
# Sous-échantillonnage 1 point sur 2 pour une fluidité absolue à 60 FPS (~400k points)
step = 2
sub_x = pts_chateau_x[::step].astype(np.float32)
sub_c = pts_chateau_c[::step].astype(np.uint8)
nb_sub = len(sub_x)

# Repère Three.js :
# X = X_lidar - 1.1 (Est > 0, Ouest < 0)
# Y = Z_lidar - 122.4 (Altitude au-dessus du sol du château, Haut > 0)
# Z = -(Y_lidar - (-1.0)) = -Y_lidar - 1.0 (Sud > 0, Nord < 0)
three_x = sub_x[:, 0] - 1.1
three_y = sub_x[:, 2] - 122.40
three_z = -(sub_x[:, 1] - (-1.0))
alt_ngf = sub_x[:, 2]

# Structure binaire compacte par point :
# posX (f32: 4b), posY (f32: 4b), posZ (f32: 4b), alt (f32: 4b), R (u8: 1b), G (u8: 1b), B (u8: 1b), pad (u8: 1b)
# Total: 20 octets par point
record_dt = np.dtype([
    ("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("alt", "<f4"),
    ("r", "u1"), ("g", "u1"), ("b", "u1"), ("pad", "u1")
])
rec = np.zeros(nb_sub, dtype=record_dt)
rec["x"] = three_x
rec["y"] = three_y
rec["z"] = three_z
rec["alt"] = alt_ngf
rec["r"] = sub_c[:, 0]
rec["g"] = sub_c[:, 1]
rec["b"] = sub_c[:, 2]

raw_bytes = rec.tobytes()
b64_str = base64.b64encode(raw_bytes).decode("ascii")

js_path = os.path.join(SORTIE, "nuage_donnees.js")
print(f"Écriture de {js_path} ({nb_sub} points)...")
with open(js_path, "w", encoding="utf-8") as f:
    f.write(f"// Nuage dense photogrammétrique du château de la Renaudière calé sur LiDAR IGN HD\n")
    f.write(f"window.NUAGE_METADATA = {{ count: {nb_sub}, ground_ngf: 122.40, alt_min: {float(alt_ngf.min()):.2f}, alt_max: {float(alt_ngf.max()):.2f} }};\n")
    f.write(f'window.NUAGE_DONNEES_B64 = "{b64_str}";\n')
print(f"JS écrit ({os.path.getsize(js_path) / 1024 / 1024:.1f} Mo)")
