"""Prépare les données de la maquette 3D à partir des sources du projet.

Entrées : plan-masse/site.geojson, grilles LiDAR et photo IGN de
sources/donnees-publiques/. Sorties : maquette-3d/donnees.js et photo.js.
Ce sont des fichiers .js pour que la page marche aussi avec un double-clic.

Toutes les positions sont en mètres, autour du château : x vers l'est, z vers
le sud, y en altitude. Ce format simple reste réutilisable dans un autre moteur.

Usage (depuis la racine du projet) :  py maquette-3d/outils/preparer_donnees.py
Bibliothèques : numpy, Pillow
"""
import base64, json, math, os
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DP = os.path.join(RACINE, 'sources', 'donnees-publiques')
SORTIE = os.path.join(RACINE, 'maquette-3d')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
GW, GH = 1162, 1380
LON0, LAT0 = -0.00464, 48.05974                    # centre du château
KX, KZ = 111320 * math.cos(math.radians(48.06)), 111320
PAS = 4                                            # 4 pixels de 0,5 m : grille de 2 m


def m(lon, lat):
    return [round((lon - LON0) * KX, 2), round((LAT0 - lat) * KZ, 2)]


def px(lon, lat):
    return (lon - O) / (E - O) * GW, (N - lat) / (N - S) * GH


mns = np.fromfile(os.path.join(DP, 'lidar-hd-mns-altitudes.bil'), '<f4').reshape(GH, GW)
mnt = np.fromfile(os.path.join(DP, 'lidar-hd-mnt-altitudes.bil'), '<f4').reshape(GH, GW)
mnh = np.clip(mns - mnt, 0, None)


def anneau(g):
    return g['coordinates'][0][0] if g['type'] == 'MultiPolygon' else g['coordinates'][0]


