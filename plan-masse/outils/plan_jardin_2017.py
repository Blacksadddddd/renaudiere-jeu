# -*- coding: utf-8 -*-
"""Plan 2D du jardin (potager clos et verger à l'est des Écuries), état de l'été 2017.

Pourquoi : avant de toucher à la 3D, on dessine un plan à l'échelle que Hugues valide
(méthode « photos -> 2D validé -> 3D »).

- Structure (murs, allées, piscine, haies, arbres) : reprise de plan-masse/zones.json
  (tracés sur la photo IGN 25 cm, hauteurs et rayons LiDAR).
- Bâtiments : plan-masse/site.geojson (couche batiment).
- État « été 2017 » : vues de drone de juillet 2017 (sources/photos/aerien/drone-2017-IMG0179
  à IMG0181), vues obliques, donc positions des rangs approximatives.
- v2 (20 nov. 2026) : réponses de Hugues (bordures buis / lavande / oreilles de lapin,
  croix de buis, rosiers sur la pergola est, pommiers, arbres d'ombrage en parasol,
  cultures du nord au sud : courgettes / potirons / persil, rhubarbe, groseilles, framboises).
- v3 (20 nov. 2026) : allées et pelouses couvrent tout le terrain (allée ouest jusqu'au pied des
  Écuries, allée nord continue jusqu'aux bâtiments et au mur), buis de la piscine en U ouvert au
  nord, fermé par le buis de l'allée nord avec une porte ; arbres recalés sur le LiDAR.

Sortie : plan-masse/jardin-2017/plan-jardin-2017-v2.png (+ version sur la photo IGN).
Usage : py plan-masse/outils/plan_jardin_2017.py
"""
import json, math, os
from PIL import Image, ImageDraw, ImageFont

VERSION = 'v3'
ICI = os.path.dirname(os.path.abspath(__file__))
PM = os.path.dirname(ICI)
RACINE = os.path.dirname(PM)
SORTIE = os.path.join(PM, 'jardin-2017')
os.makedirs(SORTIE, exist_ok=True)

zones = json.load(open(os.path.join(PM, 'zones.json'), encoding='utf-8'))
site = json.load(open(os.path.join(PM, 'site.geojson'), encoding='utf-8'))
Z = {f['properties']['id']: f for f in zones['features']}

# Repère local en mètres (x vers l'est, y vers le nord)
LON0, LAT0 = -0.00425, 48.06005
KX = math.cos(math.radians(LAT0)) * 111320.0
KY = 110574.0
def m(c):
    return ((c[0] - LON0) * KX, (c[1] - LAT0) * KY)

XMIN, XMAX, YMIN, YMAX = -20, 80, -56, 34
PX = 15  # pixels par mètre
MARGE_G, MARGE_H, LEG = 70, 90, 700
LARG = int((XMAX - XMIN) * PX) + MARGE_G + 30
HAUT = int((YMAX - YMIN) * PX) + MARGE_H + 60
def p(xy):
    x, y = xy
    return (MARGE_G + (x - XMIN) * PX, MARGE_H + (YMAX - y) * PX)

def police(t, gras=False):
    try:
        return ImageFont.truetype('arialbd.ttf' if gras else 'arial.ttf', t)
    except Exception:
        return ImageFont.load_default()
F, FP, FG, FT = police(15), police(12), police(18, True), police(26, True)

COUL = {t['id']: t['couleur'] for t in zones['types']}
REMPL = {
    'pelouse': (196, 224, 170), 'allee': (236, 222, 184), 'potager': (214, 196, 160),
    'plate_bande': (205, 180, 140), 'eau': (150, 200, 235), 'bois': (170, 205, 150),
}

# Bordures basses (couleur, largeur en m)
BUIS = ((25, 110, 45), 0.5)
LAVANDE = ((140, 110, 200), 0.6)
OREILLES = ((175, 180, 170), 0.5)   # oreilles de lapin (Stachys), feuillage gris argenté

# Arbres requalifiés d'après Hugues (20 nov. 2026)
OMBRAGE = {'z198', 'z199', 'z200', 'z201', 'z202', 'z203'}          # arbres d'ombrage en parasol
POMMIERS = {'z191', 'z192', 'z193', 'z222', 'z226', 'z227', 'z228'}  # le long de la pergola est
# Bordures de zones.json remplacées dans ce plan par les bordures v2 ci-dessous
REMPLACEES = {'z248', 'z249', 'z250', 'z251', 'z252', 'z253', 'z254', 'z255', 'z256', 'z417', 'z418'}

