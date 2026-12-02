# -*- coding: utf-8 -*-
"""
Construction procédurale de la Basse Cour de la Renaudière dans Blender.

Sources :
- Plan et élévations AutoCAD 2015 convertis en DXF ASCII (échelle 1:1 en mètres) :
  `sources/plans/basse-cour/2015-projet-basse-cour-autocad.dxf`
- Nuage LiDAR HD IGN brut (`LHD_FXX_0476_6778_PTS_LAMB93_IGN69.copc.laz`) :
  - Sol terrasse ouest (`H = 0,00 m` du DXF) : `ALT0 = 124,72 m` (médiane LiDAR `124,71 m`)
  - Sol cour est (`H = -0,60 m` du DXF)       : `124,12 m` (médiane LiDAR `124,06 m`)
  - Égout du corps principal (`H = +3,51 m`)  : `128,23 m`
  - Faîtage du corps principal (`H = +7,65 m`): `132,37 m` (p95 LiDAR `132,37 m`)
  - Sommet souche pignon sud (`H = +8,77 m`)  : `133,49 m` (max LiDAR `133,49 m`)
  - Four à pain au pignon sud (`2,80 × 3,27 m`): égout `+1,74 m` (`126,46 m`), faîtage `+3,45 m` (`128,17 m`)
  - Aile nord chaufferie (`10,45 × 3,76 m`)    : égout `+1,54 m` (`126,26 m`), faîtage `+3,35 m` (`128,07 m`),
    toit en petites tuiles plates rectangulaires sans cheminée, 4 portes étroites côté cour est.
  - Recalage planimétrique et orientation (12 nov. 2026, `lidar150.npy`) : rotation `+2,58°` (versants ouest +2,44°,
    est +2,72°, faîtage +2,69°), `RECALAGE_U = +0,20 m`, `RECALAGE_V = -0,52 m` (murs ouest/est à `-0,50 m` / `6,75 m`,
    faîtage à `v = 3,15 m`, pignons `0,25..21,91 m`) ; hauteurs conservées (égout `3,51 m`, faîtage `7,65 m` vs p95 `7,65 m`,
    aile nord `3,35 m` vs médiane faîtage `3,40 m`).
- Photos de référence : `sources/photos/basse-cour/` + photos Hugues (8 nov. 2026).

Usage :
  blender --background --python maquette-3d/blender/basse_cour.py -- <dossier> --volumes --cuire maquette-3d/blender/basse-cour.glb
  blender --background --python maquette-3d/blender/basse_cour.py -- maquette-3d/elevations --elevations
"""

import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos_args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--cuire")]
ELEVATIONS = "--elevations" in argv
SORTIE = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("maquette-3d/elevations" if ELEVATIONS else "rendus-basse-cour")
CUIRE = argv[argv.index("--cuire") + 1] if "--cuire" in argv else None
if CUIRE:
    CUIRE = os.path.abspath(CUIRE)
VOLUMES = "--volumes" in argv
ELEVATIONS = "--elevations" in argv
os.makedirs(SORTIE, exist_ok=True)

# --- Repère local (u, v, h) de la Basse Cour calé sur le LiDAR HD et le DXF -------------------------
# Origine O_BC : angle sud-ouest extérieur du corps principal (u = 0, v = 0, h = 0)
#   u : du pignon sud (0,00 m) vers le nord (corps principal 0..21,66 m ; aile nord 21,66..32,11 m ;
#       four à pain au sud -2,80..0,00 m)
#   v : de la façade ouest (0,00 m) vers la façade est (7,33 m ; aile nord 3,57..7,33 m)
#   h : hauteur par rapport au sol de la terrasse ouest (ALT0 = 124,72 m NGF ; cour est à h = -0,60 m)
ALT0 = 124.72
UX, UZ = -0.118887, -0.992908  # vecteur unitaire Sud -> Nord (recalé +2,58° sur LiDAR)
VX, VZ =  0.992908, -0.118887  # vecteur unitaire Ouest -> Est
RECALAGE_U, RECALAGE_V = 0.20, -0.52  # ancien repère -> LiDAR
OX = 3.05 + RECALAGE_U * UX + RECALAGE_V * VX
OZ = -66.95 + RECALAGE_U * UZ + RECALAGE_V * VZ
ANGLE_U = math.atan2(-UZ, UX)  # rotation Z Blender pour aligner l'axe X local sur u et -Y local sur v


def uv_vers_monde(u, v, h=0.0):
    """Convertit (u, v, h) local de la Basse Cour en coordonnées Blender (X = x, Y = -z, Z = alt)."""
    x = OX + u * UX + v * VX
    z = OZ + u * UZ + v * VZ
    return (x, -z, ALT0 + h)


# --- Nettoyage de la scène --------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# --- Matériaux --------------------------------------------------------------------------------------
def mat_uni(nom, rgb, rugosite=0.85, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rugosite
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m


if ELEVATIONS:
    M_ENDUIT   = mat_uni("enduit_bc", (0.96, 0.94, 0.90), 0.9)
    M_PIERRE   = mat_uni("pierre",    (0.92, 0.91, 0.89), 0.9)
    M_ROUSSARD = mat_uni("roussard",  (0.84, 0.80, 0.76), 0.9)
    M_ARDOISE  = mat_uni("ardoise",   (0.88, 0.89, 0.91), 0.9)
    M_TUILE    = mat_uni("tuile",     (0.90, 0.85, 0.82), 0.9)
    M_BRIQUE   = mat_uni("brique",    (0.86, 0.83, 0.81), 0.9)
    M_BLANC    = mat_uni("blanc",     (0.97, 0.97, 0.97), 0.9)
    M_BOIS_PORTE = mat_uni("bois_porte", (0.86, 0.87, 0.85), 0.9)
    M_VITRE    = mat_uni("vitre",     (0.83, 0.85, 0.88), 0.9)
    M_ZINC     = mat_uni("zinc",      (0.86, 0.87, 0.89), 0.9)
else:
    # Couleurs fidèles aux photos de la Basse Cour : enduit ocre-pêche chaud, tuffeau crème, roussard brun-gris,
    # toit principal en ardoise patinée, toit de l'aile nord en petites tuiles plates anciennes moussues
    M_ENDUIT   = mat_uni("enduit_bc", (0.81, 0.64, 0.44), 0.88)
    M_PIERRE   = mat_uni("pierre",    (0.84, 0.80, 0.72), 0.84)
    M_ROUSSARD = mat_uni("roussard",  (0.36, 0.27, 0.21), 0.92)
    M_ARDOISE  = mat_uni("ardoise",   (0.18, 0.21, 0.25), 0.62)
    M_TUILE    = mat_uni("tuile",     (0.40, 0.27, 0.19), 0.88)
    M_BRIQUE   = mat_uni("brique",    (0.66, 0.34, 0.24), 0.82)
    M_BLANC    = mat_uni("blanc",     (0.84, 0.85, 0.82), 0.55)
    M_BOIS_PORTE = mat_uni("bois_porte", (0.72, 0.74, 0.70), 0.65)
    M_VITRE    = mat_uni("vitre",     (0.16, 0.22, 0.28), 0.12)
    M_ZINC     = mat_uni("zinc",      (0.52, 0.55, 0.58), 0.40, 0.6)


# --- Utilitaires géométriques dans le repère (u, v, h) ----------------------------------------------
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
    for poly in me.polygons:
        poly.use_smooth = False
    ob = bpy.data.objects.new(nom, me)
    if mat is not None:
        me.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


def boite_uv(nom, u0, v0, h0, du, dv, dh, mat, biseau=0.012):
    """Crée un parallélépipède aligné sur (u, v, h) : u in [u0, u0+du], v in [v0, v0+dv], h in [h0, h0+dh]."""
    bm = bmesh.new()
    verts = [
        bm.verts.new(uv_vers_monde(u0,      v0,      h0)),
        bm.verts.new(uv_vers_monde(u0 + du, v0,      h0)),
        bm.verts.new(uv_vers_monde(u0 + du, v0 + dv, h0)),
        bm.verts.new(uv_vers_monde(u0,      v0 + dv, h0)),
        bm.verts.new(uv_vers_monde(u0,      v0,      h0 + dh)),
        bm.verts.new(uv_vers_monde(u0 + du, v0,      h0 + dh)),
        bm.verts.new(uv_vers_monde(u0 + du, v0 + dv, h0 + dh)),
        bm.verts.new(uv_vers_monde(u0,      v0 + dv, h0 + dh)),
    ]
    faces = [
        (0, 3, 2, 1),  # bas
        (4, 5, 6, 7),  # haut
        (0, 1, 5, 4),  # ouest (v = v0)
        (2, 3, 7, 6),  # est (v = v0 + dv)
        (0, 4, 7, 3),  # sud (u = u0)
        (1, 2, 6, 5),  # nord (u = u0 + du)
    ]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if biseau and biseau > 0 and not ELEVATIONS:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=biseau, segments=1, affect='EDGES')
    return creer_objet_bm(nom, bm, mat)


