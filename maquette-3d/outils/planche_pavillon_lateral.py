# -*- coding: utf-8 -*-
"""Planche 2D des faces latérales du pavillon est (face est côté jardin, retour ouest côté cour nord).

Pourquoi : Hugues a demandé de refaire la taille et la place des fenêtres de ces deux faces (20 nov. 2026 ;
côté est, la baie en bas à droite est une petite porte). Méthode habituelle : photos -> plan 2D validé -> 3D.

Mesures (20 nov. 2026, relevées sur photos, à ~0,1-0,2 m près en largeur, ~0,3 m en hauteur) :
- face est : 2026-hugues-pavillon-est-jardin-hiver (de face, ~36-39 px/m), -biais (bas des baies) ;
- retour ouest : 2026-hugues-lucarne-nord-detail (de face, ~19,7 px/m ; corniche et sol de la cour comme repères).
Géométrie : maquette-3d/blender/chateau.py (PV, B, LINTEAU, égout du pavillon 132,85 m) ;
sol : terrain LiDAR de la maquette (120,3 m à l'est, 122,1 m dans la cour nord).

Sortie : maquette-3d/elevations/pavillon-lateral-v3.png
Usage : py maquette-3d/outils/planche_pavillon_lateral.py
"""
import math, os
from PIL import Image, ImageDraw, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(os.path.dirname(ICI), 'elevations', 'pavillon-lateral-v3.png')

PV = [(8.62, -8.27), (18.26, -9.77), (19.57, -1.28), (9.93, 0.22)]   # P0 NO, P1 NE, P2 SE, P3 SO
B = (9.03, -5.59)                                                    # angle corps nord / pavillon
LINTEAU = dict(ss=122.25, rdc=126.25, r1=129.85, r2=132.15)
EGOUT = 132.85
SOL_EST, SOL_OUEST = 120.3, 122.1
L_EST = math.dist(PV[1], PV[2])            # 8,59 m
L_RET = math.dist(PV[0], B)                # 2,71 m (retour ouest visible au nord du corps)

# Baies actuelles de la maquette (chateau.py) : (position depuis le bord gauche en m, alt. centre, largeur, hauteur)
def actuelles_est():
    r = []
    for t in (0.27, 0.78):                 # t depuis P2 (sud) = bord gauche vu de l'est
        for et, h, l in (('ss', 0.9, 0.95), ('rdc', 2.5, 1.35), ('r1', 2.2, 1.35), ('r2', 1.0, 1.35)):
            r.append((t * L_EST, LINTEAU[et] - h / 2, l, h))
    return r
def actuelles_ouest():
    # t = 0,75 depuis P3 : 2,15 m depuis l'angle nord-ouest P0 ; vu de l'ouest, le nord est à gauche
    x = 8.6 * 0.25
    return [(x, LINTEAU['r1'] - 1.05, 1.25, 2.1), (x, LINTEAU['r2'] - 0.5, 1.25, 1.0)]

# Baies proposées : (x, linteau, largeur, hauteur, genre, note)
EST = [
    (0.23 * L_EST, LINTEAU['r2'], 0.65, 1.6, 'f', 'R+2'),
    (0.23 * L_EST, LINTEAU['r1'], 0.72, 2.2, 'ft', 'R+1'),
    (0.23 * L_EST, LINTEAU['rdc'], 0.72, 2.5, 'ft', 'RDC'),
    (0.23 * L_EST, LINTEAU['ss'], 0.72, 0.9, 'f', 'sous-sol'),
    (0.80 * L_EST, LINTEAU['r2'], 0.65, 1.6, 'f', 'R+2'),
    (0.80 * L_EST, LINTEAU['r1'], 0.72, 2.2, 'ft', 'R+1'),
    (0.80 * L_EST, LINTEAU['rdc'], 0.72, 2.5, 'ft', 'RDC'),
    (0.80 * L_EST, LINTEAU['ss'], 0.9, LINTEAU['ss'] - SOL_EST, 'p', 'petite porte'),
]
OUEST = [   # x depuis l'angle nord-ouest (gauche vu de l'ouest) ; linteaux mesurés (plus bas que les niveaux communs)
    (1.9, 132.1, 0.55, 1.8, 'ft', 'R+2'),
    (1.9, 129.0, 0.55, 2.1, 'ft', 'R+1'),
    (1.9, 125.35, 0.55, 2.65, 'fg', 'RDC'),
]

