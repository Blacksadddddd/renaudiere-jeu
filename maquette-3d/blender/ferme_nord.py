# -*- coding: utf-8 -*-
"""
Construction procédurale des bâtiments agricoles voisins visibles sur les photos drone (La Renaudière) :
- Ferme au nord de la Basse Cour :
  - bat[9]  : corps de ferme blanc/crème à toit de tuiles terre cuite (2 pans)
  - bat[54] : grande grange ocre à toit d'ardoise à 4 pans (croupes)
  - bat[29] & bat[22] : hangar agricole au toit de tôle bleu + annexe
  - bat[28] : grande grange agricole en L à toit gris/ardoise et appentis gris clair
  - bat[53] : petit bâtiment en pierre à toit gris au coin du chemin
- Champ à l'est du potager :
  - bat[55] : grange isolée en pierre / moellons à toit de vieilles tuiles brunes
- Abords Maison de la Grille :
  - bat[62] : petit abri en bois/pierre à toit sombre

Sources : `avion-2017-D170159-domaine-vue-large.jpg`, `drone-2017-IMG0184-batiments-au-nord.jpg`,
          `drone-2017-IMG0179-basse-cour-potager-piscine.jpg`, BD TOPO + LiDAR HD IGN.

Usage :
  blender --background --python maquette-3d/blender/ferme_nord.py -- --cuire maquette-3d/blender/ferme-nord.glb
"""

import bpy
import bmesh
import math
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CUIRE = os.path.abspath(argv[argv.index("--cuire") + 1]) if "--cuire" in argv else None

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

M_BLANC      = mat_uni("FN_Blanc",      (0.84, 0.81, 0.74), 0.90)  # enduit clair corps de ferme bat[9]
M_OCRE       = mat_uni("FN_Ocre",       (0.74, 0.63, 0.45), 0.90)  # enduit ocre grange bat[54]
M_PIERRE     = mat_uni("FN_Pierre",     (0.56, 0.50, 0.42), 0.92)  # pierre / moellons
M_BOIS       = mat_uni("FN_Bois",       (0.30, 0.22, 0.15), 0.88)  # bois sombre (portes, abri)
M_TUILE      = mat_uni("FN_Tuile",      (0.66, 0.34, 0.20), 0.84)  # tuiles terre cuite bat[9]
M_TUILE_BRUN = mat_uni("FN_TuileBrun",  (0.42, 0.27, 0.21), 0.88)  # vieilles tuiles brunes bat[55]
M_ARDOISE    = mat_uni("FN_Ardoise",    (0.24, 0.27, 0.31), 0.62)  # ardoise bat[54], bat[28]
M_TOLE_BLEU  = mat_uni("FN_ToleBleu",   (0.18, 0.34, 0.56), 0.55, 0.30)  # tôle bleue hangar bat[29]
M_TOLE_GRIS  = mat_uni("FN_ToleGris",   (0.52, 0.54, 0.56), 0.65, 0.25)  # tôle grise claire appentis
M_OMBRE      = mat_uni("FN_Ombre",      (0.10, 0.10, 0.11), 0.96)

def creer_objet(nom, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nom, me)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def appliquer_uv_monde(bm):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.7:
            for lp in f.loops: lp[uv].uv = (lp.vert.co.x, lp.vert.co.y)
        else:
            tx, ty = -n.y, n.x; tl = math.hypot(tx, ty) or 1.0; tx /= tl; ty /= tl
            for lp in f.loops: lp[uv].uv = (lp.vert.co.x * tx + lp.vert.co.y * ty, lp.vert.co.z)

