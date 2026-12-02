# -*- coding: utf-8 -*-
"""
Construction procédurale de la Grange à bois (au sud-ouest du grand hangar, le long de l'allée nord) dans Blender.

Sources :
- Photo drone : `sources/photos/aerien/drone-2017-IMG0184-batiments-au-nord.jpg`
  - Longue grange traditionnelle sarthoise en pierre/enduit clair, toit à deux pans en tuiles plates anciennes
    brun-rouge patiné avec faîtière claire, ouvertures/baies de grange sombres en façade sud côté pré/bois.
- LiDAR HD IGN (`lidar-hd-mns-altitudes.bil` / `mnt`) + BD TOPO (`bat[57]`) :
  - Centre Blender : (-107,20 ; 153,81), axe longitudinal U à +2,02° de l'Est
  - Emprise : 17,30 m (longueur) × 5,85 m (largeur)
  - Sol : 128,30 m NGF ; égouts : 131,85 m (+3,55 m) ; faîtage : 134,40 m (+6,10 m, pente ~41,1°)
    (corrige l'erreur BD TOPO de 10,9 m due à l'arbre surplombant l'extrémité est).

Usage :
  blender --background --python maquette-3d/blender/grange_bois.py -- --cuire maquette-3d/blender/grange-bois.glb
"""

import bpy
import bmesh
import math
import os
import sys

# ======================================================================================================
# 1. ARGUMENTS CLI
# ======================================================================================================
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CUIRE = None
if "--cuire" in argv:
    CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1])

# ======================================================================================================
# 2. REPÈRE LOCAL CALÉ SUR LE LIDAR HD ET BD TOPO (bat[57])
# ======================================================================================================
CX, CY = -107.20, 153.81
ANG = math.radians(2.02)
UX, UY = math.cos(ANG), math.sin(ANG)      # Ouest -> Est
VX, VY = -UY, UX                            # Sud -> Nord

def monde(u, v, z):
    return (CX + u * UX + v * VX, CY + u * UY + v * VY, z)

Z_SOL   = 128.30
Z_BASE  = 127.00
HALF_L  = 8.65      # longueur 17,30 m
HALF_W  = 2.925     # largeur 5,85 m
H_EGOUT = 131.85    # +3,55 m
H_FAITE = 134.40    # +6,10 m
PENTE   = (H_FAITE - H_EGOUT) / HALF_W

def z_toit(v):
    return H_FAITE - abs(v) * PENTE

# ======================================================================================================
# 3. SCÈNE ET MATÉRIAUX
# ======================================================================================================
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

M_ENDUIT   = mat_uni("GB_Enduit",   (0.76, 0.72, 0.64), 0.90)  # enduit chaux / pierre claire (photo drone)
M_PIERRE   = mat_uni("GB_Pierre",   (0.66, 0.61, 0.52), 0.88)  # chaînages d'angle et encadrements
M_SOUBASS  = mat_uni("GB_Soubass",  (0.46, 0.42, 0.36), 0.94)  # soubassement moellons
M_TUILE    = mat_uni("GB_Tuile",    (0.46, 0.28, 0.22), 0.86)  # vieilles tuiles plates brun-rouge patiné
M_FAITIERE = mat_uni("GB_Faitiere", (0.72, 0.68, 0.62), 0.82)  # faîtière claire au mortier/tuiles faîtières
M_BOIS     = mat_uni("GB_Bois",     (0.30, 0.22, 0.15), 0.88)  # portes/volets bois et linteaux chêne
M_OMBRE    = mat_uni("GB_Ombre",    (0.08, 0.07, 0.06), 0.98)  # fond sombre des travées/portes ouvertes

# ======================================================================================================
# 4. UTILITAIRES GÉOMÉTRIE AVEC UV EN MÈTRES
# ======================================================================================================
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
            for loop in f.loops:
                co = loop.vert.co
                u_l = (co.x - CX) * UX + (co.y - CY) * UY
                v_l = (co.x - CX) * VX + (co.y - CY) * VY
                loop[uv_layer].uv = (u_l, v_l)
        else:
            tx, ty = -n.y, n.x
            tl = math.hypot(tx, ty) or 1.0
            tx /= tl; ty /= tl
            for loop in f.loops:
                co = loop.vert.co
                s = (co.x - CX) * tx + (co.y - CY) * ty
                loop[uv_layer].uv = (s, co.z - Z_SOL)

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
    bm.faces.new(s0[::-1])
    bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    appliquer_uv(bm)
    return creer_objet(nom, bm, mat)

