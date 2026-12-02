"""Vectorise une planche 2D (dessin d'élévation de face) en zones fermées, en mètres — prototype du 18 nov. 2026.

Pourquoi : pour construire la 3D directement sur le dessin validé, point par point, au lieu de l'approcher à la main avec
des boîtes. Chaque zone fermée par des traits du dessin devient un polygone en mètres ; il restera à donner une profondeur
à chaque zone (étape suivante, d'après la vue de profil), puis à trianguler.

Étapes :
  1. traits = pixels sombres (encre) ; on retire les lignes de cote rouges et les lignes de rappel des légendes ;
  2. symétrie gauche-droite imposée (la moitié gauche est recopiée en miroir) ;
  3. zones = régions blanches entre les traits ; chaque pixel de trait est rendu à la zone la plus proche, pour que les
     zones se touchent (pas de vide entre elles) ;
  4. contours des zones (avec leurs trous) en polylignes fines, convertis en mètres grâce à une cote connue du dessin.

Usage :  py maquette-3d/outils/vectoriser_planche.py porte_nord
Sortie : prive/rendu/test-fenetre/vecto/<cle>-face.json (zones en mètres) et <cle>-face-zones.png (contrôle).
"""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, '..', '..'))
DESSINS = os.path.join(RACINE, 'prive', 'rendu', 'test-fenetre', 'plans-2d', 'dessins-ia')
SORTIE = os.path.join(RACINE, 'prive', 'rendu', 'test-fenetre', 'vecto')

# Réglages par planche. Les pixels sont ceux de l'image d'origine.
PLANCHES = {
    'porte_nord': dict(
        image='porte_nord-face.jpg',
        zone=(204, 160, 692, 1062),          # cadre du dessin (x0, y0, x1, y1) : sans titre, légendes ni cotes
        marges=(212, 684),                    # une ligne qui touche x < 212 ou x > 684 part d'une légende
        # cote « 1,46 m » (largeur de la baie, mesurée aussi sur la photo calée) : ses deux traits d'extrémité, lus sur
        # l'image agrandie (la ligne rouge est trop pâle pour être suivie seule) ; elle est tracée au niveau du seuil
        cote=dict(valeur=1.46, px=(323, 572), y=1073),
        seuil_encre=150,
    ),
    'lucarne': dict(
        image='lucarne-face.jpg',
        zone=(215, 28, 680, 1045),            # du sommet du fleuron au-dessous de la console / accolade
        marges=(220, 675),                    # lignes de rappel des légendes à droite (x > 675)
        # largeur hors-tout des pilastres ≈ 1,86 m (x=237..658, 421 px, axe=447,5) ; y=476 = haut de la baie
        cote=dict(valeur=1.86, px=(237, 658), y=476),
        seuil_encre=150,
    ),
    'lucarne_octogonale': dict(
        image='lucarne_octogonale.jpg',
        zone=(220, 125, 430, 540),            # gâble + baie de l'élévation de face (moitié gauche de la planche)
        marges=(225, 425),
        # largeur hors-tout des jambages ≈ 1,18 m (x=232..418, 186 px, axe=325) ; y=334 = haut de la baie
        cote=dict(valeur=1.18, px=(232, 418), y=334),
        seuil_encre=150,
    ),
}
F = 3                                         # suréchantillonnage : contours plus fins que le pixel d'origine
CONTRASTE = 55                                # écart au voisinage (niveaux de gris) pour être un trait
FERMETURE = 7                                 # bouche les coupures des traits jusqu'à ~2 px d'origine
AIRE_MIN_PX = 6                               # zones plus petites (en pixels d'origine) : rendues aux voisines


def masque_rouge(a):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    return (r - g > 15) & (r - b > 20) & (r < 230)


