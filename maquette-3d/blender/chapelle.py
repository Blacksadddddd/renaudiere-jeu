# -*- coding: utf-8 -*-
"""
Construction de la chapelle de la Renaudière dans Blender (volumes 8 nov. 2026, détails 11 nov. 2026).

Sources :
- LiDAR HD IGN brut (dalles 0475_6778 et 0476_6778, 909 points « bâtiment » sur la chapelle),
  mesuré dans le repère de la maquette (x vers l'est, z vers le sud) :
  - axe du portail vers l'abside : relèvement 206,7° (portail au nord-nord-est, abside au sud-sud-ouest) ;
  - faîtage de la nef 131,95 m (plan de toit ajusté, pente 53°), bord du toit 128,08 m ;
  - débord du toit à 2,88 m de l'axe de chaque côté : murs de la nef à environ 5,25 m de large
    (contour IGN : 5,22 m) ;
  - la nef s'arrête à 7,9 m du pignon du portail, l'abside en demi-cercle (Hugues) va jusqu'à 10,6 m
    avec le débord ; toit de l'abside en demi-cône, sommet vers 130,4 m ;
  - clocher-arcade : point le plus haut 134,67 m (le laser rate souvent la pointe) ;
  - sol : 122,6 m devant le portail, 121,3 à 120,9 m au pied de l'abside (côté douve).
- Photos : `sources/photos/chapelle/` (22 photos, dont 9 de Hugues et Google Maps du 8 nov. 2026).
  La chapelle est symétrique (Hugues). Bandeaux, fenêtres, arcature, portail et clocher sont lus
  sur les photos : estimations à ±0,3 m.

Repère local (u, v, h) :
  u : depuis la face du pignon du portail (0) vers l'abside ; v : perpendiculaire, 0 sur l'axe ;
  h : altitude NGF (m).

Détails ajoutés le 11 nov. 2026 (lus sur les photos, non mesurés, à vérifier) :
- Portail néo-roman :
  - Avant-corps en pierre de taille, piédroits à double ébrasement et ressauts.
  - Colonnettes engagées avec bases attiques moulurées, fûts cylindriques et chapiteaux sculptés de feuillages (acanthe / crochets romans).
  - Imposte filante moulurée (tailloirs).
  - Triple voussure en plein cintre : voussure intérieure chanfreinée, voussure médiane avec boudin torique retombant sur les chapiteaux, voussure extérieure avec cordon d'archivolte sculpté de billettes néo-romanes.
  - Perron calcaire de 3 marches débordantes raccordant le parvis (122,60 m NGF) au seuil intérieur (123,10 m NGF).
- Porte en chêne à deux vantaux :
  - Deux vantaux verticaux avec lames de chêne et chanfreins, couvre-joint central mouluré.
  - Ferrures et pentures romanes à volutes en fer forgé (3 pentures par vantail avec rinceaux en crosse).
  - Têtes de clous forgés pyramidales en relief.
  - Heurtoir annulaire néo-roman sur rosace et entrée de serrure forgée.
- Baies de nef et abside :
  - Encadrements moulurés saillants en pierre de taille avec appuis à glacis chanfreiné et larmiers.
  - Vitraux géométriques au plomb à résille de losanges réguliers et barlotières métalliques horizontales.
  - Arcature aveugle d'abside scandée par des colonnettes engagées avec chapiteaux romans sous le bandeau B1.
- Clocher-arcade ajouré :
  - Deux baies en plein cintre géminées ajourées avec colonnette centrale de trumeau et chapiteau à feuillages.
  - Cloche en bronze avec panse, calotte et battant (fondeur inconnu).
  - Joug en chêne massif galbé (mouton) avec brides de serrage en fer et tourillons d'axe.
  - Corniche moulurée du clocher, flèche pyramidale en pierre de taille et croix sommitale en pierre.
- Corniche à modillons et raccordement au sol en dénivelé :
  - Tablette de corniche continue avec larmier saillant sous l'égout de toiture.
  - 50 modillons sculptés romans (profil quart-de-rond concave en copeau) sous la nef et l'abside.
  - Raccordement au sol en dénivelé : parvis à 122,60 m NGF, abside plongeant à 120,80 m NGF vers la douve.
  - Soubassement maçonné haut et imposant au chevet et nappe de terrain engazonnée épousant la pente.

Usage :
  blender --background --python maquette-3d/blender/chapelle.py -- <dossier> [--cuire maquette-3d/blender/chapelle.glb]
  blender --background --python maquette-3d/blender/chapelle.py -- maquette-3d/elevations --elevations --cuire maquette-3d/blender/chapelle.glb
"""

import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SORTIE = os.path.abspath(argv[0]) if argv else os.path.abspath("rendus-chapelle")
CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1]) if "--cuire" in argv else None
ELEVATIONS = "--elevations" in argv
os.makedirs(SORTIE, exist_ok=True)

# Repère calé sur le LiDAR
CENTRE_LIDAR = (-61.645, -0.967)
RELEVEMENT = math.radians(206.7)
AX = (math.sin(RELEVEMENT), -math.cos(RELEVEMENT))
PX = (-AX[1], AX[0])
U_PIGNON, T_FAITAGE = -4.65, -0.62
OX = CENTRE_LIDAR[0] + U_PIGNON * AX[0] + T_FAITAGE * PX[0]
OZ = CENTRE_LIDAR[1] + U_PIGNON * AX[1] + T_FAITAGE * PX[1]

def monde(u, v, h):
    x = OX + u * AX[0] + v * PX[0]
    z = OZ + u * AX[1] + v * PX[1]
    return (x, -z, h)

# Dimensions
L_NEF = 7.90          # longueur extérieure de la nef
DEMI_L = 2.625        # demi-largeur extérieure de la nef (5,25 m)
R_ABS = 2.45          # rayon extérieur de l'abside, centre (L_NEF, 0)
H_BASE = 120.40       # pied des murs (sous le sol le plus bas)
H_SOCLE = 123.10      # dessus du soubassement (= sol intérieur, 3 marches au-dessus du sol du portail)
H_MUR = 128.25        # haut des murs (sous la couverture)
H_TOIT_MUR = 128.40   # dessus du toit au droit des murs
H_FAITE = 132.00      # dessus du faîtage
PENTE = (H_FAITE - H_TOIT_MUR) / DEMI_L    # 1,371 (53,9°)
EP_TOIT = 0.10
DEBORD = 0.25         # LiDAR : bord du toit à 2,88 m de l'axe, soit 0,25 m au-delà du mur
H_ABS_SOMMET = 130.45
B1, B2 = 125.30, 127.00
H_SOL_PORTAIL = 122.60
H_SOL_ABSIDE = 120.80

