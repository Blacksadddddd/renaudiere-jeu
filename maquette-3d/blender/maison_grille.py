# -*- coding: utf-8 -*-
"""
Construction procédurale de la Maison de la Grille et des clôtures d'entrée de la Renaudière dans Blender.

Sources :
- Nuage LiDAR HD IGN brut (dalle LHD_FXX_0475_6778_PTS_LAMB93_IGN69.copc.laz, 1357 points toit bâtiment) :
  - Sol moyen au portail et au pavillon : 126,50 m NGF (allée : 126,70 m ; sol pied des murs : 126,40 m)
  - Égout du toit du pavillon : 130,45 m (hauteur sous gouttière : ~4,00 m)
  - Faîtage du pavillon : 133,65 m (hauteur totale : 7,15 m, pente ~38,5°)
  - Pas de souche de cheminée visible au LiDAR (les seuls points au-dessus du faîtage sont des feuillages) ;
    la photo montre une petite souche au faîte du pignon côté portail : hauteur estimée, à vérifier
  - Orientation du faîtage : axe incliné à 80,0° par rapport à l'axe X Est (azimut 10,0° Est du Nord)
  - Piliers monumentaux : sommet des chaperons 129,70 m, sommet des boules 130,22 m (hauteur 3,52 m)
  - Muret d'enceinte en grès roussard : couronnement vers 128,80 - 129,00 m (hauteur ~2,10 - 2,20 m)
- Photos de référence :
  - `sources/photos/autres-batiments/2026-hugues-maison-de-la-grille-cyclamens.jpg` (vue d'ensemble)
  - Photos d'hiver `prive/photos-google/20241222_152948.jpg` et `20241222_152943.jpg` (muret de roussard)
  - Plan de masse : `plan-masse/site.geojson` (polygone batiment Maison de la Grille, Mur d'enceinte ouest, Allée d'arrivée)

Usage :
  blender --background --python maquette-3d/blender/maison_grille.py -- <dossier> [--cuire maquette-3d/blender/maison-grille.glb]
  blender --background --python maquette-3d/blender/maison_grille.py -- maquette-3d/elevations --elevations
"""

import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector, Matrix

# ======================================================================================================
# 1. PARAMÈTRES ET ARGUMENTS CLI
# ======================================================================================================
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos_args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--cuire")]
ELEVATIONS = "--elevations" in argv
VOLUMES = "--volumes" in argv
SORTIE = os.path.abspath(pos_args[0]) if pos_args else os.path.abspath("maquette-3d/elevations" if ELEVATIONS else "rendus-maison-grille")
CUIRE = None
if "--cuire" in argv:
    CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1])
os.makedirs(SORTIE, exist_ok=True)

# ======================================================================================================
# 2. REPÈRE ET CALAGE (Coordonnées métriques Blender : X=Est, Y=Nord, Z=Altitude NGF)
# ======================================================================================================
# Centre du pignon sud du pavillon de garde au sol
X0_PAV = -257.22
Y0_PAV = 46.90
Z0_SOL = 126.50

# Orientation de l'axe longitudinal (faîtage) du pavillon :
# Angle avec l'axe Est (+X) = 80° -> Vecteur unitaire longitudinal U (vers le Nord-Nord-Est)
# Vecteur unitaire transversal V (vers l'Ouest-Nord-Ouest, perpendiculaire au faîtage)
THETA = math.radians(80.0)
UX, UY = math.cos(THETA), math.sin(THETA)      # (0.1736, 0.9848)
VX, VY = -math.sin(THETA), math.cos(THETA)    # (-0.9848, 0.1736)

def monde(u, v, h):
    """Convertit les coordonnées locales du pavillon (u le long de l'axe, v transversal, h altitude NGF)."""
    x = X0_PAV + u * UX + v * VX
    y = Y0_PAV + u * UY + v * VY
    return (x, y, h)

# Dimensions principales du pavillon de garde
LONG_CORPS = 13.40      # longueur du corps principal
LARG_CORPS = 7.00       # largeur extérieure du corps principal (v de -3.50 à +3.50)
H_BASE = 125.80         # semelle / pied de fondation sous le terrain
H_PLINTHE = 127.10      # dessus de la plinthe / soubassement en pierre (+0.60 m)
H_EGOUT = 130.45        # niveau de l'égout du toit / sablière (+3.95 m)
H_FAITAGE = 133.65      # niveau du faîtage (+7.15 m)
DEBORD_TOIT = 0.35      # débord des chevrons à l'égout
DEBORD_RIVE = 0.30      # débord des pannes et rives sur les pignons

# Coordonnées des deux piliers monumentaux du portail
PILIER_N = (-263.00, 43.60, 126.70)   # Pilier Nord (côté maison)
PILIER_S = (-264.30, 38.00, 126.70)   # Pilier Sud (côté muret parc)
LARG_PILIER = 0.85                    # côté de la section carrée du fût
HAUT_FUT = 2.00                       # hauteur du fût
HAUT_CHAP = 0.35                      # hauteur du chaperon mouluré
R_BOULE = 0.20                        # rayon de la boule de couronnement

# ======================================================================================================
# 3. GESTION DES MATÉRIAUX
# ======================================================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat_uni(nom, rgb, rugosite=0.80, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rugosite
        bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m

if ELEVATIONS:
    # Palette spéciale élévations papier : teintes très douces et claires pour contraste optimal Freestyle
    M_BRIQUE    = mat_uni("MG_Brique",    (0.92, 0.88, 0.85), 0.9)
    M_PIERRE    = mat_uni("MG_Pierre",    (0.96, 0.95, 0.93), 0.8)
    M_ROUSSARD  = mat_uni("MG_Roussard",  (0.88, 0.84, 0.80), 0.9)
    M_ARDOISE   = mat_uni("MG_Ardoise",   (0.82, 0.85, 0.89), 0.6)
    M_FER       = mat_uni("MG_Fer",       (0.25, 0.25, 0.27), 0.4, 0.8)
    M_MENUIS    = mat_uni("MG_Menuis",    (0.98, 0.98, 0.98), 0.5)
    M_BOIS      = mat_uni("MG_Bois",      (0.86, 0.82, 0.76), 0.8)
    M_VITRE     = mat_uni("MG_Vitre",     (0.78, 0.82, 0.88), 0.2)
    M_ZINC      = mat_uni("MG_Zinc",      (0.84, 0.86, 0.88), 0.4, 0.5)
    M_TERRE_C   = mat_uni("MG_TerreCuite",(0.88, 0.80, 0.74), 0.8)
    M_SOL_HERBE = mat_uni("MG_Herbe",     (0.88, 0.92, 0.85), 0.9)
    M_GRAVIER   = mat_uni("MG_Gravier",   (0.94, 0.92, 0.88), 0.9)
else:
    # Palette réaliste PBR pour rendu 3D et export GLB
    # 12 nov. 2026 : murs et piliers en moellon enduit ocre, teinte lue sur la photo aux cyclamens (à l'ombre, éclaircie),
    # pas en brique rouge (le nom MG_Brique est gardé pour ne pas casser la page web)
    M_BRIQUE    = mat_uni("MG_Brique",    (0.36, 0.27, 0.15), 0.9)
    M_PIERRE    = mat_uni("MG_Pierre",    (0.55, 0.48, 0.38), 0.78)  # pierre des piliers et encadrements, beige (photo)
    M_ROUSSARD  = mat_uni("MG_Roussard",  (0.17, 0.14, 0.11), 0.92)  # muret de moellons, brun sombre sur la photo
    M_ARDOISE   = mat_uni("MG_Ardoise",   (0.20, 0.23, 0.27), 0.58)  # ardoise naturelle sombre
    M_FER       = mat_uni("MG_Fer",       (0.10, 0.10, 0.11), 0.35, 0.92)  # fer forgé noir satiné
    M_MENUIS    = mat_uni("MG_Menuis",    (0.92, 0.92, 0.90), 0.50)  # menuiseries peintes blanc cassé
    M_BOIS      = mat_uni("MG_Bois",      (0.42, 0.32, 0.22), 0.85)  # chêne/châtaignier des chevrons
    M_VITRE     = mat_uni("MG_Vitre",     (0.12, 0.16, 0.22), 0.12, 0.08)  # vitrage teinté
    M_ZINC      = mat_uni("MG_Zinc",      (0.50, 0.53, 0.56), 0.42, 0.65)  # zinc de couverture
    M_TERRE_C   = mat_uni("MG_TerreCuite",(0.62, 0.26, 0.16), 0.80)  # mitrons en terre cuite
    M_SOL_HERBE = mat_uni("MG_Herbe",     (0.32, 0.44, 0.22), 0.92)  # pelouse sous-bois
    M_GRAVIER   = mat_uni("MG_Gravier",   (0.72, 0.68, 0.60), 0.88)  # gravier de l'allée