def batiment_rect(nom, cx, cy, ang_deg, long_u, larg_v, z_sol, h_gout, h_fait, mat_mur, mat_toit, croupe=False, ouvert_sud=False, fenetres=0):
    """Construit un bâtiment rectangulaire orienté (2 pans ou 4 pans croupe) avec UV métriques."""
    rad = math.radians(ang_deg)
    ux, uy = math.cos(rad), math.sin(rad)
    vx, vy = -uy, ux
    def pt(u, v, z): return (cx + u * ux + v * vx, cy + u * uy + v * vy, z)
    hu, hv = long_u / 2.0, larg_v / 2.0
    z0 = z_sol - 1.5
    zg = z_sol + h_gout
    zf = z_sol + h_fait

    # Murs
    bm_m = bmesh.new()
    if croupe:
        pts = [pt(-hu,-hv,z0), pt(hu,-hv,z0), pt(hu,hv,z0), pt(-hu,hv,z0),
               pt(-hu,-hv,zg), pt(hu,-hv,zg), pt(hu,hv,zg), pt(-hu,hv,zg)]
        vs = [bm_m.verts.new(p) for p in pts]
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            bm_m.faces.new([vs[i] for i in f])
    else:
        prof = [(-hv, z0), (hv, z0), (hv, zg), (0.0, zf - 0.1), (-hv, zg)]
        s0 = [bm_m.verts.new(pt(-hu, v, z)) for v, z in prof]
        s1 = [bm_m.verts.new(pt( hu, v, z)) for v, z in prof]
        bm_m.faces.new(s0[::-1]); bm_m.faces.new(s1)
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            if ouvert_sud and i == 4:
                continue  # face sud ouverte (hangar)
            bm_m.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    appliquer_uv_monde(bm_m)
    creer_objet(f"{nom}_Murs", bm_m, mat_mur)

    # Toiture
    bm_t = bmesh.new()
    deb = 0.28
    if croupe:
        ru = max(0.2, hu - hv * 0.72)
        b = [bm_t.verts.new(pt(u, v, zg - 0.12)) for u, v in [(-hu-deb,-hv-deb),(hu+deb,-hv-deb),(hu+deb,hv+deb),(-hu-deb,hv+deb)]]
        t = [bm_t.verts.new(pt(u, v, zg + 0.02)) for u, v in [(-hu-deb,-hv-deb),(hu+deb,-hv-deb),(hu+deb,hv+deb),(-hu-deb,hv+deb)]]
        f0 = bm_t.verts.new(pt(-ru, 0.0, zf))
        f1 = bm_t.verts.new(pt( ru, 0.0, zf))
        bm_t.faces.new([b[0], b[3], b[2], b[1]])
        for i in range(4):
            j = (i + 1) % 4
            bm_t.faces.new([b[i], b[j], t[j], t[i]])
        bm_t.faces.new([t[0], t[1], f1, f0])
        bm_t.faces.new([t[2], t[3], f0, f1])
        bm_t.faces.new([t[1], t[2], f1])
        bm_t.faces.new([t[3], t[0], f0])
    else:
        prof_t = [(-hv-deb, zg-0.18), (0.0, zf-0.12), (hv+deb, zg-0.18),
                  (hv+deb, zg-0.04), (0.0, zf+0.02), (-hv-deb, zg-0.04)]
        s0 = [bm_t.verts.new(pt(-hu-deb, v, z)) for v, z in prof_t]
        s1 = [bm_t.verts.new(pt( hu+deb, v, z)) for v, z in prof_t]
        bm_t.faces.new(s0[::-1]); bm_t.faces.new(s1)
        for i in range(len(prof_t)):
            j = (i + 1) % len(prof_t)
            bm_t.faces.new([s0[i], s0[j], s1[j], s1[i]])
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    appliquer_uv_monde(bm_t)
    creer_objet(f"{nom}_Toit", bm_t, mat_toit)

    # Baies simples sur les façades longues si demandé
    if fenetres > 0:
        bm_f = bmesh.new()
        for k in range(fenetres):
            uk = -hu * 0.72 + (1.44 * hu) * (k / max(1, fenetres - 1)) if fenetres > 1 else 0.0
            for sv in (-1, 1):
                v0 = sv * hv - (0.02 if sv > 0 else 0.06)
                v1 = sv * hv + (0.06 if sv > 0 else 0.02)
                for zb, zh in [(z_sol + 1.0, z_sol + 2.4)]:
                    pts = [pt(uk-0.55,v0,zb), pt(uk+0.55,v0,zb), pt(uk+0.55,v1,zb), pt(uk-0.55,v1,zb),
                           pt(uk-0.55,v0,zh), pt(uk+0.55,v0,zh), pt(uk+0.55,v1,zh), pt(uk-0.55,v1,zh)]
                    vs = [bm_f.verts.new(p) for p in pts]
                    for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
                        bm_f.faces.new([vs[i] for i in f])
        creer_objet(f"{nom}_Baies", bm_f, M_OMBRE)

