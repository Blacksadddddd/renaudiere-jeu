# -*- coding: utf-8 -*-
"""
Construction procédurale des Écuries et de la Maison du jardinier de la Renaudière dans Blender.

Version détaillée du 11 nov. 2026 : baies creusées, arcs appareillés, jambages harpés, lucarnes passantes,
corniche à modillons du pavillon, croupes, raccords de toiture, treillage du potager et auvent.

D'où viennent les mesures
-------------------------
1. LiDAR HD IGN brut (`prive/lidar/LHD_FXX_0476_6778_PTS_LAMB93_IGN69.copc.laz`), tous les points,
   relus le 11 nov. 2026 dans le repère (u, v, h) du bâtiment :
   - corps : toit de u = 0,43 à 28,15 m et de v = -0,60 à 7,50 m dans l'ANCIEN repère. Le bâtiment est donc
     0,40 m plus à l'ouest et 0,43 m plus au nord que le contour BD TOPO : l'origine est déplacée d'autant
     (`RECALAGE_U`, `RECALAGE_V`), et le corps mesure 27,70 × 7,70 m (au lieu de 28,50 × 7,50 m) ;
   - ailes : faîtage à h = 9,72 m, versants à 50° des deux côtés ; l'égout est donc plus bas à l'est
     (rive à 4,6 m) qu'à l'ouest (5,1 m) ;
   - pavillon : égout à 6,6-6,9 m (et non 5,65 m), faîtage est-ouest de 3,3 m de long à 12,12 m, versants à
     59-60° en partie haute avec un coyau en bas ; largeur hors murs 6,70 m (et non 7,80 m) ;
   - tourelle : centre déplacé de 0,35 m, rive du cône à 7,8-8,0 m (rayon 1,62 m), cône concave, pointe du
     clocheton à 12,69 m ;
   - Maison du jardinier : égout à 5,2-5,3 m (et non 4,50 m), faîtage à 7,94 m, versants à 43°,
     CROUPE à l'est (38°) et croupe à l'ouest contre le toit des Écuries (45°), large souche à l'est (8,23 m) ;
   - auvent : toit à un pan contre le mur est de la Maison du jardinier, de 2,7 m à 1,6 m, derrière le mur
     du potager (dessus du mur à 2,4-2,7 m).
2. Photos redressées (photo aérienne de face `IMG_20150818_201424_461`, la même vue que
   `sources/photos/communs/2026-hugues-ecuries-depuis-toit-basse-cour.jpg`, calée sur les angles, le sol et
   les gouttières mesurés au LiDAR) : bandeau de 3,80 à 4,03 m ; fenêtres de 0,74 à 0,80 m de large, appui à
   1,38 m, clef à 3,04 m ; porte de l'aile nord 1,43 m ; porte de l'aile sud 1,37 m avec imposte ; porche de
   2,74 m de large, naissance de l'arc à 2,68 m et clef à 3,16 m ; lucarnes des ailes (baie de 0,89 m, appui
   4,48 m, faîte du gâble 7,9 m) ; lucarne du pavillon (baie à meneau de 1,05 × 2,03 m, faîte 8,7 m).
3. Autres photos : `2016-ecuries-facade-brique.jpg` (aile sud, pignon sud), `20241223_125312` (pignon nord,
   façade nord de la Maison du jardinier, auvent), `communs-pignon-roses.jpg` (pignon sud, treillage, lucarnes
   de la Maison du jardinier), `2026-hugues-ecuries-facade-est-potager.jpg`,
   `2026-hugues-maison-jardinier-facade-sud-1.jpg` et `-2.jpg`.

Ce qui reste estimé à l'œil (à vérifier sur place ou sur une photo de face) : la position des baies de la
Maison du jardinier, la fenêtre est du pavillon, les deux baies basses du pignon sud (à moitié cachées par la
haie), la charpente de l'auvent, le décor sculpté des tympans de lucarne.

Usage :
  blender --background --python maquette-3d/blender/ecuries.py -- <dossier> --volumes --cuire maquette-3d/blender/ecuries.glb
  blender --background --python maquette-3d/blender/ecuries.py -- maquette-3d/elevations --elevations
"""

import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SORTIE = os.path.abspath(argv[0]) if argv else os.path.abspath("rendus-ecuries")
CUIRE = argv[argv.index("--cuire") + 1] if "--cuire" in argv else None
if CUIRE:
    CUIRE = os.path.abspath(CUIRE)
VOLUMES = "--volumes" in argv
ELEVATIONS = "--elevations" in argv
os.makedirs(SORTIE, exist_ok=True)

# --- Repère local (u, v, h) des Écuries ---------------------------------------------------------------
# Origine : angle sud-ouest extérieur du corps (u = 0, v = 0, h = 0)
#   u : du pignon sud (0,00 m) vers le pignon nord (27,70 m)
#   v : de la façade ouest côté cour (0,00 m ; pavillon en saillie à -2,28 m)
#       vers la façade est côté potager (7,70 m ; Maison du jardinier jusqu'à 18,15 m)
#   h : hauteur au-dessus du sol de la cour ouest (ALT0 = 122,40 m NGF ; potager à h = -1,20 m)
ALT0 = 122.40
UX, UZ = -0.03724783, -0.99930606  # vecteur unitaire Sud -> Nord
VX, VZ = 0.99930606, -0.03724783   # vecteur unitaire Ouest -> Est
RECALAGE_U, RECALAGE_V = 0.43, -0.40   # contour BD TOPO -> LiDAR (voir l'en-tête)
OX = 29.02 + RECALAGE_U * UX + RECALAGE_V * VX
OZ = -33.28 + RECALAGE_U * UZ + RECALAGE_V * VZ


def uv_vers_monde(u, v, h=0.0):
    """Convertit (u, v, h) local des Écuries en coordonnées Blender (X = x, Y = -z, Z = alt)."""
    x = OX + u * UX + v * VX
    z = OZ + u * UZ + v * VZ
    return (x, -z, ALT0 + h)