def alt_sol(u, v=0.0):
    if u <= 0.0:
        return H_SOL_PORTAIL
    elif u <= L_NEF:
        t = u / L_NEF
        return H_SOL_PORTAIL - t * (H_SOL_PORTAIL - 121.30)
    else:
        t = min(1.0, (u - L_NEF) / R_ABS)
        return 121.30 - t * (121.30 - H_SOL_ABSIDE)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat_uni(nom, rgb, rug=0.85, metal=0.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m

if ELEVATIONS:
    M_ENDUIT  = mat_uni("chap_enduit",  (0.96, 0.94, 0.90))
    M_PIERRE  = mat_uni("chap_pierre",  (0.92, 0.91, 0.89))
    M_ARDOISE = mat_uni("chap_ardoise", (0.88, 0.89, 0.91))
    M_VITRE   = mat_uni("chap_vitre",   (0.80, 0.82, 0.86))
    M_PORTE   = mat_uni("chap_porte",   (0.86, 0.84, 0.82))
    M_CHENE   = mat_uni("chap_chene",   (0.86, 0.84, 0.82))
    M_FER     = mat_uni("chap_fer",     (0.25, 0.25, 0.26))
    M_PLOMB   = mat_uni("chap_plomb",   (0.35, 0.35, 0.38))
    M_BRONZE  = mat_uni("chap_bronze",  (0.75, 0.70, 0.60))
    M_SOUBASS = mat_uni("chap_soubass", (0.90, 0.89, 0.87))
    M_TERRAIN = mat_uni("chap_terrain", (0.93, 0.94, 0.91))
else:
    M_ENDUIT  = mat_uni("chap_enduit",  (0.84, 0.73, 0.55), 0.90)
    M_PIERRE  = mat_uni("chap_pierre",  (0.73, 0.70, 0.64), 0.85)
    M_ARDOISE = mat_uni("chap_ardoise", (0.28, 0.30, 0.34), 0.60)
    M_VITRE   = mat_uni("chap_vitre",   (0.18, 0.24, 0.32), 0.20)
    M_PORTE   = mat_uni("chap_porte",   (0.24, 0.15, 0.10), 0.75)
    M_CHENE   = mat_uni("chap_chene",   (0.32, 0.20, 0.12), 0.75)
    M_FER     = mat_uni("chap_fer",     (0.12, 0.12, 0.13), 0.40, 0.85)
    M_PLOMB   = mat_uni("chap_plomb",   (0.20, 0.21, 0.23), 0.50, 0.40)
    M_BRONZE  = mat_uni("chap_bronze",  (0.78, 0.58, 0.26), 0.28, 0.90)
    M_SOUBASS = mat_uni("chap_soubass", (0.58, 0.54, 0.47), 0.90)
    M_TERRAIN = mat_uni("chap_terrain", (0.34, 0.44, 0.24), 0.95)

def objet(nom, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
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
    if mat is not None:
        me.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob

def maillage_uvh(nom, points_uvh, faces, mat):
    bm = bmesh.new()
    vs = [bm.verts.new(monde(*p)) for p in points_uvh]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    return objet(nom, bm, mat)

def boite_uvh(nom, u0, u1, v0, v1, h0, h1, mat):
    pts = [(u, v, h) for h in (h0, h1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 4, 7, 3), (1, 2, 6, 5)]
    return maillage_uvh(nom, pts, faces, mat)

def prisme(nom, profil, A, B, orig, b0, b1, mat):
    bm = bmesh.new()
    def pt(a, h, b):
        return monde(orig[0] + a * A[0] + b * B[0], orig[1] + a * A[1] + b * B[1], h)
    s0 = [bm.verts.new(pt(a, h, b0)) for a, h in profil]
    s1 = [bm.verts.new(pt(a, h, b1)) for a, h in profil]
    n = len(profil)
    bm.faces.new(s0[::-1])
    bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    return objet(nom, bm, mat)

def plan_extrude(nom, poly_uv, h0, h1, mat):
    bm = bmesh.new()
    s0 = [bm.verts.new(monde(u, v, h0)) for u, v in poly_uv]
    s1 = [bm.verts.new(monde(u, v, h1)) for u, v in poly_uv]
    n = len(poly_uv)
    bm.faces.new(s0[::-1])
    bm.faces.new(s1)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([s0[i], s0[j], s1[j], s1[i]])
    return objet(nom, bm, mat)

def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]

def profil_arche(larg, h0, h_naiss):
    r = larg / 2
    return [(-r, h0), (r, h0)] + arc(0, h_naiss, r, 0, math.pi, 14)

def profil_anneau(r_ext, r_int, h_naiss, pied=0.0):
    ext = arc(0, h_naiss, r_ext, 0, math.pi, 16)
    inn = arc(0, h_naiss, r_int, math.pi, 0, 16)
    return [(r_ext, h_naiss - pied)] + ext + [(-r_ext, h_naiss - pied), (-r_int, h_naiss - pied)] + inn + [(r_int, h_naiss - pied)]

def contour_plan(decal, n_arc=24):
    d = DEMI_L + decal
    r = R_ABS + decal
    pts = [(-decal, -d), (L_NEF, -d)]
    if r < d:
        pts.append((L_NEF, -r))
    pts += arc(L_NEF, 0, r, -math.pi / 2, math.pi / 2, n_arc)
    if r < d:
        pts.append((L_NEF, d))
    pts += [(-decal, d)]
    return pts

def ruban_cotes(nom, decal, h0, h1, mat, u_debut=0.55):
    def chemin(off):
        d, r = DEMI_L + off, R_ABS + off
        p = [(u_debut, -d), (L_NEF, -d)]
        if r < d:
            p.append((L_NEF, -r))
        p += arc(L_NEF, 0, r, -math.pi / 2, math.pi / 2, 24)
        if r < d:
            p.append((L_NEF, d))
        p.append((u_debut, d))
        return p
    ext, inn = chemin(decal), chemin(-0.02)
    return plan_extrude(nom, ext + inn[::-1], h0, h1, mat)

def decouper(cible, coupeurs):
    col = bpy.data.collections.new(cible.name + "_coupeurs")
    scene.collection.children.link(col)
    for c in coupeurs:
        for cc in c.users_collection:
            cc.objects.unlink(c)
        col.objects.link(c)
    mod = cible.modifiers.new("baies", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.operand_type = "COLLECTION"
    mod.collection = col
    bpy.context.view_layer.objects.active = cible
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for c in list(col.objects):
        bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.collections.remove(col)

U, V = (1, 0), (0, 1)

# ======================================================================================================
# 1. MURS ET PIGNONS
# ======================================================================================================
murs = plan_extrude("Chap_Murs", contour_plan(0.0), H_SOCLE, H_MUR, M_ENDUIT)
pignons = prisme("Chap_Pignons", [(-DEMI_L, H_MUR - 0.01), (DEMI_L, H_MUR - 0.01), (0, H_FAITE - EP_TOIT)],
                 V, U, (0, 0), 0, L_NEF, M_ENDUIT)

# Soubassement en dénivelé
poly_socle = contour_plan(0.06, 24)
bm_socle = bmesh.new()
n_pts = len(poly_socle)
verts_haut = [bm_socle.verts.new(monde(u, v, H_SOCLE)) for u, v in poly_socle]
verts_bas = [bm_socle.verts.new(monde(u, v, alt_sol(u, v) - 1.0)) for u, v in poly_socle]
for i in range(n_pts):
    j = (i + 1) % n_pts
    bm_socle.faces.new([verts_haut[i], verts_haut[j], verts_bas[j], verts_bas[i]])
bm_socle.faces.new(verts_haut[::-1])
bm_socle.faces.new(verts_bas)
objet("Chap_Socle", bm_socle, M_SOUBASS)

# ======================================================================================================
# 2. BAIES (DÉCOUPES DANS LES MURS)
# ======================================================================================================
L_FEN, H_APPUI, H_NAISS = 0.55, 125.45, 127.0
U_FEN = (0.55 + (L_NEF - 0.55)) / 2
coupeurs = []
for s in (-1, 1):
    coupeurs.append(prisme(f"cf{s}", profil_arche(L_FEN, H_APPUI, H_NAISS), U, V, (U_FEN, 0),
                           s * (DEMI_L - 0.40), s * (DEMI_L + 0.3), None))
coupeurs.append(prisme("cfa", profil_arche(L_FEN, H_APPUI, H_NAISS), V, U, (0, 0),
                       L_NEF + R_ABS - 0.40, L_NEF + R_ABS + 0.3, None))
L_PORTE, H_N_PORTE = 1.20, 125.25
coupeurs.append(prisme("cp", profil_arche(L_PORTE, H_SOCLE, H_N_PORTE), V, U, (0, 0), -0.4, 0.45, None))
coupeurs.append(prisme("cpf", profil_arche(0.45, 126.75, 127.55), V, U, (0, 0), -0.3, 0.3, None))
for k in range(9):
    trav, i = divmod(k, 3)
    ang = -math.pi / 2 + trav * math.pi / 3 + math.pi / 3 * (0.22 + 0.28 * i)
    d = (math.cos(ang), math.sin(ang))
    t = (-d[1], d[0])
    coupeurs.append(prisme(f"ca{k}", profil_arche(0.50, H_SOCLE + 0.25, B1 - 0.40), t, d, (L_NEF, 0),
                           R_ABS - 0.10, R_ABS + 0.3, None))
decouper(murs, coupeurs)

# ======================================================================================================
# 3. PERRON CALCAIRE DE 3 MARCHES (NGF 122,60 m à 123,10 m)
# ======================================================================================================
boite_uvh("Chap_Marche_3", -1.15, -0.18, -1.25, 1.25, 122.20, 122.77, M_PIERRE)
boite_uvh("Chap_Marche_2", -0.78, -0.18, -1.05, 1.05, 122.77, 122.94, M_PIERRE)
boite_uvh("Chap_Marche_1", -0.42, -0.18, -0.85, 0.85, 122.94, 123.10, M_PIERRE)

# ======================================================================================================
# 4. PORTAIL NÉO-ROMAN (VOUSSURES, ARCHIVOLTE, COLONNETTES AVEC FEUILLAGES)
# ======================================================================================================
for s in (-1, 1):
    boite_uvh(f"Chap_Piedroit_Int_{s}", -0.08, 0.0, min(s*0.60, s*0.72), max(s*0.60, s*0.72), H_SOCLE, H_N_PORTE, M_PIERRE)
    boite_uvh(f"Chap_Piedroit_Med_{s}", -0.22, -0.08, min(s*0.72, s*0.94), max(s*0.72, s*0.94), H_SOCLE, H_N_PORTE, M_PIERRE)
    boite_uvh(f"Chap_Piedroit_Ext_{s}", -0.22, 0.0, min(s*0.94, s*1.22), max(s*0.94, s*1.22), H_SOCLE, H_N_PORTE, M_PIERRE)

def creer_colonnette(nom, u_c, v_c, h0, h_haut, r_fut=0.048, n_seg=14, mat=M_PIERRE):
    bm = bmesh.new()
    w_socle = r_fut * 2.2
    h_soc = h0 + 0.16
    vs_soc = [bm.verts.new(monde(u_c + du, v_c + dv, h))
              for h in (h0, h_soc)
              for du in (-w_socle, w_socle)
              for dv in (-w_socle, w_socle)]
    f_box = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0)]
    for f in f_box:
        bm.faces.new([vs_soc[i] for i in f])
    
    h_b1 = h_soc + 0.06
    h_b2 = h_b1 + 0.08
    r_b1 = r_fut * 1.6
    r_b2 = r_fut * 1.3
    levels = [(h_soc, r_b1), (h_b1, r_b2), (h_b2, r_fut)]
    ring_prev = None
    for hl, rl in levels:
        ring = [bm.verts.new(monde(u_c + rl * math.cos(2*math.pi*i/n_seg),
                                   v_c + rl * math.sin(2*math.pi*i/n_seg), hl)) for i in range(n_seg)]
        if ring_prev:
            for i in range(n_seg):
                j = (i + 1) % n_seg
                bm.faces.new([ring_prev[i], ring_prev[j], ring[j], ring[i]])
        ring_prev = ring
    
    h_astragale = h_haut - 0.24
    ring_fut_haut = [bm.verts.new(monde(u_c + r_fut * math.cos(2*math.pi*i/n_seg),
                                       v_c + r_fut * math.sin(2*math.pi*i/n_seg), h_astragale)) for i in range(n_seg)]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new([ring_prev[i], ring_prev[j], ring_fut_haut[j], ring_fut_haut[i]])
        
    h_ast_h = h_astragale + 0.04
    r_ast = r_fut * 1.35
    ring_ast = [bm.verts.new(monde(u_c + r_ast * math.cos(2*math.pi*i/n_seg),
                                  v_c + r_ast * math.sin(2*math.pi*i/n_seg), h_ast_h)) for i in range(n_seg)]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new([ring_fut_haut[i], ring_fut_haut[j], ring_ast[j], ring_ast[i]])
        
    h_cap_sommet = h_haut - 0.06
    r_cap = r_fut * 2.1
    ring_cap = []
    for i in range(n_seg):
        a = 2 * math.pi * i / n_seg
        feuille_relief = 1.0 + 0.22 * math.cos(4 * a)
        rc = r_cap * feuille_relief
        ring_cap.append(bm.verts.new(monde(u_c + rc * math.cos(a), v_c + rc * math.sin(a), h_cap_sommet)))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new([ring_ast[i], ring_ast[j], ring_cap[j], ring_cap[i]])
        
    w_tail = r_cap * 1.45
    h_tail_h = h_haut
    vs_tail = [bm.verts.new(monde(u_c + du, v_c + dv, h))
               for h in (h_cap_sommet, h_tail_h)
               for du in (-w_tail, w_tail)
               for dv in (-w_tail, w_tail)]
    for f in f_box:
        bm.faces.new([vs_tail[i] for i in f])
        
    return objet(nom, bm, mat)