def geom_m(f):
    g = f['geometry']
    if g['type'] == 'Polygon':
        return [m(c) for c in g['coordinates'][0]]
    if g['type'] == 'LineString':
        return [m(c) for c in g['coordinates']]
    return [m(g['coordinates'])]

def dans_cadre(pts):
    return any(XMIN - 5 < x < XMAX + 5 and YMIN - 5 < y < YMAX + 5 for x, y in pts)

def bordures_v2():
    """Liste (points, style, nom) des bordures basses, d'après les réponses de Hugues."""
    L = []
    def seg(a, b, style, nom):
        L.append(([a, b], style, nom))
    # Allée de la pergola du potager (z247) : buis des deux côtés
    seg((11.2, -14.5), (28.6, -13.2), BUIS, 'buis allée pergola potager N')
    seg((11.2, -17.8), (28.6, -16.5), BUIS, 'buis allée pergola potager S')
    # Allée de la pergola est (z017) : buis des deux côtés
    seg((31.5, -12.9), (67.0, -10.3), BUIS, 'buis allée pergola est N')
    seg((31.5, -16.3), (67.0, -13.6), BUIS, 'buis allée pergola est S')
    # Croix : le buis déborde de quelques mètres le long de l'allée centrale nord-sud (z245)
    for x in (28.6, 31.5):
        seg((x, -12.9), (x, -9.4), BUIS, 'croix de buis N')
        seg((x, -16.3), (x, -19.8), BUIS, 'croix de buis S')
    # Allée centrale nord-sud (z245) : oreilles de lapin des deux côtés, hors croix
    for x in (28.6, 31.5):
        seg((x, 18.8), (x, -9.4), OREILLES, 'oreilles de lapin N')
        seg((x, -19.8), (x, -47.0), OREILLES, 'oreilles de lapin S')
    # Allée le long des écuries (z246), côté est : lavandes (coupées aux allées transversales)
    for a, b in ((19.4, 2.4), (-0.6, -14.5), (-17.8, -46.2)):
        seg((11.2, a), (11.2, b), LAVANDE, 'lavande allée ouest')
    # Allée nord est-ouest, partie ouest (au nord du carré des arbres d'ombrage) : buis des deux côtés
    seg((11.2, 16.4), (28.6, 17.7), BUIS, 'buis allée nord (ouest) S')
    seg((11.2, 19.4), (31.5, 20.9), BUIS, 'buis allée nord (ouest) N')
    # Au droit de la piscine : le buis de l'allée nord ferme le U de la piscine, avec une porte au milieu
    seg((32.4, 20.2), (39.4, 20.7), BUIS, 'buis piscine N (ouest de la porte)')
    seg((41.2, 20.9), (47.9, 21.4), BUIS, 'buis piscine N (est de la porte)')
    # Allée nord est-ouest, partie est de la piscine (z018) : buis côté nord seulement
    seg((46.6, 23.9), (66.1, 25.4), BUIS, 'buis allée nord (est) N')
    return L