# 1. bat[9] : Corps de ferme blanc/crème à 3 nefs/pignons accolés (faîtages E-O parallèles, photo ferme-nord-zoom)
# Axe N-S du corps de ferme : 99.5° -> faîtages perpendiculaires à +9.5° (3 travées de ~8,3 m côte à côte)
_rad9 = math.radians(99.5)
_dx9, _dy9 = math.cos(_rad9), math.sin(_rad9)
for nom_t, offset_ns, lg_ew, larg_ns, hg, hf in [
    ("FN_CorpsFerme_Sud",    -8.3, 10.6, 8.2, 4.8, 8.3),   # travée sud légèrement plus basse (photo)
    ("FN_CorpsFerme_Milieu",  0.0, 10.6, 8.4, 5.5, 9.5),   # travée centrale haute
    ("FN_CorpsFerme_Nord",   +8.3, 10.6, 8.4, 5.5, 9.5),   # travée nord haute
]:
    batiment_rect(nom_t, 9.60 + offset_ns * _dx9, 138.00 + offset_ns * _dy9, 9.5, lg_ew, larg_ns, 123.39, hg, hf, M_BLANC, M_TUILE, croupe=False, fenetres=2)

# 2. bat[54] : Grande grange ocre à toit d'ardoise à 4 pans (5.94, 175.50), axe ~72°
batiment_rect("FN_GrangeArdoise", 7.80, 174.50, 72.0, 21.8, 14.2, 122.41, 4.4, 9.8, M_OCRE, M_ARDOISE, croupe=True, fenetres=3)

# 3. bat[29] + bat[22] : Hangar agricole au toit bleu (-16.0, 187.0) + annexe grise (-6.6, 188.7)
batiment_rect("FN_HangarBleu", -17.30, 185.80, -14.2, 16.4, 12.2, 123.01, 4.5, 6.5, M_PIERRE, M_TOLE_BLEU, croupe=False, ouvert_sud=True)
batiment_rect("FN_AnnexeBleu",  -6.50, 187.20, -14.2,  5.5, 10.2, 122.46, 4.0, 5.2, M_PIERRE, M_TOLE_GRIS, croupe=False)

# 4. bat[28] : Grande grange agricole en L côté est (36.6, 129.8), toit gris/ardoise + appentis gris clair
batiment_rect("FN_GrangeEst_Nord", 38.20, 139.00, 98.0, 22.8, 12.8, 121.31, 4.6, 7.5, M_PIERRE, M_ARDOISE, croupe=False, fenetres=3)
batiment_rect("FN_GrangeEst_Sud",  34.50, 120.20, 98.0, 16.2, 16.0, 121.31, 4.0, 6.2, M_PIERRE, M_TOLE_GRIS, croupe=False)

# 5. bat[53] : Petit bâtiment en pierre au coin du chemin (-41.23, 198.46)
batiment_rect("FN_PetitBatNord", -41.80, 198.80, -13.0, 5.2, 4.8, 123.90, 4.2, 5.6, M_PIERRE, M_TOLE_GRIS, croupe=False)

# 6. bat[55] : Petite grange isolée dans le champ à l'est du potager (243.7, 190.1)
batiment_rect("FN_GrangeChampEst", 241.50, 189.20, 69.5, 22.0, 9.2, 103.16, 3.5, 7.3, M_PIERRE, M_TUILE_BRUN, croupe=False, fenetres=2)

# 7. bat[62] : Petit abri près de la Maison de la Grille (-244.16, 82.15)
batiment_rect("FN_AbriGrille", -244.20, 82.15, 84.0, 10.6, 3.1, 127.50, 3.0, 4.5, M_BOIS, M_ARDOISE, croupe=False)

if CUIRE:
    os.makedirs(os.path.dirname(CUIRE), exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=CUIRE, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_materials='EXPORT')
    print(f"GLB exporté : {CUIRE} ({os.path.getsize(CUIRE)} octets)")
