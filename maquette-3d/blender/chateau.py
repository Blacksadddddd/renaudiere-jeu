"""Le château construit dans Blender par script : les quatre côtés, comme maquette-3d/chateau.js.

Positions en mètres : x vers l'est, z vers le sud, altitude. Dans Blender : X = x, Y = -z, Z = altitude,
ce qui redonne les bons axes à l'export glTF.

Usage (Blender 5.2) :
    blender --background --python maquette-3d/blender/chateau.py -- <dossier des images> [--cuire <fichier.glb>]
Sans --cuire : rend des vues de contrôle. Avec --cuire : cuit les matières et exporte pour le navigateur.
Avec --volumes : couleurs unies, sans matières procédurales ni cuisson. Les vues de contrôle sortent en
quelques secondes (moteur Workbench) et l'export pour le navigateur en moins d'une minute. C'est le mode
de travail pour itérer sur les formes ; on ne cuit les matières qu'une fois les volumes validés.
"""
import base64, json, math, os, re, sys
import bpy, bmesh
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SORTIE = os.path.abspath(args[0] if args else '.')        # Blender résout les chemins relatifs depuis son propre dossier
GLB = args[args.index('--cuire') + 1] if '--cuire' in args else None
VOLUMES = '--volumes' in args
ELEVATIONS = '--elevations' in args     # élévations « papier » orthographiques, voir plus bas
PHOTOS = args[args.index('--photos') + 1] if '--photos' in args else None   # vues calées sur des photos (outils/caler_photo.py)
ELEVATIONS = ELEVATIONS or bool(PHOTOS)
GEOMETRIE = '--geometrie' in args       # écrit murs-geometrie.json (murs et baies) pour outils/dessin_murs.py, puis s'arrête
VOLUMES = ('--volumes' in args) or (ELEVATIONS and not GLB)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# Calage : le contour IGN du château, d'où viennent les mesures ci-dessous, est décalé d'environ
# 1,1 m vers l'ouest et 1,0 m vers le sud par rapport au LiDAR (et donc au terrain, aux arbres et à la
# photo aérienne). On garde les mesures telles quelles et on déplace tout le château d'un bloc.
# Remis à zéro avant le décor (sol, gravier, ifs), qui est déjà dans le repère du LiDAR.
D0 = (1.1, -1.0)
DECALAGE = list(D0)


def V3(x, z, alt):
    return Vector((x + DECALAGE[0], -(z + DECALAGE[1]), alt))


# --- Mesures (voir chateau.js) ----------------------------------------------------------------
# Sommets des tours, de la tour d'escalier et faîtage : LiDAR, tous points sauf sol (plan-masse/hauteurs-tours-lidar.csv)
# Plan et hauteurs refaits le 9 nov. 2026 sur le nuage dense de la vidéo de drone Route 72 (COLMAP, 8,1 millions de points,
# recalé sur le LiDAR ; scripts dans prive/drone/test1/calage/) : murs ajustés face par face, pans de toit ajustés par plans.
# Le contour IGN suivait le bord des toits : le corps ne fait que 7,7 m de profondeur (et non 9,9 m), le pavillon 8,6 m
# du nord au sud ; tout le château tourne de -1,4° par rapport au contour IGN (le LiDAR donne la même orientation des pans).
# Murs non vus par le drone (ouest du corps, ouest du pavillon, nord de la tour d'escalier) : gardés, remis d'équerre.
A, B, C, D = (-13.47, -1.82), (9.03, -5.59), (10.22, 2.04), (-11.91, 5.75)
PV = [(8.62, -8.27), (18.26, -9.77), (19.57, -1.28), (9.93, 0.22)]
# Égouts au nu du mur (pans ajustés) : sud 130,75 m, nord 131,3 m (le faîtage est un peu plus près du nord) ;
# faîtage 136,0 m (mesuré le long de l'axe) ; pentes 52-53° comme mesuré (au lieu de 48°)
# 10 nov. 2026 : faîtage remonté de 136,0 à 136,35 m. Le LiDAR donne 136,3 à 136,4 m sur toute la longueur, hors cheminées
# (maxima par tranche d'un mètre) ; le nuage du drone est trop bruité à cet endroit. Accord de Hugues.
GOUT, GOUT_N, FAITE, BAS = 130.75, 131.3, 136.35, 118.6
# 12 nov. 2026 : toits remesurés dans le nuage Route 72 et le LiDAR (plans ajustés pan par pan, coupes au droit des murs).
# Pentes et égout nord au nu du mur confirmés (53,5° ; 131,3 m) ; le pan sud coupe le mur à 130,5 m (et non 130,75 m).
# Surtout, le toit déborde d'environ 0,4 m au-delà du mur et son bord bas est vers 130,4 m au nord et 130,3 m au sud
# (la maquette s'arrêtait au mur, à 131,3 m au nord) : c'est le « toit principal descend plus bas » de Hugues (photo nord
# lointaine, où le bas du toit se lit vers 130,5 m). La corniche passe sous ce bord.
GOUT = 130.55
# 19 nov. 2026 : le débord nord (GOUT_N=131,30 -> BORD_N=130,40 sur 0,40 m) avait une pente de 66° contre 54,5° pour
# le grand pan, créant une cassure nette entre les lucarnes. On calcule le bord bas dans le prolongement exact du plan
# du versant (pente nord ~54,5° -> chute 0,56 m sur 0,40 m -> BORD_N = 130,74 m ; côté sud ~53,5° -> 0,54 m -> 130,21 m).
_prof_n = 7.72 * 0.462                            # distance horizontale mur nord -> faîtage (~3,57 m)
_prof_s = 7.72 * (1.0 - 0.462)                    # distance horizontale mur sud  -> faîtage (~4,15 m)
DEB_C = 0.4
BORD_N = round(GOUT_N - DEB_C * (FAITE - GOUT_N) / _prof_n, 2)
BORD_S = round(GOUT - DEB_C * (FAITE - GOUT) / _prof_s, 2)
CORN_N, CORN_S = BORD_N - 0.2, BORD_S - 0.2
# Pavillon : égout 133,0 m au drone (pans nord, est, sud : 133,3 / 133,0 / 132,8 m), sommet 141,0 m ; pentes 60-62°, croupe est 70°.
# 11 nov. 2026 : égout baissé à 132,85 m et croupe est ramenée à 64,6°, suite à la remarque de Hugues (« le pavillon a un
# angle différent et son toit descend plus bas », photo nord lointaine). Valeurs non mesurées : à vérifier.
PV_GOUT, PV_SOMMET = 132.85, 141.0
PV_SOMMET = 141.3    # 13 nov. 2026 : faîtage LiDAR hors épis 141,2-141,4 m ; photo de l'étang calée : ~0,3 m au-dessus de 141,0
# 12 nov. 2026 (nuage Route 72 + LiDAR) : pentes confirmées (nord et sud 61,6°, croupe est ~66°), mais le toit déborde de
# ~0,45 m et son bord bas est à 132,6 m au nord et à l'est, 132,5 m au sud ; le pan sud coupe le mur ~0,5 m plus bas que
# le nord (132,6 contre 133,1-133,2 m) : le faîtage n'est pas centré, il est ~0,15 m plus au nord. PV_GOUT reste le haut
# des murs (caché sous le débord) ; la corniche descend sous le bord du toit.
PV_BORD_N, PV_BORD_S, PV_DEB, PV_FAITE_NORD = 132.6, 132.5, 0.45, 0.15
PV_CORN_N, PV_CORN_S = PV_BORD_N - 0.2, PV_BORD_S - 0.2
# Les deux tours rondes ont exactement la même hauteur et le même toit (Hugues, 7 nov. 2026). Corniche 134 m
# (photo ouest, bandeau à 130,85 m) ; flèche plus pointue : base au nu du mur, sommet 139,6 m lu sur la photo
# ouest (le LiDAR donne au moins 139,0 et 138,8 m : il rate la pointe)
# Centres alignés sur une même perpendiculaire aux façades nord et sud (Hugues, 7 nov. 2026) : position le long des
# façades commune (-15,05 m, moyenne des deux tours) ; position nord-sud de chacune = moyenne contour IGN et sommet LiDAR
# 9 nov. 2026 (nuage dense) : tour sud-ouest mesurée (centre, rayon 2,49 m) ; nord-ouest, mal vue, sur la même perpendiculaire
# aux façades ; les deux centres sont à ~0,43 m en dehors des façades nord et sud
TOUR = dict(x=-15.65, z=-1.89, r=2.49, gout=134.0, sommet=139.6)
# Tour sud-ouest : centre déplacé de (-15,5 ; 6,1) à (-14,1 ; 6,2) le 7 nov. 2026. Le contour IGN (arc de la tour)
# et le sommet LiDAR la placent tous deux sur l'angle sud-ouest du corps, comme la tour nord-ouest sur l'angle nord-ouest
TOUR_SO = dict(x=-14.24, z=6.56, r=2.49, gout=134.0, sommet=139.6)
# 13 nov. 2026 : pointes des deux tours rondes à 139,0 m (au lieu de 139,6 m). Photos calées (toit de la Basse Cour :
# nord-ouest ~138,9 m ; étang : sud-ouest ~138,9-139,0 m) et LiDAR (139,0 et 138,8 m) concordent.
TOUR['sommet'] = TOUR_SO['sommet'] = 139.0
# 13 nov. 2026 (Hugues : « la corniche et donc le toit des tours rondes tombent beaucoup plus bas ») : trois photos calées
# concordent. Prairie sud (chateau-sud-depuis-prairie.jpg) : corniche de la tour sud-ouest ~132,3-133,1 m, cordon ~130,0 m ;
# contre-plongée sud-ouest et vue 2023 (tour nord-ouest) : corniche 132,5-133,3 m, cordon 130,1-130,6 m. Égout des cônes
# descendu de 134,0 à 133,0 m (cône plus haut et plus raide, pointe inchangée), cordon 130,1-130,3 m (au lieu de
# 130,85-131,05), baies du 2e étage posées sur le cordon (-0,75 m), baies du 1er étage -0,5 m (photos : 0,3 à 0,7 m).
TOUR['gout'] = TOUR_SO['gout'] = 133.0
TR_CORDON = 2.9                                  # bas du cordon sous l'égout (cordon de 0,2 m)
TR_R2, TR_R1 = 131.1, 127.95                     # centres des baies du 2e et du 1er étage des tours rondes
# Tour octogonale, recalée sur les photos le 8 nov. 2026 (2e passe). La photo au sol 2026-hugues-escalier-corps-octogonale-sud
# montre le pan biseauté Sud-Ouest (à fausse meurtrière) partant juste au nu de la façade sud du corps (descente d'eau) et
# aucun pan Ouest visible : la tour ne ressort donc que d'environ 1,6 m devant la façade, pas jusqu'à la tour d'escalier
# (4,8 m). Le LiDAR dit la même chose : sommet à 24,4 m le long de la façade et 0,7 m derrière elle, bord du toit à ~2,5 m
# du sommet. Rayon 2,6 m (4,80 m entre faces ; photo sud d'hiver ~4,6-4,7 m, LiDAR ~4,4-5 m) ; elle s'appuie sur le pavillon.
# Corniche 134,0 m (LiDAR : bord du toit vers 133,9 m ; photo au sol : mâchicoulis au-dessus de la corniche du corps).
# Corniche ramenée à 133,5 m le 9 nov. 2026 (Hugues : tour octogonale et tour d'escalier à la même hauteur ; LiDAR, bords de
# toit vers 133,9 et 133,0 m ; photo d'hiver et photo sud lointaine : corniches à la même hauteur). Pointe du toit 140,0 m :
# le point LiDAR le plus haut (141,3 m) touche l'épi de zinc ; la pente du toit mesurée au LiDAR s'arrête vers 140,0 m, et la
# photo lointaine met le haut du toit environ 0,6 m au-dessus du faîtage de la tour d'escalier (139,4 m). Épi jusqu'à 141,4 m.
# 9 nov. 2026 (nuage dense) : faces sud et est mesurées, rayon gardé (4,80 m entre faces) -> centre déplacé de (12,22 ; 2,01)
TOUR_OC = dict(x=12.32, z=2.35, r=2.6, gout=133.5, sommet=140.0)
# 13 nov. 2026 (photo de l'étang recadrée, calée ; outils/caler_photo.py, 36 px/m) : la tour est plus large (~5,1 m entre faces au lieu de 4,8 m),
# Hugues aussi. Rayon 2,75 m ; centre déplacé de 0,14 m vers l'ouest et vers le nord pour garder en place les faces sud et est
# mesurées dans le nuage du drone (la tour grandit vers l'ouest, et vers le nord dans le pavillon).
TOUR_OC = dict(x=12.32 - 0.14, z=2.35 - 0.14, r=2.75, gout=133.5, sommet=140.0)
# Niveaux communs (Hugues, 8 nov. 2026 : « les étages du pavillon, de la tour octogonale et du reste du château sont au
# même niveau »). Référence : la façade nord du corps (la mieux relevée). Altitude du HAUT de la baie (linteau) par étage ;
# chaque baie garde sa hauteur relevée sur photo et s'accroche à ce linteau.
#   sous-sol 122,25 (fenêtre basse nord du pavillon, Commentaire 5) ; RDC 126,7 ; R+1 130,3 ; R+2 132,6 (pavillon, tour oct.)
LINTEAU = dict(ss=122.25, rdc=126.7, r1=130.3, r2=132.6)
# 12 nov. 2026 : niveaux descendus de 0,45 m (sauf le sous-sol, relevé à part). Le linteau du 1er étage (130,3 m) avait
# servi à caler la photo de face nord, sans mesure. Mesures : nuage Route 72, creux des baies du sud (haut des baies du
# 1er étage vers 129,6 m, du RDC vers 125,9-126,4 m, du R+2 du pavillon vers 132,0 m) ; photo nord lointaine calée sur le
# bord du toit mesuré (130,4 m) : haut des baies du 1er étage ~0,5 m sous ce bord, soit ~129,9 m.
LINTEAU = dict(ss=122.25, rdc=126.25, r1=129.85, r2=132.15)
BANDEAU_R2 = 130.85                     # bandeau entre R+1 et R+2 (même altitude que celui des tours rondes)


def niv(etage, h):
    """Altitude du centre d'une baie de hauteur h dont le linteau est au niveau commun de l'étage."""
    return LINTEAU[etage] - h / 2
# Tour d'escalier (nuage dense, 9 nov. 2026) : faces sud et est mesurées, parallèles au corps (la maquette la tournait de ~5°) ;
# 5,5 m de large, face nord à 0,25 m dans le corps ; pan sud à 54°, faîtage mesuré 139,1 m (au lieu de 139,4 m)
ES = [(-2.78, 3.97), (2.64, 3.06), (3.41, 7.66), (-2.01, 8.57)]
ES_GOUT, ES_SOMMET = 133.5, 139.1     # corniche commune avec la tour octogonale (9 nov. 2026), au lieu de 132,8 m
# 13 nov. 2026 : retour à 132,8 m. Nuage Route 72 sur la face sud : mur vertical jusqu'à 132,0 m, corniche en saillie de
# 132,25 à 132,75 m, toit au-dessus (pan à 66-68°) ; la photo sud lointaine, rendue depuis le même point de vue
# (outils/caler_photo.py), met aussi le bas du toit de la tour nettement sous la corniche de la tour octogonale.
ES_GOUT = 132.8
ES_SOMMET = 139.35    # 13 nov. 2026 : LiDAR, faîtage 139,44 m (couvre-faîtage compris)
# Façade ouest : elle relie les deux tours (photo 2026-hugues-ouest-tours-brume-recreee, contour IGN).
# Le mur passe par (-15,5 ; -0,2) et (-14,7 ; 3,6) ; A2 et D2 sont ses croisements avec les façades nord et sud.
# Le corps de logis s'étend donc jusque-là ; A et D restent les repères des fenêtres nord et sud.
# Mur remis d'équerre avec les façades nord et sud (comme l'axe des deux tours), à la position moyenne du mur IGN
A2, D2 = (-15.58, -1.47), (-14.31, 6.15)   # 9 nov. 2026 : mur à mi-chemin des centres des tours, d'équerre
CENTRE = (2.0, 0.0)
TRAVEES, PORTE = [0.183, 0.386, 0.668, 0.931], 0.386