# ======================================================================================================
# 4. FONCTIONS UTILITAIRES DE GÉOMÉTRIE
# ======================================================================================================
def creer_objet(nom, bm, mat=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    scene.collection.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    return ob

def boite_monde(nom, x0, x1, y0, y1, z0, z1, mat=None):
    """Crée un parallélépipède aligné sur les axes du monde (X, Y, Z)."""
    bm = bmesh.new()
    verts = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    faces_idx = [
        (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
        (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)
    ]
    for f in faces_idx:
        bm.faces.new([verts[i] for i in f])
    return creer_objet(nom, bm, mat)

def prisme_uvh(nom, profil_vh, u0, u1, mat=None):
    """Extrude un profil (v, h) le long de l'axe longitudinal u, de u0 à u1."""
    bm = bmesh.new()
    s0 = [bm.verts.new(monde(u0, v, h)) for v, h in profil_vh]
    s1 = [bm.verts.new(monde(u1, v, h)) for v, h in profil_vh]
    n = len(profil_vh)
    bm.faces.new(s0[::-1])
    bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    return creer_objet(nom, bm, mat)

def poly_extrude_vertical(nom, poly_xy, z0, z1, mat=None):
    """Extrude un polygone dans le plan (X, Y) entre deux altitudes z0 et z1, avec UV en mètres."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    s0 = [bm.verts.new((x, y, z0)) for x, y in poly_xy]
    s1 = [bm.verts.new((x, y, z1)) for x, y in poly_xy]
    n = len(poly_xy)
    f_bas = bm.faces.new(s0[::-1])
    f_haut = bm.faces.new(s1)
    for f in (f_bas, f_haut):
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x, loop.vert.co.y)
    s_acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        seg_l = math.hypot(poly_xy[j][0] - poly_xy[i][0], poly_xy[j][1] - poly_xy[i][1])
        f_lat = bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
        uvs_lat = [(s_acc, 0.0), (s_acc + seg_l, 0.0), (s_acc + seg_l, z1 - z0), (s_acc, z1 - z0)]
        for loop, uv in zip(f_lat.loops, uvs_lat):
            loop[uv_layer].uv = uv
        s_acc += seg_l
    return creer_objet(nom, bm, mat)

# ======================================================================================================
# 5. MODÉLISATION DE LA MAISON DE LA GRILLE (PAVILLON DE GARDE)
# ======================================================================================================
def construire_pavillon_garde():
    """Construit le pavillon de garde en brique et pierre avec sa toiture ardoise."""
    dv = LARG_CORPS / 2.0  # 3.50 m

    # 1. Soubassement en pierre de taille (plinthe)
    prisme_uvh("MG_Plinthe_Corps",
               [(-dv - 0.05, H_BASE), (dv + 0.05, H_BASE), (dv + 0.05, H_PLINTHE), (-dv - 0.05, H_PLINTHE)],
               -0.05, LONG_CORPS + 0.05, M_PIERRE)

    # 2. Murs en brique du corps principal
    # Murs gouttereaux Est (+V) et Ouest (-V) avec ouvertures
    prisme_uvh("MG_Mur_Gouttereau_Est_Bas",
               [(dv - 0.45, H_PLINTHE), (dv, H_PLINTHE), (dv, 127.20), (dv - 0.45, 127.20)],
               0.0, LONG_CORPS, M_BRIQUE)
    prisme_uvh("MG_Mur_Gouttereau_Est_Haut",
               [(dv - 0.45, 129.28), (dv, 129.28), (dv, H_EGOUT), (dv - 0.45, H_EGOUT)],
               0.0, LONG_CORPS, M_BRIQUE)
    # Trumeaux entre fenêtres Est
    for u0_t, u1_t in [(0.0, 2.45), (3.55, 6.15), (7.25, 9.85), (10.95, LONG_CORPS)]:
        prisme_uvh(f"MG_Trumeau_Est_{int(u0_t)}",
                   [(dv - 0.45, 127.20), (dv, 127.20), (dv, 129.28), (dv - 0.45, 129.28)],
                   u0_t, u1_t, M_BRIQUE)

    prisme_uvh("MG_Mur_Gouttereau_Ouest",
               [(-dv, H_PLINTHE), (-dv + 0.45, H_PLINTHE), (-dv + 0.45, H_EGOUT), (-dv, H_EGOUT)],
               0.0, LONG_CORPS, M_BRIQUE)

    # Pignon Sud (u = 0, façade principale sur l'allée d'arrivée) avec baies évidées
    # Découpage propre par trumeaux et allèges :
    # Allèges sous fenêtres RDC
    prisme_uvh("MG_Pignon_Allege_G", [(-dv, H_PLINTHE), (-1.55, H_PLINTHE), (-1.55, 127.20), (-dv, 127.20)], 0.0, 0.45, M_BRIQUE)
    prisme_uvh("MG_Pignon_Allege_D", [(1.55, H_PLINTHE), (dv, H_PLINTHE), (dv, 127.20), (1.55, 127.20)], 0.0, 0.45, M_BRIQUE)
    # Trumeaux latéraux
    prisme_uvh("MG_Pignon_Trumeau_Ext_G", [(-dv, 127.20), (-2.65, 127.20), (-2.65, H_EGOUT), (-dv, H_EGOUT)], 0.0, 0.45, M_BRIQUE)
    prisme_uvh("MG_Pignon_Trumeau_Int_G", [(-1.55, 127.20), (-0.70, 127.20), (-0.70, 129.05), (-1.55, 129.05)], 0.0, 0.45, M_BRIQUE)
    prisme_uvh("MG_Pignon_Trumeau_Int_D", [(0.70, 127.20), (1.55, 127.20), (1.55, 129.05), (0.70, 129.05)], 0.0, 0.45, M_BRIQUE)
    prisme_uvh("MG_Pignon_Trumeau_Ext_D", [(2.65, 127.20), (dv, 127.20), (dv, H_EGOUT), (2.65, H_EGOUT)], 0.0, 0.45, M_BRIQUE)
    # Linteaux / Allège d'étage
    prisme_uvh("MG_Pignon_Bande_Intermediaire",
               [(-dv, 129.28), (dv, 129.28), (dv, 130.80), (-dv, 130.80)], 0.0, 0.45, M_BRIQUE)
    # Étage de comble : trumeaux latéraux à la fenêtre d'étage
    prisme_uvh("MG_Pignon_Etage_G",
               [(-dv, 130.80), (-0.60, 130.80), (-0.60, 132.40),
                (-0.60, 133.00), (-dv, H_EGOUT)], 0.0, 0.45, M_BRIQUE)
    prisme_uvh("MG_Pignon_Etage_D",
               [(0.60, 130.80), (dv, 130.80), (dv, H_EGOUT),
                (0.60, 133.00), (0.60, 132.40)], 0.0, 0.45, M_BRIQUE)
    # Triangle de faîte au-dessus de la fenêtre d'étage
    prisme_uvh("MG_Pignon_Faite",
               [(-0.60, 132.58), (0.60, 132.58), (0.0, H_FAITAGE - 0.10)], 0.0, 0.45, M_BRIQUE)

    # Pignon Nord (u = LONG_CORPS)
    profil_pignon = [
        (-dv, H_PLINTHE), (dv, H_PLINTHE),
        (dv, H_EGOUT), (0.0, H_FAITAGE - 0.10), (-dv, H_EGOUT)
    ]
    prisme_uvh("MG_Pignon_Nord", profil_pignon, LONG_CORPS - 0.45, LONG_CORPS, M_BRIQUE)

    # 3. Chaînages d'angle harpés en pierre de taille (4 angles)
    angles_v = [-dv, dv]
    angles_u = [0.0, LONG_CORPS]
    h_assise = 0.35
    nb_assises = int((H_EGOUT - H_PLINTHE) / h_assise) + 1

    bm_chaines = bmesh.new()
    for au in angles_u:
        sens_u = 1.0 if au == 0.0 else -1.0
        for av in angles_v:
            sens_v = 1.0 if av < 0 else -1.0
            for k in range(nb_assises):
                z_b = H_PLINTHE + k * h_assise
                z_h = min(H_PLINTHE + (k + 1) * h_assise, H_EGOUT)
                if z_b >= H_EGOUT:
                    break
                # Alternance harpe longue (0.65 m) / harpe courte (0.42 m)
                # 12 nov. 2026 : la photo ne montre pas de harpes alternées ; chaîne droite à peine saillante
                lu = 0.45
                lv = 0.45
                ep_saillie = 0.01

                u_start = au - sens_u * ep_saillie
                u_end = au + sens_u * lu
                v_start = av - sens_v * ep_saillie
                v_end = av + sens_v * lv

                # Boîte de la pierre de taille
                p0 = monde(u_start, v_start, z_b)
                p1 = monde(u_end, v_start, z_b)
                p2 = monde(u_end, v_end, z_b)
                p3 = monde(u_start, v_end, z_b)
                p4 = monde(u_start, v_start, z_h)
                p5 = monde(u_end, v_start, z_h)
                p6 = monde(u_end, v_end, z_h)
                p7 = monde(u_start, v_end, z_h)

                vs = [bm_chaines.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
                for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                    bm_chaines.faces.new([vs[i] for i in f])
    creer_objet("MG_Chainages_Angles", bm_chaines, M_PIERRE)

    # 4. Baies de la façade Sud (pignon sur allée d'arrivée)
    # A) Porte d'entrée centrale : u = 0, v = [-0.55, +0.55], h = [126.50, 128.95]
    # Encadrement en pierre de taille saillant
    prisme_uvh("MG_Porte_Chambranle_G", [(-0.70, 126.50), (-0.55, 126.50), (-0.55, 129.10), (-0.70, 129.10)], -0.05, 0.48, M_PIERRE)
    prisme_uvh("MG_Porte_Chambranle_D", [(0.55, 126.50), (0.70, 126.50), (0.70, 129.10), (0.55, 129.10)], -0.05, 0.48, M_PIERRE)
    prisme_uvh("MG_Porte_Linteau", [(-0.75, 128.95), (0.75, 128.95), (0.75, 129.25), (-0.75, 129.25)], -0.06, 0.50, M_PIERRE)
    # Menuiserie blanche et imposte vitrée
    prisme_uvh("MG_Porte_Vantail", [(-0.52, 126.52), (0.52, 126.52), (0.52, 128.90), (-0.52, 128.90)], 0.20, 0.25, M_MENUIS)
    prisme_uvh("MG_Porte_Vitre", [(-0.40, 127.70), (0.40, 127.70), (0.40, 128.80), (-0.40, 128.80)], 0.22, 0.24, M_VITRE)

    # B) Deux fenêtres du rez-de-chaussée (v = -2.10 m et v = +2.10 m)
    for s, nom_c in [(-1, "Ouest"), (1, "Est")]:
        cv = s * 2.10
        # Appui saillant mouluré
        prisme_uvh(f"MG_Fenetre_RDC_Appui_{nom_c}", [(cv - 0.55, 127.20), (cv + 0.55, 127.20), (cv + 0.55, 127.35), (cv - 0.55, 127.35)], -0.08, 0.50, M_PIERRE)
        # Jambages et linteau
        prisme_uvh(f"MG_Fenetre_RDC_Jamb_G_{nom_c}", [(cv - 0.55, 127.35), (cv - 0.42, 127.35), (cv - 0.42, 129.05), (cv - 0.55, 129.05)], -0.04, 0.48, M_PIERRE)
        prisme_uvh(f"MG_Fenetre_RDC_Jamb_D_{nom_c}", [(cv + 0.42, 127.35), (cv + 0.55, 127.35), (cv + 0.55, 129.05), (cv + 0.42, 129.05)], -0.04, 0.48, M_PIERRE)
        prisme_uvh(f"MG_Fenetre_RDC_Lint_{nom_c}", [(cv - 0.60, 129.05), (cv + 0.60, 129.05), (cv + 0.60, 129.28), (cv - 0.60, 129.28)], -0.05, 0.49, M_PIERRE)
        # Menuiserie blanche et vitrage
        prisme_uvh(f"MG_Fenetre_RDC_Chassis_{nom_c}", [(cv - 0.40, 127.37), (cv + 0.40, 127.37), (cv + 0.40, 129.03), (cv - 0.40, 129.03)], 0.20, 0.24, M_MENUIS)
        prisme_uvh(f"MG_Fenetre_RDC_Vitre_{nom_c}", [(cv - 0.35, 127.42), (cv + 0.35, 127.42), (cv + 0.35, 128.98), (cv - 0.35, 128.98)], 0.22, 0.23, M_VITRE)

    # C) Fenêtre d'étage au pignon Sud (centrée au-dessus de la porte)
    # Appui
    prisme_uvh("MG_Fenetre_Etage_Appui", [(-0.55, 130.80), (0.55, 130.80), (0.55, 130.95), (-0.55, 130.95)], -0.08, 0.50, M_PIERRE)
    # Jambages et linteau
    prisme_uvh("MG_Fenetre_Etage_Jamb_G", [(-0.55, 130.95), (-0.42, 130.95), (-0.42, 132.35), (-0.55, 132.35)], -0.04, 0.48, M_PIERRE)
    prisme_uvh("MG_Fenetre_Etage_Jamb_D", [(0.42, 130.95), (0.55, 130.95), (0.55, 132.35), (0.42, 132.35)], -0.04, 0.48, M_PIERRE)
    prisme_uvh("MG_Fenetre_Etage_Lint", [(-0.60, 132.35), (0.60, 132.35), (0.60, 132.58), (-0.60, 132.58)], -0.05, 0.49, M_PIERRE)
    # Menuiserie
    prisme_uvh("MG_Fenetre_Etage_Chassis", [(-0.40, 130.97), (0.40, 130.97), (0.40, 132.33), (-0.40, 132.33)], 0.20, 0.24, M_MENUIS)
    prisme_uvh("MG_Fenetre_Etage_Vitre", [(-0.35, 131.02), (0.35, 131.02), (0.35, 132.28), (-0.35, 132.28)], 0.22, 0.23, M_VITRE)

    # D) Bandeau d'étage filant sous les fenêtres du RDC et couronnant les linteaux
    prisme_uvh("MG_Bandeau_Linteaux_Sud", [(-dv - 0.05, 129.05), (dv + 0.05, 129.05), (dv + 0.05, 129.20), (-dv - 0.05, 129.20)], -0.06, 0.0, M_PIERRE)

    # 5. Baies de la façade Est (côté parc)
    for idx, u_pos in enumerate([3.0, 6.7, 10.4]):
        # Fenêtres rez-de-chaussée Est
        v_ext = dv
        bm_fen = bmesh.new()
        # Appui
        p0 = monde(u_pos - 0.55, v_ext - 0.05, 127.20)
        p1 = monde(u_pos + 0.55, v_ext - 0.05, 127.20)
        p2 = monde(u_pos + 0.55, v_ext + 0.08, 127.20)
        p3 = monde(u_pos - 0.55, v_ext + 0.08, 127.20)
        p4 = monde(u_pos - 0.55, v_ext - 0.05, 127.35)
        p5 = monde(u_pos + 0.55, v_ext - 0.05, 127.35)
        p6 = monde(u_pos + 0.55, v_ext + 0.08, 127.35)
        p7 = monde(u_pos - 0.55, v_ext + 0.08, 127.35)
        vs = [bm_fen.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
        for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            bm_fen.faces.new([vs[i] for i in f])
        creer_objet(f"MG_Fenetre_Est_{idx}_Appui", bm_fen, M_PIERRE)

        # Châssis vitré
        bm_vit = bmesh.new()
        v0 = monde(u_pos - 0.40, v_ext - 0.22, 127.38)
        v1 = monde(u_pos + 0.40, v_ext - 0.22, 127.38)
        v2 = monde(u_pos + 0.40, v_ext - 0.22, 129.02)
        v3 = monde(u_pos - 0.40, v_ext - 0.22, 129.02)
        v_verts = [bm_vit.verts.new(p) for p in (v0, v1, v2, v3)]
        bm_vit.faces.new(v_verts)
        creer_objet(f"MG_Fenetre_Est_{idx}_Vitre", bm_vit, M_VITRE)

    # 6. Aile basse / Appentis Ouest (visible au cadastre et sur le LiDAR de u = 6.8 m à u = 13.4 m)
    LARG_APP = 1.90
    H_EGOUT_APP = 128.80
    v_app_ext = -dv - LARG_APP
    prisme_uvh("MG_Plinthe_Appentis",
               [(v_app_ext - 0.05, H_BASE), (-dv, H_BASE), (-dv, H_PLINTHE), (v_app_ext - 0.05, H_PLINTHE)],
               6.80, LONG_CORPS + 0.05, M_PIERRE)
    prisme_uvh("MG_Mur_Appentis",
               [(v_app_ext, H_PLINTHE), (-dv, H_PLINTHE), (-dv, 130.00), (v_app_ext, H_EGOUT_APP)],
               6.85, LONG_CORPS, M_BRIQUE)
    # Toit de l'appentis en ardoise
    prisme_uvh("MG_Toit_Appentis",
               [(v_app_ext - 0.25, H_EGOUT_APP - 0.12), (-dv + 0.05, 130.15),
                (-dv + 0.05, 130.25), (v_app_ext - 0.25, H_EGOUT_APP - 0.02)],
               6.70, LONG_CORPS + 0.25, M_ARDOISE)

    # 7. Charpente et Toiture du Corps Principal
    # A) Versant Ouest : du faîtage (v = 0, h = 133.65) à l'égout ouest (v = -dv - DEBORD_TOIT, h = 130.45)
    # B) Versant Est   : du faîtage (v = 0, h = 133.65) à l'égout est (v = dv + DEBORD_TOIT, h = 130.45)
    v_egout_o = -dv - DEBORD_TOIT
    v_egout_e = dv + DEBORD_TOIT
    ep_toit = 0.12

    bm_toit = bmesh.new()
    # Profil de la couverture
    pts_toit_s = [
        monde(-DEBORD_RIVE, v_egout_o, H_EGOUT - ep_toit),
        monde(-DEBORD_RIVE, 0.0, H_FAITAGE - ep_toit),
        monde(-DEBORD_RIVE, v_egout_e, H_EGOUT - ep_toit),
        monde(-DEBORD_RIVE, v_egout_e, H_EGOUT),
        monde(-DEBORD_RIVE, 0.0, H_FAITAGE),
        monde(-DEBORD_RIVE, v_egout_o, H_EGOUT)
    ]
    u_fin = LONG_CORPS + DEBORD_RIVE
    pts_toit_n = [
        monde(u_fin, v_egout_o, H_EGOUT - ep_toit),
        monde(u_fin, 0.0, H_FAITAGE - ep_toit),
        monde(u_fin, v_egout_e, H_EGOUT - ep_toit),
        monde(u_fin, v_egout_e, H_EGOUT),
        monde(u_fin, 0.0, H_FAITAGE),
        monde(u_fin, v_egout_o, H_EGOUT)
    ]
    v_s = [bm_toit.verts.new(p) for p in pts_toit_s]
    v_n = [bm_toit.verts.new(p) for p in pts_toit_n]
    bm_toit.faces.new(v_s[::-1])
    bm_toit.faces.new(v_n)
    for i in range(6):
        j = (i + 1) % 6
        bm_toit.faces.new([v_s[i], v_s[j], v_n[j], v_n[i]])
    creer_objet("MG_Toit_Ardoise", bm_toit, M_ARDOISE)

    # Faîtage en zinc / arêtiers
    prisme_uvh("MG_Faitiere_Zinc",
               [(-0.15, H_FAITAGE - 0.02), (0.15, H_FAITAGE - 0.02), (0.15, H_FAITAGE + 0.05), (-0.15, H_FAITAGE + 0.05)],
               -DEBORD_RIVE - 0.02, LONG_CORPS + DEBORD_RIVE + 0.02, M_ZINC)

    # Rives de pignon moulurées en bois peint
    for u_rive, nom_rive in [(-DEBORD_RIVE, "Sud"), (LONG_CORPS + DEBORD_RIVE - 0.06, "Nord")]:
        prisme_uvh(f"MG_Rive_Bois_{nom_rive}",
                   [(v_egout_o, H_EGOUT - ep_toit - 0.05), (0.0, H_FAITAGE - ep_toit), (v_egout_e, H_EGOUT - ep_toit - 0.05),
                    (v_egout_e, H_EGOUT + 0.02), (0.0, H_FAITAGE + 0.02), (v_egout_o, H_EGOUT + 0.02)],
                   u_rive, u_rive + 0.06, M_BOIS)

    # Chevrons débordants apparents sous égout (tous les 0.50 m)
    bm_chev = bmesh.new()
    for u_c in [k * 0.50 for k in range(int(LONG_CORPS / 0.50) + 1)]:
        for v_bord, s_v in [(v_egout_o, -1), (v_egout_e, 1)]:
            # Petit chevron 8x10 cm
            c0 = monde(u_c - 0.04, v_bord + s_v * 0.02, H_EGOUT - ep_toit - 0.08)
            c1 = monde(u_c + 0.04, v_bord + s_v * 0.02, H_EGOUT - ep_toit - 0.08)
            c2 = monde(u_c + 0.04, v_bord - s_v * DEBORD_TOIT, H_EGOUT - 0.02)
            c3 = monde(u_c - 0.04, v_bord - s_v * DEBORD_TOIT, H_EGOUT - 0.02)
            c4 = monde(u_c - 0.04, v_bord + s_v * 0.02, H_EGOUT - 0.02)
            c5 = monde(u_c + 0.04, v_bord + s_v * 0.02, H_EGOUT - 0.02)
            vs = [bm_chev.verts.new(p) for p in (c0, c1, c2, c3, c4, c5)]
            bm_chev.faces.new([vs[0], vs[1], vs[5], vs[4]])
            bm_chev.faces.new([vs[1], vs[2], vs[3], vs[5]])
            bm_chev.faces.new([vs[2], vs[0], vs[4], vs[3]])
    creer_objet("MG_Chevrons_Debordants", bm_chev, M_BOIS)

    # 8. Petite souche au faîte du pignon sud (côté portail), vue sur la photo aux cyclamens.
    # Absente du LiDAR (arbres au-dessus) : taille et hauteur estimées sur la photo, à vérifier.
    u_chem = 0.25
    v_chem = 0.0
    larg_cu, larg_cv = 0.45, 0.60
    bm_chem = bmesh.new()
    # Fût en brique rouge
    p0 = monde(u_chem - larg_cu/2, v_chem - larg_cv/2, 133.00)
    p1 = monde(u_chem + larg_cu/2, v_chem - larg_cv/2, 133.00)
    p2 = monde(u_chem + larg_cu/2, v_chem + larg_cv/2, 133.00)
    p3 = monde(u_chem - larg_cu/2, v_chem + larg_cv/2, 133.00)
    p4 = monde(u_chem - larg_cu/2, v_chem - larg_cv/2, 134.15)
    p5 = monde(u_chem + larg_cu/2, v_chem - larg_cv/2, 134.15)
    p6 = monde(u_chem + larg_cu/2, v_chem + larg_cv/2, 134.15)
    p7 = monde(u_chem - larg_cu/2, v_chem + larg_cv/2, 134.15)
    vs = [bm_chem.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
    for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
        bm_chem.faces.new([vs[i] for i in f])
    creer_objet("MG_Cheminee_Fut", bm_chem, M_BRIQUE)

    # Chaperon mouluré en pierre de taille
    bm_chap = bmesh.new()
    deb = 0.04
    q0 = monde(u_chem - larg_cu/2 - deb, v_chem - larg_cv/2 - deb, 134.12)
    q1 = monde(u_chem + larg_cu/2 + deb, v_chem - larg_cv/2 - deb, 134.12)
    q2 = monde(u_chem + larg_cu/2 + deb, v_chem + larg_cv/2 + deb, 134.12)
    q3 = monde(u_chem - larg_cu/2 - deb, v_chem + larg_cv/2 + deb, 134.12)
    q4 = monde(u_chem - larg_cu/2 - deb, v_chem - larg_cv/2 - deb, 134.22)
    q5 = monde(u_chem + larg_cu/2 + deb, v_chem - larg_cv/2 - deb, 134.22)
    q6 = monde(u_chem + larg_cu/2 + deb, v_chem + larg_cv/2 + deb, 134.22)
    q7 = monde(u_chem - larg_cu/2 - deb, v_chem + larg_cv/2 + deb, 134.22)
    qs = [bm_chap.verts.new(p) for p in (q0, q1, q2, q3, q4, q5, q6, q7)]
    for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
        bm_chap.faces.new([qs[i] for i in f])
    creer_objet("MG_Cheminee_Couronnement", bm_chap, M_PIERRE)

    # Pas de mitrons : on n'en voit pas sur la photo.

# ======================================================================================================
# 6. MODÉLISATION DES DEUX PILIERS MONUMENTAUX
# ======================================================================================================
def construire_un_pilier(nom, cx, cy, z0):
    """Construit un pilier monumental en brique et pierre taillée avec chaperon mouluré et boule."""
    d = LARG_PILIER / 2.0  # 0.425 m
    d_socle = d + 0.08     # 0.505 m (socle débordant)
    d_chap = d + 0.12      # 0.545 m (chaperon mouluré débordant)

    # 1. Socle en pierre de taille (Z = 126.20 à 127.35 m, ancré dans le relief)
    boite_monde(f"{nom}_Socle", cx - d_socle, cx + d_socle, cy - d_socle, cy + d_socle, z0 - 0.50, z0 + 0.65, M_PIERRE)

    # 2. Fût du pilier : chaînages d'angle en pierre et panneaux en brique
    # Corps central en brique (Z = 127.35 à 129.35 m)
    z_fut_b = z0 + 0.65
    z_fut_h = z0 + 0.65 + HAUT_FUT
    boite_monde(f"{nom}_Fut_Brique", cx - d, cx + d, cy - d, cy + d, z_fut_b, z_fut_h, M_PIERRE)

    # Chaînes d'angles harpées en pierre de taille
    bm_chaines = bmesh.new()
    h_bloc = 0.35
    nb_b = int(HAUT_FUT / h_bloc)
    for k in range(nb_b):
        zb = z_fut_b + k * h_bloc
        zh = min(zb + h_bloc, z_fut_h)
        # 4 angles du pilier
        long_b = 0.35 if (k % 2 == 0) else 0.22
        court_b = 0.22 if (k % 2 == 0) else 0.35
        for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            # Boîte de coin
            x_coin = cx + sx * d
            y_coin = cy + sy * d
            x0_b = x_coin if sx > 0 else x_coin - 0.02
            x1_b = x_coin - sx * long_b if sx > 0 else x_coin + long_b
            y0_b = y_coin if sy > 0 else y_coin - 0.02
            y1_b = y_coin - sy * court_b if sy > 0 else y_coin + court_b
            p0 = (min(x0_b, x1_b), min(y0_b, y1_b), zb)
            p1 = (max(x0_b, x1_b), min(y0_b, y1_b), zb)
            p2 = (max(x0_b, x1_b), max(y0_b, y1_b), zb)
            p3 = (min(x0_b, x1_b), max(y0_b, y1_b), zb)
            p4 = (min(x0_b, x1_b), min(y0_b, y1_b), zh)
            p5 = (max(x0_b, x1_b), min(y0_b, y1_b), zh)
            p6 = (max(x0_b, x1_b), max(y0_b, y1_b), zh)
            p7 = (min(x0_b, x1_b), max(y0_b, y1_b), zh)
            vs = [bm_chaines.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm_chaines.faces.new([vs[i] for i in f])
    # 12 nov. 2026 : piliers en pierre unie sur la photo, sans harpes de couleur différente
    creer_objet(f"{nom}_Chainages", bm_chaines, M_PIERRE)

    # 3. Astragale / bague intermédiaire moulurée sous le chaperon
    boite_monde(f"{nom}_Astragale", cx - d - 0.04, cx + d + 0.04, cy - d - 0.04, cy + d + 0.04, z_fut_h - 0.12, z_fut_h, M_PIERRE)

    # 4. Chaperon monumental mouluré en pierre de taille (Z = 129.35 à 129.70 m)
    # Étage 1 : larmier et cimaise
    boite_monde(f"{nom}_Chaperon_Larmier", cx - d_chap, cx + d_chap, cy - d_chap, cy + d_chap, z_fut_h, z_fut_h + 0.18, M_PIERRE)
    # Étage 2 : doucine et pointe pyramidale tronquée
    d_chap2 = d + 0.05
    z_chap_top = z_fut_h + HAUT_CHAP
    bm_chap2 = bmesh.new()
    b0 = (cx - d_chap, cy - d_chap, z_fut_h + 0.18)
    b1 = (cx + d_chap, cy - d_chap, z_fut_h + 0.18)
    b2 = (cx + d_chap, cy + d_chap, z_fut_h + 0.18)
    b3 = (cx - d_chap, cy + d_chap, z_fut_h + 0.18)
    t0 = (cx - d_chap2, cy - d_chap2, z_chap_top)
    t1 = (cx + d_chap2, cy - d_chap2, z_chap_top)
    t2 = (cx + d_chap2, cy + d_chap2, z_chap_top)
    t3 = (cx - d_chap2, cy + d_chap2, z_chap_top)
    vs_c = [bm_chap2.verts.new(p) for p in (b0, b1, b2, b3, t0, t1, t2, t3)]
    for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
        bm_chap2.faces.new([vs_c[i] for i in f])
    creer_objet(f"{nom}_Chaperon_Doucine", bm_chap2, M_PIERRE)

    # 5. Dé d'amortissement et Boule de couronnement en pierre
    # Dé carré
    d_de = 0.22
    z_de0 = z_chap_top
    z_de1 = z_de0 + 0.12
    boite_monde(f"{nom}_De_Boule", cx - d_de, cx + d_de, cy - d_de, cy + d_de, z_de0, z_de1, M_PIERRE)

    # Sphère sculptée (boule d'amortissement)
    bm_boule = bmesh.new()
    z_centre_boule = z_de1 + R_BOULE
    # Création géométrique d'une sphère UV
    nb_anneaux, nb_secteurs = 8, 12
    verts_sphere = []
    for r_i in range(nb_anneaux + 1):
        phi = -math.pi / 2 + math.pi * r_i / nb_anneaux
        cos_p, sin_p = math.cos(phi), math.sin(phi)
        for s_j in range(nb_secteurs):
            lam = 2 * math.pi * s_j / nb_secteurs
            px = cx + R_BOULE * cos_p * math.cos(lam)
            py = cy + R_BOULE * cos_p * math.sin(lam)
            pz = z_centre_boule + R_BOULE * sin_p
            verts_sphere.append(bm_boule.verts.new((px, py, pz)))
    for r_i in range(nb_anneaux):
        for s_j in range(nb_secteurs):
            s_next = (s_j + 1) % nb_secteurs
            v0 = verts_sphere[r_i * nb_secteurs + s_j]
            v1 = verts_sphere[r_i * nb_secteurs + s_next]
            v2 = verts_sphere[(r_i + 1) * nb_secteurs + s_next]
            v3 = verts_sphere[(r_i + 1) * nb_secteurs + s_j]
            if r_i == 0:
                bm_boule.faces.new([v0, v1, v2])
            elif r_i == nb_anneaux - 1:
                bm_boule.faces.new([v0, v2, v3])
            else:
                bm_boule.faces.new([v0, v1, v2, v3])
    creer_objet(f"{nom}_Boule_Couronnement", bm_boule, M_PIERRE)

def construire_piliers_monumentaux():
    construire_un_pilier("MG_Pilier_Nord", PILIER_N[0], PILIER_N[1], PILIER_N[2])
    construire_un_pilier("MG_Pilier_Sud",  PILIER_S[0], PILIER_S[1], PILIER_S[2])

# ======================================================================================================
# 7. MODÉLISATION DE LA GRANDE GRILLE D'ENTRÉE EN FER FORGÉ
# ======================================================================================================
def construire_grille_fer_forge():
    """Construit la grande grille d'entrée du XIXe siècle à barreaux et pointes de lance."""
    # Axe reliant les deux piliers
    p_n = Vector((PILIER_N[0], PILIER_N[1], PILIER_N[2]))
    p_s = Vector((PILIER_S[0], PILIER_S[1], PILIER_S[2]))
    dir_portail = p_n - p_s
    dist_totale = dir_portail.length
    u_dir = dir_portail.normalized()
    v_norm = Vector((-u_dir.y, u_dir.x, 0.0))  # vecteur normal traversant le portail

    # Retrait des demi-largeurs de piliers pour obtenir l'ouverture libre
    retrait = LARG_PILIER / 2.0 + 0.04
    p_gond_s = p_s + u_dir * retrait
    p_gond_n = p_n - u_dir * retrait
    larg_passage = (p_gond_n - p_gond_s).length
    demi_larg = larg_passage / 2.0

    bm_fer = bmesh.new()

    # Vantaux Sud et Nord
    # Chaque vantail s'étend sur demi_larg - 0.03 (jeu central)
    for vantail_idx, (p_start, sens) in enumerate([(p_gond_s, 1.0), (p_gond_n, -1.0)]):
        nom_v = "Sud" if vantail_idx == 0 else "Nord"
        l_vantail = demi_larg - 0.03

        # 1. Cadre du vantail (montant pivot, montant battement, traverse basse, traverse médiane, traverse haute)
        # Hauteurs : base à +0.15 m, médiane à +1.05 m, haute cambrée de +2.45 m (au pivot) à +2.75 m (au battement)
        z_bas = Z0_SOL + 0.18
        z_med = Z0_SOL + 1.05

        def coord_v(t, h_rel):
            """Point sur le vantail : t de 0 (pivot) à l_vantail (battant), h_rel hauteur relative au sol."""
            pt = p_start + u_dir * (sens * t)
            return (pt.x, pt.y, Z0_SOL + h_rel)

        # A) Montant de pivot (section carrée 45x45 mm)
        ep = 0.045
        for t_pos in [0.03, l_vantail - 0.03]:
            pt_b = p_start + u_dir * (sens * t_pos)
            h_top = 2.45 if t_pos == 0.03 else 2.75
            b0 = (pt_b.x - ep/2, pt_b.y - ep/2, z_bas)
            b1 = (pt_b.x + ep/2, pt_b.y - ep/2, z_bas)
            b2 = (pt_b.x + ep/2, pt_b.y + ep/2, z_bas)
            b3 = (pt_b.x - ep/2, pt_b.y + ep/2, z_bas)
            t0 = (pt_b.x - ep/2, pt_b.y - ep/2, Z0_SOL + h_top)
            t1 = (pt_b.x + ep/2, pt_b.y - ep/2, Z0_SOL + h_top)
            t2 = (pt_b.x + ep/2, pt_b.y + ep/2, Z0_SOL + h_top)
            t3 = (pt_b.x - ep/2, pt_b.y + ep/2, Z0_SOL + h_top)
            vs = [bm_fer.verts.new(p) for p in (b0, b1, b2, b3, t0, t1, t2, t3)]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm_fer.faces.new([vs[i] for i in f])

        # B) Traverses horizontales (section plate 45x16 mm)
        for h_tr, ep_h in [(0.18, 0.04), (1.05, 0.04)]:
            p_t0 = p_start + u_dir * (sens * 0.03)
            p_t1 = p_start + u_dir * (sens * (l_vantail - 0.03))
            z_t = Z0_SOL + h_tr
            b0 = (p_t0.x - v_norm.x * 0.015, p_t0.y - v_norm.y * 0.015, z_t)
            b1 = (p_t1.x - v_norm.x * 0.015, p_t1.y - v_norm.y * 0.015, z_t)
            b2 = (p_t1.x + v_norm.x * 0.015, p_t1.y + v_norm.y * 0.015, z_t)
            b3 = (p_t0.x + v_norm.x * 0.015, p_t0.y + v_norm.y * 0.015, z_t)
            t0 = (b0[0], b0[1], z_t + ep_h)
            t1 = (b1[0], b1[1], z_t + ep_h)
            t2 = (b2[0], b2[1], z_t + ep_h)
            t3 = (b3[0], b3[1], z_t + ep_h)
            vs = [bm_fer.verts.new(p) for p in (b0, b1, b2, b3, t0, t1, t2, t3)]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm_fer.faces.new([vs[i] for i in f])

        # C) Traverse haute cambrée (courbe douce montant de 2.45 m à 2.75 m)
        nb_seg_tr = 8
        pts_tr_b = []
        pts_tr_h = []
        for i_s in range(nb_seg_tr + 1):
            t_s = 0.03 + (l_vantail - 0.06) * (i_s / nb_seg_tr)
            frac = i_s / nb_seg_tr
            # Forme galbée classique du XIXe siècle
            h_arc = 2.45 + 0.30 * math.sin(frac * math.pi / 2.0)
            pt_arc = p_start + u_dir * (sens * t_s)
            pts_tr_b.append((pt_arc.x, pt_arc.y, Z0_SOL + h_arc))
            pts_tr_h.append((pt_arc.x, pt_arc.y, Z0_SOL + h_arc + 0.04))

        # Extrusion fine de la traverse haute
        for i_s in range(nb_seg_tr):
            p0 = (pts_tr_b[i_s][0] - v_norm.x * 0.015, pts_tr_b[i_s][1] - v_norm.y * 0.015, pts_tr_b[i_s][2])
            p1 = (pts_tr_b[i_s+1][0] - v_norm.x * 0.015, pts_tr_b[i_s+1][1] - v_norm.y * 0.015, pts_tr_b[i_s+1][2])
            p2 = (pts_tr_b[i_s+1][0] + v_norm.x * 0.015, pts_tr_b[i_s+1][1] + v_norm.y * 0.015, pts_tr_b[i_s+1][2])
            p3 = (pts_tr_b[i_s][0] + v_norm.x * 0.015, pts_tr_b[i_s][1] + v_norm.y * 0.015, pts_tr_b[i_s][2])
            p4 = (p0[0], p0[1], pts_tr_h[i_s][2])
            p5 = (p1[0], p1[1], pts_tr_h[i_s+1][2])
            p6 = (p2[0], p2[1], pts_tr_h[i_s+1][2])
            p7 = (p3[0], p3[1], pts_tr_h[i_s][2])
            vs = [bm_fer.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm_fer.faces.new([vs[i] for i in f])

        # 2. Barreaux verticaux avec pointes de lance (espacement régulier ~ 13 cm)
        espacement = 0.13
        nb_barreaux = int((l_vantail - 0.10) / espacement)
        step_b = (l_vantail - 0.10) / nb_barreaux

        for i_b in range(nb_barreaux + 1):
            t_b = 0.05 + i_b * step_b
            frac_b = i_b / nb_barreaux
            pt_barr = p_start + u_dir * (sens * t_b)
            h_tr_b = 2.45 + 0.30 * math.sin(frac_b * math.pi / 2.0)
            r_barr = 0.011  # barreau carré 22 mm (demi-largeur 11 mm)

            # Fût du barreau principal montant jusqu'au-dessus de la traverse haute
            z_top_barr = Z0_SOL + h_tr_b + 0.12
            b0 = (pt_barr.x - r_barr, pt_barr.y - r_barr, z_bas)
            b1 = (pt_barr.x + r_barr, pt_barr.y - r_barr, z_bas)
            b2 = (pt_barr.x + r_barr, pt_barr.y + r_barr, z_bas)
            b3 = (pt_barr.x - r_barr, pt_barr.y + r_barr, z_bas)
            t0 = (pt_barr.x - r_barr, pt_barr.y - r_barr, z_top_barr)
            t1 = (pt_barr.x + r_barr, pt_barr.y - r_barr, z_top_barr)
            t2 = (pt_barr.x + r_barr, pt_barr.y + r_barr, z_top_barr)
            t3 = (pt_barr.x - r_barr, pt_barr.y + r_barr, z_top_barr)
            vs = [bm_fer.verts.new(p) for p in (b0, b1, b2, b3, t0, t1, t2, t3)]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm_fer.faces.new([vs[i] for i in f])

            # Pointe de lance forgée au sommet
            # Base renflée puis pointe pyramidale 4 faces à collerette
            h_pointe_top = z_top_barr + 0.16
            r_lance = 0.022
            lp0 = (pt_barr.x - r_lance, pt_barr.y, z_top_barr + 0.06)
            lp1 = (pt_barr.x, pt_barr.y - r_lance * 0.4, z_top_barr + 0.06)
            lp2 = (pt_barr.x + r_lance, pt_barr.y, z_top_barr + 0.06)
            lp3 = (pt_barr.x, pt_barr.y + r_lance * 0.4, z_top_barr + 0.06)
            pt_sommet = bm_fer.verts.new((pt_barr.x, pt_barr.y, h_pointe_top))
            vs_lp = [bm_fer.verts.new(p) for p in (lp0, lp1, lp2, lp3)]
            bm_fer.faces.new(vs_lp[::-1])
            for k in range(4):
                bm_fer.faces.new([vs_lp[k], vs_lp[(k + 1) % 4], pt_sommet])

            # 3. Barreaux intermédiaires doublés en partie basse (entre z_bas et z_med)
            if i_b < nb_barreaux:
                t_mid = t_b + step_b / 2.0
                pt_mid = p_start + u_dir * (sens * t_mid)
                z_mid_top = z_med + 0.08
                m0 = (pt_mid.x - r_barr, pt_mid.y - r_barr, z_bas)
                m1 = (pt_mid.x + r_barr, pt_mid.y - r_barr, z_bas)
                m2 = (pt_mid.x + r_barr, pt_mid.y + r_barr, z_bas)
                m3 = (pt_mid.x - r_barr, pt_mid.y + r_barr, z_bas)
                u0 = (pt_mid.x - r_barr, pt_mid.y - r_barr, z_mid_top)
                u1 = (pt_mid.x + r_barr, pt_mid.y - r_barr, z_mid_top)
                u2 = (pt_mid.x + r_barr, pt_mid.y + r_barr, z_mid_top)
                u3 = (pt_mid.x - r_barr, pt_mid.y + r_barr, z_mid_top)
                vs_m = [bm_fer.verts.new(p) for p in (m0, m1, m2, m3, u0, u1, u2, u3)]
                for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                    bm_fer.faces.new([vs_m[i] for i in f])
                # Petite pointe de lance sur le barreau intermédiaire
                pt_m_sommet = bm_fer.verts.new((pt_mid.x, pt_mid.y, z_mid_top + 0.12))
                mp0 = (pt_mid.x - 0.018, pt_mid.y, z_mid_top + 0.04)
                mp1 = (pt_mid.x, pt_mid.y - 0.008, z_mid_top + 0.04)
                mp2 = (pt_mid.x + 0.018, pt_mid.y, z_mid_top + 0.04)
                mp3 = (pt_mid.x, pt_mid.y + 0.008, z_mid_top + 0.04)
                vs_mp = [bm_fer.verts.new(p) for p in (mp0, mp1, mp2, mp3)]
                bm_fer.faces.new(vs_mp[::-1])
                for k in range(4):
                    bm_fer.faces.new([vs_mp[k], vs_mp[(k + 1) % 4], pt_m_sommet])

    creer_objet("MG_Grille_FerForge", bm_fer, M_FER)

# ======================================================================================================
# 8. MODÉLISATION DU MURET D'ENCEINTE EN GRÈS ROUSSARD
# ======================================================================================================
def construire_muret_nord():
    """Construit le court muret de retour reliant le pilier Nord au coin Sud-Ouest du pavillon."""
    EP_MUR = 0.50

    # Segment 1 : Raccordement entre le Pilier Nord et le Pavillon de garde
    # Du pilier Nord (-263.00, 43.60) au coin Sud-Ouest du pavillon (-260.62, 47.65)
    p_dep_n = Vector((PILIER_N[0], PILIER_N[1]))
    p_arr_n = Vector((-260.62, 47.65))
    v_seg1 = (p_arr_n - p_dep_n).normalized()
    n_seg1 = Vector((-v_seg1.y, v_seg1.x))

    poly_seg1 = [
        p_dep_n + n_seg1 * (EP_MUR / 2.0),
        p_arr_n + n_seg1 * (EP_MUR / 2.0),
        p_arr_n - n_seg1 * (EP_MUR / 2.0),
        p_dep_n - n_seg1 * (EP_MUR / 2.0)
    ]
    poly_seg1_coords = [(p.x, p.y) for p in poly_seg1]
    # Corps du mur en grès roussard (calé sur la hauteur 2,0 m du mur d'enceinte et de la photo)
    poly_extrude_vertical("MG_Muret_Nord_Roussard", poly_seg1_coords, Z0_SOL - 0.50, 128.50, M_ROUSSARD)
    poly_extrude_vertical("MG_Muret_Nord_Chaperon", poly_seg1_coords, 128.50, 128.60, M_PIERRE)

def construire_muret_sud():
    """Muret sud d'enceinte — uniquement pour les élévations/vues de contrôle Blender (doublonne le mur du décor 3D)."""
    EP_MUR = 0.50
    # Segment 2 : Grand muret d'enceinte Sud longeant l'allée d'arrivée
    # Relevé LiDAR et cadastre : part du Pilier Sud (-264.30, 38.00) et descend vers le Sud
    pts_axe_sud = [
        Vector((PILIER_S[0], PILIER_S[1])),
        Vector((-265.40, 35.80)),
        Vector((-267.01, 30.36)),
        Vector((-269.50, 18.00)),
        Vector((-271.64, 4.00))
    ]

    bm_mur_s = bmesh.new()
    bm_chap_s = bmesh.new()
    for i in range(len(pts_axe_sud) - 1):
        pa = pts_axe_sud[i]
        pb = pts_axe_sud[i+1]
        v_ab = (pb - pa).normalized()
        n_ab = Vector((-v_ab.y, v_ab.x)) * (EP_MUR / 2.0)

        p0 = (pa.x - n_ab.x, pa.y - n_ab.y, Z0_SOL - 0.30)
        p1 = (pb.x - n_ab.x, pb.y - n_ab.y, Z0_SOL - 0.30)
        p2 = (pb.x + n_ab.x, pb.y + n_ab.y, Z0_SOL - 0.30)
        p3 = (pa.x + n_ab.x, pa.y + n_ab.y, Z0_SOL - 0.30)
        p4 = (pa.x - n_ab.x, pa.y - n_ab.y, 128.85)
        p5 = (pb.x - n_ab.x, pb.y - n_ab.y, 128.85)
        p6 = (pb.x + n_ab.x, pb.y + n_ab.y, 128.85)
        p7 = (pa.x + n_ab.x, pa.y + n_ab.y, 128.85)
        vs = [bm_mur_s.verts.new(p) for p in (p0, p1, p2, p3, p4, p5, p6, p7)]
        for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            bm_mur_s.faces.new([vs[k] for k in f])

        # Chaperon arrondi de faîte
        c0 = (p4[0], p4[1], 128.85)
        c1 = (p5[0], p5[1], 128.85)
        c2 = (p6[0], p6[1], 128.85)
        c3 = (p7[0], p7[1], 128.85)
        c4 = (pa.x, pa.y, 128.98)
        c5 = (pb.x, pb.y, 128.98)
        v_c = [bm_chap_s.verts.new(p) for p in (c0, c1, c2, c3, c4, c5)]
        bm_chap_s.faces.new([v_c[0], v_c[1], v_c[4]])
        bm_chap_s.faces.new([v_c[1], v_c[5], v_c[4]])
        bm_chap_s.faces.new([v_c[1], v_c[2], v_c[5]])
        bm_chap_s.faces.new([v_c[2], v_c[3], v_c[5]])
        bm_chap_s.faces.new([v_c[3], v_c[0], v_c[4]])

    creer_objet("MG_Muret_Sud_Roussard", bm_mur_s, M_ROUSSARD)
    creer_objet("MG_Muret_Sud_Chaperon", bm_chap_s, M_PIERRE)

# ======================================================================================================
# 9. SOLS ET ABORDS IMMÉDIATS (ALLÉE ET PARTERRE CYCLAMENS)
# ======================================================================================================
def construire_sols_abords():
    """Modélise le passage carrossable de l'allée en gravier et le tapis de sol du sous-bois."""
    # Passage carrossable entre piliers (allée)
    poly_allee = [
        (-272.0, 44.5), (-252.0, 40.5),
        (-251.5, 36.5), (-271.5, 39.5)
    ]
    poly_extrude_vertical("MG_Allee_Gravier", poly_allee, 126.40, 126.68, M_GRAVIER)

    # Pelouse sous-bois du parterre à cyclamens devant le pavillon
    poly_parterre = [
        (-262.5, 43.8), (-251.5, 41.5),
        (-248.0, 52.0), (-258.5, 54.0)
    ]
    poly_extrude_vertical("MG_Parterre_Pelouse", poly_parterre, 126.35, 126.55, M_SOL_HERBE)

# ======================================================================================================
# 10. EXÉCUTION DE LA MODÉLISATION
# ======================================================================================================
print("=== DÉBUT CONSTRUCTION MAISON DE LA GRILLE ===")
construire_pavillon_garde()
construire_piliers_monumentaux()
# Pas de vantaux : la photo montre le portail ouvert, sans grille visible entre les piliers (à vérifier avec Hugues)
if '--grille' in argv:
    construire_grille_fer_forge()
construire_muret_nord()
print("=== FIN CONSTRUCTION GÉOMÉTRIE (EXPORT GLB) ===")

# ======================================================================================================
# 11. EXPORT ET RENDUS
# ======================================================================================================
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

# Sols d'abords et muret sud : ajoutés APRÈS l'export GLB, uniquement pour les vues de contrôle / élévations
# (dans la maquette 3D et le jeu kart, le terrain LiDAR, les sols et le mur d'enceinte sud existent déjà en dur).
construire_muret_sud()
construire_sols_abords()

U_MIL = LONG_CORPS / 2.0  # 6.70 m
Z_C = 129.50             # altitude centrale pour les élévations

if ELEVATIONS:
    # Moteur EEVEE avec Freestyle pour dessin au trait sur fond blanc
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(134)
    ls = fs.linesets.new("TraitsGrille")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_edge_mark = False
    ls.linestyle.color = (0.18, 0.17, 0.16)
    ls.linestyle.thickness = 1.3

    world = bpy.data.worlds.new("FondPapierGrille")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    sun_d = bpy.data.lights.new("SoleilGrilleElev", type='SUN')
    sun_d.energy = 2.2
    sun_d.use_shadow = False
    sun_o = bpy.data.objects.new("SoleilGrilleElev", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(50), math.radians(15), math.radians(20))

    PX_PAR_M = 50
    HAUT_M = 16.0
    LARG_LONG_M = 32.0
    LARG_PIGN_M = 24.0

    meta = {}

    def rendre_ortho_monde(nom_fich, cam_pos, cible_pos, larg_m, haut_m):
        cam_d = bpy.data.cameras.new(nom_fich)
        cam_d.type = 'ORTHO'
        cam_d.ortho_scale = larg_m
        cam_d.clip_end = 200.0
        cam_o = bpy.data.objects.new(nom_fich, cam_d)
        scene.collection.objects.link(cam_o)
        p = Vector(cam_pos)
        c = Vector(cible_pos)
        cam_o.location = p
        direction = c - p
        cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam_o
        scene.render.resolution_x = int(round(larg_m * PX_PAR_M))
        scene.render.resolution_y = int(round(haut_m * PX_PAR_M))
        scene.render.filepath = os.path.join(SORTIE, f"{nom_fich}.png")
        bpy.ops.render.render(write_still=True)
        meta[nom_fich] = {
            "elevation": 0,
            "largeur": int(larg_m * PX_PAR_M),
            "hauteur": int(haut_m * PX_PAR_M),
            "ppm": PX_PAR_M,
            "alt0": Z_C
        }
        print(f"Élévation orthographique rendue : {nom_fich}")

    # 5 élévations architecturales orthographiques calées sur les axes du bâtiment :
    # 1. Élévation Sud (pignon du pavillon, portail et piliers vus de face)
    rendre_ortho_monde("grille-elevation-sud",
                       monde(-30.0, -3.5, Z_C),
                       monde(0.0, -3.5, Z_C), 26.0, HAUT_M)

    # 2. Élévation Ouest (façade sur l'allée d'arrivée avec les deux piliers et le muret)
    rendre_ortho_monde("grille-elevation-ouest",
                       monde(U_MIL, -30.0, Z_C),
                       monde(U_MIL, 0.0, Z_C), LARG_LONG_M, HAUT_M)

    # 3. Élévation Est (façade sur le parc arboré)
    rendre_ortho_monde("grille-elevation-est",
                       monde(U_MIL, 30.0, Z_C),
                       monde(U_MIL, 0.0, Z_C), LARG_LONG_M, HAUT_M)

    # 4. Élévation Nord (façade arrière)
    rendre_ortho_monde("grille-elevation-nord",
                       monde(LONG_CORPS + 30.0, 0.0, Z_C),
                       monde(LONG_CORPS, 0.0, Z_C), LARG_PIGN_M, HAUT_M)

    # 5. Élévation détaillée du Portail d'entrée monumental
    p_c_port = (Vector(PILIER_N) + Vector(PILIER_S)) / 2.0
    u_port = (Vector(PILIER_N) - Vector(PILIER_S)).normalized()
    n_port = Vector((-u_port.y, u_port.x, 0.0))  # vers l'extérieur (route ouest)
    rendre_ortho_monde("grille-elevation-portail",
                       (p_c_port.x - n_port.x * 25.0, p_c_port.y - n_port.y * 25.0, 128.50),
                       (p_c_port.x, p_c_port.y, 128.50), 14.0, 10.0)

    json_path = os.path.join(SORTIE, "grille-elevations.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"Métadonnées élévations écrites : {json_path}")

else:
    # Vues de contrôle Workbench ombrées avec perspective réaliste
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800

    vues_ctrl = [
        # Vue axonométrique / perspective correspondant à la photo de Hugues dans le sous-bois aux cyclamens
        ("grille-axo-cyclamens", (-250.0, 32.0, 128.50), (-261.0, 44.0, 129.20), 32),
        # Vue de face du portail et de la grille depuis l'allée extérieure
        ("grille-portail-arrivee", (-275.0, 39.0, 127.80), (-263.5, 41.0, 128.50), 35),
        # Vue de trois-quarts du pavillon de garde (pignon sud et façade est)
        ("grille-pavillon-parc", (-248.0, 38.0, 128.80), (-256.0, 48.0, 130.00), 35),
        # Vue aérienne plongeante d'ensemble
        ("grille-vue-ciel", (-275.0, 30.0, 148.00), (-258.0, 47.0, 128.00), 45)
    ]

    for nom_v, cam_pos, cible_pos, focale in vues_ctrl:
        cam_d = bpy.data.cameras.new(nom_v)
        cam_d.lens = focale
        cam_o = bpy.data.objects.new(nom_v, cam_d)
        scene.collection.objects.link(cam_o)
        p = Vector(cam_pos)
        c = Vector(cible_pos)
        cam_o.location = p
        direction = c - p
        cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam_o
        scene.render.filepath = os.path.join(SORTIE, f"{nom_v}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Vue de contrôle rendue : {nom_v}.png")
