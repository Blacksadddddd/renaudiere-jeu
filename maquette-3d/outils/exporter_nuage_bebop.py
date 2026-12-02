"""Exporte le nuage de points dense Bebop 2 calé du château pour :
1. Fichier standard PLY (chateau-dense-bebop.ply) pour CloudCompare, Blender, MeshLab.
2. Visualiseur 3D interactif dans le navigateur (nuage_bebop_donnees.js).
"""
import os, sys, json, base64
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CALAGE = os.path.join(RACINE, 'prive', 'drone', 'bebop', 'calage')
SORTIE = os.path.join(RACINE, 'maquette-3d')

cal = np.load(os.path.join(CALAGE, 'bebop_calage.npz'))
s = float(cal['s'])
R = cal['R']
t = cal['t']
c_S = cal['c_S']
B = cal['B']

ply_path = os.path.join(RACINE, 'prive', 'drone', 'bebop', 'dense', 'fused_bebop.ply')
print(f'Lecture de {ply_path}...')
with open(ply_path, 'rb') as f:
    while True:
        l = f.readline().decode().strip()
        if l.startswith('element vertex'): n = int(l.split()[2])
        if l == 'end_header': break
    dt = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4'),
                   ('nx', '<f4'), ('ny', '<f4'), ('nz', '<f4'),
                   ('r', 'u1'), ('g', 'u1'), ('b', 'u1')])
    arr = np.fromfile(f, dtype=dt, count=n)

P = np.column_stack([arr['x'], arr['y'], arr['z']]).astype(np.float64)
Norms = np.column_stack([arr['nx'], arr['ny'], arr['nz']]).astype(np.float64)
C = np.column_stack([arr['r'], arr['g'], arr['b']])

# Transformation rigide + échelle :
# 1. Mise de niveau : Pl = P @ B.T
# 2. Centrage : Pl_c = Pl - c_S
# 3. Similitude ICP : X = s * Pl_c @ R.T + t
# Normales : N_cale = Norms @ B.T @ R.T
Pl = P @ B.T
X = s * (Pl - c_S) @ R.T + t
N_cale = Norms @ B.T @ R.T

# Filtrer sur le domaine immédiat du château (façades, toitures, cour)
# X[:, 0] = Est, X[:, 1] = Nord, X[:, 2] = NGF
mask = (X[:, 0] > -35) & (X[:, 0] < 35) & (X[:, 1] > -30) & (X[:, 1] < 30) & (X[:, 2] > 118.0) & (X[:, 2] < 145.0)

pts_x = X[mask]
pts_n = N_cale[mask]
pts_c = C[mask]
nb_total = len(pts_x)
print(f'Points Bebop calés dans l\'emprise château : {nb_total} / {n}')

# 1. Sauvegarde PLY standard complet
ply_out = os.path.join(SORTIE, 'chateau-dense-bebop.ply')
print(f'Écriture de {ply_out}...')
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
with open(ply_out, 'wb') as f:
    f.write(header.encode('ascii'))
    dt_out = np.dtype([
        ('x', '<f4'), ('y', '<f4'), ('z', '<f4'),
        ('nx', '<f4'), ('ny', '<f4'), ('nz', '<f4'),
        ('r', 'u1'), ('g', 'u1'), ('b', 'u1')
    ])
    arr_out = np.zeros(nb_total, dtype=dt_out)
    arr_out['x'] = pts_x[:, 0]
    arr_out['y'] = pts_x[:, 1]
    arr_out['z'] = pts_x[:, 2]
    arr_out['nx'] = pts_n[:, 0]
    arr_out['ny'] = pts_n[:, 1]
    arr_out['nz'] = pts_n[:, 2]
    arr_out['r'] = pts_c[:, 0]
    arr_out['g'] = pts_c[:, 1]
    arr_out['b'] = pts_c[:, 2]
    arr_out.tofile(f)
print(f'PLY Bebop calé écrit ({os.path.getsize(ply_out) / 1024 / 1024:.1f} Mo)')

# 2. Export nuage_bebop_donnees.js pour WebGL
# Sous-échantillonnage 1 sur 2 si > 800k points pour préserver un framerate 60 FPS
step = 2 if nb_total > 800000 else 1
sub_x = pts_x[::step].astype(np.float32)
sub_c = pts_c[::step].astype(np.uint8)
nb_sub = len(sub_x)

three_x = sub_x[:, 0] - 1.1
three_y = sub_x[:, 2] - 122.40
three_z = -(sub_x[:, 1] - (-1.0))
alt_ngf = sub_x[:, 2]

record_dt = np.dtype([
    ('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('alt', '<f4'),
    ('r', 'u1'), ('g', 'u1'), ('b', 'u1'), ('pad', 'u1')
])
rec = np.zeros(nb_sub, dtype=record_dt)
rec['x'] = three_x
rec['y'] = three_y
rec['z'] = three_z
rec['alt'] = alt_ngf
rec['r'] = sub_c[:, 0]
rec['g'] = sub_c[:, 1]
rec['b'] = sub_c[:, 2]

raw_bytes = rec.tobytes()
b64_str = base64.b64encode(raw_bytes).decode('ascii')

js_path = os.path.join(SORTIE, 'nuage_bebop_donnees.js')
meta = {
    'count': nb_sub,
    'ground_ngf': 122.40,
    'alt_min': float(np.round(alt_ngf.min(), 2)),
    'alt_max': float(np.round(alt_ngf.max(), 2)),
    'source': 'Drone Parrot Bebop 2 (octobre 2019)'
}
with open(js_path, 'w', encoding='utf-8') as f:
    f.write('// Nuage dense Bebop 2 du château de la Renaudière calé sur LiDAR IGN HD\n')
    f.write(f'window.NUAGE_BEBOP_METADATA = {json.dumps(meta)};\n')
    f.write(f'window.NUAGE_BEBOP_DONNEES_B64 = "{b64_str}";\n')

print(f'nuage_bebop_donnees.js écrit ({nb_sub} points, {os.path.getsize(js_path) / 1024 / 1024:.1f} Mo)')