def mil(p, q, t=0.5):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


# --- Matières procédurales ----------------------------------------------------------------------
def matiere(nom):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def bruit(n, entree, echelle, detail=6.0, rugo=0.55):
    b = n.nodes.new('ShaderNodeTexNoise')
    b.inputs['Scale'].default_value = echelle
    b.inputs['Detail'].default_value = detail
    b.inputs['Roughness'].default_value = rugo
    n.links.new(entree, b.inputs['Vector'])
    return b


def rampe(n, entree, stops):
    r = n.nodes.new('ShaderNodeValToRGB')
    c = r.color_ramp
    while len(c.elements) < len(stops):
        c.elements.new(0.5)
    for e, (p, col) in zip(c.elements, stops):
        e.position = p
        e.color = (*col, 1)
    n.links.new(entree, r.inputs['Fac'])
    return r


def relief(n, p, entree, force, dist):
    b = n.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = force
    b.inputs['Distance'].default_value = dist
    n.links.new(entree, b.inputs['Height'])
    n.links.new(b.outputs['Normal'], p.inputs['Normal'])


def melange(n, mode, fac, a, b):
    m = n.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = mode
    if isinstance(fac, (float, int)):
        m.inputs[0].default_value = fac
    else:
        n.links.new(fac, m.inputs[0])
    if isinstance(a, (tuple, list)):
        m.inputs[6].default_value = (*a[:3], 1.0)
    else:
        n.links.new(a, m.inputs[6])
    if isinstance(b, (tuple, list)):
        m.inputs[7].default_value = (*b[:3], 1.0)
    else:
        n.links.new(b, m.inputs[7])
    return m.outputs[2]


def m_enduit():
    m, n, p = matiere('enduit')
    co = n.nodes.new('ShaderNodeTexCoord').outputs['Object']
    etire = n.nodes.new('ShaderNodeVectorMath')
    etire.operation = 'MULTIPLY'
    etire.inputs[1].default_value = (1.0, 1.0, 0.22)
    n.links.new(co, etire.inputs[0])
    grand = bruit(n, etire.outputs[0], 0.42, 8, 0.66)
    # Teinte réchauffée au soleil : tons ocre doré et crème chaleureux
    teinte = rampe(n, grand.outputs['Fac'], [(0.32, (0.35, 0.28, 0.20)), (0.50, (0.58, 0.48, 0.35)), (0.68, (0.72, 0.61, 0.45))])
    # Écaillures : l'enduit abîmé est juste plus sombre et roussâtre, sans grosses pierres apparentes
    plaque = bruit(n, co, 1.1, 9, 0.68)
    masque = rampe(n, plaque.outputs['Fac'], [(0.635, (0, 0, 0)), (0.66, (1, 1, 1))])
    pierre = rampe(n, bruit(n, co, 9).outputs['Fac'], [(0.35, (0.30, 0.24, 0.17)), (0.7, (0.45, 0.37, 0.26))])
    col = melange(n, 'MIX', masque.outputs['Color'], teinte.outputs['Color'], pierre.outputs['Color'])
    # Soubassement plus sombre : humidité sur les deux premiers mètres
    sep = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(n.nodes.new('ShaderNodeNewGeometry').outputs['Position'], sep.inputs[0])
    h = n.nodes.new('ShaderNodeMapRange')
    h.inputs['From Min'].default_value = 122.3
    h.inputs['From Max'].default_value = 124.6
    h.inputs['To Min'].default_value = 0.52
    h.inputs['To Max'].default_value = 1.0
    n.links.new(sep.outputs[2], h.inputs['Value'])
    col = melange(n, 'MULTIPLY', 1.0, col, h.outputs[0])
    n.links.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95
    fin = bruit(n, co, 42, 5, 0.7)
    relief(n, p, fin.outputs['Fac'], 0.5, 0.02)
    return m


def m_enduit_dessin():
    """Murs : le dessin à plat de outils/dessin_murs.py (enduit, pierres apparentes, chaînes d'angle), plaqué
    par le dépliage 'dessin' (longueur le long du mur, altitude). Version papier pour les élévations."""
    m, n, p = matiere('enduit')
    uv = n.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'dessin'
    im = n.nodes.new('ShaderNodeTexImage')
    im.name = 'dessin'
    im.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'murs-papier.png' if ELEVATIONS else 'murs-couleur.jpg'))
    n.links.new(uv.outputs['UV'], im.inputs['Vector'])
    # Réchauffement léger de la teinte au soleil
    soleil_teinte = melange(n, 'MULTIPLY', 0.12, im.outputs['Color'], (1.08, 1.02, 0.92, 1.0))
    n.links.new(soleil_teinte, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.95
    if not VOLUMES:
        co = n.nodes.new('ShaderNodeTexCoord').outputs['Object']
        relief(n, p, bruit(n, co, 42, 5, 0.7).outputs['Fac'], 0.5, 0.02)
    return m


def m_pierre():
    m, n, p = matiere('pierre')
    co = n.nodes.new('ShaderNodeTexCoord').outputs['Object']
    r = rampe(n, bruit(n, co, 1.6, 8, 0.62).outputs['Fac'], [(0.32, (0.52, 0.5, 0.45)), (0.68, (0.8, 0.78, 0.72))])
    n.links.new(r.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.9
    relief(n, p, bruit(n, co, 28, 5, 0.65).outputs['Fac'], 0.45, 0.012)
    return m


def m_appareil(nom, mortier, c1, c2, l, h, var=0.4, taches=True):
    """Briques ou ardoises : motif posé sur les faces, sans dépliage."""
    m, n, p = matiere(nom)
    g = n.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    sep = n.nodes.new('ShaderNodeSeparateXYZ')
    n.links.new(g, sep.inputs[0])
    plus = n.nodes.new('ShaderNodeMath')
    plus.operation = 'ADD'
    n.links.new(sep.outputs[0], plus.inputs[0])
    n.links.new(sep.outputs[1], plus.inputs[1])
    co = n.nodes.new('ShaderNodeCombineXYZ')
    n.links.new(plus.outputs[0], co.inputs[0])
    n.links.new(sep.outputs[2], co.inputs[1])
    b = n.nodes.new('ShaderNodeTexBrick')
    b.inputs['Color1'].default_value = (*c1, 1)
    b.inputs['Color2'].default_value = (*c2, 1)
    b.inputs['Mortar'].default_value = (*mortier, 1)
    b.inputs['Scale'].default_value = 1
    b.inputs['Mortar Size'].default_value = 0.0025 if nom == 'ardoise' else 0.006
    b.inputs['Brick Width'].default_value = l
    b.inputs['Row Height'].default_value = h
    n.links.new(co.outputs[0], b.inputs['Vector'])
    # Taches et coulures : échelle réduite pour l'ardoise (évite l'effet miniature de gros blocs)
    # Hugues, 10 nov. 2026 : pas de taches sur le toit pour l'instant ; on les ajoutera plus tard, verticales (coulures de pluie)
    echelle_lav = 4.0 if nom == 'ardoise' else 0.5
    lav = rampe(n, bruit(n, co.outputs[0], echelle_lav, 6, 0.6).outputs['Fac'],
                [(0.25, (0.85, 0.86, 0.90)), (0.75, (1.08, 1.08, 1.05))] if nom == 'ardoise' else [(0.34, (0.5, 0.5, 0.5)), (0.68, (1.15, 1.15, 1.15))])
    n.links.new(melange(n, 'MULTIPLY', 1.0, b.outputs['Color'], lav.outputs['Color']) if taches else b.outputs['Color'], p.inputs['Base Color'])
    relief(n, p, b.outputs['Fac'], 0.35 if nom == 'ardoise' else 0.5, 0.003 if nom == 'ardoise' else 0.012)
    p.inputs['Roughness'].default_value = 0.72
    return m


def m_uni(nom, col, rugo=0.6, metal=0.0):
    m, n, p = matiere(nom)
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Roughness'].default_value = rugo
    p.inputs['Metallic'].default_value = metal
    return m


def m_gravier():
    m, n, p = matiere('gravier')
    co = n.nodes.new('ShaderNodeTexCoord').outputs['Object']
    r = rampe(n, bruit(n, co, 95, 3, 0.7).outputs['Fac'], [(0.35, (0.27, 0.25, 0.21)), (0.65, (0.56, 0.53, 0.47))])
    n.links.new(r.outputs['Color'], p.inputs['Base Color'])
    relief(n, p, bruit(n, co, 120, 2, 0.6).outputs['Fac'], 0.9, 0.02)
    return m


MAT = dict(enduit=m_enduit(), pierre=m_pierre(), ardoise=m_appareil('ardoise', (0.05, 0.055, 0.07), (0.15, 0.165, 0.2), (0.21, 0.225, 0.26), 0.24, 0.12, taches=False),
           brique=m_appareil('brique', (0.42, 0.38, 0.32), (0.27, 0.07, 0.045), (0.36, 0.11, 0.07), 0.24, 0.075),
           blanc=m_uni('blanc', (0.78, 0.8, 0.76), 0.45), vitre=m_uni('vitre', (0.015, 0.02, 0.025), 0.06, 0.0),
           bois=m_uni('bois', (0.16, 0.09, 0.045), 0.72),
           zinc=m_uni('zinc', (0.3, 0.32, 0.34), 0.42, 0.8), gravier=m_gravier(), marche=m_uni('marche', (0.28, 0.26, 0.22), 0.9),
           feuille=m_uni('feuille', (0.018, 0.05, 0.016), 0.6), fleur=m_uni('fleur', (0.42, 0.035, 0.14), 0.75),
           pelouse=m_uni('pelouse', (0.075, 0.2, 0.03), 0.9), if_=m_uni('if', (0.018, 0.06, 0.02), 0.85))
if VOLUMES:
    # Couleurs unies (enduit ocre doré réchauffé, pierre claire, ardoise, brique) : même nom de matière, sans nœuds
    UNIES = dict(enduit=(0.65, 0.52, 0.38), pierre=(0.72, 0.67, 0.58), blanc=(0.95, 0.95, 0.93), ardoise=(0.12, 0.13, 0.16), brique=(0.36, 0.11, 0.07),
                 bois=(0.24, 0.14, 0.07), gravier=(0.45, 0.42, 0.38))
    for k_, c_ in UNIES.items():
        bpy.data.materials.remove(MAT[k_])
        MAT[k_] = m_uni(k_, c_, 0.85)
DESSIN_MURS = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'murs-atlas.json')) and not GEOMETRIE
if DESSIN_MURS:
    bpy.data.materials.remove(MAT['enduit'])
    MAT['enduit'] = m_enduit_dessin()
if VOLUMES:
    for m_ in MAT.values():
        p_ = m_.node_tree.nodes.get('Principled BSDF')
        if p_ is not None:
            m_.diffuse_color = p_.inputs['Base Color'].default_value


# --- Outils de construction ---------------------------------------------------------------------------
class Lot:
    """Un objet Blender rempli de pièces simples, une seule matière."""
    def __init__(self, nom, matiere_):
        self.nom, self.mat, self.bm = nom, matiere_, bmesh.new()

    def _v3(self, x, z, alt):
        return V3(x, z, alt)

    def boite(self, x, z, alt, large, haut, prof, ux, uz):
        nx, nz = -uz, ux
        v = []
        for su, sn, sh in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            v.append(self.bm.verts.new(V3(x + ux * su * large / 2 + nx * sn * prof / 2, z + uz * su * large / 2 + nz * sn * prof / 2, alt + sh * haut / 2)))
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            self.bm.faces.new([v[i] for i in f])

    def revolution(self, x, z, alt, profil, cotes=16, ux=1.0, uz=0.0, nx=None, nz=None, axe='Z'):
        """Solide de révolution.
        Si axe=='Z' : axe vertical (x, z), profil en (r, dh) où r est le rayon et dh la hauteur.
        Si axe in ('N', 'normale') : axe le long de la normale murale (nx, nz), profil en (r, dn) où r est le rayon
        dans le plan du mur et dn la saillie le long de la normale."""
        if nx is None:
            nx, nz = -uz, ux
        anneaux = []
        if axe in ('N', 'normale'):
            for r, dn in profil:
                if r <= 1e-4:
                    anneaux.append([self.bm.verts.new(self._v3(x + nx * dn, z + nz * dn, alt))])
                else:
                    ring = []
                    for i in range(cotes):
                        an = 2 * math.pi * i / cotes
                        ca, sa = math.cos(an), math.sin(an)
                        vx = x + nx * dn + ux * (r * ca)
                        vz = z + nz * dn + uz * (r * ca)
                        valt = alt + r * sa
                        ring.append(self.bm.verts.new(self._v3(vx, vz, valt)))
                    anneaux.append(ring)
        else:
            for r, dh in profil:
                if r <= 1e-4:
                    anneaux.append([self.bm.verts.new(self._v3(x, z, alt + dh))])
                else:
                    ring = []
                    for i in range(cotes):
                        an = 2 * math.pi * i / cotes
                        ca, sa = math.cos(an), math.sin(an)
                        vx = x + ux * (r * ca) + nx * (r * sa)
                        vz = z + uz * (r * ca) + nz * (r * sa)
                        ring.append(self.bm.verts.new(self._v3(vx, vz, alt + dh)))
                    anneaux.append(ring)
        for i in range(len(anneaux) - 1):
            r1, r2 = anneaux[i], anneaux[i + 1]
            if len(r1) == 1 and len(r2) > 1:
                v0 = r1[0]
                for j in range(cotes):
                    j_next = (j + 1) % cotes
                    self.bm.faces.new((v0, r2[j_next], r2[j]))
            elif len(r1) > 1 and len(r2) == 1:
                v0 = r2[0]
                for j in range(cotes):
                    j_next = (j + 1) % cotes
                    self.bm.faces.new((r1[j], r1[j_next], v0))
            elif len(r1) > 1 and len(r2) > 1:
                for j in range(cotes):
                    j_next = (j + 1) % cotes
                    self.bm.faces.new((r1[j], r1[j_next], r2[j_next], r2[j]))

    def prisme(self, coins, bas, haut):
        b = [self.bm.verts.new(V3(p[0], p[1], bas)) for p in coins]
        h = [self.bm.verts.new(V3(p[0], p[1], haut)) for p in coins]
        self.bm.faces.new(list(reversed(b)))
        self.bm.faces.new(h)
        n = len(coins)
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new((b[i], b[j], h[j], h[i]))

    def face(self, pts):
        self.bm.faces.new([self.bm.verts.new(V3(*p)) for p in pts])

    def lames(self, pts_plan, profondeur, x, z, alt, ux, uz, nx, nz):
        """Pièce dessinée de face (u, hauteur), épaisseur le long de la normale n."""
        av = [self.bm.verts.new(V3(x + ux * u + nx * profondeur[1], z + uz * u + nz * profondeur[1], alt + h)) for u, h in pts_plan]
        ar = [self.bm.verts.new(V3(x + ux * u + nx * profondeur[0], z + uz * u + nz * profondeur[0], alt + h)) for u, h in pts_plan]
        self.bm.faces.new(av)
        self.bm.faces.new(list(reversed(ar)))
        for i in range(len(av)):
            j = (i + 1) % len(av)
            self.bm.faces.new((av[i], ar[i], ar[j], av[j]))

    def cone(self, x, z, bas, haut, r1, r2=0.0, cotes=16):
        mat = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=cotes, radius1=r1, radius2=r2, depth=haut - bas)
        for v in mat['verts']:
            v.co += V3(x, z, (bas + haut) / 2)

    def sphere(self, x, z, alt, r, subdiv=2):
        mat = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=r)
        for v in mat['verts']:
            v.co += V3(x, z, alt)

    def fini(self, biseau=0.0):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        if self.nom == 'ardoise':
            # Les pans de toit sont des surfaces ouvertes : ils doivent tous regarder vers le ciel
            for f_ in self.bm.faces:
                f_.normal_update()
                if f_.normal.z < -0.02:
                    f_.normal_flip()
        me = bpy.data.meshes.new(self.nom)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(self.nom, me)
        scene.collection.objects.link(ob)
        me.materials.append(self.mat)
        if biseau:
            mo = ob.modifiers.new('biseau', 'BEVEL')
            mo.width = biseau
            mo.segments = 1
            mo.limit_method = 'ANGLE'
        return ob