for s in (-1, 1):
    creer_colonnette(f"Chap_Col_Portail_{s}", -0.13, s * 0.83, H_SOCLE, H_N_PORTE, r_fut=0.048, mat=M_PIERRE)

for s in (-1, 1):
    boite_uvh(f"Chap_Imposte_{s}", -0.24, 0.0, min(s*0.58, s*1.24), max(s*0.58, s*1.24), H_N_PORTE - 0.05, H_N_PORTE + 0.03, M_PIERRE)

prisme("Chap_Voussure_Int", profil_anneau(0.72, 0.60, H_N_PORTE), V, U, (0, 0), -0.08, 0.0, M_PIERRE)

def tore_plein_cintre(nom, u_c, r_axe, r_tore, h_naiss, n_arc=24, n_sec=12, mat=M_PIERRE):
    bm = bmesh.new()
    rings = []
    for i in range(n_arc + 1):
        theta = math.pi * i / n_arc
        ring = []
        for j in range(n_sec):
            phi = 2 * math.pi * j / n_sec
            uu = u_c + r_tore * math.sin(phi)
            rad_off = r_tore * math.cos(phi)
            vv = (r_axe + rad_off) * math.cos(theta)
            hh = h_naiss + (r_axe + rad_off) * math.sin(theta)
            ring.append(bm.verts.new(monde(uu, vv, hh)))
        rings.append(ring)
    for i in range(n_arc):
        for j in range(n_sec):
            nxt_j = (j + 1) % n_sec
            bm.faces.new([rings[i][j], rings[i][nxt_j], rings[i+1][nxt_j], rings[i+1][j]])
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    return objet(nom, bm, mat)

