"""Délimite les pelouses et les allées du domaine sur les photos aériennes IGN.

Pourquoi : la photo aérienne actuelle date d'un été sec. L'herbe y est jaune et se confond avec le gravier.
On croise donc quatre sources, toutes calées sur le même rectangle (25 cm par pixel) :
- la photo infrarouge IGN (même prise de vue que la photo actuelle) : la végétation vivante y est rouge,
  le gravier et la terre nue y sont gris-bleu clair ;
- la photo IGN 2006-2010, prise quand l'herbe était verte : les allées y sont beiges ;
- la photo actuelle ;
- le LiDAR (hauteur au-dessus du sol) : au-dessus de 2,5 m, c'est un arbre, pas une pelouse.

Chaque pixel du domaine reçoit une classe : pelouse, allée ou cour (gravier, terre battue), arbres, eau,
bâtiment, haie basse. Hors des parcelles du domaine (avec une marge de 12 m), on ne classe rien.
Une allée est soit minérale sur la photo infrarouge ET claire sur l'une des deux photos en couleurs, soit
franchement beige sur la photo 2006-2010 sans être redevenue de l'herbe dense depuis. Les petits îlots
(moins de 6 m²) sont effacés.

Sorties :
- plan-masse/sols.png : une classe par pixel (image à palette), relue par maquette-3d/outils/preparer_donnees.py ;
- plan-masse/sols-plan.png : le même plan en couleurs, semi-transparent, pour la page plan-masse/index.html ;
- prive/sols-controle.jpg : contrôle, plan à gauche et photo 2006-2010 à droite.

Usage (depuis la racine du projet) :  py plan-masse/outils/sols_v1.py
Bibliothèques : numpy, Pillow
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DP = os.path.join(RACINE, 'sources', 'donnees-publiques')
O, S, E, N = -0.0090, 48.0558, -0.0012, 48.0620
W, H = 2324, 2760                                   # 25 cm par pixel
CLASSES = ['hors domaine', 'pelouse', 'allée ou cour', 'arbres', 'eau', 'bâtiment', 'haie ou massif bas']
COULEURS = [(0, 0, 0), (126, 176, 86), (214, 196, 160), (44, 96, 48), (70, 120, 160), (90, 80, 80), (84, 130, 70)]

lire = lambda nom: np.asarray(Image.open(os.path.join(DP, nom)).convert('RGB').resize((W, H), Image.BILINEAR), np.float32)
irc, p2008, act = lire('ortho-ign-infrarouge-25cm.jpg'), lire('ortho-ign-2006-2010.jpg'), lire('ortho-ign-actuelle-25cm.jpg')
GW, GH = 1162, 1380
mnh = np.clip(np.fromfile(os.path.join(DP, 'lidar-hd-mns-altitudes.bil'), '<f4').reshape(GH, GW)
              - np.fromfile(os.path.join(DP, 'lidar-hd-mnt-altitudes.bil'), '<f4').reshape(GH, GW), 0, None)
mnh = np.asarray(Image.fromarray(mnh).resize((W, H), Image.BILINEAR))

site = json.load(open(os.path.join(RACINE, 'plan-masse', 'site.geojson'), encoding='utf-8'))
px = lambda lon, lat: ((lon - O) / (E - O) * W, (N - lat) / (N - S) * H)


def masque(couches, dilate=0, noms=None):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for f in site['features']:
        p, g = f['properties'], f['geometry']
        if p.get('couche') not in couches or (noms and p.get('nom') not in noms):
            continue
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']] if g['type'] == 'Polygon' else []
        for poly in polys:
            d.polygon([px(q[0], q[1]) for q in poly[0]], fill=255)
    if dilate:
        im = im.filter(ImageFilter.MaxFilter(dilate * 2 + 1))
    return np.asarray(im) > 0


domaine = masque(['parcelle'], dilate=24)             # 12 m de marge : les allées longent les limites
# la marge se fait en deux fois (le filtre de Pillow est limité en taille)
eau = masque(['eau'], dilate=1)
bati = masque(['batiment'], dilate=2)

# --- Indices de couleur ------------------------------------------------------------------------------------
lum = lambda a: 0.3 * a[..., 0] + 0.6 * a[..., 1] + 0.1 * a[..., 2]
# Infrarouge couleur : canal rouge = proche infrarouge, vert = rouge visible. Végétation vivante : PIR >> rouge
ndvi = (irc[..., 0] - irc[..., 1]) / (irc[..., 0] + irc[..., 1] + 1)
mineral_irc = (ndvi < 0.04) & (lum(irc) > 105)
# 2006-2010 : allée beige (rouge > vert > bleu, clair), herbe verte (vert dominant)
r, g, b = p2008[..., 0], p2008[..., 1], p2008[..., 2]
beige_2008 = (r > g + 6) & (g > b + 6) & (lum(p2008) > 120)
vert_2008 = (g > r + 4)
# actuelle : gravier clair et peu coloré
ra, ga, ba = act[..., 0], act[..., 1], act[..., 2]
clair_act = (lum(act) > 150) & (np.abs(ra - ba) < 60)

arbres = mnh > 2.5
bas = (mnh > 0.6) & ~arbres                          # haies, massifs, buis, ifs taillés
allee = mineral_irc & (beige_2008 | clair_act) & ~arbres & ~bas
# Allées étroites ou sous les branches : franchement beiges sur la photo 2006-2010, et pas de végétation dense
# aujourd'hui sur l'infrarouge (une allée abandonnée depuis, redevenue herbe, n'est pas comptée)
tres_beige = (r > g + 12) & (g > b + 10) & (lum(p2008) > 138)
allee |= tres_beige & (ndvi < 0.16) & ~bas & (mnh < 6)


def lisser(m, n_ouv=1, n_ferm=2):
    """Retire les points isolés (ouverture) puis bouche les petits trous (fermeture)."""
    im = Image.fromarray((m * 255).astype(np.uint8))
    for _ in range(n_ouv):
        im = im.filter(ImageFilter.MinFilter(3))
    for _ in range(n_ouv + n_ferm):
        im = im.filter(ImageFilter.MaxFilter(3))
    for _ in range(n_ferm):
        im = im.filter(ImageFilter.MinFilter(3))
    return np.asarray(im) > 127


def sans_ilots(m, mini):
    """Efface les composantes de moins de `mini` pixels (parcours simple, sans bibliothèque)."""
    m = m.copy()
    vu = np.zeros_like(m)
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys, xs):
        if vu[y0, x0]:
            continue
        pile, comp = [(y0, x0)], []
        vu[y0, x0] = True
        while pile:
            y, x = pile.pop()
            comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not vu[yy, xx]:
                    vu[yy, xx] = True
                    pile.append((yy, xx))
        if len(comp) < mini:
            for y, x in comp:
                m[y, x] = False
    return m


allee = sans_ilots(lisser(allee & domaine), 96)       # 96 px = 6 m²
# Les allées et cours déjà tracées à la main dans site.geojson (gravier) complètent la lecture des photos :
# elles passent sous les arbres, là où aucune photo ne voit le sol.
im_t = Image.new('L', (W, H), 0)
d_t = ImageDraw.Draw(im_t)
for f in site['features']:
    p_, g_ = f['properties'], f['geometry']
    if p_.get('couche') == 'allee' and p_.get('revetement') in ('gravier', 'gravillon'):
        d_t.line([px(q[0], q[1]) for q in g_['coordinates']], fill=255, width=max(2, round(p_.get('largeur_m', 3) * 4)), joint='curve')
    if p_.get('couche') == 'sol' and p_.get('revetement') == 'gravier':
        d_t.polygon([px(q[0], q[1]) for q in g_['coordinates'][0]], fill=255)
allee |= (np.asarray(im_t) > 0) & domaine
classe = np.zeros((H, W), np.uint8)
classe[domaine] = 1
classe[domaine & bas] = 6
classe[domaine & arbres] = 3
classe[allee] = 2
# Les zones tracées dans l'éditeur (zones.html, reversées par zones_vers_site.py) priment sur la lecture des
# photos, y compris sous les arbres : pelouses, puis plates-bandes et massifs, puis allées et cours par-dessus.
def masque_sol(revetement):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for f in site['features']:
        p_, g_ = f['properties'], f['geometry']
        if p_.get('couche') == 'sol' and p_.get('revetement') == revetement and g_['type'] == 'Polygon':
            d.polygon([px(q[0], q[1]) for q in g_['coordinates'][0]], fill=255)
    return np.asarray(im) > 0


classe[masque_sol('pelouse')] = 1
classe[masque_sol('plate-bande')] = 6
classe[np.asarray(im_t) > 0] = 2
# z170 (pelouse devant la façade nord-ouest) prime sur le débord de l'allée d'arrivée (z004)
im_170 = Image.new('L', (W, H), 0)
d_170 = ImageDraw.Draw(im_170)
for f in site['features']:
    if (f['properties'].get('zone') == 'z170' or f['properties'].get('id') == 'z170') and f['geometry']['type'] == 'Polygon':
        d_170.polygon([px(q[0], q[1]) for q in f['geometry']['coordinates'][0]], fill=255)
classe[np.asarray(im_170) > 0] = 1
classe[eau] = 4
classe[bati] = 5
# Une pelouse est de l'herbe : là où rien de vivant ne pousse sur aucune photo et où ce n'est pas une allée
# (ombre portée, toit non relevé), on laisse « pelouse » par défaut ; c'est la classe du domaine sans autre indice.

pal = Image.fromarray(classe, 'P')
pal.putpalette(sum(COULEURS, ()) + (0,) * (768 - 3 * len(COULEURS)))
pal.save(os.path.join(RACINE, 'plan-masse', 'sols.png'), optimize=True)
rgba = np.zeros((H, W, 4), np.uint8)
for k, c in enumerate(COULEURS):
    rgba[classe == k] = (*c, 0 if k == 0 else 215)
Image.fromarray(rgba).save(os.path.join(RACINE, 'plan-masse', 'sols-plan.png'), optimize=True)
ctl = Image.new('RGB', (W * 2, H))
ctl.paste(Image.fromarray(rgba).convert('RGB'), (0, 0))
ctl.paste(Image.fromarray(p2008.astype(np.uint8)), (W, 0))
os.makedirs(os.path.join(RACINE, 'prive'), exist_ok=True)
ctl.resize((W, H // 2)).save(os.path.join(RACINE, 'prive', 'sols-controle.jpg'), quality=85)
tot = domaine.sum()
print('surface classée :', round(tot / 16 / 10000, 2), 'ha')
for k, nom in enumerate(CLASSES[1:], 1):
    n_ = int((classe == k).sum())
    print(f'  {nom:22s} {n_ / 16:9.0f} m²  {100 * n_ / tot:5.1f} %')
