# -*- coding: utf-8 -*-
"""
Construction procédurale de l'Église du village (Neuvy-en-Champagne, z447 / bat[37]) dans Blender.

Sources :
- Photos de Hugues (`prive/photos-google/`) :
  - `20241224_164413.jpg` : façade ouest en pierre/roussard avec portail roman en plein cintre,
    clocher-mur à 2 baies campanaires (cloches) et girouette/croix au faîte, murs enduits ocre chaud,
    toits d'ardoise pentus sur nef et transept plus haut.
  - `20240401_162537.heic` : vue latérale sud montrant nef, décrochement du transept et baie en arc brisé.
- BD TOPO (`bat[37]`) + LiDAR HD IGN :
  - Centre croisée Blender : (-196,0 ; -388,5), axe nef Ouest -> Est (+3,5°)
  - Sol : 132,20 m NGF ; nef/chœur : égout 136,60 m, faîtage 140,40 m ; transept : égout 137,30 m, faîtage 141,90 m (+9,7 m)

Usage :
  blender --background --python maquette-3d/blender/eglise.py -- --cuire maquette-3d/blender/eglise.glb
"""

import bpy
import bmesh
import math
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1]) if "--cuire" in argv else None

# Repère local centré sur la croisée du transept (u = Ouest -> Est, v = Sud -> Nord)
CX, CY = -196.00, -388.50
ANG = math.radians(3.5)
UX, UY = math.cos(ANG), math.sin(ANG)
VX, VY = -UY, UX

def monde(u, v, z):
    return (CX + u * UX + v * VX, CY + u * UY + v * VY, z)