def dessiner(fond=None):
    im = Image.new('RGB', (LARG + LEG, HAUT), (252, 251, 247))
    if fond is not None:
        im.paste(fond, (0, 0))
    d = ImageDraw.Draw(im, 'RGBA')
    sur_photo = fond is not None

    # Quadrillage 5 m
    for x in range(XMIN, XMAX + 1, 5):
        d.line([p((x, YMIN)), p((x, YMAX))], fill=(0, 0, 0, 28 if x % 10 else 55), width=1)
        if x % 10 == 0:
            d.text((p((x, YMAX))[0] - 8, MARGE_H - 20), f'{x}', fill=(90, 90, 90), font=FP)
    for y in range(YMIN, YMAX + 1, 5):
        d.line([p((XMIN, y)), p((XMAX, y))], fill=(0, 0, 0, 28 if y % 10 else 55), width=1)
        if y % 10 == 0:
            d.text((MARGE_G - 34, p((XMIN, y))[1] - 7), f'{y}', fill=(90, 90, 90), font=FP)

    # Bâtiments
    for f in site['features']:
        if f['properties'].get('couche') != 'batiment':
            continue
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in polys:
            pts = [m(c) for c in poly[0]]
            if dans_cadre(pts):
                d.polygon([p(q) for q in pts], fill=(150, 150, 155, 90 if sur_photo else 255), outline=(60, 60, 60))

    # Fond : pelouse sur toute la partie est du jardin clos (rien ne reste vide)
    d.polygon([p(q) for q in [(31.5, -47.0), (71.8, -45.0), (71.8, 28.8), (31.5, 24.4)]],
              fill=REMPL['pelouse'] + ((70,) if sur_photo else (255,)))
    # Surfaces
    for t in ['bois', 'pelouse', 'potager', 'plate_bande', 'allee', 'eau']:
        for f in zones['features']:
            pr = f['properties']
            if pr.get('type') != t or f['geometry']['type'] != 'Polygon':
                continue
            pts = geom_m(f)
            if not dans_cadre(pts):
                continue
            c = REMPL.get(t, (220, 220, 220))
            d.polygon([p(q) for q in pts], fill=c + ((70,) if sur_photo else (255,)), outline=COUL.get(t, '#888'))
    A = (70,) if sur_photo else (255,)
    # Allée ouest élargie jusqu'au pied des Écuries, puis jusqu'aux haies z401 / z399 au sud
    d.polygon([p(q) for q in [(6.6, 21.5), (7.7, 21.5), (7.7, -46.2), (7.6, -45.7), (7.3, -3.0), (7.2, -0.8)]],
              fill=REMPL['allee'] + A)
    # Allée nord continue : des Écuries au mur est, jusqu'au pied de la Maison du jardinier, du mur et des annexes
    d.polygon([p(q) for q in [(6.6, 21.5), (17.1, 22.1), (17.7, 22.9), (32.5, 24.5), (32.5, 24.1), (41.7, 24.7),
                              (41.8, 26.2), (46.6, 25.9), (46.6, 23.9), (47.9, 21.4), (32.4, 20.2), (31.5, 20.1),
                              (28.6, 17.7), (11.2, 16.4), (7.7, 16.4)]], fill=REMPL['allee'] + A)

    # Cultures de l'été 2017, du nord au sud (rangs est-ouest, nombre et largeur approximatifs)
    reperes = []
    def rangs(ya, yb, n, couleur, num, xa=12.0, xb=27.8):
        h = (ya - yb) / n
        for i in range(n):
            y1 = ya - h * (i + 0.15); y2 = ya - h * (i + 0.85)
            dy = (xb - 11.2) * 0.075  # les carrés suivent la légère rotation du jardin
            d.polygon([p((xa, y1)), p((xb, y1 + dy)), p((xb, y2 + dy)), p((xa, y2))],
                      fill=couleur + (190,), outline=(60, 80, 40, 200))
        reperes.append((num, (xb, (ya + yb) / 2 + 0.6)))
    rangs(-1.3, -9.8, 6, (130, 170, 70), '1')        # courgettes + persil
    rangs(-10.2, -13.6, 1, (200, 150, 60), '2')      # potirons (grande planche)
    rangs(-18.6, -24.4, 4, (170, 95, 110), '3')      # rhubarbe
    rangs(-27.6, -33.2, 4, (190, 60, 70), '5')       # groseilliers
    rangs(-34.4, -46.2, 7, (200, 80, 120), '6')      # framboisiers (bout sud)
    # 4 : double bordure de lavande au milieu du carré sud
    for yy in (-25.2, -26.8):
        d.line([p((11.7, yy)), p((28.1, yy + 1.25))], fill=LAVANDE[0], width=int(LAVANDE[1] * PX))
    reperes.append(('4', (28.1, -25.4)))

    # Murs, haies, pergolas venant de zones.json
    for f in zones['features']:
        pr = f['properties']; g = f['geometry']
        if pr['id'] in REMPLACEES or pr['id'] == 'z113':
            continue
        if g['type'] != 'LineString' and not (pr.get('type') == 'haie_taillee' and g['type'] == 'Polygon'):
            continue
        pts = geom_m(f)
        if not dans_cadre(pts):
            continue
        t = pr.get('type')
        if t == 'mur':
            d.line([p(q) for q in pts], fill=(170, 40, 35), width=7)
        elif t == 'haie_taillee':
            larg = 1.0 if g['type'] == 'Polygon' else (pr.get('largeur_m') or 0.8)
            d.line([p(q) for q in pts], fill=(40, 95, 40), width=max(4, int(larg * PX)))
        elif t == 'bordure':
            d.line([p(q) for q in pts], fill=(20, 150, 100), width=max(4, int((pr.get('largeur_m') or 0.5) * PX)))
        elif t == 'autre':  # pergolas : arceaux (+ rosiers grimpants sur la pergola est)
            d.line([p(q) for q in pts], fill=(110, 80, 50), width=3)
            L = math.dist(pts[0], pts[-1]); n = max(2, int(L / 2.5))
            for i in range(n + 1):
                x = pts[0][0] + (pts[-1][0] - pts[0][0]) * i / n
                y = pts[0][1] + (pts[-1][1] - pts[0][1]) * i / n
                d.line([p((x, y + 1.7)), p((x, y - 1.7))], fill=(110, 80, 50), width=3)
                if pr['id'] == 'z426':
                    for s in (1.7, -1.7):
                        cx, cy = p((x, y + s))
                        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(220, 90, 140), outline=(150, 40, 80))
        elif t == 'haie':
            d.line([p(q) for q in pts], fill=(80, 130, 60), width=8)

    # Haie de buis de la piscine en U (ouest, sud, est), ouverte au nord
    d.line([p(q) for q in [(47.9, 21.4), (48.9, 4.8), (34.0, 3.5), (32.4, 20.2)]], fill=(40, 95, 40), width=int(1.0 * PX), joint='curve')
    # Porte (deux vantaux) dans le buis nord de la piscine
    for xa, xb in ((39.4, 40.3), (40.3, 41.2)):
        d.line([p((xa, 20.7 + (xa - 39.4) * 0.11)), p((xb - 0.3, 20.7 + (xb - 39.4) * 0.11 - 0.6))], fill=(90, 60, 30), width=4)
    q = p((40.3, 19.2)); d.text(q, 'porte', fill=(90, 60, 30), font=FP, anchor='mm')

    # Bordures basses v2
    for pts, (col, larg), nom in bordures_v2():
        d.line([p(q) for q in pts], fill=col, width=max(4, int(larg * PX)))

    # Arbres, ifs, buissons
    for f in zones['features']:
        pr = f['properties']
        if f['geometry']['type'] != 'Point' or pr.get('type') not in ('arbre', 'if', 'buisson'):
            continue
        (x, y), = geom_m(f)
        if not (XMIN < x < XMAX and YMIN < y < YMAX):
            continue
        r = pr.get('rayon') or 1.5
        cx, cy = p((x, y))
        if pr['id'] in OMBRAGE:
            col = (150, 120, 60)
        elif pr['id'] in POMMIERS:
            col = (200, 60, 50)
        else:
            col = {'arbre': (60, 120, 50), 'if': (25, 70, 30), 'buisson': (90, 140, 70)}[pr['type']]
        d.ellipse([cx - r * PX, cy - r * PX, cx + r * PX, cy + r * PX], fill=col + (60,), outline=col + (230,), width=2)
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=col)

    # Repères numérotés
    for num, (x, y) in reperes:
        q = p((x + 1.6, y))
        d.ellipse([q[0] - 13, q[1] - 13, q[0] + 13, q[1] + 13], fill=(200, 40, 40), outline='white', width=2)
        d.text((q[0] - 5, q[1] - 9), num, fill='white', font=FG)

    def etiq(xy, txt):
        x, y = p(xy)
        d.text((x, y), txt, fill=(30, 30, 30), font=F, anchor='mm', stroke_width=3, stroke_fill=(255, 255, 255))
    etiq((-2, 10), 'Écuries')
    etiq((45, 31.5), 'mur nord')
    etiq((40.4, 21), 'piscine')
    etiq((55, 5), 'verger')
    etiq((20, 10), "arbres d'ombrage en parasol")
    etiq((50, -6.5), 'pommiers + pergola de rosiers')
    etiq((48, -32), 'pelouse sud')
    etiq((76, -8), 'mur est')

    # Titre, nord, échelle
    d.text((MARGE_G, 18), f"La Renaudière — jardin et potager clos, état de l'été 2017 — plan 2D {VERSION} (à valider)",
           fill=(20, 20, 20), font=FT)
    d.text((MARGE_G, 52), "Quadrillage 5 m, cotes en mètres (repère local). Structure : zones de la maquette. "
           "Cultures et bordures : réponses de Hugues du 20 nov. 2026 + drone de juillet 2017.", fill=(70, 70, 70), font=F)
    nx, ny = LARG - 60, MARGE_H + 40
    d.polygon([(nx, ny - 30), (nx - 10, ny), (nx + 10, ny)], fill=(30, 30, 30))
    d.text((nx - 6, ny + 4), 'N', fill=(30, 30, 30), font=FG)
    ex, ey = MARGE_G + 10, HAUT - 30
    d.rectangle([ex, ey, ex + 10 * PX, ey + 8], fill=(30, 30, 30))
    d.text((ex + 10 * PX + 8, ey - 5), '10 m', fill=(30, 30, 30), font=F)

    # Légende
    lx, ly = LARG + 20, MARGE_H
    d.text((lx, ly), 'Légende', fill=(20, 20, 20), font=FG); ly += 32
    items = [
        ((170, 40, 35), 'mur (2,5 m supposé)'), ((40, 95, 40), 'haie taillée'),
        (BUIS[0], 'bordure de buis'), (LAVANDE[0], 'bordure de lavande'),
        (OREILLES[0], 'bordure d\'oreilles de lapin'), ((110, 80, 50), 'pergola (arceaux)'),
        ((220, 90, 140), 'rosiers grimpants (pergola est)'),
        ((236, 222, 184), 'allée gravier'), ((196, 224, 170), 'pelouse'), ((150, 200, 235), 'piscine'),
        ((150, 120, 60), "arbre d'ombrage en parasol"), ((200, 60, 50), 'pommier'),
        ((60, 120, 50), 'autre arbre (couronne LiDAR)'), ((150, 150, 155), 'bâtiment'),
    ]
    for c, t in items:
        d.rectangle([lx, ly, lx + 26, ly + 16], fill=c, outline=(60, 60, 60)); d.text((lx + 36, ly), t, fill=(30, 30, 30), font=F); ly += 25
    ly += 12
    d.text((lx, ly), 'Potager, été 2017 (du nord au sud)', fill=(20, 20, 20), font=FG); ly += 28
    notes = [
        '1  Courgettes et persil (rangs est-ouest).',
        '2  Potirons (grande planche).',
        '3  Rhubarbe.',
        '4  Double bordure de lavande.',
        '5  Groseilliers.',
        '6  Framboisiers (bout sud, cultivé en 2017).',
        'Nombre et largeur des rangs : approximatifs.',
        '',
        'Choix faits par Claude, à confirmer',
        'a. Courgettes / potirons / persil = carré du',
        '   milieu ; rhubarbe et groseilles = carré sud ;',
        '   framboises = bout sud.',
        "b. Oreilles de lapin des deux côtés de l'allée",
        '   centrale, sauf sur la croix de buis.',
        '   Croix : 3,5 m de buis de chaque côté.',
        "c. Allée nord : continue des Écuries au mur est.",
        "   À l'ouest, buis à 3 m l'un de l'autre ; entre",
        '   le buis nord et la Maison du jardinier : gravier ?',
        '   Porte de la piscine : une seule, au milieu ?',
        "d. Allée transversale entre les arbres d'ombrage",
        '   et le carré du milieu : sans bordure.',
        "e. Les « boules » des bordures z417/z418 sont",
        '   remplacées par le buis au bord de l\'allée.',
    ]
    for t in notes:
        d.text((lx, ly), t, fill=(30, 30, 30), font=F); ly += 21
    return im