tore_plein_cintre("Chap_Voussure_Tore", -0.13, 0.83, 0.055, H_N_PORTE, n_arc=24, n_sec=12, mat=M_PIERRE)

prisme("Chap_Archivolte_Ext", profil_anneau(1.18, 0.94, H_N_PORTE), V, U, (0, 0), -0.22, -0.10, M_PIERRE)

bm_billettes = bmesh.new()
n_billettes = 22
r_bille = 1.18
for k in range(n_billettes + 1):
    th = math.pi * k / n_billettes
    cv = r_bille * math.cos(th)
    ch = H_N_PORTE + r_bille * math.sin(th)
    cu = -0.21
    sz = 0.038
    p_b0 = monde(cu - sz, cv - sz*math.sin(th), ch + sz*math.cos(th))
    p_b1 = monde(cu - sz, cv + sz*math.sin(th), ch - sz*math.cos(th))
    p_b2 = monde(cu + sz, cv + sz*math.sin(th), ch - sz*math.cos(th))
    p_b3 = monde(cu + sz, cv - sz*math.sin(th), ch + sz*math.cos(th))
    p_top = monde(cu - 0.03, cv + 0.035 * math.cos(th), ch + 0.035 * math.sin(th))
    vb = [bm_billettes.verts.new(p) for p in (p_b0, p_b1, p_b2, p_b3, p_top)]
    bm_billettes.faces.new([vb[0], vb[1], vb[2], vb[3]])
    bm_billettes.faces.new([vb[0], vb[1], vb[4]])
    bm_billettes.faces.new([vb[1], vb[2], vb[4]])
    bm_billettes.faces.new([vb[2], vb[3], vb[4]])
    bm_billettes.faces.new([vb[3], vb[0], vb[4]])
objet("Chap_Billettes_Archivolte", bm_billettes, M_PIERRE)

# ======================================================================================================
# 5. PORTE EN CHÊNE À DEUX VANTAUX AVEC FERRURES ET PENTURES ROMANES À VOLUTES
# ======================================================================================================
u_porte = 0.09
ep_porte = 0.045
for s, nom_v in [(-1, "Chap_Vantail_G"), (1, "Chap_Vantail_D")]:
    bm_v = bmesh.new()
    v_ext = s * 0.595
    v_int = s * 0.005
    n_arc_porte = 12
    pts_profil = []
    pts_profil.append((v_ext, H_SOCLE))
    pts_profil.append((v_ext, H_N_PORTE))
    for k in range(n_arc_porte + 1):
        t = k / n_arc_porte
        vv = v_ext + t * (v_int - v_ext)
        hh = H_N_PORTE + math.sqrt(max(0.0, 0.60**2 - vv**2))
        pts_profil.append((vv, hh))
    pts_profil.append((v_int, H_SOCLE))
    
    vs_face0 = [bm_v.verts.new(monde(u_porte, vp, hp)) for vp, hp in pts_profil]
    vs_face1 = [bm_v.verts.new(monde(u_porte + ep_porte, vp, hp)) for vp, hp in pts_profil]
    n_p = len(pts_profil)
    bm_v.faces.new(vs_face0[::-1])
    bm_v.faces.new(vs_face1)
    for i in range(n_p):
        j = (i + 1) % n_p
        bm_v.faces.new([vs_face0[i], vs_face0[j], vs_face1[j], vs_face1[i]])
    objet(nom_v, bm_v, M_CHENE)

boite_uvh("Chap_Porte_CouvreJoint", u_porte - 0.015, u_porte + ep_porte + 0.005, -0.025, 0.025, H_SOCLE, H_N_PORTE + 0.58, M_CHENE)

bm_pent = bmesh.new()
bm_clous = bmesh.new()