PX = 60                     # pixels par mètre
ALT_HAUT, ALT_BAS = 134.2, 119.6
H_IMG = int((ALT_HAUT - ALT_BAS) * PX) + 420
X_EST0, X_RET0 = 150, 150 + int(L_EST * PX) + 330
W_IMG = X_RET0 + int((L_RET + 2.6) * PX) + 640
def Y(alt):
    return 150 + (ALT_HAUT - alt) * PX

def police(t, gras=False):
    try:
        return ImageFont.truetype('arialbd.ttf' if gras else 'arial.ttf', t)
    except Exception:
        return ImageFont.load_default()
F, FP, FG, FT = police(17), police(14), police(20, True), police(28, True)

im = Image.new('RGB', (W_IMG, H_IMG), (253, 252, 248))
d = ImageDraw.Draw(im, 'RGBA')

def grille(x0, larg):
    for k in range(int(larg * 2) + 1):
        x = x0 + k * PX / 2
        d.line([(x, Y(ALT_HAUT)), (x, Y(ALT_BAS))], fill=(0, 0, 0, 22 if k % 2 else 40))
    a = math.ceil(ALT_BAS * 2) / 2
    while a <= ALT_HAUT:
        d.line([(x0, Y(a)), (x0 + larg * PX, Y(a))], fill=(0, 0, 0, 22 if a % 1 else 40))
        a += 0.5

def niveaux(x0, larg):
    for et, a in LINTEAU.items():
        d.line([(x0 - 60, Y(a)), (x0 + larg * PX + 20, Y(a))], fill=(40, 90, 180, 150), width=1)
        d.text((x0 - 140, Y(a) - 9), f'{et} {a:.2f}', fill=(40, 90, 180), font=FP)

def mur(x0, larg, sol, nom_g, nom_d):
    d.rectangle([x0, Y(EGOUT), x0 + larg * PX, Y(sol)], fill=(242, 236, 222), outline=(70, 70, 70), width=2)
    d.rectangle([x0 - 8, Y(EGOUT) - 12, x0 + larg * PX + 8, Y(EGOUT)], fill=(215, 208, 192), outline=(70, 70, 70))   # corniche
    d.line([(x0 - 40, Y(sol)), (x0 + larg * PX + 40, Y(sol))], fill=(110, 80, 50), width=4)
    d.text((x0 + larg * PX + 44, Y(sol) - 10), f'sol {sol:.1f}', fill=(110, 80, 50), font=FP)
    d.text((x0 - 6, Y(sol) + 10), nom_g, fill=(60, 60, 60), font=FP)
    d.text((x0 + larg * PX - 50, Y(sol) + 10), nom_d, fill=(60, 60, 60), font=FP)

def chaine(x, sol, cote):
    a = sol
    k = 0
    while a < EGOUT - 0.3:
        w = 0.45 if k % 2 else 0.3
        xa, xb = (x, x + w * PX) if cote > 0 else (x - w * PX, x)
        d.rectangle([xa, Y(a + 0.32), xb, Y(a)], outline=(150, 140, 120), width=1)
        a += 0.32; k += 1

def baie_actuelle(x0, x, ac, l, h):
    d.rectangle([x0 + (x - l / 2) * PX, Y(ac + h / 2), x0 + (x + l / 2) * PX, Y(ac - h / 2)], outline=(220, 60, 60, 200), width=2)

