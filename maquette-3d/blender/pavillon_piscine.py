# -*- coding: utf-8 -*-
"""
Construction procédurale du Pavillon de la piscine et de son appentis ouest (La Renaudière) dans Blender.

Sources :
- Photos de référence :
  - `sources/photos/autres-batiments/autres-batiments-mur-potager-batiment-piscine.jpg` (vue de face depuis la piscine)
  - `sources/photos/aerien/drone-2017-IMG0179-basse-cour-potager-piscine.jpg` (vue drone des deux volumes : pavillon ardoise + appentis tuiles)
- LiDAR HD IGN (`lidar-hd-mns-altitudes.bil` / `mnt`) :
  - Sol moyen au pied : ~120,25 m NGF
  - Pavillon carré (5,40 x 5,40 m) : égout ~123,65 m (+3,4 m), faîte pyramidal ~125,95 m (+5,7 m)
  - Appentis ouest en tuiles (4,20 x 4,20 m) : appui contre mur sud rehaussé (~123,55 m), égout nord ~122,25 m (+2,0 m)
  - Alignement exact sur le mur nord du potager (Line #1 : (46,68 ; 57,53) -> (100,87 ; 63,53), +6,32°)

Usage :
  blender --background --python maquette-3d/blender/pavillon_piscine.py -- <dossier> --cuire maquette-3d/blender/pavillon-piscine.glb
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
pos_args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--cuire")]
SORTIE = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("rendus-pavillon-piscine")
CUIRE = None
if "--cuire" in argv:
    CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1])

# ======================================================================================================
# 2. REPÈRE LOCAL CALÉ SUR LE MUR NORD DU POTAGER (Blender X=Est, Y=Nord, Z=NGF)
# ======================================================================================================
# Mur nord du potager (Line #1 dans donnees.js, converti en Blender Y = -Z_three)
MUR_AX, MUR_AY = 46.68, 57.53
MUR_BX, MUR_BY = 100.87, 63.53
_L = math.hypot(MUR_BX - MUR_AX, MUR_BY - MUR_AY)
UX, UY = (MUR_BX - MUR_AX) / _L, (MUR_BY - MUR_AY) / _L    # le long du mur vers l'Est
VX, VY = -UY, UX                                            # perpendiculaire vers le Nord (pré)

# Origine locale (u=0, v=0) = coin Sud-Ouest du pavillon carré, face Sud légèrement en avant (-0,28 m)
# de l'axe du mur d'enceinte (épaisseur 0,50 m -> face sud à -0,25 m) pour éviter tout z-fighting.
S_PAV0 = 18.80
OFF_SUD = -0.28
OX = MUR_AX + S_PAV0 * UX + OFF_SUD * VX
OY = MUR_AY + S_PAV0 * UY + OFF_SUD * VY

def monde(u, v, z):
    return (OX + u * UX + v * VX, OY + u * UY + v * VY, z)

# Dimensions calibrées LiDAR + photos
Z_SOL = 120.25
Z_BASE = 119.00

# Pavillon carré à toit en pavillon d'ardoise (u in [0, 5.40], v in [0, 5.40])
PAV_U = 5.40
PAV_V = 5.40
H_EGOUT = 123.65
H_FAITE = 125.95
DEBORD = 0.30

# Appentis ouest en tuiles (u in [-4.20, 0.0], v in [0.0, 4.20])
APP_U = 4.20
APP_V = 4.20
H_MUR_OUEST = 123.50    # mur sud rehaussé à gauche du pavillon (visible sur la photo)
H_EGOUT_APP = 122.25    # égout nord de l'appentis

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

M_MOELLON = mat_uni("PP_Moellon",  (0.46, 0.42, 0.36), 0.92)
M_PIERRE  = mat_uni("PP_Pierre",   (0.68, 0.64, 0.56), 0.82)
M_ARDOISE = mat_uni("PP_Ardoise",  (0.22, 0.25, 0.29), 0.58)
M_TUILE   = mat_uni("PP_Tuile",    (0.56, 0.30, 0.20), 0.85)
M_BRIQUE  = mat_uni("PP_Brique",   (0.52, 0.25, 0.18), 0.84)
M_ZINC    = mat_uni("PP_Zinc",     (0.46, 0.49, 0.52), 0.42, 0.60)
M_BOIS    = mat_uni("PP_Bois",     (0.32, 0.24, 0.17), 0.86)
M_OMBRE   = mat_uni("PP_Ombre",    (0.06, 0.06, 0.06), 0.98)
M_RIDEAU  = mat_uni("PP_Rideau",   (0.22, 0.20, 0.17), 0.96)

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

def appliquer_uv_boite(bm):
    """Projette des UV métriques (1 unité = 1 m) en repère local (u, v, z) sur chaque face."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        # Projection sur les axes monde/locaux : faces quasi horizontales -> (x, y), sinon (longueur horizontale, z)
        if abs(n.z) > 0.7:
            for loop in f.loops:
                co = loop.vert.co
                u_l = (co.x - OX) * UX + (co.y - OY) * UY
                v_l = (co.x - OX) * VX + (co.y - OY) * VY
                loop[uv_layer].uv = (u_l, v_l)
        else:
            # Axe horizontal tangent à la face
            tx, ty = -n.y, n.x
            tl = math.hypot(tx, ty) or 1.0
            tx /= tl; ty /= tl
            for loop in f.loops:
                co = loop.vert.co
                s = (co.x - OX) * tx + (co.y - OY) * ty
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
    appliquer_uv_boite(bm)
    return creer_objet(nom, bm, mat)