def ajouter_penture(bm_p, bm_c, s_side, h_axe):
    v_gond = s_side * 0.58
    v_bout = s_side * 0.08
    u_fer = u_porte - 0.012
    ep_fer = 0.012
    largeur_barre = 0.042
    
    v0, v1 = min(v_gond, v_bout), max(v_gond, v_bout)
    h0, h1 = h_axe - largeur_barre/2, h_axe + largeur_barre/2
    vs = [bm_p.verts.new(monde(u, v, h))
          for u in (u_fer, u_fer + ep_fer)
          for v in (v0, v1)
          for h in (h0, h1)]
    f_box = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0)]
    for f in f_box:
        bm_p.faces.new([vs[i] for i in f])
        
    for sens_volute in (-1, 1):
        v_centre_volute = s_side * 0.32
        r_volute = 0.11
        n_sp = 14
        arc_volute = []
        for i in range(n_sp + 1):
            ang = (math.pi if s_side < 0 else 0) + sens_volute * (math.pi * 1.35 * i / n_sp)
            vv = v_centre_volute + r_volute * math.cos(ang) * (1.0 - 0.35 * i / n_sp)
            hh = h_axe + sens_volute * (r_volute * math.sin(ang) * (1.0 - 0.35 * i / n_sp))
            arc_volute.append((vv, hh))
        for i in range(n_sp):
            p0, p1 = arc_volute[i], arc_volute[i+1]
            dv, dh = p1[0] - p0[0], p1[1] - p0[1]
            dist = math.hypot(dv, dh)
            if dist < 1e-4: continue
            nv, nh = -dh / dist * 0.018, dv / dist * 0.018
            v_poly = [
                bm_p.verts.new(monde(u_fer, p0[0] + nv, p0[1] + nh)),
                bm_p.verts.new(monde(u_fer, p1[0] + nv, p1[1] + nh)),
                bm_p.verts.new(monde(u_fer, p1[0] - nv, p1[1] - nh)),
                bm_p.verts.new(monde(u_fer, p0[0] - nv, p0[1] - nh)),
                bm_p.verts.new(monde(u_fer + ep_fer, p0[0] + nv, p0[1] + nh)),
                bm_p.verts.new(monde(u_fer + ep_fer, p1[0] + nv, p1[1] + nh)),
                bm_p.verts.new(monde(u_fer + ep_fer, p1[0] - nv, p1[1] - nh)),
                bm_p.verts.new(monde(u_fer + ep_fer, p0[0] - nv, p0[1] - nh))
            ]
            for f in f_box:
                bm_p.faces.new([v_poly[i] for i in f])
                
    pos_clous = [
        (s_side * 0.52, h_axe),
        (s_side * 0.42, h_axe),
        (s_side * 0.32, h_axe),
        (s_side * 0.22, h_axe),
        (s_side * 0.12, h_axe),
        (s_side * 0.32, h_axe + 0.10),
        (s_side * 0.32, h_axe - 0.10)
    ]
    sz_clou = 0.012
    for vc, hc in pos_clous:
        uc = u_fer - 0.006
        vb = [
            bm_c.verts.new(monde(u_fer, vc - sz_clou, hc - sz_clou)),
            bm_c.verts.new(monde(u_fer, vc + sz_clou, hc - sz_clou)),
            bm_c.verts.new(monde(u_fer, vc + sz_clou, hc + sz_clou)),
            bm_c.verts.new(monde(u_fer, vc - sz_clou, hc + sz_clou)),
            bm_c.verts.new(monde(uc, vc, hc))
        ]
        bm_c.faces.new([vb[0], vb[1], vb[2], vb[3]])
        bm_c.faces.new([vb[0], vb[1], vb[4]])
        bm_c.faces.new([vb[1], vb[2], vb[4]])
        bm_c.faces.new([vb[2], vb[3], vb[4]])
        bm_c.faces.new([vb[3], vb[0], vb[4]])

for s in (-1, 1):
    ajouter_penture(bm_pent, bm_clous, s, 123.50)
    ajouter_penture(bm_pent, bm_clous, s, 124.35)
    ajouter_penture(bm_pent, bm_clous, s, 125.10)

objet("Chap_Pentures_Fer", bm_pent, M_FER)
objet("Chap_Clous_Forges", bm_clous, M_FER)

bm_quincaill = bmesh.new()
u_heur = u_porte - 0.02
v_heur, h_heur = 0.12, 124.15
r_anneau = 0.045
r_sec_anneau = 0.009
n_a = 16
f_box = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0)]
for i in range(n_a):
    nxt_i = (i + 1) % n_a
    a0 = 2 * math.pi * i / n_a
    a1 = 2 * math.pi * nxt_i / n_a
    p0 = (u_heur, v_heur + r_anneau * math.cos(a0), h_heur + r_anneau * math.sin(a0))
    p1 = (u_heur, v_heur + r_anneau * math.cos(a1), h_heur + r_anneau * math.sin(a1))
    vs = [bm_quincaill.verts.new(monde(p[0] + du, p[1] + dv, p[2] + dh))
          for p in (p0, p1)
          for du in (-r_sec_anneau, r_sec_anneau)
          for dv, dh in ((-r_sec_anneau, 0), (r_sec_anneau, 0))]
    for f in f_box:
        bm_quincaill.faces.new([vs[i] for i in f])
objet("Chap_Heurtoir_Serrure", bm_quincaill, M_FER)

# ======================================================================================================
# 6. BAIES DE NEF ET ABSIDE (ENCADREMENTS MOULURÉS ET VITRAUX GÉOMÉTRIQUES AU PLOMB)
# ======================================================================================================
for s in (-1, 1):
    boite_uvh(f"Chap_Appui_F{s}", U_FEN - 0.42, U_FEN + 0.42,
              min(s * DEMI_L, s * (DEMI_L + 0.14)), max(s * DEMI_L, s * (DEMI_L + 0.14)), 125.30, 125.46, M_PIERRE)
    for du in (-0.35, 0.35):
        boite_uvh(f"Chap_Jamb_F{s}_{du:+.2f}", U_FEN + du - 0.08, U_FEN + du + 0.08,
                  min(s * DEMI_L, s * (DEMI_L + 0.08)), max(s * DEMI_L, s * (DEMI_L + 0.08)), 125.46, H_NAISS, M_PIERRE)
    prisme(f"Chap_Arc_F{s}", profil_anneau(0.48, 0.28, H_NAISS), U, V, (U_FEN, 0),
           s * DEMI_L, s * (DEMI_L + 0.09), M_PIERRE)

u_abside = L_NEF + R_ABS
boite_uvh("Chap_Appui_FA", u_abside, u_abside + 0.14, -0.42, 0.42, 125.30, 125.46, M_PIERRE)
prisme("Chap_Arc_FA", profil_anneau(0.48, 0.28, H_NAISS), V, U, (0, 0),
       u_abside - 0.02, u_abside + 0.09, M_PIERRE)

boite_uvh("Chap_Appui_FP", -0.14, 0.0, -0.32, 0.32, 126.62, 126.76, M_PIERRE)
prisme("Chap_Arc_FP", profil_anneau(0.40, 0.22, 127.55, 0.8), V, U, (0, 0), -0.09, 0.0, M_PIERRE)

