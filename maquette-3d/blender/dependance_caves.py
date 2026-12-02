# -*- coding: utf-8 -*-
"""
Construction procédurale de la Dépendance-Caves (corps principal, aile nord-ouest et auvent est) dans Blender.

Sources :
- Nuage LiDAR HD IGN brut (`prive/drone/test1/calage/lidar150.npy`, repère x est, z sud, y altitude) :
  - Sol cour ouest : 124,11 m NGF ; sol sous l'auvent est : 122,87 m NGF
  - Corps principal : orientation 14,5° Ouest du Nord, 8,95 × 5,30 m (u = -5,7..3,25 m, v = -2,0..3,3 m),
    égout 128,45 m (soit ~4,35 m au-dessus de la cour ouest), faîtage 131,35 m (pente ~47,6°)
  - Aile nord-ouest : 6,55 × 5,30 m (u = 3,25..9,8 m, v = -2,0..3,3 m), égout 126,85 m, faîtage 128,85 m
  - Auvent est : 10,50 × 4,50 m (u = -5,4..-0,9 m, v = 3,3..13,8 m), toit monopente ardoise montant du sud 125,70 m vers le nord 127,30 m (pente ~19,6°)
- Photo de référence (Hugues, 13 nov. 2026) : toitures en ardoises sur les trois volumes,
  2 chatières coniques en zinc sur le versant ouest, grande porte rouge, 2 petites fenêtres,
  gerbière à l'étage, porte cintrée et lucarne sur l'aile nord-ouest, 4 poteaux bois sur l'auvent.

Usage :
  blender --background --python maquette-3d/blender/dependance_caves.py -- <dossier> --cuire maquette-3d/blender/dependance-caves.glb
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos_args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--cuire")]
SORTIE = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("rendus-caves")
CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1]) if "--cuire" in argv else None
os.makedirs(SORTIE, exist_ok=True)

# --- Repère local (u, v, h) calé sur le LiDAR HD ---
# u : Sud -> Nord le long du faîtage principal (14,5° Ouest du Nord)
# v : Ouest -> Est perpendiculaire
OX, OZ = 18.00, -90.00
ANG = math.radians(14.51)
SNX, SNZ = -math.sin(ANG), -math.cos(ANG)  # Sud -> Nord
WEX, WEZ =  math.cos(ANG), -math.sin(ANG)  # Ouest -> Est
SOL_W = 124.10
SOL_E = 122.90


def uvh_monde(u, v, h):
    x = OX + u * SNX + v * WEX
    z = OZ + u * SNZ + v * WEZ
    return (x, -z, h)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def creer_materiau(nom, rgb, rugosite=0.85, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rugosite
        bsdf.inputs["Metallic"].default_value = metal
    return m


M_PIERRE    = creer_materiau("CAVE_PierreRoussard", (0.48, 0.35, 0.24), 0.92)
M_ROUSSARD  = creer_materiau("CAVE_QuoinsRoussard", (0.34, 0.23, 0.16), 0.92)
M_ARDOISE   = creer_materiau("CAVE_Ardoise",        (0.20, 0.23, 0.27), 0.58)
M_BOIS      = creer_materiau("CAVE_BoisAncien",     (0.28, 0.21, 0.16), 0.85)
M_PORTE_RGE = creer_materiau("CAVE_PorteRouge",     (0.54, 0.18, 0.15), 0.72)
M_ZINC      = creer_materiau("CAVE_Zinc",           (0.55, 0.58, 0.62), 0.40, 0.65)
M_OMBRE     = creer_materiau("CAVE_Ombre",          (0.08, 0.07, 0.06), 0.95)


def creer_objet_bm(nom, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x, co.y)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y, co.z)
            else:
                loop[uv_layer].uv = (co.x, co.z)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    me.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


def boite_uv(nom, u0, u1, v0, v1, h0, h1, mat):
    bm = bmesh.new()
    pts = [(u0, v0, h0), (u1, v0, h0), (u1, v1, h0), (u0, v1, h0),
           (u0, v0, h1), (u1, v0, h1), (u1, v1, h1), (u0, v1, h1)]
    vs = [bm.verts.new(uvh_monde(*p)) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]:
        bm.faces.new([vs[i] for i in f])
    return creer_objet_bm(nom, bm, mat)


def prisme_u(nom, u0, u1, v0, v1, v_f, h_bas, h_egout, h_faite, mat):
    bm = bmesh.new()
    prof = [(v0, h_bas), (v1, h_bas), (v1, h_egout), (v_f, h_faite), (v0, h_egout)]
    n = len(prof)
    vs = [bm.verts.new(uvh_monde(u0, v, h)) for v, h in prof] + [bm.verts.new(uvh_monde(u1, v, h)) for v, h in prof]
    bm.faces.new([vs[i] for i in range(n - 1, -1, -1)])
    bm.faces.new([vs[n + i] for i in range(n)])
    for i in range(n):
        bm.faces.new([vs[i], vs[n + i], vs[n + (i + 1) % n], vs[(i + 1) % n]])
    return creer_objet_bm(nom, bm, mat)


def toit_u(nom, u0, u1, v0, v1, v_f, h_eg, h_f, mat, ep=0.14):
    bm = bmesh.new()
    for s, (va, vb) in enumerate([(v0, v_f), (v_f, v1)]):
        ha, hb = (h_eg, h_f) if s == 0 else (h_f, h_eg)
        pts = [(u0, va, ha), (u1, va, ha), (u1, vb, hb), (u0, vb, hb),
               (u0, va, ha + ep), (u1, va, ha + ep), (u1, vb, hb + ep), (u0, vb, hb + ep)]
        vs = [bm.verts.new(uvh_monde(*p)) for p in pts]
        for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]:
            bm.faces.new([vs[i] for i in f])
    return creer_objet_bm(nom, bm, mat)


# --- 1. Corps principal (Cave / Grenier) ---
U0, U1 = -5.7, 3.25
V0, V1, VF = -2.0, 3.3, 0.65
H_EG, H_FA = 128.45, 131.35
prisme_u("Cave_Corps", U0, U1, V0, V1, VF, SOL_E - 0.5, H_EG, H_FA, M_PIERRE)
toit_u("Cave_Toit_Principal", U0 - 0.25, U1 + 0.25, V0 - 0.30, V1 + 0.30, VF, H_EG - 0.25, H_FA, M_ARDOISE)

# Chaînes d'angle en roussard sombre (angle sud-ouest)
for k in range(8):
    hz = SOL_W + k * 0.48
    du = 0.55 if k % 2 == 0 else 0.35
    boite_uv(f"Cave_Quoin_SW_{k}", U0 - 0.03, U0 + du, V0 - 0.03, V0 + 0.35, hz, hz + 0.38, M_ROUSSARD)

# Grande porte rouge, gerbière au-dessus et 2 petites fenêtres sur la façade ouest
boite_uv("Cave_Porte_Rouge", -2.1, -0.5, V0 - 0.06, V0 + 0.04, SOL_W, SOL_W + 2.10, M_PORTE_RGE)
boite_uv("Cave_Linteau_Porte", -2.25, -0.35, V0 - 0.08, V0 + 0.04, SOL_W + 2.10, SOL_W + 2.32, M_ROUSSARD)
boite_uv("Cave_Gerbiere", -1.9, -0.7, V0 - 0.06, V0 + 0.04, SOL_W + 2.75, SOL_W + 4.15, M_BOIS)
for name, uf in [("Cave_Fen_S", -3.9), ("Cave_Fen_N", 0.9)]:
    boite_uv(name, uf - 0.30, uf + 0.30, V0 - 0.05, V0 + 0.04, SOL_W + 1.05, SOL_W + 1.85, M_OMBRE)
    boite_uv(name + "_Linteau", uf - 0.42, uf + 0.42, V0 - 0.07, V0 + 0.04, SOL_W + 1.85, SOL_W + 2.02, M_ROUSSARD)

# 2 chatières coniques en zinc sur le versant ouest
for i, uc in enumerate([-3.4, 0.8]):
    vc = -0.3
    hc = (H_EG - 0.25) + (vc - (V0 - 0.30)) / (VF - (V0 - 0.30)) * (H_FA - (H_EG - 0.25))
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.02, depth=0.65)
    for v in bm.verts:
        v.co = Vector(uvh_monde(uc + v.co.x, vc + v.co.y * 0.7, hc + v.co.z * 0.55 + 0.10))
    creer_objet_bm(f"Cave_Chatiere_{i}", bm, M_ZINC)


# --- 2. Aile Nord-Ouest ---
UN0, UN1 = 3.25, 9.8
VN0, VN1, VNF = -2.0, 3.3, 0.65
HN_EG, HN_FA = 126.85, 128.85
prisme_u("Bergerie_Corps", UN0, UN1, VN0, VN1, VNF, SOL_E - 0.5, HN_EG, HN_FA, M_PIERRE)
toit_u("Bergerie_Toit", UN0, UN1 + 0.25, VN0 - 0.25, VN1 + 0.25, VNF, HN_EG - 0.15, HN_FA, M_ARDOISE)

# Porte cintrée côté ouest et lucarne sur le versant ouest
boite_uv("Bergerie_Porte_Cintree", 5.2, 6.6, VN0 - 0.06, VN0 + 0.04, SOL_W, SOL_W + 2.05, M_OMBRE)
boite_uv("Bergerie_Lucarne_Corps", 5.3, 6.5, VN0 + 0.05, VN0 + 1.35, HN_EG - 0.1, HN_EG + 1.15, M_PIERRE)
toit_u("Bergerie_Lucarne_Toit", 5.15, 6.65, VN0 - 0.15, VN0 + 1.50, VN0 + 0.65, HN_EG + 1.10, HN_EG + 1.65, M_ARDOISE, ep=0.08)


# --- 3. Auvent Est (ouvert au sud sur 4 poteaux bois, toit monopente en ardoise montant vers le nord) ---
UA0, UA1 = -5.4, -0.9
VA0, VA1 = 3.3, 13.8
HA_S, HA_N = 125.70, 127.30

# Mur nord (haut) en pierre
boite_uv("Auvent_Mur_Nord", UA1 - 0.45, UA1, VA0, VA1, SOL_E - 0.3, HA_N, M_PIERRE)
# Mur pignon est trapézoïdal suivant la pente du toit monopente
bm_est = bmesh.new()
prof_est = [(UA0, SOL_E - 0.3), (UA1, SOL_E - 0.3), (UA1, HA_N), (UA0, HA_S)]
vs_est = [bm_est.verts.new(uvh_monde(u, VA1 - 0.45, h)) for u, h in prof_est] + \
         [bm_est.verts.new(uvh_monde(u, VA1, h)) for u, h in prof_est]
bm_est.faces.new([vs_est[i] for i in range(3, -1, -1)])
bm_est.faces.new([vs_est[4 + i] for i in range(4)])
for i in range(4):
    bm_est.faces.new([vs_est[i], vs_est[4 + i], vs_est[4 + (i + 1) % 4], vs_est[(i + 1) % 4]])
creer_objet_bm("Auvent_Mur_Est", bm_est, M_PIERRE)

# 4 poteaux bois sur dés de pierre le long de la façade sud ouverte (côté bas)
for k, vp in enumerate([4.8, 7.6, 10.4, 13.1]):
    boite_uv(f"Auvent_De_{k}", UA0, UA0 + 0.40, vp - 0.20, vp + 0.20, SOL_E, SOL_E + 0.35, M_ROUSSARD)
    boite_uv(f"Auvent_Poteau_{k}", UA0 + 0.08, UA0 + 0.32, vp - 0.12, vp + 0.12, SOL_E + 0.35, HA_S - 0.05, M_BOIS)
boite_uv("Auvent_Sabliere", UA0 + 0.06, UA0 + 0.34, VA0, VA1, HA_S - 0.18, HA_S, M_BOIS)

# Toit monopente ardoise (pente montante du sud UA0=125.70 m vers le nord UA1=127.30 m)
pente_auv = (HA_N - HA_S) / (UA1 - UA0)
u_deb_s, u_deb_n = UA0 - 0.25, UA1 + 0.20
h_deb_s = HA_S + (u_deb_s - UA0) * pente_auv
h_deb_n = HA_N + (u_deb_n - UA1) * pente_auv
bm_auv = bmesh.new()
pts_auv = [(u_deb_s, VA0, h_deb_s), (u_deb_n, VA0, h_deb_n), (u_deb_n, VA1 + 0.25, h_deb_n), (u_deb_s, VA1 + 0.25, h_deb_s),
           (u_deb_s, VA0, h_deb_s + 0.12), (u_deb_n, VA0, h_deb_n + 0.12), (u_deb_n, VA1 + 0.25, h_deb_n + 0.12), (u_deb_s, VA1 + 0.25, h_deb_s + 0.12)]
vs_auv = [bm_auv.verts.new(uvh_monde(*p)) for p in pts_auv]
for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]:
    bm_auv.faces.new([vs_auv[i] for i in f])
creer_objet_bm("Auvent_Toit_Ardoise", bm_auv, M_ARDOISE)


if CUIRE:
    bpy.ops.export_scene.gltf(filepath=CUIRE, export_format='GLB', use_selection=False, export_apply=True)
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")