def baie(x0, x, lin, l, h, genre, note, gauche=False):
    xa, xb, ya, yb = x0 + (x - l / 2) * PX, x0 + (x + l / 2) * PX, Y(lin), Y(lin - h)
    e = 0.16 * PX
    d.rectangle([xa - e, ya - e, xb + e, yb + (e if genre != 'p' else 0)], fill=(225, 218, 200), outline=(90, 90, 90))   # encadrement de pierre
    if genre != 'p':
        # Appui de pierre saillant sous la baie
        d.rectangle([xa - e - 0.06 * PX, yb + e, xb + e + 0.06 * PX, yb + e + 0.1 * PX], fill=(208, 199, 178), outline=(70, 70, 70))
    if genre == 'p':
        d.rectangle([xa, ya, xb, yb], fill=(120, 85, 55), outline=(40, 40, 40), width=2)
        for k in range(1, 4):
            xx = xa + (xb - xa) * k / 4
            d.line([(xx, ya + 4), (xx, yb - 4)], fill=(80, 55, 35), width=1)
    else:
        d.rectangle([xa, ya, xb, yb], fill=(170, 195, 215), outline=(40, 40, 40), width=2)
        d.line([((xa + xb) / 2, ya), ((xa + xb) / 2, yb)], fill=(240, 240, 240), width=3)        # battants
        if note in ('R+1', 'RDC'):
            # Traverse de pierre qui coupe la baie en deux (imposte en haut, ~1/3 de la hauteur) et ressort sur les
            # côtés de l'encadrement en deux blocs (« linteaux latéraux », photo de la face est, 20 nov. 2026)
            yt = ya + h * 0.32 * PX
            ep = 0.14 * PX
            d.rectangle([xa - e, yt - ep / 2, xb + e, yt + ep / 2], fill=(225, 218, 200), outline=(70, 70, 70), width=2)
            for xc0, xc1 in ((xa - e - 0.12 * PX, xa - e), (xb + e, xb + e + 0.12 * PX)):
                d.rectangle([xc0, yt - ep / 2 - 0.3 * PX, xc1, yt + ep / 2], fill=(208, 199, 178), outline=(70, 70, 70), width=2)
        elif genre in ('ft', 'fg'):
            yt = ya + min(0.45, h * 0.22) * PX
            d.line([(xa, yt), (xb, yt)], fill=(240, 240, 240), width=4)                            # traverse de bois
        if genre == 'fg':
            for k in range(1, 5):
                xx = xa + (xb - xa) * k / 5
                d.line([(xx, yb - 1.1 * PX), (xx, yb)], fill=(40, 40, 40), width=3)               # grille basse
            d.line([(xa, yb - 1.1 * PX), (xb, yb - 1.1 * PX)], fill=(40, 40, 40), width=3)
    tx = xa - e - 112 if gauche else xb + e + 8
    d.text((tx, ya), f'{note}', fill=(20, 20, 20), font=FP)
    d.text((tx, ya + 17), f'{l:.2f} x {h:.2f} m', fill=(20, 20, 20), font=FP)
    d.text((tx, ya + 34), f'haut de baie {lin:.2f}', fill=(90, 90, 90), font=FP)

# --- Face est --------------------------------------------------------------------------------
grille(X_EST0, L_EST)
niveaux(X_EST0, L_EST)
mur(X_EST0, L_EST, SOL_EST, 'sud (tour octogonale)', 'nord')
chaine(X_EST0, SOL_EST, 1); chaine(X_EST0 + L_EST * PX, SOL_EST, -1)
for x, ac, l, h in actuelles_est():
    baie_actuelle(X_EST0, x, ac, l, h)
for b in EST:
    baie(X_EST0, *b)
d.text((X_EST0, 90), f'Face EST (côté jardin) — {L_EST:.2f} m', fill=(20, 20, 20), font=FG)

# --- Retour ouest (au nord du corps de logis) -------------------------------------------------
grille(X_RET0, L_RET + 1.2)
niveaux(X_RET0, L_RET)
mur(X_RET0, L_RET, SOL_OUEST, 'nord', 'corps de logis')
chaine(X_RET0, SOL_OUEST, 1)
# Corps de logis qui vient buter à droite (son toit plus bas)
d.rectangle([X_RET0 + L_RET * PX, Y(131.3), X_RET0 + (L_RET + 1.2) * PX, Y(SOL_OUEST)], fill=(225, 220, 208), outline=(90, 90, 90))
d.polygon([(X_RET0 + L_RET * PX, Y(130.74)), (X_RET0 + (L_RET + 1.2) * PX, Y(130.74)), (X_RET0 + (L_RET + 1.2) * PX, Y(131.3)),
           (X_RET0 + L_RET * PX, Y(131.3))], fill=(120, 125, 135))   # bord du toit du corps (vu en bout)