pierre, blanc, vitre, ardoise, brique, zinc, bois = (Lot(k, MAT[k]) for k in ('pierre', 'blanc', 'vitre', 'ardoise', 'brique', 'zinc', 'bois'))
coupes = {'corps': [], 'pavillon': [], 'tour': [], 'so': [], 'oc': [], 'es': []}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fenetres
fenetres.init_lots(pierre, blanc, vitre, ardoise, brique, zinc, coupes, bois_=bois)
fenetre = fenetres.fenetre
fausse_meurtriere = fenetres.fausse_meurtriere
lucarne = fenetres.lucarne
fronton = fenetres.fronton
porte = fenetres.porte
porte_bois = fenetres.porte_bois
crochet_gothique = fenetres.crochet_gothique


def cheminee(x, z, l, p_, sommet, ux=0.99, uz=-0.14, type_='A'):
    # 16 nov. 2026 : dessin v5 (planches cheminees-face/-profil) : type A corps (brique, bandeau et couronnement de pierre,
    # tôles inclinées), type B pavillon et tour (brique seule, deux rangs en encorbellement). Voir fenetres.souche.
    fenetres.souche(x, z, l, p_, sommet, ux, uz, 129.5, type_)


# --- Le bâti --------------------------------------------------------------------------------------------
UN = ((a := (B[0] - A[0], B[1] - A[1])), math.hypot(*a))
ux, uz = UN[0][0] / UN[1], UN[0][1] / UN[1]    # le long de la façade, vers l'est
nx, nz = uz, -ux                                # vers le nord
if nz > 0:
    nx, nz = -nx, -nz
corps_nord = lambda t: mil(B, A, t)

for t in TRAVEES:
    x, z = corps_nord(t)
    # Cotes relevées sur la photo de face 2026-hugues-nord-face-printemps et photo cour nord
    # 10 nov. 2026 : cotes relues sur la photo de face chateau-nord-face.jpg redressée à 44,2 px/m (calée sur l'angle du
    # pavillon et le linteau du premier étage, voir outils/dessin_murs.py) : baies de 1,52 m de large ; étage 2,42 m de haut ;
    # rez-de-chaussée 2,80 m à gauche de la porte, 2,40 m pour les deux travées de droite (menuiserie bois, sans croisée de pierre)
    if t == TRAVEES[3]:
        # 4e travée au RDC : même largeur que les autres, menuiserie bois, fronton triangulaire (photo de face)
        fenetre('corps', x, z, niv('rdc', 2.4), 1.52, 2.4, ux, uz, nx, nz, saillies=False, bois=True, rangs_bas=3, rangs_haut=1, consoles=False)
        fronton(x + nx * 0.04, z + nz * 0.04, LINTEAU['rdc'] + 0.2, 1.52, ux, uz, nx, nz, tympan=True, fleuron=False)
    elif t == TRAVEES[2]:
        fenetre('corps', x, z, niv('rdc', 2.4), 1.52, 2.4, ux, uz, nx, nz, saillies=False, bois=True, rangs_bas=3, rangs_haut=1, consoles=False)
    elif t != PORTE:
        fenetre('corps', x, z, niv('rdc', 2.8), 1.52, 2.8, ux, uz, nx, nz)
    fenetre('corps', x, z, niv('r1', 2.42), 1.52, 2.42, ux, uz, nx, nz, rangs_bas=3, rangs_haut=1, consoles=False, refend=False, larmier_crossettes=True)
    if t == TRAVEES[3]:
        lucarne(x, z, GOUT_N - 0.7, 0.7, 1.3, 0, 0, ux, uz, nx, nz, allege=0.35)
        coupes['corps'].append((x, z, GOUT_N - 0.7 + 0.35 + 1.3 / 2, 0.7, 1.3, ux, uz))
    else:
        # 12 nov. 2026 : descendues de 0,45 m comme les étages (cotes lues sur la même photo, calée 0,45 m trop haut) :
        # baie de 130,82 à 132,63 m ; sur la photo nord lointaine, le bas de la baie est ~0,4 m au-dessus du bord du toit.
        # 10 nov. 2026 (Hugues : lucarnes trop hautes, pas de gouttière entre elles et les fenêtres du dessous). Photo de face
        # redressée : la baie va de 131,27 à 133,08 m (1,81 m de haut, 1,36 m de large) ; l'allège était trop haute de 0,5 m.
        # Ce sont des lucarnes passantes : elles coupent la corniche et la gouttière (voir corniche nord plus bas).
        lucarne(x, z, GOUT_N - 0.7, 1.36, 1.81, 0, 0, ux, uz, nx, nz, allege=0.22)
        coupes['corps'].append((x, z, GOUT_N - 0.7 + 0.22 + 1.81 / 2, 1.36, 1.81, ux, uz))

# Porte d'entrée : on creuse le mur sur l'ouverture (rectangle jusqu'au haut de l'arc : 2,65 + 0,68 = 3,33 m)
coupes['corps'].append((*corps_nord(PORTE), 122.5 + (2.65 + 0.68) / 2, 1.46, 2.65 + 0.68, ux, uz))   # voir PO_NAIS, PO_FLECHE

# Pavillon côté nord : colonne sur 4 niveaux (fenêtre basse descendue de 50 cm), lucarne sur le toit
pux, puz = (PV[1][0] - PV[0][0], PV[1][1] - PV[0][1])
L = math.hypot(pux, puz)
pux, puz = pux / L, puz / L
pnx, pnz = puz, -pux
if pnz > 0:
    pnx, pnz = -pnx, -pnz
cx, cz = mil(PV[1], PV[0], 0.384)
for alt, h, l, d, tr_, sa_ in (
    (121.75, 1.0, 0.9, False, False, False),   # Commentaire 5 : descendue de ~50 cm (121,25 à 122,25 m)
    # 10 nov. 2026, photo de face redressée : 2,77 m et 2,36 m de haut (au lieu de 3,1 et 2,7 m) ; R+2 de 1,0 m, linteau 132,75 m
    (niv('rdc', 2.77), 2.77, 1.45, True, True, True),     # niveaux communs (LINTEAU)
    (niv('r1', 2.36), 2.36, 1.45, True, True, True),
    (niv('r2', 1.0), 1.0, 1.45, True, False, False),     # 12 nov. 2026 : niveau commun (était 132,25 m)
):
    fenetre('pavillon', cx, cz, alt, l, h, pux, puz, pnx, pnz, d, traverse=tr_, saillies=sa_)
# 10 nov. 2026 (Hugues) : à la verticale des fenêtres du dessous, au nu du mur, pas renfoncée dans le toit. Photo de face
# redressée : baie de 134,0 à 135,64 m (1,64 m de haut), 1,06 m de large
lucarne(cx, cz, 132.35, 1.06, 1.64, 1.8, 2.7, pux, puz, pnx, pnz, allege=0.28, pente=61.6)   # 13 nov. 2026 : allège basse comme sur la photo nord/sud
coupes['pavillon'].append((cx, cz, 132.35 + 0.28 + 1.64 / 2, 1.06, 1.64, pux, puz))

# Tour nord-ouest : 3 baies vers le nord (Commentaire 1 + photo de détail de la tour NO)
# Colonne nord dans l'axe des fenêtres de la façade nord (perpendiculaire à la façade, -1,72 rad ; Hugues, 13 nov. 2026).
# Un essai de rotation de 0,32 rad, mesuré sur deux vues Google (dont une contre-plongée proche, sans doute déformée par
# l'objectif), a été abandonné.
# 19 nov. 2026 (Hugues) : colonnes nord et ouest strictement alignées avec les façades et perpendiculaires entre elles (90,0°)
# (CAP_NO_OUEST = 3,3 était décalé de +18,6° par rapport à la façade ouest).
CAP_NO_NORD = math.atan2(nz, nx)             # normale exacte à la façade nord (-1,737 rad)
CAP_NO_OUEST = math.atan2(-uz, -ux)          # normale exacte à la façade ouest (+2,976 rad, à 90° de CAP_NO_NORD)
cap = CAP_NO_NORD
tx, tz = TOUR['x'] + math.cos(cap) * TOUR['r'], TOUR['z'] + math.sin(cap) * TOUR['r']
tux, tuz, tnx, tnz = -math.sin(cap), math.cos(cap), math.cos(cap), math.sin(cap)
# R+2 : posée directement sur le bandeau horizontal (130,85 m), deux vantaux à meneau sans traverse
fenetre('tour', tx, tz, TR_R2, 1.05, 1.65, tux, tuz, tnx, tnz, double=True, traverse=False, saillies=False)
# R+1 : deux vantaux à meneau sans traverse, surmontée d'un fronton triangulaire à médaillons
fenetre('tour', tx, tz, TR_R1, 1.05, 2.05, tux, tuz, tnx, tnz, double=True, traverse=False, saillies=False)
fronton(tx + tnx * 0.04, tz + tnz * 0.04, TR_R1 + 2.05 / 2 + 0.2, 1.05, tux, tuz, tnx, tnz, tympan=True, fleuron=False)
# RDC : porte étroite à imposte et fronton triangulaire à médaillons
porte('tour', tx, tz, 122.4, 0.85, 3.1, tux, tuz, tnx, tnz, avec_fronton=True, imposte=True, tympan_fronton=True)


# --- Les autres côtés (relevés sur les photos, voir chateau.js) --------------------------------------------
def rep(p, q, centre=None):
    ax, az = q[0] - p[0], q[1] - p[1]
    l = math.hypot(ax, az)
    ax, az = ax / l, az / l
    bx, bz = az, -ax
    m = mil(p, q)
    c_ = CENTRE if centre is None else centre
    if (m[0] - c_[0]) * bx + (m[1] - c_[1]) * bz < 0:
        bx, bz = -bx, -bz
    return ax, az, bx, bz


def baie(mur, p, q, t, alt, l, h, double=None, traverse=None, saillies=None, balcon=False, grille=False, avec_fronton=False, bois=False, larmier_traverse=False, consoles=True, centre=None):
    a1, a2, b1, b2 = rep(p, q, centre=centre)
    m = mil(p, q, t)
    if double is None:
        double = l >= 1.2
    fenetre(mur, m[0], m[1], alt, l, h, a1, a2, b1, b2, double=double, traverse=traverse, saillies=saillies, balcon=balcon, grille=grille, bois=bois, consoles=consoles, larmier_traverse=larmier_traverse)
    if avec_fronton:
        fronton(m[0] + b1 * 0.04, m[1] + b2 * 0.04, alt + h / 2 + 0.2, l, a1, a2, b1, b2)


def baie_tour(mur, tr, cap_, alt, l, h, double=None, traverse=None, saillies=None, avec_fronton=False):
    x_, z_ = tr['x'] + math.cos(cap_) * tr['r'], tr['z'] + math.sin(cap_) * tr['r']
    tux_, tuz_, tnx_, tnz_ = -math.sin(cap_), math.cos(cap_), math.cos(cap_), math.sin(cap_)
    if double is None:
        double = l >= 1.0
    fenetre(mur, x_, z_, alt, l, h, tux_, tuz_, tnx_, tnz_, double=double, traverse=traverse, saillies=saillies)
    if avec_fronton:
        fronton(x_ + tnx_ * 0.04, z_ + tnz_ * 0.04, alt + h / 2 + 0.2, l, tux_, tuz_, tnx_, tnz_, tympan=True, fleuron=False)


def luc(p, q, t, base, l=1.26, h=1.92, large=2.05, haut=2.9, recul=0.0, redents=False, style=None):
    a1, a2, b1, b2 = rep(p, q)
    m = mil(p, q, t)
    lucarne(m[0] - b1 * recul, m[1] - b2 * recul, base, l, h, large, haut, a1, a2, b1, b2, redents=redents, style=style)


