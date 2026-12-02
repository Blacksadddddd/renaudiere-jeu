"""Dessine les murs du château « à plat » : enduit, plaques où l'enduit est tombé et pierres apparentes,
chaînes d'angle, pierres d'encadrement, soubassement humide.

Pourquoi : les défauts des murs ne sont pas des volumes, ce sont des dessins sur les murs. On les dessine une
fois, mur par mur, déroulés comme une bande de papier peint (longueur le long du mur, altitude en hauteur).
Le même dessin sert deux fois : en version « papier » (traits) sur les élévations, et en version couleur
plaquée sur la maquette 3D.

D'où viennent les défauts :
- Façade nord (corps de logis et pavillon) : relevés automatiquement sur la photo de face
  sources/photos/chateau/chateau-nord-face.jpg, redressée à l'échelle des élévations (44,2 px par mètre,
  calée sur l'angle du pavillon et le linteau du premier étage). Une zone plus sombre ou plus rousse que
  l'enduit voisin est comptée comme pierre apparente.
- Autres murs : pas de photo de face. La part de pierre apparente de chaque mur est ESTIMÉE à l'œil sur les
  photos (table MURS ci-dessous) et la place exacte des plaques est tirée au hasard. À reprendre mur par mur.

Usage (depuis la racine du projet) :
    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --geometrie
    py maquette-3d/outils/dessin_murs.py
Écrit maquette-3d/blender/murs-couleur.jpg, murs-papier.png et murs-atlas.json.
Bibliothèques : Pillow, numpy
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
BL = os.path.join(ICI, 'blender')
GEO = json.load(open(os.path.join(BL, 'murs-geometrie.json'), encoding='utf-8'))
BAS = GEO['bas']
PXM, TAILLE = 60, 4096                      # 60 px par mètre : 1 px = 1,7 cm
random.seed(7)
RNG = np.random.default_rng(7)

# --- Ce qu'on sait de chaque mur (estimé sur les photos, sauf mention « photo ») -------------------------
# faces : pour un mur à pans, une entrée par pan (dans l'ordre des coins) ; pour une tour ronde, une seule.
# pierre = part du mur où l'enduit est tombé (0 à 1) ; enduit = couleur de l'enduit ; chaines = chaînes d'angle
# en pierre de taille ; harpes = pierres d'encadrement des baies visibles (une longue, une courte).
OCRE, BEIGE, SAUMON, GRIS = (176, 150, 112), (182, 166, 134), (201, 150, 104), (150, 140, 124)
MURS = {
    # corps : nord (photo), est (caché par le pavillon), sud (enduit presque tout tombé), ouest
    'corps': dict(faces=[dict(photo='nord', enduit=BEIGE), dict(pierre=0.3, enduit=BEIGE), dict(pierre=0.7, enduit=OCRE, bas=1), dict(pierre=0.3, enduit=BEIGE)]),
    # pavillon : nord (photo), est (enduit en place, écaillé en haut), sud (pierre nue, sombre), ouest
    'pavillon': dict(faces=[dict(photo='nord', enduit=BEIGE), dict(pierre=0.12, enduit=BEIGE, haut=0.5), dict(pierre=0.9, enduit=OCRE, sombre=0.8),
                            dict(pierre=0.3, enduit=BEIGE)], chaines=True),
    # tour d'escalier : pierre apparente, restes d'enduit clair, chaînes d'angle blanches et harpes aux baies
    'es': dict(faces=[dict(pierre=0.6, enduit=GRIS)] * 4, chaines=True, harpes=True),
    # tour octogonale : enduit saumon en bon état, chaîne de pierre blanche à chaque angle
    'oc': dict(faces=[dict(pierre=0.05, enduit=SAUMON)] * 8, chaines=True, chaine_long=(0.42, 0.24)),
    'tour': dict(faces=[dict(pierre=0.1, enduit=BEIGE, haut=0.4)]),
    'so': dict(faces=[dict(pierre=0.35, enduit=OCRE, bas=1)]),
}
# Photo de face nord redressée : x = X0 + (u - uB) * ECH ; y = Y0 - (alt - ALT_Y0) * ECH (voir l'en-tête)
PHOTO_NORD = dict(fichier='sources/photos/chateau/chateau-nord-face.jpg', ech=44.2, x0=598, y0=681, alt_y0=129.85, repere=(9.03, -5.59))

PIERRES_VISIBLES = False                    # voir le dessin : l'enduit abîmé est plus sombre, sans moellons apparents
DESCENTES_NORD = (2.25, 12.86, 18.34)      # distance en mètres depuis l'angle nord-ouest du corps (voir chateau.py, descentes)

# --- Géométrie : chaque mur déroulé ---------------------------------------------------------------------
def pans(m):
    """Liste des pans (p, q, s0) d'un mur à pans : s0 = distance déroulée au début du pan."""
    c, out, s = m['coins'], [], 0.0
    for i in range(len(c)):
        p, q = c[i], c[(i + 1) % len(c)]
        out.append((p, q, s))
        s += math.hypot(q[0] - p[0], q[1] - p[1])
    return out, s


