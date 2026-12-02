# -*- coding: utf-8 -*-
"""
Construction procédurale de la Grande Grange / Hangar agricole au bout de l'allée nord (La Renaudière) dans Blender.

Sources :
- Photo drone : `sources/photos/aerien/drone-2017-IMG0184-batiments-au-nord.jpg`
  - Hangar agricole ouvert sur sa façade sud (côté bois / allée nord), fermé sur la face nord et les deux pignons
    par un bardage sombre (bois/tôle gris-brun foncé) sur soubassement bas.
  - Toiture à deux pans peu pentus en tôle/fibrociment patiné gris-brun rouillé, faîtière gris clair bien marquée
    sur toute la longueur, quelques plaques translucides sur le versant sud.
- LiDAR HD IGN (`lidar-hd-mns-altitudes.bil` / `mnt`) + BD TOPO (`bat[46]`) :
  - Centre Blender : (-92,37 ; 199,96), axe longitudinal U à +22,0° de l'Est
  - Emprise : 30,20 m (longueur) × 17,40 m (largeur)
  - Sol : 126,70 m NGF ; égouts : 131,45 m (+4,75 m) ; faîtage : 134,10 m (+7,40 m, pente ~16,9°)

Usage :
  blender --background --python maquette-3d/blender/grange_nord.py -- <dossier> --cuire maquette-3d/blender/grange-nord.glb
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
# 2. REPÈRE LOCAL CALÉ SUR LE LIDAR HD ET BD TOPO (bat[46])
# ======================================================================================================
CX, CY = -92.37, 199.96
ANG = math.radians(22.00)
UX, UY = math.cos(ANG), math.sin(ANG)      # Ouest -> Est le long du faîtage
VX, VY = -UY, UX                            # Sud -> Nord perpendiculaire

def monde(u, v, z):
    return (CX + u * UX + v * VX, CY + u * UY + v * VY, z)

Z_SOL   = 126.70
Z_BASE  = 125.60
HALF_L  = 15.10     # longueur totale 30,20 m
HALF_W  = 8.70      # largeur totale 17,40 m
H_EGOUT = 131.45    # +4,75 m au-dessus du sol
H_FAITE = 134.10    # +7,40 m au-dessus du sol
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

M_TOIT_TOLE  = mat_uni("GN_ToitTole",  (0.32, 0.27, 0.24), 0.78, 0.25)  # fibrociment / tôle patinée gris-brun rouillé
M_FAITIERE   = mat_uni("GN_Faitiere",  (0.68, 0.70, 0.72), 0.55, 0.35)  # faîtière gris clair bien visible en vue aérienne
M_TRANSLUC   = mat_uni("GN_Transluc",  (0.56, 0.58, 0.57), 0.45, 0.05)  # plaques translucides sur le versant sud
M_BARDAGE    = mat_uni("GN_Bardage",   (0.24, 0.22, 0.21), 0.88, 0.15)  # bardage sombre nord & pignons
M_SOUBASS    = mat_uni("GN_Soubass",   (0.48, 0.46, 0.42), 0.94, 0.00)  # soubassement béton / moellons bas
M_CHARPENTE  = mat_uni("GN_Charpente", (0.28, 0.21, 0.15), 0.85, 0.10)  # poteaux et fermes bois/métal
M_DALLE      = mat_uni("GN_Dalle",     (0.56, 0.53, 0.47), 0.96, 0.00)  # sol stabilisé / béton intérieur
M_BOIS_STERE = mat_uni("GN_BoisStere", (0.26, 0.18, 0.11), 0.94, 0.00)  # tas de bois / bûches stockées au fond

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
# 5. CONSTRUCTION DU HANGAR / GRANDE GRANGE
# ======================================================================================================
def construire_grange():
    ep_mur = 0.25
    h_soub = Z_SOL + 1.05

    # (Pas de dalle Blender : le terrain LiDAR réel sert de sol intérieur sans découpe ni conflit.)

    # 2. Mur arrière Nord (v = +HALF_W) : soubassement + bardage sombre jusqu'à l'égout
    boite_uvz("GN_Mur_Nord_Soubass", -HALF_L, HALF_L, HALF_W - ep_mur, HALF_W, Z_BASE, h_soub, M_SOUBASS)
    boite_uvz("GN_Mur_Nord_Bardage", -HALF_L, HALF_L, HALF_W - ep_mur, HALF_W, h_soub, H_EGOUT, M_BARDAGE)

    # 3. Deux pignons (Ouest u = -HALF_L, Est u = +HALF_L) : soubassement + bardage jusqu'au toit
    for nom_p, u0, u1 in [("Ouest", -HALF_L, -HALF_L + ep_mur), ("Est", HALF_L - ep_mur, HALF_L)]:
        boite_uvz(f"GN_Pignon_{nom_p}_Soubass", u0, u1, -HALF_W, HALF_W, Z_BASE, h_soub, M_SOUBASS)
        profil_pignon = [
            (-HALF_W, h_soub),
            (HALF_W,  h_soub),
            (HALF_W,  H_EGOUT),
            (0.0,     H_FAITE - 0.08),
            (-HALF_W, H_EGOUT),
        ]
        prisme_u(f"GN_Pignon_{nom_p}_Bardage", profil_pignon, u0, u1, M_BARDAGE)

    # 4. Façade Sud ouverte (v = -HALF_W) : 6 poteaux porteurs (5 travées de ~6,0 m) + poutre sablière + retombée bardage
    nb_travees = 5
    bm_charp = bmesh.new()
    def ajout_boite_bm(bm, u0, u1, v0, v1, z0, z1):
        pts = [
            monde(u0, v0, z0), monde(u1, v0, z0), monde(u1, v1, z0), monde(u0, v1, z0),
            monde(u0, v0, z1), monde(u1, v0, z1), monde(u1, v1, z1), monde(u0, v1, z1),
        ]
        vs = [bm.verts.new(p) for p in pts]
        for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            bm.faces.new([vs[i] for i in f])

    for k in range(nb_travees + 1):
        uk = -HALF_L + 0.30 + (2 * HALF_L - 0.60) * (k / nb_travees)
        # Poteau sud (section 28 x 28 cm) et poteau central intermédiaire (reculé à v = +1,5 m)
        ajout_boite_bm(bm_charp, uk - 0.14, uk + 0.14, -HALF_W + 0.12, -HALF_W + 0.40, Z_BASE, H_EGOUT)
        ajout_boite_bm(bm_charp, uk - 0.14, uk + 0.14, 1.36, 1.64, Z_BASE, z_toit(1.5) - 0.25)
        # Entrait de ferme horizontal sous la charpente
        ajout_boite_bm(bm_charp, uk - 0.10, uk + 0.10, -HALF_W + 0.15, HALF_W - 0.25, H_EGOUT - 0.38, H_EGOUT - 0.12)
        # Poinçon central au faîtage
        ajout_boite_bm(bm_charp, uk - 0.10, uk + 0.10, -0.10, 0.10, H_EGOUT - 0.12, H_FAITE - 0.20)

    # Poutre sablière sud et pannes longitudinales
    ajout_boite_bm(bm_charp, -HALF_L, HALF_L, -HALF_W + 0.12, -HALF_W + 0.38, H_EGOUT - 0.35, H_EGOUT)
    for vp in (-5.2, -2.0, 2.0, 5.2):
        zp = z_toit(vp) - 0.22
        ajout_boite_bm(bm_charp, -HALF_L + 0.25, HALF_L - 0.25, vp - 0.08, vp + 0.08, zp - 0.16, zp)
    bmesh.ops.recalc_face_normals(bm_charp, faces=bm_charp.faces)
    appliquer_uv(bm_charp)
    creer_objet("GN_Charpente_Poteaux", bm_charp, M_CHARPENTE)

    # Bandeau supérieur de bardage côté sud (retombée de 55 cm sous l'égout, classique des hangars)
    boite_uvz("GN_Bandeau_Sud", -HALF_L, HALF_L, -HALF_W, -HALF_W + 0.12, H_EGOUT - 0.55, H_EGOUT, M_BARDAGE)

    # 5. Tas de bois empilés au fond du hangar (côté nord, discret mais réaliste en vue intérieure)
    for u0_b, u1_b, h_b in [(-11.5, -5.0, 2.1), (-3.5, 4.0, 2.4), (6.0, 12.0, 1.9)]:
        boite_uvz(f"GN_Bois_{int(u0_b)}", u0_b, u1_b, HALF_W - 2.4, HALF_W - 0.4, Z_SOL, Z_SOL + h_b, M_BOIS_STERE)

    # 6. Toiture à deux pans en tôle / fibrociment patiné (débord 35 cm)
    deb_v = 0.35
    deb_u = 0.30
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
    prisme_u("GN_Toit_Tole", profil_toit, -HALF_L - deb_u, HALF_L + deb_u, M_TOIT_TOLE)

    # 7. Faîtière gris clair sur toute la longueur (très caractéristique sur la photo drone)
    profil_fait = [
        (-0.55, z_toit(0.55) + 0.02),
        (0.0,   H_FAITE + 0.05),
        (0.55,  z_toit(0.55) + 0.02),
        (0.55,  z_toit(0.55) + 0.07),
        (0.0,   H_FAITE + 0.10),
        (-0.55, z_toit(0.55) + 0.07),
    ]
    prisme_u("GN_Toit_Faitiere", profil_fait, -HALF_L - deb_u - 0.02, HALF_L + deb_u + 0.02, M_FAITIERE)

    # 8. 4 plaques translucides sur le versant sud (visibles sur la photo drone)
    for idx, u_pl in enumerate([-11.2, -3.5, 4.2, 11.0]):
        v_a, v_b = -5.6, -2.4
        profil_pl = [
            (v_a, z_toit(v_a) + 0.01),
            (v_b, z_toit(v_b) + 0.01),
            (v_b, z_toit(v_b) + 0.045),
            (v_a, z_toit(v_a) + 0.045),
        ]
        prisme_u(f"GN_Toit_Transluc_{idx}", profil_pl, u_pl - 0.9, u_pl + 0.9, M_TRANSLUC)

# ======================================================================================================
# 6. EXÉCUTION ET EXPORT GLB
# ======================================================================================================
construire_grange()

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