# Tour d'escalier remise à angles droits
_l = lambda p, q: math.hypot(q[0] - p[0], q[1] - p[1])
_large, _prof = (_l(ES[0], ES[1]) + _l(ES[3], ES[2])) / 2, (_l(ES[1], ES[2]) + _l(ES[0], ES[3])) / 2
_cx, _cz = sum(p[0] for p in ES) / 4, sum(p[1] for p in ES) / 4
_ex, _ez = (ES[1][0] - ES[0][0]) / _l(ES[0], ES[1]), (ES[1][1] - ES[0][1]) / _l(ES[0], ES[1])
ES = [(_cx + _ex * u * _large / 2 - _ez * v * _prof / 2, _cz + _ez * u * _large / 2 + _ex * v * _prof / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
# 13 nov. 2026 (Hugues : « la tour de l'escalier est trop grande ») : face ouest rentrée de 0,25 m (5,25 m de large au lieu
# de 5,5 m). Nuage Route 72 : face sud de 5,3 m vers 130-132 m (le bas, élargi par le soubassement, donne 5,6 m), face est
# en place à 2 cm près, face ouest non vue par le drone ; photos sud calées (prairie et étang) : 5,0 à 5,1 m.
ES[0] = (ES[0][0] + _ex * 0.25, ES[0][1] + _ez * 0.25)
ES[3] = (ES[3][0] + _ex * 0.25, ES[3][1] + _ez * 0.25)
P0, P1, P2, P3 = PV
ES0, ES1 = ES[0], ES[1]
# Pavillon est : deux colonnes de baies simples (planches 2D pavillon_est-face.jpg validées le 20 nov. 2026)
# Colonnes à 23 % (sud) et 80 % (nord) depuis P2 (sud-est) ; sous-sol nord = petite porte bois plein 0,90 x 1,95 m
for t_est in (0.23, 0.80):
    baie('pavillon', P2, P1, t_est, niv('r2', 1.60), 0.65, 1.60, double=False, traverse=False, saillies=False, consoles=False)
    baie('pavillon', P2, P1, t_est, niv('r1', 2.20), 0.72, 2.20, double=False, traverse=True, saillies=False, larmier_traverse=True, consoles=False)
    baie('pavillon', P2, P1, t_est, niv('rdc', 2.50), 0.72, 2.50, double=False, traverse=True, saillies=False, larmier_traverse=True, consoles=False)
baie('pavillon', P2, P1, 0.23, niv('ss', 0.90), 0.72, 0.90, double=False, traverse=False, saillies=False, grille=True, consoles=False)
_ae1, _ae2, _be1, _be2 = rep(P2, P1)
_mp_est = mil(P2, P1, 0.80)
porte_bois('pavillon', _mp_est[0], _mp_est[1], 120.30, 0.90, LINTEAU['ss'] - 120.30, _ae1, _ae2, _be1, _be2)
# Cloche sous auvent d'ardoise (face est, entre R+1 et RDC, légèrement au sud de la colonne nord : photos hiver 2026)
_m_cloche = mil(P2, P1, 0.65)
fenetres.cloche_pavillon(_m_cloche[0], _m_cloche[1], 127.00, _ae1, _ae2, _be1, _be2)
# Pavillon sud (à droite de la tour octogonale, photo 2026-hugues-octogonale-pavillon-sud-gargouille)
T_PAV_SUD = 0.64    # 13 nov. 2026 (photo de l'étang recadrée, calée ; outils/caler_photo.py, 36 px/m) : colonne sud du pavillon ~0,4 m plus à l'ouest (était 0,68)
# Plancher du rez-de-chaussée : 122,95 m (seuil de la porte nord, en haut du perron ; cour nord à 122,3 m au LiDAR).
# Les deux fenêtres à balcon du sud vont du plancher au linteau commun : 3,75 m de haut.
H_BALCON = LINTEAU['rdc'] - 122.95
baie('pavillon', P3, P2, T_PAV_SUD, niv('ss', 0.95), 1.3, 0.95, double=True, traverse=False, saillies=False)
baie('pavillon', P3, P2, T_PAV_SUD, niv('rdc', H_BALCON), 1.45, H_BALCON, double=True, traverse=True, saillies=True, balcon=True)
baie('pavillon', P3, P2, T_PAV_SUD, niv('r1', 2.4), 1.45, 2.4, double=True, traverse=True, saillies=True)
baie('pavillon', P3, P2, T_PAV_SUD, niv('r2', 1.3), 1.35, 1.3, double=True, traverse=False, saillies=False)
# 13 nov. 2026 (Hugues) : à l'aplomb des fenêtres du dessous, au nu du mur comme au nord (plus de recul dans le toit)
_a1, _a2, _b1, _b2 = rep(P3, P2)
_ml = mil(P3, P2, T_PAV_SUD)
lucarne(_ml[0], _ml[1], PV_CORN_S, 1.06, 1.64, 1.8, 2.7, _a1, _a2, _b1, _b2, allege=0.28, pente=61.6)   # même dessin que la lucarne nord
coupes['pavillon'].append((_ml[0], _ml[1], PV_CORN_S + 0.28 + 1.64 / 2, 1.06, 1.64, _a1, _a2))

# Pavillon ouest (retour cour nord, 2,71 m visibles au nord du corps) : 3 baies étroites 0,55 m à 1,90 m de l'angle NO P0
# 20 nov. 2026 (Hugues + mesure directe sur chateau-pavillon-est.jpg) : les baies commencent à la MÊME hauteur d'appui
# que la façade nord (RDC 123,48 m, R+1 127,49 m, R+2 131,15 m), mais sont moins hautes au RDC (2,45 vs 2,77 m) et au
# R+1 (1,90 vs 2,36 m) ; R+2 monte sous la corniche (1,40 m) ; grille en fer forgé sur toute la hauteur du RDC.
# IMPORTANT : centre=PV_CENTRE pour que la normale pointe vers l'OUEST (dehors), et non vers l'est.
PV_CENTRE = (sum(p[0] for p in PV) / 4, sum(p[1] for p in PV) / 4)
T_RET_O = 1.0 - 1.90 / _l(P3, P0)
baie('pavillon', P3, P0, T_RET_O, 131.15 + 1.40 / 2, 0.55, 1.40, double=False, traverse=True, saillies=False, consoles=False, centre=PV_CENTRE)
baie('pavillon', P3, P0, T_RET_O, 127.49 + 1.90 / 2, 0.55, 1.90, double=False, traverse=True, saillies=False, larmier_traverse=True, consoles=False, centre=PV_CENTRE)
baie('pavillon', P3, P0, T_RET_O, 123.48 + 2.45 / 2, 0.55, 2.45, double=False, traverse=True, saillies=False, larmier_traverse=True, grille=True, consoles=False, centre=PV_CENTRE)

# Sud : section ouest du corps de logis (entre tour SO et tour d'escalier, 2 travées + porte en bas : Commentaire 12)
a_so, z_so, n_sox, n_soz = rep(D, ES0)
# 13 nov. 2026 (photo de l'étang recadrée, calée ; outils/caler_photo.py, 36 px/m) : baies de la partie ouest plus grandes (1er étage ~2,35 m,
# rez-de-chaussée ~2,6 m) et travée est plus large (~1,55 m). Lucarnes et positions concordent à 0,1 m près.
for t_s in (0.18, 0.78):
    _l_s = 1.55 if t_s > 0.5 else 1.35
    baie('corps', D, ES0, t_s, niv('rdc', 2.6), _l_s, 2.6, double=True, traverse=(t_s > 0.5), saillies=(t_s > 0.5), avec_fronton=(t_s < 0.5))
    baie('corps', D, ES0, t_s, niv('r1', 2.35), _l_s, 2.35, double=True, traverse=(t_s > 0.5), saillies=False)
    # 19 nov. 2026 : lucarnes sud-ouest recalées exactement sur la droite et l'orientation de la façade sud (D, C)
    _m_so = mil(D, ES0, t_s)
    _a_dc, _z_dc, _nx_dc, _nz_dc = rep(D, C)
    _proj_so = (_m_so[0] - D[0]) * _a_dc + (_m_so[1] - D[1]) * _z_dc
    lucarne(D[0] + _a_dc * _proj_so, D[1] + _z_dc * _proj_so, GOUT - 0.25, 0.75, 1.5, 1.3, 2.2,
            _a_dc, _z_dc, _nx_dc, _nz_dc, style=('epaule' if t_s < 0.5 else 'redents_vitre'))
# Souche ouest sud : Hugues (10 nov. 2026) : la souche sud est carrée (0,85 x 0,85 m), la nord rectangulaire.
# Vues de drone et LiDAR (x=-7.85, z=1.97, alt max 138.25) : posée sur le versant sud du toit
# 13 nov. 2026 (Hugues : « c'est celle à base carrée qui est au nord ») : la souche sud est rectangulaire, allongée nord-sud.
# LiDAR : sommet 138,25 m, centre (-7,88 ; 1,95), empreinte 1,1 x 1,7 m avant la marge de 0,5 m des cases (allongée N-S).
cheminee(-7.88, 1.95, 0.6, 1.3, 137.95, a_so, z_so)   # haut de la brique ; couronnement à 138,25 m
# Porte en bas de la façade sud (Commentaire 12 : sous la travée gauche entre tour SO et tour d'escalier)
mp_ = mil(D, ES0, 0.18)
porte('corps', mp_[0], mp_[1], 119.3, 0.95, 2.15, a_so, z_so, n_sox, n_soz, avec_fronton=False, imposte=False)

# Sud : section centrale du corps de logis (entre tour d'escalier et tour octogonale : Commentaires 10 et 15)
# 13 nov. 2026 (photo de l'étang recadrée, calée ; outils/caler_photo.py, 36 px/m) : la travée du balcon est ~0,6 m plus à l'est (0,47 au lieu de 0,39)
T_BALCON = 0.47
baie('corps', ES1, C, T_BALCON, niv('ss', 1.15), 0.55, 1.15, double=False, traverse=False, saillies=False)   # Commentaire 10 : fenêtre basse gauche
baie('corps', ES1, C, 0.85, niv('ss', 1.05), 0.48, 1.05, double=False, traverse=False, saillies=False)   # Commentaire 10 : fenêtre basse droite
baie('corps', ES1, C, T_BALCON, niv('rdc', H_BALCON), 1.45, H_BALCON, double=True, traverse=True, saillies=True, balcon=True)  # Commentaire 15 : balcon en pierre taillée
baie('corps', ES1, C, T_BALCON, niv('r1', 2.4), 1.45, 2.4, double=True, traverse=True, saillies=True)
baie('corps', ES1, C, 0.88, niv('r1', 2.1) - 0.5, 0.55, 2.1, double=False, traverse=False, saillies=False)
# 19 nov. 2026 : grande lucarne gothique recalée exactement sur la droite et l'orientation de la façade sud (D, C)
# (ES1 était en retrait de 0,25 m derrière (D, C), ce qui inclinait la lucarne de +1,85° et la rentrait de 13 cm)
_m_goth = mil(ES1, C, T_BALCON)
_a_s, _z_s, _nx_s, _nz_s = rep(D, C)
_proj_g = (_m_goth[0] - D[0]) * _a_s + (_m_goth[1] - D[1]) * _z_s
lucarne(D[0] + _a_s * _proj_g, D[1] + _z_s * _proj_g, GOUT - 0.25, 1.26, 1.75, 2.05, 2.9,
        _a_s, _z_s, _nx_s, _nz_s, style='gothique')   # grande lucarne gothique flamboyante (vues de drone)

# Tour d'escalier : 3 fenêtres superposées côté sud (Commentaire 11) + lucarne sur la corniche
# Escalier : les baies suivent les paliers, pas les étages (photos au sol et d'hiver : la grillagée est juste sous le RDC
# des autres corps, celle du milieu entre RDC et R+1, celle du haut au niveau du R+2 de la tour octogonale). Lu sur la
# photo au sol (échelle de la tour, corniche 133,5 m) et recoupé sur la photo d'hiver : +/- 0,4 m
# 13 nov. 2026 (photo de l'étang recadrée, calée ; outils/caler_photo.py, 36 px/m) : les trois baies de la tour d'escalier sont ~0,75 m plus bas
# (123,7 / 127,4 / 131,2 m auparavant).
baie('es', ES[2], ES[3], 0.5, 122.95, 0.90, 1.5, double=False, traverse=False, saillies=False, grille=True)  # Commentaire 11 : fenêtre basse grillagée
baie('es', ES[2], ES[3], 0.5, 126.65, 0.95, 2.0, double=False, traverse=True, saillies=True)
baie('es', ES[2], ES[3], 0.5, 130.45, 0.95, 1.7, double=False, traverse=True, saillies=True)
luc(ES[2], ES[3], 0.5, ES_GOUT - 0.15, 0.85, 1.55, 1.45, 2.1, 0.0, style='redents_vitre')   # au nu de l'égout (photo sud-escalier-face)

# Tour ronde Sud-Ouest côté sud : symétrique de la tour NO + petite fenêtre en bas (Commentaire 13)
CAP_SO_SUD = math.atan2(-nz, -nx)            # normale exacte à la façade sud (+1,405 rad, symétrique de CAP_NO_NORD)
baie_tour('so', TOUR_SO, CAP_SO_SUD, 120.8, 0.50, 0.95, double=False, traverse=False, saillies=False)  # Commentaire 13 : petite lucarne/soupirail en bas
baie_tour('so', TOUR_SO, CAP_SO_SUD, 124.2, 0.95, 2.55, double=False, traverse=True, saillies=False, avec_fronton=True)
baie_tour('so', TOUR_SO, CAP_SO_SUD, TR_R1, 1.05, 2.05, double=True, traverse=False, saillies=False, avec_fronton=True)
baie_tour('so', TOUR_SO, CAP_SO_SUD, TR_R2, 1.05, 1.65, double=True, traverse=False, saillies=False)

# Tour octogonale : orientée avec une face alignée sur la façade sud (Commentaire 14) et une face alignée à l'est (Commentaire 17)
ANG_SUD = math.atan2(-nz, -nx)   # normale perpendiculaire à la façade sud (~1,43 rad)
R_PLAT_OC = TOUR_OC['r'] * math.cos(math.pi / 8)
for k_pan in (0, 2):             # k_pan=0 : face Sud (Commentaire 14) ; k_pan=2 : face Est (Commentaire 17)
    ang_pan = ANG_SUD - k_pan * (math.pi / 4)
    pux_o, puz_o = -math.sin(ang_pan), math.cos(ang_pan)
    pnx_o, pnz_o = math.cos(ang_pan), math.sin(ang_pan)
    px_o, pz_o = TOUR_OC['x'] + pnx_o * R_PLAT_OC, TOUR_OC['z'] + pnz_o * R_PLAT_OC
    for et_o, h_o, tr_o in (('ss', 1.25, False), ('rdc', 2.2, True), ('r1', 2.1, True), ('r2', 1.3, True)):
        fenetre('oc', px_o, pz_o, niv(et_o, h_o), 0.82, h_o, pux_o, puz_o, pnx_o, pnz_o, double=False, traverse=tr_o, saillies=tr_o)
# Fausses meurtrières centrées sur les faces biseautées Sud-Ouest (k_pan=-1) et Sud-Est (k_pan=1) (Commentaire 14)
for k_pan in (-1, 1):
    ang_pan = ANG_SUD - k_pan * (math.pi / 4)
    pux_o, puz_o = -math.sin(ang_pan), math.cos(ang_pan)
    pnx_o, pnz_o = math.cos(ang_pan), math.sin(ang_pan)
    px_o, pz_o = TOUR_OC['x'] + pnx_o * R_PLAT_OC, TOUR_OC['z'] + pnz_o * R_PLAT_OC
    for alt_m, h_m in ((niv('rdc', 1.25), 1.25), (niv('r1', 1.05), 1.05)):
        fausse_meurtriere(px_o, pz_o, alt_m, 0.18, h_m, pux_o, puz_o, pnx_o, pnz_o)

# Tours rondes côté ouest
for tr_, cle, cap_ in ((TOUR, 'tour', CAP_NO_OUEST), (TOUR_SO, 'so', CAP_NO_OUEST)):
    baie_tour(cle, tr_, cap_, 124.4, 0.95, 2.55, double=False, traverse=True, saillies=False, avec_fronton=True)
    baie_tour(cle, tr_, cap_, TR_R1, 1.05, 2.05, double=True, traverse=False, saillies=False, avec_fronton=True)
    baie_tour(cle, tr_, cap_, TR_R2, 1.05, 1.65, double=True, traverse=False, saillies=False)
# --- Ouest : la façade relie les deux tours ---------------------------------------------------------------
T_OUEST = 0.5                                           # milieu du mur entre les tours, compté depuis D2 (centres à égale distance, 9 nov. 2026)
SEUIL_OUEST = 122.7                                     # le sol LiDAR est à 122,5 m au pied du mur
a1_, a2_, b1_, b2_ = rep(D2, A2)
xo_, zo_ = mil(D2, A2, T_OUEST)
porte('corps', xo_, zo_, SEUIL_OUEST, 1.35, 3.5, a1_, a2_, b1_, b2_)
baie('corps', D2, A2, T_OUEST, 128.35, 1.3, 2.1, double=True, traverse=False, saillies=False, avec_fronton=True)
luc(D2, A2, T_OUEST, (GOUT + GOUT_N) / 2 - 0.25, 0.8, 1.7, 1.4, 2.6)
# Lucarnes posées sur les cônes des tours (fronton à redents sur les deux tours rondes, fronton sculpté sur la tour octogonale)
# Tour octogonale : 2 lucarnes, Sud et Est (Hugues). Sur la photo sud d'hiver, la lucarne à droite de celle de la face Sud
# est celle du pavillon (dans l'axe de sa colonne de baies, posée sur sa corniche plus basse) : la 2e lucarne de la tour
# n'est donc pas sur le pan Sud-Est (elle serait visible de face) mais sur la face Est
# 13 nov. 2026 : la lucarne de la face Est est retirée. La photo sud-est de Hugues (2026-hugues-sud-est-soleil-tours-pavillon)
# ne montre qu'une lucarne, au-dessus de la face Sud ; le pan au-dessus de la face Est est nu.
for tr_, cap_, red_ in ((TOUR_SO, CAP_SO_SUD, True), (TOUR, CAP_NO_NORD, True), (TOUR_OC, ANG_SUD, False)):
    # 18 nov. 2026 (Hugues) : les lucarnes des tours sont à l'aplomb des fenêtres du dessous (elles étaient en retrait de
    # 0,35 m sur les tours rondes et de 0,25 m sur la tour octogonale) : la face de la lucarne est dans le plan des baies.
    r_luc = R_PLAT_OC if tr_ is TOUR_OC else tr_['r']
    x_, z_ = tr_['x'] + math.cos(cap_) * r_luc, tr_['z'] + math.sin(cap_) * r_luc
    # Tour octogonale : lucarne passante (seuil au niveau de la corniche des mâchicoulis, baie 0,72 x 1,30 m)
    lucarne(x_, z_, tr_['gout'], 0.72, (1.30 if tr_ is TOUR_OC else 1.35), 1.3, 2.0, -math.sin(cap_), math.cos(cap_), math.cos(cap_), math.sin(cap_), redents=red_,
            allege=(0.05 if tr_ is TOUR_OC else None), style=('octogonale' if tr_ is TOUR_OC else None))

# Murs, avec les baies réellement creusées
def murs(nom, coins, haut):
    lot = Lot(nom, MAT['enduit'])
    lot.prisme(coins, BAS, haut)
    return lot.fini()


def coins_octogone(cx_, cz_, r_, ang_face):
    """Octogone régulier orienté pour avoir ses faces perpendiculaires à ang_face + k * pi/4."""
    return [(cx_ + r_ * math.cos(ang_face + (k + 0.5) * math.pi / 4),
             cz_ + r_ * math.sin(ang_face + (k + 0.5) * math.pi / 4)) for k in range(8)]


def creuser(ob, cle):
    if not coupes[cle]:
        return
    lot = Lot('coupe_' + cle, MAT['pierre'])
    for x, z, alt, l, h, u1, u2 in coupes[cle]:
        lot.boite(x, z, alt, l, h, 1.0 if cle not in ('tour', 'so', 'oc') else 1.3, u1, u2)
    c = lot.fini()
    # La coupe ne doit creuser que de 26 cm : on la recule pour n'ouvrir que le nu du mur
    c.display_type = 'WIRE'
    c.hide_render = True
    b = ob.modifiers.new('baies', 'BOOLEAN')
    b.operation = 'DIFFERENCE'
    b.object = c
    b.solver = 'EXACT'


if GEOMETRIE:
    _geo = dict(bas=BAS, decalage=D0, murs=dict(
        corps=dict(type='poly', coins=[A2, B, C, D2], haut=GOUT_N), pavillon=dict(type='poly', coins=PV, haut=PV_GOUT),
        es=dict(type='poly', coins=ES, haut=ES_GOUT),
        oc=dict(type='poly', coins=coins_octogone(TOUR_OC['x'], TOUR_OC['z'], TOUR_OC['r'], ANG_SUD), haut=TOUR_OC['gout']),
        tour=dict(type='rond', centre=(TOUR['x'], TOUR['z']), r=TOUR['r'], haut=TOUR['gout']),
        so=dict(type='rond', centre=(TOUR_SO['x'], TOUR_SO['z']), r=TOUR_SO['r'], haut=TOUR_SO['gout'])),
        baies={k_: [list(c_) for c_ in v_] for k_, v_ in coupes.items()})
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'murs-geometrie.json'), 'w', encoding='utf-8') as f_:
        json.dump(_geo, f_, indent=1)
    print('GEOMETRIE ECRITE')
    sys.exit(0)
