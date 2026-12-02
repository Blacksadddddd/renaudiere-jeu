"""Routes goudronnées : les tracés de Hugues recalés sur la vraie route (plan-masse/routes.geojson + zones).

Méthode (Hugues, 19 nov. 2026 : « mieux appliquer la route que j'ai tracée sur la vraie route », puis « pourquoi de
l'asphalte dans l'enceinte ? ») :
1. **Quelles routes** : celles que Hugues trace, même grossièrement, dans l'éditeur de zones (type « route »).
   L'IGN classe aussi en « route » des allées privées du domaine (en gravier) : on ne prend donc jamais une route
   IGN qu'il n'a pas tracée. Ses tracés d'origine sont gardés dans plan-masse/routes-traces.json (la sélection),
   puis remplacés dans zones.json par leur version recalée.
2. **Où passe la route** : axes IGN BD TOPO (« Route à 1 / 2 chaussées »), téléchargés sur une zone élargie
   jusqu'au village (sources/donnees-publiques/bdtopo-troncon-de-route-elargi.geojson, WFS Géoplateforme, Licence
   Ouverte). On garde les morceaux d'axe à moins de PROCHE m d'un tracé. Google Maps n'est pas utilisable : sa
   licence interdit d'en extraire des tracés.
3. **Recalage fin** : sur la photo IGN à 25 cm (emprise du terrain), tous les 2 m, coupe perpendiculaire de ±9 m ;
   la bande d'asphalte (gris peu coloré) qui touche l'axe donne le milieu et la largeur (bornée autour de la
   largeur IGN). Hors photo, sous les arbres ou si la mesure saute : axe et largeur IGN. Lissage par médiane.

4. **Retouches de Hugues** (v2.16.1) : s'il redessine une route recalée dans l'éditeur, sa forme est reconnue,
   gardée dans plan-masse/routes-retouches.json, et la route prend ses bords à chaque passage (voir plus bas).

Sorties : routes.geojson (axes recalés, largeurs par point, points retouchés) ; zones.json / zones.js (routes recalées
en zones « route », marquées comme calculées) ; routes-retouches.json. Image de contrôle facultative : --controle <fichier.png>.
Chaîne : après zones_vers_site.py ; avant maquette-3d/outils/preparer_donnees.py qui lit routes.geojson.
Pour ajouter une route : la tracer grossièrement dans l'éditeur (type « route »), enregistrer, relancer la chaîne.
"""
import json, math, os, sys
import numpy as np
from PIL import Image

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
DP = os.path.join(RACINE, 'sources', 'donnees-publiques')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620          # emprise de la photo et du LiDAR
LON0, LAT0 = -0.00464, 48.05974                           # centre du château (repère de la maquette)
KX, KZ = 111320 * math.cos(math.radians(48.06)), 111320
NATURES = {'Route à 1 chaussée': 'asphalte', 'Route à 2 chaussées': 'asphalte'}
PAS, DEMI, PIX = 2.0, 9.0, 0.25                           # m entre coupes, demi-coupe (m), taille d'un pixel (m)
PROCHE = 8.0                                              # m : un axe IGN appartient à un tracé s'il en est si près
ORIGINE = 'calculé par plan-masse/outils/routes_v1.py (tracé de Hugues recalé sur IGN et photo)'
ANCIENNES_ORIGINES = (ORIGINE, 'calculé par plan-masse/outils/routes_v1.py (IGN recalé sur la photo)')


def m(lon, lat):
    return (lon - LON0) * KX, (LAT0 - lat) * KZ


def geo(x, z):
    return LON0 + x / KX, LAT0 - z / KZ


# --- Photo : où est l'asphalte -------------------------------------------------------------
photo = np.asarray(Image.open(os.path.join(DP, 'ortho-ign-actuelle-25cm.jpg')).convert('RGB'), np.float32)
PH, PW = photo.shape[:2]
lum = photo.mean(axis=2)
sat = photo.max(axis=2) - photo.min(axis=2)
asphalte = (sat < 28) & (lum > 70) & (lum < 175)   # gris moyen peu coloré (champs : clairs ; arbres : sombres)


def px(x, z):
    lon, lat = geo(x, z)
    return (lon - O) / (E - O) * PW, (N - lat) / (N - S) * PH


def est_asphalte(x, z):
    c, r = px(x, z)
    if not (0 <= int(r) < PH and 0 <= int(c) < PW):
        return None
    return bool(asphalte[int(r), int(c)])


