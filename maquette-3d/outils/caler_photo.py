"""Cale une caméra sur une photo, pour comparer la maquette à la photo AVEC la même perspective.

Pourquoi : une élévation est une vue sans perspective. Sur une photo, ce qui est plus loin paraît plus petit et se
rapproche du centre de l'image : une tour située 8 m derrière une façade n'y tombe pas au même endroit que sur
l'élévation. Pour juger les proportions, on rend donc la maquette depuis le point de vue exact de la photo.

Méthode : des points connus en 3D (sommets et cheminées mesurés au LiDAR, coins de murs du nuage du drone) sont
repérés à la main sur la photo (outils/photos-points.json). On cherche la position de l'appareil, son orientation et
sa focale qui envoient ces points au bon endroit (moindres carrés). Les points marqués « controle » ne servent pas
au calcul : on regarde seulement où la caméra calée les place, ce qui permet de tester une forme mise en doute.

Usage (depuis la racine du projet) :
    py maquette-3d/outils/caler_photo.py                  écrit maquette-3d/elevations/photos-calage.json
    blender --background --python maquette-3d/blender/chateau.py -- maquette-3d/elevations --photos maquette-3d/elevations/photos-calage.json
    py maquette-3d/outils/caler_photo.py --superposer      écrit photo-<nom>-superpose.jpg à côté des rendus
Bibliothèques : numpy, scipy, Pillow
"""
import json, math, os, sys
import numpy as np
from scipy.optimize import least_squares
from PIL import Image, ImageDraw

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RACINE = os.path.dirname(ICI)
ELEV = os.path.join(ICI, 'elevations')
POINTS = json.load(open(os.path.join(ICI, 'outils', 'photos-points.json'), encoding='utf-8'))
POINTS.pop('_lisez_moi', None)


_SOL = None


def sol(e, n):
    """Altitude du sol LiDAR (classe 2) près du point (est, nord) : médiane des points à moins de 3 m (sinon les plus proches)."""
    global _SOL
    if _SOL is None:
        from scipy.spatial import cKDTree
        L = np.load(os.path.join(RACINE, 'prive', 'drone', 'test1', 'calage', 'lidar150.npy'))
        g = L[L[:, 3].astype(int) == 2]
        _SOL = (cKDTree(np.column_stack([g[:, 0], -g[:, 2]])), g[:, 1])
    arbre, z = _SOL
    _, i = arbre.query([e, n], k=30)
    return float(np.median(z[i]))


def monde(x, z, alt):
    """Repère de chateau.py (x est, z sud) -> repère monde (est, nord, altitude), comme V3() avec DECALAGE = D0."""
    return np.array([x + 1.1, 1.0 - z, alt])


def axes(lacet, tangage, roulis):
    """Axes de la caméra (droite, haut, avant) dans le repère monde. Lacet compté depuis le nord vers l'est."""
    av = np.array([math.cos(tangage) * math.sin(lacet), math.cos(tangage) * math.cos(lacet), math.sin(tangage)])
    dr = np.cross(av, [0, 0, 1.0]); dr /= np.linalg.norm(dr)
    ht = np.cross(dr, av)
    dr, ht = math.cos(roulis) * dr + math.sin(roulis) * ht, -math.sin(roulis) * dr + math.cos(roulis) * ht
    return dr, ht, av


def projeter(p, X, W, H):
    C, (dr, ht, av), f = p[:3], axes(*p[3:6]), p[6]
    d = X - C
    return np.column_stack([W / 2 + f * (d @ dr) / (d @ av), H / 2 - f * (d @ ht) / (d @ av)])