def prisme_pignon_uv(nom, u0, u1, v0, v1, h_bas, h_egout, h_faite, mat, h_tronc=None):
    """
    Crée un corps de bâtiment à deux pans symétriques (murs + pignons sous rampants).
    Si h_tronc est fourni, le sommet du pignon est tronqué horizontalement à h_tronc (pour porter une souche).
    """
    vm = 0.5 * (v0 + v1)
    bm = bmesh.new()
    if h_tronc is not None and h_tronc < h_faite:
        frac = (h_faite - h_tronc) / (h_faite - h_egout)
        v_g = vm - frac * (vm - v0)
        v_d = vm + frac * (v1 - vm)
        profil = [(v0, h_bas), (v1, h_bas), (v1, h_egout), (v_d, h_tronc), (v_g, h_tronc), (v0, h_egout)]
    else:
        profil = [(v0, h_bas), (v1, h_bas), (v1, h_egout), (vm, h_faite), (v0, h_egout)]
    n = len(profil)
    vs_s = [bm.verts.new(uv_vers_monde(u0, v, h)) for v, h in profil]
    vs_n = [bm.verts.new(uv_vers_monde(u1, v, h)) for v, h in profil]
    bm.faces.new(vs_s[::-1])
    bm.faces.new(vs_n)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([vs_s[i], vs_n[i], vs_n[j], vs_s[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return creer_objet_bm(nom, bm, mat)


def toit_deux_pans_uv(nom, u0, u1, v0, v1, h_egout, h_faite, ep, debord_v, debord_u, mat, encoches=None):
    """
    Crée la couverture à deux pans d'épaisseur `ep` avec débords, parfaitement collée sur les pignons.
    Si `encoches` est fourni (liste de (cote, ua, ub)), interrompt uniquement le débord d'égout au droit des lucarnes passantes
    sans créer de joint vertical sur le rampant.
    """
    vm = 0.5 * (v0 + v1)
    pente = (h_faite - h_egout) / (vm - v0)
    v_w = v0 - debord_v
    v_e = v1 + debord_v
    u_min = u0 - debord_u
    u_max = u1 + debord_u

    def h_sous_pan(cote, v):
        return h_egout + (v - v0) * pente if cote == "W" else h_egout + (v1 - v) * pente

    objs = []
    for cote, v_ext, v_mur in [("W", v_w, v0), ("E", v_e, v1)]:
        cuts = sorted([(ua, ub) for c, ua, ub in (encoches or []) if c == cote])
        poly_uv = [(u_min, v_ext)]
        for ua, ub in cuts:
            poly_uv.extend([(ua, v_ext), (ua, v_mur), (ub, v_mur), (ub, v_ext)])
        poly_uv.extend([(u_max, v_ext), (u_max, vm), (u_min, vm)])

        bm = bmesh.new()
        v_bas = [bm.verts.new(uv_vers_monde(u, v, h_sous_pan(cote, v))) for u, v in poly_uv]
        v_ht  = [bm.verts.new(uv_vers_monde(u, v, h_sous_pan(cote, v) + ep)) for u, v in poly_uv]
        bm.faces.new(v_bas[::-1])
        bm.faces.new(v_ht)
        n = len(poly_uv)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([v_bas[i], v_bas[j], v_ht[j], v_ht[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        objs.append(creer_objet_bm(f"{nom}_{cote}", bm, mat))
    return objs


def toit_croupe_sud_uv(nom, u_sud, u_nord, v0, v1, h_egout, h_faite, debord, mat):
    """
    Toiture à 3 pans (croupe au sud, adossée au pignon sud en u_nord) pour le four à pain.
    Sur le plan DXF et les photos, le faîtage va de u = u_nord (contre le pignon) jusqu'à u_croupe (~1,20 m du pignon),
    puis une croupe triangulaire descend vers l'avant (u_sud).
    """
    vm = 0.5 * (v0 + v1)
    u_s = u_sud - debord
    v_w = v0 - debord
    v_e = v1 + debord
    u_cr = u_nord - 1.25  # fin du petit faîtage, début de la croupe sud
    bm = bmesh.new()
    p_sw = bm.verts.new(uv_vers_monde(u_s,    v_w, h_egout))
    p_se = bm.verts.new(uv_vers_monde(u_s,    v_e, h_egout))
    p_ne = bm.verts.new(uv_vers_monde(u_nord, v_e, h_egout))
    p_nw = bm.verts.new(uv_vers_monde(u_nord, v_w, h_egout))
    p_fs = bm.verts.new(uv_vers_monde(u_cr,   vm,  h_faite))
    p_fn = bm.verts.new(uv_vers_monde(u_nord, vm,  h_faite))
    bm.faces.new([p_sw, p_se, p_ne, p_nw])      # sous-face
    bm.faces.new([p_sw, p_fs, p_se])            # croupe sud
    bm.faces.new([p_nw, p_fn, p_fs, p_sw])      # versant ouest
    bm.faces.new([p_se, p_fs, p_fn, p_ne])      # versant est
    bm.faces.new([p_nw, p_ne, p_fn])            # contre le pignon sud
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.08)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return creer_objet_bm(nom, bm, mat)


# ====================================================================================================
# 1. LES TROIS VOLUMES DE MAÇONNERIE (CORPS PRINCIPAL SUD, FOUR À PAIN SUD, AILE BASSE NORD)
# ====================================================================================================
H_FOND = -1.50  # soubassement prolongé sous le sol pour épouser parfaitement le terrain LiDAR

# 1a. Corps principal (Sud / centre) : u = 0,00 .. 21,66 m, v = 0,00 .. 7,33 m
#     Égout à +3,51 m (128,23 m), faîtage à +7,65 m (132,37 m), pignon sud tronqué à +6,75 m sous la grande souche
corps_principal = prisme_pignon_uv(
    "BC_Corps_Principal",
    u0=0.00, u1=21.66,
    v0=0.00, v1=7.33,
    h_bas=H_FOND, h_egout=3.51, h_faite=7.65,
    mat=M_ENDUIT,
)

# 1b. Four à pain adossé au pignon sud : u = -2,80 .. 0,00 m, v = 1,96 .. 5,23 m (largeur 3,27 m, recalé sur LiDAR/plan)
#     Égout à +1,74 m (126,46 m), faîtage de la croupe à +3,45 m (128,17 m)
V0_FOUR, V1_FOUR = 1.96, 5.23
four_a_pain = boite_uv(
    "BC_Four_A_Pain",
    u0=-2.80, v0=V0_FOUR, h0=H_FOND,
    du=2.82, dv=V1_FOUR - V0_FOUR, dh=1.74 - H_FOND,
    mat=M_ENDUIT,
)
toit_four = toit_croupe_sud_uv(
    "BC_Toit_Four",
    u_sud=-2.80, u_nord=0.02,
    v0=V0_FOUR, v1=V1_FOUR,
    h_egout=1.72, h_faite=3.45,
    debord=0.18,
    mat=M_ARDOISE,
)

# 1c. Aile nord (chaufferie / buanderie / remises) : u = 21,66 .. 32,11 m (longueur 10,45 m),
#     alignée sur la façade cour est : v = 3,57 .. 7,33 m (largeur 3,76 m).
#     Égout à +1,54 m (126,26 m), faîtage à +3,35 m (128,07 m).
aile_nord = prisme_pignon_uv(
    "BC_Aile_Nord",
    u0=21.64, u1=32.11,
    v0=3.57, v1=7.33,
    h_bas=H_FOND, h_egout=1.54, h_faite=3.35,
    mat=M_ENDUIT,
)

# Couvertures du corps principal (ardoise) et de l'aile nord (tuiles plates rectangulaires)
toit_principal = toit_deux_pans_uv(
    "BC_Toit_Principal",
    u0=0.00, u1=21.66,
    v0=0.00, v1=7.33,
    h_egout=3.51, h_faite=7.65,
    ep=0.12, debord_v=0.22, debord_u=0.14,
    mat=M_ARDOISE,
    encoches=[
        ("W", 13.70, 14.86),  # lucarne passante ouest
        ("E", 13.06, 14.20),  # lucarne passante est
    ],
)
toit_aile_nord = toit_deux_pans_uv(
    "BC_Toit_Aile_Nord",
    u0=21.66, u1=32.11,
    v0=3.57, v1=7.33,
    h_egout=1.54, h_faite=3.35,
    ep=0.10, debord_v=0.18, debord_u=0.12,
    mat=M_TUILE,
)

# Corniches / gouttières sous les égouts (interrompues au droit des 2 lucarnes passantes)
for u_a, u_b in [(0.00, 13.70), (14.86, 21.66)]:
    boite_uv(f"BC_Corniche_W_{u_a:.1f}", u_a, -0.14, 3.43, u_b - u_a, 0.16, 0.10, M_PIERRE)
for u_a, u_b in [(0.00, 13.06), (14.20, 21.66)]:
    boite_uv(f"BC_Corniche_E_{u_a:.1f}", u_a, 7.31, 3.43, u_b - u_a, 0.16, 0.10, M_PIERRE)
boite_uv("BC_Corniche_Nord_W", 21.66, 3.45, 1.47, 10.45, 0.14, 0.08, M_PIERRE)
boite_uv("BC_Corniche_Nord_E", 21.66, 7.31, 1.47, 10.45, 0.14, 0.08, M_PIERRE)


# ====================================================================================================
# 2. CHAÎNES D'ANGLE HARPÉES (PIERRE DE TUFFEAU ET ROUSSARD ALTERNÉS, COMME SUR LES PHOTOS)
# ====================================================================================================
def chaine_angle_uv(nom, u_coin, v_coin, dir_u, dir_v, h_bas, h_haut, pas=0.31):
    """Construit une chaîne d'angle harpée alternant pierre claire et moellons de roussard."""
    h = h_bas
    idx = 0
    while h + pas <= h_haut + 0.02:
        longue_u = (idx % 2 == 0)
        lu = 0.48 if longue_u else 0.28
        lv = 0.28 if longue_u else 0.48
        u0 = u_coin - 0.03 if dir_u > 0 else u_coin - lu + 0.03
        v0 = v_coin - 0.03 if dir_v > 0 else v_coin - lv + 0.03
        mat_p = M_ROUSSARD if (idx % 3 == 1) else M_PIERRE
        boite_uv(f"{nom}_{idx}", u0, v0, h, lu, lv, pas - 0.02, mat_p, biseau=0.008)
        h += pas
        idx += 1


# 4 angles du corps principal
chaine_angle_uv("BC_Chaine_SW",  0.00, 0.00, +1, +1, -0.60, 3.42)
chaine_angle_uv("BC_Chaine_NW", 21.66, 0.00, -1, +1, -0.60, 3.42)
chaine_angle_uv("BC_Chaine_SE",  0.00, 7.33, +1, -1, -0.80, 3.42)
chaine_angle_uv("BC_Chaine_NE", 21.66, 7.33, -1, -1, -0.80, 3.42)
# 2 angles sud du four à pain
chaine_angle_uv("BC_Chaine_Four_SW", -2.80, V0_FOUR, +1, +1, -0.40, 1.68, pas=0.28)
chaine_angle_uv("BC_Chaine_Four_SE", -2.80, V1_FOUR, +1, -1, -0.40, 1.68, pas=0.28)
# 2 angles nord de l'aile basse
chaine_angle_uv("BC_Chaine_Aile_NW", 32.11, 3.57, -1, +1, -0.60, 1.45, pas=0.28)
chaine_angle_uv("BC_Chaine_Aile_NE", 32.11, 7.33, -1, -1, -0.80, 1.45, pas=0.28)


# ====================================================================================================
# 3. BAIES CREUSÉES (PORTES, FENÊTRES, JOURS) SUR LES 4 FAÇADES D'APRÈS LE DXF ET LES PHOTOS
# ====================================================================================================
decoupes_corps = []
decoupes_aile = []


def ajouter_baie_uv(cible_decoupes, nom, face, pos_u_ou_v, h_bas, larg, haut,
                    est_porte=False, v_mur=None, u_mur=None, nb_vantaux=2, nb_petits_bois_h=3,
                    avec_imposte=False, volet_bois=False, jour_pignon=False):
    """
    Crée le volume de découpe booléenne + l'encadrement en pierre de taille + la menuiserie et les vitrages.
    `face` in ('W', 'E', 'S', 'N').
    """
    prof_mur = 0.55
    if face == "W":
        vm = 0.00 if v_mur is None else v_mur
        boite_dec = boite_uv(f"Dec_{nom}", pos_u_ou_v, vm - 0.15, h_bas, larg, prof_mur, haut, M_ENDUIT, biseau=0)
        cible_decoupes.append(boite_dec)
        # Encadrement en pierre de taille (jambages + linteau + appui)
        ep_j = 0.18
        hl = 0.24
        boite_uv(f"EncG_{nom}", pos_u_ou_v - ep_j, vm - 0.025, h_bas, ep_j, 0.18, haut, M_PIERRE)
        boite_uv(f"EncD_{nom}", pos_u_ou_v + larg, vm - 0.025, h_bas, ep_j, 0.18, haut, M_PIERRE)
        boite_uv(f"Lint_{nom}", pos_u_ou_v - ep_j, vm - 0.03, h_bas + haut, larg + 2 * ep_j, 0.20, hl, M_PIERRE)
        if not est_porte:
            boite_uv(f"App_{nom}", pos_u_ou_v - ep_j - 0.03, vm - 0.06, h_bas - 0.10, larg + 2 * ep_j + 0.06, 0.24, 0.10, M_PIERRE)
        else:
            boite_uv(f"Seuil_{nom}", pos_u_ou_v - 0.08, vm - 0.28, h_bas - 0.12, larg + 0.16, 0.45, 0.12, M_PIERRE)
        # Menuiserie et vitrage en retrait de 18 cm
        v_men = vm + 0.18
        boite_uv(f"Vitre_{nom}", pos_u_ou_v + 0.05, v_men + 0.02, h_bas + 0.05, larg - 0.10, 0.02, haut - 0.10, M_VITRE, biseau=0)
        c_cadre = 0.06
        boite_uv(f"CadB_{nom}", pos_u_ou_v, v_men, h_bas, larg, 0.05, c_cadre, M_BLANC, biseau=0)
        boite_uv(f"CadH_{nom}", pos_u_ou_v, v_men, h_bas + haut - c_cadre, larg, 0.05, c_cadre, M_BLANC, biseau=0)
        boite_uv(f"CadG_{nom}", pos_u_ou_v, v_men, h_bas, c_cadre, 0.05, haut, M_BLANC, biseau=0)
        boite_uv(f"CadD_{nom}", pos_u_ou_v + larg - c_cadre, v_men, h_bas, c_cadre, 0.05, haut, M_BLANC, biseau=0)
        if nb_vantaux == 2 and larg >= 0.70:
            boite_uv(f"Men_{nom}", pos_u_ou_v + 0.5 * larg - 0.025, v_men, h_bas, 0.05, 0.05, haut, M_BLANC, biseau=0)
        if est_porte:
            boite_uv(f"Soub_{nom}", pos_u_ou_v + 0.04, v_men + 0.005, h_bas + 0.04, larg - 0.08, 0.04, 0.52, M_BLANC, biseau=0)
        for k in range(1, nb_petits_bois_h):
            hk = h_bas + k * (haut / nb_petits_bois_h)
            boite_uv(f"Trav_{nom}_{k}", pos_u_ou_v + 0.04, v_men + 0.005, hk - 0.015, larg - 0.08, 0.035, 0.03, M_BLANC, biseau=0)

    elif face == "E":
        vm = 7.33 if v_mur is None else v_mur
        boite_dec = boite_uv(f"Dec_{nom}", pos_u_ou_v, vm - prof_mur + 0.15, h_bas, larg, prof_mur, haut, M_ENDUIT, biseau=0)
        cible_decoupes.append(boite_dec)
        ep_j = 0.16 if not volet_bois else 0.12
        hl = 0.24 if not volet_bois else 0.18
        boite_uv(f"EncG_{nom}", pos_u_ou_v - ep_j, vm - 0.155, h_bas, ep_j, 0.18, haut, M_PIERRE)
        boite_uv(f"EncD_{nom}", pos_u_ou_v + larg, vm - 0.155, h_bas, ep_j, 0.18, haut, M_PIERRE)
        boite_uv(f"Lint_{nom}", pos_u_ou_v - ep_j, vm - 0.16, h_bas + haut, larg + 2 * ep_j, 0.19, hl, M_PIERRE)
        if not est_porte:
            boite_uv(f"App_{nom}", pos_u_ou_v - ep_j - 0.03, vm - 0.18, h_bas - 0.10, larg + 2 * ep_j + 0.06, 0.24, 0.10, M_PIERRE)
        else:
            # Perron en pierre de 3 marches côté cour est (h_cour = -0,60 m), comme sur la photo de la cour
            if not volet_bois:
                for m_i in range(3):
                    hm = -0.60 + m_i * 0.16
                    prof_m = 0.85 - m_i * 0.24
                    boite_uv(f"Perron_{nom}_{m_i}", pos_u_ou_v - 0.14, vm - 0.05, hm, larg + 0.28, prof_m, 0.16, M_ROUSSARD)
            else:
                boite_uv(f"Seuil_{nom}", pos_u_ou_v - 0.06, vm - 0.05, h_bas - 0.10, larg + 0.12, 0.25, 0.10, M_PIERRE)
        v_men = vm - 0.22
        if volet_bois:
            # Portes pleines en bois refaites sur l'aile nord (étroites : 0,66 m à 0,80 m)
            boite_uv(f"PorteBois_{nom}", pos_u_ou_v + 0.02, v_men, h_bas + 0.02, larg - 0.04, 0.05, haut - 0.04, M_BOIS_PORTE, biseau=0.005)
            # Traverses / pentures discrètes
            for hk in [h_bas + 0.35, h_bas + haut - 0.35]:
                boite_uv(f"Pent_{nom}_{hk:.2f}", pos_u_ou_v + 0.04, v_men + 0.04, hk, larg - 0.08, 0.02, 0.05, M_BLANC, biseau=0)
        else:
            boite_uv(f"Vitre_{nom}", pos_u_ou_v + 0.05, v_men - 0.01, h_bas + 0.05, larg - 0.10, 0.02, haut - 0.10, M_VITRE, biseau=0)
            c_cadre = 0.06
            boite_uv(f"CadB_{nom}", pos_u_ou_v, v_men, h_bas, larg, 0.05, c_cadre, M_BLANC, biseau=0)
            boite_uv(f"CadH_{nom}", pos_u_ou_v, v_men, h_bas + haut - c_cadre, larg, 0.05, c_cadre, M_BLANC, biseau=0)
            boite_uv(f"CadG_{nom}", pos_u_ou_v, v_men, h_bas, c_cadre, 0.05, haut, M_BLANC, biseau=0)
            boite_uv(f"CadD_{nom}", pos_u_ou_v + larg - c_cadre, v_men, h_bas, c_cadre, 0.05, haut, M_BLANC, biseau=0)
            if nb_vantaux == 2 and larg >= 0.70:
                boite_uv(f"Men_{nom}", pos_u_ou_v + 0.5 * larg - 0.025, v_men, h_bas, 0.05, 0.05, haut, M_BLANC, biseau=0)
            if est_porte:
                boite_uv(f"Soub_{nom}", pos_u_ou_v + 0.04, v_men + 0.005, h_bas + 0.04, larg - 0.08, 0.04, 0.52, M_BLANC, biseau=0)
            if avec_imposte:
                h_imp = h_bas + haut - 0.45
                boite_uv(f"Imp_{nom}", pos_u_ou_v, v_men, h_imp, larg, 0.06, 0.06, M_BLANC, biseau=0)
            for k in range(1, nb_petits_bois_h):
                hk = h_bas + k * ((haut - (0.45 if avec_imposte else 0.0)) / nb_petits_bois_h)
                boite_uv(f"Trav_{nom}_{k}", pos_u_ou_v + 0.04, v_men + 0.005, hk - 0.015, larg - 0.08, 0.035, 0.03, M_BLANC, biseau=0)

    elif face in ("S", "N"):
        um = (0.00 if face == "S" else 21.66) if u_mur is None else u_mur
        u_dec = um - 0.15 if face == "S" else um - prof_mur + 0.15
        boite_dec = boite_uv(f"Dec_{nom}", u_dec, pos_u_ou_v, h_bas, prof_mur, larg, haut, M_ENDUIT, biseau=0)
        cible_decoupes.append(boite_dec)
        ep_j = 0.14
        u_enc = um - 0.02 if face == "S" else um - 0.14
        boite_uv(f"EncG_{nom}", u_enc, pos_u_ou_v - ep_j, h_bas, 0.16, ep_j, haut, M_PIERRE)
        boite_uv(f"EncD_{nom}", u_enc, pos_u_ou_v + larg, h_bas, 0.16, ep_j, haut, M_PIERRE)
        boite_uv(f"Lint_{nom}", u_enc, pos_u_ou_v - ep_j, h_bas + haut, 0.17, larg + 2 * ep_j, 0.18, M_PIERRE)
        boite_uv(f"App_{nom}", u_enc - 0.02, pos_u_ou_v - ep_j - 0.02, h_bas - 0.08, 0.20, larg + 2 * ep_j + 0.04, 0.08, M_PIERRE)
        u_men = um + 0.18 if face == "S" else um - 0.22
        boite_uv(f"Vitre_{nom}", u_men, pos_u_ou_v + 0.03, h_bas + 0.03, 0.02, larg - 0.06, haut - 0.06, M_VITRE, biseau=0)
        if not jour_pignon:
            boite_uv(f"Cad_{nom}", u_men - 0.01, pos_u_ou_v, h_bas, 0.04, larg, 0.05, M_BLANC, biseau=0)
            boite_uv(f"CadH_{nom}", u_men - 0.01, pos_u_ou_v, h_bas + haut - 0.05, 0.04, larg, 0.05, M_BLANC, biseau=0)
            boite_uv(f"Trav_{nom}", u_men - 0.01, pos_u_ou_v, h_bas + 0.5 * haut, 0.04, larg, 0.03, M_BLANC, biseau=0)


# --- 3a. Façade Ouest (côté terrasse / jardin) d'après le DXF et `basse-cour-facade-ouest.jpg` ------
# Corps principal (u = 0,00 .. 21,66 m) : 5 grandes baies + 1 petite baie carrée
ajouter_baie_uv(decoupes_corps, "W_Fenetre_Sud",  "W",  1.92, 0.72, 1.00, 1.85, est_porte=False, nb_vantaux=2, nb_petits_bois_h=3)
ajouter_baie_uv(decoupes_corps, "W_Porte_Sud",    "W",  4.84, 0.00, 1.10, 2.25, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4)
ajouter_baie_uv(decoupes_corps, "W_Fenetre_Mil",  "W",  8.52, 0.85, 1.15, 1.88, est_porte=False, nb_vantaux=2, nb_petits_bois_h=3)
ajouter_baie_uv(decoupes_corps, "W_Porte_Nord",   "W", 13.78, 0.00, 1.10, 2.30, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4)
ajouter_baie_uv(decoupes_corps, "W_Petite_Baie",  "W", 16.92, 1.38, 0.45, 0.55, est_porte=False, nb_vantaux=1, nb_petits_bois_h=2)
ajouter_baie_uv(decoupes_corps, "W_Fenetre_Nord", "W", 19.05, 0.68, 1.00, 1.80, est_porte=False, nb_vantaux=2, nb_petits_bois_h=3)

# Aile nord côté ouest (v = 3,57 m) : 4 petits jours rectangulaires sous l'égout (DXF + photo chantier)
for idx_j, u_j in enumerate([23.00, 25.45, 28.05, 30.80]):
    boite_dec = boite_uv(f"Dec_W_Jour_Aile_{idx_j}", u_j, 3.45, 1.08, 0.24, 0.45, 0.34, M_ENDUIT, biseau=0)
    decoupes_aile.append(boite_dec)
    boite_uv(f"Fond_W_Jour_Aile_{idx_j}", u_j + 0.02, 3.70, 1.10, 0.20, 0.04, 0.30, M_VITRE, biseau=0)

# --- 3b. Façade Est (côté cour) d'après le DXF et la photo de la cour (`media_1794155594200`) -------
# Sol de la cour est à h = -0,60 m (par rapport à la terrasse ouest H = 0,00 m) :
# - Baie 1 (u = 1,77..2,77 m) : fenêtre près du pignon sud
# - Baie 2 (u = 4,80..5,78 m) : porte vitrée à 3 marches
# - Baie 3 (u = 7,96..8,90 m) : haute porte vitrée à imposte et 3 marches
# - Baie 4 (u = 10,60..11,54 m) : fenêtre à 2 vantaux
# - Baie 5 (u = 13,17..14,09 m) : porte vitrée sous la lucarne passante (3 marches)
# - Petit jour 1 (u = 15,70..16,05 m)
# - Baie 6 (u = 17,53..18,45 m) : porte vitrée à 3 marches
# - Petit jour 2 (u = 19,89..20,21 m)
ajouter_baie_uv(decoupes_corps, "E_Fenetre_1",    "E",  1.77,  0.65, 1.00, 1.70, est_porte=False, nb_vantaux=2, nb_petits_bois_h=3)
ajouter_baie_uv(decoupes_corps, "E_Porte_2",      "E",  4.80, -0.12, 0.98, 1.95, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4)
ajouter_baie_uv(decoupes_corps, "E_Porte_Imp_3",  "E",  7.96, -0.12, 0.94, 2.50, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4, avec_imposte=True)
ajouter_baie_uv(decoupes_corps, "E_Fenetre_4",    "E", 10.60,  0.42, 0.94, 1.68, est_porte=False, nb_vantaux=2, nb_petits_bois_h=3)
ajouter_baie_uv(decoupes_corps, "E_Porte_5",      "E", 13.17, -0.12, 0.92, 2.10, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4)
ajouter_baie_uv(decoupes_corps, "E_PetitJour_1",  "E", 15.70,  1.23, 0.35, 0.48, est_porte=False, nb_vantaux=1, nb_petits_bois_h=1)
ajouter_baie_uv(decoupes_corps, "E_Porte_6",      "E", 17.53, -0.12, 0.92, 2.10, est_porte=True,  nb_vantaux=2, nb_petits_bois_h=4)
ajouter_baie_uv(decoupes_corps, "E_PetitJour_2",  "E", 19.89,  1.13, 0.32, 0.40, est_porte=False, nb_vantaux=1, nb_petits_bois_h=1)

# Aile nord côté cour est (u = 21,66 .. 32,11 m) : 4 portes étroites en bois (0,66 m et 0,80 m dans le DXF)
ajouter_baie_uv(decoupes_aile, "E_Aile_Porte_1", "E", 22.39, -0.58, 0.66, 1.81, est_porte=True, volet_bois=True)
ajouter_baie_uv(decoupes_aile, "E_Aile_Porte_2", "E", 24.96, -0.58, 0.66, 1.81, est_porte=True, volet_bois=True)
ajouter_baie_uv(decoupes_aile, "E_Aile_Porte_3", "E", 27.46, -0.58, 0.66, 1.81, est_porte=True, volet_bois=True)
ajouter_baie_uv(decoupes_aile, "E_Aile_Porte_4", "E", 29.79, -0.58, 0.80, 1.86, est_porte=True, volet_bois=True)

# --- 3c. Pignon Sud (u = 0,00 m) et Pignon Nord (u = 21,66 m) ---------------------------------------
# Pignon sud : 2 petits jours étroits (meurtrières d'étage) de part et d'autre du four à pain (photo `media_1794155599609`)
ajouter_baie_uv(decoupes_corps, "S_Jour_Ouest", "S", 1.55, 3.82, 0.26, 0.58, est_porte=False, jour_pignon=True)
ajouter_baie_uv(decoupes_corps, "S_Jour_Est",   "S", 5.52, 3.82, 0.26, 0.58, est_porte=False, jour_pignon=True)

# Pignon nord (u = 21,66 m) : 1 fenêtre au RdC côté ouest + 2 petites baies dans le pignon
ajouter_baie_uv(decoupes_corps, "N_Fenetre_RdC", "N", 1.25, 0.95, 0.62, 0.78, est_porte=False, nb_vantaux=1, nb_petits_bois_h=2)
ajouter_baie_uv(decoupes_corps, "N_Baie_Ouest",  "N", 1.65, 3.82, 0.58, 0.85, est_porte=False, nb_vantaux=1, nb_petits_bois_h=2)
ajouter_baie_uv(decoupes_corps, "N_Baie_Est",    "N", 5.10, 3.82, 0.58, 0.85, est_porte=False, nb_vantaux=1, nb_petits_bois_h=2)


def appliquer_decoupes(obj_cible, liste_dec):
    if not liste_dec:
        return
    bpy.ops.object.select_all(action='DESELECT')
    for o in liste_dec:
        o.select_set(True)
    bpy.context.view_layer.objects.active = liste_dec[0]
    if len(liste_dec) > 1:
        bpy.ops.object.join()
    union_dec = bpy.context.active_object
    mod = obj_cible.modifiers.new("Decoupe_Baies", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = union_dec
    bpy.context.view_layer.objects.active = obj_cible
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(union_dec, do_unlink=True)


appliquer_decoupes(corps_principal, decoupes_corps)
appliquer_decoupes(aile_nord, decoupes_aile)


# ====================================================================================================
# 4. LUCARNES (4 SUR LE VERSANT OUEST DONT 1 PASSANTE, 2 SUR LE VERSANT EST DONT 1 PASSANTE) + VELUX
# ====================================================================================================
def creer_lucarne_uv(nom, cote, u_centre, h_appui, larg_ext, h_fen, est_passante=False):
    """
    Construit une lucarne à fronton triangulaire (passante ou de toiture).
    Sur la façade est (`media_1794155594200`), la lucarne passante est maçonnée en enduit ocre dans le prolongement
    du mur de façade avec chaînes d'angle en pierre.
    """
    u0 = u_centre - 0.5 * larg_ext
    u1 = u_centre + 0.5 * larg_ext
    h_sabliere = h_appui + h_fen + 0.16
    h_pointe = h_sabliere + 0.42 * larg_ext
    vm = 3.665
    pente_toit = (7.65 - 3.51) / 3.665  # ~1,130

    if cote == "W":
        v_face = 0.00 if est_passante else 0.24
        v_arr = (h_pointe - 3.51) / pente_toit + 0.15
        v_bas_arr = (h_appui - 3.51) / pente_toit + 0.15 if est_passante else v_face + 0.10
    else:
        v_face = 7.33 if est_passante else 7.09
        v_arr = 7.33 - ((h_pointe - 3.51) / pente_toit + 0.15)
        v_bas_arr = 7.33 - ((h_appui - 3.51) / pente_toit + 0.15) if est_passante else v_face - 0.10

    mat_jouee = M_ENDUIT if est_passante else M_ARDOISE
    mat_front = M_ENDUIT if (est_passante and cote == "E") else M_PIERRE

    # Corps de la lucarne (jouées reposant sur le rampant + fronton)
    bm = bmesh.new()
    um = 0.5 * (u0 + u1)
    prof_f = [
        (u0, v_face, h_appui),
        (u1, v_face, h_appui),
        (u1, v_face, h_sabliere),
        (um, v_face, h_pointe),
        (u0, v_face, h_sabliere),
    ]
    h_bas_arr = max(h_appui, 3.51 + (v_bas_arr if cote == "W" else 7.33 - v_bas_arr) * pente_toit)
    prof_b = [
        (u0, v_bas_arr, h_bas_arr),
        (u1, v_bas_arr, h_bas_arr),
        (u1, v_arr,     h_sabliere),
        (um, v_arr,     h_pointe),
        (u0, v_arr,     h_sabliere),
    ]
    vs_f = [bm.verts.new(uv_vers_monde(u, v, h)) for u, v, h in prof_f]
    vs_b = [bm.verts.new(uv_vers_monde(u, v, h)) for u, v, h in prof_b]
    if cote == "W":
        bm.faces.new(vs_f[::-1])
        bm.faces.new(vs_b)
        for i in range(5):
            j = (i + 1) % 5
            bm.faces.new([vs_f[i], vs_b[i], vs_b[j], vs_f[j]])
    else:
        bm.faces.new(vs_f)
        bm.faces.new(vs_b[::-1])
        for i in range(5):
            j = (i + 1) % 5
            bm.faces.new([vs_b[i], vs_f[i], vs_f[j], vs_b[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    creer_objet_bm(f"LucCorps_{nom}", bm, mat_jouee)

    # Façade avant en pierre / enduit et piedroits
    ep_f = 0.14
    vf0 = v_face - 0.02 if cote == "W" else v_face - ep_f + 0.02
    larg_fen = larg_ext - 0.30
    uf0 = u_centre - 0.5 * larg_fen
    boite_uv(f"LucPiedG_{nom}", u0, vf0, h_appui, 0.15, ep_f, h_fen + 0.12, M_PIERRE)
    boite_uv(f"LucPiedD_{nom}", u1 - 0.15, vf0, h_appui, 0.15, ep_f, h_fen + 0.12, M_PIERRE)
    boite_uv(f"LucApp_{nom}", u0 - 0.04, vf0 - (0.04 if cote == "W" else -0.04), h_appui - 0.08, larg_ext + 0.08, ep_f + 0.06, 0.08, M_PIERRE)
    boite_uv(f"LucLint_{nom}", u0 - 0.02, vf0, h_appui + h_fen, larg_ext + 0.04, ep_f, 0.16, mat_front)

    # Vitrage et menuiserie de la lucarne (au nu avant de l'ouverture entre les piedroits)
    v_vit = v_face - (0.005 if cote == "W" else -0.005)
    boite_uv(f"LucVitre_{nom}", uf0, v_vit - 0.01, h_appui + 0.02, larg_fen, 0.02, h_fen - 0.02, M_VITRE, biseau=0)
    boite_uv(f"LucMenV_{nom}", u_centre - 0.02, v_vit - 0.02, h_appui, 0.04, 0.04, h_fen, M_BLANC, biseau=0)
    for k in range(1, 3):
        hk = h_appui + k * (h_fen / 3.0)
        boite_uv(f"LucMenH_{nom}_{k}", uf0, v_vit - 0.02, hk, larg_fen, 0.04, 0.03, M_BLANC, biseau=0)

    # Toiture à deux petits pans de la lucarne en ardoise
    deb_l = 0.08
    bm_t = bmesh.new()
    vf_ext = v_face - deb_l if cote == "W" else v_face + deb_l
    t_prof = [
        (u0 - deb_l, h_sabliere - 0.04),
        (um,         h_pointe + 0.04),
        (u1 + deb_l, h_sabliere - 0.04),
        (u1 + deb_l, h_sabliere + 0.03),
        (um,         h_pointe + 0.11),
        (u0 - deb_l, h_sabliere + 0.03),
    ]
    vt_f = [bm_t.verts.new(uv_vers_monde(u, vf_ext, h)) for u, h in t_prof]
    vt_b = [bm_t.verts.new(uv_vers_monde(u, v_arr,  h)) for u, h in t_prof]
    bm_t.faces.new(vt_f[::-1] if cote == "W" else vt_f)
    bm_t.faces.new(vt_b if cote == "W" else vt_b[::-1])
    for i in range(6):
        j = (i + 1) % 6
        if cote == "W":
            bm_t.faces.new([vt_f[i], vt_b[i], vt_b[j], vt_f[j]])
        else:
            bm_t.faces.new([vt_b[i], vt_f[i], vt_f[j], vt_b[j]])
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    creer_objet_bm(f"LucToit_{nom}", bm_t, M_ARDOISE)


# 4 lucarnes sur le versant Ouest (positions u relevées dans le DXF : 3,48 m, 9,28 m, 14,28 m passante, 18,95 m)
creer_lucarne_uv("W_Luc1", "W",  3.48, 3.92, 0.96, 1.12, est_passante=False)
creer_lucarne_uv("W_Luc2", "W",  9.28, 3.92, 0.96, 1.12, est_passante=False)
creer_lucarne_uv("W_LucPass3", "W", 14.28, 3.35, 1.08, 1.55, est_passante=True)
creer_lucarne_uv("W_Luc4", "W", 18.95, 3.92, 0.96, 1.12, est_passante=False)

# 2 lucarnes sur le versant Est (positions u relevées dans le DXF : 2,52 m et 13,63 m passante)
creer_lucarne_uv("E_Luc1", "E",  2.52, 3.92, 0.94, 1.12, est_passante=False)
creer_lucarne_uv("E_LucPass2", "E", 13.63, 3.25, 1.12, 1.65, est_passante=True)


def creer_velux_uv(nom, cote, u_c, h_bas_v, larg_u, haut_h):
    """Ajoute un châssis de toit (Velux / tabatière) posé en plan incliné sur le versant d'ardoise."""
    pente = (7.65 - 3.51) / 3.665
    h_m = h_bas_v + 0.5 * haut_h
    dist_egout = (h_m - 3.51) / pente
    v_m = dist_egout if cote == "W" else (7.33 - dist_egout)
    dv = haut_h / pente
    v0 = v_m - 0.5 * dv
    v1 = v_m + 0.5 * dv
    if cote == "W":
        h0, h1 = h_m - 0.5 * haut_h + 0.13, h_m + 0.5 * haut_h + 0.13
    else:
        h0, h1 = h_m + 0.5 * haut_h + 0.13, h_m - 0.5 * haut_h + 0.13
    # Cadre incliné suivant la pente du toit
    bm = bmesh.new()
    u0, u1 = u_c - 0.5 * larg_u, u_c + 0.5 * larg_u
    prof = [(v0, h0), (v1, h1), (v1, h1 + 0.06), (v0, h0 + 0.06)]
    vs0 = [bm.verts.new(uv_vers_monde(u0, v, h)) for v, h in prof]
    vs1 = [bm.verts.new(uv_vers_monde(u1, v, h)) for v, h in prof]
    bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([vs0[i], vs1[i], vs1[j], vs0[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    creer_objet_bm(f"VeluxCadre_{nom}", bm, M_ZINC)
    # Vitre inclinée
    bm_v = bmesh.new()
    m_u = 0.06; m_v = 0.05
    dh_m = m_v * pente * (1 if cote == "W" else -1)
    prof_v = [(v0 + m_v, h0 + dh_m + 0.05), (v1 - m_v, h1 - dh_m + 0.05), (v1 - m_v, h1 - dh_m + 0.075), (v0 + m_v, h0 + dh_m + 0.075)]
    vv0 = [bm_v.verts.new(uv_vers_monde(u0 + m_u, v, h)) for v, h in prof_v]
    vv1 = [bm_v.verts.new(uv_vers_monde(u1 - m_u, v, h)) for v, h in prof_v]
    bm_v.faces.new(vv0[::-1]); bm_v.faces.new(vv1)
    for i in range(4):
        j = (i + 1) % 4
        bm_v.faces.new([vv0[i], vv1[i], vv1[j], vv0[j]])
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    creer_objet_bm(f"VeluxVitre_{nom}", bm_v, M_VITRE)


# Châssis de toit : 1 à l'ouest, 2 grands Velux + 2 petites tabatières à l'est (photo `media_1794155594200`)
creer_velux_uv("W_Velux1", "W",  6.72, 4.35, 0.62, 0.55)
creer_velux_uv("E_Tab1",   "E",  6.15, 4.45, 0.36, 0.36)
creer_velux_uv("E_Tab2",   "E",  8.55, 4.35, 0.36, 0.36)
creer_velux_uv("E_Velux1", "E", 11.45, 4.25, 1.18, 0.68)
creer_velux_uv("E_Velux2", "E", 17.55, 4.25, 1.18, 0.68)


# ====================================================================================================
# 5. SOUCHES DE CHEMINÉE (2 SUR LE CORPS PRINCIPAL ; L'AILE NORD N'A PLUS DE CHEMINÉE)
# ====================================================================================================
# 5a. Grande souche du pignon sud (u = -0,05 .. 0,75 m, v = 2,94 .. 4,39 m, sommet souche +8,45 m,
#     3 mitrons en terre cuite jusqu'à +8,77 m = 133,49 m NGF, enduite comme le pignon — photo `media_1794155599609`)
boite_uv("BC_Souche_Sud", -0.04, 2.94, 6.20, 0.78, 1.45, 2.25, M_ENDUIT)
boite_uv("BC_Souche_Sud_Couronnement", -0.09, 2.89, 8.40, 0.88, 1.55, 0.10, M_ROUSSARD)
for idx_m, vm_pot in enumerate([3.22, 3.665, 4.11]):
    boite_uv(f"BC_Mitron_Sud_{idx_m}", 0.22, vm_pot - 0.10, 8.50, 0.22, 0.20, 0.27, M_BRIQUE)

# 5b. Souche centrale en brique sur le faîtage (u = 12,45 .. 13,05 m, v = 3,32 .. 4,01 m, sommet +8,25 m + mitron +8,52 m)
boite_uv("BC_Souche_Centre", 12.45, 3.32, 7.10, 0.60, 0.69, 1.15, M_BRIQUE)
boite_uv("BC_Souche_Centre_Cour", 12.40, 3.27, 8.20, 0.70, 0.79, 0.08, M_PIERRE)
boite_uv("BC_Mitron_Centre", 12.64, 3.56, 8.28, 0.22, 0.22, 0.24, M_BRIQUE)


# ====================================================================================================
# 6. MURS D'ABORDS : MURET SUD-EST DE LA COUR EST JUSQU'À LA MAISON DU JARDINIER (TRACÉ HUGUES 8 NOV.)
# ====================================================================================================
# D'après le tracé en rouge de Hugues (`2026-hugues-trace-muret-cour-est.png`) et `2026-hugues-basse-cour-mur-cour-et-ecuries.jpg` :
# - Branche Ouest (rattachée à l'angle SE du corps principal de la Basse Cour, x = 10,22 m, z = -68,49 m) :
#   part vers l'Est sur 7,28 m (jusqu'à x = 17,50 m, z = -68,49 m), tourne à 90° vers le Nord sur 2,01 m
#   (jusqu'à z = -70,50 m), puis fait un court retour à 90° vers l'Est sur 1,30 m (jusqu'à x = 18,80 m, z = -70,50 m).
# - Passage vers le pré Nord (x = 18,80 .. 22,80 m), puis pilier carré en brique et pierre (x = 23,12 m, z = -70,50 m)
#   au pied du grand arbre (`Tree[233]`).
# - Longue branche Est (x = 23,44 .. 46,00 m, z = -70,50 m) qui longe le nord des Écuries et de la Maison du jardinier,
#   puis tourne à 90° vers le Sud (x = 46,00 m, z = -70,50 .. -64,20 m) vers l'angle NE de la Maison du jardinier.
def segment_muret_monde(nom, x0, z0, alt0, x1, z1, alt1, ep=0.42, h_mur=1.15):
    """Construit un segment de muret en moellons + chaperon pierre entre (x0,z0) et (x1,z1) en suivant la pente du sol."""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1e-4:
        return
    nx, nz = -dz / L * (ep * 0.5), dx / L * (ep * 0.5)
    z_bas0, z_bas1 = alt0 - 0.80, alt1 - 0.80
    z_ht0, z_ht1 = alt0 + h_mur, alt1 + h_mur
    bm = bmesh.new()
    v0 = [
        bm.verts.new((x0 - nx, -z0 + nz, z_bas0)),
        bm.verts.new((x0 + nx, -z0 - nz, z_bas0)),
        bm.verts.new((x0 + nx, -z0 - nz, z_ht0)),
        bm.verts.new((x0 - nx, -z0 + nz, z_ht0)),
    ]
    v1 = [
        bm.verts.new((x1 - nx, -z1 + nz, z_bas1)),
        bm.verts.new((x1 + nx, -z1 - nz, z_bas1)),
        bm.verts.new((x1 + nx, -z1 - nz, z_ht1)),
        bm.verts.new((x1 - nx, -z1 + nz, z_ht1)),
    ]
    bm.faces.new(v0[::-1]); bm.faces.new(v1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([v0[i], v1[i], v1[j], v0[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    creer_objet_bm(nom, bm, M_ROUSSARD)

    # Chaperon en pierre (épaisseur +0.08 m, hauteur 0.08 m)
    nxc, nzc = -dz / L * ((ep + 0.08) * 0.5), dx / L * ((ep + 0.08) * 0.5)
    bmc = bmesh.new()
    c0 = [
        bmc.verts.new((x0 - nxc, -z0 + nzc, z_ht0)),
        bmc.verts.new((x0 + nxc, -z0 - nzc, z_ht0)),
        bmc.verts.new((x0 + nxc, -z0 - nzc, z_ht0 + 0.08)),
        bmc.verts.new((x0 - nxc, -z0 + nzc, z_ht0 + 0.08)),
    ]
    c1 = [
        bmc.verts.new((x1 - nxc, -z1 + nzc, z_ht1)),
        bmc.verts.new((x1 + nxc, -z1 - nzc, z_ht1)),
        bmc.verts.new((x1 + nxc, -z1 - nzc, z_ht1 + 0.08)),
        bmc.verts.new((x1 - nxc, -z1 + nzc, z_ht1 + 0.08)),
    ]
    bmc.faces.new(c0[::-1]); bmc.faces.new(c1)
    for i in range(4):
        j = (i + 1) % 4
        bmc.faces.new([c0[i], c1[i], c1[j], c0[j]])
    bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces)
    creer_objet_bm(f"{nom}_Chap", bmc, M_PIERRE)


# Branche Ouest : depuis l'angle SE du corps principal (10.22, -68.49) -> Est -> Nord -> Est
segment_muret_monde("BC_Muret_O1", 10.22, -68.49, 124.47, 17.50, -68.49, 123.82)
segment_muret_monde("BC_Muret_O2", 17.50, -68.28, 123.82, 17.50, -70.71, 123.82)
segment_muret_monde("BC_Muret_O3", 17.50, -70.50, 123.82, 18.85, -70.50, 123.68)

# Pilier carré en brique et pierre au pied de l'arbre (x = 23.12, z = -70.50, alt = 123.23 m)
segment_muret_monde("BC_Pilier_Arbre", 22.80, -70.50, 123.23, 23.44, -70.50, 123.23, ep=0.64, h_mur=1.65)

# Longue branche Est (déplacée sur le tracé z369/z370 de zones.json) en 2 tronçons suivant la pente du terrain
segment_muret_monde("BC_Muret_E1", 23.44, -72.08, 123.28, 34.50, -72.18, 122.56)
segment_muret_monde("BC_Muret_E2", 34.50, -72.18, 122.56, 45.24, -72.29, 121.85)

# Retour à 90° vers le Sud jusqu'à l'angle Nord-Est de la Maison du jardinier (tracé z370)
segment_muret_monde("BC_Muret_Sud_Jard", 45.03, -72.29, 121.85, 45.27, -66.09, 122.16)

# Petit muret de retour nord-est de la cour (au bout de l'aile nord, u = 31,73 m, v = 7,33 .. 9,50 m)
boite_uv("BC_Mur_NE_Cour", 31.73, 7.33, -1.20, 0.38, 2.10, 2.10, M_ROUSSARD)


# ====================================================================================================
# 7. EXPORT GLTF (.GLB) POUR LE NAVIGATEUR ET RENDUS DE CONTRÔLE / ÉLÉVATIONS PAPIER
# ====================================================================================================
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

if ELEVATIONS:
    # Élévations orthographiques à 50 px/m (même convention et JSON que `chateau.py --elevations` pour `grille_elevations.py`)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(134)
    ls = fs.linesets.new("TraitsBC")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_edge_mark = False
    ls.linestyle.color = (0.18, 0.17, 0.16)
    ls.linestyle.thickness = 1.3

    world = bpy.data.worlds.new("FondPapierBC")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    # Lumière douce sans ombre portée marquée pour dessin géométral
    sun_d = bpy.data.lights.new("SoleilElev", type='SUN')
    sun_d.energy = 2.2
    sun_d.use_shadow = False
    sun_o = bpy.data.objects.new("SoleilElev", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(50), math.radians(15), math.radians(20))

    PX_PAR_M = 50
    Z_CENTRE = 128.5
    HAUT_M = 18.0
    LARG_LONG_M = 46.0
    LARG_PIGN_M = 28.0

    u_mil = 14.5
    v_mil = 3.665
    cx, cy, _ = uv_vers_monde(u_mil, v_mil, 0.0)

    def rendre_ortho(nom_fich, pos_uvh, cible_uvh, larg_m, haut_m):
        cam_d = bpy.data.cameras.new(nom_fich)
        cam_d.type = 'ORTHO'
        cam_d.ortho_scale = larg_m
        cam_d.clip_start = 0.5
        cam_d.clip_end = 120.0
        cam_o = bpy.data.objects.new(nom_fich, cam_d)
        scene.collection.objects.link(cam_o)
        p = Vector(uv_vers_monde(*pos_uvh))
        c = Vector(uv_vers_monde(*cible_uvh))
        p.z = Z_CENTRE + (pos_uvh[2] if len(pos_uvh) > 3 else 0.0)
        c.z = Z_CENTRE
        cam_o.location = p
        direction = c - p
        cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam_o
        scene.render.resolution_x = int(round(larg_m * PX_PAR_M))
        scene.render.resolution_y = int(round(haut_m * PX_PAR_M))
        scene.render.filepath = os.path.join(SORTIE, f"{nom_fich}.png")
        bpy.ops.render.render(write_still=True)

    # 4 façades orthographiques
    rendre_ortho("bc-elevation-ouest", (u_mil, -28.0, 0.0), (u_mil, v_mil, 0.0), LARG_LONG_M, HAUT_M)
    rendre_ortho("bc-elevation-est",   (u_mil,  35.0, 0.0), (u_mil, v_mil, 0.0), LARG_LONG_M, HAUT_M)
    rendre_ortho("bc-elevation-sud",   (-25.0, v_mil, 0.0), (u_mil, v_mil, 0.0), LARG_PIGN_M, HAUT_M)
    rendre_ortho("bc-elevation-nord",  ( 52.0, v_mil, 0.0), (u_mil, v_mil, 0.0), LARG_PIGN_M, HAUT_M)

    meta = {
        "bc-elevation-ouest": {"elevation": 0, "largeur": int(LARG_LONG_M * PX_PAR_M), "hauteur": int(HAUT_M * PX_PAR_M), "ppm": PX_PAR_M, "alt0": Z_CENTRE},
        "bc-elevation-est":   {"elevation": 0, "largeur": int(LARG_LONG_M * PX_PAR_M), "hauteur": int(HAUT_M * PX_PAR_M), "ppm": PX_PAR_M, "alt0": Z_CENTRE},
        "bc-elevation-sud":   {"elevation": 0, "largeur": int(LARG_PIGN_M * PX_PAR_M), "hauteur": int(HAUT_M * PX_PAR_M), "ppm": PX_PAR_M, "alt0": Z_CENTRE},
        "bc-elevation-nord":  {"elevation": 0, "largeur": int(LARG_PIGN_M * PX_PAR_M), "hauteur": int(HAUT_M * PX_PAR_M), "ppm": PX_PAR_M, "alt0": Z_CENTRE},
    }
    with open(os.path.join(SORTIE, "bc-elevations.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
else:
    # Vues de contrôle Workbench rapides
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800

    vues_ctrl = [
        ("bc-ouest",      (11.0, -24.0, 4.5), (12.0, 3.5, 3.2)),
        ("bc-pignon-sud", (-16.0, -9.0, 3.2), ( 2.0, 3.6, 3.5)),
        ("bc-cour-est",   (16.0,  26.0, 3.8), (15.0, 4.5, 2.8)),
        ("bc-nord-ouest", (38.0, -16.0, 4.5), (20.0, 4.5, 2.5)),
    ]
    for nom_v, p_uvh, c_uvh in vues_ctrl:
        cam_d = bpy.data.cameras.new(nom_v)
        cam_d.lens = 35
        cam_o = bpy.data.objects.new(nom_v, cam_d)
        scene.collection.objects.link(cam_o)
        p = Vector(uv_vers_monde(*p_uvh))
        c = Vector(uv_vers_monde(*c_uvh))
        cam_o.location = p
        cam_o.rotation_euler = (c - p).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam_o
        scene.render.filepath = os.path.join(SORTIE, f"{nom_v}.png")
        bpy.ops.render.render(write_still=True)