def prisme_v(nom, profil_uz, v0, v1, mat):
    """Extrude un profil (u, z) le long de v de v0 à v1, avec UV en mètres."""
    bm = bmesh.new()
    s0 = [bm.verts.new(monde(u, v0, z)) for u, z in profil_uz]
    s1 = [bm.verts.new(monde(u, v1, z)) for u, z in profil_uz]
    n = len(profil_uz)
    bm.faces.new(s0[::-1])
    bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    appliquer_uv_boite(bm)
    return creer_objet(nom, bm, mat)

def prisme_u(nom, profil_vz, u0, u1, mat):
    """Extrude un profil (v, z) le long de u de u0 à u1, avec UV en mètres."""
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
    appliquer_uv_boite(bm)
    return creer_objet(nom, bm, mat)

# ======================================================================================================
# 5. PAVILLON CARRÉ DE LA PISCINE (TOIT EN PAVILLON D'ARDOISE)
# ======================================================================================================
def construire_pavillon():
    # Corps principal en moellons (descend jusqu'à Z_BASE = 119,0 m pour épouser la pente)
    boite_uvz("PP_Pavillon_Corps", 0.0, PAV_U, 0.0, PAV_V, Z_BASE, H_EGOUT, M_MOELLON)

    # Porte centrale donnant sur la piscine (u = 2.70, largeur 1.35 m, hauteur 2.25 m)
    # Posée sur la face sud (v = 0, soit 3 cm devant le mur d'enceinte Line #1) : jamais obstruée.
    cu = PAV_U / 2.0
    demi_p = 0.675
    z_seuil = Z_SOL + 0.05
    z_lint = z_seuil + 2.22

    # Encadrement en pierre de taille (jambages + linteau massif légèrement saillants)
    boite_uvz("PP_Porte_Jambage_G", cu - demi_p - 0.24, cu - demi_p, -0.05, 0.04, Z_BASE, z_lint, M_PIERRE)
    boite_uvz("PP_Porte_Jambage_D", cu + demi_p, cu + demi_p + 0.24, -0.05, 0.04, Z_BASE, z_lint, M_PIERRE)
    boite_uvz("PP_Porte_Linteau",   cu - demi_p - 0.28, cu + demi_p + 0.28, -0.06, 0.04, z_lint, z_lint + 0.36, M_PIERRE)
    boite_uvz("PP_Porte_Seuil",     cu - demi_p - 0.18, cu + demi_p + 0.18, -0.18, 0.04, Z_BASE, z_seuil, M_PIERRE)

    # Baie sombre ouverte avec rideau intérieur discret (comme sur la photo)
    boite_uvz("PP_Porte_Fond",   cu - demi_p, cu + demi_p, -0.018, 0.01, z_seuil, z_lint, M_OMBRE)
    boite_uvz("PP_Porte_Rideau", cu - demi_p + 0.14, cu + demi_p - 0.14, -0.022, -0.012, z_seuil + 0.05, z_lint - 0.42, M_RIDEAU)

    # Petite fenêtre sur la façade nord (côté pré)
    boite_uvz("PP_Fen_Nord_Cadre", cu - 0.45, cu + 0.45, PAV_V - 0.04, PAV_V + 0.04, Z_SOL + 1.15, Z_SOL + 2.25, M_PIERRE)
    boite_uvz("PP_Fen_Nord_Fond",  cu - 0.32, cu + 0.32, PAV_V - 0.02, PAV_V + 0.05, Z_SOL + 1.28, Z_SOL + 2.12, M_BOIS)

    # Toit en pavillon à 4 pans d'ardoise (pyramide avec débord de 30 cm et sous-face)
    bm_toit = bmesh.new()
    u0, u1 = -DEBORD, PAV_U + DEBORD
    v0, v1 = -DEBORD, PAV_V + DEBORD
    z_eg = H_EGOUT - 0.08
    z_ep = 0.12
    # Base extérieure, base supérieure, sommet
    b0 = bm_toit.verts.new(monde(u0, v0, z_eg - z_ep))
    b1 = bm_toit.verts.new(monde(u1, v0, z_eg - z_ep))
    b2 = bm_toit.verts.new(monde(u1, v1, z_eg - z_ep))
    b3 = bm_toit.verts.new(monde(u0, v1, z_eg - z_ep))
    t0 = bm_toit.verts.new(monde(u0, v0, z_eg))
    t1 = bm_toit.verts.new(monde(u1, v0, z_eg))
    t2 = bm_toit.verts.new(monde(u1, v1, z_eg))
    t3 = bm_toit.verts.new(monde(u0, v1, z_eg))
    top = bm_toit.verts.new(monde(PAV_U / 2.0, PAV_V / 2.0, H_FAITE))
    # Sous-face
    bm_toit.faces.new([b0, b3, b2, b1])
    # Bandeau d'égout
    for (p0, p1, q1, q0) in [(b0, b1, t1, t0), (b1, b2, t2, t1), (b2, b3, t3, t2), (b3, b0, t0, t3)]:
        bm_toit.faces.new([p0, p1, q1, q0])
    # 4 pans pyramidaux
    for (q0, q1) in [(t0, t1), (t1, t2), (t2, t3), (t3, t0)]:
        bm_toit.faces.new([q0, q1, top])
    bmesh.ops.recalc_face_normals(bm_toit, faces=bm_toit.faces)
    uv_layer = bm_toit.loops.layers.uv.verify()
    for f in bm_toit.faces:
        for loop in f.loops:
            co = loop.vert.co
            u_l = (co.x - OX) * UX + (co.y - OY) * UY
            v_l = (co.x - OX) * VX + (co.y - OY) * VY
            # UV en vraie grandeur sur les versants
            if abs(f.normal.z) < 0.9:
                loop[uv_layer].uv = (u_l if abs(f.normal.y) > abs(f.normal.x) else v_l, (co.z - z_eg) * 1.55)
            else:
                loop[uv_layer].uv = (u_l, v_l)
    creer_objet("PP_Toit_Ardoise", bm_toit, M_ARDOISE)

    # Petit épi de faîtage en zinc au sommet du pavillon
    boite_uvz("PP_Epi_Faitage", cu - 0.08, cu + 0.08, PAV_V / 2.0 - 0.08, PAV_V / 2.0 + 0.08, H_FAITE - 0.05, H_FAITE + 0.22, M_ZINC)

    # Souche de cheminée en brique sur le versant ouest (bien visible à gauche du toit sur la photo)
    boite_uvz("PP_Cheminee_Fut", 0.12, 0.72, 1.05, 1.85, H_EGOUT - 0.20, H_FAITE - 0.12, M_BRIQUE)
    boite_uvz("PP_Cheminee_Couronnement", 0.08, 0.76, 1.01, 1.89, H_FAITE - 0.12, H_FAITE + 0.02, M_BRIQUE)