ATLAS, y_cur, x_cur, h_rang = {}, 0, 0, 0
for nom, m in GEO['murs'].items():
    long_ = pans(m)[1] if m['type'] == 'poly' else 2 * math.pi * m['r']
    w, h = int(math.ceil(long_ * PXM)), int(math.ceil((m['haut'] - BAS) * PXM))
    if x_cur + w > TAILLE:
        x_cur, y_cur, h_rang = 0, y_cur + h_rang + 8, 0
    ATLAS[nom] = dict(m, x0=x_cur, y0=y_cur, w=w, h=h, long=long_)
    x_cur, h_rang = x_cur + w + 8, max(h_rang, h)
assert y_cur + h_rang <= TAILLE, 'atlas trop petit'


def baies_du_mur(nom):
    """Baies du mur en coordonnées déroulées : (s, alt, largeur, hauteur)."""
    m, out = ATLAS[nom], []
    for x, z, alt, l, h, ux, uz in GEO['baies'].get(nom, []):
        if m['type'] == 'rond':
            a = math.atan2(z - m['centre'][1], x - m['centre'][0]) % (2 * math.pi)
            out.append((a * m['r'], alt, l, h))
            continue
        best = None
        for p, q, s0 in pans(m)[0]:
            lg = math.hypot(q[0] - p[0], q[1] - p[1]); ax, az = (q[0] - p[0]) / lg, (q[1] - p[1]) / lg
            t = (x - p[0]) * ax + (z - p[1]) * az
            d = abs((x - p[0]) * az - (z - p[1]) * ax)
            if abs(ax * ux + az * uz) > 0.9 and -0.2 < t < lg + 0.2 and (best is None or d < best[0]):
                best = (d, s0 + t)
        if best and best[0] < 1.5:
            out.append((best[1], alt, l, h))
    return out