def caler(nom, cfg):
    W, H = Image.open(os.path.join(RACINE, cfg['fichier'])).size
    pts = cfg['points']
    # 'maquette' : repère de chateau.py ; 'monde' : repère LiDAR (est, nord, altitude), celui des autres bâtiments
    X = np.array([np.array(q['monde'], float) if 'monde' in q else monde(*q['maquette']) for q in pts])
    U = np.array([[np.nan if v is None else v for v in q['px']] for q in pts], float)
    util = np.array([not q.get('controle') for q in pts])
    d0 = cfg['depart']
    C0, cib = np.array(d0['C'], float), np.array(d0['cible'], float)
    v = cib - C0
    p0 = np.r_[C0, math.atan2(v[0], v[1]), math.atan2(v[2], math.hypot(v[0], v[1])), 0.0, d0['f']]
    # Lieu de prise de vue connu à peu près (« lieu » : est, nord, rayon en m), par exemple la berge d'un étang :
    # contrainte souple, sinon une photo lointaine peut avoir deux solutions (près avec courte focale, loin avec longue).
    lieu = d0.get('lieu')

    def res(p):
        r = (projeter(p, X[util], W, H) - U[util]).ravel()
        # Photo prise à la main : l'appareil est ~1,6 m au-dessus du sol (LiDAR). Sans cette contrainte, distance et
        # focale se compensent et le calcul part à l'infini. 1 m d'écart pèse comme 20 px.
        r = np.nan_to_num(r)
        if d0.get('sol', True):           # sauf photo prise d'un toit ou d'une fenêtre (« sol »: false)
            r = np.r_[r, 20.0 * (p[2] - (sol(p[0], p[1]) + 1.6))]
        if lieu:
            r = np.r_[r, 5.0 * max(0.0, math.hypot(p[0] - lieu[0], p[1] - lieu[1]) - lieu[2])]
        # Focale connue à peu près (« focale » : valeur en px, tolérance en %), pour une photo entière de téléphone :
        # de face, reculer en zoomant donne presque la même image, la focale lève l'ambiguïté.
        # Altitude de l'appareil connue (« altitude » : valeur en m, tolérance en m), par exemple à une fenêtre
        if d0.get('altitude'):
            z_, tz_ = d0['altitude']
            r = np.r_[r, 20.0 * max(0.0, abs(p[2] - z_) - tz_)]
        if d0.get('focale'):
            f_, tol_ = d0['focale']
            r = np.r_[r, 20.0 * max(0.0, abs(p[6] / f_ - 1) - tol_ / 100) * 100]
        return r

    resultat = least_squares(res, p0, x_scale=[10, 10, 2, 0.05, 0.05, 0.02, 100])
    p = resultat.x
    proj = projeter(p, X, W, H)
    print('\n== %s (%d x %d px)' % (nom, W, H))
    print('appareil en (%.1f E ; %.1f N ; %.1f m), focale %.0f px, roulis %.2f°' % (*p[:3], p[6], math.degrees(p[5])))
    print('écart moyen des points de calcul : %.2f px' % np.sqrt(np.nanmean((proj[util] - U[util]) ** 2)))
    for q, pr, u in zip(pts, proj, U):
        e = pr - u
        print('  %-9s %-55s photo (%s, %s)  calé (%.1f, %.1f)  écart (%s, %s) px'
              % ('contrôle' if q.get('controle') else 'calcul', q['nom'][:55],
                 '%.1f' % u[0] if not np.isnan(u[0]) else '-', '%.1f' % u[1] if not np.isnan(u[1]) else '-',
                 pr[0], pr[1], '%+.1f' % e[0] if not np.isnan(e[0]) else '-', '%+.1f' % e[1] if not np.isnan(e[1]) else '-'))
    dr, ht, av = axes(*p[3:6])
    return dict(W=W, H=H, f=float(p[6]), C=[float(c) for c in p[:3]], R=[list(map(float, dr)), list(map(float, ht)), list(map(float, av))],
                fichier=cfg['fichier'], points=[dict(nom=q['nom'], px=list(map(float, pr)), controle=bool(q.get('controle'))) for q, pr in zip(pts, proj)])


def superposer():
    cal = json.load(open(os.path.join(ELEV, 'photos-calage.json'), encoding='utf-8'))
    for nom, c in cal.items():
        photo = Image.open(os.path.join(RACINE, c['fichier'])).convert('RGB')
        k = 3
        taille = (photo.width * k, photo.height * k)
        rendu = Image.open(os.path.join(ELEV, 'photo-%s.png' % nom)).convert('RGB').resize(taille, Image.LANCZOS)
        # Traits de la maquette (les traits noirs du rendu « papier ») en rouge sur la photo pâlie
        fond = Image.blend(photo.resize(taille, Image.LANCZOS).convert('L').convert('RGB'), Image.new('RGB', taille, 'white'), 0.25)
        trait = rendu.convert('L').point(lambda v: 255 if v < 110 else 0)
        mix = Image.composite(Image.new('RGB', taille, (230, 0, 0)), fond, trait)
        cote = Image.new('RGB', (taille[0], taille[1] * 2), 'white')
        cote.paste(photo.resize(taille, Image.LANCZOS), (0, 0))
        cote.paste(rendu, (0, taille[1]))
        dr = ImageDraw.Draw(mix)
        for q in c['points']:
            x, y = q['px'][0] * k, q['px'][1] * k
            col = (0, 160, 255) if q['controle'] else (255, 0, 0)
            dr.ellipse([x - 5, y - 5, x + 5, y + 5], outline=col, width=2)
        # Ifs mesurés au LiDAR (outils/ifs-lidar.json) : un trait cyan du pied à 1,2 m, s'ils sont devant l'appareil
        f_ifs = os.path.join(ICI, 'outils', 'ifs-lidar.json')
        if os.path.exists(f_ifs) and 'C' in c:
            dr_, ht_, av_ = (np.array(v) for v in c['R'])
            for i_ in json.load(open(f_ifs, encoding='utf-8'))['ifs']:
                pts_ = []
                for z_ in (i_['sol'], i_['sol'] + 1.2):
                    d_ = np.array([i_['est'], i_['nord'], z_]) - np.array(c['C'])
                    if d_ @ av_ <= 1: break
                    pts_.append((k * (c['W'] / 2 + c['f'] * (d_ @ dr_) / (d_ @ av_)), k * (c['H'] / 2 - c['f'] * (d_ @ ht_) / (d_ @ av_))))
                if len(pts_) == 2:
                    dr.line(pts_, fill=(0, 200, 230), width=4)
                    dr.text((pts_[1][0] + 6, pts_[1][1] - 14), '%s%d' % (i_['cote'][0].upper(), i_['rang']), fill=(0, 120, 200))
        mix.save(os.path.join(ELEV, 'photo-%s-superpose.jpg' % nom), quality=88)
        cote.save(os.path.join(ELEV, 'photo-%s-cote-a-cote.jpg' % nom), quality=85)
        print('écrit photo-%s-superpose.jpg et -cote-a-cote.jpg' % nom)


if __name__ == '__main__':
    if '--superposer' in sys.argv:
        superposer()
    else:
        out = {nom: caler(nom, cfg) for nom, cfg in POINTS.items()}
        json.dump(out, open(os.path.join(ELEV, 'photos-calage.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