def bande(x, z, nx, nz):
    """Bande d'asphalte sur la coupe perpendiculaire : (décalage du milieu, largeur), ou None (hors photo, rien)."""
    ts = np.arange(-DEMI, DEMI + 1e-6, PIX)
    v = [est_asphalte(x + t * nx, z + t * nz) for t in ts]
    if any(e is None for e in v):
        return None
    v = np.array(v)
    v[1:-1] |= v[:-2] & v[2:]                        # bouche les trous d'un pixel (marquage, tache)
    runs, debut = [], None
    for i, e in enumerate(list(v) + [False]):
        if e and debut is None:
            debut = i
        elif not e and debut is not None:
            runs.append((ts[debut], ts[i - 1])); debut = None
    bons = [(a, b) for a, b in runs if 2.5 <= b - a + PIX <= 10]
    if not bons:
        return None
    a, b = min(bons, key=lambda r: 0 if r[0] <= 0 <= r[1] else min(abs(r[0]), abs(r[1])))
    if min(abs(a), abs(b)) > 3 and not a <= 0 <= b:
        return None
    return (a + b) / 2, b - a + PIX


def reechantillonner(pts):
    res = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        lg = math.hypot(bx - ax, bz - az)
        if lg < 1e-6:
            continue
        n = max(1, int(lg // PAS))
        for k in range(n):
            t = k / n
            res.append((ax + (bx - ax) * t, az + (bz - az) * t))
    res.append(tuple(pts[-1]))
    return res


def lisse(v, k=5, mini=3):
    a = np.array(v, float); out = []
    for i in range(len(a)):
        f = a[max(0, i - k):i + k + 1]; f = f[~np.isnan(f)]
        out.append(float(np.median(f)) if len(f) >= mini else np.nan)
    return out


def recaler(res, largeur_ign):
    """res : points tous les ~2 m. Renvoie (axe recalé, largeurs, part mesurée sur la photo)."""
    dirs = []
    for i in range(len(res)):
        a, b = res[max(i - 1, 0)], res[min(i + 1, len(res) - 1)]
        lg = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        dirs.append(((b[0] - a[0]) / lg, (b[1] - a[1]) / lg))
    defaut_l = largeur_ign or 5.0
    mesures = [bande(x, z, -dz, dx) for (x, z), (dx, dz) in zip(res, dirs)]
    # Les champs moissonnés sont aussi gris que l'asphalte : une bande bien plus large que la route IGN déborde sur
    # le champ ou l'accotement, on l'écarte (Hugues, 19 nov. : « le tracé est trop large »)
    mesures = [b if b and b[1] <= defaut_l + 1.5 else None for b in mesures]
    dec = [b[0] if b else np.nan for b in mesures]
    lar = [b[1] if b else np.nan for b in mesures]
    d0 = lisse(dec)
    dec = [d if (not math.isnan(d) and not math.isnan(s) and abs(d - s) < 1.5) else np.nan for d, s in zip(dec, d0)]
    d1, l1 = lisse(dec), lisse(lar)
    axe, largeurs, mesure = [], [], 0
    for (x, z), (dx, dz), d, l in zip(res, dirs, d1, l1):
        if math.isnan(d):
            d, l = 0.0, defaut_l
        else:
            mesure += 1
            # la photo prend parfois l'accotement : largeur bornée autour de la valeur IGN
            l = defaut_l if math.isnan(l) else min(max(l, defaut_l - 0.5, 3.0), defaut_l + 1.0)
        axe.append((x - dz * d, z + dx * d)); largeurs.append(l)
    return axe, [round(v, 1) for v in lisse(largeurs, 4, 1)], mesure / len(res)


# --- Tracés de Hugues : la sélection ---------------------------------------------------------
CHEMIN_TRACES = os.path.join(ICI, 'routes-traces.json')
traces = json.load(open(CHEMIN_TRACES, encoding='utf-8')) if os.path.exists(CHEMIN_TRACES) else \
    {'note': "Tracés de route faits à la main dans l'éditeur de zones (originaux). Ils choisissent les routes IGN "
             "à recaler (routes_v1.py) ; dans zones.json ils sont remplacés par leur version recalée.",
     'features': []}
zones = json.load(open(os.path.join(ICI, 'zones.json'), encoding='utf-8'))
connus = {f['properties']['id'] for f in traces['features']}
nouveaux = [f for f in zones['features'] if f['properties'].get('type') == 'route'
            and f['properties'].get('origine') not in ANCIENNES_ORIGINES]
for f in nouveaux:
    if f['properties']['id'] in connus:      # retracé : la nouvelle version remplace l'ancienne
        traces['features'] = [t for t in traces['features'] if t['properties']['id'] != f['properties']['id']]
    traces['features'].append(f)
json.dump(traces, open(CHEMIN_TRACES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
polys = [[m(*q[:2]) for q in (f['geometry']['coordinates'][0] if f['geometry']['type'] == 'Polygon'
                                else f['geometry']['coordinates'])] for f in traces['features']]
print(len(traces['features']), 'tracé(s) de route de Hugues,', len(nouveaux), 'nouveau(x) ou retracé(s)')


def dans(x, z, poly):
    r = False
    for i in range(len(poly)):
        (ax, az), (bx, bz) = poly[i - 1], poly[i]
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            r = not r
    return r


def dist_segment(x, z, a, b):
    vx, vz = b[0] - a[0], b[1] - a[1]
    l2 = vx * vx + vz * vz or 1e-9
    t = max(0, min(1, ((x - a[0]) * vx + (z - a[1]) * vz) / l2))
    return math.hypot(x - a[0] - t * vx, z - a[1] - t * vz)


def pres_d_un_trace(x, z):
    for p in polys:
        xs, zs = [q[0] for q in p], [q[1] for q in p]
        if not (min(xs) - PROCHE <= x <= max(xs) + PROCHE and min(zs) - PROCHE <= z <= max(zs) + PROCHE):
            continue
        if dans(x, z, p) or min(dist_segment(x, z, p[i - 1], p[i]) for i in range(len(p))) < PROCHE:
            return True
    return False


# --- Retouches de Hugues sur les routes recalées (v2.16.1) -------------------------------------
# Hugues peut redessiner à la main une route recalée dans l'éditeur (un bord décalé, un carrefour…). On la reconnaît :
# sa forme n'est plus celle que ce script a produite au passage précédent (refaite à partir de l'ancien
# routes.geojson). Sa forme est gardée dans routes-retouches.json et, à chaque passage, la route recalée prend ses
# bords : milieu et largeur mesurés point par point, perpendiculairement à l'axe. Il peut la retoucher encore : la
# nouvelle forme remplace l'ancienne. Pour revenir au calcul seul, retirer la retouche de routes-retouches.json.
def contour(coords, largeurs):
    """Forme de la zone « route » dessinée dans l'éditeur : bord gauche, puis bord droit à l'envers."""
    axe = [m(*q[:2]) for q in coords]
    gauche, droite = [], []
    for i, (x, z) in enumerate(axe):
        a, b = axe[max(i - 1, 0)], axe[min(i + 1, len(axe) - 1)]
        lg = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, nz = -(b[1] - a[1]) / lg, (b[0] - a[0]) / lg
        l2 = largeurs[i] / 2
        gauche.append([round(c, 7) for c in geo(x + nx * l2, z + nz * l2)])
        droite.append([round(c, 7) for c in geo(x - nx * l2, z - nz * l2)])
    return gauche + droite[::-1] + [gauche[0]]


def meme_forme(a, b, tol=0.05):
    """Deux contours (lon, lat) identiques à tol mètres près (l'éditeur peut arrondir autrement)."""
    return len(a) == len(b) and all(math.hypot(*(np.subtract(m(*p[:2]), m(*q[:2])))) <= tol for p, q in zip(a, b))


def recouvre(a, b):
    return sum(dans(x, z, b) for x, z in a) >= 0.5 * len(a) or sum(dans(x, z, a) for x, z in b) >= 0.5 * len(b)


CHEMIN_RETOUCHES = os.path.join(ICI, 'routes-retouches.json')
retouches = json.load(open(CHEMIN_RETOUCHES, encoding='utf-8')) if os.path.exists(CHEMIN_RETOUCHES) else \
    {'note': "Routes recalées que Hugues a redessinées à la main dans l'éditeur de zones. routes_v1.py garde leurs "
             "bords à chaque passage. Retirer une entrée pour revenir à la route calculée.", 'features': []}
CHEMIN_ROUTES = os.path.join(ICI, 'routes.geojson')
produites = [contour(r['geometry']['coordinates'], r['properties']['largeurs_m'])
             for r in json.load(open(CHEMIN_ROUTES, encoding='utf-8'))['features']] if os.path.exists(CHEMIN_ROUTES) else []
nouvelles = []
for f in zones['features']:
    p = f['properties']
    if p.get('type') != 'route' or p.get('origine') not in ANCIENNES_ORIGINES or f['geometry']['type'] != 'Polygon' or not produites:
        continue
    if any(meme_forme(f['geometry']['coordinates'][0], c) for c in produites):
        continue
    poly = [m(*q[:2]) for q in f['geometry']['coordinates'][0]]
    retouches['features'] = [r for r in retouches['features']
                             if not recouvre(poly, [m(*q[:2]) for q in r['geometry']['coordinates'][0]])]
    retouches['features'].append({'type': 'Feature', 'properties': {
        'nom': p.get('nom'), 'zone': p.get('id'), 'date': __import__('datetime').date.today().isoformat()},
        'geometry': f['geometry']})
    nouvelles.append(p.get('nom'))
json.dump(retouches, open(CHEMIN_RETOUCHES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
polys_retouches = [[m(*q[:2]) for q in r['geometry']['coordinates'][0]] for r in retouches['features']]
print(len(retouches['features']), 'retouche(s) de route gardée(s) ;', len(nouvelles), 'nouvelle(s) :', ', '.join(nouvelles) or '-')


def couper(x, z, nx, nz, poly):
    """Distances t > 0 où la demi-droite (x, z) + t·(nx, nz) traverse le contour."""
    ts = []
    for i in range(len(poly)):
        (ax, az), (bx, bz) = poly[i - 1], poly[i]
        ex, ez = bx - ax, bz - az
        den = nx * ez - nz * ex
        if abs(den) < 1e-12:
            continue
        wx, wz = ax - x, az - z
        t, s = (wx * ez - wz * ex) / den, (wx * nz - wz * nx) / den
        if 0 <= s <= 1 and t > 0.05:
            ts.append(t)
    return ts


def appliquer_retouches(axe, largeurs):
    """Recale l'axe et les largeurs sur les bords dessinés par Hugues, là où l'axe passe dans une retouche."""
    n = len(axe)
    normales = []
    for i in range(n):
        a, b = axe[max(i - 1, 0)], axe[min(i + 1, n - 1)]
        lg = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        normales.append((-(b[1] - a[1]) / lg, (b[0] - a[0]) / lg))
    dec = [None] * n                   # (décalage du milieu, largeur) mesurés sur les bords dessinés
    for P in polys_retouches:
        dedans = [dans(x, z, P) for x, z in axe]
        if sum(dedans) < 5:            # une route qui ne fait que croiser la retouche n'est pas concernée
            continue
        for i, ((x, z), (nx, nz)) in enumerate(zip(axe, normales)):
            if not dedans[i]:
                continue
            tp, tn = min(couper(x, z, nx, nz, P), default=None), min(couper(x, z, -nx, -nz, P), default=None)
            # largeur libre vers le haut (Hugues évase les débouchés : 3 → 26 m au bout du chemin de la Miotière)
            if tp is not None and tn is not None and 0.5 * largeurs[i] <= tp + tn <= 40:
                dec[i] = ((tp - tn) / 2, tp + tn)
    mesures = [i for i in range(n) if dec[i]]
    if not mesures:
        return axe, largeurs, [0] * n
    # Bout de route sans mesure (l'axe finit sur le bord dessiné) : on prolonge la mesure voisine
    for bout, voisin in ((0, 1), (n - 1, n - 2)):
        if not dec[bout] and n > 1 and dec[voisin]:
            dec[bout] = dec[voisin]
    # Lissage (moyenne glissante sur 5 points, deux fois) : sans lui, l'axe et les bords font des dents de scie
    # là où les bords dessinés ne sont pas parallèles (évasement d'un carrefour)
    for _ in range(2):
        lisses = list(dec)
        for i in range(n):
            if dec[i]:
                vois = [dec[j] for j in range(max(0, i - 2), min(n, i + 3)) if dec[j]]
                lisses[i] = (sum(v[0] for v in vois) / len(vois), sum(v[1] for v in vois) / len(vois))
        dec = lisses
    axe, largeurs_avant, largeurs = list(axe), list(largeurs), list(largeurs)
    for i in range(n):
        if dec[i]:
            (x, z), (nx, nz), (d, l) = axe[i], normales[i], dec[i]
            axe[i], largeurs[i] = (x + nx * d, z + nz * d), round(l, 1)
    # Points vraiment redessinés (plus de 30 cm d'écart avec le calcul) : seuls ceux-là gardent leur largeur exacte
    # dans le jeu ; ailleurs la retouche recopie juste la route calculée
    return axe, largeurs, [1 if v and (abs(v[1] - largeurs_avant[i]) > 0.3 or abs(v[0]) > 0.3) else 0
                           for i, v in enumerate(dec)]


# --- Routes IGN retenues et recalées ---------------------------------------------------------
ign = json.load(open(os.path.join(DP, 'bdtopo-troncon-de-route-elargi.geojson'), encoding='utf-8'))
routes, bilan = [], []
for f in ign['features']:
    p = f['properties']
    rev = NATURES.get(p.get('nature'))
    if not rev or f['geometry']['type'] != 'LineString':
        continue
    res = reechantillonner([m(*q[:2]) for q in f['geometry']['coordinates']])
    proche = [pres_d_un_trace(x, z) for x, z in res]
    morceaux, cours = [], []
    for pt, ok in zip(res, proche):
        if ok:
            cours.append(pt)
        elif cours:
            morceaux.append(cours); cours = []
    if cours:
        morceaux.append(cours)
    nom = p.get('nom_voie_ban_gauche') or p.get('nom_collaboratif_gauche') or p.get('nature')
    for mc in morceaux:
        if len(mc) * PAS < 20:     # amorces de rues voisines qui touchent le tracé à un carrefour
            continue
        axe, largeurs, part = recaler(mc, p.get('largeur_de_chaussee'))
        axe, largeurs, retouches_pts = appliquer_retouches(axe, largeurs)
        routes.append({'type': 'Feature', 'properties': {
            'nom': nom, 'revetement': rev, 'source': 'tracé de Hugues ; axe IGN BD TOPO recalé sur la photo IGN 25 cm'
            + (f' ; bords retouchés par Hugues ({sum(retouches_pts)} points)' if any(retouches_pts) else ''),
            'largeur_ign_m': p.get('largeur_de_chaussee'), 'largeurs_m': largeurs, 'part_mesuree': round(part, 2),
            # 1 = largeur dessinée par Hugues à ce point : le jeu la prend telle quelle (sans son plafond de 4,2 m)
            'retouche_hugues': any(retouches_pts), 'points_retouches': retouches_pts},
            'geometry': {'type': 'LineString', 'coordinates': [[round(c, 7) for c in geo(x, z)] for x, z in axe]}})
        bilan.append((nom, p.get('largeur_de_chaussee'), len(axe) * PAS, part, float(np.median(largeurs))))

json.dump({'type': 'FeatureCollection', 'features': routes}, open(CHEMIN_ROUTES, 'w', encoding='utf-8'),
          ensure_ascii=False)
print(len(routes), 'morceaux de route recalés,', round(sum(b[2] for b in bilan)), 'm au total')
for nom, li, lg, part, l in bilan:
    print(f'  {nom[:28]:28s} {lg:5.0f} m  IGN {li} m -> {l:.1f} m, {part:.0%} mesuré sur la photo')

# --- Carte des zones : les tracés de Hugues remplacés par les routes recalées -----------------
zones['features'] = [f for f in zones['features'] if not (f['properties'].get('type') == 'route')]
numeros = [int(f['properties']['id'][1:]) for f in zones['features'] + traces['features']
           if str(f['properties'].get('id', ''))[1:].isdigit()]
suivant = max(numeros) + 1
for r in routes:
    zones['features'].append({'type': 'Feature', 'properties': {
        'id': f'z{suivant}', 'nom': f"{r['properties']['nom']} (recalée)", 'type': 'route', 'statut': 'à vérifier',
        'origine': ORIGINE,
        'notes': ("Recalée d'après ton tracé, avec les bords que tu as redessinés (gardés dans "
                  "plan-masse/routes-retouches.json). " if r['properties']['retouche_hugues'] else "Recalée d'après ton tracé. ")
                 + "Tu peux déplacer ses bords dans l'éditeur : ta forme sera gardée au prochain calcul."},
        'geometry': {'type': 'Polygon', 'coordinates': [contour(r['geometry']['coordinates'], r['properties']['largeurs_m'])]}})
    suivant += 1
with open(os.path.join(ICI, 'zones.json'), 'w', encoding='utf-8') as f:
    json.dump(zones, f, ensure_ascii=False, indent=1)
with open(os.path.join(ICI, 'zones.js'), 'w', encoding='utf-8') as f:
    f.write('// Fichier généré à partir de zones.json : ne pas modifier à la main.\nwindow.ZONES = ')
    json.dump(zones, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')
print('zones.json / zones.js :', len(routes), 'routes recalées à la place des tracés')

if '--controle' in sys.argv:
    from PIL import ImageDraw
    sortie = sys.argv[sys.argv.index('--controle') + 1]
    im = Image.open(os.path.join(DP, 'ortho-ign-actuelle-25cm.jpg')).convert('RGB')
    d = ImageDraw.Draw(im)
    for p in polys:
        d.line([px(x, z) for x, z in p] + [px(*p[0])], fill=(255, 0, 255), width=1)
    for r in routes:
        d.line([px(*m(*q)) for q in r['geometry']['coordinates']], fill=(255, 255, 0), width=2)
    im.save(sortie)
    print('contrôle :', sortie)