def bruit(w, h, maille, octaves=4):
    """Bruit lisse entre 0 et 1 (grilles aléatoires agrandies), maille en pixels."""
    tot, amp, somme = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gw, gh = max(2, int(w / maille) + 2), max(2, int(h / maille) + 2)
        g = Image.fromarray((RNG.random((gh, gw)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        tot += np.asarray(g, np.float32) / 255 * amp
        somme += amp; amp *= 0.5; maille = max(2, maille / 2)
    return tot / somme


# --- Photo nord : masque des pierres apparentes et teinte de l'enduit -------------------------------------
def lire_photo_nord(nom, i_face, w, h, s0, lg, p, q):
    """Pour un pan nord : (masque pierre 0..1, teinte relative de l'enduit) lus sur la photo redressée."""
    P = PHOTO_NORD
    im = np.asarray(Image.open(os.path.join(RACINE, P['fichier'])).convert('RGB'), np.float32)
    el = json.load(open(os.path.join(ICI, 'elevations', 'elevations.json'), encoding='utf-8'))['elevation-nord']
    d, c = np.array(el['droite']), np.array(el['cible'])
    uB = (np.array(P['repere']) - c) @ d
    ax, az = (q[0] - p[0]) / lg, (q[1] - p[1]) / lg
    jj, ii = np.mgrid[0:h, 0:int(lg * PXM)]
    s = ii / PXM; alt = ATLAS[nom]['haut'] - jj / PXM
    u = (p[0] + ax * s - c[0]) * d[0] + (p[1] + az * s - c[1]) * d[1]
    px = np.clip(P['x0'] + (u - uB) * P['ech'], 0, im.shape[1] - 1).astype(int)
    py = np.clip(P['y0'] - (alt - P['alt_y0']) * P['ech'], 0, im.shape[0] - 1).astype(int)
    rgb = im[py, px]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = 0.3 * r + 0.6 * g + 0.1 * b
    # ce qui n'est pas du mur sur la photo : buis, arbres, et les baies (avec une marge, la photo n'est pas la maquette)
    # hors mur aussi : l'ombre sous la corniche, le pied humide (limite vers 124 m), et le bout du mur caché par le pavillon
    cache = (g > r + 4) | (lum < 45) | (alt < 124.0) | (alt > ATLAS[nom]['haut'] - 0.5) | (px < 5)
    if nom == 'corps':
        cache |= s > lg - 0.7
    if nom == 'corps':
        for sd in DESCENTES_NORD:                              # descentes d'eau en zinc : sombres, mais ce ne sont pas des pierres
            cache |= np.abs(s + s0 - sd) < 0.22
    for bs, ba, bl, bh in baies_du_mur(nom):
        cache |= (np.abs(s + s0 - bs) < bl / 2 + 0.5) & (np.abs(alt - ba) < bh / 2 + 0.55)
    def flou(a, n):
        # flou large et rapide : on réduit l'image puis on l'agrandit (Pillow ne floute pas les images en nombres réels)
        im_ = Image.fromarray(np.ascontiguousarray(a, np.float32))
        k_ = max(1.0, n / 1.5)
        pt = im_.resize((max(2, int(a.shape[1] / k_)), max(2, int(a.shape[0] / k_))), Image.BOX)
        return np.asarray(pt.resize((a.shape[1], a.shape[0]), Image.BILINEAR), np.float32)

    def moyenne_locale(a, n=90):
        return flou(np.where(cache, 0, a), n) / np.maximum(flou((~cache) * 1.0, n), 0.02)
    ref_l, ref_rb = moyenne_locale(lum), moyenne_locale(r - b)
    roux = (r - b) - ref_rb
    pierre = ((roux > 8) & (lum < ref_l * 0.99)) | (lum < ref_l * 0.88)
    pierre &= ~cache
    masque = flou(pierre * 255.0, 1.5) / 255
    med = np.median(lum[~cache])
    vu = flou((~cache) * 1.0, 30)
    teinte = np.where(vu > 0.3, moyenne_locale(lum, 30), med) / med
    teinte = np.clip(flou(teinte, 12), 0.78, 1.12)
    teinte[alt < 123.5] = np.minimum(teinte[alt < 123.5], 0.82)    # pied de mur caché par les buis : humide, sombre
    return masque, teinte


# --- Dessin ------------------------------------------------------------------------------------------------
couleur = Image.new('RGB', (TAILLE, TAILLE), BEIGE)
papier = Image.new('RGB', (TAILLE, TAILLE), (250, 248, 244))
PIERRES = [((120, 76, 56), 0.3), ((130, 104, 80), 0.28), ((152, 138, 114), 0.24), ((116, 110, 102), 0.18)]   # roussard, grès, gris
NB = dict(pierres=0, plaques=0)


def pierre_au_hasard(sombre=0.0):
    t, acc = random.random(), 0
    for col, part in PIERRES:
        acc += part
        if t <= acc:
            break
    k = (0.82 + random.random() * 0.36) * (1 - 0.45 * sombre)
    if sombre:
        col = tuple(0.5 * c + 0.5 * 105 for c in col)        # lichen gris sur les murs sans enduit du sud
    return tuple(int(min(255, c * k)) for c in col)


for nom, m in ATLAS.items():
    w, h, conf = m['w'], m['h'], MURS[nom]
    faces = pans(m)[0] if m['type'] == 'poly' else [(None, None, 0.0)]
    limites = [f[2] for f in faces] + [m['long']]
    masque = np.zeros((h, w), np.float32); teinte = np.ones((h, w), np.float32)
    enduit = np.zeros((h, w, 3), np.float32); sombre = np.zeros((h, w), np.float32)
    jj = np.mgrid[0:h, 0:w][0]
    alt = m['haut'] - jj / PXM
    b1, b2 = bruit(w, h, 2.2 * PXM), bruit(w, h, 0.5 * PXM, 3)
    for i, f in enumerate(conf['faces']):
        a, b = int(limites[i] * PXM), min(w, int(limites[i + 1] * PXM))
        enduit[:, a:b] = f['enduit']
        sombre[:, a:b] = f.get('sombre', 0)
        if f.get('photo') == 'nord':
            mq, tt = lire_photo_nord(nom, i, w, h, limites[i], limites[i + 1] - limites[i], faces[i][0], faces[i][1])
            masque[:, a:a + mq.shape[1]] = mq[:, :b - a]; teinte[:, a:a + tt.shape[1]] = tt[:, :b - a]
        else:
            # plaques tirées au hasard : la part de pierre fixe le seuil ; « haut » concentre les plaques sous la corniche
            n_ = b1[:, a:b] * 0.7 + b2[:, a:b] * 0.3
            if 'bas' in f:                                      # enduit tombé surtout en bas du mur
                n_ = n_ * (0.45 + 0.75 * (1 - np.clip((alt[:, a:b] - 119.5) / (m['haut'] - 119.5), 0, 1)) ** 1.5)
            if 'haut' in f:
                n_ = n_ * (0.45 + 0.75 * np.clip((alt[:, a:b] - BAS) / (m['haut'] - BAS), 0, 1) ** 2)
            seuil = np.quantile(n_, 1 - f['pierre'])
            masque[:, a:b] = np.clip((n_ - seuil) * 30 + 0.5, 0, 1)
            # soubassement : humidité et enduit tombé sur les deux premiers mètres au-dessus du sol
            teinte[:, a:b] = 0.9 + 0.2 * b1[:, a:b]
    # teinte générale : coulures verticales, pied de mur sombre
    coul = np.asarray(Image.fromarray((RNG.random((2, max(2, w // 14))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    teinte *= 0.93 + 0.1 * coul
    img = np.clip(enduit * teinte[..., None] * (0.96 + 0.08 * b2[..., None]), 0, 255).astype(np.uint8)
    sub_c = Image.fromarray(img); dc = ImageDraw.Draw(sub_c)
    sub_p = Image.new('RGB', (w, h), (250, 248, 244)); dp = ImageDraw.Draw(sub_p)
    baies = baies_du_mur(nom)

    def dans_baie(s, a, marge=0.0):
        return any(abs(s - bs) < bl / 2 + marge and abs(a - ba) < bh / 2 + marge for bs, ba, bl, bh in baies)

    # 1) Enduit abîmé. Hugues, 10 nov. 2026 : ce ne sont pas des pierres apparentes mais des endroits où l'enduit est plus
    # sombre, gris, jaune ou un peu roux selon la lumière. On assombrit donc l'enduit là où le masque est fort, avec une
    # teinte qui varie doucement, et on ne dessine plus de moellons (PIERRES_VISIBLES = False).
    arr0 = np.asarray(sub_c, np.float32)
    doux = np.asarray(Image.fromarray((np.clip(masque, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32)[..., None] / 255
    nuance = bruit(w, h, 1.4 * PXM, 3)[..., None]
    sombre_c = arr0 * (np.array([0.74, 0.72, 0.7], np.float32) * (1 - nuance) + np.array([0.86, 0.74, 0.6], np.float32) * nuance)
    sub_c = Image.fromarray(np.clip(arr0 * (1 - doux * 0.85) + sombre_c * doux * 0.85, 0, 255).astype(np.uint8)); dc = ImageDraw.Draw(sub_c)
    pap = np.asarray(sub_p, np.float32)
    sub_p = Image.fromarray(np.clip(pap * (1 - doux * 0.12), 0, 255).astype(np.uint8)); dp = ImageDraw.Draw(sub_p)
    y = 0.0 if PIERRES_VISIBLES else 1e9
    while y < h / PXM:
        hc = random.uniform(0.11, 0.24)
        s = -random.random() * 0.3
        while s < m['long']:
            lp = random.uniform(0.16, 0.48)
            cx, cy = int((s + lp / 2) * PXM), int((y + hc / 2) * PXM)
            if 0 <= cx < w and 0 <= cy < h and masque[max(0, cy - 4):cy + 5, max(0, cx - 7):cx + 8].mean() > 0.3 and not dans_baie(s + lp / 2, m['haut'] - (y + hc / 2), 0.2):
                j = lambda: random.uniform(-0.014, 0.014)
                g = 0.012
                pts = [((s + g + j()) * PXM, (y + g + j()) * PXM), ((s + lp / 2 + j()) * PXM, (y + g * 0.5 + j()) * PXM), ((s + lp - g + j()) * PXM, (y + g + j()) * PXM),
                       ((s + lp - g + j()) * PXM, (y + hc - g + j()) * PXM), ((s + lp / 2 + j()) * PXM, (y + hc - g * 0.5 + j()) * PXM), ((s + g + j()) * PXM, (y + hc - g + j()) * PXM)]
                dc.polygon(pts, fill=pierre_au_hasard(sombre[cy, cx]), outline=(84, 70, 56))
                dp.polygon(pts, fill=(236, 226, 214), outline=(70, 60, 52))
                NB['pierres'] += 1
            s += lp
        y += hc
    # 2) pierre de taille : chaînes d'angle (une longue, une courte) et harpes autour des baies
    TAILLE_C, TRAIT = (206, 198, 180), (120, 112, 100)

    def bloc(s0, s1, a0, a1):
        box = [s0 * PXM, (m['haut'] - a1) * PXM, s1 * PXM, (m['haut'] - a0) * PXM]
        k = random.uniform(0.9, 1.04)
        dc.rectangle(box, fill=tuple(int(c * k) for c in TAILLE_C), outline=TRAIT)
        dp.rectangle(box, fill=(255, 255, 255), outline=(40, 40, 40))

    if conf.get('chaines') and m['type'] == 'poly':
        for s_angle in limites:
            a_, k_ = BAS + 0.6, 0
            while a_ < m['haut'] - 0.35:
                c_l, c_c = conf.get('chaine_long', (0.62, 0.34))
                lg_ = c_l if k_ % 2 else c_c
                ht_ = random.uniform(0.27, 0.34)
                bloc(s_angle - lg_ if s_angle > 0.01 else m['long'] - lg_, s_angle if s_angle > 0.01 else m['long'], a_, a_ + ht_)
                lg2 = c_c if k_ % 2 else c_l                 # sur l'autre face de l'angle, l'inverse
                if s_angle < m['long'] - 0.01:
                    bloc(s_angle, s_angle + lg2, a_, a_ + ht_)
                a_ += ht_; k_ += 1
    if conf.get('harpes'):
        for bs, ba, bl, bh in baies:
            a_, k_ = ba - bh / 2 - 0.2, 0
            while a_ < ba + bh / 2 + 0.2:
                lg_ = 0.5 if k_ % 2 else 0.3
                for sg in (-1, 1):
                    e0 = bs + sg * (bl / 2 + 0.18)
                    bloc(min(e0, e0 + sg * lg_), max(e0, e0 + sg * lg_), a_, a_ + 0.29)
                a_ += 0.29; k_ += 1
    # 3) soubassement : limite de la zone humide, en trait interrompu sur le papier
    for s_px in range(0, w, 14):
        a_h = 123.4 + 0.5 * b1[min(h - 1, int((m['haut'] - 123.4) * PXM)), s_px]
        dp.line([(s_px, (m['haut'] - a_h) * PXM), (s_px + 7, (m['haut'] - a_h) * PXM)], fill=(150, 150, 170))
    arr = np.asarray(sub_c, np.float32)
    hum = np.clip((124.0 + 0.6 * b1 - alt) / 1.2, 0, 1) * np.where(alt > 119.5, 1, 0.6)
    arr *= (1 - 0.3 * hum)[..., None]
    arr += (RNG.random((h, w, 1)) - 0.5) * 9                 # grain
    sub_c = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    couleur.paste(sub_c, (m['x0'], m['y0'])); papier.paste(sub_p, (m['x0'], m['y0']))
    NB['plaques'] += 1

couleur.save(os.path.join(BL, 'murs-couleur.jpg'), quality=86)
papier.quantize(32).save(os.path.join(BL, 'murs-papier.png'), optimize=True)
json.dump(dict(pxm=PXM, taille=TAILLE, bas=BAS, murs={k: {c: v[c] for c in ('x0', 'y0', 'w', 'h', 'long', 'haut', 'type')} for k, v in ATLAS.items()}),
          open(os.path.join(BL, 'murs-atlas.json'), 'w', encoding='utf-8'), indent=1)
print('murs dessinés :', NB['plaques'], 'murs,', NB['pierres'], 'pierres ; atlas', TAILLE, 'px,', PXM, 'px/m')