corps_mur = murs('mur_corps', [A2, B, C, D2], GOUT)
pav_mur = murs('mur_pavillon', PV, PV_GOUT)
tour = Lot('mur_tour', MAT['enduit'])
tour.cone(TOUR['x'], TOUR['z'], BAS, TOUR['gout'], TOUR['r'], TOUR['r'], 48)
tour_mur = tour.fini()
so = Lot('mur_so', MAT['enduit'])
so.cone(TOUR_SO['x'], TOUR_SO['z'], BAS, TOUR_SO['gout'], TOUR_SO['r'], TOUR_SO['r'], 48)
so_mur = so.fini()
COINS_OC = coins_octogone(TOUR_OC['x'], TOUR_OC['z'], TOUR_OC['r'], ANG_SUD)
oc_mur = murs('mur_oc', COINS_OC, TOUR_OC['gout'])
es_mur = murs('mur_es', ES, ES_GOUT)
for nom_, ob_ in (('corps', corps_mur), ('pavillon', pav_mur), ('tour', tour_mur), ('so', so_mur), ('oc', oc_mur), ('es', es_mur)):
    creuser(ob_, nom_)
for ob_ in (corps_mur, pav_mur, tour_mur):
    if ob_.modifiers:
        pass

def deplier_murs():
    """Fige les baies creusées et donne à chaque mur son dépliage 'dessin' : longueur le long du mur, altitude
    (même mise en page que outils/dessin_murs.py, lue dans murs-atlas.json)."""
    if not DESSIN_MURS:
        return
    atlas = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'murs-atlas.json'), encoding='utf-8'))
    T_, PXM_ = atlas['taille'], atlas['pxm']
    geo = dict(corps=[A2, B, C, D2], pavillon=PV, es=ES, oc=COINS_OC, tour=TOUR, so=TOUR_SO)
    dg = bpy.context.evaluated_depsgraph_get()
    for cle, ob in (('corps', corps_mur), ('pavillon', pav_mur), ('tour', tour_mur), ('so', so_mur), ('oc', oc_mur), ('es', es_mur), ('corps', bpy.data.objects['mur_corps_rehausse'])):
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        ob.data = me
        a_ = atlas['murs'][cle]
        uvl = me.uv_layers.new(name='dessin')
        g_ = geo[cle]
        pans_ = []
        if isinstance(g_, list):
            s0 = 0.0
            for i in range(len(g_)):
                p_, q_ = g_[i], g_[(i + 1) % len(g_)]
                lg = math.hypot(q_[0] - p_[0], q_[1] - p_[1])
                pans_.append((p_, ((q_[0] - p_[0]) / lg, (q_[1] - p_[1]) / lg), lg, s0))
                s0 += lg
        for poly in me.polygons:
            cx_, cz_ = poly.center.x - D0[0], -poly.center.y - D0[1]
            fnx, fnz = poly.normal.x, -poly.normal.y
            if pans_:
                best = None
                for p_, d_, lg, s0 in pans_:
                    t_ = max(0.0, min(lg, (cx_ - p_[0]) * d_[0] + (cz_ - p_[1]) * d_[1]))
                    dist = math.hypot(cx_ - p_[0] - d_[0] * t_, cz_ - p_[1] - d_[1] * t_) + (1.0 if abs(fnx * d_[0] + fnz * d_[1]) > 0.5 else 0.0)
                    if best is None or dist < best[0]:
                        best = (dist, p_, d_, lg, s0)
                _, p_, d_, lg, s0 = best
            angles = []
            for li in poly.loop_indices:
                co_ = me.vertices[me.loops[li].vertex_index].co
                x_, z_ = co_.x - D0[0], -co_.y - D0[1]
                if pans_:
                    s_ = s0 + max(0.0, min(lg, (x_ - p_[0]) * d_[0] + (z_ - p_[1]) * d_[1]))
                else:
                    s_ = (math.atan2(z_ - g_['z'], x_ - g_['x']) % (2 * math.pi)) * g_['r']
                    angles.append(s_)
                uvl.data[li].uv = ((a_['x0'] + s_ * PXM_) / T_, 1 - (a_['y0'] + (a_['haut'] - co_.z) * PXM_) / T_)
            if angles and max(angles) - min(angles) > math.pi * g_['r']:          # pan à cheval sur la couture de la tour
                for li in poly.loop_indices:
                    co_ = me.vertices[me.loops[li].vertex_index].co
                    s_ = (math.atan2(-co_.y - D0[1] - g_['z'], co_.x - D0[0] - g_['x']) % (2 * math.pi)) * g_['r']
                    if s_ < math.pi * g_['r']:
                        s_ += 2 * math.pi * g_['r']
                    uvl.data[li].uv = ((a_['x0'] + min(s_, a_['long'] + 0.1) * PXM_) / T_, uvl.data[li].uv[1])


# Toits et corniches
f = 0.462  # nuage dense (9 nov. 2026) : faîtage à ~4,15 m du mur sud et ~3,55 m du mur nord
# Croupe ouest ; à l'est, le toit du corps de logis se prolonge jusque dans le toit du pavillon (Commentaire 3 : pas de trou)
B_TOIT, C_TOIT = mil(A2, B, 1.07), mil(D2, C, 1.07)
# Pignon ouest centré entre les deux tours (Hugues, photo 2026-hugues-nord-ouest-allee-brume-hiver) : la pointe est au milieu du mur
r1, r2 = mil(A2, D2, 0.5), mil(B_TOIT, C_TOIT, f)
# 10 nov. 2026 (Hugues) : le toit n'est pas biseauté vers les deux tours. Le faîtage va jusqu'au mur ouest, dont le haut est
# un triangle (pignon) surmonté d'une pierre décorative qui ressemble à une petite cheminée (ce n'en est pas une).
# Versant nord découpé au droit des 4 lucarnes passantes (lucarne_insertion)
_bords_toit = [0.0]
_z_luc_tops = []
for _t, _demi, _zt in zip(sorted(TRAVEES, reverse=True), (0.6, 0.95, 0.95, 0.95), (131.98, 132.56, 132.56, 132.56)):
    _s = math.hypot(corps_nord(_t)[0] - A2[0], corps_nord(_t)[1] - A2[1]) / math.hypot(B[0] - A2[0], B[1] - A2[1])
    _d = _demi / math.hypot(B[0] - A2[0], B[1] - A2[1])
    _bords_toit += [_s - _d, _s + _d]
    _z_luc_tops.append(_zt)
_bords_toit.append(1.07)
for _a, _b in zip(_bords_toit[::2], _bords_toit[1::2]):
    ardoise.face([(*mil(A2, B, _a), GOUT_N), (*mil(A2, B, _b), GOUT_N), (*mil(r1, r2, _b / 1.07), FAITE), (*mil(r1, r2, _a / 1.07), FAITE)])
for (_u0, _u1), _zt in zip(zip(_bords_toit[1::2], _bords_toit[2::2]), _z_luc_tops):
    _ft = (_zt - GOUT_N) / (FAITE - GOUT_N)
    _p0 = mil(mil(A2, B, _u0), mil(r1, r2, _u0 / 1.07), _ft)
    _p1 = mil(mil(A2, B, _u1), mil(r1, r2, _u1 / 1.07), _ft)
    ardoise.face([(*_p0, _zt), (*_p1, _zt), (*mil(r1, r2, _u1 / 1.07), FAITE), (*mil(r1, r2, _u0 / 1.07), FAITE)])
ardoise.face([(*C_TOIT, GOUT), (*D2, GOUT), (*r1, FAITE), (*r2, FAITE)])
ardoise.face([(*B_TOIT, GOUT_N), (*C_TOIT, GOUT), (*r2, FAITE)])
# Égout nord plus haut que le sud : le mur nord monte jusqu'à GOUT_N, le pignon de croupe ouest suit la pente de l'égout
rehausse = Lot('mur_corps_rehausse', MAT['enduit'])
_ra = rep(A2, B)
_m = mil(A2, B)
# 18 nov. 2026 (Hugues : « on voit le mur qui rentre dans les fenêtres ») : la rehausse (130,75 -> 131,3 m) est coupée au
# droit des baies des 4 lucarnes passantes, qui descendent jusqu'à 130,82 m (petite lucarne : 130,95 m)
_L_ab = math.hypot(B[0] - A2[0], B[1] - A2[1])
_bords_rh = [0.0]
for _t in sorted(TRAVEES, key=lambda t_: -t_):
    _s = math.hypot(corps_nord(_t)[0] - A2[0], corps_nord(_t)[1] - A2[1]) / _L_ab
    _d = (0.35 if _t == TRAVEES[3] else 0.68) / _L_ab
    _bords_rh += [_s - _d, _s + _d]
_bords_rh.append(1.0)
for _a, _b in zip(_bords_rh[::2], _bords_rh[1::2]):
    _mm = mil(A2, B, (_a + _b) / 2)
    rehausse.boite(_mm[0] - _ra[2] * 0.25, _mm[1] - _ra[3] * 0.25, (GOUT + GOUT_N) / 2, (_b - _a) * _L_ab, GOUT_N - GOUT, 0.5, _ra[0], _ra[1])
# Pignon ouest, percé au droit de la baie de sa lucarne (18 nov. 2026 : le pignon passait devant la vitre). On le découpe en
# bandes verticales (abscisse s de D2 à A2) : bandes pleines de part et d'autre de la baie, et sous / au-dessus de la baie.
_pg_top = lambda s: GOUT + (FAITE - GOUT) * s / 0.5 if s <= 0.5 else FAITE + (GOUT_N - FAITE) * (s - 0.5) / 0.5
_pg_dl = 0.4 / math.hypot(A2[0] - D2[0], A2[1] - D2[1])                        # demi-largeur de la baie (0,8 m)
_pg_hb = (GOUT + GOUT_N) / 2 - 0.25 + 0.72                                    # bas et haut de la baie (allège 0,72 m, 1,7 m)
_pg_ht = _pg_hb + 1.7
for _a, _b, _trou in ((0.0, T_OUEST - _pg_dl, False), (T_OUEST - _pg_dl, 0.5, True), (0.5, T_OUEST + _pg_dl, True), (T_OUEST + _pg_dl, 1.0, False)):
    _pa, _pb = mil(D2, A2, _a), mil(D2, A2, _b)
    if _trou:
        rehausse.face([(*_pa, GOUT), (*_pb, GOUT), (*_pb, _pg_hb), (*_pa, _pg_hb)])
        rehausse.face([(*_pa, _pg_ht), (*_pb, _pg_ht), (*_pb, _pg_top(_b)), (*_pa, _pg_top(_a))])
    else:
        rehausse.face([(*_pa, GOUT), (*_pb, GOUT), (*_pb, _pg_top(_b)), (*_pa, _pg_top(_a))])
pierre.boite(r1[0], r1[1], FAITE + 0.45, 0.5, 0.9, 0.5, ux, uz)
pierre.boite(r1[0], r1[1], FAITE + 0.95, 0.64, 0.12, 0.64, ux, uz)
rehausse.fini()
deplier_murs()
m1, m2 = mil(PV[0], PV[3]), mil(PV[1], PV[2])
# Pente de croupe est affinée d'après LiDAR (64,6° au lieu de 70°) et photos : faîtage plus court (finissant à 60% au lieu de 70%)
s1, s2 = mil(m1, m2, 0.32), mil(m1, m2, 0.60)
# 13 nov. 2026 : faîtage prolongé vers l'est (0,67 au lieu de 0,60, ~0,7 m). Les deux photos lointaines calées placent le
# bout est du faîtage 0,6 à 0,9 m plus à l'est ; la croupe est passe ainsi à ~66,5°, la pente mesurée dans le nuage.
s2 = mil(m1, m2, 0.67)
# 13 nov. 2026 (photo de l'étang recadrée, calée) : LiDAR hors épis, points à plus de 141,0 m de x = 12,48 à 16,32 m ;
# faîtage 141,3 m (sommet 141,39 m). Le faîtage va donc de 0,335 à 0,72 (au lieu de 0,32 à 0,67).
s1, s2 = mil(m1, m2, 0.335), mil(m1, m2, 0.72)
# Égout affiné : débord sur la corniche (0,28 m) pour couvrir le nu du mur et descendre vers le chéneau
_pux, _puz = (PV[1][0] - PV[0][0], PV[1][1] - PV[0][1])
_L = math.hypot(_pux, _puz)
_pux, _puz = _pux / _L, _puz / _L
_pnx, _pnz = -_puz, _pux
if _pnz > 0:
    _pnx, _pnz = -_pnx, -_pnz
_pex, _pez = -_pnz, _pnx
if _pex < 0:
    _pex, _pez = -_pex, -_pez
_deb = PV_DEB          # 12 nov. 2026 : 0,45 m mesuré (au lieu de 0,28 m)
# Faîtage décalé vers le nord (pan sud plus bas, nuage Route 72)
s1 = (s1[0] + _pnx * PV_FAITE_NORD, s1[1] + _pnz * PV_FAITE_NORD)
s2 = (s2[0] + _pnx * PV_FAITE_NORD, s2[1] + _pnz * PV_FAITE_NORD)
PV_T = [
    (PV[0][0] - _pex * _deb + _pnx * _deb, PV[0][1] - _pez * _deb + _pnz * _deb),
    (PV[1][0] + _pex * _deb + _pnx * _deb, PV[1][1] + _pez * _deb + _pnz * _deb),
    (PV[2][0] + _pex * _deb - _pnx * _deb, PV[2][1] + _pez * _deb - _pnz * _deb),
    (PV[3][0] - _pex * _deb - _pnx * _deb, PV[3][1] - _pez * _deb - _pnz * _deb),
]
_hb = (PV_BORD_N, PV_BORD_N, PV_BORD_S, PV_BORD_S)    # bord bas : coins nord-ouest, nord-est, sud-est, sud-ouest
# 13 nov. 2026 : toit « épaté » (remarques de Hugues). Les pans ne sont pas plats : une courbe douce et continue, plus
# raide en haut, qui s'adoucit vers le bord bas. Arête nord-est mesurée sur la vue Google du haut de l'allée (calée) :
# sur la droite égout-faîtage en haut, 0,5-0,8 m dessous dans la moitié basse. Profil retenu, t = 0 au bord bas et 1 au
# faîtage (dans le plan, de chaque coin vers son bout de faîtage) : hauteur = t - COURBE * t * (1 - t)^3
# (pente au bord bas ~1/3 de la pente moyenne, pas d'angle). Bord bas, débord et faîtage inchangés (mesurés).
COURBE, N_COURBE = 0.67, 12
_prof = lambda t: t - COURBE * t * (1 - t) ** 3