# ======================================================================================================
# 5. CONSTRUCTION DE LA GRANGE À BOIS
# ======================================================================================================
def construire_grange_bois():
    # 1. Soubassement en moellons (descend à Z_BASE = 127,0 m)
    h_soub = Z_SOL + 0.55
    boite_uvz("GB_Soubassement", -HALF_L - 0.04, HALF_L + 0.04, -HALF_W - 0.04, HALF_W + 0.04, Z_BASE, h_soub, M_SOUBASS)

    # 2. Corps principal en pierre/enduit clair avec pignons jusqu'au faîtage
    profil_corps = [
        (-HALF_W, h_soub),
        (HALF_W,  h_soub),
        (HALF_W,  H_EGOUT),
        (0.0,     H_FAITE - 0.08),
        (-HALF_W, H_EGOUT),
    ]
    prisme_u("GB_Corps_Murs", profil_corps, -HALF_L, HALF_L, M_ENDUIT)

    # 3. Chaînages d'angle en pierre aux 4 coins
    bm_ch = bmesh.new()
    for su in (-1, 1):
        for sv in (-1, 1):
            u0 = su * HALF_L - (0.45 if su > 0 else 0.02)
            u1 = su * HALF_L + (0.02 if su > 0 else 0.45)
            v0 = sv * HALF_W - (0.45 if sv > 0 else 0.02)
            v1 = sv * HALF_W + (0.02 if sv > 0 else 0.45)
            pts = [
                monde(u0, v0, h_soub), monde(u1, v0, h_soub), monde(u1, v1, h_soub), monde(u0, v1, h_soub),
                monde(u0, v0, H_EGOUT), monde(u1, v0, H_EGOUT), monde(u1, v1, H_EGOUT), monde(u0, v1, H_EGOUT),
            ]
            vs = [bm_ch.verts.new(p) for p in pts]
            for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
                bm_ch.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm_ch, faces=bm_ch.faces)
    appliquer_uv(bm_ch)
    creer_objet("GB_Chainages_Angles", bm_ch, M_PIERRE)

    # 4. Façade Sud (v = -HALF_W, côté pré/bois) : 3 baies de grange (porte charretière centrale + 2 portes latérales)
    # visibles comme ouvertures sombres sur la photo drone le long du mur clair
    for idx, (uc, larg, haut, ouverte) in enumerate([
        (-5.2, 1.50, 2.35, False),
        (-0.2, 2.60, 2.75, True),
        ( 4.8, 1.80, 2.45, True),
    ]):
        z0_b = Z_SOL - 0.15
        z1_b = Z_SOL + haut
        # Encadrement pierre + gros linteau bois
        boite_uvz(f"GB_BaieS_{idx}_JambG", uc - larg/2 - 0.22, uc - larg/2, -HALF_W - 0.04, -HALF_W + 0.05, z0_b, z1_b, M_PIERRE)
        boite_uvz(f"GB_BaieS_{idx}_JambD", uc + larg/2, uc + larg/2 + 0.22, -HALF_W - 0.04, -HALF_W + 0.05, z0_b, z1_b, M_PIERRE)
        boite_uvz(f"GB_BaieS_{idx}_Lint",  uc - larg/2 - 0.30, uc + larg/2 + 0.30, -HALF_W - 0.06, -HALF_W + 0.05, z1_b, z1_b + 0.24, M_BOIS)
        boite_uvz(f"GB_BaieS_{idx}_Fond",  uc - larg/2, uc + larg/2, -HALF_W - 0.02, -HALF_W + 0.04, z0_b, z1_b, M_OMBRE if ouverte else M_BOIS)

    # 5. Façade Nord (v = +HALF_W, côté allée blanche) : 2 petites ouvertures / volets bois
    for idx, uc in enumerate([-4.0, 3.5]):
        boite_uvz(f"GB_FenN_{idx}_Cadre", uc - 0.55, uc + 0.55, HALF_W - 0.04, HALF_W + 0.04, Z_SOL + 1.35, Z_SOL + 2.45, M_PIERRE)
        boite_uvz(f"GB_FenN_{idx}_Volet", uc - 0.42, uc + 0.42, HALF_W - 0.02, HALF_W + 0.06, Z_SOL + 1.48, Z_SOL + 2.32, M_BOIS)

    # 6. Pignon Ouest (u = -HALF_L) : petite ouverture de grenier en bois
    boite_uvz("GB_Gerbiere_O_Cadre", -HALF_L - 0.04, -HALF_L + 0.04, -0.52, 0.52, H_EGOUT + 0.15, H_EGOUT + 1.25, M_PIERRE)
    boite_uvz("GB_Gerbiere_O_Volet", -HALF_L - 0.06, -HALF_L + 0.02, -0.40, 0.40, H_EGOUT + 0.25, H_EGOUT + 1.15, M_BOIS)

    # 7. Toiture à deux pans en tuiles plates anciennes (débord 30 cm)
    deb_v = 0.32
    deb_u = 0.28
    ep_t = 0.14
    v_ext = HALF_W + deb_v
    z_eg_ext = z_toit(v_ext)
    profil_toit = [
        (-v_ext, z_eg_ext - ep_t),
        (0.0,    H_FAITE - ep_t),
        (v_ext,  z_eg_ext - ep_t),
        (v_ext,  z_eg_ext),
        (0.0,    H_FAITE),
        (-v_ext, z_eg_ext),
    ]
    prisme_u("GB_Toit_Tuile", profil_toit, -HALF_L - deb_u, HALF_L + deb_u, M_TUILE)

    # 8. Faîtière claire (bien visible sur la photo drone)
    profil_fait = [
        (-0.22, z_toit(0.22) + 0.02),
        (0.0,   H_FAITE + 0.06),
        (0.22,  z_toit(0.22) + 0.02),
        (0.22,  z_toit(0.22) + 0.07),
        (0.0,   H_FAITE + 0.11),
        (-0.22, z_toit(0.22) + 0.07),
    ]
    prisme_u("GB_Toit_Faitiere", profil_fait, -HALF_L - deb_u - 0.02, HALF_L + deb_u + 0.02, M_FAITIERE)

# ======================================================================================================
# 6. EXÉCUTION ET EXPORT GLB
# ======================================================================================================
construire_grange_bois()

if CUIRE:
    os.makedirs(os.path.dirname(CUIRE), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=CUIRE,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
    )
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")