d.text((X_RET0 + L_RET * PX + 8, Y(128)), 'corps', fill=(90, 90, 90), font=FP)
for x, ac, l, h in actuelles_ouest():
    baie_actuelle(X_RET0, x, ac, l, h)
for b in OUEST:
    baie(X_RET0, *b, gauche=True)
d.text((X_RET0, 90), f'Retour OUEST (cour nord) — {L_RET:.2f} m visibles', fill=(20, 20, 20), font=FG)

# --- Titre et légende ------------------------------------------------------------------------
d.text((40, 20), 'Pavillon est — faces latérales : taille et place des baies — planche 2D v3 (à valider)', fill=(20, 20, 20), font=FT)
d.text((40, 58), "Quadrillage 0,5 m. Trait plein : proposition d'après les photos. Rouge pointillé : baies actuelles de la maquette. "
       'Bleu : niveaux communs du haut des baies.', fill=(80, 80, 80), font=F)
lx, ly = X_RET0 + int((L_RET + 1.2) * PX) + 60, 520
notes = [
    ('Face est', True),
    ('- 2 colonnes de baies simples (~0,65-0,72 m),', False),
    ('  et non doubles (1,35 m) comme aujourd\'hui.', False),
    ('- Colonnes à 23 % et 80 % de la largeur', False),
    ('  depuis le sud (27 % et 78 % aujourd\'hui).', False),
    ('- R+2 plus étroites et plus hautes (1,6 m).', False),
    ('- En bas à droite (nord) : petite porte', False),
    ('  0,9 x 1,95 m, du sol au haut des baies du sous-sol.', False),
    ('', False),
    ('Retour ouest', True),
    ('- 3 baies simples étroites (~0,55 m),', False),
    ('  à 1,9 m de l\'angle nord-ouest.', False),
    ('- RDC avec une grille dans le bas.', False),
    ('- Aujourd\'hui : 2 baies doubles (R+1, R+2).', False),
    ('', False),
    ('À confirmer par Hugues', True),
    ('a. Retour ouest : haut des baies R+1 et RDC', False),
    ('   ~0,85 m plus bas que les niveaux communs', False),
    ('   (escalier ?). On garde la mesure ?', False),
    ('b. Petite porte : bois plein, largeur 0,9 m ?', False),
    ('c. Bas des baies RDC de la face est caché', False),
    ('   par la haie : hauteur 2,5 m gardée.', False),
    ('d. Fenêtre du sous-sol à gauche : gardée.', False),
    ('', False),
    ("Pierre (v3, d'après Hugues)", True),
    ('- R+1 et RDC : traverse de pierre qui coupe la', False),
    ('  baie en deux (imposte), avec un bloc saillant', False),
    ("  de chaque côté de l'encadrement.", False),
    ('- Appui de pierre sous chaque fenêtre.', False),
]
for t, gras in notes:
    d.text((lx, ly), t, fill=(20, 20, 20), font=FG if gras else F)
    ly += 30 if gras else 24
# Photos de référence, sous les notes
from PIL import Image as _I
_A = os.path.join(os.path.dirname(os.path.dirname(ICI)), 'sources', 'photos', 'chateau')
px_ = lx
for nom_, boite_, leg_ in (('2026-hugues-pavillon-est-jardin-hiver.webp', (280, 355, 610, 660), 'face est (hiver 2026)'),
                           ('2026-hugues-lucarne-nord-detail.png', (140, 245, 215, 470), 'retour ouest')):
    ph_ = _I.open(os.path.join(_A, nom_)).convert('RGB').crop(boite_)
    ph_ = ph_.resize((int(ph_.width * 330 / ph_.height), 330))
    im.paste(ph_, (int(px_), 150))
    d.text((px_, 486), leg_, fill=(60, 60, 60), font=FP)
    px_ += ph_.width + 20

# échelle
d.rectangle([40, H_IMG - 50, 40 + 2 * PX, H_IMG - 42], fill=(30, 30, 30))
d.text((40 + 2 * PX + 10, H_IMG - 56), '2 m', fill=(30, 30, 30), font=F)
im.save(SORTIE)
print('ok', SORTIE, im.size)