def creer_vitrail(nom, pos_centre, dir_u, dir_v, larg, h0, h_naiss, sens_ext=1, mat_vitre=M_VITRE, mat_plomb=M_PLOMB):
    # Vitre de fond
    prisme(nom + "_Vitre", profil_arche(larg, h0, h_naiss), dir_u, dir_v, pos_centre, -0.015, 0.015, mat_vitre)
    bm_pl = bmesh.new()
    n_diags = 6
    pas_v = 0.14
    r_plomb = 0.006
    d_ext = sens_ext * 0.022
    # Barlotières horizontales en fer forgé
    barres_h = [h0 + 0.45, h0 + 0.95, h0 + 1.45]
    for bh in barres_h:
        if bh < h_naiss + larg/2:
            pt0 = monde(pos_centre[0] + dir_u[0] * (-larg/2) + dir_v[0] * d_ext,
                        pos_centre[1] + dir_u[1] * (-larg/2) + dir_v[1] * d_ext, bh)
            pt1 = monde(pos_centre[0] + dir_u[0] * (larg/2) + dir_v[0] * d_ext,
                        pos_centre[1] + dir_u[1] * (larg/2) + dir_v[1] * d_ext, bh)
            vs = [bm_pl.verts.new((p[0], p[1], p[2] + dh)) for p in (pt0, pt1) for dh in (-0.009, 0.009)]
            bm_pl.faces.new([vs[0], vs[1], vs[3], vs[2]])
    # Croisillons de plomb en losange sur la face extérieure du vitrail
    for k in range(-n_diags, n_diags + 1):
        for sens in (-1, 1):
            pts_los = []
            for t_step in range(12):
                t = t_step / 11.0
                hh = h0 + t * (h_naiss + larg/2 - h0)
                vv = sens * (hh - h0) * 0.6 + k * pas_v
                if abs(vv) <= larg/2 - 0.02:
                    if hh <= h_naiss or math.hypot(vv, hh - h_naiss) <= larg/2:
                        pts_los.append((vv, hh))
            if len(pts_los) >= 2:
                for idx in range(len(pts_los) - 1):
                    pa, pb = pts_los[idx], pts_los[idx+1]
                    pta = monde(pos_centre[0] + dir_u[0] * pa[0] + dir_v[0] * d_ext,
                                pos_centre[1] + dir_u[1] * pa[0] + dir_v[1] * d_ext, pa[1])
                    ptb = monde(pos_centre[0] + dir_u[0] * pb[0] + dir_v[0] * d_ext,
                                pos_centre[1] + dir_u[1] * pb[0] + dir_v[1] * d_ext, pb[1])
                    vs = [bm_pl.verts.new((p[0], p[1], p[2] + dh)) for p in (pta, ptb) for dh in (-r_plomb, r_plomb)]
                    bm_pl.faces.new([vs[0], vs[1], vs[3], vs[2]])
    objet(nom + "_Plombs", bm_pl, mat_plomb)

for s in (-1, 1):
    creer_vitrail(f"Chap_Vitrail_{s}", (U_FEN, s * (DEMI_L - 0.18)), U, V, L_FEN, H_APPUI, H_NAISS, sens_ext=s)
creer_vitrail("Chap_Vitrail_Abside", (u_abside - 0.18, 0), V, U, L_FEN, H_APPUI, H_NAISS, sens_ext=1)
creer_vitrail("Chap_Vitrail_Pignon", (0.15, 0), V, U, 0.45, 126.75, 127.55, sens_ext=-1)

# Colonnettes des arcatures aveugles de l'abside
for trav in range(3):
    for i in range(2):
        ang = -math.pi / 2 + trav * math.pi / 3 + math.pi / 3 * (0.36 + 0.28 * i)
        d = (math.cos(ang), math.sin(ang))
        uu = L_NEF + (R_ABS - 0.04) * d[0]
        vv = (R_ABS - 0.04) * d[1]
        creer_colonnette(f"Chap_Col_Arc_{trav}_{i}", uu, vv, H_SOCLE + 0.20, B1 - 0.40, r_fut=0.032, n_seg=10, mat=M_PIERRE)

# ======================================================================================================
# 7. CORNICHE À MODILLONS SOUS TOITURE (NEF ET ABSIDE)
# ======================================================================================================
# Tablette supérieure de corniche avec larmier saillant
ruban_cotes("Chap_Corniche_Tablette", 0.20, H_MUR - 0.16, H_MUR, M_PIERRE, u_debut=0.0)

bm_mod = bmesh.new()
h_mod_b = H_MUR - 0.45
h_mod_h = H_MUR - 0.16
w_mod = 0.14
sail_mod = 0.18

def ajouter_modillon(bm_m, pos_mur, dir_saillie, dir_largeur):
    n_pts_prof = 8
    prof_pts = []
    prof_pts.append((0.0, h_mod_h))
    prof_pts.append((sail_mod, h_mod_h))
    prof_pts.append((sail_mod, h_mod_h - 0.04))
    for k in range(1, n_pts_prof):
        t = k / n_pts_prof
        dd = sail_mod * ((1.0 - t) ** 1.8)
        hh = (h_mod_h - 0.04) - t * ((h_mod_h - 0.04) - h_mod_b)
        prof_pts.append((dd, hh))
    prof_pts.append((0.0, h_mod_b))
    
    s0 = [bm_m.verts.new(monde(pos_mur[0] + d * dir_saillie[0] - w_mod/2 * dir_largeur[0],
                               pos_mur[1] + d * dir_saillie[1] - w_mod/2 * dir_largeur[1], h))
          for d, h in prof_pts]
    s1 = [bm_m.verts.new(monde(pos_mur[0] + d * dir_saillie[0] + w_mod/2 * dir_largeur[0],
                               pos_mur[1] + d * dir_saillie[1] + w_mod/2 * dir_largeur[1], h))
          for d, h in prof_pts]
    np = len(prof_pts)
    bm_m.faces.new(s0[::-1])
    bm_m.faces.new(s1)
    for i in range(np):
        j = (i + 1) % np
        bm_m.faces.new([s0[i], s0[j], s1[j], s1[i]])

n_mod_nef = 17
for s in (-1, 1):
    for i in range(n_mod_nef):
        uu = 0.35 + i * (L_NEF - 0.70) / (n_mod_nef - 1)
        vv = s * DEMI_L
        ajouter_modillon(bm_mod, (uu, vv), (0, s), (1, 0))

n_mod_abs = 16
for i in range(n_mod_abs):
    ang = -math.pi/2 + math.pi * (i + 0.5) / n_mod_abs
    uu = L_NEF + R_ABS * math.cos(ang)
    vv = R_ABS * math.sin(ang)
    d_rad = (math.cos(ang), math.sin(ang))
    d_tan = (-math.sin(ang), math.cos(ang))
    ajouter_modillon(bm_mod, (uu, vv), d_rad, d_tan)

objet("Chap_Modillons", bm_mod, M_PIERRE)

LP, SAIL = 0.55, 0.08
for s in (-1, 1):
    prisme(f"Chap_Pil_C{s}", [(0, H_SOCLE), (LP, H_SOCLE), (LP, H_MUR), (0, H_MUR)], U, V, (0, 0),
           s * DEMI_L, s * (DEMI_L + SAIL), M_PIERRE)
    prisme(f"Chap_Pil_P{s}", [(s * DEMI_L, H_SOCLE), (s * (DEMI_L - LP), H_SOCLE), (s * (DEMI_L - LP), H_MUR), (s * DEMI_L, H_MUR)],
           V, U, (0, 0), -SAIL, 0.0, M_PIERRE)
    prisme(f"Chap_Pil_J{s}", [(L_NEF - LP, H_SOCLE), (L_NEF, H_SOCLE), (L_NEF, H_MUR), (L_NEF - LP, H_MUR)], U, V, (0, 0),
           s * DEMI_L, s * (DEMI_L + SAIL), M_PIERRE)