# --- Nettoyage de la scène ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# --- Matériaux sobres d'étude volumétrique ------------------------------------------------------------
def mat_uni(nom, rgb, rugosite=0.80, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rugosite
    bsdf.inputs["Metallic"].default_value = metal
    return m


M_BRIQUE_EC   = mat_uni("EC_BriqueEnduit",  (0.42, 0.25, 0.20), 0.90)  # parement rouge sableux sec des façades sur cour
M_ROUSSARD    = mat_uni("EC_Roussard",      (0.38, 0.24, 0.19), 0.92)  # moellons de grès roussard (pignons, côté potager)
M_ENDUIT_JARD = mat_uni("EC_EnduitJard",    (0.68, 0.54, 0.35), 0.85)  # enduit ocre-sable de la Maison du jardinier
M_PIERRE      = mat_uni("EC_PierreTaille",  (0.87, 0.84, 0.77), 0.76)  # pierre de taille claire : chaînes, bandeaux, baies, lucarnes
M_SOUBASS     = mat_uni("EC_Soubassement",  (0.46, 0.40, 0.34), 0.90)  # soubassement et murs en moellons
M_ARDOISE     = mat_uni("EC_Ardoise",       (0.18, 0.22, 0.27), 0.58)  # ardoise d'Angers bleu-gris
M_BRIQUE      = mat_uni("EC_BriqueSouche",  (0.64, 0.28, 0.20), 0.82)  # brique des souches de cheminée
M_MENUIS_RGE  = mat_uni("EC_MenuisRouge",   (0.52, 0.17, 0.14), 0.68)  # portes, volets et croisées rouge foncé
M_BOIS_GRIS   = mat_uni("EC_BoisGris",      (0.30, 0.23, 0.17), 0.88)  # treillage, porte du potager, auvent (bois vieilli)
M_POT_MUR     = mat_uni("EC_PotMur",        (0.42, 0.37, 0.31), 0.92)  # mur du potager en moellons (texturé murEnceinte)
M_VITRE       = mat_uni("EC_Vitre",         (0.16, 0.21, 0.26), 0.15)  # vitrage sombre
M_ZINC        = mat_uni("EC_Zinc",          (0.48, 0.51, 0.54), 0.42, 0.65)  # gouttières, épis, clocheton
M_OMBRE       = mat_uni("EC_Ombre",         (0.10, 0.09, 0.08), 0.95)  # fond sombre de la remise du porche
M_CUVE_VERTE  = mat_uni("EC_CuveVerte",     (0.22, 0.42, 0.28), 0.55)  # récupérateur d'eau dans l'angle du potager


# --- Utilitaires géométriques dans le repère (u, v, h) ------------------------------------------------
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
    scene.collection.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    return ob


def maillage_uvh(nom, points_uvh, faces, mat):
    """Maillage quelconque donné par ses sommets (u, v, h) et ses faces (listes d'indices)."""
    bm = bmesh.new()
    vs = [bm.verts.new(uv_vers_monde(*p)) for p in points_uvh]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    return creer_objet_bm(nom, bm, mat)


def boite_uv(nom, u0, v0, h0, du, dv, dh, mat):
    """Parallélépipède de (u0, v0, h0) à (u0+du, v0+dv, h0+dh)."""
    u1, v1, h1 = u0 + du, v0 + dv, h0 + dh
    pts = [(u0, v0, h0), (u1, v0, h0), (u1, v1, h0), (u0, v1, h0),
           (u0, v0, h1), (u1, v0, h1), (u1, v1, h1), (u0, v1, h1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    return maillage_uvh(nom, pts, faces, mat)


def prisme_u(nom, profil_vh, u0, u1, mat):
    """Extrude un profil (v, h) le long de l'axe u de u0 à u1."""
    n = len(profil_vh)
    pts = [(u0, v, h) for v, h in profil_vh] + [(u1, v, h) for v, h in profil_vh]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return maillage_uvh(nom, pts, faces, mat)


def prisme_v(nom, profil_uh, v0, v1, mat):
    """Extrude un profil (u, h) le long de l'axe v de v0 à v1."""
    n = len(profil_uh)
    pts = [(u, v0, h) for u, h in profil_uh] + [(u, v1, h) for u, h in profil_uh]
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return maillage_uvh(nom, pts, faces, mat)


def cylindre_uv(nom, u_c, v_c, h0, h1, r0, r1, n_seg, mat):
    """Cylindre ou tronc de cône vertical centré en (u_c, v_c) de h0 (rayon r0) à h1 (rayon r1)."""
    pts, faces = [], []
    for i in range(n_seg):
        ang = 2.0 * math.pi * i / n_seg
        pts.append((u_c + r0 * math.cos(ang), v_c + r0 * math.sin(ang), h0))
    faces.append(list(range(n_seg))[::-1])
    if r1 > 1e-3:
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            pts.append((u_c + r1 * math.cos(ang), v_c + r1 * math.sin(ang), h1))
        faces.append(list(range(n_seg, 2 * n_seg)))
        faces += [(i, n_seg + i, n_seg + (i + 1) % n_seg, (i + 1) % n_seg) for i in range(n_seg)]
    else:
        pts.append((u_c, v_c, h1))
        faces += [(i, n_seg, (i + 1) % n_seg) for i in range(n_seg)]
    return maillage_uvh(nom, pts, faces, mat)


class Face:
    """Une façade : un point d'origine, un sens de lecture le long du mur (a) et une normale vers l'extérieur (d).

    Tout élément de façade se décrit alors de la même manière, quel que soit le mur : position `a` le long
    du mur, profondeur `d` (positive vers l'extérieur, négative dans le mur), hauteur `h`."""

    def __init__(self, origine_uv, tangente_uv, normale_uv):
        self.o, self.t, self.n = origine_uv, tangente_uv, normale_uv

    def uvh(self, a, d, h):
        return (self.o[0] + a * self.t[0] + d * self.n[0], self.o[1] + a * self.t[1] + d * self.n[1], h)


def boite_f(nom, F, a0, a1, d0, d1, h0, h1, mat):
    pts = [F.uvh(a, d, h) for h in (h0, h1) for a, d in ((a0, d0), (a1, d0), (a1, d1), (a0, d1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    return maillage_uvh(nom, pts, faces, mat)


def prisme_f(nom, F, profil_ah, d0, d1, mat):
    """Extrude un profil (a, h) dessiné sur la façade, de la profondeur d0 à d1."""
    n = len(profil_ah)
    pts = [F.uvh(a, d0, h) for a, h in profil_ah] + [F.uvh(a, d1, h) for a, h in profil_ah]
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return maillage_uvh(nom, pts, faces, mat)


def profil_arc(c, demi, h_naiss, fleche, n=12, ep=0.0, forme="segment"):
    """Points (a, h) d'un arc, de la naissance gauche à la naissance droite.

    `segment` : arc de cercle de flèche donnée (plein cintre si fleche = demi) ; `anse` : anse de panier
    (demi-ellipse). `ep` décale l'arc vers l'extérieur : c'est l'extrados des claveaux."""
    pts = []
    if forme == "anse":
        for i in range(n + 1):
            t = math.pi * (1.0 - i / n)
            pts.append((c + (demi + ep) * math.cos(t), h_naiss + (fleche + ep) * math.sin(t)))
    else:
        rayon = (demi * demi + fleche * fleche) / (2.0 * fleche)
        h_centre = h_naiss + fleche - rayon
        demi_angle = math.asin(min(1.0, demi / rayon))
        for i in range(n + 1):
            phi = -demi_angle + 2.0 * demi_angle * i / n
            pts.append((c + (rayon + ep) * math.sin(phi), h_centre + (rayon + ep) * math.cos(phi)))
    return pts


def appliquer_decoupes(obj_cible, liste_dec):
    """Creuse dans `obj_cible` tous les volumes de `liste_dec` (puis les supprime)."""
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


def peindre_faces(ob, mat_autre, normales_uv, seuil=0.75):
    """Donne `mat_autre` aux faces de `ob` tournées vers l'une des directions (u, v) données."""
    ob.data.materials.append(mat_autre)
    idx = len(ob.data.materials) - 1
    dirs = []
    for nu, nv in normales_uv:
        d = Vector((nu * UX + nv * VX, -(nu * UZ + nv * VZ), 0.0))
        dirs.append(d.normalized())
    for poly in ob.data.polygons:
        if any(poly.normal.dot(d) > seuil for d in dirs):
            poly.material_index = idx


# ====================================================================================================
# COTES GÉNÉRALES (LiDAR + photos redressées, voir l'en-tête)
# ====================================================================================================
L_EC, W_EC = 27.70, 7.70          # corps des Écuries hors murs
H_FOND     = -1.80                # les murs descendent sous le sol pour épouser le terrain
H_SOL_POT  = -1.20                # sol du potager à l'est
H_SOUB     = 0.45                 # dessus du soubassement côté cour
H_BAND0, H_BAND1 = 3.80, 4.03     # bandeau d'étage
V_FAITE, H_FAITAGE = 3.65, 9.72   # faîtage des ailes (LiDAR)
PENTE_EC   = 1.195                # 50,1° (LiDAR, les deux versants)
V_RIVE_W, V_RIVE_E = -0.22, 7.92  # rives de toit des ailes
H_EGOUT_W  = 5.20                 # dessus du mur ouest des ailes
H_EGOUT_E  = 4.72                 # dessus du mur est des ailes (plus bas : même pente, mur plus loin du faîte)

U_PAV_S, U_PAV_N = 12.42, 19.12   # pavillon central : 6,70 m de large
U_PAV_C = 0.5 * (U_PAV_S + U_PAV_N)   # 15,77 m, axe du porche, de la lucarne et du faîtage
V_PAV_W, V_PAV_E = -2.28, 7.72    # saillie de 2,28 m sur la cour ; au nu du mur côté potager
H_MUR_PAV  = 6.28                 # dessus du mur du pavillon, sous la corniche
H_EGOUT_PAV = 6.62                # rive du toit du pavillon
H_COYAU_PAV = 7.42                # brisure du coyau
H_CRETE_PAV = 12.12               # faîtage (LiDAR)
V_CRETE_W, V_CRETE_E = 0.88, 4.18 # faîtage est-ouest de 3,30 m (LiDAR)
H_EPI_PAV  = 12.62

U_TOUR, V_TOUR, R_TOUR = 11.40, -0.50, 1.40   # tourelle dans l'angle sud-ouest du pavillon (LiDAR)
H_EGOUT_TOUR = 7.80
H_CLOCHETON  = 12.69

U_J_S, U_J_N = 22.12, 27.67       # Maison du jardinier : 5,55 m de large
U_J_C = 0.5 * (U_J_S + U_J_N)     # 24,895 m, faîtage
V_J_E = 18.15                     # mur est
H_EGOUT_J, H_FAITE_J = 5.20, 7.94
V_FAITE_J_W, V_FAITE_J_E = 9.85, 15.03   # bouts du faîtage : croupes à l'ouest et à l'est
DEB_J = 0.20


def h_toit_ec(v):
    """Hauteur du dessus du toit des ailes à l'abscisse v."""
    return H_FAITAGE - PENTE_EC * abs(v - V_FAITE)


F_W  = Face((0.0, 0.0), (1.0, 0.0), (0.0, -1.0))       # façade ouest des ailes, a = u
F_E  = Face((0.0, W_EC), (1.0, 0.0), (0.0, 1.0))       # façade est des ailes, a = u
F_S  = Face((0.0, 0.0), (0.0, 1.0), (-1.0, 0.0))       # pignon sud, a = v
F_N  = Face((L_EC, 0.0), (0.0, 1.0), (1.0, 0.0))       # pignon nord, a = v
F_PW = Face((0.0, V_PAV_W), (1.0, 0.0), (0.0, -1.0))   # pavillon, face ouest (porche)
F_PE = Face((0.0, V_PAV_E), (1.0, 0.0), (0.0, 1.0))    # pavillon, face est (potager)
F_PS = Face((U_PAV_S, 0.0), (0.0, 1.0), (-1.0, 0.0))   # pavillon, flanc sud
F_PN = Face((U_PAV_N, 0.0), (0.0, 1.0), (1.0, 0.0))    # pavillon, flanc nord
F_JS = Face((U_J_S, 0.0), (0.0, 1.0), (-1.0, 0.0))     # Maison du jardinier, façade sud (potager)
F_JN = Face((U_J_N, 0.0), (0.0, 1.0), (1.0, 0.0))      # Maison du jardinier, façade nord (pré)
F_JE = Face((0.0, V_J_E), (1.0, 0.0), (0.0, 1.0))      # Maison du jardinier, mur est


# ====================================================================================================
# ÉLÉMENTS D'ARCHITECTURE RÉUTILISABLES
# ====================================================================================================
def chaine_angle(nom, F1, a1, sens1, F2, a2, sens2, h0, h1, long=0.70, court=0.42, assise=0.33, saillie=0.03):
    """Chaîne d'angle harpée : à chaque assise, une pierre longue sur une face et courte sur l'autre."""
    h, i = h0, 0
    while h < h1 - 0.04:
        dh = min(assise, h1 - h)
        l1, l2 = (long, court) if i % 2 == 0 else (court, long)
        for k, (F, a, s, l) in enumerate(((F1, a1, sens1, l1), (F2, a2, sens2, l2))):
            b0, b1 = a - s * saillie, a + s * l
            boite_f(f"{nom}_{i}_{k}", F, min(b0, b1), max(b0, b1), -0.02, saillie, h + 0.008, h + dh - 0.008, M_PIERRE)
        h += dh
        i += 1


def jambage_harpe(nom, F, a_bord, sens, h0, h1, harpes=(0.42, 0.27), assise=0.31, saillie=0.04):
    """Jambage harpé : pierres alternativement longues et courtes, du bord de la baie vers le mur."""
    n = max(2, int(round((h1 - h0) / assise)))
    dh = (h1 - h0) / n
    for i in range(n):
        l = harpes[0] if i % 2 == 0 else harpes[1]
        b0, b1 = a_bord, a_bord + sens * l
        boite_f(f"{nom}_{i}", F, min(b0, b1), max(b0, b1), -0.02, saillie, h0 + i * dh + 0.006, h0 + (i + 1) * dh - 0.006, M_PIERRE)


def baie(nom, F, decoupes, c, h0, larg, h_naiss, fleche, typ="fenetre", forme="segment", prof=0.28,
         harpes=(0.42, 0.27), assise=0.31, ep_arc=0.30, saillie=0.04, appui=True, clef=False,
         cadre_plat=None, h_imposte=None, n_claveaux=9, petits_bois=3):
    """Baie cintrée creusée dans le mur, avec son encadrement de pierre et sa menuiserie.

    c : axe de la baie le long du mur ; h0 : appui ou seuil ; h_naiss : naissance de l'arc ;
    fleche : montée de l'arc (égale à la demi-largeur pour un plein cintre).
    typ : fenetre, porte (pleine, à deux vantaux), porte_imposte, volet (clos), aveugle, vide.
    cadre_plat : largeur d'un chambranle uni, à la place des jambages harpés."""
    demi = 0.5 * larg
    intr = profil_arc(c, demi, h_naiss, fleche, 14, 0.0, forme)
    if typ == "aveugle":
        prof = 0.07
    decoupes.append(prisme_f(f"Dec_{nom}", F, [(c - demi, h0), (c + demi, h0)] + intr[::-1], -prof, 0.40, None))

    # Encadrement : jambages, arc appareillé, clef, appui
    if cadre_plat:
        boite_f(f"JambG_{nom}", F, c - demi - cadre_plat, c - demi, -0.02, saillie, h0, h_naiss, M_PIERRE)
        boite_f(f"JambD_{nom}", F, c + demi, c + demi + cadre_plat, -0.02, saillie, h0, h_naiss, M_PIERRE)
        ep_arc = cadre_plat
    else:
        jambage_harpe(f"JambG_{nom}", F, c - demi, -1.0, h0, h_naiss, harpes, assise, saillie)
        jambage_harpe(f"JambD_{nom}", F, c + demi, 1.0, h0, h_naiss, harpes, assise, saillie)
    arc_i = profil_arc(c, demi, h_naiss, fleche, n_claveaux, 0.0, forme)
    arc_e = profil_arc(c, demi, h_naiss, fleche, n_claveaux, ep_arc, forme)
    for i in range(n_claveaux):
        prisme_f(f"Claveau_{nom}_{i}", F, [arc_i[i], arc_i[i + 1], arc_e[i + 1], arc_e[i]], -0.02, saillie, M_PIERRE)
    h_clef = h_naiss + fleche
    if clef:
        boite_f(f"Clef_{nom}", F, c - 0.13, c + 0.13, -0.02, saillie + 0.04, h_clef - 0.02, h_clef + ep_arc + 0.09, M_PIERRE)
    if appui and not typ.startswith("porte"):
        deb = (cadre_plat or harpes[0])
        boite_f(f"Appui_{nom}", F, c - demi - deb, c + demi + deb, -0.02, saillie + 0.05, h0 - 0.20, h0, M_PIERRE)

    # Menuiserie, en retrait au fond du tableau
    if typ in ("vide", "aveugle"):
        if typ == "aveugle":
            prisme_f(f"Fond_{nom}", F, [(c - demi, h0), (c + demi, h0)] + intr[::-1], -prof - 0.02, -prof + 0.005, M_ROUSSARD)
        return
    d_men = -prof + 0.08
    prisme_f(f"Menuis_{nom}", F, [(c - demi, h0), (c + demi, h0)] + intr[::-1], -prof - 0.02, d_men, M_MENUIS_RGE)
    m = 0.07
    if typ == "fenetre":
        vit = profil_arc(c, demi - m, h_naiss, fleche * (demi - m) / demi, 14, 0.0, forme)
        prisme_f(f"Vitre_{nom}", F, [(c - demi + m, h0 + m), (c + demi - m, h0 + m)] + vit[::-1], d_men - 0.005, d_men + 0.012, M_VITRE)
        boite_f(f"Montant_{nom}", F, c - 0.025, c + 0.025, d_men, d_men + 0.03, h0 + m, h_clef - m, M_MENUIS_RGE)
        for k in range(1, petits_bois + 1):
            hk = h0 + m + k * (h_naiss - h0 - m) / (petits_bois + 0.5)
            boite_f(f"PetitBois_{nom}_{k}", F, c - demi + m, c + demi - m, d_men, d_men + 0.03, hk - 0.014, hk + 0.014, M_MENUIS_RGE)
    else:
        if typ != "volet" or larg > 0.9:
            boite_f(f"Joint_{nom}", F, c - 0.012, c + 0.012, d_men, d_men + 0.012, h0, (h_imposte or h_clef) - 0.02, M_OMBRE)
        if typ == "porte_imposte" and h_imposte:
            boite_f(f"Traverse_{nom}", F, c - demi, c + demi, d_men, d_men + 0.035, h_imposte - 0.04, h_imposte + 0.04, M_MENUIS_RGE)
            vit = profil_arc(c, demi - m, max(h_naiss, h_imposte + 0.06), h_clef - m - max(h_naiss, h_imposte + 0.06), 14, 0.0, "segment")
            prisme_f(f"ImposteVitre_{nom}", F, [(c - demi + m, h_imposte + 0.06), (c + demi - m, h_imposte + 0.06)] + vit[::-1], d_men - 0.005, d_men + 0.012, M_VITRE)
            for k in (-1, 0, 1):
                boite_f(f"ImposteBois_{nom}_{k}", F, c + k * larg / 4.0 - 0.012, c + k * larg / 4.0 + 0.012, d_men, d_men + 0.03,
                        h_imposte + 0.04, h_naiss + 0.02, M_MENUIS_RGE)
        if typ in ("porte", "volet"):
            for hk in (h0 + 0.35, h_naiss - 0.25):
                boite_f(f"Penture_{nom}_{hk:.2f}", F, c - demi + 0.03, c + demi - 0.03, d_men, d_men + 0.02, hk - 0.03, hk + 0.03, M_OMBRE)


def gable(nom, F, c, demi_base, h_base, h_faite, d0, d1, epaule=0.22, h_epaule=0.26, tympan=True):
    """Gâble triangulaire en pierre : fronton, rampants moulurés, crossettes (épaules) et pierre de faîte."""
    prisme_f(f"Gable_{nom}", F, [(c - demi_base, h_base), (c + demi_base, h_base), (c, h_faite)], d0, d1, M_PIERRE)
    pente = (h_faite - h_base) / demi_base
    ep = 0.13   # rampants : bande saillante le long des deux côtés du fronton
    for s in (-1.0, 1.0):
        prisme_f(f"Rampant_{nom}_{int(s)}", F,
                 [(c + s * (demi_base + 0.06), h_base), (c + s * (demi_base + 0.06), h_base + ep * math.hypot(1.0, pente)),
                  (c, h_faite + ep * math.hypot(1.0, pente)), (c, h_faite)], d1 - 0.02, d1 + 0.06, M_PIERRE)
        # crossette : petit retour horizontal mouluré au pied du rampant
        b0, b1 = c + s * (demi_base - 0.04), c + s * (demi_base + epaule)
        boite_f(f"Crossette_{nom}_{int(s)}", F, min(b0, b1), max(b0, b1), d0, d1 + 0.07, h_base - 0.04, h_base + h_epaule, M_PIERRE)
        boite_f(f"CrossetteCouv_{nom}_{int(s)}", F, min(b0, b1) - 0.03, max(b0, b1) + 0.03, d0, d1 + 0.10, h_base + h_epaule, h_base + h_epaule + 0.06, M_PIERRE)
    boite_f(f"BaseGable_{nom}", F, c - demi_base, c + demi_base, d0, d1 + 0.05, h_base - 0.05, h_base + 0.06, M_PIERRE)
    boite_f(f"Faite_{nom}", F, c - 0.10, c + 0.10, d0 + 0.02, d1 + 0.07, h_faite - 0.02, h_faite + 0.22, M_PIERRE)
    if tympan:   # tympan sculpté : le décor n'est pas lisible sur les photos, on marque seulement le cadre
        r = 0.30 * demi_base
        hc = h_base + 0.36 * (h_faite - h_base)
        prisme_f(f"Tympan_{nom}", F, [(c + r * math.cos(k * math.pi / 4), hc + r * math.sin(k * math.pi / 4)) for k in range(8)],
                 d1 - 0.02, d1 + 0.025, M_PIERRE)


def lucarne_passante(nom, F, c, h_pied, h_appui, larg_baie, h_naiss, fleche, larg_corps, h_base_gable, h_faite,
                     h_rive_toit, pente_toit, v_rive_toit_depuis_mur, dec_mur, meneau=False, h_traverse=None, harpes_sous_egout=None):
    """Lucarne passante en pierre : son devant prolonge le mur et coupe la corniche.

    Le corps monte du pied (bandeau ou appui) jusqu'à la base du gâble ; le petit toit à deux pans
    s'enfonce dans le grand toit jusqu'à le rencontrer (noues). La baie descend sous l'égout :
    `dec_mur` reçoit la découpe à faire aussi dans le mur derrière."""
    demi = 0.5 * larg_corps
    # le bas du grand toit est échancré au droit de la lucarne (le corps de pierre passe devant)
    DEC_TOITS.append(boite_f(f"DecToit_{nom}", F, c - demi + 0.01, c + demi - 0.01, -0.30, 0.60, h_pied, h_base_gable - 0.05, None))
    arc_m = profil_arc(c, 0.5 * larg_baie, h_naiss, fleche, 14)
    dec_mur.append(prisme_f(f"DecMur_{nom}", F, [(c - 0.5 * larg_baie, h_appui), (c + 0.5 * larg_baie, h_appui)] + arc_m[::-1], -0.45, 0.40, None))
    # Profondeur à laquelle le faîte de la lucarne rejoint le grand toit
    h_faite_toit = h_faite - 0.10
    recul = (h_faite_toit - h_rive_toit) / pente_toit - v_rive_toit_depuis_mur + 0.15
    corps = boite_f(f"LucCorps_{nom}", F, c - demi, c + demi, -min(recul, 1.6), 0.05, h_pied, h_base_gable, M_PIERRE)
    dec = []
    baie(f"Luc_{nom}", F, dec, c, h_appui, larg_baie, h_naiss, fleche, typ="fenetre", prof=0.24, cadre_plat=0.0001,
         appui=False, saillie=0.05, petits_bois=3)
    # (le chambranle uni de largeur nulle : la baie est taillée directement dans le corps de pierre)
    # Découpe : le prisme part de -prof ; on l'avance pour qu'il traverse la face du corps (d = +0,05)
    appliquer_decoupes(corps, dec)
    boite_f(f"LucAppui_{nom}", F, c - 0.5 * larg_baie - 0.14, c + 0.5 * larg_baie + 0.14, -0.02, 0.13, h_appui - 0.16, h_appui, M_PIERRE)
    if meneau:
        boite_f(f"LucMeneau_{nom}", F, c - 0.065, c + 0.065, -0.14, 0.05, h_appui, h_naiss + fleche, M_PIERRE)
        if h_traverse:
            boite_f(f"LucTraverse_{nom}", F, c - 0.5 * larg_baie, c + 0.5 * larg_baie, -0.14, 0.05, h_traverse - 0.065, h_traverse + 0.065, M_PIERRE)
    if harpes_sous_egout:   # harpes du corps dans le parement, entre le bandeau et la corniche
        for s in (-1.0, 1.0):
            jambage_harpe(f"LucHarpe_{nom}_{int(s)}", F, c + s * demi, s, h_pied, harpes_sous_egout, (0.20, 0.07), 0.30, 0.05)
    gable(nom, F, c, demi + 0.05, h_base_gable, h_faite, -0.26, 0.07)
    # Toit à deux pans en ardoise, derrière le gâble
    demi_t = demi + 0.13
    h_e = h_base_gable + 0.02
    ep = 0.10
    prisme_f(f"LucToit_{nom}", F, [(c - demi_t, h_e), (c, h_faite_toit), (c + demi_t, h_e), (c + demi_t, h_e + ep), (c, h_faite_toit + ep), (c - demi_t, h_e + ep)],
             -recul, -0.22, M_ARDOISE)
    # Joues de la lucarne, couvertes d'ardoise au-dessus du grand toit
    for s in (-1.0, 1.0):
        b0, b1 = c + s * (demi - 0.01), c + s * (demi + 0.02)
        boite_f(f"LucJoue_{nom}_{int(s)}", F, min(b0, b1), max(b0, b1), -recul + 0.2, -0.26, h_rive_toit, h_base_gable, M_ARDOISE)


def segments(a0, a1, trous):
    """Découpe l'intervalle [a0, a1] en morceaux qui évitent les trous [(t0, t1), ...]."""
    morceaux, a = [], a0
    for t0, t1 in sorted(trous):
        if t0 > a:
            morceaux.append((a, min(t0, a1)))
        a = max(a, t1)
    if a < a1:
        morceaux.append((a, a1))
    return morceaux


DEC_TOITS = []   # échancrures des toits au droit des lucarnes, appliquées après leur construction

# Lucarnes passantes : la corniche et la gouttière s'arrêtent de part et d'autre (photos)
C_LUC_NORD, C_LUC_SUD, DEMI_LUC = 23.14, 5.25, 0.88
TROUS_LUC_AILES = [(C_LUC_SUD - DEMI_LUC, C_LUC_SUD + DEMI_LUC), (C_LUC_NORD - DEMI_LUC, C_LUC_NORD + DEMI_LUC)]


def bandeau_f(nom, F, a0, a1, h0=H_BAND0, h1=H_BAND1, saillie=0.06):
    boite_f(nom, F, a0, a1, -0.02, saillie, h0, h1, M_PIERRE)
    boite_f(f"{nom}_Larmier", F, a0, a1, -0.02, saillie + 0.025, h1 - 0.07, h1, M_PIERRE)


# ====================================================================================================
# 1. CORPS DES ÉCURIES : MURS, PIGNONS À RAMPANTS HARPÉS, TOIT DES AILES
# ====================================================================================================
# Un seul volume plein d'un pignon à l'autre, sous le toit : il traverse le pavillon, ce qui ferme les
# combles derrière les noues. Parement rouge côté cour, moellons de roussard sur les pignons et à l'est.
profil_corps = [(0.0, H_FOND), (W_EC, H_FOND), (W_EC, H_EGOUT_E), (V_FAITE, H_FAITAGE - 0.14), (0.0, H_EGOUT_W)]
corps_ec = prisme_u("EC_Corps", profil_corps, 0.0, L_EC, M_BRIQUE_EC)
dec_corps = []

# Toit en ardoise des ailes : un pan de chaque côté, de la rive au faîtage, d'un pignon à l'autre.
EP_TOIT = 0.16
profil_toit_ec = [
    (V_RIVE_W, h_toit_ec(V_RIVE_W) - EP_TOIT), (V_FAITE, H_FAITAGE - EP_TOIT), (V_RIVE_E, h_toit_ec(V_RIVE_E) - EP_TOIT),
    (V_RIVE_E, h_toit_ec(V_RIVE_E)), (V_FAITE, H_FAITAGE), (V_RIVE_W, h_toit_ec(V_RIVE_W)),
]
toit_ailes = prisme_u("EC_Toit_Ailes", profil_toit_ec, 0.30, L_EC - 0.30, M_ARDOISE)
boite_uv("EC_Faitage_Zinc", 0.30, V_FAITE - 0.07, H_FAITAGE - 0.03, L_EC - 0.60, 0.14, 0.07, M_ZINC)

# Soubassement côté cour (de part et d'autre du pavillon et de la tourelle)
boite_f("EC_Soub_W_Sud", F_W, -0.05, U_TOUR - R_TOUR + 0.3, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)
boite_f("EC_Soub_W_Nord", F_W, U_PAV_N, L_EC + 0.05, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)
boite_f("EC_Soub_Pignon_S", F_S, -0.05, W_EC + 0.05, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)
boite_f("EC_Soub_Pignon_N", F_N, -0.05, W_EC, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)

# Bandeau d'étage : façade ouest des ailes et les deux pignons (rien côté potager, d'après la photo est)
bandeau_f("EC_Bandeau_W_Sud", F_W, -0.06, U_TOUR - R_TOUR + 0.3)
bandeau_f("EC_Bandeau_W_Nord", F_W, U_PAV_N, L_EC + 0.06)
bandeau_f("EC_Bandeau_Pignon_S", F_S, -0.06, W_EC + 0.06)
bandeau_f("EC_Bandeau_Pignon_N", F_N, -0.06, W_EC + 0.06)

# Corniche moulurée et gouttière des ailes côté cour ; simple rive et gouttière côté potager
for nom_c, b0, b1 in (("Sud", 0.30, U_TOUR - R_TOUR + 0.4), ("Nord", U_PAV_N, L_EC - 0.30)):
    for k, (a0, a1) in enumerate(segments(b0, b1, TROUS_LUC_AILES)):
        boite_f(f"EC_Corniche_W_{nom_c}_{k}_1", F_W, a0, a1, -0.02, 0.07, H_EGOUT_W - 0.24, H_EGOUT_W - 0.12, M_PIERRE)
        boite_f(f"EC_Corniche_W_{nom_c}_{k}_2", F_W, a0, a1, -0.02, 0.15, H_EGOUT_W - 0.12, H_EGOUT_W - 0.01, M_PIERRE)
        boite_f(f"EC_Gouttiere_W_{nom_c}_{k}", F_W, a0, a1, 0.15, 0.27, H_EGOUT_W - 0.11, H_EGOUT_W + 0.0, M_ZINC)
boite_f("EC_Gouttiere_E_Sud", F_E, 0.30, U_PAV_S, 0.16, 0.28, H_EGOUT_E - 0.21, H_EGOUT_E - 0.10, M_ZINC)
boite_f("EC_Gouttiere_E_Nord", F_E, U_PAV_N, U_J_S, 0.16, 0.28, H_EGOUT_E - 0.21, H_EGOUT_E - 0.10, M_ZINC)

# Chaînes d'angle harpées aux quatre angles
chaine_angle("EC_Ch_SW", F_W, 0.0, 1.0, F_S, 0.0, 1.0, H_SOUB, H_EGOUT_W - 0.24)
chaine_angle("EC_Ch_NW", F_W, L_EC, -1.0, F_N, 0.0, 1.0, H_SOUB, H_EGOUT_W - 0.24)
chaine_angle("EC_Ch_SE", F_E, 0.0, 1.0, F_S, W_EC, -1.0, H_SOL_POT + 0.3, H_EGOUT_E - 0.20, long=0.55, court=0.34)
chaine_angle("EC_Ch_NE", F_N, W_EC, -1.0, F_E, L_EC, -1.0, H_BAND1, H_EGOUT_E - 0.20, long=0.55, court=0.34)


def pignon_rampants(nom, F):
    """Rampants en pierre d'un pignon : chaperon le long de chaque versant, harpes en redents dans le mur,
    crossettes (sommiers saillants) au pied et pierre de faîte."""
    for cote, v_pied, sens in (("W", 0.0, 1.0), ("E", W_EC, -1.0)):
        h_pied = h_toit_ec(v_pied)
        # Chaperon : bande de 0,30 m le long du versant, au-dessus de l'ardoise, sur l'épaisseur du mur
        prisme_f(f"{nom}_Chaperon_{cote}", F,
                 [(v_pied, h_pied - 0.30), (V_FAITE, H_FAITAGE - 0.30), (V_FAITE, H_FAITAGE + 0.14), (v_pied, h_pied + 0.14)],
                 -0.34, 0.04, M_PIERRE)
        # Harpes en redents : une pierre sur deux descend dans le mur du pignon
        n = int(abs(V_FAITE - v_pied) / 0.42)
        for i in range(1, n):
            v_i = v_pied + sens * i * 0.42
            if i % 2 == 0:
                continue
            b0, b1 = v_i, v_i + sens * 0.42
            h_i = h_toit_ec(v_i + sens * 0.21) - 0.30
            boite_f(f"{nom}_Redent_{cote}_{i}", F, min(b0, b1), max(b0, b1), -0.02, 0.04, h_i - 0.34, h_i + 0.02, M_PIERRE)
        # Crossette : sommier saillant au pied du rampant
        b0, b1 = v_pied - sens * 0.16, v_pied + sens * 0.50
        boite_f(f"{nom}_Crossette_{cote}", F, min(b0, b1), max(b0, b1), -0.36, 0.10, h_pied - 0.62, h_pied + 0.16, M_PIERRE)
        boite_f(f"{nom}_CrossetteCouv_{cote}", F, min(b0, b1) - 0.04, max(b0, b1) + 0.04, -0.38, 0.14, h_pied + 0.16, h_pied + 0.24, M_PIERRE)
    boite_f(f"{nom}_Faite", F, V_FAITE - 0.20, V_FAITE + 0.20, -0.34, 0.06, H_FAITAGE - 0.05, H_FAITAGE + 0.30, M_PIERRE)


pignon_rampants("EC_Pignon_S", F_S)
pignon_rampants("EC_Pignon_N", F_N)


# ====================================================================================================
# 2. PAVILLON CENTRAL DU PORCHE
# ====================================================================================================
# Remise couverte non traversante, ouverte sur la cour par une grande arcade en anse de panier.
# Toit en pavillon très raide à faîtage est-ouest (LiDAR : 59-60° en haut, coyau en bas).
pavillon = boite_uv("EC_Pavillon", U_PAV_S, V_PAV_W, H_FOND, U_PAV_N - U_PAV_S, V_PAV_E - V_PAV_W, H_MUR_PAV - H_FOND, M_BRIQUE_EC)
dec_pav = []

boite_f("EC_Pav_Soub_W", F_PW, U_PAV_S - 0.05, U_PAV_N + 0.05, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)
boite_f("EC_Pav_Soub_N", F_PN, V_PAV_W - 0.05, 0.0, -0.02, 0.05, H_FOND, H_SOUB, M_SOUBASS)
bandeau_f("EC_Pav_Bandeau_W", F_PW, U_PAV_S - 0.06, U_PAV_N + 0.06)
bandeau_f("EC_Pav_Bandeau_N", F_PN, V_PAV_W - 0.06, 0.0)
bandeau_f("EC_Pav_Bandeau_S", F_PS, V_PAV_W - 0.06, V_TOUR)

# Larges chaînes d'angle harpées des deux angles sur cour (0,80 / 0,52 m, photo aérienne de face)
chaine_angle("EC_Pav_Ch_SW", F_PW, U_PAV_S, 1.0, F_PS, V_PAV_W, 1.0, H_SOUB, H_MUR_PAV - 0.02, long=0.80, court=0.52, assise=0.36)
chaine_angle("EC_Pav_Ch_NW", F_PW, U_PAV_N, -1.0, F_PN, V_PAV_W, 1.0, H_SOUB, H_MUR_PAV - 0.02, long=0.80, court=0.52, assise=0.36)

# --- Corniche à modillons -----------------------------------------------------------------------------
# De bas en haut : bandeau d'architrave, rang de modillons (petits corbeaux), larmier, gouttière.
H_ARCHI = H_MUR_PAV - 0.10
for nom_c, F, a0, a1, modillons in (
        ("W", F_PW, U_PAV_S, U_PAV_N, True),
        ("N", F_PN, V_PAV_W, V_PAV_E, True),
        ("S", F_PS, V_PAV_W, V_PAV_E, True),
        ("E", F_PE, U_PAV_S, U_PAV_N, False)):
    trous = [(U_PAV_C - 0.84, U_PAV_C + 0.84)] if nom_c == "W" else []   # la grande lucarne coupe la corniche
    for k, (s0, s1) in enumerate(segments(a0 - 0.30, a1 + 0.30, trous)):
        boite_f(f"EC_Pav_Architrave_{nom_c}_{k}", F, max(s0, a0 - 0.06), min(s1, a1 + 0.06), -0.02, 0.06, H_ARCHI, H_ARCHI + 0.09, M_PIERRE)
        boite_f(f"EC_Pav_Larmier_{nom_c}_{k}", F, max(s0, a0 - 0.24), min(s1, a1 + 0.24), -0.02, 0.24, H_ARCHI + 0.24, H_ARCHI + 0.35, M_PIERRE)
        boite_f(f"EC_Pav_Gouttiere_{nom_c}_{k}", F, s0, s1, 0.20, 0.31, H_ARCHI + 0.35, H_EGOUT_PAV + 0.02, M_ZINC)
    if modillons:
        # modillons tous les 0,30 m environ ; sur les flancs, seulement la partie visible côté cour
        b1 = a1 if nom_c == "W" else 1.0
        n_mod = max(2, int(round((b1 - a0 - 0.2) / 0.30)))
        for i in range(n_mod + 1):
            a_m = a0 + 0.10 + i * (b1 - a0 - 0.20) / n_mod
            if any(t0 - 0.06 < a_m < t1 + 0.06 for t0, t1 in trous):
                continue
            boite_f(f"EC_Pav_Modillon_{nom_c}_{i}", F, a_m - 0.06, a_m + 0.06, -0.02, 0.19, H_ARCHI + 0.09, H_ARCHI + 0.24, M_PIERRE)
    else:
        boite_f(f"EC_Pav_Frise_{nom_c}", F, a0, a1, -0.02, 0.12, H_ARCHI + 0.09, H_ARCHI + 0.24, M_PIERRE)

# --- Toit en pavillon à coyau ---------------------------------------------------------------------------
DEB_PAV = 0.27
u_e0, u_e1 = U_PAV_S - DEB_PAV, U_PAV_N + DEB_PAV
v_e0, v_e1 = V_PAV_W - DEB_PAV, V_PAV_E + 0.18
recul_haut = (H_CRETE_PAV - H_COYAU_PAV) / math.tan(math.radians(60.0))   # partie haute à 60° (LiDAR)
u_c0, u_c1 = U_PAV_C - recul_haut, U_PAV_C + recul_haut
v_c0, v_c1 = V_CRETE_W - recul_haut, V_CRETE_E + recul_haut
pts_tp = [
    (u_e0, v_e0, H_EGOUT_PAV), (u_e1, v_e0, H_EGOUT_PAV), (u_e1, v_e1, H_EGOUT_PAV), (u_e0, v_e1, H_EGOUT_PAV),   # 0-3 rive
    (u_c0, v_c0, H_COYAU_PAV), (u_c1, v_c0, H_COYAU_PAV), (u_c1, v_c1, H_COYAU_PAV), (u_c0, v_c1, H_COYAU_PAV),   # 4-7 brisure du coyau
    (U_PAV_C, V_CRETE_W, H_CRETE_PAV), (U_PAV_C, V_CRETE_E, H_CRETE_PAV),                                         # 8-9 faîtage
]
faces_tp = [
    (0, 3, 2, 1),
    (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),     # coyau : quatre pans plus doux
    (4, 5, 8), (6, 7, 9),                                       # croupes ouest et est (triangles)
    (5, 6, 9, 8), (7, 4, 8, 9),                                 # versants nord et sud (trapèzes)
]
toit_pav = maillage_uvh("EC_Toit_Pavillon", pts_tp, faces_tp, M_ARDOISE)
boite_uv("EC_Pav_Crete_Zinc", U_PAV_C - 0.07, V_CRETE_W - 0.05, H_CRETE_PAV - 0.06, 0.14, V_CRETE_E - V_CRETE_W + 0.10, 0.12, M_ZINC)
for i_epi, v_epi in enumerate((V_CRETE_W, V_CRETE_E)):
    cylindre_uv(f"EC_Pav_Epi_Base_{i_epi}", U_PAV_C, v_epi, H_CRETE_PAV - 0.10, H_CRETE_PAV + 0.14, 0.11, 0.06, 8, M_ZINC)
    cylindre_uv(f"EC_Pav_Epi_{i_epi}", U_PAV_C, v_epi, H_CRETE_PAV + 0.14, H_EPI_PAV, 0.035, 0.015, 6, M_ZINC)

# --- Porche en anse de panier (photo redressée : 2,74 m de large, naissance 2,68 m, clef 3,16 m) ----------
L_PORCHE, H_NAISS_P, FLECHE_P = 2.74, 2.68, 0.48
PROF_REMISE = 6.60
for cible in (dec_pav, dec_corps):   # la remise se creuse dans le pavillon ET dans le corps qui le traverse
    arc_p = profil_arc(U_PAV_C, 0.5 * L_PORCHE, H_NAISS_P, FLECHE_P, 16, 0.0, "anse")
    cible.append(prisme_f("Dec_Porche", F_PW, [(U_PAV_C - 0.5 * L_PORCHE, 0.04), (U_PAV_C + 0.5 * L_PORCHE, 0.04)] + arc_p[::-1],
                          -PROF_REMISE, 0.50, None))
jetables = []   # la découpe est déjà faite ci-dessus : on ne garde que l'encadrement
baie("Porche", F_PW, jetables, U_PAV_C, H_SOUB, L_PORCHE, H_NAISS_P, FLECHE_P, typ="vide", forme="anse",
     harpes=(0.52, 0.32), assise=0.37, ep_arc=0.38, saillie=0.05, appui=False, clef=True, n_claveaux=15)
for ob_j in jetables:
    bpy.data.objects.remove(ob_j, do_unlink=True)
for s in (-1.0, 1.0):   # socles des piédroits (le soubassement se retourne dans le tableau) et chasse-roues
    b0, b1 = U_PAV_C + s * 0.5 * L_PORCHE, U_PAV_C + s * (0.5 * L_PORCHE + 0.52)
    boite_f(f"EC_Porche_Socle_{int(s)}", F_PW, min(b0, b1), max(b0, b1), -0.02, 0.08, 0.0, H_SOUB, M_PIERRE)
    # vantaux de bois repliés contre les parois de la remise
    a_v = U_PAV_C + s * (0.5 * L_PORCHE - 0.06)
    boite_f(f"EC_Porche_Vantail_{int(s)}", F_PW, a_v - 0.04, a_v + 0.04, -1.75, -0.38, 0.06, H_NAISS_P, M_MENUIS_RGE)
# fond sombre de la remise (mur du fond et plafond)
boite_f("EC_Porche_Fond", F_PW, U_PAV_C - 0.5 * L_PORCHE - 0.02, U_PAV_C + 0.5 * L_PORCHE + 0.02, -PROF_REMISE - 0.03, -PROF_REMISE + 0.02, 0.0, 3.3, M_OMBRE)

# --- Étage du pavillon : grande lucarne à meneau entre deux fentes, petite baie du flanc nord ------------
for nom_f, a_f in (("S", U_PAV_C - 2.00), ("N", U_PAV_C + 2.00)):
    baie(f"Pav_Fente_{nom_f}", F_PW, dec_pav, a_f, 4.92, 0.15, 5.76, 0.02, typ="fenetre", prof=0.22, cadre_plat=0.135,
         saillie=0.04, appui=True, n_claveaux=1, petits_bois=0)
baie("Pav_Flanc_N", F_PN, dec_pav, -1.15, 4.95, 0.32, 5.70, 0.06, typ="volet", prof=0.20, harpes=(0.24, 0.14), assise=0.27,
     ep_arc=0.20, n_claveaux=5)


# ====================================================================================================
# 3. TOURELLE RONDE À CLOCHETON, DANS L'ANGLE SUD-OUEST DU PAVILLON
# ====================================================================================================
N_SEG = 32
tourelle = cylindre_uv("EC_Tourelle_Fut", U_TOUR, V_TOUR, H_FOND, H_EGOUT_TOUR - 0.28, R_TOUR, R_TOUR, N_SEG, M_BRIQUE_EC)
dec_tour = []
cylindre_uv("EC_Tourelle_Soub", U_TOUR, V_TOUR, H_FOND, H_SOUB, R_TOUR + 0.05, R_TOUR + 0.05, N_SEG, M_SOUBASS)
cylindre_uv("EC_Tourelle_Bandeau", U_TOUR, V_TOUR, H_BAND0, H_BAND1, R_TOUR + 0.06, R_TOUR + 0.06, N_SEG, M_PIERRE)
cylindre_uv("EC_Tourelle_Corniche_1", U_TOUR, V_TOUR, H_EGOUT_TOUR - 0.30, H_EGOUT_TOUR - 0.17, R_TOUR + 0.07, R_TOUR + 0.07, N_SEG, M_PIERRE)
cylindre_uv("EC_Tourelle_Corniche_2", U_TOUR, V_TOUR, H_EGOUT_TOUR - 0.17, H_EGOUT_TOUR - 0.05, R_TOUR + 0.10, R_TOUR + 0.17, N_SEG, M_PIERRE)
cylindre_uv("EC_Tourelle_Gouttiere", U_TOUR, V_TOUR, H_EGOUT_TOUR - 0.05, H_EGOUT_TOUR + 0.04, R_TOUR + 0.24, R_TOUR + 0.24, N_SEG, M_ZINC)
# Poivrière concave (LiDAR : rayon 1,62 m à 7,85 m ; 1,18 m à 8,55 m ; pointe vers 11,5 m)
H_BRIS_TOUR, H_POINTE_TOUR = 8.55, 11.45
cylindre_uv("EC_Tourelle_Coyau", U_TOUR, V_TOUR, H_EGOUT_TOUR, H_BRIS_TOUR, R_TOUR + 0.22, 1.18, N_SEG, M_ARDOISE)
cylindre_uv("EC_Tourelle_Cone", U_TOUR, V_TOUR, H_BRIS_TOUR, H_POINTE_TOUR, 1.18, 0.12, N_SEG, M_ARDOISE)
# Clocheton : socle, quatre colonnettes, petite flèche et épi (pointe LiDAR à 12,69 m)
cylindre_uv("EC_Clocheton_Socle", U_TOUR, V_TOUR, H_POINTE_TOUR - 0.05, H_POINTE_TOUR + 0.10, 0.16, 0.14, 8, M_ZINC)
for i_c in range(4):
    ang_c = math.pi / 4.0 + i_c * math.pi / 2.0
    cylindre_uv(f"EC_Clocheton_Col_{i_c}", U_TOUR + 0.10 * math.cos(ang_c), V_TOUR + 0.10 * math.sin(ang_c),
                H_POINTE_TOUR + 0.10, H_POINTE_TOUR + 0.52, 0.018, 0.018, 6, M_ZINC)
cylindre_uv("EC_Clocheton_Fleche", U_TOUR, V_TOUR, H_POINTE_TOUR + 0.52, H_CLOCHETON - 0.30, 0.22, 0.02, 8, M_ZINC)
cylindre_uv("EC_Clocheton_Epi", U_TOUR, V_TOUR, H_CLOCHETON - 0.30, H_CLOCHETON, 0.015, 0.008, 6, M_ZINC)

# Deux baies superposées tournées vers le sud-ouest (photos de face et de trois quarts)
n_t = (-math.sin(math.radians(40.0)), -math.cos(math.radians(40.0)))   # 40° vers le sud depuis l'ouest
F_T = Face((U_TOUR + R_TOUR * n_t[0], V_TOUR + R_TOUR * n_t[1]), (-n_t[1], n_t[0]), n_t)
baie("Tour_RDC", F_T, dec_tour, 0.0, 1.50, 0.58, 2.88, 0.10, typ="fenetre", prof=0.30, harpes=(0.26, 0.15), assise=0.29, ep_arc=0.24,
     saillie=0.07, n_claveaux=7)
baie("Tour_Etage", F_T, dec_tour, 0.0, 5.05, 0.50, 6.50, 0.09, typ="fenetre", prof=0.30, harpes=(0.26, 0.15), assise=0.29, ep_arc=0.24,
     saillie=0.07, n_claveaux=7)
# grille de défense de la baie basse (photo 2016)
for k in range(5):
    a_g = -0.24 + k * 0.12
    boite_f(f"EC_Tour_Grille_V_{k}", F_T, a_g - 0.008, a_g + 0.008, 0.05, 0.07, 1.42, 2.98, M_OMBRE)
for hk in (1.62, 2.20, 2.78):
    boite_f(f"EC_Tour_Grille_H_{hk:.2f}", F_T, -0.31, 0.31, 0.05, 0.07, hk - 0.008, hk + 0.008, M_OMBRE)


# ====================================================================================================
# 4. BAIES DES ÉCURIES
# ====================================================================================================
FEN = dict(h0=1.38, h_naiss=2.92, fleche=0.12)   # fenêtres du rez-de-chaussée (photo redressée)

# --- Aile nord : fenêtre, porte charretière à deux vantaux, fenêtre ; lucarne dans l'axe de la porte ----
baie("W_Nord_F1", F_W, dec_corps, 25.62, larg=0.80, **FEN)
baie("W_Nord_P1", F_W, dec_corps, 23.14, 0.10, 1.43, 2.87, 0.20, typ="porte", harpes=(0.44, 0.28), ep_arc=0.30)
baie("W_Nord_F2", F_W, dec_corps, 20.73, larg=0.78, **FEN)
# --- Aile sud : fenêtre, porte à imposte vitrée, fenêtre (grilles aux fenêtres) --------------------------
baie("W_Sud_F1", F_W, dec_corps, 8.10, larg=0.74, **FEN)
baie("W_Sud_P1", F_W, dec_corps, 5.25, 0.20, 1.37, 2.95, 0.24, typ="porte_imposte", h_imposte=2.63, harpes=(0.44, 0.28), ep_arc=0.30)
boite_f("W_Sud_Seuil", F_W, 5.25 - 1.05, 5.25 + 1.05, 0.0, 0.85, 0.0, 0.20, M_PIERRE)
baie("W_Sud_F2", F_W, dec_corps, 2.25, larg=0.76, **FEN)

# --- Pignon nord : grande porte charretière de 3 m, baie haute à volet --------------------------------
baie("N_Pig_Porte", F_N, dec_corps, 3.85, 0.0, 3.00, 2.60, 0.48, typ="porte", prof=0.32, harpes=(0.42, 0.26), assise=0.33, ep_arc=0.32, n_claveaux=13)
baie("N_Pig_Haut", F_N, dec_corps, 3.85, 4.83, 0.60, 6.33, 0.10, typ="volet", harpes=(0.30, 0.18), ep_arc=0.24, n_claveaux=5)
# --- Pignon sud : baie en plein cintre et niche aveugle au rez-de-chaussée, fenêtre haute ----------------
baie("S_Pig_F1", F_S, dec_corps, 3.00, 1.95, 0.60, 3.00, 0.30, typ="fenetre", harpes=(0.28, 0.17), ep_arc=0.24, petits_bois=2)
baie("S_Pig_Niche", F_S, dec_corps, 5.85, 2.00, 0.50, 2.95, 0.25, typ="aveugle", harpes=(0.26, 0.16), ep_arc=0.22, appui=False)
baie("S_Pig_Haut", F_S, dec_corps, 3.85, 4.69, 0.80, 5.76, 0.10, typ="fenetre", harpes=(0.34, 0.20), ep_arc=0.26, petits_bois=2)

# --- Façade est du pavillon : fenêtre cintrée centrée (commentaire de Hugues), taille estimée ------------
baie("E_Pav_Fen", F_PE, dec_pav, U_PAV_C, 0.75, 0.75, 2.05, 0.10, typ="fenetre", harpes=(0.28, 0.16), ep_arc=0.22, saillie=0.03)
dec_corps.append(boite_f("Dec_E_Pav_Fen_Corps", F_E, U_PAV_C - 0.375, U_PAV_C + 0.375, -0.26, 0.10, 0.75, 2.15, None))

# --- Lucarnes passantes -----------------------------------------------------------------------------------
# Ailes : baie de 0,89 m, appui 4,48 m, clef 6,14 m ; corps de 1,67 m ; gâble de 6,70 à 7,90 m.
for nom_l, c_l in (("AileNord", C_LUC_NORD), ("AileSud", C_LUC_SUD)):
    lucarne_passante(nom_l, F_W, c_l, H_BAND1, 4.48, 0.89, 6.02, 0.12, 1.67, 6.70, 7.90,
                     h_toit_ec(0.0), PENTE_EC, 0.0, dec_corps, harpes_sous_egout=H_EGOUT_W - 0.24)
# Pavillon : baie à meneau et traverse de 1,05 × 2,03 m (4,88 à 6,91 m), gâble de 7,50 à 8,70 m.
pente_bas_pav = (H_COYAU_PAV - H_EGOUT_PAV) / (v_c0 - v_e0)
lucarne_passante("Pavillon", F_PW, U_PAV_C, 4.72, 4.88, 1.05, 6.81, 0.10, 1.57, 7.50, 8.70,
                 H_EGOUT_PAV + pente_bas_pav * DEB_PAV, 1.70, 0.0, dec_pav, meneau=True, h_traverse=6.22)
boite_f("LucPav_Console", F_PW, U_PAV_C - 0.50, U_PAV_C + 0.50, -0.02, 0.10, 4.50, 4.72, M_PIERRE)

appliquer_decoupes(toit_ailes, DEC_TOITS[:2])
appliquer_decoupes(toit_pav, DEC_TOITS[2:])
appliquer_decoupes(corps_ec, dec_corps)
appliquer_decoupes(pavillon, dec_pav)
appliquer_decoupes(tourelle, dec_tour)
peindre_faces(corps_ec, M_BRIQUE_EC, [(0.0, -1.0)])                            # parement rouge côté cour
peindre_faces(pavillon, M_BRIQUE_EC, [(0.0, -1.0), (1.0, 0.0), (-1.0, 0.0)])   # face sur cour et flancs

# --- Treillage de bois contre le mur est, du pignon sud à la fenêtre du pavillon -------------------------
U_TR0, U_TR1, H_TR0, H_TR1, MAILLE = 2.00, U_PAV_C - 0.75, -1.00, 1.75, 0.22
n_tv = int(round((U_TR1 - U_TR0) / MAILLE))
for i in range(n_tv + 1):
    a_t = U_TR0 + i * (U_TR1 - U_TR0) / n_tv
    boite_f(f"EC_Treillage_V_{i}", F_E, a_t - 0.012, a_t + 0.012, 0.045, 0.065, H_TR0, H_TR1, M_BOIS_GRIS)
n_th = int(round((H_TR1 - H_TR0) / MAILLE))
for i in range(n_th + 1):
    h_t = H_TR0 + i * (H_TR1 - H_TR0) / n_th
    boite_f(f"EC_Treillage_H_{i}", F_E, U_TR0, U_TR1, 0.025, 0.045, h_t - 0.012, h_t + 0.012, M_BOIS_GRIS)

# --- Descentes d'eaux pluviales (photos) --------------------------------------------------------------------
for nom_d, a_d in (("NW", L_EC - 0.85), ("PavN", U_PAV_N + 0.12), ("SW", 0.95), ("Tour", U_TOUR - R_TOUR - 0.25)):
    boite_f(f"EC_Descente_{nom_d}", F_W, a_d - 0.04, a_d + 0.04, 0.06, 0.14, 0.05, H_EGOUT_W - 0.10, M_ZINC)
boite_f("EC_Descente_Angle_Jard", F_E, U_J_S - 0.22, U_J_S - 0.14, 0.04, 0.12, H_SOL_POT + 0.9, H_EGOUT_E - 0.15, M_ZINC)
cylindre_uv("EC_Cuve_Eau_Verte", U_J_S - 0.45, W_EC + 0.45, H_SOL_POT, H_SOL_POT + 1.0, 0.34, 0.38, 16, M_CUVE_VERTE)


# ====================================================================================================
# 5. MAISON DU JARDINIER (aile en retour à l'est du pignon nord)
# ====================================================================================================
jardinier = boite_uv("Jard_Murs", U_J_S, W_EC - 0.10, H_FOND, U_J_N - U_J_S, V_J_E - W_EC + 0.10, H_EGOUT_J - 0.12 - H_FOND, M_ENDUIT_JARD)
dec_jard = []
# Pied de mur en moellons apparents (l'enduit est tombé en bas, photos sud)
boite_f("Jard_Soub_S", F_JS, W_EC + 0.02, V_J_E + 0.02, -0.02, 0.02, H_FOND, -0.25, M_SOUBASS)
boite_f("Jard_Soub_E", F_JE, U_J_S - 0.02, U_J_N + 0.02, -0.02, 0.02, H_FOND, 0.10, M_SOUBASS)
boite_f("Jard_Soub_N", F_JN, W_EC + 0.02, V_J_E + 0.02, -0.02, 0.02, H_FOND, 0.40, M_SOUBASS)
# Corniche simple et gouttières (sud, est, nord)
for nom_c, F, a0, a1 in (("S", F_JS, W_EC, V_J_E + 0.12), ("N", F_JN, W_EC, V_J_E + 0.12), ("E", F_JE, U_J_S - 0.12, U_J_N + 0.12)):
    boite_f(f"Jard_Corniche_{nom_c}", F, a0, a1, -0.02, 0.10, H_EGOUT_J - 0.26, H_EGOUT_J - 0.12, M_PIERRE)
    boite_f(f"Jard_Gouttiere_{nom_c}", F, a0, a1, 0.12, 0.24, H_EGOUT_J - 0.14, H_EGOUT_J - 0.03, M_ZINC)
# Chaînes d'angle sud-est et nord-est (pierres brutes)
chaine_angle("Jard_Ch_SE", F_JS, V_J_E, -1.0, F_JE, U_J_S, 1.0, H_SOL_POT, H_EGOUT_J - 0.26, long=0.50, court=0.30, assise=0.36, saillie=0.02)
chaine_angle("Jard_Ch_NE", F_JN, V_J_E, -1.0, F_JE, U_J_N, -1.0, -0.40, H_EGOUT_J - 0.26, long=0.50, court=0.30, assise=0.36, saillie=0.02)

# --- Toit à deux versants et DEUX CROUPES (LiDAR) -------------------------------------------------------
# À l'est, croupe à 39° ; à l'ouest, croupe à 45° qui vient mourir sur le versant est des Écuries :
# les deux toits se pénètrent, ce qui dessine les deux noues. Le toit est un volume fermé.
u_j0, u_j1 = U_J_S - DEB_J, U_J_N + DEB_J
v_j1 = V_J_E + DEB_J
v_j0 = V_FAITE_J_W - (H_FAITE_J - H_EGOUT_J) / 0.987    # pied théorique de la croupe ouest (sous le toit des Écuries)
pts_tj = [(u_j0, v_j0, H_EGOUT_J), (u_j1, v_j0, H_EGOUT_J), (u_j1, v_j1, H_EGOUT_J), (u_j0, v_j1, H_EGOUT_J),
          (U_J_C, V_FAITE_J_W, H_FAITE_J), (U_J_C, V_FAITE_J_E, H_FAITE_J)]
faces_tj = [(0, 3, 2, 1), (0, 1, 4), (2, 3, 5), (1, 2, 5, 4), (3, 0, 4, 5)]
toit_jard = maillage_uvh("Jard_Toit", pts_tj, faces_tj, M_ARDOISE)
# Le toit ne déborde pas devant le pignon nord des Écuries : on retire le coin qui dépasserait.
appliquer_decoupes(toit_jard, [boite_uv("Dec_Jard_Toit_N", L_EC - 0.02, v_j0 - 0.5, 4.0, 1.0, W_EC + 0.02 - v_j0 + 0.5, 3.0, None)])
boite_uv("Jard_Faitage_Zinc", U_J_C - 0.06, V_FAITE_J_W, H_FAITE_J - 0.03, 0.12, V_FAITE_J_E - V_FAITE_J_W, 0.07, M_ZINC)

# Souches : large souche de brique au nu du mur est (LiDAR : 1,45 × 0,72 m, dessus à 8,23 m) ;
# souche sombre à l'ouest, derrière le rampant du pignon nord (photo du pignon nord, dessus vers 8,4 m)
boite_uv("Jard_Souche_Est", U_J_C - 0.72, V_J_E - 0.72, H_EGOUT_J - 0.3, 1.44, 0.72, 8.15 - (H_EGOUT_J - 0.3), M_BRIQUE)
boite_uv("Jard_Souche_Est_Cour", U_J_C - 0.77, V_J_E - 0.77, 8.15, 1.54, 0.80, 0.08, M_PIERRE)
boite_uv("Jard_Souche_Ouest", U_J_C - 0.28, 8.60, 6.4, 0.56, 0.56, 8.32 - 6.4, M_SOUBASS)
boite_uv("Jard_Souche_Ouest_Cour", U_J_C - 0.32, 8.56, 8.32, 0.64, 0.64, 0.08, M_PIERRE)

# --- Façade sud (potager) : fenêtre, porte à imposte sur perron de trois marches, fenêtre -----------------
JF = dict(h0=-0.30, larg=0.85, h_naiss=1.32, fleche=0.08, cadre_plat=0.17, saillie=0.03, n_claveaux=5)
baie("Jard_S_FenW", F_JS, dec_jard, 9.30, **JF)
baie("Jard_S_Porte", F_JS, dec_jard, 12.55, -0.74, 1.05, 1.36, 0.28, typ="porte_imposte", h_imposte=1.20, cadre_plat=0.20,
     saillie=0.03, appui=False, n_claveaux=7)
baie("Jard_S_FenE", F_JS, dec_jard, 15.75, **JF)
for i_m in range(3):
    boite_f(f"Jard_Perron_{i_m}", F_JS, 12.55 - 0.90 - 0.10 * (2 - i_m), 12.55 + 0.90 + 0.10 * (2 - i_m), 0.0, 0.36 * (3 - i_m),
            H_SOL_POT + i_m * 0.155, H_SOL_POT + (i_m + 1) * 0.155, M_PIERRE)
# --- Façade nord (pré) : porte cintrée et baie haute à volet (photo du pignon nord) -----------------------
baie("Jard_N_Porte", F_JN, dec_jard, 10.80, -0.15, 0.85, 1.92, 0.18, typ="porte", cadre_plat=0.16, saillie=0.03, appui=False, n_claveaux=5)
baie("Jard_N_Haut", F_JN, dec_jard, 15.20, 2.90, 0.60, 4.42, 0.08, typ="volet", cadre_plat=0.14, saillie=0.03, n_claveaux=3)
appliquer_decoupes(jardinier, dec_jard)

# --- Deux petites lucarnes de bois rouge sur le versant sud (photo `communs-pignon-roses.jpg`) -----------
PENTE_J = (H_FAITE_J - H_EGOUT_J) / (U_J_C - u_j0)
for i_l, v_l in enumerate((10.90, 15.20)):
    F_L = Face((u_j0 + 0.80, v_l), (0.0, 1.0), (-1.0, 0.0))   # devant de la lucarne, 0,80 m en retrait de la rive
    h_l0 = H_EGOUT_J + PENTE_J * 0.80
    boite_f(f"Jard_Luc_Corps_{i_l}", F_L, -0.36, 0.36, -0.95, 0.0, h_l0 - 0.05, h_l0 + 0.80, M_MENUIS_RGE)
    boite_f(f"Jard_Luc_Vitre_{i_l}", F_L, -0.25, 0.25, -0.02, 0.012, h_l0 + 0.10, h_l0 + 0.70, M_VITRE)
    boite_f(f"Jard_Luc_Montant_{i_l}", F_L, -0.02, 0.02, 0.0, 0.025, h_l0 + 0.10, h_l0 + 0.70, M_MENUIS_RGE)
    prisme_f(f"Jard_Luc_Fronton_{i_l}", F_L, [(-0.40, h_l0 + 0.80), (0.40, h_l0 + 0.80), (0.0, h_l0 + 1.16)], -0.06, 0.03, M_MENUIS_RGE)
    prisme_f(f"Jard_Luc_Toit_{i_l}", F_L, [(-0.47, h_l0 + 0.78), (0.0, h_l0 + 1.20), (0.47, h_l0 + 0.78), (0.47, h_l0 + 0.86), (0.0, h_l0 + 1.28), (-0.47, h_l0 + 0.86)],
             -(0.80 + 1.28 / PENTE_J) + 0.80, 0.08, M_ARDOISE)


# ====================================================================================================
# 6. MUR DU POTAGER, PORTE DE PLANCHES ET AUVENT À L'EST DE LA MAISON DU JARDINIER
# ====================================================================================================
# Mur de moellons en léger retrait de la façade sud (LiDAR : dessus de 2,7 m contre la maison à 2,4 m plus loin)
U_MP0, U_MP1, V_MP1 = U_J_S + 0.48, U_J_S + 0.98, 24.00
mur_pot = prisme_u("Pot_Mur", [(V_J_E - 0.05, H_FOND), (V_MP1, H_FOND), (V_MP1, 2.40), (V_J_E - 0.05, 2.70)], U_MP0, U_MP1, M_POT_MUR)
prisme_u("Pot_Mur_Chaperon", [(V_J_E, 2.70), (V_MP1, 2.40), (V_MP1, 2.50), (V_J_E, 2.80)], U_MP0 - 0.05, U_MP1 + 0.05, M_POT_MUR)
F_MP = Face((U_MP0, 0.0), (0.0, 1.0), (-1.0, 0.0))
V_PP0, V_PP1, H_PP1 = V_J_E + 0.60, V_J_E + 1.70, 0.85     # porte de planches grises sous linteau de bois (photo sud-2)
appliquer_decoupes(mur_pot, [boite_f("Dec_Pot_Porte", F_MP, V_PP0, V_PP1, -0.18, 0.2, H_SOL_POT, H_PP1, None)])
# UV métriques sur Pot_Mur pour la texture moellons murEnceinte
bm_pm = bmesh.new(); bm_pm.from_mesh(mur_pot.data)
uv_pm = bm_pm.loops.layers.uv.verify()
for f in bm_pm.faces:
    n = f.normal
    if abs(n.z) > 0.7:
        for lp in f.loops: lp[uv_pm].uv = (lp.vert.co.x, lp.vert.co.y)
    else:
        tx, ty = -n.y, n.x; tl = math.hypot(tx, ty) or 1.0; tx /= tl; ty /= tl
        for lp in f.loops: lp[uv_pm].uv = (lp.vert.co.x * tx + lp.vert.co.y * ty, lp.vert.co.z)
bm_pm.to_mesh(mur_pot.data); bm_pm.free()
boite_f("Pot_Porte_Planches", F_MP, V_PP0, V_PP1, -0.18, -0.12, H_SOL_POT, H_PP1, M_BOIS_GRIS)
for k in range(1, 6):
    a_p = V_PP0 + k * (V_PP1 - V_PP0) / 6.0
    boite_f(f"Pot_Porte_Joint_{k}", F_MP, a_p - 0.006, a_p + 0.006, -0.12, -0.112, H_SOL_POT, H_PP1, M_OMBRE)
boite_f("Pot_Porte_Linteau", F_MP, V_PP0 - 0.25, V_PP1 + 0.25, -0.03, 0.03, H_PP1, H_PP1 + 0.16, M_BOIS_GRIS)
boite_f("Pot_Porte_Echarpe", F_MP, V_PP0, V_PP1, -0.12, -0.10, 0.30, 0.38, M_BOIS_GRIS)

# Auvent : toit à un pan adossé au mur est de la maison (2,72 m) et descendant vers l'est (1,58 m),
# au nord du mur du potager (LiDAR). Charpente simple : lisse scellée au mur, sablière sur trois poteaux,
# chevrons. La charpente elle-même n'est pas visible sur les photos : c'est une restitution.
V_AU0, V_AU1 = V_J_E, V_J_E + 3.70
U_AU0, U_AU1 = U_MP1, U_J_S + 4.75
H_AU_HAUT, H_AU_BAS = 2.74, 1.58
SOL_AUVENT = -0.50
profil_auvent = [(V_AU0, H_AU_HAUT), (V_AU1 + 0.20, H_AU_BAS - 0.06), (V_AU1 + 0.20, H_AU_BAS), (V_AU0, H_AU_HAUT + 0.06)]
prisme_u("Auvent_Couverture", profil_auvent, U_AU0 - 0.02, U_AU1 + 0.15, M_ARDOISE)
boite_uv("Auvent_Solin_Zinc", U_AU0, V_AU0, H_AU_HAUT + 0.02, U_AU1 - U_AU0 + 0.15, 0.10, 0.14, M_ZINC)           # raccord au mur
boite_uv("Auvent_Lisse_Mur", U_AU0, V_AU0, H_AU_HAUT - 0.24, U_AU1 - U_AU0, 0.08, 0.16, M_BOIS_GRIS)              # lisse scellée
boite_uv("Auvent_Sabliere", U_AU0, V_AU1 - 0.07, H_AU_BAS - 0.20, U_AU1 - U_AU0, 0.14, 0.16, M_BOIS_GRIS)         # sablière basse
pente_au = (H_AU_HAUT - H_AU_BAS) / (V_AU1 - V_AU0)
for k in range(7):                                                                                                 # chevrons
    u_k = U_AU0 + 0.10 + k * (U_AU1 - U_AU0 - 0.20) / 6.0
    prisme_u(f"Auvent_Chevron_{k}", [(V_AU0, H_AU_HAUT - 0.10), (V_AU1 + 0.15, H_AU_HAUT - 0.10 - pente_au * (V_AU1 + 0.15 - V_AU0)),
                                     (V_AU1 + 0.15, H_AU_HAUT - 0.02 - pente_au * (V_AU1 + 0.15 - V_AU0)), (V_AU0, H_AU_HAUT - 0.02)],
             u_k - 0.03, u_k + 0.03, M_BOIS_GRIS)
for k, u_p in enumerate((U_AU0 + 0.35, 0.5 * (U_AU0 + U_AU1), U_AU1 - 0.07)):                                      # poteaux
    boite_uv(f"Auvent_Poteau_{k}", u_p - 0.07, V_AU1 - 0.07, SOL_AUVENT - 0.3, 0.14, 0.14, H_AU_BAS - 0.20 - SOL_AUVENT + 0.3, M_BOIS_GRIS)
    for s in (-1.0, 1.0):                                                                                          # aisseliers
        if (k == 0 and s < 0) or (k == 2 and s > 0):
            continue
        maillage_uvh(f"Auvent_Aisselier_{k}_{int(s)}",
                     [(u_p, V_AU1 - 0.04, H_AU_BAS - 0.75), (u_p, V_AU1 + 0.04, H_AU_BAS - 0.75), (u_p + s * 0.55, V_AU1 + 0.04, H_AU_BAS - 0.20), (u_p + s * 0.55, V_AU1 - 0.04, H_AU_BAS - 0.20),
                      (u_p, V_AU1 - 0.04, H_AU_BAS - 0.85), (u_p, V_AU1 + 0.04, H_AU_BAS - 0.85), (u_p + s * 0.65, V_AU1 + 0.04, H_AU_BAS - 0.20), (u_p + s * 0.65, V_AU1 - 0.04, H_AU_BAS - 0.20)],
                     [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M_BOIS_GRIS)

for ob in scene.objects:
    for poly in ob.data.polygons:
        poly.use_smooth = False


# ====================================================================================================
# 7. EXPORT GLTF (.GLB) POUR LE NAVIGATEUR ET ÉLÉVATIONS PAPIER ORTHOGRAPHIQUES (50 PX/M)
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
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(134)
    ls = fs.linesets.new("TraitsEC")
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_edge_mark = False
    ls.linestyle.color = (0.18, 0.17, 0.16)
    ls.linestyle.thickness = 1.3

    world = bpy.data.worlds.new("WorldEC")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.96, 0.95, 0.92, 1.0)
    bg.inputs[1].default_value = 1.0
    scene.world = world
    scene.render.film_transparent = False

    sun_data = bpy.data.lights.new("SoleilEC", type='SUN')
    sun_data.energy = 2.6
    sun_ob = bpy.data.objects.new("SoleilEC", sun_data)
    scene.collection.objects.link(sun_ob)

    cam_data = bpy.data.cameras.new("CamOrthoEC")
    cam_data.type = 'ORTHO'
    cam_data.clip_start = 0.5
    cam_data.clip_end = 150.0
    cam_ob = bpy.data.objects.new("CamOrthoEC", cam_data)
    scene.collection.objects.link(cam_ob)
    scene.camera = cam_ob

    PX_PAR_M = 50
    H_BAS_CADRE = -2.0
    H_HAUT_CADRE = 14.0
    H_M = H_HAUT_CADRE - H_BAS_CADRE  # 16 m de hauteur totale
    H_MID = 0.5 * (H_BAS_CADRE + H_HAUT_CADRE)

    # 4 vues orthographiques (elevation = 0, quadrillées ensuite par outils/grille_elevations.py) :
    # - Ouest (façade cour, vue depuis -v, gauche = Nord, droite = Sud)
    # - Est   (façade potager et croupe est de la Maison du jardinier, vue depuis +v)
    # - Nord  (pignon nord des Écuries, façade nord de la Maison du jardinier, auvent, vue depuis +u)
    # - Sud   (pignon sud des Écuries, façade sud de la Maison du jardinier, mur du potager, vue depuis -u)
    # et 2 vues de trois quarts (elevation = 1, non quadrillées) pour contrôler les raccords de toiture.
    vues_ortho = [
        ("ec-elevation-ouest", "Écuries — Façade Ouest (côté cour)", 0,
         (14.0, -25.0, H_MID), (14.0, 0.0, H_MID), 34.0, 16.0, 31.0, -3.0, "u (Nord -> Sud, m)"),
        ("ec-elevation-est",   "Écuries & Maison du jardinier — Façade Est (côté potager)", 0,
         (14.0,  45.0, H_MID), (14.0, 7.5, H_MID), 34.0, 16.0, -3.0, 31.0, "u (Sud -> Nord, m)"),
        ("ec-elevation-nord",  "Écuries & Maison du jardinier — Pignon et Façade Nord", 0,
         (48.0,  10.5, H_MID), (27.7, 10.5, H_MID), 30.0, 16.0, 25.5, -4.5, "v (Est -> Ouest, m)"),
        ("ec-elevation-sud",   "Écuries & Maison du jardinier — Pignon et Façade Sud (côté potager)", 0,
         (-20.0, 10.5, H_MID), (0.0, 10.5, H_MID), 30.0, 16.0, -4.5, 25.5, "v (Ouest -> Est, m)"),
        ("ec-axo-sud-ouest",   "Écuries — trois quarts sud-ouest", 1,
         (-22.0, -30.0, 26.0), (13.0, 3.0, 4.0), 40.0, 28.0, 0.0, 0.0, ""),
        ("ec-axo-nord-est",    "Écuries & Maison du jardinier — trois quarts nord-est", 1,
         (50.0, 44.0, 28.0), (17.0, 8.0, 3.5), 40.0, 28.0, 0.0, 0.0, ""),
    ]

    meta_elev = {}
    for nom_f, titre, type_vue, pos_uvh, cible_uvh, larg_m, haut_m, x_g, x_d, axe_h in vues_ortho:
        p_monde = Vector(uv_vers_monde(*pos_uvh))
        c_monde = Vector(uv_vers_monde(*cible_uvh))
        direction = (c_monde - p_monde).normalized()
        up_vec = Vector((0.0, 0.0, 1.0))
        right_vec = direction.cross(up_vec).normalized()
        true_up = right_vec.cross(direction).normalized()

        rot_mat = Matrix((right_vec, true_up, -direction)).transposed()
        cam_ob.location = p_monde
        cam_ob.rotation_euler = rot_mat.to_euler()
        if type_vue == 0:
            sun_ob.rotation_euler = rot_mat.to_euler()
        else:   # trois quarts : soleil décalé de la caméra pour donner du relief
            sun_ob.rotation_euler = (rot_mat @ Matrix.Rotation(math.radians(35.0), 3, 'Y') @ Matrix.Rotation(math.radians(-20.0), 3, 'X')).to_euler()

        cam_data.ortho_scale = larg_m
        scene.render.resolution_x = int(round(larg_m * PX_PAR_M))
        scene.render.resolution_y = int(round(haut_m * PX_PAR_M))
        out_png = os.path.join(SORTIE, f"{nom_f}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"Élévation rendue : {out_png}")

        meta_elev[nom_f] = {
            "elevation": type_vue,
            "largeur": int(round(larg_m * PX_PAR_M)),
            "hauteur": int(round(haut_m * PX_PAR_M)),
            "ppm": PX_PAR_M,
            "alt0": ALT0 + H_MID,
            "titre": titre,
            "px_par_m": PX_PAR_M,
            "largeur_m": larg_m,
            "hauteur_m": haut_m,
            "x_gauche": x_g,
            "x_droite": x_d,
            "z_bas": H_BAS_CADRE,
            "z_haut": H_HAUT_CADRE,
            "axe_h": axe_h,
            "axe_v": "h / cour Ouest (0 m = 122,40 m NGF ; potager = -1,20 m)",
        }

    meta_path = os.path.join(SORTIE, "ec-elevations.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_elev, f, ensure_ascii=False, indent=2)
    print(f"Métadonnées élévations écrites : {meta_path}")