def cote_rouge(a, rangee):
    """Extrémités en x de la ligne de cote rouge : la rangée de pixels la plus rouge de la bande `rangee`
    (le texte « 1,46 m » au-dessus de la ligne ne compte pas)."""
    rouge = masque_rouge(a[rangee[0]:rangee[1]])
    y = int(np.argmax(rouge.sum(1)))
    xs = np.nonzero(rouge[y])[0]
    if len(xs) < 20:
        raise SystemExit('cote rouge introuvable')
    # plus longue suite continue (trous de 3 px tolérés) : la ligne de cote, sans les autres cotes de la même rangée
    coupures = np.nonzero(np.diff(xs) > 4)[0]
    debuts, fins = np.r_[0, coupures + 1], np.r_[coupures, len(xs) - 1]
    k = int(np.argmax(xs[fins] - xs[debuts]))
    return int(xs[debuts[k]]), int(xs[fins[k]])


def retirer_rappels(encre, marges, zone):
    """Efface les lignes de rappel des légendes : segments droits qui partent d'une marge, suivis jusqu'à leur point."""
    lignes = cv2.HoughLinesP(encre.astype(np.uint8) * 255, 1, np.pi / 360, threshold=40, minLineLength=40, maxLineGap=4)
    efface = np.zeros_like(encre, dtype=np.uint8)
    n = 0
    for x1, y1, x2, y2 in ([] if lignes is None else lignes.reshape(-1, 4).tolist()):
        if not (min(x1, x2) < marges[0] or max(x1, x2) > marges[1]):
            continue
        if abs(y2 - y1) > 0.97 * math.hypot(x2 - x1, y2 - y1) and min(x1, x2) > zone[0] - 4:
            continue                          # trait vertical du cadre, pas une ligne de rappel
        # on part du bout situé dans la marge et on suit la droite tant qu'il y a de l'encre (trous de 3 px tolérés)
        if (x1 < marges[0] or x1 > marges[1]):
            xa, ya, xb, yb = x1, y1, x2, y2
        else:
            xa, ya, xb, yb = x2, y2, x1, y1
        L = math.hypot(xb - xa, yb - ya)
        dx, dy = (xb - xa) / L, (yb - ya) / L
        t, trou, dernier = 0.0, 0, 0.0
        while trou <= 3:
            px, py = int(round(xa + dx * t)), int(round(ya + dy * t))
            if not (0 <= px < encre.shape[1] and 0 <= py < encre.shape[0]):
                break
            if encre[max(py - 1, 0):py + 2, max(px - 1, 0):px + 2].any():
                trou, dernier = 0, t
            else:
                trou += 1
            t += 1.0
        xe, ye = int(round(xa + dx * dernier)), int(round(ya + dy * dernier))
        cv2.line(efface, (int(xa), int(ya)), (xe, ye), 1, 1)
        cv2.circle(efface, (xe, ye), 5, 1, -1)          # le point au bout de la ligne de rappel
        n += 1
    return encre & ~efface.astype(bool), n