for ang in (-math.pi / 6, math.pi / 6):
    d = (math.cos(ang), math.sin(ang)); t = (-d[1], d[0])
    prisme(f"Chap_Lesene_{ang:+.2f}", [(-0.25, H_SOCLE), (0.25, H_SOCLE), (0.25, H_MUR), (-0.25, H_MUR)], t, d, (L_NEF, 0),
           R_ABS - 0.05, R_ABS + SAIL, M_PIERRE)

ruban_cotes("Chap_Bandeau_Bas", 0.06, B1 - 0.12, B1, M_PIERRE)
ruban_cotes("Chap_Bandeau_Haut", 0.06, B2 - 0.10, B2, M_PIERRE)

def h_toit(v):
    return H_FAITE - PENTE * abs(v)

def profil_chaperon():
    e = DEMI_L + 0.10
    return [(-e, h_toit(e) - 0.05), (0, H_FAITE - 0.05), (e, h_toit(e) - 0.05),
            (e, h_toit(e) + 0.16), (0, H_FAITE + 0.16), (-e, h_toit(e) + 0.16)]

prisme("Chap_Chaperon_Portail", profil_chaperon(), V, U, (0, 0), -0.08, 0.32, M_PIERRE)
prisme("Chap_Chaperon_Abside", profil_chaperon(), V, U, (0, 0), L_NEF - 0.32, L_NEF + 0.04, M_PIERRE)

# ======================================================================================================
# 8. COUVERTURES EN ARDOISE
# ======================================================================================================
for s in (-1, 1):
    e = DEMI_L + DEBORD
    prisme(f"Chap_Toit{s}", [(0, H_FAITE), (s * e, h_toit(e)), (s * e, h_toit(e) - EP_TOIT), (0, H_FAITE - EP_TOIT)],
           V, U, (0, 0), 0.0, L_NEF, M_ARDOISE)

pente_abs = (H_ABS_SOMMET - H_TOIT_MUR) / R_ABS
r_bord = R_ABS + DEBORD
bm_ta = bmesh.new()
haut = bm_ta.verts.new(monde(L_NEF, 0, H_ABS_SOMMET))
bas = bm_ta.verts.new(monde(L_NEF, 0, H_ABS_SOMMET - EP_TOIT))
n_abs_t = 24
anneau_h, anneau_b = [], []
for k in range(n_abs_t + 1):
    a = -math.pi / 2 + math.pi * k / n_abs_t
    uu, vv = L_NEF + r_bord * math.cos(a), r_bord * math.sin(a)
    anneau_h.append(bm_ta.verts.new(monde(uu, vv, H_ABS_SOMMET - pente_abs * r_bord)))
    anneau_b.append(bm_ta.verts.new(monde(uu, vv, H_ABS_SOMMET - pente_abs * r_bord - EP_TOIT)))
for k in range(n_abs_t):
    bm_ta.faces.new([haut, anneau_h[k], anneau_h[k + 1]])
    bm_ta.faces.new([bas, anneau_b[k + 1], anneau_b[k]])
    bm_ta.faces.new([anneau_h[k], anneau_b[k], anneau_b[k + 1], anneau_h[k + 1]])
bm_ta.faces.new([haut, bas, anneau_b[0], anneau_h[0]])
bm_ta.faces.new([haut, anneau_h[n_abs_t], anneau_b[n_abs_t], bas])
objet("Chap_Toit_Abside", bm_ta, M_ARDOISE)

# ======================================================================================================
# 9. CLOCHER-ARCADE AJOURÉ À 2 BAIES AVEC CLOCHE EN BRONZE BOLLÉE ET CROIX SOMMITALE
# ======================================================================================================
CU0, CU1, CV = 0.08, 0.90, 0.60
H_CL_BAS, H_CL_HAUT, H_FLECHE = 131.20, 133.45, 135.05
H_CL_SEUIL, H_CL_NAISS = 131.75, 132.85

clocher = prisme("Chap_Clocher", [(-CV, H_CL_BAS), (CV, H_CL_BAS), (CV, H_CL_HAUT), (-CV, H_CL_HAUT)],
                 V, U, (0, 0), CU0, CU1, M_PIERRE)
decouper(clocher, [
    prisme("c_clocher_g", profil_arche(0.36, H_CL_SEUIL, H_CL_NAISS), V, U, (0, -0.29), CU0 - 0.1, CU1 + 0.1, None),
    prisme("c_clocher_d", profil_arche(0.36, H_CL_SEUIL, H_CL_NAISS), V, U, (0, 0.29), CU0 - 0.1, CU1 + 0.1, None)
])

u_cl_mil = (CU0 + CU1) / 2
creer_colonnette("Chap_Col_Clocher", u_cl_mil, 0.0, H_CL_SEUIL, H_CL_NAISS, r_fut=0.045, n_seg=12, mat=M_PIERRE)

bm_cloche = bmesh.new()
u_cloche, v_cloche = u_cl_mil, -0.29
h_cl_pince = 132.05
profil_cloche = [
    (0.138, 0.00), (0.142, 0.02), (0.132, 0.05), (0.118, 0.10),
    (0.102, 0.18), (0.092, 0.26), (0.086, 0.34), (0.078, 0.40),
    (0.062, 0.44), (0.035, 0.47), (0.000, 0.49)
]
n_cl_seg = 16
rings_cloche = []
for rad, dh in profil_cloche:
    if rad > 1e-4:
        ring = [bm_cloche.verts.new(monde(u_cloche + rad * math.cos(2*math.pi*k/n_cl_seg),
                                          v_cloche + rad * math.sin(2*math.pi*k/n_cl_seg),
                                          h_cl_pince + dh)) for k in range(n_cl_seg)]
        rings_cloche.append(ring)
    else:
        v_sommet = bm_cloche.verts.new(monde(u_cloche, v_cloche, h_cl_pince + dh))
for i in range(len(rings_cloche) - 1):
    for j in range(n_cl_seg):
        nxt_j = (j + 1) % n_cl_seg
        bm_cloche.faces.new([rings_cloche[i][j], rings_cloche[i][nxt_j], rings_cloche[i+1][nxt_j], rings_cloche[i+1][j]])
for j in range(n_cl_seg):
    nxt_j = (j + 1) % n_cl_seg
    bm_cloche.faces.new([rings_cloche[-1][j], rings_cloche[-1][nxt_j], v_sommet])