def toit_courbe(bas, h_bas, haut, h_haut, n=N_COURBE, prof=_prof, coupe=None):
    """Toit à pans courbes : bas = coins du bord (dans l'ordre du tour), haut = le bout du faîtage (ou la pointe) vers
    lequel monte chaque coin, h_bas = altitude de chaque coin, h_haut = faîtage, prof = profil (0 au bord, 1 en haut).
    coupe = (face_idx, u0, u1, k_max) optionnel : ouvre une découpe rectangulaire au pied d'un pan (ex. lucarne passante)."""
    anneau = lambda t: [(b_[0] + t * (h_[0] - b_[0]), b_[1] + t * (h_[1] - b_[1]), z_ + prof(t) * (h_haut - z_))
                        for b_, h_, z_ in zip(bas, haut, h_bas)]
    lerp3 = lambda p, q, u: (p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1]), p[2] + u * (q[2] - p[2]))
    m_ = len(bas)
    for k_ in range(n):
        a_, b_ = anneau(k_ / n), anneau((k_ + 1) / n)
        for i_ in range(m_):
            j_ = (i_ + 1) % m_
            if coupe is not None and i_ == coupe[0] and k_ < coupe[3]:
                _, u0, u1, _ = coupe
                ardoise.face([a_[i_], lerp3(a_[i_], a_[j_], u0), lerp3(b_[i_], b_[j_], u0), b_[i_]])
                ardoise.face([lerp3(a_[i_], a_[j_], u1), a_[j_], b_[j_], lerp3(b_[i_], b_[j_], u1)])
            elif k_ == n - 1 and haut[i_] is haut[j_]:          # croupe : se termine en pointe au bout du faîtage
                ardoise.face([a_[i_], a_[j_], b_[i_]])
            else:
                ardoise.face([a_[i_], a_[j_], b_[j_], b_[i_]])


toit_courbe(PV_T, _hb, (s1, s2, s2, s1), PV_SOMMET)
# 13 nov. 2026 : un essai de cône courbe (mesuré sur la contre-plongée Google, sans doute déformée par l'objectif) a été
# abandonné : Hugues, sur le rendu, « beaucoup trop convexe ». Le cône droit est le plus proche de la réalité.
def cone_coupe(tr, cap, n=48, demi_l=0.62, h_coupe=0.6):
    """Cône d'ardoise d'une tour ronde, découpé au pied au droit de la lucarne (18 nov. 2026) : la lucarne est désormais à
    l'aplomb des baies (face dans le plan du mur), et le bas du cône passait devant le bas de son volet. Sur la largeur de
    la lucarne (demi_l, maçonnerie comprise), le cône ne commence qu'à h_coupe au-dessus de l'égout, derrière la lucarne."""
    bas, haut, R = tr['gout'] + 0.05, tr['sommet'], tr['r'] + 0.1
    da = math.asin(demi_l / tr['r'])
    angles = sorted({2 * math.pi * k / n for k in range(n)} | {(cap - da) % (2 * math.pi), (cap + da) % (2 * math.pi)})
    dans = lambda a: abs((a - cap + math.pi) % (2 * math.pi) - math.pi) < da - 1e-6
    for a0, a1 in zip(angles, angles[1:] + [angles[0] + 2 * math.pi]):
        h0 = bas + (h_coupe if dans((a0 + a1) / 2) else 0.0)
        r0 = R * (haut - h0) / (haut - bas)
        p = lambda a, r_, h_: (tr['x'] + math.cos(a) * r_, tr['z'] + math.sin(a) * r_, h_)
        ardoise.face([p(a0, r0, h0), p(a1, r0, h0), (tr['x'], tr['z'], haut)])
    ardoise.face([(tr['x'] + math.cos(a) * R, tr['z'] + math.sin(a) * R, bas) for a in angles])   # fond, comme avant


cone_coupe(TOUR, CAP_NO_NORD)
# Hugues, 10 nov. 2026 : les deux tours ouest n'ont pas de pointe de faîtage (épis de zinc retirés)
for s in (s1, s2):
    zinc.cone(s[0], s[1], PV_SOMMET - 0.2, PV_SOMMET + 0.9, 0.13, 0.03, 8)


def corniche(p, q, alt):
    ax, az = q[0] - p[0], q[1] - p[1]
    l = math.hypot(ax, az)
    ax, az = ax / l, az / l
    m = mil(p, q)
    pierre.boite(m[0], m[1], alt - 0.1, l + 0.24, 0.16, 0.42, ax, az)
    pierre.boite(m[0], m[1], alt + 0.05, l + 0.44, 0.13, 0.66, ax, az)
    zinc.boite(m[0], m[1], alt + 0.15, l + 0.5, 0.05, 0.76, ax, az)


# Corniche nord : coupée au droit des quatre lucarnes passantes
_bords = [0.0]
for _t, _demi in zip(sorted(TRAVEES, reverse=True), (0.6, 0.95, 0.95, 0.95)):
    _s = math.hypot(corps_nord(_t)[0] - A2[0], corps_nord(_t)[1] - A2[1]) / math.hypot(B[0] - A2[0], B[1] - A2[1])
    _d = _demi / math.hypot(B[0] - A2[0], B[1] - A2[1])
    _bords += [_s - _d, _s + _d]
_bords.append(1.0)


def debord(p, q, z_mur, z_bord, deb):
    """Bas du toit qui déborde du mur (12 nov. 2026) : bande d'ardoise du nu du mur (z_mur) au bord (z_bord), deb m dehors."""
    a1, a2, b1, b2 = rep(p, q)
    ardoise.face([(*p, z_mur), (*q, z_mur), (q[0] + b1 * deb, q[1] + b2 * deb, z_bord), (p[0] + b1 * deb, p[1] + b2 * deb, z_bord)])


for _a, _b in zip(_bords[::2], _bords[1::2]):
    corniche(mil(A2, B, _a), mil(A2, B, _b), CORN_N)
    debord(mil(A2, B, _a), mil(A2, B, _b), GOUT_N, BORD_N, DEB_C)
corniche(C, D2, CORN_S)
debord(C, D2, GOUT, BORD_S, DEB_C)
corniche(D2, A2, GOUT)
# 13 nov. 2026 (Hugues : « de grosses corniches pour la tour de l'escalier ») : photo du sud-est calée, la corniche est
# une bande mince (~0,2 m de haut) qui ressort à peine du mur, et le bord du toit déborde par-dessus d'environ 0,2 m
# (le toit courbe, plus plat en bas, laissait sortir la grosse corniche générique au-dessus des ardoises).
ES_DEB = 0.2
for i in range(4):
    _p, _q = ES[i], ES[(i + 1) % 4]
    _ax, _az = _q[0] - _p[0], _q[1] - _p[1]
    _ll = math.hypot(_ax, _az)
    _m = mil(_p, _q)
    pierre.boite(_m[0], _m[1], ES_GOUT - 0.12, _ll + 0.24, 0.2, 0.24, _ax / _ll, _az / _ll)
# Toit de la tour d'escalier : faîtage un peu plus large au sommet avec deux épis (Commentaire 9)
e1, e2 = mil(ES[0], ES[3]), mil(ES[1], ES[2])
s3, s4 = mil(e1, e2, 0.34), mil(e1, e2, 0.66)    # 13 nov. 2026 : faîtage de 1,7 m (LiDAR 1,69 m, photo de l'étang 1,65 m)
# 13 nov. 2026 : même courbe douce qu'au pavillon (demande de Hugues). Photo de l'étang calée : les arêtes sud-ouest et
# nord-est descendent à 2,8-3,1 m/m entre 138,7 et 135,4 m, plus raide que la droite égout-faîtage (2,2 m/m) : le pan
# s'adoucit plus bas, dans la partie cachée par le toit du corps. Égout (132,8 m) et faîtage inchangés.
_cx_es, _cz_es = sum(p_[0] for p_ in ES) / 4, sum(p_[1] for p_ in ES) / 4
_es_bord = []                                         # bord du toit : coins poussés de ES_DEB vers l'extérieur sur les deux côtés
for i_ in range(4):
    p_, a_, b_ = ES[i_], ES[i_ - 1], ES[(i_ + 1) % 4]
    ua_ = ((p_[0] - a_[0]) / _l(a_, p_), (p_[1] - a_[1]) / _l(a_, p_))
    ub_ = ((p_[0] - b_[0]) / _l(b_, p_), (p_[1] - b_[1]) / _l(b_, p_))
    _es_bord.append((p_[0] + ES_DEB * (ua_[0] + ub_[0]), p_[1] + ES_DEB * (ua_[1] + ub_[1])))
toit_courbe(_es_bord, (ES_GOUT,) * 4, (s3, s4, s4, s3), ES_SOMMET)
for s_ in (s3, s4):
    zinc.cone(s_[0], s_[1], ES_SOMMET - 0.15, ES_SOMMET + 0.95, 0.09, 0.02, 8)
    pierre.cone(s_[0], s_[1], ES_SOMMET + 0.2, ES_SOMMET + 0.36, 0.10, 0.10, 8)
# Deux petites baies carrées à encadrement de pierre, côté est près de la tourelle
for alt in (121.7, 125.2):
    baie('es', ES[1], ES[2], 0.14, alt, 0.42, 0.55, double=False, traverse=False, saillies=False)
# Commentaires 6 et 7 : les pierres d'angle de la tour d'escalier ne sortent pas en relief (supprimées)

# Tour sud-ouest
cone_coupe(TOUR_SO, CAP_SO_SUD)
pierre.cone(TOUR_SO['x'], TOUR_SO['z'], TOUR_SO['gout'] - 0.3, TOUR_SO['gout'] + 0.05, TOUR_SO['r'] + 0.3, TOUR_SO['r'] + 0.42, 48)
pierre.cone(TOUR_SO['x'], TOUR_SO['z'], TOUR_SO['gout'] - TR_CORDON, TOUR_SO['gout'] - TR_CORDON + 0.2, TOUR_SO['r'] + 0.13, TOUR_SO['r'] + 0.13, 48)

# Tour octogonale : toit pyramidal à 8 pans, corniche, mâchicoulis et bandeau orientés avec l'octogone
COINS_OC_TOIT = coins_octogone(TOUR_OC['x'], TOUR_OC['z'], TOUR_OC['r'] + 0.32, ANG_SUD)
# 13 nov. 2026 (Hugues : « la pointe prend un angle plus fin en haut », puis sur le rendu : « au niveau de la pointe
# c'est un peu convexe mais à part ça c'est tout droit ») : pans droits, sauf le dernier tiers qui se resserre un peu
# vers la pointe (au plus ~0,15 m sous la droite). Un premier essai (t^1,6, mesuré sur une photo proche, sans doute
# déformée par l'objectif) était beaucoup trop courbe.
_pointe = (TOUR_OC['x'], TOUR_OC['z'])
# 19 nov. 2026 (Hugues) : toit strictement droit sur les 80 % inférieurs de l'arête (t <= 0,80), puis prend
# progressivement de l'angle sur les 20 % supérieurs jusqu'à la pointe (raccord C1 sans inflexion).
_prof_oc = lambda t: 0.92 * t if t <= 0.80 else 0.92 * t + 0.08 * ((t - 0.80) / 0.20) ** 2
# 19 nov. 2026 : découpe au pied du pan sud (face 7) au droit de la lucarne passante (largeur 1,18 m sur 2,35 m -> u=0,27..0,73, k<5)
toit_courbe(COINS_OC_TOIT, (TOUR_OC['gout'] + 0.05,) * 8, (_pointe,) * 8, TOUR_OC['sommet'], n=20, prof=_prof_oc, coupe=(7, 0.27, 0.73, 5))
for i_ in range(8):
    p_o, q_o = COINS_OC[i_], COINS_OC[(i_ + 1) % 8]
    # Corniche à mâchicoulis : 7 consoles sur les 7 pans pleins ; sur la face sud (i_ == 7), la lucarne passante (1,18 m)
    # interrompt les mâchicoulis en ne laissant que 2 consoles + 1 arche trilobée de chaque côté (photo machicoulis-detail).
    if i_ == 7:
        l_oc_face = math.hypot(q_o[0] - p_o[0], q_o[1] - p_o[1])
        f_aile = max(0.18, (l_oc_face - 1.18) / (2.0 * l_oc_face))
        q_mid = (q_o[0] + f_aile * (p_o[0] - q_o[0]), q_o[1] + f_aile * (p_o[1] - q_o[1]))
        p_mid = (p_o[0] + f_aile * (q_o[0] - p_o[0]), p_o[1] + f_aile * (q_o[1] - p_o[1]))
        fenetres.machicoulis_face(pierre, vitre, zinc, q_o, q_mid, TOUR_OC['gout'], n_corbeaux=2, trous_boulin=False)
        fenetres.machicoulis_face(pierre, vitre, zinc, p_mid, p_o, TOUR_OC['gout'], n_corbeaux=2, trous_boulin=False)
    else:
        fenetres.machicoulis_face(pierre, vitre, zinc, q_o, p_o, TOUR_OC['gout'], n_corbeaux=7)
    # Bandeau horizontal à mi-hauteur sous le dernier niveau
    m_b = mil(p_o, q_o)
    ax_o, az_o = q_o[0] - p_o[0], q_o[1] - p_o[1]
    l_o = math.hypot(ax_o, az_o)
    pierre.boite(m_b[0], m_b[1], BANDEAU_R2, l_o + 0.16, 0.18, 0.22, ax_o / l_o, az_o / l_o)   # bandeau R+1/R+2 commun
fenetres.epi_faitage(zinc, TOUR_OC['x'], TOUR_OC['z'], TOUR_OC['sommet'], style='octogonale')

# Tourelle de brique en encorbellement : ressort moins (Commentaire 16) et toit plus pointu (Commentaire 8)
TR_R, TR_PIED, TR_GOUT, TR_SOMMET = 0.78, 126.9, 135.2, 139.6
TR_R = 0.9    # 13 nov. 2026 (Hugues) : tourelle un peu plus large (rayon 0,78 -> 0,9 m)
TR_SOMMET = 139.2    # 13 nov. 2026 : pointe ~0,4 m plus basse sur la photo sud lointaine calée (outils/caler_photo.py)
_s1, _s2 = rep(D, C)[2:]                                 # vers le sud, perpendiculaire à la façade sud
tx_ = ES[1][0] + _ex * 0.52 * TR_R + _s1 * 0.48 * TR_R
tz_ = ES[1][1] + _ez * 0.52 * TR_R + _s2 * 0.48 * TR_R
# Cul-de-lampe : tourné multi-anneaux 6 assises en encorbellement sous le fût de brique
pierre.revolution(tx_, tz_, TR_PIED, fenetres.profil_cul_de_lampe_tourelle, cotes=28)
brique.cone(tx_, tz_, TR_PIED, TR_GOUT, TR_R, TR_R, 32)
pierre.cone(tx_, tz_, 133.1, 133.26, TR_R + 0.04, TR_R + 0.04, 32)      # bandeau sous la meurtrière
pierre.cone(tx_, tz_, TR_GOUT - 0.15, TR_GOUT + 0.04, TR_R + 0.07, TR_R + 0.13, 32)
ardoise.cone(tx_, tz_, TR_GOUT, TR_SOMMET, TR_R + 0.15, 0, 32)
fenetres.epi_faitage(zinc, tx_, tz_, TR_SOMMET, style='tourelle')


def baie_brique(cap_, alt, l, h):
    """Baie de la tourelle : encadrement harpé au nu de la brique (sans saillie exagérée)."""
    ux_, uz_, nx_, nz_ = -math.sin(cap_), math.cos(cap_), math.cos(cap_), math.sin(cap_)
    x_, z_ = tx_ + nx_ * (TR_R - 0.02), tz_ + nz_ * (TR_R - 0.02)
    vitre.boite(x_ - nx_ * 0.08, z_ - nz_ * 0.08, alt, l, h, 0.02, ux_, uz_)
    blanc.boite(x_ - nx_ * 0.06, z_ - nz_ * 0.06, alt, 0.03, h, 0.03, ux_, uz_)
    y_, k_ = alt - h / 2, 0
    while y_ < alt + h / 2 - 0.05:
        hb = min(0.24, alt + h / 2 - y_)
        lb = 0.22 if k_ % 2 else 0.14
        for s in (-1, 1):
            pierre.boite(x_ + ux_ * s * (l / 2 + lb / 2) - nx_ * 0.02, z_ + uz_ * s * (l / 2 + lb / 2) - nz_ * 0.02, y_ + hb / 2, lb, hb, 0.08, ux_, uz_)
        y_ += hb
        k_ += 1
    pierre.boite(x_ - nx_ * 0.02, z_ - nz_ * 0.02, alt + h / 2 + 0.09, l + 0.32, 0.18, 0.09, ux_, uz_)   # linteau
    pierre.boite(x_, z_, alt - h / 2 - 0.06, l + 0.28, 0.12, 0.12, ux_, uz_)   # appui