Z_SOL  = 132.20
Z_BASE = 130.50

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat_uni(nom, rgb, rugosite=0.88, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rugosite
        bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m

M_ENDUIT   = mat_uni("EG_Enduit",   (0.76, 0.59, 0.44), 0.90)  # enduit ocre chaud (photo crépuscule)
M_ROUSSARD = mat_uni("EG_Roussard", (0.58, 0.43, 0.30), 0.92)  # pierre roussard façade ouest & clocher
M_PIERRE   = mat_uni("EG_Pierre",   (0.80, 0.76, 0.68), 0.85)  # calcaire clair portail roman & chaînages
M_ARDOISE  = mat_uni("EG_Ardoise",  (0.20, 0.23, 0.27), 0.58)  # ardoise sombre
M_BOIS     = mat_uni("EG_Bois",     (0.24, 0.16, 0.11), 0.86)  # porte bois sombre
M_VITRAIL  = mat_uni("EG_Vitrail",  (0.22, 0.28, 0.34), 0.25, 0.1)
M_BRONZE   = mat_uni("EG_Bronze",   (0.22, 0.20, 0.16), 0.45, 0.75)
M_FER      = mat_uni("EG_Fer",      (0.12, 0.12, 0.13), 0.40, 0.85)

def creer_objet(nom, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def appliquer_uv(bm):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for lp in f.loops:
                co = lp.vert.co
                lp[uv_layer].uv = ((co.x - CX) * UX + (co.y - CY) * UY, (co.x - CX) * VX + (co.y - CY) * VY)
        else:
            tx, ty = -n.y, n.x; tl = math.hypot(tx, ty) or 1.0; tx /= tl; ty /= tl
            for lp in f.loops:
                co = lp.vert.co
                lp[uv_layer].uv = ((co.x - CX) * tx + (co.y - CY) * ty, co.z - Z_SOL)

def boite_uvz(nom, u0, u1, v0, v1, z0, z1, mat):
    bm = bmesh.new()
    pts = [
        monde(u0, v0, z0), monde(u1, v0, z0), monde(u1, v1, z0), monde(u0, v1, z0),
        monde(u0, v0, z1), monde(u1, v0, z1), monde(u1, v1, z1), monde(u0, v1, z1),
    ]
    vs = [bm.verts.new(p) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    appliquer_uv(bm)
    return creer_objet(nom, bm, mat)

def prisme_u(nom, profil_vz, u0, u1, mat):
    bm = bmesh.new()
    s0 = [bm.verts.new(monde(u0, v, z)) for v, z in profil_vz]
    s1 = [bm.verts.new(monde(u1, v, z)) for v, z in profil_vz]
    n = len(profil_vz)
    bm.faces.new(s0[::-1]); bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    appliquer_uv(bm)
    return creer_objet(nom, bm, mat)

def prisme_v(nom, profil_uz, v0, v1, mat):
    bm = bmesh.new()
    s0 = [bm.verts.new(monde(u, v0, z)) for u, z in profil_uz]
    s1 = [bm.verts.new(monde(u, v1, z)) for u, z in profil_uz]
    n = len(profil_uz)
    bm.faces.new(s0[::-1]); bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    appliquer_uv(bm)
    return creer_objet(nom, bm, mat)

# 1. NEF + CHOEUR (u de -13.5 à +10.2, demi-largeur 2.95 m)
H_EG_NEF, H_FA_NEF = 136.60, 140.40
W_NEF = 2.95
prisme_u("EG_Nef_Choeur_Murs",
         [(-W_NEF, Z_BASE), (W_NEF, Z_BASE), (W_NEF, H_EG_NEF), (0.0, H_FA_NEF - 0.1), (-W_NEF, H_EG_NEF)],
         -13.50, 10.20, M_ENDUIT)
deb = 0.28
prisme_u("EG_Nef_Choeur_Toit",
         [(-W_NEF - deb, H_EG_NEF - 0.30), (0.0, H_FA_NEF - 0.15), (W_NEF + deb, H_EG_NEF - 0.30),
          (W_NEF + deb, H_EG_NEF - 0.15), (0.0, H_FA_NEF), (-W_NEF - deb, H_EG_NEF - 0.15)],
         -13.70, 10.45, M_ARDOISE)

# 2. TRANSEPT PLUS HAUT (u de -3.2 à +3.4, v de -8.6 à +8.6)
H_EG_TR, H_FA_TR = 137.30, 141.90
U_TR0, U_TR1 = -3.20, 3.40
U_TRM = 0.5 * (U_TR0 + U_TR1)
prisme_v("EG_Transept_Murs",
         [(U_TR0, Z_BASE), (U_TR1, Z_BASE), (U_TR1, H_EG_TR), (U_TRM, H_FA_TR - 0.1), (U_TR0, H_EG_TR)],
         -8.60, 8.60, M_ENDUIT)
prisme_v("EG_Transept_Toit",
         [(U_TR0 - deb, H_EG_TR - 0.30), (U_TRM, H_FA_TR - 0.15), (U_TR1 + deb, H_EG_TR - 0.30),
          (U_TR1 + deb, H_EG_TR - 0.15), (U_TRM, H_FA_TR), (U_TR0 - deb, H_EG_TR - 0.15)],
         -8.85, 8.85, M_ARDOISE)

# 3. FAÇADE OUEST EN PIERRE/ROUSSARD + CLOCHER-MUR À 2 BAIES (u = -13.50)
boite_uvz("EG_Facade_Ouest_Bas", -13.68, -13.35, -W_NEF - 0.05, W_NEF + 0.05, Z_BASE, H_EG_NEF + 0.10, M_PIERRE)
prisme_u("EG_Facade_Ouest_Pignon",
         [(-W_NEF - 0.05, H_EG_NEF), (W_NEF + 0.05, H_EG_NEF), (0.0, H_FA_NEF + 0.10)],
         -13.68, -13.35, M_ROUSSARD)

# Portail roman en plein cintre (u = -13.68)
boite_uvz("EG_Portail_Piedroit_G", -13.86, -13.62, -1.35, -0.85, Z_BASE, Z_SOL + 2.45, M_PIERRE)
boite_uvz("EG_Portail_Piedroit_D", -13.86, -13.62,  0.85,  1.35, Z_BASE, Z_SOL + 2.45, M_PIERRE)
boite_uvz("EG_Portail_Porte",      -13.74, -13.58, -0.85,  0.85, Z_BASE, Z_SOL + 2.45, M_BOIS)
# Voussure romane en demi-cercle (12 segments)
bm_arc = bmesh.new()
n_a = 12
for i in range(n_a):
    a0 = math.pi * i / n_a; a1 = math.pi * (i + 1) / n_a
    r_in, r_out = 0.85, 1.42
    zc = Z_SOL + 2.45
    pts = [
        monde(-13.88, r_in * math.cos(a0), zc + r_in * math.sin(a0)),
        monde(-13.88, r_out * math.cos(a0), zc + r_out * math.sin(a0)),
        monde(-13.88, r_out * math.cos(a1), zc + r_out * math.sin(a1)),
        monde(-13.88, r_in * math.cos(a1), zc + r_in * math.sin(a1)),
        monde(-13.62, r_in * math.cos(a0), zc + r_in * math.sin(a0)),
        monde(-13.62, r_out * math.cos(a0), zc + r_out * math.sin(a0)),
        monde(-13.62, r_out * math.cos(a1), zc + r_out * math.sin(a1)),
        monde(-13.62, r_in * math.cos(a1), zc + r_in * math.sin(a1)),
    ]
    vs = [bm_arc.verts.new(p) for p in pts]
    for f in [(0,1,2,3), (7,6,5,4), (1,5,6,2), (0,4,7,3)]:
        bm_arc.faces.new([vs[k] for k in f])
creer_objet("EG_Portail_Voussure", bm_arc, M_PIERRE)

# Clocher-mur au-dessus de la façade ouest (2 baies campanaires + fronton triangulaire)
W_CL = 1.95
Z_CL0, Z_CL1, Z_CL2 = 138.20, 141.90, 143.75
# Socle du clocher-mur + 3 piliers encadrant les 2 baies (v in [-1.25,-0.25] et [0.25,1.25])
boite_uvz("EG_Clocher_Base",  -13.82, -12.65, -W_CL, W_CL, Z_CL0, 139.65, M_ROUSSARD)
boite_uvz("EG_Clocher_Pil_G", -13.82, -12.65, -W_CL, -1.25, 139.65, Z_CL1, M_PIERRE)
boite_uvz("EG_Clocher_Pil_M", -13.82, -12.65, -0.22,  0.22, 139.65, Z_CL1, M_PIERRE)
boite_uvz("EG_Clocher_Pil_D", -13.82, -12.65,  1.25,  W_CL, 139.65, Z_CL1, M_PIERRE)
prisme_u("EG_Clocher_Fronton",
         [(-W_CL - 0.08, Z_CL1), (W_CL + 0.08, Z_CL1), (0.0, Z_CL2)],
         -13.86, -12.62, M_ROUSSARD)
# 2 cloches en bronze dans les baies
for s in (-0.74, 0.74):
    boite_uvz(f"EG_Cloche_{int(s*10)}", -13.45, -13.00, s - 0.26, s + 0.26, 140.20, 141.05, M_BRONZE)
# Croix et girouette au sommet du clocher-mur
boite_uvz("EG_Croix_Mat",  -13.30, -13.20, -0.05, 0.05, Z_CL2 - 0.05, Z_CL2 + 1.35, M_FER)
boite_uvz("EG_Croix_Bras", -13.30, -13.20, -0.38, 0.38, Z_CL2 + 0.82, Z_CL2 + 0.92, M_FER)

# 4. BAIES LATÉRALES EN ARC BRISÉ (nef sud/nord & transept)
for u_f in (-9.8, -6.2):
    for sv in (-1, 1):
        v0 = sv * W_NEF - (0.04 if sv > 0 else 0.05)
        v1 = sv * W_NEF + (0.05 if sv > 0 else 0.04)
        boite_uvz(f"EG_FenNef_{int(u_f)}_{sv}_Cadre", u_f - 0.55, u_f + 0.55, v0, v1, Z_SOL + 1.85, Z_SOL + 3.65, M_PIERRE)
        boite_uvz(f"EG_FenNef_{int(u_f)}_{sv}_Vitre", u_f - 0.40, u_f + 0.40, v0 - 0.01, v1 + 0.01, Z_SOL + 1.98, Z_SOL + 3.52, M_VITRAIL)
for sv in (-1, 1):
    v0 = sv * 8.60 - (0.04 if sv > 0 else 0.05)
    v1 = sv * 8.60 + (0.05 if sv > 0 else 0.04)
    boite_uvz(f"EG_FenTr_{sv}_Cadre", U_TRM - 0.70, U_TRM + 0.70, v0, v1, Z_SOL + 2.00, Z_SOL + 4.10, M_PIERRE)
    boite_uvz(f"EG_FenTr_{sv}_Vitre", U_TRM - 0.52, U_TRM + 0.52, v0 - 0.01, v1 + 0.01, Z_SOL + 2.15, Z_SOL + 3.95, M_VITRAIL)

if CUIRE:
    os.makedirs(os.path.dirname(CUIRE), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=CUIRE, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT')
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")
