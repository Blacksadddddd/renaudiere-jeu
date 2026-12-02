# -*- coding: utf-8 -*-
"""
Construction procédurale du Chenil de la Renaudière dans Blender.

Sources :
- LiDAR HD IGN brut (sol à 127,43 m NGF, dalles 0475 et 0476)
- Précisions de Hugues (QUESTIONS.md) :
  "Le chenil fait environ 4 m sur 4 m, et environ 4 m de haut (bien plus petit que le volume IGN)."

Usage :
  blender --background --python maquette-3d/blender/chenil.py -- <dossier> [--cuire maquette-3d/blender/chenil.glb]
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos_args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--cuire")]
SORTIE = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("rendus-chenil")
CUIRE = None
if "--cuire" in argv:
    CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1])
os.makedirs(SORTIE, exist_ok=True)

# Repère : x = -73.30, z = -56.80, sol = 127.43 m NGF
# Orientation dans l'axe de la clairière (légère rotation d'environ 15°)
OX, OZ, SOL = -73.30, -56.80, 127.43
ANGLE = math.radians(15.0)
COS_A, SIN_A = math.cos(ANGLE), math.sin(ANGLE)

def monde(u, v, h):
    x = OX + u * COS_A - v * SIN_A
    z = OZ + u * SIN_A + v * COS_A
    return (x, -z, h)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def creer_materiau(nom, couleur_base, rugosite=0.8):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*couleur_base, 1.0)
        bsdf.inputs["Roughness"].default_value = rugosite
    return m

M_PIERRE = creer_materiau("Chenil_Pierre", (0.56, 0.45, 0.35), 0.9)
M_ENDUIT = creer_materiau("Chenil_Enduit", (0.78, 0.72, 0.60), 0.85)
M_ARDOISE= creer_materiau("Chenil_Ardoise", (0.24, 0.26, 0.28), 0.5)
M_FER    = creer_materiau("Chenil_FerNoir", (0.15, 0.15, 0.15), 0.4)
M_BOIS   = creer_materiau("Chenil_Bois", (0.42, 0.30, 0.20), 0.8)

def ajouter_boite(nom, coords_min, coords_max, mat):
    u0, v0, h0 = coords_min
    u1, v1, h1 = coords_max
    mesh = bpy.data.meshes.new(nom)
    bm = bmesh.new()
    coins = [
        (u0, v0, h0), (u1, v0, h0), (u1, v1, h0), (u0, v1, h0),
        (u0, v0, h1), (u1, v0, h1), (u1, v1, h1), (u0, v1, h1)
    ]
    verts = [bm.verts.new(monde(*c)) for c in coins]
    faces = [
        (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
        (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)
    ]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(nom, mesh)
    scene.collection.objects.link(obj)
    return obj

# 1. Bâtiment carré 4m x 4m
H_EGOUT = SOL + 2.75
H_FAITE = SOL + 4.05

# Murs
ajouter_boite("Chenil_Murs", (-2.0, -2.0, SOL), (2.0, 2.0, H_EGOUT), M_ENDUIT)
# Soubassement pierre
ajouter_boite("Chenil_Plinthe", (-2.05, -2.05, SOL), (2.05, 2.05, SOL + 0.45), M_PIERRE)

# Pignons est et ouest
for u_pig in [-2.0, 2.0]:
    mesh_pig = bpy.data.meshes.new(f"Chenil_Pignon_{u_pig}")
    bm = bmesh.new()
    p0 = bm.verts.new(monde(u_pig, -2.0, H_EGOUT))
    p1 = bm.verts.new(monde(u_pig, 2.0, H_EGOUT))
    p2 = bm.verts.new(monde(u_pig, 0.0, H_FAITE))
    bm.faces.new([p0, p1, p2] if u_pig > 0 else [p0, p2, p1])
    bm.to_mesh(mesh_pig)
    bm.free()
    mesh_pig.materials.append(M_ENDUIT)
    obj_p = bpy.data.objects.new(f"Chenil_Pignon_{u_pig}", mesh_pig)
    scene.collection.objects.link(obj_p)

# Toit à 2 versants (débord de 0,20 m)
mesh_toit = bpy.data.meshes.new("Chenil_Toit")
bm = bmesh.new()
p_g0 = bm.verts.new(monde(-2.2, -2.2, H_EGOUT - 0.05))
p_g1 = bm.verts.new(monde(2.2, -2.2, H_EGOUT - 0.05))
p_f0 = bm.verts.new(monde(-2.2, 0.0, H_FAITE + 0.05))
p_f1 = bm.verts.new(monde(2.2, 0.0, H_FAITE + 0.05))
p_d0 = bm.verts.new(monde(-2.2, 2.2, H_EGOUT - 0.05))
p_d1 = bm.verts.new(monde(2.2, 2.2, H_EGOUT - 0.05))
bm.faces.new([p_g0, p_g1, p_f1, p_f0])
bm.faces.new([p_f0, p_f1, p_d1, p_d0])
bm.to_mesh(mesh_toit)
bm.free()
mesh_toit.materials.append(M_ARDOISE)
obj_t = bpy.data.objects.new("Chenil_Toit", mesh_toit)
scene.collection.objects.link(obj_t)

# Porte en bois
ajouter_boite("Chenil_Porte", (-0.45, -2.08, SOL), (0.45, -1.95, SOL + 1.95), M_BOIS)

# 2. Enclos extérieur maçonné avec grille (3 m vers le sud)
# Muret bas en pierre roussard
ajouter_boite("Chenil_Muret_Est", (1.8, -5.0, SOL), (2.05, -2.0, SOL + 0.60), M_PIERRE)
ajouter_boite("Chenil_Muret_Ouest", (-2.05, -5.0, SOL), (-1.8, -2.0, SOL + 0.60), M_PIERRE)
ajouter_boite("Chenil_Muret_Sud", (-2.05, -5.0, SOL), (2.05, -4.8, SOL + 0.60), M_PIERRE)

# Grillage / barreaux métalliques sur muret
for u_b in [-1.9, -1.0, 0.0, 1.0, 1.9]:
    ajouter_boite(f"Chenil_Grille_Sud_{u_b}", (u_b - 0.03, -4.92, SOL + 0.60), (u_b + 0.03, -4.88, SOL + 1.80), M_FER)
for v_b in [-4.0, -3.0]:
    ajouter_boite(f"Chenil_Grille_E_{v_b}", (1.90, v_b - 0.03, SOL + 0.60), (1.96, v_b + 0.03, SOL + 1.80), M_FER)
    ajouter_boite(f"Chenil_Grille_W_{v_b}", (-1.96, v_b - 0.03, SOL + 0.60), (-1.90, v_b + 0.03, SOL + 1.80), M_FER)

# Main courante de clôture
ajouter_boite("Chenil_Lisse_Sud", (-2.0, -4.93, SOL + 1.78), (2.0, -4.87, SOL + 1.82), M_FER)
ajouter_boite("Chenil_Lisse_Est", (1.90, -4.93, SOL + 1.78), (1.96, -2.0, SOL + 1.82), M_FER)
ajouter_boite("Chenil_Lisse_Ouest", (-1.96, -4.93, SOL + 1.78), (-1.90, -2.0, SOL + 1.82), M_FER)

# 3. Export GLB
if CUIRE:
    bpy.ops.export_scene.gltf(
        filepath=CUIRE,
        export_format='GLB',
        use_selection=False,
        export_apply=True
    )
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")

# Rendu de contrôle
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 800

cam = bpy.data.objects.new("CamChenil", bpy.data.cameras.new("CamChenil"))
cam.data.lens = 35
scene.collection.objects.link(cam)
cam.location = Vector((OX + 7, -(OZ - 8), SOL + 4))
cam.rotation_euler = (Vector((OX, -OZ, SOL + 1.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.filepath = os.path.join(SORTIE, "chenil-vue.png")
bpy.ops.render.render(write_still=True)