for cap_ in (0.4,):                                      # vers le sud-est, face au parterre des ifs
    baie_brique(cap_, 129.5, 0.38, 1.25)
    baie_brique(cap_, 132.05, 0.38, 1.15)
    baie_brique(cap_, 134.3, 0.12, 0.8)                  # meurtrière sous la corniche
# Corniche du pavillon : coupée au droit de la lucarne nord (sur l'axe cx, cz)
_p_len = math.hypot(PV[1][0] - PV[0][0], PV[1][1] - PV[0][1])
_t_luc = 1.0 - 0.384
_d_luc = 0.95 / _p_len
corniche(PV[0], mil(PV[0], PV[1], _t_luc - _d_luc), PV_CORN_N)
corniche(mil(PV[0], PV[1], _t_luc + _d_luc), PV[1], PV_CORN_N)
corniche(PV[1], PV[2], (PV_CORN_N + PV_CORN_S) / 2)
# Sud : coupée au droit de la lucarne sud, désormais au nu du mur (13 nov. 2026)
_t_ls = 1.0 - T_PAV_SUD
corniche(PV[2], mil(PV[2], PV[3], _t_ls - _d_luc), PV_CORN_S)
corniche(mil(PV[2], PV[3], _t_ls + _d_luc), PV[3], PV_CORN_S)
corniche(PV[3], PV[0], (PV_CORN_N + PV_CORN_S) / 2)
pierre.cone(TOUR['x'], TOUR['z'], TOUR['gout'] - 0.3, TOUR['gout'] + 0.05, TOUR['r'] + 0.3, TOUR['r'] + 0.42, 48)
pierre.cone(TOUR['x'], TOUR['z'], TOUR['gout'] - TR_CORDON, TOUR['gout'] - TR_CORDON + 0.2, TOUR['r'] + 0.13, TOUR['r'] + 0.13, 48)

# Gargouille de pierre à l'angle sud-est du pavillon, juste sous la corniche : elle sort d'environ 1,0 m en diagonale (photo
# 2026-hugues-octogonale-pavillon-sud-gargouille ; silhouette seule : corps bosselé dessous, cou relevé, deux oreilles et gueule ouverte)
_gx, _gz = PV[2][0] - (PV[0][0] + PV[2][0]) / 2, PV[2][1] - (PV[0][1] + PV[2][1]) / 2
_gl = math.hypot(_gx, _gz)
_gx, _gz = _gx / _gl, _gz / _gl
fenetres.gargouille_chimere(pierre, vitre, PV[2][0], PV[2][1], PV_CORN_S - 0.30, _gx, _gz)

# Cheminées du corps : les deux souches ouest se font face nord-sud (la nord carrée, la sud rectangulaire axe N-S ci-dessus).
# Celles du faîtage sont rectangulaires (fines vues du nord/sud, 0,6 x 1,3 m), la plus à l'ouest plus petite,
# plus celle de noue et la grande souche est du pavillon.
# 13 nov. 2026 : centres et sommets recalés sur le LiDAR (points à moins de 0,3 m du plus haut, dans 1,2 m autour) ; la
# souche ouest nord est la carrée (Hugues) ; la grande souche est du pavillon culmine à 139,9 m (et non 140,6 m : Hugues,
# « la cheminée la plus à l'est est trop haute ») et elle est plus large d'est en ouest (photo nord lointaine, ~1,35 m).
# Le dernier argument est le haut de la brique : le couronnement monte 0,31 m plus haut (sommet LiDAR - 0,3 m).
for x, z, l, p_, s in ((-8.14, -0.38, 0.85, 0.85, 138.0), (-1.06, 0.44, 0.6, 1.3, 137.95), (3.31, -0.44, 0.6, 1.3, 138.0),
                       (10.1, -3.81, 0.6, 1.3, 137.98), (17.94, -5.73, 1.0, 1.0, 139.25)):
    # Souche est du pavillon : les photos lointaines calées (nord et sud) la montrent plus basse et moins large que le
    # LiDAR seul ne le laissait croire (le plus haut point, 139,87 m, est sans doute le bord d'un couronnement) : couronnement ~139,55 m.
    cheminee(x, z, l, p_, s, type_=('B' if x > 15 else 'A'))   # la grande souche est du pavillon : brique seule
# Souche de brique sur le cône de la tour sud-ouest, côté est (photo sud-est de Hugues, 13 nov. 2026) ; LiDAR : bosse à
# 136,3 m vers (-12,3 ; 6,6), à 2 m du centre de la tour
cheminee(-12.3, 6.6, 0.9, 0.6, 135.95, type_='B')   # sommet de la brique ; couronnement jusqu'à ~136,3 m
for t in (0.29, 0.53, 0.995):
    x, z = corps_nord(t)
    zinc.cone(x + nx * 0.13, z + nz * 0.13, 122.3, GOUT, 0.05, 0.05, 8)

# --- Porte en plein cintre --------------------------------------------------------------------------------
px, pz = corps_nord(PORTE)
sol_p = 122.5
fenetres.porte_nord(px, pz, sol_p, ux, uz, nx, nz)   # construction dans fenetres.py (partagée avec le banc d'éléments)

# Perron
marches = Lot('marches', MAT['marche'])
for l, pr, y in ((3.6, 1.3, 122.45), (3.2, 0.9, 122.6), (2.9, 0.5, 122.75)):
    marches.boite(px + nx * pr / 2, pz + nz * pr / 2, y, l, 0.16, pr, ux, uz)
marches.fini(0.01)

# --- Pour les vues de contrôle seulement : le vrai relief, le gravier et les ifs ---------------------------
texte = open(os.path.join(os.path.dirname(RACINE), 'maquette-3d', 'donnees.js') if not os.path.exists(os.path.join(RACINE, 'donnees.js')) else os.path.join(RACINE, 'donnees.js'), encoding='utf-8').read()
DON = json.loads(texte[texte.index('window.RENAUDIERE = ') + 20:texte.rindex(';')])
T = DON['terrain']
alt16 = base64.b64decode(T['donnees'])
def alti(x, z):
    u = (x - T['ouest']) / (T['est'] - T['ouest']) * (T['l'] - 1)
    v = (z - T['nord']) / (T['sud'] - T['nord']) * (T['h'] - 1)
    i, j = max(0, min(T['l'] - 2, int(u))), max(0, min(T['h'] - 2, int(v)))
    a_, b_ = u - i, v - j
    g = lambda ii, jj: int.from_bytes(alt16[(jj * T['l'] + ii) * 2:(jj * T['l'] + ii) * 2 + 2], 'little') / 100 + T['base']
    return g(i, j) * (1 - a_) * (1 - b_) + g(i + 1, j) * a_ * (1 - b_) + g(i, j + 1) * (1 - a_) * b_ + g(i + 1, j + 1) * a_ * b_
DECALAGE[:] = [0, 0]  # le décor est déjà dans le repère du LiDAR
decor = []
sol = Lot('pelouse', MAT['pelouse'])
vs, N_ = {}, 150
for i in range(N_ + 1):
    for j in range(N_ + 1):
        x_, z_ = -130 + i * 260 / N_, -130 + j * 260 / N_
        vs[i, j] = sol.bm.verts.new(V3(x_, z_, alti(x_, z_) - 0.04))
for i in range(N_):
    for j in range(N_):
        sol.bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
ob_sol = sol.fini()
for f_ in ob_sol.data.polygons:
    f_.use_smooth = True