# ======================================================================================================
# 6. APPENTIS OUEST EN TUILES + REHAUSSE DU MUR DU POTAGER
# ======================================================================================================
def construire_appentis_ouest():
    # Mur sud rehaussé à gauche du pavillon (prolonge le mur du potager jusqu'à 123,50 m)
    boite_uvz("PP_Mur_Rehausse_Sud", -APP_U, 0.05, 0.0, 0.50, Z_BASE, H_MUR_OUEST, M_MOELLON)
    # Chaperon en briques/tuiles sur la crête du mur rehaussé (visible sur la photo)
    boite_uvz("PP_Mur_Rehausse_Chaperon", -APP_U - 0.04, 0.05, -0.03, 0.53, H_MUR_OUEST, H_MUR_OUEST + 0.16, M_BRIQUE)

    # Corps de l'appentis (section trapézoïdale : haut côté mur sud, bas côté pré au nord)
    profil_app = [
        (0.0, Z_BASE),
        (APP_V, Z_BASE),
        (APP_V, H_EGOUT_APP),
        (0.0, H_MUR_OUEST),
    ]
    prisme_u("PP_Appentis_Corps", profil_app, -APP_U, 0.05, M_MOELLON)

    # Porte en bois sur le pignon ouest de l'appentis (côté Maison du jardinier)
    boite_uvz("PP_Appentis_Porte", -APP_U - 0.04, -APP_U + 0.04, 1.40, 2.50, Z_SOL, Z_SOL + 1.95, M_BOIS)

    # Toit monopente en tuiles terre cuite (pente douce vers le nord, débord 25 cm ouest & nord)
    ep_t = 0.12
    z_h = H_MUR_OUEST + 0.02
    z_b = H_EGOUT_APP - 0.06
    profil_toit_app = [
        (0.05, z_h - ep_t),
        (APP_V + 0.28, z_b - ep_t),
        (APP_V + 0.28, z_b),
        (0.05, z_h),
    ]
    prisme_u("PP_Appentis_Toit_Tuile", profil_toit_app, -APP_U - 0.25, 0.08, M_TUILE)

# ======================================================================================================
# 7. EXÉCUTION ET EXPORT GLB
# ======================================================================================================
construire_pavillon()
construire_appentis_ouest()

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