def fond_ign():
    x0, y0, x1, y1 = zones['emprise_photo']
    ph = Image.open(os.path.join(RACINE, 'sources', 'donnees-publiques', 'ortho-ign-actuelle-25cm.jpg')).convert('RGB')
    W, H = ph.size
    fond = Image.new('RGB', (LARG, HAUT), (252, 251, 247))
    lon_a = LON0 + XMIN / KX; lon_b = LON0 + XMAX / KX
    lat_a = LAT0 + YMAX / KY; lat_b = LAT0 + YMIN / KY
    box = ((lon_a - x0) / (x1 - x0) * W, (y1 - lat_a) / (y1 - y0) * H,
           (lon_b - x0) / (x1 - x0) * W, (y1 - lat_b) / (y1 - y0) * H)
    c = ph.crop(tuple(int(round(v)) for v in box)).resize((int((XMAX - XMIN) * PX), int((YMAX - YMIN) * PX)), Image.LANCZOS)
    fond.paste(c, (MARGE_G, MARGE_H))
    return fond

if __name__ == '__main__':
    a = dessiner()
    a.save(os.path.join(SORTIE, f'plan-jardin-2017-{VERSION}.png'))
    b = dessiner(fond_ign())
    b.save(os.path.join(SORTIE, f'plan-jardin-2017-{VERSION}-sur-photo-ign.jpg'), quality=88)
    print('ok', a.size)