def vectoriser(cle):
    P = PLANCHES[cle]
    a = np.asarray(Image.open(os.path.join(DESSINS, P['image'])).convert('RGB'))
    gris = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    xc0, xc1 = P['cote']['px'] if 'px' in P['cote'] else cote_rouge(a, P['cote']['rangee'])
    echelle = P['cote']['valeur'] / (xc1 - xc0)        # mètres par pixel d'origine
    axe = (xc0 + xc1) / 2                               # axe de symétrie = milieu de la baie
    y_sol = P['cote']['y']                              # la cote est tracée au niveau du seuil

    # encre = pixels sombres, ou nettement plus sombres que leur voisinage (traits fins et pâles) ; le quadrillage est
    # ~30-40 niveaux sous le fond, les traits du dessin plus de 55 : le contraste local les sépare
    local = lambda g_, bloc: cv2.adaptiveThreshold(g_, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, bloc, CONTRASTE) > 0
    encre = ((gris < P['seuil_encre']) | local(gris, 21)) & ~masque_rouge(a)
    encre, n_rappels = retirer_rappels(encre, P['marges'], P['zone'])
    x0, y0, x1, y1 = P['zone']
    hors = np.ones_like(encre)
    hors[y0:y1, x0:x1] = False
    encre[hors] = False

    # Symétrie : la moitié gauche, recopiée en miroir à droite (au pixel près, après suréchantillonnage)
    H, W = encre.shape
    grand = cv2.resize(encre.astype(np.uint8), (W * F, H * F), interpolation=cv2.INTER_NEAREST).astype(bool)
    gris_g = cv2.resize(gris, (W * F, H * F), interpolation=cv2.INTER_CUBIC)
    grand = grand & ((gris_g < P['seuil_encre'] + 10) | local(gris_g, 21 * F))   # bords des traits, lissés
    ax = int(round(axe * F))
    gauche = grand[:, :ax]
    larg = min(ax, W * F - ax)
    grand[:, ax:ax + larg] = gauche[:, ::-1][:, :larg]
    # Petits trous dans les traits : fermeture morphologique
    grand = cv2.morphologyEx(grand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((FERMETURE, FERMETURE), np.uint8)).astype(bool)

    cadre = np.zeros_like(grand)
    cadre[y0 * F:y1 * F, x0 * F:x1 * F] = True
    libre = cadre & ~grand
    etiq, n = ndimage.label(libre)
    aires = ndimage.sum(np.ones_like(etiq), etiq, index=np.arange(n + 1))
    petites = aires < AIRE_MIN_PX * F * F
    petites[0] = True
    etiq[petites[etiq]] = 0
    # Chaque pixel de trait (et chaque petite zone) va à la zone la plus proche : les zones se touchent
    _, (iy, ix) = ndimage.distance_transform_edt(etiq == 0, return_indices=True)
    etiq = etiq[iy, ix]
    etiq[~cadre] = 0
    ids = [int(i) for i in np.unique(etiq) if i]

    vers_m = lambda px, py: (round((px / F - axe) * echelle, 5), round((y_sol - py / F) * echelle, 5))
    zones = []
    for i in ids:
        m = (etiq == i).astype(np.uint8)
        ys, xs = np.nonzero(m)
        bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        sous = m[by0:by1, bx0:bx1]
        conts, hier = cv2.findContours(np.pad(sous, 1), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        anneaux = []
        for k, c in enumerate(conts):
            c = cv2.approxPolyDP(c, 0.6, True)[:, 0, :].astype(float) - 1
            if len(c) < 3:
                continue
            exterieur = bool(hier.reshape(-1, 4)[k][3] < 0)
            anneaux.append(dict(exterieur=exterieur, pts=[vers_m(px + bx0 + 0.5, py + by0 + 0.5) for px, py in c]))
        if not any(r_['exterieur'] for r_ in anneaux):
            continue
        # couleur moyenne de la zone sur le dessin d'origine (indice : vitre bleue, menuiserie blanche, pierre, ombre)
        petit = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST).astype(bool)
        coul = a[petit].mean(0).round().astype(int).tolist() if petit.any() else [0, 0, 0]
        zones.append(dict(id=len(zones) + 1, couleur=coul, aire_m2=round(float(m.sum()) / F / F * echelle ** 2, 5),
                          anneaux=anneaux))

    os.makedirs(SORTIE, exist_ok=True)
    res = dict(planche=P['image'], echelle_m_par_px=echelle, axe_px=axe, y_sol_px=y_sol, suréchantillonnage=F,
               cote_px=[xc0, xc1], lignes_de_rappel_retirees=n_rappels, zones=zones)
    with open(os.path.join(SORTIE, f'{cle}-face.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    # image de contrôle : une couleur par zone
    rng = np.random.default_rng(1)
    pal = rng.integers(60, 255, size=(etiq.max() + 1, 3)).astype(np.uint8)
    pal[0] = 255
    Image.fromarray(pal[etiq]).save(os.path.join(SORTIE, f'{cle}-face-zones.png'))
    n_pts = sum(len(r_['pts']) for z in zones for r_ in z['anneaux'])
    print(f'{cle} : {len(zones)} zones, {n_pts} sommets, échelle {echelle * 1000:.2f} mm/px '
          f'(cote {xc1 - xc0} px = {P["cote"]["valeur"]} m), {n_rappels} lignes de rappel retirées')


if __name__ == '__main__':
    for cle in (sys.argv[1:] or PLANCHES):
        vectoriser(cle)
