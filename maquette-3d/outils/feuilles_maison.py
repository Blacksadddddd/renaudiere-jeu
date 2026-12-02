"""Dessine les images de feuilles des espèces absentes de ez-tree : marronnier et châtaignier.

Pourquoi : ez-tree fournit des feuilles de chêne, de frêne, de tremble et de pin. Pour le marronnier et le
châtaignier, on dessine un petit rameau vu de face, sur fond transparent, comme les images de ez-tree : la base
du rameau en bas au milieu, les feuilles vers le haut.
- Marronnier : feuille palmée à 7 folioles, étroites à la base et larges vers le bout.
- Châtaignier : feuilles longues, en fer de lance, à bord en dents de scie, alternées sur le rameau.
Dessin de principe, pas un relevé botanique.

Usage (depuis la racine du projet) :  py maquette-3d/outils/feuilles_maison.py
Écrit maquette-3d/arbres-feuilles/marronnier.png et chataignier.png. Bibliothèque : Pillow
"""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(ICI, 'arbres-feuilles')
os.makedirs(DOSSIER, exist_ok=True)
T = 1024                                    # dessiné en grand, réduit à 512 pour adoucir les bords
random.seed(3)


def foliole(d, x, y, angle, longueur, largeur, vert, forme, dents=0):
    """Une foliole partant de (x, y) dans la direction angle (0 = vers le haut). forme(t) = demi-largeur relative."""
    ca, sa = math.sin(angle), -math.cos(angle)
    gauche, droite = [], []
    n = 40
    for i in range(n + 1):
        t = i / n
        w = forme(t) * largeur * (1 + (0.09 * ((i * dents) % 2) if dents else 0))
        cx, cy = x + ca * longueur * t, y + sa * longueur * t
        gauche.append((cx - sa * w, cy + ca * w)); droite.append((cx + sa * w, cy - ca * w))
    d.polygon(gauche + droite[::-1], fill=vert)
    clair = tuple(min(255, int(c * 1.25) + 12) for c in vert[:3]) + (255,)
    d.line([(x, y), (x + ca * longueur * 0.97, y + sa * longueur * 0.97)], fill=clair, width=5)
    for i in range(3, n - 2, 4):                # nervures secondaires
        t = i / n
        cx, cy = x + ca * longueur * t, y + sa * longueur * t
        w = forme(t) * largeur * 0.85
        for s in (-1, 1):
            d.line([(cx, cy), (cx - s * sa * w + ca * longueur * 0.05, cy + s * ca * w + sa * longueur * 0.05)], fill=clair, width=2)


def enregistrer(im, nom):
    im = im.filter(ImageFilter.GaussianBlur(1.2)).resize((512, 512), Image.LANCZOS)
    im.save(os.path.join(DOSSIER, nom + '.png'), optimize=True)
    print(nom + '.png', os.path.getsize(os.path.join(DOSSIER, nom + '.png')) // 1024, 'ko')


# --- Marronnier : 7 folioles en éventail --------------------------------------------------------------------
im = Image.new('RGBA', (T, T), (60, 110, 40, 0))
d = ImageDraw.Draw(im)
d.line([(T / 2, T - 10), (T / 2, T * 0.62)], fill=(96, 110, 52, 255), width=14)          # pétiole
obovale = lambda t: (math.sin(math.pi * t ** 1.9) ** 0.8) * (0.25 + 0.75 * t) if 0 < t < 1 else 0
for k, a in enumerate((-100, -66, -33, 0, 33, 66, 100)):
    lg = T * (0.56 - 0.2 * (abs(a) / 100) ** 1.4)
    v = random.randint(-10, 10)
    foliole(d, T / 2, T * 0.62, math.radians(a), lg, lg * 0.21, (58 + v, 112 + v, 44 + v // 2, 255), obovale, dents=1)
# Un rameau porte plusieurs feuilles : on en réunit quatre, plus petites, pour qu'une feuille fasse environ 40 cm sur l'arbre
rameau = Image.new('RGBA', (T, T), (60, 110, 40, 0))
ImageDraw.Draw(rameau).line([(T / 2, T - 10), (T / 2, T * 0.45)], fill=(104, 92, 56, 255), width=12)
petite = im.resize((int(T * 0.56), int(T * 0.56)), Image.LANCZOS)
for (cx, cy, rot) in ((0.26, 0.62, 48), (0.74, 0.6, -46), (0.5, 0.3, 4), (0.5, 0.72, -8)):
    f_ = petite.rotate(rot, resample=Image.BICUBIC, expand=True)
    rameau.alpha_composite(f_, (int(cx * T - f_.width / 2), int(cy * T - f_.height / 2)))
im = rameau
enregistrer(im, 'marronnier')

# --- Châtaignier : feuilles en fer de lance, dentées, alternées --------------------------------------------------
im = Image.new('RGBA', (T, T), (70, 120, 40, 0))
d = ImageDraw.Draw(im)
d.line([(T / 2, T - 10), (T / 2, T * 0.2)], fill=(104, 92, 56, 255), width=12)           # rameau
lance = lambda t: math.sin(math.pi * t ** 0.85) ** 1.1 if 0 < t < 1 else 0
for k, (h, a) in enumerate(((0.88, -62), (0.74, 58), (0.6, -55), (0.46, 52), (0.33, -40), (0.2, 0))):
    v = random.randint(-10, 10)
    foliole(d, T / 2, T * h, math.radians(a), T * (0.5 if a else 0.2) * (1.0 if k < 4 else 0.8), T * 0.075, (66 + v, 124 + v, 40 + v // 2, 255), lance, dents=1)
enregistrer(im, 'chataignier')