def dans(x, y, a):
    c = False
    for (x1, y1, *_), (x2, y2, *_) in zip(a, a[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def pixels_dans(a):
    xs = [px(q[0], q[1])[0] for q in a]; ys = [px(q[0], q[1])[1] for q in a]
    out = []
    for iy in range(max(int(min(ys)), 0), min(int(max(ys)) + 1, GH)):
        for ix in range(max(int(min(xs)), 0), min(int(max(xs)) + 1, GW)):
            lon = O + (ix + .5) / GW * (E - O); lat = N - (iy + .5) / GH * (N - S)
            if dans(lon, lat, a):
                out.append((iy, ix))
    return out


with open(os.path.join(RACINE, 'plan-masse', 'site.geojson'), encoding='utf-8') as f:
    site = json.load(f)

# --- Eau : calcul des niveaux et creusement du MNT pour éviter les fausses îles ----------
eaux = []
eau_masque = np.zeros((GH, GW), bool)
for f in site['features']:
    p = f['properties']
    if p.get('couche') == 'eau' and p.get('nom') not in ('Bassin',):
        a = anneau(f['geometry'])
        pix = pixels_dans(a)
        if pix:
            nom_eau = p.get('nom') or ''
            niv = round(float(np.percentile([mnt[i] for i in pix], 30)), 2)
            if nom_eau.lower().startswith('étang'):
                niv = round(niv - 1.25, 2)
            elif 'piscine' not in nom_eau.lower():
                niv = round(niv - 0.85, 2)
            eaux.append(dict(nom=nom_eau, niveau=niv,
                             contour=[m(q[0], q[1]) for q in a]))
            if 'piscine' not in nom_eau.lower():
                for c in pix:
                    eau_masque[c] = True
                    if mnt[c] > niv - 0.50:
                        mnt[c] = niv - 0.50

# --- Terrain --------------------------------------------------------------------
h, w = GH // PAS, GW // PAS
sol = mnt[:h * PAS, :w * PAS].reshape(h, PAS, w, PAS).mean(axis=(1, 3))
base = float(np.floor(sol.min()))
brut = np.round((sol - base) * 100).astype('<u2').tobytes()
terrain = dict(l=w, h=h, base=base, ouest=m(O, N)[0], nord=m(O, N)[1],
               est=m(E, S)[0], sud=m(E, S)[1], donnees=base64.b64encode(brut).decode())

# --- Bâtiments ---------------------------------------------------------------------
bats = []
for f in site['features']:
    p = f['properties']
    if p.get('couche') != 'batiment':
        continue
    a = anneau(f['geometry'])
    pix = pixels_dans(a)
    if not pix:
        continue
    sols = np.array([mnt[i] for i in pix])
    sol_b = float(np.percentile(sols, 50))
    li = p.get('lidar') or {}
    goutt = li.get('bas_toit_m') or p.get('hauteur_gouttiere') or 4
    faite = li.get('faitage_m') or (p.get('hauteur_max_lidar') or goutt + 3)
    goutt = min(goutt, faite - 1)
    tours = []
    if p.get('nom') == 'Château':
        # sommets de tours : les points les plus hauts de la grille LiDAR
        vals = sorted(pix, key=lambda c: -mns[c])
        for iy, ix in vals:
            if mns[iy, ix] - sol_b < faite - 3:
                break
            if all(math.hypot(ix - q[0], iy - q[1]) * 0.5 > 8 for q in tours):
                tours.append((ix, iy, float(mns[iy, ix])))
        tours = [[*m(O + (x + .5) / GW * (E - O), N - (y + .5) / GH * (N - S)), round(z, 1)] for x, y, z in tours]
    bats.append(dict(nom=p.get('nom'), domaine=bool(p.get('domaine')), sol=round(sol_b, 2),
                     gouttiere=round(float(goutt), 1), faitage=round(float(faite), 1),
                     contour=[m(q[0], q[1]) for q in a], tours=tours))

# --- Murs, haies --------------------------------------------------------------
# Haies IGN qui n'existent pas sur place, retirées à la main : un point (est, nord) proche de la ligne, à 3 m près.
HAIES_IGN_RETIREES = [
    (-70, -144),   # haie au nord du chemin nord-ouest, en travers du passage (Hugues, 19 nov. 2026)
]
lignes = []
bordures_boules = []
pergolas = []
cultures = []      # rangs du potager (plan du jardin de l'été 2017)
portillons = []
for f in site['features']:
    p = f['properties']
    if f['geometry']['type'] == 'LineString' and p.get('culture'):
        cultures.append(dict(culture=p['culture'], hauteur=p.get('hauteur') or 0.5, largeur=p.get('largeur_m') or 1.0,
                             points=[m(q[0], q[1]) for q in f['geometry']['coordinates']]))
        continue
    if f['geometry']['type'] == 'LineString' and (p.get('nom') or '').lower().startswith('portillon'):
        portillons.append(dict(hauteur=p.get('hauteur') or 1.2, points=[m(q[0], q[1]) for q in f['geometry']['coordinates']]))
        continue
    if f['geometry']['type'] == 'LineString' and 'pergola' in (p.get('nom') or '').lower():
        pts = f['geometry']['coordinates']
        pergolas.append(dict(nom=p.get('nom'), hauteur=p.get('hauteur') or 2.5, largeur=p.get('largeur_m') or 3.5,
                             points=[m(q[0], q[1]) for q in pts]))
        continue
    if p.get('couche') in ('mur', 'haie') and f['geometry']['type'] == 'LineString':
        pts = f['geometry']['coordinates']
        if p['couche'] == 'haie' and 'boule' in (p.get('nom') or '').lower():
            h_b = float(p.get('hauteur') or 0.55)
            r_b = float(p.get('largeur_m') or 0.9) * 0.5
            pas_b = max(0.65, r_b * 1.9)
            mpts = [m(q[0], q[1]) for q in pts]
            for (ax, az), (bx, bz) in zip(mpts, mpts[1:]):
                dist = math.hypot(bx - ax, bz - az)
                n_b = max(1, int(round(dist / pas_b)))
                for k in range(n_b + 1):
                    t = k / n_b
                    bordures_boules.append([round(ax + (bx - ax) * t, 2), round(az + (bz - az) * t, 2), round(h_b, 2), round(r_b, 2)])
            continue
        if p['couche'] == 'haie' and p.get('source') == 'IGN BD TOPO' and any(
                math.hypot(x - rx, z - rz) < 3 for rx, rz in HAIES_IGN_RETIREES for x, z in (m(*q[:2]) for q in pts)):
            continue
        if p['couche'] == 'haie' and 'arc' not in (p.get('nom') or '') and p.get('source') != 'éditeur de zones':
            # Beaucoup de « haies » IGN sont des rangées d'arbres, déjà là grâce au LiDAR :
            # on ne garde que les lignes dont la hauteur mesurée ressemble à une haie.
            hs = []
            for (a, b), (c, d) in zip(pts, pts[1:]):
                for t in np.linspace(0, 1, 8):
                    x, y = px(a + (c - a) * t, b + (d - b) * t)
                    if 0 <= int(y) < GH and 0 <= int(x) < GW:
                        hs.append(float(mnh[int(y), int(x)]))
            if not hs or not 0.5 < float(np.median(hs)) < 3.5:
                continue
        ligne = dict(type=p['couche'], hauteur=p.get('hauteur') or (2.0 if p['couche'] == 'mur' else 1.6), largeur=p.get('largeur_m'),
                     points=[m(q[0], q[1]) for q in pts])
        if p.get('plante'):
            ligne['plante'] = p['plante']
        if p.get('altitude_sommet') is not None:      # mur de niveau : haut du mur à cette altitude (m NGF)
            ligne['sommet'] = float(p['altitude_sommet'])
        lignes.append(ligne)

# Haies taillées (surfaces) : un bloc plein de la hauteur donnée. Si la haie entoure de l'eau (la piscine), seul
# son contour est une haie : on l'ajoute aux lignes, sinon le bloc recouvrirait le bassin.
haies = []
centres_eau = [[sum(q[k] for q in anneau(f['geometry'])) / len(anneau(f['geometry'])) for k in (0, 1)]
               for f in site['features'] if f['properties'].get('couche') == 'eau']
for f in site['features']:
    p = f['properties']
    if p.get('couche') == 'haie_taillee':
        a, ht = anneau(f['geometry']), p.get('hauteur') or 1.8
        if any(dans(c[0], c[1], a) for c in centres_eau):
            lignes.append(dict(type='haie', hauteur=ht, points=[m(q[0], q[1]) for q in a]))
        else:
            haies.append(dict(nom=p.get('nom'), hauteur=ht, contour=[m(q[0], q[1]) for q in a[:-1]]))

# --- Arbres : sommets réels vus par le LiDAR, sauf sur les bâtiments -------------------
bati = np.zeros((GH, GW), bool)
for b in site['features']:
    if b['properties'].get('couche') == 'batiment':
        for c in pixels_dans(anneau(b['geometry'])):
            bati[c] = True
arbres = []
chateau = next(b['contour'] for b in bats if b['nom'] == 'Château')
R = 8                     # un sommet = le plus haut dans un rayon de 4 m
for iy in range(R, GH - R):
    for ix in range(R, GW - R):
        v = mnh[iy, ix]
        if v < 5 or bati[iy, ix] or eau_masque[iy, ix]:
            continue
        fen = mnh[iy - R:iy + R + 1, ix - R:ix + R + 1]
        if v < fen.max():
            continue
        cour = int((fen > 0.55 * v).sum())
        rayon = max(1.5, min(9, math.sqrt(cour / math.pi) * 0.5))
        # Par défaut feuillu (0) : les sapins (1) et pins parasols (2) viennent des annotations de Hugues dans zones.json
        sorte = 0
        lon = O + (ix + .5) / GW * (E - O); lat = N - (iy + .5) / GH * (N - S)
        pos = m(lon, lat)
        # Un « sommet » collé au château est une tour mal classée par le LiDAR, pas un arbre
        if any(math.hypot(pos[0] - c[0], pos[1] - c[1]) < 5 for c in chateau):
            continue
        arbres.append([*pos, round(float(v), 1), round(rayon, 1), sorte])

# Déduplication spatiale des sommets LiDAR : un arbre réel ne peut pas avoir deux troncs
# distants de moins de max(5.5m, 0.7 * rayon). On privilégie les sommets les plus hauts.
arbres_tries = sorted(arbres, key=lambda a: a[2], reverse=True)
arbres_dedup = []
for a in arbres_tries:
    pos_a, r_a = a[:2], a[3]
    if not any(math.hypot(pos_a[0] - b[0], pos_a[1] - b[1]) < max(5.5, 0.7 * r_a) for b in arbres_dedup):
        arbres_dedup.append(a)
arbres = arbres_dedup
print('arbres LiDAR retenus après suppression des doublons/multi-sommets :', len(arbres))

def essence_arbre(props):
    """Déduit (sorte, essence) depuis les notes ou le nom saisis dans l'éditeur de zones."""
    txt = f"{props.get('nom', '')} {props.get('notes', '')}".lower()
    if 'ombrelle' in txt:                 # arbres d'ombrage taillés en ombrelle (jardin) : feuillus à couronne plate
        return 0, 'ombrelle'
    if 'parasol' in txt:
        return 2, None
    if 'pommier' in txt:
        return 0, 'pommier'
    if any(k in txt for k in ('sapin', 'conif', 'épicéa', 'epicea', 'cèdre', 'cedre')) or 'pin' in txt.split():
        return 1, None
    if 'marron' in txt:
        return 0, 'marronnier'
    if 'châtaign' in txt or 'chataign' in txt:
        return 0, 'chataignier'
    return None, None


# Arbres ajoutés à la main dans l'éditeur de zones : on ne les ajoute que si le LiDAR n'a pas déjà vu un sommet
# à cet endroit (sinon l'arbre serait planté deux fois).
ajoutes = 0
for f in site['features']:
    p = f['properties']
    if p.get('couche') in ('arbre', 'osier') and p.get('ajout_editeur'):
        pos, r = m(*f['geometry']['coordinates']), p.get('rayon_couronne', 4)
        seuil = 2.5 if p.get('couche') == 'osier' else max(5.5, r * 0.75)
        if not any(math.hypot(pos[0] - a[0], pos[1] - a[1]) < seuil for a in arbres):
            h_min = 1.8 if p.get('couche') == 'osier' else 3.0
            s_ed, ess_ed = essence_arbre(p)
            entree = [*pos, max(h_min, float(p.get('hauteur') or 8)), round(min(9, r), 1), s_ed if s_ed is not None else 0]
            if ess_ed:
                entree.append(ess_ed)
            arbres.append(entree)
            ajoutes += 1
print('arbres de l\'éditeur ajoutés (non vus par le LiDAR) :', ajoutes)

# Essences indiquées par Hugues dans l'éditeur de zones (notes / nom) : on surcharge la sorte LiDAR sur l'arbre le plus proche.
essences_appliquees = 0
for f in site['features']:
    p = f['properties']
    if p.get('couche') != 'arbre':
        continue
    s_ed, ess_ed = essence_arbre(p)
    if s_ed is None:
        continue
    pos, r = m(*f['geometry']['coordinates']), p.get('rayon_couronne', 4)
    seuil = max(6.0, r * 0.9)
    proches = [(math.hypot(pos[0] - a[0], pos[1] - a[1]), a) for a in arbres]
    proches = [(d, a) for d, a in proches if d < seuil]
    if proches:
        _, a = min(proches, key=lambda x: x[0])
        a[4] = s_ed
        if s_ed == 2 and r:
            a[3] = round(max(a[3], min(9.0, float(r))), 1)
        if ess_ed:
            if len(a) > 5:
                a[5] = ess_ed
            else:
                a.append(ess_ed)
        essences_appliquees += 1
print('essences forcées depuis l\'éditeur de zones :', essences_appliquees)

ifs = [[*m(*f['geometry']['coordinates']), f['properties'].get('hauteur', 2), f['properties'].get('rayon_couronne', 1),
        1 if ('boule' in (f['properties'].get('nom') or '').lower() or (f['properties'].get('nom') or '').strip().lower() == 'if taillé') else 0]
       for f in site['features'] if f['properties'].get('couche') == 'if']

buissons = [[*m(*f['geometry']['coordinates']), round(float(f['properties'].get('hauteur') or 1.6), 2),
             round(float(f['properties'].get('rayon_couronne') or 1.5), 2)]
            for f in site['features'] if f['properties'].get('couche') == 'buisson']

allees = [dict(nom=f['properties']['nom'], largeur=f['properties'].get('largeur_m', 3), points=[m(q[0], q[1]) for q in f['geometry']['coordinates']])
          for f in site['features'] if f['properties'].get('couche') == 'allee' and f['properties'].get('revetement') in ('gravier', 'gravillon')]
tunnels = []
for f in site['features']:
    p = f['properties']
    if f['geometry']['type'] == 'Polygon' and 'tunnel' in f"{p.get('nom', '')} {p.get('notes', '')}".lower():
        ring = [m(q[0], q[1]) for q in anneau(f['geometry'])[:-1]]
        if len(ring) >= 4:
            # Axe principal (les 2 milieux des petits côtés : ici ouest/est pour l'allée du jardin)
            ring_x = sorted(ring, key=lambda q: q[0])
            p0 = [round((ring_x[0][0] + ring_x[1][0]) / 2, 2), round((ring_x[0][1] + ring_x[1][1]) / 2, 2)]
            p1 = [round((ring_x[-2][0] + ring_x[-1][0]) / 2, 2), round((ring_x[-2][1] + ring_x[-1][1]) / 2, 2)]
            larg = round((math.hypot(ring_x[0][0] - ring_x[1][0], ring_x[0][1] - ring_x[1][1])
                          + math.hypot(ring_x[-2][0] - ring_x[-1][0], ring_x[-2][1] - ring_x[-1][1])) / 2, 2)
            tunnels.append(dict(nom=p.get('nom') or 'Tunnel végétal', points=[p0, p1], largeur=larg, hauteur=float(p.get('hauteur') or 3.9)))
sols = [[m(q[0], q[1]) for q in anneau(f['geometry'])] for f in site['features']
        if f['properties'].get('couche') == 'sol' and f['properties'].get('revetement') == 'gravier']
# Sommet LiDAR (-19.99, -18.77) dont la couronne déborde sur l'allée au nord du château : on recule le tronc
# hors du gravier (bord nord de l'allée à z ≈ -19.6) sur la pelouse attenante (Hugues, 22 nov. 2026).
for a in arbres:
    if math.hypot(a[0] - (-19.99), a[1] - (-18.77)) < 2.0:
        a[0], a[1] = -20.3, -21.0
# Routes goudronnées : réseau IGN recalé sur la photo par plan-masse/outils/routes_v1.py. On ne garde que les
# morceaux sur le terrain LiDAR (au-delà, il n'y a pas de relief pour les poser).
routes = []
CHEMIN_ROUTES = os.path.join(RACINE, 'plan-masse', 'routes.geojson')
if os.path.exists(CHEMIN_ROUTES):
    for f in json.load(open(CHEMIN_ROUTES, encoding='utf-8'))['features']:
        morceau = []
        retouches = f['properties'].get('points_retouches') or [0] * len(f['geometry']['coordinates'])
        for q, l, e in zip(f['geometry']['coordinates'], f['properties']['largeurs_m'], retouches):
            if O <= q[0] <= E and S <= q[1] <= N:
                morceau.append([*m(q[0], q[1]), l, e])
            elif morceau:
                routes.append(morceau); morceau = []
        if len(morceau) >= 2:
            routes.append(morceau)
    # exactes : 1 là où Hugues a redessiné les bords (routes-retouches.json) : le jeu garde alors cette largeur
    routes = [dict(revetement='asphalte', points=[r[:2] for r in rt], largeurs=[r[2] for r in rt],
                   **({'exactes': [r[3] for r in rt]} if any(r[3] for r in rt) else {})) for rt in routes if len(rt) >= 2]
# Bois (herbe haute dans le jeu de kart) : bois de l'éditeur de zones et forêts IGN, sauf les haies
bois = [[m(q[0], q[1]) for q in anneau(f['geometry'])] for f in site['features']
        if f['properties'].get('couche') == 'vegetation' and 'haie' not in (f['properties'].get('nom') or '').lower()]
donnees = dict(terrain=terrain, batiments=bats, eaux=eaux, lignes=lignes, arbres=arbres, ifs=ifs, buissons=buissons,
               bordures_boules=bordures_boules, pergolas=pergolas, tunnels=tunnels, allees=allees, sols=sols, haies=haies,
               cultures=cultures, portillons=portillons,
               routes=routes, bois=bois)
with open(os.path.join(SORTIE, 'donnees.js'), 'w', encoding='utf-8') as f:
    f.write('// Fichier généré par outils/preparer_donnees.py : ne pas modifier à la main.\n')
    f.write('window.RENAUDIERE = ' + json.dumps(donnees, ensure_ascii=False, separators=(',', ':')) + ';\n')
# --- Photo du sol : la photo IGN, repeinte d'après le plan des sols (plan-masse/sols.png) ----------------
# La photo actuelle date d'un été sec : l'herbe y est jaune et se confond avec le gravier. Dans le domaine, on
# garde le grain de la photo mais on redonne à chaque sol sa couleur : pelouse verte, allées et cours en gravier
# clair. Sous les arbres et hors du domaine, la photo reste telle quelle. Sans sols.png, on garde la photo brute.
CHEMIN_SOLS = os.path.join(RACINE, 'plan-masse', 'sols.png')
if os.path.exists(CHEMIN_SOLS):
    import io
    from PIL import Image, ImageFilter
    ph = np.asarray(Image.open(os.path.join(DP, 'ortho-ign-actuelle-25cm.jpg')).convert('RGB'), np.float32)
    cl = Image.open(CHEMIN_SOLS)
    lum = (0.3 * ph[..., 0] + 0.6 * ph[..., 1] + 0.1 * ph[..., 2]) / 255
    doux = lambda k: np.asarray(Image.fromarray(((np.asarray(cl) == k) * 255).astype(np.uint8)).resize(ph.shape[1::-1]).filter(ImageFilter.GaussianBlur(1.6)), np.float32)[..., None] / 255
    grain = np.clip(0.55 + 0.9 * (lum - np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255 + 0.5), 0.7, 1.3)[..., None]
    pelouse = np.array([90, 118, 60], np.float32) * grain           # vert de pelouse entretenue (photos d'été du parc)
    gravier = np.array([206, 196, 176], np.float32) * (0.9 + 0.2 * (grain - 1))
    out = ph * (1 - doux(1)) + pelouse * doux(1)
    out = out * (1 - doux(2)) + gravier * doux(2)
    tampon = io.BytesIO()
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(tampon, 'JPEG', quality=88)
    img = base64.b64encode(tampon.getvalue()).decode()
    print('photo du sol repeinte avec plan-masse/sols.png')
else:
    with open(os.path.join(DP, 'ortho-ign-actuelle-25cm.jpg'), 'rb') as f:
        img = base64.b64encode(f.read()).decode()
with open(os.path.join(SORTIE, 'photo.js'), 'w', encoding='utf-8') as f:
    f.write("window.RENAUDIERE_PHOTO = 'data:image/jpeg;base64," + img + "';\n")
print('terrain', w, 'x', h, '| bâtiments', len(bats), '| eaux', len(eaux), '| lignes', len(lignes),
      '| arbres', len(arbres), [sum(a[4] == k for a in arbres) for k in (0, 1, 2)], '| ifs', len(ifs), '| haies taillées en bloc', len(haies), '| tours', [b['tours'] for b in bats if b['tours']])
print('donnees.js', os.path.getsize(os.path.join(SORTIE, 'donnees.js')) // 1024, 'ko ; photo.js',
      os.path.getsize(os.path.join(SORTIE, 'photo.js')) // 1024, 'ko')