decor.append(ob_sol)
gr = Lot('gravier', MAT['gravier'])
gx, gz = mil(B, A, 0.5)
DECALAGE[:] = D0  # la bande de gravier suit la façade nord
gr.boite(gx + nx * 4.4, gz + nz * 4.4, alti(gx + nx * 4.4 + D0[0], gz + nz * 4.4 + D0[1]) - 0.02, 38, 0.2, 8.8, ux, uz)
DECALAGE[:] = [0, 0]
for al in DON.get('allees', []):
    for (ax_, az_), (bx_, bz_) in zip(al['points'], al['points'][1:]):
        l_ = math.hypot(bx_ - ax_, bz_ - az_)
        for k in range(int(l_ // 3) + 1):
            t_ = (k + 0.5) / (int(l_ // 3) + 1)
            cx_, cz_ = ax_ + (bx_ - ax_) * t_, az_ + (bz_ - az_) * t_
            gr.boite(cx_, cz_, alti(cx_, cz_) - 0.02, l_ / (int(l_ // 3) + 1) + 0.1, 0.2, al['largeur'], (bx_ - ax_) / l_, (bz_ - az_) / l_)
decor.append(gr.fini())
DECALAGE[:] = D0  # les hortensias font partie du château exporté
# 11 nov. 2026 (Hugues) : les hortensias ne vont pas aussi loin sur le perron (départ à t=0.47 au lieu de 0.43)
massifs = [(0.11, 0.29, 4), (0.47, 0.955, 14)]
fe, fl = Lot('hortensias', MAT['feuille']), Lot('fleurs', MAT['fleur'])
for t0, t1, nb in massifs:
    for i in range(nb):
        t = t0 + (t1 - t0) * (i + 0.5) / nb
        x, z = corps_nord(t)
        d = 0.95 + ((i * 0.618) % 1) * 0.2
        x1, z1 = x + nx * d, z + nz * d
        r = 0.62 + ((i * 0.37) % 1) * 0.26
        o = bmesh.ops.create_icosphere(fe.bm, subdivisions=2, radius=r)
        for v in o['verts']:
            n = v.co.normalized()
            v.co *= 1 + 0.1 * math.sin(n.x * 7 + i) * math.cos(n.y * 6) + 0.08 * math.sin(n.z * 11 + i * 2)
            v.co += V3(x1, z1, 122.3 + r * 0.72)
        for k in range(22):
            a0 = i * 2.4 + k * 2.39996
            hy = 0.1 + (k / 22) * 0.82
            rr = math.sqrt(1 - hy * hy)
            q = bmesh.ops.create_icosphere(fl.bm, subdivisions=1, radius=0.085 + (k % 3) * 0.018)
            for v in q['verts']:
                v.co += V3(x1 + math.cos(a0) * rr * r * 1.04, z1 + math.sin(a0) * rr * r * 1.04, 122.3 + r * 0.72 + hy * r * 0.96)
fe.fini()
fl.fini()
# Perron ouest : palier au niveau du seuil, puis marches jusqu'au sol LiDAR (122,5 m au pied du mur, 121,5 m à 4 m)
sol_d = lambda x, z: alti(x + D0[0], z + D0[1])
po = Lot('perron_ouest', MAT['marche'])
LARG_P, GIRON = 2.3, 0.36
po.boite(xo_ + b1_ * 0.55, zo_ + b2_ * 0.55, (SEUIL_OUEST + sol_d(xo_ + b1_ * 0.55, zo_ + b2_ * 0.55) - 0.3) / 2,
         LARG_P, SEUIL_OUEST - sol_d(xo_ + b1_ * 0.55, zo_ + b2_ * 0.55) + 0.3, 1.1, a1_, a2_)
fin_ = sol_d(xo_ + b1_ * 3.2, zo_ + b2_ * 3.2)
n_m = max(1, round((SEUIL_OUEST - fin_) / 0.17))
for k in range(n_m):
    d_ = 1.1 + GIRON * (k + 0.5)
    haut_ = SEUIL_OUEST - (SEUIL_OUEST - fin_) * (k + 1) / (n_m + 1)
    bas_ = sol_d(xo_ + b1_ * d_, zo_ + b2_ * d_) - 0.3
    po.boite(xo_ + b1_ * d_, zo_ + b2_ * d_, (haut_ + bas_) / 2, LARG_P, haut_ - bas_, GIRON, a1_, a2_)
po.fini(0.01)


# Buis taillés de part et d'autre du perron ouest, en rampe le long des marches puis autour du pied des deux tours
def dans_corps(x, z):
    poly, r_ = [A2, B, C, D2], False
    for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            r_ = not r_
    return r_


MAT['buis'] = m_uni('buis', (0.025, 0.078, 0.022), 0.88)
buis = Lot('buis', MAT['buis'])
E_BUIS, RECUL = 0.85, 0.48


def haie_continue(pts_xyh):
    """Ruban continu ancré au sol avec sommet légèrement chanfreiné (sans arêtes de boîtes)."""
    if len(pts_xyh) < 2:
        return
    anneaux = []
    demi = E_BUIS / 2
    chanf = 0.12
    for idx, (x, z, alt_h) in enumerate(pts_xyh):
        if idx == 0:
            tx, tz = pts_xyh[1][0] - x, pts_xyh[1][1] - z
        elif idx == len(pts_xyh) - 1:
            tx, tz = x - pts_xyh[idx - 1][0], z - pts_xyh[idx - 1][1]
        else:
            tx, tz = pts_xyh[idx + 1][0] - pts_xyh[idx - 1][0], pts_xyh[idx + 1][1] - pts_xyh[idx - 1][1]
        lt = math.hypot(tx, tz) or 1.0
        nx_, nz_ = -tz / lt, tx / lt
        bas = sol_d(x, z) - 0.35
        haut = max(bas + 0.55, alt_h)
        # 6 points par section : bas gauche, épaule gauche, sommet gauche, sommet droit, épaule droite, bas droit
        sec = [
            buis.bm.verts.new(V3(x - nx_ * demi, z - nz_ * demi, bas)),
            buis.bm.verts.new(V3(x - nx_ * demi, z - nz_ * demi, haut - chanf)),
            buis.bm.verts.new(V3(x - nx_ * (demi - chanf), z - nz_ * (demi - chanf), haut)),
            buis.bm.verts.new(V3(x + nx_ * (demi - chanf), z + nz_ * (demi - chanf), haut)),
            buis.bm.verts.new(V3(x + nx_ * demi, z + nz_ * demi, haut - chanf)),
            buis.bm.verts.new(V3(x + nx_ * demi, z + nz_ * demi, bas)),
        ]
        anneaux.append(sec)
    for r0, r1 in zip(anneaux, anneaux[1:]):
        for k in range(6):
            k1 = (k + 1) % 6
            buis.bm.faces.new((r0[k], r1[k], r1[k1], r0[k1]))
    buis.bm.faces.new(tuple(reversed(anneaux[0])))
    buis.bm.faces.new(tuple(anneaux[-1]))


bord_rampe = LARG_P / 2 + E_BUIS / 2 + 0.04
d_bas_marches = 1.1 + GIRON * n_m
for tr_, s_ in ((TOUR, 1), (TOUR_SO, -1)):
    # 1. Rampe de buis longeant le côté des marches du perron ouest (du bas des marches vers le palier)
    rampe = []
    for k in range(7):
        t_r = k / 6
        d_r = d_bas_marches * (1 - t_r) + 0.50 * t_r
        xr = xo_ + b1_ * d_r + a1_ * s_ * bord_rampe
        zr = zo_ + b2_ * d_r + a2_ * s_ * bord_rampe
        # Suit la pente réelle des marches (+0,65 m au-dessus de la marche / du sol)
        alt_marche = fin_ + (SEUIL_OUEST - fin_) * min(1.0, max(0.0, (d_bas_marches - d_r) / max(0.5, d_bas_marches - 1.1)))
        rampe.append((xr, zr, max(sol_d(xr, zr) + 0.80, alt_marche + 0.62)))

    # 2. Arc de buis épousant le pied ouest de la tour ronde
    R_ = tr_['r'] + RECUL
    arc = []
    for i in range(96):
        an = i / 96 * 2 * math.pi
        x_, z_ = tr_['x'] + math.cos(an) * R_, tr_['z'] + math.sin(an) * R_
        dx_t, dz_t = math.cos(an), math.sin(an)
        proj_est = dx_t * ux + dz_t * uz
        ok = (not dans_corps(x_, z_)
              and abs((x_ - xo_) * a1_ + (z_ - zo_) * a2_) > bord_rampe - 0.1
              and proj_est < -0.58)
        arc.append((an, x_, z_, ok))
    best, cur = [], []
    for an, x_, z_, ok in arc + arc:
        cur = cur + [(x_, z_)] if ok else []
        if len(cur) > len(best):
            best = cur[:96]
    # Orienter best depuis le point le plus proche du haut de la rampe vers l'extérieur de la tour
    p_haut = (rampe[-1][0], rampe[-1][1])
    if math.hypot(best[-1][0] - p_haut[0], best[-1][1] - p_haut[1]) < math.hypot(best[0][0] - p_haut[0], best[0][1] - p_haut[1]):
        best = list(reversed(best))

    # Profil supérieur de l'arc : raccord doux depuis le haut du perron puis horizontal à ~1,0 m au-dessus du sol (sous les fenêtres)
    alt_tour = min(SEUIL_OUEST - 0.15, sol_d(best[len(best) // 2][0], best[len(best) // 2][1]) + 1.02)
    arc_xyh = []
    for idx, (x_, z_) in enumerate(best):
        t_a = min(1.0, idx / max(1, len(best) * 0.25))
        alt_h = rampe[-1][2] * (1 - t_a) + alt_tour * t_a
        alt_h = max(sol_d(x_, z_) + 0.90, min(SEUIL_OUEST + 0.55, alt_h))
        arc_xyh.append((x_, z_, alt_h))

    # Continuité rampe + arc en un seul ruban lisse
    haie_continue(rampe + arc_xyh)
buis.fini()
DECALAGE[:] = [0, 0]  # les ifs sont tracés sur la photo IGN, déjà dans le repère du LiDAR
ifs_ = Lot('ifs', MAT['if_'])
for x_, z_, h_, r_, *_ in DON['ifs']:          # donnees.js peut ajouter des champs après le rayon
    ifs_.cone(x_, z_, alti(x_, z_), alti(x_, z_) + h_, r_ * 1.05, 0.02, 20)
decor.append(ifs_.fini())

# Pour le navigateur, pas de biseau sur la pierre : il triplait le poids du fichier (5,7 Mo) pour un détail invisible
for lot, b in ((pierre, 0 if GLB else 0.012), (blanc, 0), (vitre, 0), (ardoise, 0), (brique, 0.01), (zinc, 0), (bois, 0)):
    lot.fini(b)

# --- Lumière et caméra : ciel couvert, comme sur chateau-nord-face.jpg -------------------------------------
w = bpy.data.worlds.new('ciel')
w.use_nodes = True
scene.world = w
n = w.node_tree
ciel = n.nodes.new('ShaderNodeTexSky')
ciel.sky_type = 'HOSEK_WILKIE' if 'HOSEK_WILKIE' in [e.identifier for e in ciel.bl_rna.properties['sky_type'].enum_items] else ciel.sky_type
fond = n.nodes['Background']
gris = n.nodes.new('ShaderNodeRGB')
gris.outputs[0].default_value = (0.82, 0.86, 0.92, 1)
n.links.new(gris.outputs[0], fond.inputs['Color'])
fond.inputs['Strength'].default_value = 1.15
sun = bpy.data.lights.new('soleil', 'SUN')
sun.energy = 1.1
sun.color = (1.0, 0.97, 0.92)   # lumière du soleil légèrement chaude
sun.angle = math.radians(18)
sob = bpy.data.objects.new('soleil', sun)
scene.collection.objects.link(sob)
sob.rotation_euler = (math.radians(52), 0, math.radians(200))
cam = bpy.data.cameras.new('cam')
cam.lens = 30
co = bpy.data.objects.new('cam', cam)
scene.collection.objects.link(co)
scene.camera = co
VUES = {'nord': ((-6, -50), (0, 0, 129)), 'sud': ((2, 58), (1, 0, 128)), 'sud-ouest': ((-34, 34), (0, 0, 127)), 'est': ((48, 10), (12, -2, 128)), 'ouest': ((-46, 8), (-12, 2, 127)),
        # Mêmes points de vue que les photos de Hugues du 7 nov. 2026
        'photo-ouest-tours': ((-50, -16), (-14.5, 2, 128)), 'photo-tourelle': ((26, 15), (2, 4, 130.5)),
        'photo-nord-face': ((-11.3, -49.4), (-5, -4.8, 128)), 'photo-nord-allee': ((-14, -68), (-4, -4.8, 129))}

# --- Rendu sur la carte graphique -----------------------------------------------------------------------------
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for type_ in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = type_
        prefs.get_devices()
        util = [d for d in prefs.devices if d.type == type_]
        if util:
            for d in prefs.devices:
                d.use = d.type == type_
            scene.cycles.device = 'GPU'
            print('RENDU SUR', type_, [d.name for d in util])
            break
    except Exception as e:
        print('type indisponible', type_, e)
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'None'
if GLB:
    # --- Cuisson : la matière et les ombres douces sont écrites dans des images ----------------------------
    for o in list(decor):
        try:
            bpy.data.objects.remove(o)
        except Exception:
            pass
    decor.clear()
    sob.data.energy = 0
    gris.outputs[0].default_value = (1, 1, 1, 1)
    fond.inputs['Strength'].default_value = 1.0
    scene.cycles.samples = 48
    scene.render.bake.margin = 8
    scene.render.bake.use_pass_glossy = False
    scene.render.bake.use_pass_transmission = False
    vl = bpy.context.view_layer
    def actif(ob):
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        vl.objects.active = ob
    # On fige les baies et les biseaux, on réunit les murs
    for ob in [o for o in scene.objects if o.type == 'MESH']:
        if ob.hide_render:
            continue
        actif(ob)
        bpy.ops.object.convert(target='MESH')
    for ob in [o for o in scene.objects if o.type == 'MESH' and o.hide_render]:
        bpy.data.objects.remove(ob)
    murs_ = [o for o in scene.objects if o.name.startswith('mur_')]
    bpy.ops.object.select_all(action='DESELECT')
    for o in murs_:
        o.select_set(True)
    vl.objects.active = murs_[0]
    bpy.ops.object.join()
    murs_ob = vl.objects.active
    murs_ob.name = 'enduit'
    # Les tours rondes restent lisses, les angles des murs restent vifs
    for nom in ('enduit', 'ardoise', 'hortensias', 'fleurs'):
        actif(bpy.data.objects[nom])
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
        bpy.ops.object.convert(target='MESH')
    TAILLES = {} if VOLUMES else {'enduit': 4096, 'ardoise': 2048, 'pierre': 2048, 'brique': 1024}
    if DESSIN_MURS:
        # Les murs portent déjà leur dessin (murs-couleur.jpg, dépliage 'dessin') : on ne les recuit pas, le dessin reste net
        TAILLES.pop('enduit', None)
        nt_e = MAT['enduit'].node_tree
        for l_ in list(nt_e.links):
            if l_.to_socket.name == 'Normal':
                nt_e.links.remove(l_)
    for nom, taille in TAILLES.items():
        ob = bpy.data.objects[nom]
        actif(ob)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new('cuit_' + nom, taille, taille, alpha=False)
        img.colorspace_settings.name = 'sRGB'
        m = ob.data.materials[0]
        nt = m.node_tree
        noeud = nt.nodes.new('ShaderNodeTexImage')
        noeud.image = img
        nt.nodes.active = noeud
        if nom == 'pierre':
            # Couleur seule (sans ombres portées ni débruiteur) : évite les faces noires dans les moulures et le bruit rose/vert
            scene.cycles.use_denoising = False
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True, margin=16)
            scene.cycles.use_denoising = True
        else:
            bpy.ops.object.bake(type='COMBINED', use_clear=True, margin=8)
        # 17 nov. 2026 (Hugues : « pourquoi tous ces reflets noirs sur les fenêtres ? ») : le fond de l'image cuite restait
        # noir ; les petites pièces (listels des chambranles, traverses, pinacles) et le flou des mipmaps du navigateur
        # allaient le chercher et sortaient noires. On remplit le fond avec la teinte moyenne de la matière.
        import numpy as np
        px_ = np.empty(taille * taille * 4, dtype=np.float32)
        img.pixels.foreach_get(px_)
        px_ = px_.reshape(-1, 4)
        fond_ = px_[:, :3].sum(axis=1) < 0.015
        if (~fond_).any():
            px_[fond_, :3] = px_[~fond_, :3].mean(axis=0)
            img.pixels.foreach_set(px_.ravel())
            img.update()
        print('FOND', nom, round(float(fond_.mean()) * 100, 1), '% rempli', flush=True)
        img.file_format = 'JPEG'
        chemin = os.path.join(SORTIE, 'cuit_' + nom + '.jpg')
        img.filepath_raw = chemin
        img.save()
        # La matière définitive : l'image seule, avec une rugosité simple
        for x_ in list(nt.nodes):
            if x_ not in (noeud,) and x_.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'):
                nt.nodes.remove(x_)
        p_ = next(x_ for x_ in nt.nodes if x_.type == 'BSDF_PRINCIPLED')
        p_.inputs['Normal'].default_value = (0, 0, 0)
        nt.links.new(noeud.outputs['Color'], p_.inputs['Base Color'])
        p_.inputs['Roughness'].default_value = 0.9
        print('CUIT', nom, ob.data.polygons.__len__(), flush=True)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=82, use_selection=False, export_cameras=False, export_lights=False)
    print('EXPORT', GLB, os.path.getsize(GLB))
    print('TRIANGLES', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in scene.objects if o.type == 'MESH'})

if ELEVATIONS:
    # --- Élévations « papier » : vues orthographiques des façades, teintes pâles et traits noirs ---------------
    # Une élévation par façade, perpendiculaire au corps de logis, même échelle partout (50 px par mètre), plus
    # quatre vues de trois quarts. Les paramètres de chaque caméra sont écrits dans elevations.json, pour que
    # outils/grille_elevations.py y trace le quadrillage métrique.
    for o in list(decor):
        try:
            bpy.data.objects.remove(o)
        except Exception:
            pass
    decor.clear()
    DECALAGE[:] = D0
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    gris.outputs[0].default_value = (1, 1, 1, 1)
    fond.inputs['Strength'].default_value = 1.0
    for m_ in bpy.data.materials:
        p_ = m_.node_tree.nodes.get('Principled BSDF') if m_.node_tree else None
        if p_ is None:
            continue
        c_ = p_.inputs['Base Color'].default_value
        teinte = [0.72 + 0.28 * c_[i] ** 0.6 for i in range(3)]
        nt_ = m_.node_tree
        em = nt_.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*teinte, 1)
        out_ = next(n_ for n_ in nt_.nodes if n_.type == 'OUTPUT_MATERIAL')
        if nt_.nodes.get('dessin') is not None:              # murs : le dessin papier (pierres, chaînes d'angle) tel quel
            nt_.links.new(nt_.nodes['dessin'].outputs['Color'], em.inputs['Color'])
        nt_.links.new(em.outputs['Emission'], out_.inputs['Surface'])
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = 'ABSOLUTE'
    scene.render.line_thickness = 1.1
    fs = bpy.context.view_layer.freestyle_settings
    fs.crease_angle = math.radians(150)
    ls_ = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('traits')
    ls_.select_by_visibility, ls_.visibility = True, 'VISIBLE'
    ls_.select_silhouette = ls_.select_border = ls_.select_crease = True
    if ls_.linestyle is None:
        ls_.linestyle = bpy.data.linestyles.new('trait')
    ls_.linestyle.color = (0.05, 0.05, 0.05)
    ls_.linestyle.thickness = 1.1
    cam.type = 'ORTHO'
    PPM, LARG, HAUT = 50, 2700, 1500
    scene.render.resolution_x, scene.render.resolution_y = LARG, HAUT
    cam.ortho_scale = LARG / PPM
    # Axes du corps : u vers l'est le long de la façade nord, n vers le nord
    CIBLE, ALT0 = (1.5, 0.5), 131.0
    VUES_E = {'elevation-nord': (nx, nz, 0), 'elevation-sud': (-nx, -nz, 0), 'elevation-est': (ux, uz, 0), 'elevation-ouest': (-ux, -uz, 0)}
    for nom_, (cx_, cz_) in (('axo-nord-est', (1, -1)), ('axo-nord-ouest', (-1, -1)), ('axo-sud-est', (1, 1)), ('axo-sud-ouest', (-1, 1))):
        l_ = math.hypot(cx_, cz_)
        VUES_E[nom_] = (cx_ / l_, cz_ / l_, 25)
    params = {}
    if PHOTOS:
        VUES_E = {}                     # mode --photos : seulement les vues calées sur les photos, élévations inchangées
    for nom_, (dx_, dz_, elev_) in VUES_E.items():
        e_ = math.radians(elev_)
        d_ = 120
        pos = (CIBLE[0] + dx_ * d_ * math.cos(e_), CIBLE[1] + dz_ * d_ * math.cos(e_), ALT0 + d_ * math.sin(e_))
        co.location = V3(*pos)
        co.rotation_euler = (V3(CIBLE[0], CIBLE[1], ALT0) - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.clip_end = 400
        scene.render.filepath = os.path.join(SORTIE, nom_ + '.png')
        bpy.ops.render.render(write_still=True)
        # Axe horizontal de l'image (vers la droite), dans le repère du contour : regard (-dx, -dz) → droite (dz, -dx)
        params[nom_] = dict(ppm=PPM, largeur=LARG, hauteur=HAUT, cible=CIBLE, alt0=ALT0, droite=(dz_, -dx_), elevation=elev_)
    if PHOTOS:
        # Vues en perspective depuis le point de vue d'une photo (13 nov. 2026). La caméra (position, axes, focale en
        # pixels) est calculée par outils/caler_photo.py sur des points connus (LiDAR, nuage du drone) ; le rendu se
        # superpose ensuite à la photo pour comparer les proportions sans l'écart dû à la perspective.
        from mathutils import Matrix
        for nom_, c_ in json.load(open(PHOTOS, encoding='utf-8')).items():
            k_ = 2                                               # rendu 2 fois plus fin que la photo
            scene.render.resolution_x, scene.render.resolution_y = c_['W'] * k_, c_['H'] * k_
            cam.type = 'PERSP'
            cam.sensor_fit = 'HORIZONTAL'
            cam.sensor_width = 36.0
            cam.lens = c_['f'] * 36.0 / c_['W']
            cam.clip_start, cam.clip_end = 1.0, 2000
            dr_, up_, fw_ = (Vector(v_) for v_ in c_['R'])
            M_ = Matrix((dr_, up_, -fw_)).transposed().to_4x4()
            M_.translation = Vector(c_['C'])
            co.matrix_world = M_
            scene.render.filepath = os.path.join(SORTIE, 'photo-' + nom_ + '.png')
            bpy.ops.render.render(write_still=True)
        print('PHOTOS TERMINEES')
    else:
        with open(os.path.join(SORTIE, 'elevations.json'), 'w', encoding='utf-8') as f_:
            json.dump(params, f_, indent=1)
        print('ELEVATIONS TERMINEES')
elif not GLB:
    scene.render.resolution_x, scene.render.resolution_y = 1280, 800
    scene.cycles.samples = 48
    if VOLUMES:
        scene.render.engine = 'BLENDER_WORKBENCH'
        sh_ = scene.display.shading
        sh_.light, sh_.color_type = 'STUDIO', ('TEXTURE' if DESSIN_MURS else 'MATERIAL')
        sh_.show_shadows, sh_.show_cavity = True, True
        sh_.cavity_type = 'BOTH'
        scene.display.render_aa = '8'
        scene.view_settings.view_transform = 'Standard'
        scene.world.color = (0.78, 0.82, 0.86)
    for nom, ((ex, ez), (cx_, cz_, ca)) in VUES.items():
        tete = V3(ex, ez, alti(ex, ez) + 1.7)
        co.location = tete
        co.rotation_euler = (V3(cx_, cz_, ca) - tete).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(SORTIE, 'bl-' + nom + '.png')
        bpy.ops.render.render(write_still=True)
    print('VUES TERMINEES')