v_batt_bas = bm_cloche.verts.new(monde(u_cloche, v_cloche, h_cl_pince - 0.06))
for j in range(n_cl_seg):
    nxt_j = (j + 1) % n_cl_seg
    bm_cloche.faces.new([rings_cloche[0][nxt_j], rings_cloche[0][j], v_batt_bas])
objet("Chap_Cloche_Bollee", bm_cloche, M_BRONZE)

boite_uvh("Chap_Joug_Bois", u_cl_mil - 0.08, u_cl_mil + 0.08, -0.46, -0.12, 132.50, 132.72, M_CHENE)
boite_uvh("Chap_Joug_Fer_1", u_cl_mil - 0.09, u_cl_mil + 0.09, -0.34, -0.31, 132.48, 132.74, M_FER)
boite_uvh("Chap_Joug_Fer_2", u_cl_mil - 0.09, u_cl_mil + 0.09, -0.27, -0.24, 132.48, 132.74, M_FER)
boite_uvh("Chap_Joug_Axe", u_cl_mil - 0.02, u_cl_mil + 0.02, -0.48, -0.10, 132.58, 132.64, M_FER)

prisme("Chap_Clocher_Corniche", [(-CV - 0.08, H_CL_HAUT), (CV + 0.08, H_CL_HAUT),
                                (CV + 0.08, H_CL_HAUT + 0.15), (-CV - 0.08, H_CL_HAUT + 0.15)],
       V, U, (0, 0), CU0 - 0.08, CU1 + 0.08, M_PIERRE)

bm_fl = bmesh.new()
h_fl_bas = H_CL_HAUT + 0.15
base_fl = [bm_fl.verts.new(monde(u, v, h_fl_bas)) for u, v in [(CU0, -CV), (CU1, -CV), (CU1, CV), (CU0, CV)]]
pointe_fl = bm_fl.verts.new(monde(u_cl_mil, 0, H_FLECHE))
bm_fl.faces.new(base_fl[::-1])
for k in range(4):
    bm_fl.faces.new([base_fl[k], base_fl[(k + 1) % 4], pointe_fl])
objet("Chap_Fleche", bm_fl, M_PIERRE)

h_cr_base = H_FLECHE
h_cr_sommet = H_FLECHE + 0.65
h_bras = H_FLECHE + 0.42
w_bras = 0.36
ep_cr = 0.07
larg_cr = 0.08
boite_uvh("Chap_Croix_Vertical", u_cl_mil - ep_cr/2, u_cl_mil + ep_cr/2, -larg_cr/2, larg_cr/2, h_cr_base, h_cr_sommet, M_PIERRE)
boite_uvh("Chap_Croix_Bras", u_cl_mil - ep_cr/2, u_cl_mil + ep_cr/2, -w_bras/2, w_bras/2, h_bras - larg_cr/2, h_bras + larg_cr/2, M_PIERRE)

# ======================================================================================================
# 10. EXPORT GLB ET RENDUS D'ÉLÉVATIONS
# ======================================================================================================
print("Origine (x, z) du repère :", round(OX, 2), round(OZ, 2))
if CUIRE:
    os.makedirs(os.path.dirname(CUIRE), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=CUIRE, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT')
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")

# Nappe de terrain Blender : ajoutée APRÈS l'export GLB, uniquement pour les élévations/vues de contrôle
# (dans la maquette 3D et le jeu kart, le terrain LiDAR réel existe déjà).
bm_ter = bmesh.new()
u_steps, v_steps = 16, 10
u_min, u_max, v_min, v_max = -3.5, 12.8, -5.0, 5.0
grid_verts = [[bm_ter.verts.new(monde(u_min + (u_max - u_min) * (i / u_steps),
                                      v_min + (v_max - v_min) * (j / v_steps),
                                      alt_sol(u_min + (u_max - u_min) * (i / u_steps),
                                              v_min + (v_max - v_min) * (j / v_steps))))
               for j in range(v_steps + 1)] for i in range(u_steps + 1)]
for i in range(u_steps):
    for j in range(v_steps):
        bm_ter.faces.new([grid_verts[i][j], grid_verts[i+1][j], grid_verts[i+1][j+1], grid_verts[i][j+1]])
objet("Chap_Terrain", bm_ter, M_TERRAIN)

U_MIL = 5.2
if ELEVATIONS:
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(134)
    ls = fs.linesets.new("TraitsChap")
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.linestyle.color = (0.18, 0.17, 0.16)
    ls.linestyle.thickness = 1.3
    world = bpy.data.worlds.new("FondPapierChap")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    sun = bpy.data.objects.new("SoleilChap", bpy.data.lights.new("SoleilChap", type='SUN'))
    sun.data.energy = 2.2
    sun.data.use_shadow = False
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(20))

    PPM, Z_C, HAUT_M = 50, 128.5, 17.5
    meta = {}

    def ortho(nom, pos_uv, larg):
        cam = bpy.data.objects.new(nom, bpy.data.cameras.new(nom))
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = larg
        cam.data.clip_end = 100
        scene.collection.objects.link(cam)
        p, c = Vector(monde(pos_uv[0], pos_uv[1], Z_C)), Vector(monde(U_MIL, 0, Z_C))
        cam.location = p
        cam.rotation_euler = (c - p).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = int(larg * PPM), int(HAUT_M * PPM)
        scene.render.filepath = os.path.join(SORTIE, nom + ".png")
        bpy.ops.render.render(write_still=True)
        meta[nom] = {"elevation": 0, "largeur": int(larg * PPM), "hauteur": int(HAUT_M * PPM), "ppm": PPM, "alt0": Z_C}

    ortho("chap-elevation-portail", (-30, 0), 12.0)
    ortho("chap-elevation-abside", (40, 0), 12.0)
    ortho("chap-elevation-cote-1", (U_MIL, -30), 16.0)
    ortho("chap-elevation-cote-2", (U_MIL, 30), 16.0)
    with open(os.path.join(SORTIE, "chap-elevations.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
else:
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x, scene.render.resolution_y = 1200, 900
    vues = [
        ("chap-portail", (-11.0, 1.5, 123.6), (2.0, 0.0, 128.5)),
        ("chap-portail-biais", (-7.0, -8.0, 123.4), (3.5, 0.0, 127.5)),
        ("chap-abside-douve", (17.0, 9.0, 122.0), (6.0, 0.0, 127.5)),
        ("chap-cote", (4.0, 14.0, 123.5), (4.5, 0.0, 127.5)),
    ]
    for nom, p, c in vues:
        cam = bpy.data.objects.new(nom, bpy.data.cameras.new(nom))
        cam.data.lens = 30
        scene.collection.objects.link(cam)
        pp, cc = Vector(monde(*p)), Vector(monde(*c))
        cam.location = pp
        cam.rotation_euler = (cc - pp).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam
        scene.render.filepath = os.path.join(SORTIE, nom + ".png")
        bpy.ops.render.render(write_still=True)
