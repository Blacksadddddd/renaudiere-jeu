"""Fenêtres, lucarnes, frontons et portes du château de La Renaudière.

Module importé par chateau.py après création des lots de géométrie (init_lots).
"""
import json
import math
import os

pierre = blanc = vitre = ardoise = brique = zinc = coupes = bois_lot = None


def init_lots(pierre_, blanc_, vitre_, ardoise_, brique_, zinc_, coupes_, bois_=None):
    """Relie les fonctions de construction aux lots et coupes de chateau.py."""
    global pierre, blanc, vitre, ardoise, brique, zinc, coupes, bois_lot
    pierre, blanc, vitre = pierre_, blanc_, vitre_
    ardoise, brique, zinc = ardoise_, brique_, zinc_
    coupes = coupes_
    bois_lot = bois_ if bois_ is not None else blanc_


def fenetre(mur, x, z, alt, l, h, ux, uz, nx, nz, double=True, traverse=None, saillies=None, balcon=False, grille=False, bois=False, rangs_bas=None, rangs_haut=None, consoles=True, refend=None, larmier_crossettes=False, larmier_traverse=False):
    """Encadrement de pierre au nu du mur (photo nord 2026-hugues-nord-face-printemps : il ne ressort pas),
    meneau et traverse de pierre en retrait, cadres blancs à petits carreaux, vitre en retrait. Seules de
    petites pierres saillent : au-dessus du meneau et aux deux bouts de la traverse."""
    if traverse is None:
        traverse = double and h >= 1.6
    if saillies is None:
        saillies = traverse and double and not larmier_traverse
    r = 0.26
    fond = -r
    coupes[mur].append((x, z, alt, l, h, ux, uz))
    e = 0.16 if (not double and l <= 0.8) else 0.2
    for du, dh, lg, ht in ((-(l + e) / 2, 0, e, h + 2 * e), ((l + e) / 2, 0, e, h + 2 * e), (0, (h + e) / 2, l + 2 * e, e)):
        pierre.boite(x + ux * du - nx * 0.12, z + uz * du - nz * 0.12, alt + dh, lg, ht, 0.27, ux, uz)    # saillie 1,5 cm
    # Moulure : un listel fin au bord extérieur du chambranle et un cavet (bande en retrait) contre la baie
    # (gros plan 2026-hugues-detail-porte-nord : chambranle mouluré, en pierre de taille)
    for du, dh, lg, ht in ((-(l / 2 + e - 0.025), 0, 0.05, h + 2 * e), (l / 2 + e - 0.025, 0, 0.05, h + 2 * e), (0, h / 2 + e - 0.025, l + 2 * e, 0.05)):
        pierre.boite(x + ux * du + nx * 0.025, z + uz * du + nz * 0.025, alt + dh, lg, ht, 0.03, ux, uz)
    for du, dh, lg, ht in ((-(l / 2 + 0.03), 0, 0.06, h), (l / 2 + 0.03, 0, 0.06, h), (0, h / 2 + 0.03, l + 0.12, 0.06)):
        pierre.boite(x + ux * du - nx * 0.05, z + uz * du - nz * 0.05, alt + dh, lg, ht, 0.1, ux, uz)
    # Joints des pierres du chambranle : assises d'environ 45 cm (traits fins)
    n_as = max(2, round((h + 2 * e) / 0.45))
    for k_as in range(1, n_as):
        for s_ in (-1, 1):
            vitre.boite(x + ux * s_ * (l + e) / 2 + nx * 0.016, z + uz * s_ * (l + e) / 2 + nz * 0.016, alt - h / 2 - e + (h + 2 * e) * k_as / n_as, e - 0.06, 0.008, 0.004, ux, uz)
    pierre.boite(x - nx * 0.1, z - nz * 0.1, alt - (h + e) / 2 - 0.02, l + 2 * e, e + 0.04, 0.3, ux, uz)    # appui, saillie 5 cm
    pierre.boite(x + nx * 0.03, z + nz * 0.03, alt - h / 2 - 0.03, l + 2 * e + 0.1, 0.06, 0.14, ux, uz)     # nez de l'appui
    if h >= 1.6 and consoles:
        for s_ in (-1, 1):                                    # petites consoles sous les bouts de l'appui (photo nord)
            pierre.boite(x + ux * s_ * (l / 2 + e - 0.09), z + uz * s_ * (l / 2 + e - 0.09), alt - h / 2 - e - 0.14, 0.14, 0.2, 0.1, ux, uz)
    if balcon:
        # Garde-corps de pierre ajouré DANS le plan de la fenêtre (pas de saillie), validé en 2D d'après balcon-1.jpg :
        # - Hauteur totale hb = 0,90 m (socle 0,12 m, deux panneaux ajourés carrés de 0,655 × 0,65 m, main courante 0,13 m)
        # - Séparés par le meneau central qui descend jusqu'au socle
        # - Dans chaque panneau : tige centrale verticale s'ouvrant en V sous la main courante, deux branches intermédiaires
        #   en S, grand arc extérieur en berceau (dégageant deux petits écoinçons bas) et 11 petits redents pointus.
        hb = 0.90
        y_bot = alt - h / 2

        # 1. Socle bas (0,12 m) et main courante moulurée (0,13 m) dans le plan de la baie (sans saillie hors du mur)
        pierre.boite(x - nx * 0.08, z - nz * 0.08, y_bot + 0.045, l, 0.09, 0.17, ux, uz)
        pierre.boite(x - nx * 0.07, z - nz * 0.07, y_bot + 0.105, l, 0.03, 0.19, ux, uz)
        pierre.boite(x - nx * 0.07, z - nz * 0.07, y_bot + 0.785, l, 0.035, 0.18, ux, uz)
        pierre.boite(x - nx * 0.07, z - nz * 0.07, y_bot + 0.85, l, 0.095, 0.19, ux, uz)

        # Larmier extérieur encadrant le tiers supérieur de la croisée et retombant sur les culots à la traverse (balcon-face.jpg)
        ht_tr_b = alt - h / 2 + h * 0.72
        hl_top = alt + h / 2 + e + 0.035
        w_larm = l / 2 + e + 0.055
        # Profil mouluré du larmier horizontal avec pointe en accolade au centre (u = -0.22..+0.22)
        pts_larm_h = [(-w_larm - 0.02, -0.025)]
        for idx_a in range(25):
            ua = -0.22 + 0.44 * idx_a / 24.0
            t_a = 1.0 - abs(ua) / 0.22
            da = 0.085 * (t_a ** 2.2)
            pts_larm_h.append((ua, -0.025 + da))
        pts_larm_h.append((w_larm + 0.02, -0.025))
        pts_larm_top = [(u_p, h_p + 0.055) for u_p, h_p in reversed(pts_larm_h)]
        pierre.lames(pts_larm_h + pts_larm_top, (0.0, 0.085), x, z, hl_top, ux, uz, nx, nz)
        # Filet inférieur mouluré sous le larmier
        pts_larm_sub = [(u_p, h_p - 0.018) for u_p, h_p in pts_larm_h] + list(reversed(pts_larm_h))
        pierre.lames(pts_larm_sub, (0.0, 0.055), x, z, hl_top, ux, uz, nx, nz)
        for s_l in (-1, 1):
            u_l = s_l * (w_larm - 0.015)
            h_desc = hl_top - ht_tr_b
            pierre.boite(x + ux * u_l + nx * 0.035, z + uz * u_l + nz * 0.035, ht_tr_b + h_desc / 2, 0.055, h_desc, 0.075, ux, uz)
            pierre.boite(x + ux * (u_l - s_l * 0.015) + nx * 0.022, z + uz * (u_l - s_l * 0.015) + nz * 0.022, ht_tr_b + h_desc / 2, 0.03, h_desc, 0.05, ux, uz)
            # Culots carrés moulurés à rosace/feuillage sous les retombées du larmier (13 x 13 cm sur balcon-face.jpg)
            cx_cul = x + ux * u_l
            cz_cul = z + uz * u_l
            z_cul = ht_tr_b - 0.055
            pierre.boite(cx_cul + nx * 0.04, cz_cul + nz * 0.04, z_cul, 0.135, 0.13, 0.085, ux, uz)
            pierre.boite(cx_cul + nx * 0.05, cz_cul + nz * 0.05, z_cul + 0.055, 0.15, 0.025, 0.10, ux, uz)
            pierre.boite(cx_cul + nx * 0.05, cz_cul + nz * 0.05, z_cul - 0.055, 0.145, 0.02, 0.095, ux, uz)
            pierre.boite(cx_cul + nx * 0.06, cz_cul + nz * 0.06, z_cul, 0.095, 0.09, 0.06, ux, uz)
            if hasattr(pierre, 'revolution'):
                pierre.revolution(cx_cul + nx * 0.08, cz_cul + nz * 0.08, z_cul,
                                  [(0.00, 0.025), (0.022, 0.020), (0.038, 0.008), (0.042, 0.0)], cotes=12, ux=ux, uz=uz, nx=nx, nz=nz, axe='N')

        # 2. Helper : barre de pierre 3D à profil chanfreiné continu le long d'une courbe 2D dans le panneau
        def barre_3d(pts_2d, ep, bx0, bz0, y0_p):
            n_p = len(pts_2d)
            for ep_cur, prof_cur in ((ep, (-0.135, -0.022)), (ep * 0.52, (-0.022, -0.006))):
                gauche, droite = [], []
                for idx in range(n_p):
                    if idx == 0:
                        du, dh = pts_2d[1][0] - pts_2d[0][0], pts_2d[1][1] - pts_2d[0][1]
                    elif idx == n_p - 1:
                        du, dh = pts_2d[-1][0] - pts_2d[-2][0], pts_2d[-1][1] - pts_2d[-2][1]
                    else:
                        du, dh = pts_2d[idx + 1][0] - pts_2d[idx - 1][0], pts_2d[idx + 1][1] - pts_2d[idx - 1][1]
                    lg_t = math.hypot(du, dh) or 1.0
                    nu_p, nh_p = -dh / lg_t, du / lg_t
                    u_c, h_c = pts_2d[idx]
                    gauche.append((u_c + nu_p * ep_cur / 2, h_c + nh_p * ep_cur / 2))
                    droite.append((u_c - nu_p * ep_cur / 2, h_c - nh_p * ep_cur / 2))
                for idx in range(n_p - 1):
                    poly = [gauche[idx], gauche[idx + 1], droite[idx + 1], droite[idx]]
                    pierre.lames(poly, prof_cur, bx0, bz0, y0_p, ux, uz, nx, nz)

        def qbez(p0, p1, p2, n_s=14):
            return [((1 - t)**2 * p0[0] + 2 * (1 - t) * t * p1[0] + t**2 * p2[0],
                     (1 - t)**2 * p0[1] + 2 * (1 - t) * t * p1[1] + t**2 * p2[1]) for i in range(n_s + 1) for t in (i / n_s,)]

        def cbez(p0, p1, p2, p3, n_s=18):
            return [((1 - t)**3 * p0[0] + 3 * (1 - t)**2 * t * p1[0] + 3 * (1 - t) * t**2 * p2[0] + t**3 * p3[0],
                     (1 - t)**3 * p0[1] + 3 * (1 - t)**2 * t * p1[1] + 3 * (1 - t) * t**2 * p2[1] + t**3 * p3[1]) for i in range(n_s + 1) for t in (i / n_s,)]

        # 3. Les deux panneaux ajourés de part et d'autre du meneau central (épaisseur meneau = 0,13 m)
        W_pan = (l - 0.13) / 2.0
        L_pan = W_pan / 2.0
        H_pan = 0.65
        y0_pan = y_bot + 0.12

        for s_bay in (-1, 1):
            u_center = s_bay * (0.065 + L_pan)
            bx0, bz0 = x + ux * u_center, z + uz * u_center
            P = lambda u, v: (u * L_pan, v * H_pan)

            # Redents pointus à double chanfrein incurvé (exactement calés sur balcon-face.jpg)
            def redent_3d(pa, pb, p_tip, s_dir=1):
                c1 = qbez(pa, ((pa[0] + p_tip[0]) * 0.45, (pa[1] + p_tip[1]) * 0.52), p_tip, 6)
                c2 = qbez(p_tip, ((pb[0] + p_tip[0]) * 0.45, (pb[1] + p_tip[1]) * 0.52), pb, 6)
                pts_r = c1 + c2[1:]
                if s_dir < 0:
                    pts_r = list(reversed(pts_r))
                pierre.lames(pts_r, (-0.13, -0.022), bx0, bz0, y0_pan, ux, uz, nx, nz)
                # Petit listel chanfreiné en face avant
                cx_r = (pa[0] + pb[0] + p_tip[0]) / 3.0
                cy_r = (pa[1] + pb[1] + p_tip[1]) / 3.0
                pts_in = [(cx_r + (px_ - cx_r) * 0.65, cy_r + (py_ - cy_r) * 0.65) for px_, py_ in pts_r]
                pierre.lames(pts_in, (-0.022, -0.010), bx0, bz0, y0_pan, ux, uz, nx, nz)

            redent_3d(P(-0.10, 1.0), P(0.10, 1.0), P(0.0, 0.87), 1)
            for s in (-1, 1):
                redent_3d(P(s * 0.05, 0.75), P(s * 0.25, 0.92), P(s * 0.10, 0.89), s)
                redent_3d(P(s * 0.19, 0.84), P(s * 0.44, 0.96), P(s * 0.36, 0.76), s)
                redent_3d(P(s * 0.46, 0.55), P(s * 0.76, 0.75), P(s * 0.58, 0.73), s)
                redent_3d(P(s * 0.14, 0.33), P(s * 0.44, 0.49), P(s * 0.35, 0.29), s)
                redent_3d(P(s * 0.44, 0.07), P(s * 0.74, 0.25), P(s * 0.58, 0.22), s)
                redent_3d(P(s * 0.70, 0.0), P(s * 0.94, 0.0), P(s * 0.81, 0.10), s)

            # Tige centrale verticale
            barre_3d([P(0.0, 0.0), P(0.0, 0.62)], 0.046, bx0, bz0, y0_pan)
            for s in (-1, 1):
                # Branche supérieure du V
                barre_3d(qbez(P(0.0, 0.58), P(s * 0.08, 0.84), P(s * 0.54, 1.0), 12), 0.042, bx0, bz0, y0_pan)
                # Branche intermédiaire en S (mouchette)
                barre_3d(cbez(P(0.0, 0.15), P(s * 0.05, 0.42), P(s * 0.78, 0.54), P(s * 0.96, 0.97), 16), 0.044, bx0, bz0, y0_pan)
                # Grand arc extérieur en berceau
                barre_3d(cbez(P(0.0, 0.01), P(s * 0.58, 0.01), P(s * 0.95, 0.36), P(s * 0.98, 1.0), 16), 0.046, bx0, bz0, y0_pan)
                # Écoinçon bas mouluré
                barre_3d([P(s * 0.42, 0.0), P(s * 0.98, 0.0), P(s * 0.98, 0.38)], 0.032, bx0, bz0, y0_pan)
    if grille == 'basse':
        # Grille basse en fer forgé (retour ouest du pavillon RDC : ~1,10 m en bas de baie)
        hg_bas = min(1.10, h * 0.55)
        y_g0 = alt - h / 2
        for ig in range(4):
            ug = -l / 2 + (ig + 0.5) * l / 4
            zinc.boite(x + ux * ug + nx * 0.035, z + uz * ug + nz * 0.035, y_g0 + hg_bas / 2, 0.022, hg_bas + 0.04, 0.022, ux, uz)
        for yg_ in (y_g0 + 0.08, y_g0 + hg_bas * 0.55, y_g0 + hg_bas):
            zinc.boite(x + nx * 0.035, z + nz * 0.035, yg_, l + 0.14, 0.024, 0.024, ux, uz)
    elif grille:
        # Grille en fer forgé (fenêtre basse de la tour d'escalier / soupirail)
        n_bar = 4 if l <= 0.8 else 5
        for ig in range(n_bar):
            ug = -l / 2 + (ig + 0.5) * l / n_bar
            zinc.boite(x + ux * ug + nx * 0.04, z + uz * ug + nz * 0.04, alt, 0.022, h + 0.10, 0.022, ux, uz)
        for hg in (-0.32, 0.0, 0.32):
            zinc.boite(x + nx * 0.04, z + nz * 0.04, alt + h * hg, l + 0.18, 0.022, 0.022, ux, uz)
    fond = -r
    vitre.boite(x + nx * (fond - 0.02), z + nz * (fond - 0.02), alt, l, h, 0.02, ux, uz)
    tr = 0.72 if traverse else 1.0            # hauteur de la traverse (photo : ~0,75 m sous le haut)
    colonnes = [(-l / 4, l / 2), (l / 4, l / 2)] if double else [(0, l)]
    # Croisée de pierre (meneau et traverse) ; « bois » : menuiserie blanche seule, sans croisée de pierre (photo nord,
    # rez-de-chaussée des deux travées de droite)
    croisee = blanc if bois else pierre
    ep_c, pr_c = (0.09, 0.08) if bois else (0.13, 0.3)
    if double:
        croisee.boite(x + nx * (fond + 0.1), z + nz * (fond + 0.1), alt, ep_c, h, pr_c, ux, uz)
    if traverse:
        croisee.boite(x + nx * (fond + 0.1), z + nz * (fond + 0.1), alt - h / 2 + h * tr, l, ep_c, pr_c, ux, uz)
    if saillies:
        # Petites pierres en saillie moulurées et proportionnées :
        # - Aux deux bouts de la traverse : bossages moulurés contre l'extérieur du chambranle (crossettes sans vide)
        ht_ = alt - h / 2 + h * tr
        for s in (-1, 1):
            u_saillie = s * (l / 2 + e + 0.04)
            pierre.boite(x + ux * u_saillie - nx * 0.08, z + uz * u_saillie - nz * 0.08, ht_, 0.08, 0.16, 0.22, ux, uz)
            pierre.boite(x + ux * u_saillie + nx * 0.035, z + uz * u_saillie + nz * 0.035, ht_, 0.06, 0.13, 0.03, ux, uz)
        if double:
            # - Au-dessus du meneau : bossage / clef moulurée au centre du linteau
            pierre.boite(x, z, alt + h / 2 + e * 0.55, 0.14, e * 0.75, 0.27, ux, uz)
            pierre.boite(x + nx * 0.025, z + nz * 0.025, alt + h / 2 + e * 0.55, 0.11, e * 0.60, 0.03, ux, uz)
    if larmier_crossettes:
        # Larmier horizontal mouluré au-dessus du linteau avec retours latéraux (crossettes)
        hl_ = alt + h / 2 + e + 0.03
        pierre.boite(x + nx * 0.05, z + nz * 0.05, hl_, l + 2 * e + 0.14, 0.07, 0.12, ux, uz)
        for s_ in (-1, 1):
            pierre.boite(x + ux * s_ * (l / 2 + e + 0.04) + nx * 0.05, z + uz * s_ * (l / 2 + e + 0.04) + nz * 0.05, hl_ - 0.09, 0.07, 0.16, 0.12, ux, uz)
    if larmier_traverse and traverse:
        # Larmier mouluré encadrant le tiers supérieur et retombant sur deux blocs latéraux saillants à la traverse
        # (demi-croisées latérales du pavillon Est : planches 2D pavillon_est-face / pavillon_ouest-face / pavillon_baie_detail)
        ht_ = alt - h / 2 + h * tr
        hl_ = alt + h / 2 + e + 0.035
        w_arm = l / 2 + e + 0.035
        pierre.boite(x + nx * 0.045, z + nz * 0.045, hl_, 2 * w_arm + 0.05, 0.065, 0.11, ux, uz)
        pierre.boite(x + nx * 0.030, z + nz * 0.030, hl_ - 0.038, 2 * w_arm + 0.02, 0.024, 0.075, ux, uz)
        h_desc = hl_ - ht_
        for s_ in (-1, 1):
            u_l = s_ * w_arm
            pierre.boite(x + ux * u_l + nx * 0.038, z + uz * u_l + nz * 0.038, ht_ + h_desc / 2, 0.055, h_desc, 0.095, ux, uz)
            # Bloc latéral saillant (culot) au niveau de la traverse de pierre
            u_bl = s_ * (l / 2 + e + 0.05)
            pierre.boite(x + ux * u_bl + nx * 0.02, z + uz * u_bl + nz * 0.02, ht_, 0.11, 0.18, 0.15, ux, uz)
            pierre.boite(x + ux * u_bl + nx * 0.055, z + uz * u_bl + nz * 0.055, ht_, 0.09, 0.14, 0.05, ux, uz)
    # Petits carreaux (photo de face nord)
    carreaux = lambda hc_: max(1, round(hc_ / 0.45))
    nb_bas = rangs_bas if rangs_bas is not None else carreaux(h * tr)
    nb_haut = rangs_haut if rangs_haut is not None else carreaux(h * (1 - tr))
    etages = [(-h / 2, h * tr, nb_bas, True), (-h / 2 + h * tr, h * (1 - tr), nb_haut, True)] if traverse else [(-h / 2, h, nb_bas, True)]
    for cu, lc in colonnes:
        for b0, hc, rangs, refend_v in etages:
            refend_v = (refend_v and lc >= 0.5) if refend is None else refend
            cz = alt + b0 + hc / 2
            cx0, cz0 = x + ux * cu + nx * (fond + 0.05), z + uz * cu + nz * (fond + 0.05)
            m = 0.05
            for dx, lb, ht in ((-(lc - m) / 2, m, hc), ((lc - m) / 2, m, hc)):
                blanc.boite(cx0 + ux * dx, cz0 + uz * dx, cz, lb, ht, 0.05, ux, uz)
            for sg in (-1, 1):
                blanc.boite(cx0, cz0, cz + sg * (hc - m) / 2, lc, m, 0.05, ux, uz)
            if refend_v:
                blanc.boite(cx0, cz0, cz, 0.022, hc, 0.03, ux, uz)
            for k in range(1, rangs):
                blanc.boite(cx0, cz0, cz - hc / 2 + hc * k / rangs, lc, 0.022, 0.03, ux, uz)


def fausse_meurtriere(x, z, alt, l, h, ux, uz, nx, nz):
    """Fausse meurtrière aveugle encadrée de pierre sur les pans biseautés de la tour octogonale."""
    e = 0.14
    for s in (-1, 1):
        pierre.boite(x + ux * s * (l + e) / 2, z + uz * s * (l + e) / 2, alt, e, h + 2 * e, 0.08, ux, uz)
    for s in (-1, 1):
        pierre.boite(x, z, alt + s * (h + e) / 2, l + 2 * e, e, 0.08, ux, uz)
    pierre.boite(x - nx * 0.02, z - nz * 0.02, alt, l, h, 0.04, ux, uz)


profil_cul_de_lampe = [
    (0.140, 0.00),
    (0.140, -0.035),
    (0.155, -0.055),   # tore saillant
    (0.125, -0.080),   # gorge
    (0.115, -0.130),   # corbeille
    (0.085, -0.190),   # doucine
    (0.055, -0.240),   # culot
    (0.030, -0.270),   # bouton terminal
    (0.000, -0.290),
]

profil_vase = [
    (0.085, 0.00),   # socle
    (0.085, 0.04),
    (0.110, 0.04),   # boudin de socle (tore)
    (0.110, 0.07),
    (0.075, 0.09),   # gorge (cavet)
    (0.085, 0.12),   # bague astragale
    (0.070, 0.15),   # col inférieur
    (0.090, 0.18),   # naissance de la panse
    (0.130, 0.23),   # panse évasée
    (0.150, 0.28),   # grand diamètre panse
    (0.145, 0.33),
    (0.110, 0.39),   # rétrécissement
    (0.085, 0.43),   # col supérieur
    (0.100, 0.45),
    (0.130, 0.48),   # collerette évasée
    (0.130, 0.50),
    (0.095, 0.51),
    (0.080, 0.54),   # calotte en dôme
    (0.055, 0.58),
    (0.035, 0.61),
    (0.040, 0.63),   # bague de pointe
    (0.024, 0.68),   # pointe effilée
    (0.012, 0.74),
    (0.000, 0.80),   # sommet aigu
]

profil_medaillon_tympan = [
    (0.000, 0.035),   # sommet doux de la calotte
    (0.025, 0.033),
    (0.048, 0.027),   # calotte convexe
    (0.065, 0.018),   # gorge / cavet
    (0.078, 0.025),   # anneau mouluré saillant (tore)
    (0.088, 0.020),   # listel
    (0.095, 0.010),   # plat extérieur
    (0.095, 0.000),   # raccord affleurant au tympan
]

profil_medaillon_piedroit = [
    (0.000, 0.022),   # sommet doux
    (0.018, 0.020),
    (0.030, 0.015),   # calotte
    (0.040, 0.010),   # gorge
    (0.048, 0.016),   # anneau mouluré
    (0.055, 0.012),   # listel
    (0.055, 0.000),   # raccord au chambranle
]

profil_fleuron_gothique = [
    (0.075, 0.00),   # socle
    (0.075, 0.03),
    (0.095, 0.05),   # tore
    (0.065, 0.07),   # gorge
    (0.085, 0.11),   # bague
    (0.115, 0.17),   # bouquet de feuilles inférieur galbé
    (0.085, 0.23),   # col resserré
    (0.110, 0.31),   # bouquet supérieur évasé
    (0.070, 0.37),   # rétrécissement
    (0.040, 0.43),   # bouton terminal
    (0.018, 0.51),   # pointe effilée
    (0.000, 0.58),
]

profil_pinacle_gothique = [
    (0.080, 0.00),   # socle
    (0.080, 0.04),
    (0.095, 0.06),   # tore de base
    (0.070, 0.08),
    (0.070, 0.28),   # fût
    (0.095, 0.32),   # chapiteau
    (0.080, 0.35),   # naissance de la flèche
    (0.065, 0.48),   # flèche pyramidale élancée
    (0.048, 0.62),
    (0.030, 0.74),
    (0.015, 0.82),   # pointe
    (0.000, 0.88),
]

profil_boule_octogonale = [
    (0.065, 0.00),   # socle
    (0.065, 0.03),
    (0.080, 0.05),   # tore de base
    (0.055, 0.07),   # gorge (cavet)
    (0.065, 0.10),   # astragale
    (0.095, 0.15),   # renflement panse
    (0.110, 0.20),   # grand diamètre boule trapue arrondie
    (0.095, 0.25),   # resserrement
    (0.065, 0.29),   # col
    (0.075, 0.32),   # bague
    (0.055, 0.36),   # calotte arrondie
    (0.030, 0.39),
    (0.000, 0.41),   # sommet arrondi doux sans pointe aiguë
]

profil_amortissement_lateral = [
    (0.045, 0.00),   # socle
    (0.045, 0.02),
    (0.055, 0.04),   # tore
    (0.038, 0.06),   # gorge
    (0.052, 0.10),   # boule arrondie
    (0.045, 0.13),
    (0.025, 0.15),   # calotte
    (0.000, 0.165),  # sommet arrondi
]

profil_cul_de_lampe_tourelle = [
    (0.900,  0.00),   # raccord au fût cylindrique de brique (r=0.90 m)
    (0.920, -0.04),   # listel d'astragale
    (0.935, -0.10),   # tore saillant d'astragale
    (0.880, -0.16),   # gorge sous astragale
    (0.880, -0.20),   # joint d'assise 1
    (0.910, -0.26),   # 2e assise : départ du tore majeur
    (0.930, -0.34),   # tore saillant majeur
    (0.860, -0.42),   # gorge intermédiaire
    (0.770, -0.50),   # cavet profond
    (0.760, -0.56),   # joint d'assise 2
    (0.790, -0.64),   # 3e assise : doucine évasée
    (0.720, -0.76),   # inflexion doucine
    (0.630, -0.88),   # creux de doucine
    (0.580, -0.96),   # joint d'assise 3
    (0.610, -1.04),   # 4e assise : boudin de ressaut
    (0.520, -1.18),   # corbeille décroissante
    (0.420, -1.30),
    (0.380, -1.40),   # joint d'assise 4
    (0.400, -1.48),   # 5e assise : bague astragale inférieure
    (0.310, -1.60),   # col resserré
    (0.240, -1.72),   # culot conique galbé
    (0.180, -1.82),   # joint d'assise 5
    (0.200, -1.90),   # 6e assise : collerette du bouton terminal
    (0.210, -1.98),   # bouton sphéroïdal terminal
    (0.150, -2.08),   # resserrement du bouton
    (0.080, -2.16),   # goutte terminale
    (0.000, -2.22),   # pointe mousse arrondie
]


def crochet_gothique(lot, x, z, alt, u, h, du, dh, ux, uz, nx, nz, scale=1.35):
    """Bourgeon / feuille sculptée recourbée épousant le rampant du gâble en accolade."""
    L = math.hypot(du, dh)
    if L < 1e-5:
        return
    tu, th = du / L, dh / L
    nu, nh = th, -tu
    if u > 0 and nu < 0:
        nu, nh = -nu, -nh
    elif u < 0 and nu > 0:
        nu, nh = -nu, -nh

    # Profil le long de la tige courbée avec renflement végétal
    profil_tige = [
        (0.000, 0.000, 0.038 * scale),
        (0.026 * scale, 0.018 * scale, 0.046 * scale),
        (0.058 * scale, 0.048 * scale, 0.062 * scale),
        (0.068 * scale, 0.085 * scale, 0.052 * scale),
        (0.042 * scale, 0.112 * scale, 0.024 * scale),
        (0.032 * scale, 0.120 * scale, 0.000),
    ]

    cotes = 8
    anneaux = []
    for sN, sT, rad in profil_tige[:-1]:
        uc = u + nu * sN + tu * sT
        hc = h + nh * sN + th * sT
        cx = x + ux * uc + nx * 0.025
        cz = z + uz * uc + nz * 0.025
        alt_c = alt + hc
        ring = []
        for j in range(cotes):
            an = 2 * math.pi * j / cotes
            ca, sa = math.cos(an), math.sin(an)
            # Trilobé : léger renflement latéral
            r_eff = rad * (1.0 + 0.18 * math.cos(3 * an))
            pu = nu * ca * r_eff
            ph = nh * ca * r_eff
            pn = sa * r_eff * 0.85
            vx = cx + ux * pu + nx * pn
            vz = cz + uz * pu + nz * pn
            ring.append(lot.bm.verts.new(lot._v3(vx, vz, alt_c + ph)))
        anneaux.append(ring)

    # Pointe terminale
    sN, sT, _ = profil_tige[-1]
    uc = u + nu * sN + tu * sT
    hc = h + nh * sN + th * sT
    v_tip = lot.bm.verts.new(lot._v3(x + ux * uc + nx * 0.025, z + uz * uc + nz * 0.025, alt + hc))

    for i in range(len(anneaux) - 1):
        r1, r2 = anneaux[i], anneaux[i + 1]
        for j in range(cotes):
            jn = (j + 1) % cotes
            lot.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
    # Bouchon au départ et pointe au sommet
    lot.bm.faces.new(list(reversed(anneaux[0])))
    for j in range(cotes):
        jn = (j + 1) % cotes
        lot.bm.faces.new((anneaux[-1][j], anneaux[-1][jn], v_tip))


def fleur_crochet_3d(lot, x, z, alt, u, h, du, dh, ux, uz, nx, nz, n_centre=-0.08, scale=1.0):
    """Fleur décorative / crochet sculpté en vraie ronde-bosse 3D arrondie (pas d'extrusion plate 2D) :
    - tige feuillagée galbée qui sort du rampant et s'enroule vers le haut,
    - gros bourgeon floral sphéroïde multilobé centré sur l'épaisseur de la pierre (n_centre),
    - deux lobes latéraux arrondis en volume devant/derrière pour un relief riche en 3/4."""
    L = math.hypot(du, dh)
    if L < 1e-5 or not (hasattr(lot, 'bm') and hasattr(lot, '_v3')):
        return
    tu, th = du / L, dh / L
    # Normale extérieure au rampant (pointe vers l'extérieur gauche/droite et légèrement vers le haut)
    nu, nh = th, -tu
    if u > 0 and nu < 0:
        nu, nh = -nu, -nh
    elif u < 0 and nu > 0:
        nu, nh = -nu, -nh

    def tube_ferme(centres_r, n_off, cotes=12, lobes=4, amp=0.14):
        """Construit un volume organique fermé étanche le long d'une courbe (sN, sT, rad_u, rad_n)."""
        anneaux = []
        for sN, sT, ru, rn in centres_r[1:-1]:
            uc = u + nu * sN + tu * sT
            hc = h + nh * sN + th * sT
            cx = x + ux * uc + nx * n_off
            cz = z + uz * uc + nz * n_off
            alt_c = alt + hc
            ring = []
            for j in range(cotes):
                an = 2 * math.pi * j / cotes
                ca, sa = math.cos(an), math.sin(an)
                mod = 1.0 + amp * math.cos(lobes * an)
                pu = nu * ca * ru * mod
                ph = nh * ca * ru * mod
                pn = sa * rn * mod
                ring.append(lot.bm.verts.new(lot._v3(cx + ux * pu + nx * pn, cz + uz * pu + nz * pn, alt_c + ph)))
            anneaux.append(ring)
        sN0, sT0, _, _ = centres_r[0]
        v_deb = lot.bm.verts.new(lot._v3(
            x + ux * (u + nu * sN0 + tu * sT0) + nx * n_off,
            z + uz * (u + nu * sN0 + tu * sT0) + nz * n_off,
            alt + h + nh * sN0 + th * sT0))
        sN1, sT1, _, _ = centres_r[-1]
        v_fin = lot.bm.verts.new(lot._v3(
            x + ux * (u + nu * sN1 + tu * sT1) + nx * n_off,
            z + uz * (u + nu * sN1 + tu * sT1) + nz * n_off,
            alt + h + nh * sN1 + th * sT1))
        for j in range(cotes):
            jn = (j + 1) % cotes
            try:
                lot.bm.faces.new((v_deb, anneaux[0][jn], anneaux[0][j]))
            except ValueError:
                pass
        for i in range(len(anneaux) - 1):
            r1, r2 = anneaux[i], anneaux[i + 1]
            for j in range(cotes):
                jn = (j + 1) % cotes
                try:
                    lot.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
                except ValueError:
                    pass
        for j in range(cotes):
            jn = (j + 1) % cotes
            try:
                lot.bm.faces.new((anneaux[-1][j], anneaux[-1][jn], v_fin))
            except ValueError:
                pass

    # 1. Tige galbée + gros bourgeon floral arrondi principal (profondeur pleine arrondie en 3D)
    sc = scale
    corps = [
        (-0.020 * sc, -0.025 * sc, 0.000, 0.000),
        ( 0.000 * sc, -0.015 * sc, 0.052 * sc, 0.058 * sc),
        ( 0.032 * sc,  0.015 * sc, 0.068 * sc, 0.072 * sc),
        ( 0.068 * sc,  0.055 * sc, 0.082 * sc, 0.084 * sc),   # cœur arrondi de la fleur
        ( 0.088 * sc,  0.100 * sc, 0.074 * sc, 0.076 * sc),   # tête bombée
        ( 0.072 * sc,  0.138 * sc, 0.048 * sc, 0.050 * sc),   # enroulement supérieur
        ( 0.048 * sc,  0.156 * sc, 0.020 * sc, 0.022 * sc),
        ( 0.036 * sc,  0.164 * sc, 0.000, 0.000),
    ]
    tube_ferme(corps, n_centre, cotes=12, lobes=5, amp=0.14)

    # 2. Deux pétales/feuilles latéraux arrondis en volume (devant et derrière le cœur)
    for sn in (-1, 1):
        petale = [
            ( 0.010 * sc,  0.005 * sc, 0.000, 0.000),
            ( 0.028 * sc,  0.025 * sc, 0.042 * sc, 0.036 * sc),
            ( 0.058 * sc,  0.065 * sc, 0.052 * sc, 0.044 * sc),
            ( 0.068 * sc,  0.105 * sc, 0.036 * sc, 0.030 * sc),
            ( 0.052 * sc,  0.128 * sc, 0.000, 0.000),
        ]
        tube_ferme(petale, n_centre + sn * 0.052 * sc, cotes=10, lobes=3, amp=0.10)


def lucarne(x, z, base, l, h, large, haut, ux, uz, nx, nz, etroite=False, redents=False, style=None, allege=None, pente=52.7, gout=None, v5=False):
    """Lucarne de pierre au nu de la façade (photos 2026-hugues-nord-face-printemps et cour nord) :
    - Si redents=True (tours rondes) : fronton à 3 redents (pas de moineaux) et volet/porte plein.
    - style='redents_vitre' : même pignon à redents, mais avec une baie vitrée (façade sud, vues de drone).
    - style='epaule' : fronton carré à épaulements (couronnement rectangulaire en retrait), baie vitrée.
    - style='gothique' : grande lucarne gothique flamboyante, gâble aigu à crochets, fleuron et pinacles.
    - style='octogonale' : lucarne de la tour octogonale à gâble doux sans pointe aiguë (vase/boule trapue).
    - Sinon (Grande lucarne Famille A & Pavillon) : allège moulurée avec cul-de-lampe sculpté sous le meneau,
      piédroits à colonnettes/pilastres moulurés (base et chapiteau évasé, sans pointes latérales),
      entablement sobre et fin, gâble en accolade continue à bordure moulurée fine, cartouche vertical fin,
      vrais crochets sculptés (bourgeons recourbés), vase Renaissance tourné galbé, toit arrière fermé."""
    if style == 'octogonale':
        lucarne_octogonale(x, z, base, l, h, ux, uz, nx, nz, allege=allege)
        return
    if style in ('epaule', 'redents_vitre', 'gothique'):
        lucarne_sud(x, z, base, l, h, ux, uz, nx, nz, style)
        return
    if gout is None:
        gout = base + 0.7                    # égout du grand toit (les lucarnes sont posées 0,7 m sous l'égout)
    ALLEGE = (0.45 if redents else 0.72)
    ENTAB = (0.34 if redents else 0.18)
    MONT = (0.24 if redents or l < 1.0 else 0.26)
    if allege is not None:
        ALLEGE = allege
    large = l + 2 * MONT
    haut = ALLEGE + h + ENTAB
    top = base + haut

    if redents:
        # Allège avec panneau en léger retrait et pieds-droits continus
        pierre.boite(x - nx * 0.12, z - nz * 0.12, base + ALLEGE / 2, large - 0.1, ALLEGE, 0.26, ux, uz)
        pierre.boite(x - nx * 0.08, z - nz * 0.08, base + ALLEGE - 0.06, large + 0.04, 0.12, 0.32, ux, uz)
        for s in (-1, 1):
            pierre.boite(x + ux * s * (large / 2 - MONT / 2) - nx * 0.1, z + uz * s * (large / 2 - MONT / 2) - nz * 0.1, base + haut / 2, MONT, haut, 0.3, ux, uz)
        pierre.boite(x - nx * 0.1, z - nz * 0.1, base + ALLEGE + h + ENTAB / 2, large, ENTAB, 0.3, ux, uz)
        # Fronton à redents (3 degrés) des tours rondes et volet plein soigné
        w1, w2, w3 = large / 2 * 0.88, large / 2 * 0.56, large / 2 * 0.26
        pts = [(-w1, 0), (w1, 0), (w1, 0.26), (w2, 0.26), (w2, 0.54), (w3, 0.54), (w3, 0.82),
               (-w3, 0.82), (-w3, 0.54), (-w2, 0.54), (-w2, 0.26), (-w1, 0.26)]
        pierre.lames(pts, (-0.25, 0.05), x, z, base + haut, ux, uz, nx, nz)
        # Larmiers / dalles de couronnement moulurées fines sur chaque degré de redents
        for s in (-1, 1):
            u_r1 = s * (w1 + w2) / 2
            pierre.boite(x + ux * u_r1 - nx * 0.06, z + uz * u_r1 - nz * 0.06, base + haut + 0.28, (w1 - w2) + 0.04, 0.04, 0.34, ux, uz)
            u_r2 = s * (w2 + w3) / 2
            pierre.boite(x + ux * u_r2 - nx * 0.06, z + uz * u_r2 - nz * 0.06, base + haut + 0.56, (w2 - w3) + 0.04, 0.04, 0.34, ux, uz)
        pierre.boite(x - nx * 0.06, z - nz * 0.06, base + haut + 0.84, 2 * w3 + 0.06, 0.05, 0.36, ux, uz)
        if hasattr(pierre, 'revolution'):
            pierre.revolution(x - nx * 0.06, z - nz * 0.06, base + haut + 0.87, [(0.05, 0.0), (0.065, 0.04), (0.04, 0.07), (0.05, 0.12), (0.0, 0.16)], cotes=16, ux=ux, uz=uz)

        # Menuiserie soignée du volet plein (panneau de chêne à lames verticales et cadre)
        z_v = base + ALLEGE + h / 2
        brique.boite(x - nx * 0.18, z - nz * 0.18, z_v, l, h, 0.05, ux, uz)
        brique.boite(x - nx * 0.15, z - nz * 0.15, z_v, l, 0.06, 0.03, ux, uz)
        for s in (-1, 1):
            brique.boite(x + ux * s * (l / 2 - 0.03) - nx * 0.15, z + uz * s * (l / 2 - 0.03) - nz * 0.15, z_v, 0.06, h, 0.03, ux, uz)
        brique.boite(x - nx * 0.15, z - nz * 0.15, base + ALLEGE + h * 0.22, l, 0.05, 0.03, ux, uz)
        brique.boite(x - nx * 0.15, z - nz * 0.15, base + ALLEGE + h * 0.78, l, 0.05, 0.03, ux, uz)
        for il in range(1, 4):
            ul = -l / 2 + il * l / 4
            vitre.boite(x + ux * ul - nx * 0.145, z + uz * ul - nz * 0.145, z_v, 0.008, h - 0.08, 0.01, ux, uz)
        ht_fronton = 0.78
        prof_toit = 1.65
        ardoise.boite(x - nx * (0.22 + prof_toit / 2), z - nz * (0.22 + prof_toit / 2), base + haut / 2, large - 0.04, haut, prof_toit, ux, uz)
        pr = large / 2 - 0.02
        for s in (-1, 1):
            ardoise.face([(x + ux * s * pr - nx * 0.22, z + uz * s * pr - nz * 0.22, base + haut + 0.02),
                          (x - nx * 0.22, z - nz * 0.22, base + haut + ht_fronton),
                          (x - nx * (0.22 + prof_toit), z - nz * (0.22 + prof_toit), base + haut + ht_fronton),
                          (x + ux * s * pr - nx * (0.22 + prof_toit), z + uz * s * pr - nz * (0.22 + prof_toit), base + haut + 0.02)])
        return

    if v5:
        # Dessin v5 (version opus du 17/11, voir _lucarne_nord) : non retenu pour l'instant par Hugues (17 nov. 2026)
        _lucarne_nord(x, z, base, l, h, ux, uz, nx, nz, ALLEGE, MONT, pente, gout)
        return

    # --- Grande lucarne Renaissance hybride (Famille A & Pavillon — méthode hybride 2D→3D, 19 nov. 2026) ---
    # Repère vertical : z_baie_top = haut de la baie vitrée (y = 476 px sur lucarne-face.jpg).
    # Échelle horizontale/verticale ks = large / 1.86 pour s'adapter proprement aux lucarnes du pavillon (1,06 m)
    # et à la lucarne étroite (0,70 m).
    z_baie_top = base + ALLEGE + h
    ks = large / 1.86

    # 1. Allège, appui mouluré et console sculptée sous le meneau central
    pierre.boite(x - nx * 0.12, z - nz * 0.12, base + ALLEGE / 2, large - 0.04, ALLEGE, 0.26, ux, uz)
    pierre.boite(x - nx * 0.08, z - nz * 0.08, base + ALLEGE - 0.04, large + 0.06, 0.06, 0.34, ux, uz)
    pierre.boite(x - nx * 0.05, z - nz * 0.05, base + ALLEGE - 0.01, large + 0.10, 0.04, 0.40, ux, uz)
    # Console sous le meneau central (cul-de-lampe mouluré)
    pierre.boite(x - nx * 0.06, z - nz * 0.06, base + ALLEGE - 0.16, 0.22 * ks, 0.24, 0.22, ux, uz)
    if hasattr(pierre, 'revolution'):
        pierre.revolution(x + nx * 0.01, z + nz * 0.01, base + ALLEGE - 0.03, profil_cul_de_lampe, cotes=16, ux=ux, uz=uz)
    else:
        pierre.cone(x + nx * 0.01, z + nz * 0.01, base + ALLEGE - 0.35, base + ALLEGE - 0.03, 0.03, 0.15, 12)

    # 2. Piédroits et pilastres rectangulaires moulurés + petits pinacles 3D en ronde-bosse (planche + photo nord)
    h_pil_haut = 0.38 * ks
    for s in (-1, 1):
        # Corps de maçonnerie du piédroit (-0,26..0,00 m) jusqu'au départ des petits pinacles
        px = x + ux * s * (large / 2 - MONT / 2) - nx * 0.13
        pz = z + uz * s * (large / 2 - MONT / 2) - nz * 0.13
        pierre.boite(px, pz, base + ALLEGE + (h + h_pil_haut) / 2, MONT, h + h_pil_haut, 0.26, ux, uz)
        # Pilastre frontal en saillie (+0,035 m) aligné sur lucarne-face.jpg (u ≈ ±0,855 * ks)
        u_pil = s * (large / 2 - 0.095 * ks)
        w_pil = 0.18 * ks
        p_x = x + ux * u_pil + nx * 0.015
        p_z = z + uz * u_pil + nz * 0.015
        pierre.boite(p_x, p_z, base + ALLEGE + (h + h_pil_haut) / 2, w_pil, h + h_pil_haut, 0.04, ux, uz)
        # Base et chapiteau/collerette moulurés du pilastre
        pierre.boite(p_x + nx * 0.01, p_z + nz * 0.01, base + ALLEGE + 0.05, w_pil + 0.03, 0.07, 0.06, ux, uz)
        pierre.boite(p_x + nx * 0.01, p_z + nz * 0.01, z_baie_top + h_pil_haut - 0.02, w_pil + 0.04, 0.05, 0.06, ux, uz)

        # Petit pinacle 3D au sommet du pilastre (de +0,38 à +0,70 m au-dessus de la baie, calé sur photo nord = 0,70 m)
        z_pin = z_baie_top + h_pil_haut
        cx_p = x + ux * u_pil - nx * 0.08
        cz_p = z + uz * u_pil - nz * 0.08
        # Socle carré mouluré
        pierre.boite(cx_p, cz_p, z_pin + 0.06 * ks, 0.18 * ks, 0.12 * ks, 0.20, ux, uz)
        pierre.boite(cx_p, cz_p, z_pin + 0.13 * ks, 0.21 * ks, 0.035 * ks, 0.23, ux, uz)
        # Corps pyramidal / clocheton effilé à 4 pans + chaperon sommital (en ronde-bosse)
        if hasattr(pierre, 'revolution'):
            profil_petit_pinacle = [
                (0.085 * ks, 0.00),
                (0.072 * ks, 0.06 * ks),
                (0.092 * ks, 0.085 * ks),
                (0.055 * ks, 0.13 * ks),
                (0.068 * ks, 0.155 * ks),
                (0.035 * ks, 0.19 * ks),
                (0.004 * ks, 0.22 * ks),
            ]
            pierre.revolution(cx_p, cz_p, z_pin + 0.145 * ks, profil_petit_pinacle, cotes=8, ux=ux, uz=uz)
        else:
            pierre.cone(cx_p, cz_p, z_pin + 0.145 * ks, z_pin + 0.34 * ks, 0.085 * ks, 0.01, 8)

    # 3. Linteau / traverse supérieure de la baie (raccord entre baie et tympan)
    pierre.boite(x - nx * 0.13, z - nz * 0.13, z_baie_top + 0.02, l + 0.06, 0.10, 0.26, ux, uz)

    # 4. Bas-relief sculpté du gâble en accolade, tympan, écusson + console et 3 paires de crochets épais
    # Chargé depuis lucarne_nord_sculpture.json (solides fermés étanches, sommets partagés dans bmesh)
    sculpt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lucarne_nord_sculpture.json')
    if os.path.exists(sculpt_path):
        if not hasattr(lucarne, '_sculpt_cache'):
            lucarne._sculpt_cache = json.load(open(sculpt_path, encoding='utf-8'))
        sc = lucarne._sculpt_cache
        sommets = sc['sommets']
        if hasattr(pierre, 'bm') and hasattr(pierre, '_v3'):
            verts = [pierre.bm.verts.new(pierre._v3(
                x + ux * (su * ks) + nx * sp,
                z + uz * (su * ks) + nz * sp,
                z_baie_top + sh * ks
            )) for su, sh, sp in sommets]
            for a_, b_, c_ in sc['triangles']:
                try:
                    pierre.bm.faces.new((verts[a_], verts[b_], verts[c_]))
                except ValueError:
                    pass
        else:
            for a_, b_, c_ in sc['triangles']:
                pts_t = []
                for idx in (a_, b_, c_):
                    su, sh, sp = sommets[idx]
                    pts_t.append((x + ux * (su * ks) + nx * sp, z + uz * (su * ks) + nz * sp, z_baie_top + sh * ks))
                pierre.face(pts_t)

    # 4b. 3 paires de fleurs décoratives / crochets en vraie ronde-bosse 3D arrondie (positions mesurées sur lucarne-face.json)
    # Centrés sur l'épaisseur du rampant (n_centre = -0,08 m) pour un volume plein et rond de face comme de 3/4.
    for u_c, h_c, du_c, dh_c, sc_c in (
        (0.51, 0.56, -0.72, 0.69, 1.08 * ks),   # paire basse
        (0.28, 0.85, -0.55, 0.84, 1.15 * ks),   # paire médiane
        (0.095, 1.21, -0.22, 0.97, 1.05 * ks),  # paire haute
    ):
        for s in (-1, 1):
            fleur_crochet_3d(pierre, x, z, z_baie_top, s * u_c * ks, h_c * ks,
                             s * du_c, dh_c, ux, uz, nx, nz, n_centre=-0.08, scale=sc_c)

    # 5. Piédouche et fleuron sommital en ronde-bosse 3D (hauteur totale calée sur chateau-nord-face.jpg : +2,21 m)
    z_ped = z_baie_top + 1.52 * ks
    fx = x - nx * 0.10
    fz = z - nz * 0.10
    pierre.boite(fx, fz, z_ped - 0.01 * ks, 0.20 * ks, 0.06 * ks, 0.28, ux, uz)
    pierre.boite(fx, fz, z_ped + 0.03 * ks, 0.25 * ks, 0.035 * ks, 0.30, ux, uz)

    z_fl = z_ped + 0.045 * ks
    if hasattr(pierre, 'revolution'):
        profil_fleuron_lucarne = [
            (0.080 * ks, 0.00),
            (0.052 * ks, 0.07 * ks),
            (0.095 * ks, 0.14 * ks),
            (0.118 * ks, 0.22 * ks),
            (0.095 * ks, 0.30 * ks),
            (0.058 * ks, 0.37 * ks),
            (0.085 * ks, 0.43 * ks),
            (0.055 * ks, 0.53 * ks),
            (0.022 * ks, 0.62 * ks),
            (0.004 * ks, 0.67 * ks),
        ]
        pierre.revolution(fx, fz, z_fl, profil_fleuron_lucarne, cotes=20, ux=ux, uz=uz)
        # 4 feuilles/pétales arrondis en relief autour du bulbe du fleuron (rendu floral 3D sous tous les angles)
        for ang_p in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ca_p, sa_p = math.cos(ang_p), math.sin(ang_p)
            px_p = fx + (ux * ca_p + nx * sa_p) * 0.088 * ks
            pz_p = fz + (uz * ca_p + nz * sa_p) * 0.088 * ks
            pierre.revolution(px_p, pz_p, z_fl + 0.10 * ks, [
                (0.005 * ks, 0.00),
                (0.042 * ks, 0.06 * ks),
                (0.052 * ks, 0.14 * ks),
                (0.038 * ks, 0.23 * ks),
                (0.005 * ks, 0.31 * ks),
            ], cotes=10, ux=ux, uz=uz)
    else:
        for r1, r2, bas, haut_c in ((0.09, 0.09, 0.0, 0.06), (0.06, 0.13, 0.06, 0.28), (0.13, 0.08, 0.28, 0.44), (0.08, 0.01, 0.44, 0.67)):
            pierre.cone(fx, fz, z_fl + bas * ks, z_fl + haut_c * ks, r1 * ks, r2 * ks, 12)

    # 6. Menuiserie & croisée de pierre
    fenetre_lucarne(x - nx * 0.18, z - nz * 0.18, base + ALLEGE + h / 2, l, h, ux, uz, nx, nz, l >= 1.0)

    # 7. Toit arrière et jouées d'ardoise (faîtage horizontal 0° encastré dans le grand versant)
    prof_toit = 2.5
    z_eaves = z_baie_top + 0.20 * ks
    z_ridge = z_baie_top + 0.82 * ks
    w_eaves = large / 2 - 0.01
    h_jouee = z_eaves - base
    for s in (-1, 1):
        ardoise.boite(x + ux * s * (large / 2 - 0.03) - nx * (0.25 + prof_toit / 2),
                      z + uz * s * (large / 2 - 0.03) - nz * (0.25 + prof_toit / 2),
                      base + h_jouee / 2, 0.04, h_jouee, prof_toit, ux, uz)

    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge),
        (x - ux * w_eaves - nx * (0.25 + prof_toit), z - uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - ux * w_eaves - nx * 0.25, z - uz * w_eaves - nz * 0.25, z_eaves)
    ])
    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x + ux * w_eaves - nx * 0.25, z + uz * w_eaves - nz * 0.25, z_eaves),
        (x + ux * w_eaves - nx * (0.25 + prof_toit), z + uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge)
    ])
    zinc.boite(x - nx * (0.25 + prof_toit / 2), z - nz * (0.25 + prof_toit / 2),
               z_ridge + 0.015, 0.06, 0.03, prof_toit, ux, uz)


def _monde(x, z, base, ux, uz, nx, nz):
    """Repère local de la lucarne : u le long de la façade, n vers l'extérieur, h au-dessus de base."""
    return lambda u, n, h: (x + ux * u + nx * n, z + uz * u + nz * n, base + h)


def pyramide(lot, P, u, n, h, a, ht):
    """Pyramide à base carrée (demi-côté a) posée à (u, n, h) dans le repère P."""
    c = [P(u + su * a, n + sn * a, h) for su, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s = P(u, n, h + ht)
    lot.face(list(reversed(c)))
    for i in range(4):
        lot.face([c[i], c[(i + 1) % 4], s])


def _lucarne_nord(x, z, base, l, h, ux, uz, nx, nz, A, MONT, pente, gout):
    """Grande lucarne Nord reconstruite exactement sur la grille centimétrique des planches 2D validées
    (lucarne-face.jpg et lucarne-profil.jpg, 16 nov. 2026) :
    - Allège 0,22 m coupant la corniche et le chéneau ; console centrale moulurée reposant sur l'accolade à volutes.
    - Baie 1,36 x 1,81 m à croisée de pierre chanfreinée (bases prismatiques) et menuiseries blanches.
    - Deux pilastres de 0,25 m à assises de pierre, bases et chapiteaux moulurés, couronnés de petits pinacles (0,29 m)
      à pignonnet en accolade et petits crochets.
    - Gâble triangulaire (1,06 m) à départ incurvé, double bordure moulurée, écusson sur console, 3 crochets feuillagés
      recourbés par rampant, et grand fleuron en bouquet losangé (0,77 m).
    - Petit toit d'ardoise à faîtière en zinc strictement horizontale (0°) et jouées raccordées au grand toit (53°)."""
    P = _monde(x, z, base, ux, uz, nx, nz)
    k = l / 1.36                                  # échelle (1.0 pour la grande lucarne 1,36 m)
    W2 = l / 2 + MONT                             # demi-largeur hors tout (0,93 m -> 1,86 m hors tout)
    hb, ht = A, A + h                             # bas (0,22 m) et haut (2,03 m) de la baie
    T = ht + 0.18 * k                             # dessus de l'entablement (2,21 m) = naissance du gâble
    AR, AV = -0.26, 0.02                          # épaisseur de la maçonnerie de pierre (0,28 m sur lucarne-profil.jpg)
    box = lambda u0, u1, h0, h1, n0, n1, lot=pierre: lot.boite(
        x + ux * (u0 + u1) / 2 + nx * (n0 + n1) / 2,
        z + uz * (u0 + u1) / 2 + nz * (n0 + n1) / 2,
        base + (h0 + h1) / 2, u1 - u0, h1 - h0, n1 - n0, ux, uz)
    lame = lambda pts, n0, n1, h0=0.0, lot=pierre: lot.lames(pts, (n0, n1), x, z, base + h0, ux, uz, nx, nz)

    # 1. Allège (0..hb), appui mouluré à ressauts sous les pilastres, console centrale et accolade à volutes
    box(-W2, W2, 0.0, hb - 0.06, AR, AV)
    # Appui mouluré filant avec ressauts sous les pilastres et sous le meneau
    box(-W2 - 0.04, W2 + 0.04, hb - 0.06, hb - 0.035, AR, AV + 0.045)
    box(-W2 - 0.06, W2 + 0.06, hb - 0.035, hb, AR, AV + 0.075)
    for s_p in (-1, 1):
        u_p0, u_p1 = sorted((s_p * (W2 - MONT - 0.02), s_p * (W2 + 0.05)))
        box(u_p0, u_p1, hb - 0.07, hb + 0.005, AV, AV + 0.085)
    # Console centrale moulurée sous le meneau (profil en doucine vu de côté, trapèze galbé vu de face)
    box(-0.12 * k, 0.12 * k, hb - 0.04, hb + 0.002, AV, AV + 0.09)
    n_cons = 10
    for idx_c in range(n_cons):
        t0, t1 = idx_c / n_cons, (idx_c + 1) / n_cons
        y0_c = hb - 0.04 - 0.28 * k * t0
        y1_c = hb - 0.04 - 0.28 * k * t1
        w0_c = (0.105 - 0.045 * (t0 ** 1.4)) * k
        w1_c = (0.105 - 0.045 * (t1 ** 1.4)) * k
        n_ext = AV + (0.085 - 0.055 * (0.5 - 0.5 * math.cos(math.pi * (t0 + t1) / 2))) * k
        lame([(-w0_c, y0_c), (w0_c, y0_c), (w1_c, y1_c), (-w1_c, y1_c)], AV - 0.02, n_ext)
    # Petit culot / bague au bas de la console (y = hb - 0.34)
    box(-0.075 * k, 0.075 * k, hb - 0.345 * k, hb - 0.315 * k, AV - 0.01, AV + 0.05 * k)
    box(-0.060 * k, 0.060 * k, hb - 0.370 * k, hb - 0.345 * k, AV - 0.01, AV + 0.035 * k)
    # Accolade à deux volutes enroulées (couronnement de la fenêtre du 1er étage sous la console, lucarne-face.jpg)
    y_acc = hb - 0.52 * k
    for s_a in (-1, 1):
        pts_acc = []
        for i_a in range(15):
            ta = i_a / 14.0
            ua = s_a * (0.01 + 0.24 * k * ta)
            ha = y_acc + 0.15 * k * ((1.0 - ta) ** 1.8) - 0.02 * k * math.sin(math.pi * ta)
            pts_acc.append((ua, ha))
        pts_acc_b = [(u_a, h_a - 0.038 * k) for u_a, h_a in reversed(pts_acc)]
        lame(pts_acc + pts_acc_b, AV - 0.01, AV + 0.045 * k)
        # Volute enroulée à chaque extrémité de l'accolade
        if hasattr(pierre, 'revolution'):
            pierre.revolution(x + ux * (s_a * 0.21 * k) + nx * (AV + 0.02), z + uz * (s_a * 0.21 * k) + nz * (AV + 0.02),
                              base + y_acc + 0.035 * k, [(0.00, 0.032 * k), (0.022 * k, 0.030 * k), (0.040 * k, 0.018 * k), (0.042 * k, 0.0)],
                              cotes=14, ux=ux, uz=uz, nx=nx, nz=nz, axe='N')

    # 2. Pilastres de 0,25 m à assises de pierre, chanfrein intérieur et chapiteau mouluré
    for s in (-1, 1):
        u0, u1 = sorted((s * (W2 - MONT), s * W2))
        box(u0, u1, hb, T + 0.09 * k, AR, AV + 0.03)
        # Base prismatique et moulure basse du pilastre
        box(u0 - 0.015, u1 + 0.015, hb, hb + 0.09 * k, AR, AV + 0.05)
        # Chanfrein / listel intérieur le long de la baie avec congé prismatique en bas
        ui = s * (l / 2 + 0.022)
        box(ui - 0.022, ui + 0.022, hb + 0.12 * k, ht, AR + 0.04, AV + 0.015)
        box(ui - 0.026, ui + 0.026, hb, hb + 0.12 * k, AR + 0.04, AV + 0.028)
        # Joints d'assises horizontaux sur les pilastres (tous les 35 cm comme sur lucarne-face.jpg)
        for y_j in (0.45, 0.80, 1.15, 1.50, 1.85, 2.15):
            if hb + 0.08 < y_j * k < T:
                box(u0 - 0.002, u1 + 0.002, y_j * k - 0.004, y_j * k + 0.004, AV + 0.026, AV + 0.033, lot=vitre)
        # Corniche / chapiteau au sommet du pilastre (y = T + 0.09)
        box(u0 - 0.025, u1 + 0.025, T + 0.06 * k, T + 0.10 * k, AR - 0.01, AV + 0.06)
        box(u0 - 0.035, u1 + 0.035, T + 0.10 * k, T + 0.14 * k, AR - 0.02, AV + 0.075)

    # 3. Entablement au-dessus de la baie : linteau mouluré et corniche (de ht = 2,03 à T = 2,21 m)
    box(-l / 2 - 0.02, l / 2 + 0.02, ht, ht + 0.11 * k, AR, AV + 0.015)
    box(-l / 2 - 0.03, l / 2 + 0.03, ht, ht + 0.035 * k, AV, AV + 0.045)
    box(-l / 2 - 0.04, l / 2 + 0.04, T - 0.07 * k, T - 0.035 * k, AR, AV + 0.045)
    box(-l / 2 - 0.05, l / 2 + 0.05, T - 0.035 * k, T, AR, AV + 0.075)

    # 4. Gâble triangulaire à départ incurvé (hauteur HG = 1,06 m sur lucarne-face.jpg : de y = 2,21 à 3,27 m)
    w0 = l / 2 + 0.01                             # 0,69 m : s'appuie exactement entre les deux pilastres
    HG = 1.06 * k                                 # cote exacte du plan 2D validé (1,06 m)
    u_top = 0.065 * k                             # demi-largeur du col sous le fleuron (y = T + HG)

    def rampant_2d(t):
        # Exactement la courbe du plan 2D : départ incurvé (t = 0..0.28) puis rampant droit jusqu'au sommet (t = 0.28..1.0)
        if t <= 0.28:
            s_t = t / 0.28
            p0, p1, p2 = (w0, 0.08 * k), (w0 - 0.14 * k, 0.09 * k), (w0 - 0.24 * k, 0.26 * k)
            return ((1 - s_t)**2 * p0[0] + 2 * (1 - s_t) * s_t * p1[0] + s_t**2 * p2[0],
                    (1 - s_t)**2 * p0[1] + 2 * (1 - s_t) * s_t * p1[1] + s_t**2 * p2[1])
        else:
            s_t = (t - 0.28) / 0.72
            return ((w0 - 0.24 * k) * (1 - s_t) + u_top * s_t, (0.26 * k) * (1 - s_t) + HG * s_t)

    N = 28
    demi = [(w0, 0.0)] + [rampant_2d(i / N) for i in range(N + 1)]
    contour = [(-w0, 0.0)] + demi + [(-u, hh) for u, hh in reversed(demi[:-1])]
    lame(contour, AR + 0.02, AV, T)

    # Double bordure moulurée le long des rampants (largeur 11 cm + listel extérieur 4,5 cm)
    for larg_b, n1 in ((0.115 * k, AV + 0.035), (0.048 * k, AV + 0.062)):
        ext, inte = [], []
        pts_r = demi[1:]
        for i in range(len(pts_r)):
            u, hh = pts_r[i]
            ua, ha = pts_r[max(0, i - 1)]
            ub, hb_ = pts_r[min(len(pts_r) - 1, i + 1)]
            du, dh = ub - ua, hb_ - ha
            lg = math.hypot(du, dh) or 1.0
            ext.append((u, hh))
            inte.append((u - (dh / lg) * larg_b, max(0.0, hh + (du / lg) * larg_b)))
        for s in (-1, 1):
            pts = [(s * u, hh) for u, hh in ext] + [(s * u, hh) for u, hh in reversed(inte)]
            if s < 0:
                pts.reverse()
            lame(pts, AV, n1, T)

    # 3 crochets feuillagés recourbés en volute par rampant (dessinés exactement selon la silhouette 2D de lucarne-face.jpg)
    def crochet_feuille_2d(u_base, h_base, s_dir, sc=1.0):
        P_c = lambda du, dh: (u_base + s_dir * du * sc, h_base + dh * sc)
        poly_ext = [
            P_c(-0.015, -0.010), P_c(0.035, 0.010), P_c(0.085, 0.038), P_c(0.115, 0.078),
            P_c(0.118, 0.118), P_c(0.095, 0.148), P_c(0.062, 0.152), P_c(0.042, 0.132),
            P_c(0.052, 0.112), P_c(0.025, 0.118), P_c(-0.035, 0.105)
        ]
        poly_nerv = [
            P_c(-0.005, 0.005), P_c(0.048, 0.030), P_c(0.088, 0.072), P_c(0.092, 0.112),
            P_c(0.068, 0.130), P_c(0.032, 0.102), P_c(-0.020, 0.092)
        ]
        if s_dir < 0:
            poly_ext.reverse()
            poly_nerv.reverse()
        lame(poly_ext, AV - 0.04, AV + 0.040, T)
        lame(poly_nerv, AV - 0.01, AV + 0.060, T)

    for u_c, h_c in ((0.44 * k, 0.24 * k), (0.30 * k, 0.52 * k), (0.16 * k, 0.80 * k)):
        for s in (-1, 1):
            crochet_feuille_2d(s * u_c, h_c, s, sc=1.05 * k)

    # Écusson à pointe en accolade sur console moulurée au centre du tympan (lucarne-face.jpg)
    # Console sous l'écusson (de y = T à T + 0.18)
    lame([(-0.05 * k, 0.0), (0.05 * k, 0.0), (0.11 * k, 0.11 * k), (-0.11 * k, 0.11 * k)], AV, AV + 0.05 * k, T)
    box(-0.15 * k, 0.15 * k, T + 0.11 * k, T + 0.14 * k, AV, AV + 0.07 * k)
    box(-0.17 * k, 0.17 * k, T + 0.14 * k, T + 0.175 * k, AV, AV + 0.085 * k)
    # Corps de l'écusson (largeur 0,28 m, hauteur 0,45 m, bas en accolade douce)
    we, e0, e1 = 0.14 * k, 0.18 * k, 0.63 * k
    pts_ecu = [
        (-we, e1), (-we, e0 + 0.08 * k), (-we * 0.7, e0 + 0.025 * k), (0.0, e0 - 0.01 * k),
        (we * 0.7, e0 + 0.025 * k), (we, e0 + 0.08 * k), (we, e1)
    ]
    lame(pts_ecu, AV, AV + 0.045 * k, T)
    pts_ecu_in = [(u_e * 0.84, e0 + 0.03 * k + (h_e - e0) * 0.86) for u_e, h_e in pts_ecu]
    lame(pts_ecu_in, AV + 0.045 * k, AV + 0.058 * k, T)

    # 5. Grand fleuron au sommet (0,77 m de haut : de T + HG = 3,27 m à 4,04 m sur lucarne-face.jpg)
    H_FL0 = T + HG
    # Collet / tige basse (0,21 m) + 2 petits crochets latéraux bas
    box(-0.065 * k, 0.065 * k, H_FL0 - 0.02, H_FL0 + 0.21 * k, AR * 0.45, AV + 0.03)
    for s in (-1, 1):
        crochet_feuille_2d(s * 0.055 * k, HG + 0.01 * k, s, sc=0.78 * k)
    # Bague moulurée saillante (à H_FL0 + 0,21 m, largeur 0,22 m)
    box(-0.105 * k, 0.105 * k, H_FL0 + 0.19 * k, H_FL0 + 0.22 * k, AR * 0.45 - 0.02, AV + 0.055)
    box(-0.125 * k, 0.125 * k, H_FL0 + 0.22 * k, H_FL0 + 0.26 * k, AR * 0.45 - 0.03, AV + 0.075)
    box(-0.095 * k, 0.095 * k, H_FL0 + 0.26 * k, H_FL0 + 0.285 * k, AR * 0.45 - 0.01, AV + 0.045)
    # Couronne / bouquet de 4 feuilles en losange (de +0,28 m à +0,62 m, largeur 0,34 m) + pointe pyramidale (+0,62 à +0,77 m)
    nc_fl = (AR * 0.45 + AV + 0.03) / 2
    profil_losange = [
        (0.00, 0.065 * k),
        (0.06 * k, 0.125 * k),
        (0.14 * k, 0.175 * k),     # grand diamètre du bouquet en losange (largeur 0,35 m)
        (0.22 * k, 0.130 * k),
        (0.29 * k, 0.075 * k),
        (0.34 * k, 0.045 * k),     # col sous la pointe
        (0.49 * k, 0.000),         # sommet aigu à +0,77 m
    ]
    anneaux_fl = []
    cotes_fl = 16
    for dh_f, r_f in profil_losange:
        alt_f = H_FL0 + 0.28 * k + dh_f
        if r_f <= 1e-4:
            anneaux_fl.append([pierre.bm.verts.new(P(0.0, nc_fl, alt_f))])
        else:
            ring_f = []
            for j in range(cotes_fl):
                an = 2 * math.pi * j / cotes_fl
                # 4 côtes / lobes foliacés marqués (face, arrière, gauche, droite)
                lobe4 = 1.0 + 0.22 * math.cos(4 * an)
                ru = r_f * lobe4 * math.cos(an)
                rn = r_f * lobe4 * math.sin(an) * 0.85
                ring_f.append(pierre.bm.verts.new(P(ru, nc_fl + rn, alt_f)))
            anneaux_fl.append(ring_f)
    for i in range(len(anneaux_fl) - 1):
        r1, r2 = anneaux_fl[i], anneaux_fl[i + 1]
        if len(r2) == 1:
            for j in range(cotes_fl):
                pierre.bm.faces.new((r1[j], r1[(j + 1) % cotes_fl], r2[0]))
        else:
            for j in range(cotes_fl):
                jn = (j + 1) % cotes_fl
                pierre.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))

    # 6. Petits pinacles gothiques sur les pilastres (hauteur 0,29 m au-dessus de T+0,09 : dé, pignonnet en accolade, flèche à crochets)
    for s in (-1, 1):
        up = s * (W2 - MONT / 2)
        nc = (AR + AV) / 2 + 0.02
        h_p0 = T + 0.14 * k
        # Fût carré à pignonnet en accolade sur les faces avant et latérales
        box(up - 0.095 * k, up + 0.095 * k, h_p0, h_p0 + 0.12 * k, nc - 0.095 * k, nc + 0.095 * k)
        lame([(up - 0.105 * k, h_p0), (up + 0.105 * k, h_p0), (up + 0.105 * k, h_p0 + 0.04 * k),
              (up, h_p0 + 0.14 * k), (up - 0.105 * k, h_p0 + 0.04 * k)], nc + 0.08 * k, nc + 0.115 * k)
        # Flèche pyramidale octogonale avec 2 paires de petits crochets latéraux et bouton sommital
        pyramide(pierre, P, up, nc, h_p0 + 0.10 * k, 0.082 * k, 0.19 * k)
        for dh_cr, w_cr in ((0.13 * k, 0.115 * k), (0.19 * k, 0.092 * k)):
            box(up - w_cr, up + w_cr, h_p0 + dh_cr, h_p0 + dh_cr + 0.028 * k, nc - 0.04 * k, nc + 0.06 * k)
        pierre.sphere(*P(up, nc, h_p0 + 0.295 * k), 0.032 * k, subdiv=2)

    # 7. Croisée de pierre chanfreinée et menuiseries blanches bien visibles
    fenetre_lucarne(x - nx * 0.14, z - nz * 0.14, base + A + h / 2, l, h, ux, uz, nx, nz, l >= 1.0)

    # 8. Petit toit d'ardoise à deux pans, faîtière en zinc strictement horizontale (0°, à +0,47 m au-dessus de T) et jouées
    tg = math.tan(math.radians(pente))
    G = gout - base                                  # égout du grand toit au nu du mur (0,22 m sur lucarne-profil.jpg)
    HR = T + 0.47 * k                                # faîtage horizontal à +0,47 m au-dessus de l'égout de la lucarne (cote 2D)
    d_e = max(0.4, (T - G) / tg)                     # profondeur où le grand toit atteint l'égout de la lucarne
    d_r = max(d_e + 0.1, (HR - G) / tg)              # profondeur où le grand toit atteint le faîtage horizontal
    f = AR + 0.02
    for s in (-1, 1):
        ardoise.face([P(0.0, f, HR), P(s * W2, f, T), P(s * W2, -d_e, T), P(0.0, -d_r, HR)][::s])
        # Bandeau de rive en pierre sous l'égout de la jouée (lucarne-profil.jpg)
        box(s * (W2 - 0.04), s * (W2 + 0.01), T - 0.06 * k, T, -d_e, f)
        hj = G + (-f) * tg
        if hj < T - 0.06 * k:
            uj = s * (W2 - 0.015)
            ardoise.face([P(uj, f, hj), P(uj, f, T - 0.06 * k), P(uj, -d_e, T - 0.06 * k)][::s])
    # Faîtière horizontale en zinc (0°)
    zinc.boite(*P(0.0, (f - d_r) / 2, HR + 0.02), 0.07, 0.05, d_r + f, ux, uz)


def lucarne_octogonale(x, z, base, l, h, ux, uz, nx, nz, allege=None):
    """Lucarne passante de la tour octogonale (recalée le 19 nov. 2026 sur les photos
    2026-hugues-octogonale-machicoulis-detail, pavillon-sud-gargouille et drone-toits-sud-octogonale-2,
    et sur la planche 2D lucarne_octogonale.jpg) :
    - Lucarne passante au nu de la face sud, interrompant la couronne de mâchicoulis (allège prolongée vers le bas).
    - Baie étroite (0,72 x 1,30 m) sans traverse de pierre, menuiserie blanche à 2x4 carreaux bien ajourés.
    - Piédroits plats (0,23 m) coiffés de deux petits amortissements d'angle arrondis bas (+0,45 m).
    - Gâble en accolade douce (+0,74 m) à tympan lisse, bordure moulurée saillante et 1 paire de crochets
      arrondis en ronde-bosse 3D (fleur_crochet_3d).
    - Amortissement sommital trapu en gland/fleuron arrondi à 4 côtes (+0,42 m, total +1,16 m au-dessus de la baie).
    - Petit toit d'ardoise à 2 pans courts à faîtage horizontal (0°) encastré par deux noues dans la flèche."""
    ALLEGE = 0.05 if allege is None else allege
    MONT = 0.23
    large = l + 2 * MONT                       # 0,72 + 2*0,23 = 1,18 m (calé sur photo)
    z_seuil = base + ALLEGE                    # seuil au niveau du haut de la corniche des mâchicoulis
    z_baie_top = z_seuil + h                   # haut de la baie vitrée

    # 1. Allège passante (descend de 0,62 m sous le seuil en léger ressaut +0,015 m sur l'enduit) + appui mouluré
    h_pass = 0.62
    pierre.boite(x - nx * 0.115, z - nz * 0.115, z_seuil - h_pass / 2, large, h_pass, 0.26, ux, uz)
    pierre.boite(x - nx * 0.06, z - nz * 0.06, z_seuil - 0.025, large + 0.06, 0.05, 0.34, ux, uz)

    # 2. Piédroits plats (montent jusqu'au départ des petits amortissements d'angle à +0,26 m au-dessus de la baie)
    h_pied_sup = 0.26
    for s in (-1, 1):
        px = x + ux * s * (large / 2 - MONT / 2) - nx * 0.13
        pz = z + uz * s * (large / 2 - MONT / 2) - nz * 0.13
        pierre.boite(px, pz, z_seuil + (h + h_pied_sup) / 2, MONT, h + h_pied_sup, 0.26, ux, uz)
        # Tablette / chapiteau bas au sommet du piédroit
        pierre.boite(px + nx * 0.03, pz + nz * 0.03, z_baie_top + h_pied_sup + 0.02, MONT + 0.05, 0.045, 0.32, ux, uz)

        # Petit amortissement d'angle arrondi en ronde-bosse 3D (sommet à +0,45 m au-dessus de la baie)
        cx = x + ux * s * (large / 2 - MONT / 2) - nx * 0.09
        cz = z + uz * s * (large / 2 - MONT / 2) - nz * 0.09
        z_am = z_baie_top + h_pied_sup + 0.042
        if hasattr(pierre, 'revolution'):
            profil_am_octo = [
                (0.075, 0.000),
                (0.088, 0.035),
                (0.092, 0.075),
                (0.074, 0.115),
                (0.042, 0.145),
                (0.005, 0.165),
            ]
            pierre.revolution(cx, cz, z_am, profil_am_octo, cotes=16, ux=ux, uz=uz)
        else:
            pierre.cone(cx, cz, z_am, z_am + 0.165, 0.085, 0.01, 10)

    # 3. Linteau droit chanfreiné au-dessus de la baie
    pierre.boite(x - nx * 0.13, z - nz * 0.13, z_baie_top + 0.045, l + 0.04, 0.09, 0.26, ux, uz)

    # 4. Baie vitrée et menuiserie blanche 2 x 4 carreaux (sans traverse de pierre, 8 carreaux ajourés)
    alt_fen = z_seuil + h / 2
    vitre.boite(x - nx * 0.18, z - nz * 0.18, alt_fen, l - 0.02, h - 0.02, 0.02, ux, uz)
    # Cadre périphérique fin (haut, bas, gauche, droite) + montant vertical central
    ep_cadre = 0.035
    blanc.boite(x - nx * 0.15, z - nz * 0.15, z_seuil + ep_cadre / 2, l, ep_cadre, 0.035, ux, uz)
    blanc.boite(x - nx * 0.15, z - nz * 0.15, z_baie_top - ep_cadre / 2, l, ep_cadre, 0.035, ux, uz)
    for s_v in (-1, 1):
        blanc.boite(x + ux * s_v * (l / 2 - ep_cadre / 2) - nx * 0.15,
                    z + uz * s_v * (l / 2 - ep_cadre / 2) - nz * 0.15,
                    alt_fen, ep_cadre, h, 0.035, ux, uz)
    blanc.boite(x - nx * 0.15, z - nz * 0.15, alt_fen, 0.032, h, 0.035, ux, uz)
    # 3 petits bois horizontaux divisant la hauteur en 4 rangs égaux (2 x 4 carreaux)
    for k_r in (1, 2, 3):
        z_pb = z_seuil + h * (k_r / 4.0)
        blanc.boite(x - nx * 0.155, z - nz * 0.155, z_pb, l - 0.04, 0.018, 0.025, ux, uz)

    # 5. Gâble en accolade douce (+0,74 m au-dessus de la baie) à tympan lisse et bordure moulurée
    z_g0 = z_baie_top + 0.08
    ht_fronton = 0.66                          # 0,08 + 0,66 = +0,74 m au-dessus du haut de la baie
    w0 = large / 2 - 0.04
    u_apex = 0.045
    P0 = (w0, 0.0)
    P1 = (w0 * 0.88, ht_fronton * 0.14)
    P2 = (w0 * 0.30, ht_fronton * 0.48)
    P3 = (u_apex, ht_fronton)

    def bezier(p0, p1, p2, p3, t):
        return (
            (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0],
            (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1],
        )

    N_PTS = 24
    demi = [bezier(P0, P1, P2, P3, i / float(N_PTS)) for i in range(N_PTS + 1)]
    pts_accolade = [(-w0, 0)] + demi + [(-u_, h_) for u_, h_ in reversed(demi)][:-1]

    # Tympan plein lisse (épaisseur 26 cm : -0,26..0,00 m)
    pierre.lames(pts_accolade, (-0.26, 0.0), x, z, z_g0, ux, uz, nx, nz)

    # Bordure moulurée saillante le long de l'accolade (+0,045 m en avant)
    for k_b in range(len(demi) - 1):
        u1, h1 = demi[k_b]
        u2, h2 = demi[k_b + 1]
        for s in (-1, 1):
            pierre.lames(
                [(s * u1, h1), (s * u2, h2), (s * (u2 - 0.055 * s), max(0.0, h2 - 0.032)),
                 (s * (u1 - 0.055 * s), max(0.0, h1 - 0.032))],
                (0.0, 0.045), x, z, z_g0, ux, uz, nx, nz,
            )

    # 1 paire de crochets/fleurs arrondis en vraie ronde-bosse 3D à mi-pente du gâble
    p_c = bezier(P0, P1, P2, P3, 0.56)
    p_cn = bezier(P0, P1, P2, P3, 0.62)
    du_c, dh_c = p_cn[0] - p_c[0], p_cn[1] - p_c[1]
    for s in (-1, 1):
        fleur_crochet_3d(pierre, x, z, z_g0, s * p_c[0], p_c[1],
                         s * du_c, dh_c, ux, uz, nx, nz, n_centre=-0.09, scale=0.78)

    # 6. Amortissement sommital trapu en boule/gland arrondi à 4 côtes (+0,42 m, total +1,16 m au-dessus de la baie)
    z_ped = z_g0 + ht_fronton
    fx = x - nx * 0.10
    fz = z - nz * 0.10
    pierre.boite(fx, fz, z_ped - 0.01, 0.16, 0.04, 0.24, ux, uz)
    pierre.boite(fx, fz, z_ped + 0.02, 0.20, 0.03, 0.26, ux, uz)
    z_fl = z_ped + 0.035
    if hasattr(pierre, 'revolution'):
        profil_fleuron_octo = [
            (0.068, 0.00),
            (0.048, 0.045),
            (0.088, 0.105),
            (0.108, 0.180),
            (0.096, 0.255),
            (0.062, 0.320),
            (0.025, 0.365),
            (0.004, 0.385),
        ]
        pierre.revolution(fx, fz, z_fl, profil_fleuron_octo, cotes=20, ux=ux, uz=uz)
        for ang_p in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
            ca_p, sa_p = math.cos(ang_p), math.sin(ang_p)
            px_p = fx + (ux * ca_p + nx * sa_p) * 0.072
            pz_p = fz + (uz * ca_p + nz * sa_p) * 0.072
            pierre.revolution(px_p, pz_p, z_fl + 0.06, [
                (0.004, 0.00), (0.034, 0.05), (0.042, 0.12), (0.028, 0.20), (0.004, 0.26),
            ], cotes=10, ux=ux, uz=uz)
    else:
        pierre.cone(fx, fz, z_fl, z_fl + 0.385, 0.10, 0.01, 12)

    # 7. Petit toit d'ardoise à 2 pans courts, faîtage strictement horizontal (0°) encastré dans la flèche octogonale
    prof_toit = 1.55
    z_eaves = z_baie_top + 0.10
    z_ridge = z_baie_top + 0.56
    w_eaves = large / 2 - 0.02
    h_jouee = z_eaves - z_seuil
    for s in (-1, 1):
        ardoise.boite(x + ux * s * (large / 2 - 0.03) - nx * (0.25 + prof_toit / 2),
                      z + uz * s * (large / 2 - 0.03) - nz * (0.25 + prof_toit / 2),
                      z_seuil + h_jouee / 2, 0.04, h_jouee, prof_toit, ux, uz)
    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge),
        (x - ux * w_eaves - nx * (0.25 + prof_toit), z - uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - ux * w_eaves - nx * 0.25, z - uz * w_eaves - nz * 0.25, z_eaves),
    ])
    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x + ux * w_eaves - nx * 0.25, z + uz * w_eaves - nz * 0.25, z_eaves),
        (x + ux * w_eaves - nx * (0.25 + prof_toit), z + uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge),
    ])
    zinc.boite(x - nx * (0.25 + prof_toit / 2), z - nz * (0.25 + prof_toit / 2),
               z_ridge + 0.015, 0.06, 0.03, prof_toit, ux, uz)


def _menuiserie_2x4(x, z, z_seuil, l, h, ux, uz, nx, nz):
    """Baie vitrée étroite à menuiserie blanche 2 x 4 carreaux (sans traverse de pierre) :
    utilisée par les lucarnes sud étroites (épaulée, pignon à crochets, tour d'escalier)."""
    alt_fen = z_seuil + h / 2
    vitre.boite(x - nx * 0.18, z - nz * 0.18, alt_fen, l - 0.02, h - 0.02, 0.02, ux, uz)
    ep = 0.035
    blanc.boite(x - nx * 0.15, z - nz * 0.15, z_seuil + ep / 2, l, ep, 0.035, ux, uz)
    blanc.boite(x - nx * 0.15, z - nz * 0.15, z_seuil + h - ep / 2, l, ep, 0.035, ux, uz)
    for s_v in (-1, 1):
        blanc.boite(x + ux * s_v * (l / 2 - ep / 2) - nx * 0.15,
                    z + uz * s_v * (l / 2 - ep / 2) - nz * 0.15,
                    alt_fen, ep, h, 0.035, ux, uz)
    blanc.boite(x - nx * 0.15, z - nz * 0.15, alt_fen, 0.032, h, 0.035, ux, uz)
    for k_r in (1, 2, 3):
        blanc.boite(x - nx * 0.155, z - nz * 0.155, z_seuil + h * (k_r / 4.0), l - 0.04, 0.018, 0.025, ux, uz)


def lucarne_sud(x, z, base, l, h, ux, uz, nx, nz, style):
    """Lucarnes de la façade sud recalées le 19 nov. 2026 sur les vues drone (2026-hugues-drone-toits-sud-1
    et -octogonale-2) et photos au sol (sud-escalier-tourelle-octogonale, sud-vue-ensemble-hiver) :
    - style='epaule' : fronton carré plat à deux épaulements débordants et tympan triangulaire en creux, baie 2x4.
    - style='redents_vitre' : deux épaulements carrés débordants + pignon triangulaire aigu à 4 paires de crochets
      arrondis en ronde-bosse 3D (fleur_crochet_3d) + petit fleuron court, baie 2x4 (corps ouest droit & escalier).
    - style='gothique' : grande lucarne passante à croisée de pierre, allège avec console sous meneau, 2 petits
      amortissements d'angle bas arrondis (sans aiguilles pointues), gâble en accolade à 3 paires de fleurs/crochets
      arrondis en 3D et grand fleuron floral à 4 pétales."""
    ALLEGE = 0.55 if style == 'gothique' else 0.30
    MONT = 0.25 if style == 'gothique' else 0.24
    large = l + 2 * MONT
    z_seuil = base + ALLEGE
    z_baie_top = z_seuil + h

    # 1. Allège + appui mouluré (+ console sous meneau pour la grande gothique)
    pierre.boite(x - nx * 0.12, z - nz * 0.12, base + ALLEGE / 2, large, ALLEGE, 0.26, ux, uz)
    pierre.boite(x - nx * 0.06, z - nz * 0.06, z_seuil - 0.025, large + 0.08, 0.05, 0.36, ux, uz)
    if style == 'gothique':
        pierre.boite(x - nx * 0.05, z - nz * 0.05, z_seuil - 0.18, 0.22, 0.24, 0.22, ux, uz)
        if hasattr(pierre, 'revolution'):
            pierre.revolution(x + nx * 0.02, z + nz * 0.02, z_seuil - 0.03, profil_cul_de_lampe, cotes=16, ux=ux, uz=uz)

    # 2. Piédroits et linteau
    h_pied_sup = 0.18 if style == 'gothique' else 0.14
    for s in (-1, 1):
        px = x + ux * s * (large / 2 - MONT / 2) - nx * 0.12
        pz = z + uz * s * (large / 2 - MONT / 2) - nz * 0.12
        pierre.boite(px, pz, z_seuil + (h + h_pied_sup) / 2, MONT, h + h_pied_sup, 0.28, ux, uz)
    pierre.boite(x - nx * 0.12, z - nz * 0.12, z_baie_top + h_pied_sup / 2, l + 0.06, h_pied_sup, 0.28, ux, uz)
    top = z_baie_top + h_pied_sup

    # 3. Menuiserie vitrée
    if style == 'gothique':
        fenetre_lucarne(x - nx * 0.18, z - nz * 0.18, z_seuil + h / 2, l, h, ux, uz, nx, nz, True)
    else:
        _menuiserie_2x4(x, z, z_seuil, l, h, ux, uz, nx, nz)

    # 4. Couronnement selon le style (calé sur photos drone + sol)
    if style == 'epaule':
        # Fronton carré plat à deux épaulements débordants (sans vase) + tympan triangulaire en léger retrait
        w_ep = large / 2 + 0.12
        w_cen = large / 2 * 0.64
        h_ep = 0.42
        h_cen = 0.88
        pts = [(-w_ep, 0), (w_ep, 0), (w_ep, h_ep), (w_cen, h_ep), (w_cen, h_cen),
               (-w_cen, h_cen), (-w_cen, h_ep), (-w_ep, h_ep)]
        pierre.lames(pts, (-0.26, 0.02), x, z, top, ux, uz, nx, nz)
        # Bordures saillantes encadrant un tympan triangulaire en creux (+0,045 m)
        pierre.lames([(-w_ep, 0), (-w_cen, 0), (-w_cen, h_ep), (-w_ep, h_ep)], (0.02, 0.045), x, z, top, ux, uz, nx, nz)
        pierre.lames([(w_cen, 0), (w_ep, 0), (w_ep, h_ep), (w_cen, h_ep)], (0.02, 0.045), x, z, top, ux, uz, nx, nz)
        pierre.lames([(-w_cen, h_cen - 0.07), (w_cen, h_cen - 0.07), (w_cen, h_cen), (-w_cen, h_cen)],
                     (0.02, 0.05), x, z, top, ux, uz, nx, nz)
        # Encadrement triangulaire en léger relief sur le massif carré
        for s in (-1, 1):
            pierre.lames([(s * w_cen, 0.04), (s * (w_cen - 0.08), 0.04), (0.0, h_cen - 0.14), (0.0, h_cen - 0.06)],
                         (0.02, 0.045), x, z, top, ux, uz, nx, nz)
        ht_fronton = h_cen
    elif style == 'redents_vitre':
        # Deux épaulements carrés débordants + pignon triangulaire aigu à 4 paires de crochets arrondis 3D
        w_ep = large / 2 + 0.12
        w_g = large / 2 * 0.78
        h_ep = 0.34
        ht_fronton = 1.08
        # Blocs d'épaulements latéraux carrés
        for s in (-1, 1):
            pierre.boite(x + ux * s * (w_ep - 0.14) - nx * 0.12, z + uz * s * (w_ep - 0.14) - nz * 0.12,
                         top + h_ep / 2, 0.28, h_ep, 0.28, ux, uz)
        # Tympan triangulaire aigu plein (-0,26..0,00 m) + bordure moulurée saillante (+0,045 m)
        pierre.lames([(-w_g, 0.0), (w_g, 0.0), (0.0, ht_fronton)], (-0.26, 0.0), x, z, top, ux, uz, nx, nz)
        for s in (-1, 1):
            pierre.lames([(s * w_g, 0.0), (s * (w_g - 0.08), 0.0), (0.0, ht_fronton - 0.09), (0.0, ht_fronton)],
                         (0.0, 0.045), x, z, top, ux, uz, nx, nz)
        # 4 paires de petits crochets/fleurs arrondis en ronde-bosse 3D le long des rampants droits
        for t_c in (0.28, 0.48, 0.68, 0.85):
            u_c = w_g * (1.0 - t_c)
            h_c = ht_fronton * t_c
            for s in (-1, 1):
                fleur_crochet_3d(pierre, x, z, top, s * u_c, h_c, -s * w_g, ht_fronton,
                                 ux, uz, nx, nz, n_centre=-0.09, scale=0.62)
        # Petit fleuron / bourgeon court au sommet du pignon
        fx, fz = x - nx * 0.10, z - nz * 0.10
        if hasattr(pierre, 'revolution'):
            pierre.revolution(fx, fz, top + ht_fronton - 0.02, [
                (0.055, 0.00), (0.042, 0.04), (0.072, 0.10), (0.062, 0.17), (0.025, 0.23), (0.004, 0.26)
            ], cotes=16, ux=ux, uz=uz)
    else:
        # Grande lucarne gothique sud (entre tourelle brique et tour octogonale) :
        # Gâble en accolade à bordure moulurée, 3 paires de fleurs/crochets arrondis 3D,
        # 2 petits amortissements d'angle bas arrondis (sans aiguilles pointues), grand fleuron floral à 4 pétales
        w0 = large / 2 - 0.04
        ht_fronton = large * 0.68
        u_apex = 0.05
        P0_g = (w0, 0.0)
        P1_g = (w0 * 0.90, ht_fronton * 0.16)
        P2_g = (w0 * 0.28, ht_fronton * 0.46)
        P3_g = (u_apex, ht_fronton)

        def bezier(p0, p1, p2, p3, t):
            return (
                (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0],
                (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1],
            )

        N_G = 24
        demi_g = [bezier(P0_g, P1_g, P2_g, P3_g, i / float(N_G)) for i in range(N_G + 1)]
        pts_goth = [(-w0, 0)] + demi_g + [(-u_, h_) for u_, h_ in reversed(demi_g)][:-1]

        # Tympan plein (-0,26..0,00 m) + bordure moulurée saillante (+0,045 m)
        pierre.lames(pts_goth, (-0.26, 0.0), x, z, top, ux, uz, nx, nz)
        for k_b in range(len(demi_g) - 1):
            u1, h1 = demi_g[k_b]
            u2, h2 = demi_g[k_b + 1]
            for s in (-1, 1):
                pierre.lames(
                    [(s * u1, h1), (s * u2, h2), (s * (u2 - 0.055 * s), max(0.0, h2 - 0.032)),
                     (s * (u1 - 0.055 * s), max(0.0, h1 - 0.032))],
                    (0.0, 0.045), x, z, top, ux, uz, nx, nz,
                )

        # 3 paires de fleurs/crochets arrondis en vraie ronde-bosse 3D (centrés sur l'épaisseur du rampant)
        for t_c, sc_c in ((0.30, 0.95), (0.56, 1.02), (0.80, 0.90)):
            p_c = bezier(P0_g, P1_g, P2_g, P3_g, t_c)
            p_cn = bezier(P0_g, P1_g, P2_g, P3_g, min(1.0, t_c + 0.05))
            du, dh = p_cn[0] - p_c[0], p_cn[1] - p_c[1]
            for s in (-1, 1):
                fleur_crochet_3d(pierre, x, z, top, s * p_c[0], p_c[1], s * du, dh,
                                 ux, uz, nx, nz, n_centre=-0.09, scale=sc_c)

        # 2 petits amortissements d'angle bas arrondis (sur les piédroits, pas de grandes aiguilles pointues)
        for s in (-1, 1):
            px = x + ux * s * (large / 2 - MONT / 2) - nx * 0.10
            pz = z + uz * s * (large / 2 - MONT / 2) - nz * 0.10
            pierre.boite(px, pz, top + 0.08, MONT, 0.16, 0.26, ux, uz)
            pierre.boite(px, pz, top + 0.18, MONT + 0.04, 0.04, 0.30, ux, uz)
            if hasattr(pierre, 'revolution'):
                pierre.revolution(px, pz, top + 0.20, [
                    (0.085, 0.00), (0.095, 0.05), (0.075, 0.11), (0.042, 0.16), (0.005, 0.19)
                ], cotes=16, ux=ux, uz=uz)

        # Grand fleuron floral sommital en ronde-bosse 3D à 4 pétales (calé sur sud-gothique-face.png)
        z_ped = top + ht_fronton
        fx, fz = x - nx * 0.10, z - nz * 0.10
        pierre.boite(fx, fz, z_ped - 0.01, 0.20, 0.06, 0.26, ux, uz)
        pierre.boite(fx, fz, z_ped + 0.03, 0.24, 0.035, 0.28, ux, uz)
        z_fl = z_ped + 0.045
        if hasattr(pierre, 'revolution'):
            pierre.revolution(fx, fz, z_fl, [
                (0.080, 0.00), (0.052, 0.07), (0.098, 0.15), (0.120, 0.24),
                (0.095, 0.33), (0.058, 0.40), (0.085, 0.47), (0.052, 0.57), (0.020, 0.65), (0.004, 0.70),
            ], cotes=20, ux=ux, uz=uz)
            for ang_p in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
                ca_p, sa_p = math.cos(ang_p), math.sin(ang_p)
                pierre.revolution(fx + (ux * ca_p + nx * sa_p) * 0.088, fz + (uz * ca_p + nz * sa_p) * 0.088,
                                  z_fl + 0.10, [(0.005, 0.00), (0.042, 0.06), (0.052, 0.14), (0.038, 0.23), (0.005, 0.31)],
                                  cotes=10, ux=ux, uz=uz)

    # 5. Petit toit d'ardoise à 2 pans, faîtage strictement horizontal (0°) et faîtière en zinc
    prof_toit = 2.10 if style == 'gothique' else 1.75
    z_eaves = top + 0.02
    z_ridge = top + ht_fronton * 0.56
    w_eaves = large / 2 - 0.01
    h_jouee = z_eaves - base
    for s in (-1, 1):
        ardoise.boite(x + ux * s * (large / 2 - 0.03) - nx * (0.25 + prof_toit / 2),
                      z + uz * s * (large / 2 - 0.03) - nz * (0.25 + prof_toit / 2),
                      base + h_jouee / 2, 0.04, h_jouee, prof_toit, ux, uz)
    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge),
        (x - ux * w_eaves - nx * (0.25 + prof_toit), z - uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - ux * w_eaves - nx * 0.25, z - uz * w_eaves - nz * 0.25, z_eaves),
    ])
    ardoise.face([
        (x - nx * 0.25, z - nz * 0.25, z_ridge),
        (x + ux * w_eaves - nx * 0.25, z + uz * w_eaves - nz * 0.25, z_eaves),
        (x + ux * w_eaves - nx * (0.25 + prof_toit), z + uz * w_eaves - nz * (0.25 + prof_toit), z_eaves),
        (x - nx * (0.25 + prof_toit), z - nz * (0.25 + prof_toit), z_ridge),
    ])
    zinc.boite(x - nx * (0.25 + prof_toit / 2), z - nz * (0.25 + prof_toit / 2),
               z_ridge + 0.015, 0.06, 0.03, prof_toit, ux, uz)


def fenetre_lucarne(x, z, alt, l, h, ux, uz, nx, nz, double):
    # Vitre générale en fond
    vitre.boite(x + nx * 0.02, z + nz * 0.02, alt, l, h, 0.02, ux, uz)
    tr = 0.67
    colonnes = [(-l / 4, l / 2), (l / 4, l / 2)] if double else [(0, l)]
    if double:
        # Meneau central de pierre mouluré
        pierre.boite(x + nx * 0.09, z + nz * 0.09, alt, 0.12, h, 0.18, ux, uz)
        # Traverse de pierre moulurée
        ht_tr = alt - h / 2 + h * tr
        pierre.boite(x + nx * 0.09, z + nz * 0.09, ht_tr, l, 0.12, 0.18, ux, uz)
        # Petit bossage carré discret au centre de la croisée
        pierre.boite(x + nx * 0.11, z + nz * 0.11, ht_tr, 0.15, 0.15, 0.22, ux, uz)
        # Petits arrêts discrets aux extrémités intérieures de la traverse contre les piédroits (pas d'oreilles extérieures)
        for s in (-1, 1):
            pierre.boite(x + ux * s * (l / 2 - 0.03) + nx * 0.09, z + uz * s * (l / 2 - 0.03) + nz * 0.09, ht_tr, 0.05, 0.14, 0.18, ux, uz)

    # Petits carreaux : 1x2 sous la traverse (1 barreau horizontal blanc), 1x1 au-dessus (aucun petit bois)
    etages = [(-h / 2, h * tr, 2, False), (-h / 2 + h * tr, h * (1 - tr), 1, False)] if double else [(-h / 2, h, 3, False)]
    for cu, lc in colonnes:
        for b0, hc, rangs, refend_v in etages:
            cz = alt + b0 + hc / 2
            cx, cz0 = x + ux * cu + nx * 0.05, z + uz * cu + nz * 0.05
            m = 0.042
            # Châssis blanc périphérique
            for dx in (-(lc - m) / 2, (lc - m) / 2):
                blanc.boite(cx + ux * dx, cz0 + uz * dx, cz, m, hc, 0.045, ux, uz)
            for sg in (-1, 1):
                blanc.boite(cx, cz0, cz + sg * (hc - m) / 2, lc, m, 0.045, ux, uz)
            # Petits bois intérieurs fins (1x2 sous la traverse)
            for k in range(1, rangs):
                blanc.boite(cx, cz0, cz - hc / 2 + hc * k / rangs, lc, 0.020, 0.025, ux, uz)


def fronton(x, z, haut, l, ux, uz, nx, nz, tympan=False, fleuron=True):
    """Larmier en bâtière au-dessus d'une baie : deux rampants de pierre et un fleuron (ou fronton mouluré à tympan)."""
    if tympan:
        w = l / 2 + 0.20
        hf = 0.42
        # Tympan plat en léger retrait (pas de casquette saillante)
        pierre.lames([(-w + 0.04, 0.02), (w - 0.04, 0.02), (0, hf - 0.03)], (0.0, 0.045), x, z, haut, ux, uz, nx, nz)
        pierre.boite(x + nx * 0.035, z + nz * 0.035, haut + 0.015, 2 * w + 0.04, 0.04, 0.07, ux, uz)
        pierre.lames([(-w - 0.02, 0.015), (0, hf + 0.03), (w + 0.02, 0.015), (w - 0.03, 0.0), (0, hf - 0.03), (-w + 0.03, 0.0)], (0.0, 0.075), x, z, haut, ux, uz, nx, nz)
        # Médaillon central tourné au centre du tympan (calotte douce + anneau mouluré lisses)
        if hasattr(pierre, 'revolution'):
            pierre.revolution(x + nx * 0.045, z + nz * 0.045, haut + hf * 0.35, profil_medaillon_tympan, cotes=24, ux=ux, uz=uz, nx=nx, nz=nz, axe='N')
            for s_ in (-1, 1):
                px_m = x + ux * s_ * (l / 2 + 0.10) + nx * 0.025
                pz_m = z + uz * s_ * (l / 2 + 0.10) + nz * 0.025
                pierre.revolution(px_m, pz_m, haut - 0.25, profil_medaillon_piedroit, cotes=20, ux=ux, uz=uz, nx=nx, nz=nz, axe='N')
        else:
            pierre.boite(x + nx * 0.06, z + nz * 0.06, haut + hf * 0.35, 0.16, 0.16, 0.03, ux, uz)
            for s_ in (-1, 1):
                pierre.boite(x + ux * s_ * (l / 2 + 0.10) + nx * 0.035, z + uz * s_ * (l / 2 + 0.10) + nz * 0.035, haut - 0.25, 0.09, 0.09, 0.02, ux, uz)
    else:
        pts = [(-l / 2 - 0.22, 0), (l / 2 + 0.22, 0), (l / 2 + 0.22, 0.10), (0, 0.52), (-l / 2 - 0.22, 0.10)]
        pierre.lames(pts, (0.0, 0.18), x, z, haut, ux, uz, nx, nz)
    if fleuron:
        pierre.cone(x + nx * 0.09, z + nz * 0.09, haut + 0.48, haut + 0.72, 0.06, 0.02, 6)


def porte(mur, x, z, seuil, l, h, ux, uz, nx, nz, avec_fronton=True, imposte=True, tympan_fronton=False):
    """Porte rectangulaire à deux vantaux (ou vantail + imposte), chambranle mouluré de pierre."""
    coupes[mur].append((x, z, seuil + h / 2, l, h, ux, uz))
    e = 0.20
    # Chambranle de pierre principal
    for s in (-1, 1):
        pierre.boite(x + ux * s * (l + e) / 2 + nx * 0.04, z + uz * s * (l + e) / 2 + nz * 0.04, seuil + (h + e) / 2, e, h + e, 0.32, ux, uz)
    pierre.boite(x + nx * 0.04, z + nz * 0.04, seuil + h + e / 2, l + 2 * e, e, 0.32, ux, uz)
    # Moulure du chambranle : listel fin saillant au bord extérieur et cavet en retrait le long de la baie
    for s in (-1, 1):
        pierre.boite(x + ux * s * (l / 2 + e - 0.025) + nx * 0.06, z + uz * s * (l / 2 + e - 0.025) + nz * 0.06, seuil + (h + e) / 2, 0.05, h + e, 0.03, ux, uz)
        pierre.boite(x + ux * s * (l / 2 + 0.03) - nx * 0.02, z + uz * s * (l / 2 + 0.03) - nz * 0.02, seuil + h / 2, 0.06, h, 0.08, ux, uz)
    pierre.boite(x + nx * 0.06, z + nz * 0.06, seuil + h + e - 0.025, l + 2 * e, 0.05, 0.03, ux, uz)
    pierre.boite(x - nx * 0.02, z - nz * 0.02, seuil + h + 0.03, l + 0.12, 0.06, 0.08, ux, uz)

    fond = -0.22
    imp = 0.75 if imposte else 0.0
    h_v = h - imp
    # Bâti principal des vantaux en menuiserie
    blanc.boite(x + nx * fond, z + nz * fond, seuil + h_v / 2, l, h_v, 0.06, ux, uz)
    if imposte:
        vitre.boite(x + nx * (fond - 0.02), z + nz * (fond - 0.02), seuil + h - imp / 2, l, imp, 0.02, ux, uz)
        # Traverse d'imposte moulurée en pierre
        pierre.boite(x + nx * (fond + 0.08), z + nz * (fond + 0.08), seuil + h - imp, l, 0.12, 0.24, ux, uz)
        pierre.boite(x + nx * 0.05, z + nz * 0.05, seuil + h - imp, l + 0.08, 0.05, 0.12, ux, uz)
    # Couvre-joint central mouluré entre les vantaux
    blanc.boite(x + nx * (fond + 0.04), z + nz * (fond + 0.04), seuil + h_v / 2, 0.05, h_v, 0.04, ux, uz)
    blanc.boite(x + nx * (fond + 0.055), z + nz * (fond + 0.055), seuil + h_v / 2, 0.025, h_v, 0.02, ux, uz)
    # Panneaux bas moulurés (soubassement à cadres saillants et table centrale)
    h_bas = h_v * 0.42
    for s in (-1, 1):
        u_p = s * l / 4
        # Cadre mouluré en relief
        blanc.boite(x + ux * u_p + nx * (fond + 0.035), z + uz * u_p + nz * (fond + 0.035), seuil + h_bas / 2, l / 2 - 0.14, h_bas - 0.10, 0.025, ux, uz)
        # Panneau intérieur à table saillante
        blanc.boite(x + ux * u_p + nx * (fond + 0.045), z + uz * u_p + nz * (fond + 0.045), seuil + h_bas / 2, l / 2 - 0.22, h_bas - 0.18, 0.02, ux, uz)
        if not imposte:
            h_haut = h_v * 0.48
            z_haut = seuil + h_bas + h_haut / 2 + 0.05
            blanc.boite(x + ux * u_p + nx * (fond + 0.035), z + uz * u_p + nz * (fond + 0.035), z_haut, l / 2 - 0.14, h_haut - 0.10, 0.025, ux, uz)
            blanc.boite(x + ux * u_p + nx * (fond + 0.045), z + uz * u_p + nz * (fond + 0.045), z_haut, l / 2 - 0.22, h_haut - 0.18, 0.02, ux, uz)
    if avec_fronton:
        fronton(x + nx * 0.04, z + nz * 0.04, seuil + h + e, l, ux, uz, nx, nz, tympan=tympan_fronton, fleuron=not tympan_fronton)


def porte_bois(mur, x, z, seuil, l, h, ux, uz, nx, nz):
    """Petite porte en bois plein à planches verticales et chambranle de pierre simple (pavillon Est sous-sol nord)."""
    coupes[mur].append((x, z, seuil + h / 2, l, h, ux, uz))
    e = 0.16
    # Chambranle de pierre (piédroits + linteau)
    for s in (-1, 1):
        pierre.boite(x + ux * s * (l + e) / 2 - nx * 0.08, z + uz * s * (l + e) / 2 - nz * 0.08, seuil + (h + e) / 2, e, h + e, 0.26, ux, uz)
    pierre.boite(x - nx * 0.08, z - nz * 0.08, seuil + h + e / 2, l + 2 * e, e, 0.26, ux, uz)
    # Vantail bois plein en retrait
    fond = -0.18
    bois_lot.boite(x + nx * fond, z + nz * fond, seuil + h / 2, l, h, 0.06, ux, uz)
    # 3 rainures verticales de planches + poignée sombre
    for k in range(1, 4):
        u_r = -l / 2 + l * k / 4
        vitre.boite(x + ux * u_r + nx * (fond + 0.032), z + uz * u_r + nz * (fond + 0.032), seuil + h / 2, 0.012, h - 0.04, 0.008, ux, uz)
    zinc.boite(x - ux * (l * 0.34) + nx * (fond + 0.05), z - uz * (l * 0.34) + nz * (fond + 0.05), seuil + h * 0.48, 0.045, 0.045, 0.04, ux, uz)


def barre(lot, p0, p1, ep, ux, uz):
    """Barre droite de section carrée (côté `ep`) entre deux points (x, z, alt), dans un plan vertical
    perpendiculaire au mur : sa largeur est prise le long du mur (ux, uz)."""
    dx, dz, dh = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    lg = math.sqrt(dx * dx + dz * dz + dh * dh) or 1.0
    # a : le long du mur (horizontal) ; b = direction × a, perpendiculaire à la barre et au mur
    ax, az, ah = ux, uz, 0.0
    bx, bz, bh = (dz * ah - dh * az) / lg, (dh * ax - dx * ah) / lg, (dx * az - dz * ax) / lg
    coins = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    v = [lot.bm.verts.new(lot._v3(p[0] + (ax * sa + bx * sb) * ep / 2, p[1] + (az * sa + bz * sb) * ep / 2, p[2] + (ah * sa + bh * sb) * ep / 2))
         for p in (p0, p1) for sa, sb in coins]
    lot.bm.faces.new([v[3], v[2], v[1], v[0]])
    lot.bm.faces.new([v[4], v[5], v[6], v[7]])
    for i in range(4):
        j = (i + 1) % 4
        lot.bm.faces.new((v[i], v[j], v[4 + j], v[4 + i]))


def cloche_pavillon(x, z, alt_egout, ux, uz, nx, nz):
    """Cloche sous petit auvent d'ardoise à 3 pans et consoles en fer (face est du pavillon, entre R+1 et RDC)."""
    L = 0.68      # largeur contre le mur
    P = 0.60      # saillie depuis le mur
    H = 0.85      # hauteur du toit d'ardoise
    # 1. Petit toit d'ardoise à 3 pans (croupe contre le mur : sommet au mur à alt_egout + H)
    p_sg = (x - ux * L / 2, z - uz * L / 2, alt_egout)
    p_sd = (x + ux * L / 2, z + uz * L / 2, alt_egout)
    p_ag = (x - ux * L / 2 + nx * P, z - uz * L / 2 + nz * P, alt_egout)
    p_ad = (x + ux * L / 2 + nx * P, z + uz * L / 2 + nz * P, alt_egout)
    p_top = (x + nx * 0.04, z + nz * 0.04, alt_egout + H)
    # 3 pans extérieurs + fond sous-face
    ardoise.face([p_ag, p_ad, p_top])
    ardoise.face([p_sg, p_ag, p_top])
    ardoise.face([p_ad, p_sd, p_top])
    bois_lot.face([p_sg, p_sd, p_ad, p_ag])
    # Bandeau de rive fin autour de la base de l'auvent
    zinc.boite(x + nx * P, z + nz * P, alt_egout + 0.02, L + 0.04, 0.04, 0.03, ux, uz)
    for s_ in (-1, 1):
        zinc.boite(x + ux * s_ * (L / 2 + 0.01) + nx * (P / 2), z + uz * s_ * (L / 2 + 0.01) + nz * (P / 2), alt_egout + 0.02, 0.03, 0.04, P, ux, uz)
    # 2. Cloche en bronze/fer sombre suspendue sous l'auvent (révolution verticale)
    cx = x + nx * (P * 0.52)
    cz = z + nz * (P * 0.52)
    profil_cloche = [
        (0.00, 0.00), (0.045, -0.02), (0.065, -0.06), (0.080, -0.14),
        (0.105, -0.22), (0.145, -0.29), (0.155, -0.32), (0.125, -0.32),
        (0.095, -0.25), (0.055, -0.12), (0.00, -0.08),
    ]
    zinc.revolution(cx, cz, alt_egout - 0.02, profil_cloche, cotes=16)
    # Battant + petite tringle / chaîne qui descend
    zinc.boite(cx, cz, alt_egout - 0.36, 0.035, 0.06, 0.035, ux, uz)
    zinc.boite(cx - nx * 0.06, cz - nz * 0.06, alt_egout - 0.95, 0.014, 1.15, 0.014, ux, uz)
    # 3. Deux jambes de force / consoles en fer de part et d'autre jusqu'au mur
    for s_ in (-1, 1):
        u_c = s_ * (L * 0.42)
        # Barre diagonale d'un seul tenant, de la patte scellée au mur (bas) jusque sous l'auvent (haut).
        # (v2.15.1 : avant, 6 petits bâtons verticaux posés en escalier donnaient un trait cassé.)
        barre(zinc, (x + ux * u_c + nx * 0.02, z + uz * u_c + nz * 0.02, alt_egout - 1.05),
              (x + ux * u_c + nx * (P * 0.82), z + uz * u_c + nz * (P * 0.82), alt_egout - 0.01), 0.024, ux, uz)
        # Patte de scellement dans le mur en bas
        zinc.boite(x + ux * u_c + nx * 0.02, z + uz * u_c + nz * 0.02, alt_egout - 1.05, 0.06, 0.06, 0.04, ux, uz)


def _balayer_profil(lot, x, z, alt, profil_nh, larg, ux, uz, nx, nz, biseau_bas=False):
    """Construit un bloc de pierre profilé de largeur `larg` selon le profil (n, dh) de la coupe 2D."""
    v_l, v_r = [], []
    for n_v, dh in profil_nh:
        # Si biseau_bas=True, le bas du 1er bloc s'arrondit légèrement sur les côtés vu de face (machicoulis-face.jpg)
        ret = 0.0
        if biseau_bas and dh < -0.35:
            t_b = min(1.0, (-0.35 - dh) / 0.05)
            ret = 0.014 * (t_b ** 2)
        w2 = max(0.01, larg / 2 - ret)
        v_l.append(lot.bm.verts.new(lot._v3(x - ux * w2 + nx * n_v, z - uz * w2 + nz * n_v, alt + dh)))
        v_r.append(lot.bm.verts.new(lot._v3(x + ux * w2 + nx * n_v, z + uz * w2 + nz * n_v, alt + dh)))
    lot.bm.faces.new(list(reversed(v_l)))
    lot.bm.faces.new(v_r)
    n_p = len(profil_nh)
    for i in range(n_p):
        j = (i + 1) % n_p
        lot.bm.faces.new((v_l[i], v_r[i], v_r[j], v_l[j]))


def corbeau_machicoulis(lot, x, z, alt_spring, larg=0.16, ux=1.0, uz=0.0, nx=0.0, nz=1.0):
    """Console à 3 blocs superposés en encorbellement construite exactement sur le quadrillage 2D
    (machicoulis-face.jpg et machicoulis-profil.jpg, 16 nov. 2026) :
    - Hauteur totale 0,40 m sous la naissance des arcs (dh = -0,40 à 0,00 m), saillie 0,32 m, largeur 0,16 m.
    - Chaque bloc est modélisé individuellement avec son ressaut bas, son cavet / quart-de-rond lisse (12 facettes),
      son bandeau vertical et son listel mouluré supérieur qui fait retour sur les côtés."""
    def cavet_lisse(s0, s1, y0, y1, n=10):
        # Courbe concave lisse de (s0, y0) à (s1, y1), tangente verticale en bas et horizontale en haut
        return [(s1 - (s1 - s0) * math.cos(k * math.pi / 2 / n),
                 y0 + (y1 - y0) * math.sin(k * math.pi / 2 / n)) for k in range(n + 1)]

    # 1er bloc inférieur (dh = -0,400 à -0,268 m, saillie 0,00 -> 0,11 m)
    p1 = [(-0.04, -0.400), (0.020, -0.400), (0.020, -0.382)]
    p1 += cavet_lisse(0.020, 0.106, -0.382, -0.304, 10)
    p1 += [(0.106, -0.270), (-0.04, -0.270)]
    _balayer_profil(lot, x, z, alt_spring, p1, larg, ux, uz, nx, nz, biseau_bas=True)
    # Listel mouluré du 1er bloc (retour latéral de +4 mm comme sur machicoulis-profil.jpg)
    lot.boite(x + nx * 0.040, z + nz * 0.040, alt_spring - 0.281, larg + 0.008, 0.022, 0.148, ux, uz)

    # 2e bloc médian (dh = -0,266 à -0,136 m, saillie 0,11 -> 0,21 m)
    p2 = [(-0.04, -0.266), (0.126, -0.266), (0.126, -0.246)]
    p2 += cavet_lisse(0.126, 0.210, -0.246, -0.170, 10)
    p2 += [(0.210, -0.138), (-0.04, -0.138)]
    _balayer_profil(lot, x, z, alt_spring, p2, larg, ux, uz, nx, nz)
    # Listel double mouluré du 2e bloc (retour latéral de +6 mm)
    lot.boite(x + nx * 0.092, z + nz * 0.092, alt_spring - 0.156, larg + 0.010, 0.026, 0.252, ux, uz)
    lot.boite(x + nx * 0.095, z + nz * 0.095, alt_spring - 0.142, larg + 0.014, 0.012, 0.258, ux, uz)

    # 3e bloc supérieur (dh = -0,134 à 0,000 m, saillie 0,21 -> 0,32 m)
    p3 = [(-0.04, -0.134), (0.222, -0.134), (0.222, -0.115)]
    p3 += cavet_lisse(0.222, 0.306, -0.115, -0.036, 10)
    p3 += [(0.306, -0.002), (-0.04, -0.002)]
    _balayer_profil(lot, x, z, alt_spring, p3, larg, ux, uz, nx, nz)
    # Tailloir / listel haut mouluré sous la naissance des arcs (retour latéral de +9 mm, saillie 0,322 m)
    lot.boite(x + nx * 0.145, z + nz * 0.145, alt_spring - 0.026, larg + 0.014, 0.020, 0.340, ux, uz)
    lot.boite(x + nx * 0.150, z + nz * 0.150, alt_spring - 0.009, larg + 0.020, 0.018, 0.350, ux, uz)


def machicoulis_face(lot_pierre, lot_sombre, lot_zinc, p, q, alt_corniche, n_corbeaux=7, trous_boulin=True):
    """Corniche à mâchicoulis complète sur une face de l'octogone (2,10 m) entre p et q, calée au centimètre
    sur les planches 2D validées (machicoulis-face.jpg et machicoulis-profil.jpg, 16 nov. 2026) :
    - 7 consoles à 3 blocs en encorbellement (largeur 0,16 m, entraxe 0,32 m, hauteur 0,40 m, saillie 0,32 m).
    - Entre les consoles : mur de pierre visible en bas (de -0,40 à -0,18 m), puis niche de pierre en retrait
      (à n = 0,08 m, avec tablette horizontale à dh = -0,18 m comme sur la coupe machicoulis-profil.jpg) — JAMAIS de boîte noire !
    - 6 arcs brisés à double rouleau (intrados trilobé en retrait à n = 0,18..0,30 m, 1er rouleau brisé à n = 0,30..0,32 m,
      extrados mouluré et écoinçons à joints d'assises à n = 0,32..0,335 m).
    - 2 trous de boulin encadrés de 4 pierres biseautées dans le mur sous les 1er et 6e arcs (dh = -0,58 m).
    - Bandeau lisse, filet, corniche moulurée à larmier en doucine et chéneau de zinc à ourlet et 7 attaches."""
    ax, az = q[0] - p[0], q[1] - p[1]
    l = math.hypot(ax, az)
    ux, uz = ax / l, az / l
    nx, nz = -uz, ux
    larg_c = 0.16
    h_arc = 0.18
    h_bandeau = 0.07
    alt_spring = alt_corniche - 0.44  # naissance des arcs (exactement 0,44 m sous le haut du chéneau, 0,40 m au-dessus du bas des consoles)

    # 7 consoles réparties à l'intérieur de la face de 2,10 m (bords extérieurs à 1 cm des arêtes p et q)
    marge = 0.01 + larg_c / 2
    pas = (l - 2 * marge) / max(1, n_corbeaux - 1)
    corbeaux_pos = []
    for k in range(n_corbeaux):
        u_c = marge + k * pas
        cx, cz = p[0] + ux * u_c, p[1] + uz * u_c
        corbeaux_pos.append((cx, cz, u_c))
        corbeau_machicoulis(lot_pierre, cx, cz, alt_spring, larg=larg_c, ux=ux, uz=uz, nx=nx, nz=nz)

    # 6 arcs brisés à double rouleau et intrados trilobé + niches de pierre en retrait (coupe machicoulis-profil.jpg)
    for i in range(len(corbeaux_pos) - 1):
        x1, z1, u1 = corbeaux_pos[i]
        x2, z2, u2 = corbeaux_pos[i + 1]
        w_span = (u2 - u1) - larg_c
        if w_span <= 0.03:
            continue
        xm, zm = (x1 + x2) / 2, (z1 + z2) / 2
        w2 = w_span / 2  # ~0,08 m

        # 1. Niche en retrait entre les consoles (coupe machicoulis-profil.jpg : tablette à dh = -0,14 m, fond de pierre à n = 0,06 m)
        # Le bas entre les consoles (dh = -0,40 à -0,14 m) laisse voir le mur porteur clair à n = 0,00 m !
        lot_pierre.boite(xm + nx * 0.03, zm + nz * 0.03, alt_spring + 0.02, w_span + 0.02, 0.34, 0.06, ux, uz)
        # Tablette horizontale au bas de la niche (à dh = -0,14 m, entre le 2e et le 3e bloc)
        lot_pierre.boite(xm + nx * 0.08, zm + nz * 0.08, alt_spring - 0.145, w_span + 0.01, 0.022, 0.16, ux, uz)

        # 2. Rouleau intérieur : intrados trilobé large et bien ouvert (exactement calé sur machicoulis-face.jpg)
        # Sur machicoulis-face.jpg, l'arc trilobé s'ouvre dès les bords des consoles (-w2..+w2) et ses deux lobes bas
        # s'élargissent légèrement au-dessus du tailloir des consoles avant les deux redents pointus à ±0,52*w2.
        pts_trilobe = [(-w2, -0.02), (-w2, 0.01)]
        # Lobe bas gauche bien arrondi
        for k_l in range(1, 7):
            t_l = k_l / 6.0
            u_l = -w2 * (1.0 + 0.08 * math.sin(t_l * math.pi * 0.7)) + (0.46 * w2) * (t_l ** 1.4)
            h_l = 0.01 + 0.082 * math.sin(t_l * math.pi * 0.68)
            pts_trilobe.append((u_l, h_l))
        # Redent gauche net à (-0,54*w2, 0,068 m) puis lobe supérieur en arc brisé large jusqu'à (0, 0,168 m)
        c_u, c_h = -0.54 * w2, 0.068
        pts_trilobe.append((c_u, c_h))
        for k_m in range(1, 9):
            t_m = k_m / 8.0
            # Le lobe central s'évase d'abord un peu (-0,60*w2) avant de monter en pointe à (0, 0,168 m)
            u_m = c_u * (1.0 - t_m) - 0.10 * w2 * math.sin(t_m * math.pi)
            h_m = c_h + (0.168 - c_h) * (t_m ** 0.82)
            pts_trilobe.append((u_m, h_m))
        droite_tri = [(-u_p, h_p) for u_p, h_p in reversed(pts_trilobe[:-1])]
        pts_trilobe += droite_tri

        w_g = (u2 - u1) / 2 + (marge + 0.14 if i == 0 else 0.0)
        w_d = (u2 - u1) / 2 + (marge + 0.14 if i == len(corbeaux_pos) - 2 else 0.0)
        # Massif du 2e rouleau (en retrait, de n = 0,06 à n = 0,295 m) prolongé jusqu'aux arêtes d'angle
        pts_rouleau_in = pts_trilobe + [(w_d, -0.02), (w_d, h_arc + h_bandeau), (-w_g, h_arc + h_bandeau), (-w_g, -0.02)]
        lot_pierre.lames(pts_rouleau_in, (0.06, 0.295), xm, zm, alt_spring, ux, uz, nx, nz)

        # 3. Premier rouleau extérieur en arc brisé large (naissant aux axes des consoles ±w_bloc, sommet à dh = 0,205 m)
        w_r1 = w2 + 0.042
        pts_arc_brise = [(-w_r1, 0.0)]
        for k_a in range(1, 10):
            t_a = k_a / 9.0
            pts_arc_brise.append((-w_r1 * (1.0 - t_a), 0.198 * (t_a ** 0.78)))
        for k_a in range(8, -1, -1):
            t_a = k_a / 9.0
            pts_arc_brise.append((w_r1 * (1.0 - t_a), 0.198 * (t_a ** 0.78)))
        pts_rouleau_out = pts_arc_brise + [(w_d, 0.0), (w_d, h_arc + h_bandeau), (-w_g, h_arc + h_bandeau), (-w_g, 0.0)]
        lot_pierre.lames(pts_rouleau_out, (0.295, 0.322), xm, zm, alt_spring, ux, uz, nx, nz)

        # 4. Archivolte / filet d'extrados mouluré en arc brisé (se rejoignant d'une console à l'autre à ±0,16 m, sommet à dh = 0,222 m)
        w_ex = (u2 - u1) / 2
        pts_ex_out = []
        for k_a in range(10):
            t_a = k_a / 9.0
            pts_ex_out.append((-w_ex * (1.0 - t_a), 0.220 * (t_a ** 0.78)))
        for k_a in range(8, -1, -1):
            t_a = k_a / 9.0
            pts_ex_out.append((w_ex * (1.0 - t_a), 0.220 * (t_a ** 0.78)))
        lot_pierre.lames(pts_ex_out + list(reversed(pts_arc_brise)), (0.322, 0.336), xm, zm, alt_spring, ux, uz, nx, nz)

        # Joints verticaux d'appareil dans les écoinçons et à la clef d'arc (machicoulis-face.jpg)
        if lot_sombre is not None:
            lot_sombre.boite(xm + nx * 0.322, zm + nz * 0.322, alt_spring + 0.222, 0.005, 0.052, 0.006, ux, uz)
            # 2 trous de boulin encadrés de 4 pierres biseautées sous le 1er et le 6e arc (dh = -0,58 m sous alt_spring)
            if trous_boulin and i in (0, len(corbeaux_pos) - 2):
                yb_trou = alt_spring - 0.58
                # Cadre de pierre à chanfrein autour du trou (17 x 18 cm extérieur, 8 x 9 cm intérieur)
                lot_pierre.boite(xm + nx * 0.008, zm + nz * 0.008, yb_trou, 0.17, 0.18, 0.024, ux, uz)
                lot_sombre.boite(xm + nx * 0.005, zm + nz * 0.005, yb_trou, 0.085, 0.095, 0.032, ux, uz)

    # Joints verticaux au droit de chaque console sur le bandeau
    if lot_sombre is not None:
        for cx, cz, _ in corbeaux_pos:
            lot_sombre.boite(cx + nx * 0.322, cz + nz * 0.322, alt_spring + 0.125, 0.005, 0.24, 0.006, ux, uz)
        # Joint horizontal entre les écoinçons et le bandeau supérieur (à dh = 0,205 m)
        m_j = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        lot_sombre.boite(m_j[0] + nx * 0.322, m_j[1] + nz * 0.322, alt_spring + 0.204, l + 0.12, 0.005, 0.006, ux, uz)

    # 5. Filet, corniche moulurée à larmier en doucine et chéneau de zinc à ourlet et 7 attaches (machicoulis-profil.jpg)
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    z_f = alt_spring + h_arc + h_bandeau  # alt_corniche - 0.19
    # Profil continu de la corniche moulurée (du filet dh=0.00 au haut du larmier dh=0.14)
    profil_corn = [
        (-0.08, 0.00), (0.322, 0.00), (0.348, 0.015), (0.348, 0.038),    # filet inférieur
        (0.365, 0.045), (0.365, 0.078),                                  # bandeau intermédiaire
        (0.385, 0.090), (0.415, 0.105), (0.438, 0.120), (0.445, 0.140),  # doucine et bec de larmier
        (-0.08, 0.140)
    ]
    _balayer_profil(lot_pierre, m[0], m[1], z_f, profil_corn, l + 0.36, ux, uz, nx, nz)
    if lot_zinc is not None:
        # Chéneau de zinc (dh = 0.140 à 0.205, soit jusqu'à alt_corniche + 0.015, directement au pied de l'ardoise)
        profil_chen = [
            (-0.05, 0.140), (0.455, 0.140), (0.468, 0.155), (0.462, 0.195),
            (0.472, 0.205), (0.455, 0.212), (-0.05, 0.212)
        ]
        _balayer_profil(lot_zinc, m[0], m[1], z_f, profil_chen, l + 0.42, ux, uz, nx, nz)
        # 7 attaches / pattes de chéneau en zinc avec pointe basse sur la corniche (alignées sur les 7 consoles)
        for cx, cz, _ in corbeaux_pos:
            lot_zinc.boite(cx + nx * 0.466, cz + nz * 0.466, z_f + 0.172, 0.024, 0.085, 0.018, ux, uz)
            lot_zinc.boite(cx + nx * 0.450, cz + nz * 0.450, z_f + 0.125, 0.020, 0.025, 0.016, ux, uz)


def gargouille_chimere(lot_pierre, lot_sombre, px, pz, alt, gx, gz):
    """Gargouille de l'angle sud-est du pavillon reconstruite par loft haute définition (72 sections x 24 sommets)
    exactement sur le quadrillage centimétrique des planches 2D validées (gargouille-face.jpg et gargouille-profil.jpg) :
    - Axe à 45° de l'angle, saillie 1,01 m sous la corniche ; bloc d'ancrage à 3 redents et talon mouluré (hauteur 0,21 m).
    - Moitié arrière (s = 0,00..0,52 m) : bandeau supérieur dressé portant la rigole dorsale creusée en U, et ventre
      organique galbé à 3 bosses rondes continues et pli latéral.
    - Moitié avant (s = 0,52..0,77 m) : cou relevé plus fin à courbe en S continue.
    - Tête sculptée (s = 0,76..1,01 m) : crâne, arcades sourcilières, deux oreilles dressées à conque creusée,
      museau à babines galbées et mâchoire inférieure articulée ouvrant une vraie gueule en pierre."""
    ux, uz = -gz, gx                                   # axe transversal horizontal
    W = lambda s, u, y: lot_pierre._v3(px + gx * s + ux * u, pz + gz * s + uz * u, alt + y)

    # 1. Redents d'ancrage dans la chaîne d'angle (s = -0,18 à 0,02 m) visibles sur gargouille-face.jpg
    for y0_r, y1_r, s0_r in ((-0.045, 0.005, -0.17), (-0.115, -0.065, -0.17), (-0.185, -0.135, -0.16)):
        lot_pierre.boite(px + gx * ((s0_r + 0.02) / 2), pz + gz * ((s0_r + 0.02) / 2),
                         alt + (y0_r + y1_r) / 2, 0.18, y1_r - y0_r, 0.02 - s0_r, ux, uz)
    lot_pierre.boite(px + gx * (-0.05), pz + gz * (-0.05), alt - 0.11, 0.18, 0.22, 0.14, ux, uz)

    # 2. Profils exacts relevés tous les centimètres sur gargouille-face.jpg (yh, yb) et gargouille-profil.jpg (wt, wb)
    # Points de contrôle (s, y_haut, y_bas, demi_largeur_haut, demi_largeur_bas, profondeur_rigole)
    ctrl_corps = [
        (-0.04, 0.005, -0.240, 0.098, 0.095, 0.024),   # sortie du mur / talon bas
        (0.02,  0.005, -0.242, 0.098, 0.095, 0.024),   # bout du talon mouluré
        (0.07,  0.004, -0.212, 0.096, 0.088, 0.024),   # remontée du talon
        (0.115, 0.003, -0.158, 0.095, 0.085, 0.024),   # creux net d'échancrure après le talon
        (0.165, 0.002, -0.198, 0.095, 0.108, 0.024),   # descente 1re bosse
        (0.225, 0.000, -0.218, 0.094, 0.116, 0.024),   # sommet 1re grande bosse du ventre (hauteur = 0,218 m)
        (0.285, 0.000, -0.200, 0.092, 0.106, 0.024),   # fin 1re bosse
        (0.320, 0.000, -0.166, 0.089, 0.088, 0.024),   # 1er pli profond inter-bosses
        (0.375, -0.001, -0.198, 0.088, 0.102, 0.024),  # sommet 2e bosse ronde
        (0.425, -0.002, -0.156, 0.084, 0.084, 0.024),  # 2e pli profond inter-bosses
        (0.475, -0.003, -0.176, 0.082, 0.092, 0.024),  # sommet 3e bosse (poitrail)
        (0.525, -0.006, -0.128, 0.074, 0.074, 0.020),  # transition franche vers le cou
        (0.575, -0.004, -0.110, 0.064, 0.064, 0.008),  # fin de la rigole dorsale (s = 0,56 m) et naissance du cou
        (0.635, 0.012, -0.092, 0.058, 0.058, 0.000),   # milieu du cou relevé plus fin
        (0.700, 0.040, -0.070, 0.056, 0.055, 0.000),   # haut du cou
        (0.760, 0.076, -0.048, 0.064, 0.058, 0.000),   # nuque / base des oreilles
        (0.815, 0.105, -0.045, 0.070, 0.064, 0.000),   # crâne / pommettes
        (0.865, 0.108, -0.018, 0.066, 0.058, 0.000),   # front bombé et arcade sourcilière (commissure de la gueule)
        (0.900, 0.068,  0.004, 0.052, 0.050, 0.000),   # cassure franche front -> museau supérieur (gargouille-face.jpg)
        (0.955, 0.062,  0.012, 0.046, 0.044, 0.000),   # milieu du museau (babine arquée)
        (0.995, 0.052,  0.010, 0.042, 0.038, 0.000),   # truffe / narines
        (1.012, 0.034,  0.016, 0.028, 0.025, 0.000),   # bout carré-arrondi du museau
    ]

    def interp_catmull(pts, n_sub=4):
        out = []
        n_c = len(pts)
        for i in range(n_c - 1):
            p0 = pts[max(0, i - 1)]
            p1 = pts[i]
            p2 = pts[i + 1]
            p3 = pts[min(n_c - 1, i + 2)]
            steps = n_sub if i < n_c - 2 else n_sub + 1
            for k in range(steps):
                if i < n_c - 2 and k == steps:
                    continue
                t = k / float(n_sub)
                t2, t3 = t * t, t * t * t
                row = []
                for d in range(len(p1)):
                    v = 0.5 * ((2 * p1[d]) + (-p0[d] + p2[d]) * t +
                               (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t2 +
                               (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t3)
                    row.append(v)
                out.append(tuple(row))
        return out

    sections_corps = interp_catmull(ctrl_corps, n_sub=3)
    M_RING = 24
    anneaux_c = []
    for s, yh, yb, wt, wb, rig in sections_corps:
        ym = 0.52 * yh + 0.48 * yb
        ring = []
        for j in range(M_RING):
            # Angle theta de 0 (haut milieu) à 2*pi en faisant le tour complet
            th = 2 * math.pi * j / M_RING
            st, ct = math.sin(th), math.cos(th)
            # Demi-largeur interpolée entre le haut (wt) et le bas (wb)
            w_cur = wt * (0.5 + 0.5 * ct) + wb * (0.5 - 0.5 * ct)
            if s < 0.50 and ct > 0.15:
                # Bandeau supérieur en pierre dressée (profil plus carré en haut sur la moitié arrière)
                u_pt = w_cur * (st / (abs(st) ** 0.35 if abs(st) > 0.1 else 1.0)) * 0.92
                y_pt = ym + (yh - ym) * (ct ** 0.55)
                # Rigole dorsale creusée en U au milieu du dos
                if abs(u_pt) < 0.036 and rig > 0.001:
                    prof_u = rig * math.cos((u_pt / 0.036) * math.pi / 2) ** 1.5
                    y_pt -= prof_u
            else:
                # Ventre organique bien rond, cou et tête galbés
                u_pt = w_cur * st
                if ct >= 0:
                    y_pt = ym + (yh - ym) * (ct ** 0.85)
                else:
                    y_pt = ym - (ym - yb) * ((-ct) ** 0.82)
                # Renflement latéral (pli musculaire sur le flanc du ventre entre s=0.14 et s=0.46)
                if 0.14 < s < 0.48 and -0.45 < ct < 0.15:
                    bosse_lat = 0.012 * math.sin((s - 0.14) / 0.34 * math.pi) * math.cos((ct + 0.15) / 0.30 * math.pi / 2)
                    u_pt += (1 if st >= 0 else -1) * bosse_lat
                # Arcade sourcilière et creux de l'orbite vers s = 0.84..0.90
                if 0.83 < s < 0.90 and 0.25 < ct < 0.75:
                    arcade = 0.008 * math.sin((s - 0.83) / 0.07 * math.pi)
                    u_pt += (1 if st >= 0 else -1) * arcade
            ring.append(lot_pierre.bm.verts.new(W(s, u_pt, y_pt)))
        anneaux_c.append(ring)

    for r1, r2 in zip(anneaux_c, anneaux_c[1:]):
        for j in range(M_RING):
            jn = (j + 1) % M_RING
            lot_pierre.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
    lot_pierre.bm.faces.new(list(reversed(anneaux_c[0])))
    lot_pierre.bm.faces.new(anneaux_c[-1])

    # 3. Mâchoire inférieure articulée (s = 0,81 à 0,975 m) avec creux buccal en pierre
    ctrl_machoire = [
        (0.810, -0.015, -0.052, 0.054),
        (0.855, -0.022, -0.068, 0.048),
        (0.905, -0.032, -0.080, 0.042),
        (0.950, -0.038, -0.078, 0.035),
        (0.978, -0.036, -0.058, 0.024),
    ]
    sec_mach = interp_catmull(ctrl_machoire, n_sub=3)
    M_JAW = 16
    anneaux_m = []
    for s, yh, yb, wm in sec_mach:
        ym = (yh + yb) / 2
        ring_m = []
        for j in range(M_JAW):
            th = 2 * math.pi * j / M_JAW
            st, ct = math.sin(th), math.cos(th)
            u_pt = wm * st
            if ct >= 0:
                # Creux intérieur de la mâchoire (langue / plancher buccal)
                creux = 0.010 * (ct ** 1.5) if 0.85 < s < 0.96 else 0.0
                y_pt = ym + (yh - ym) * ct - creux
            else:
                y_pt = ym - (ym - yb) * ((-ct) ** 0.80)
            ring_m.append(lot_pierre.bm.verts.new(W(s, u_pt, y_pt)))
        anneaux_m.append(ring_m)
    for r1, r2 in zip(anneaux_m, anneaux_m[1:]):
        for j in range(M_JAW):
            jn = (j + 1) % M_JAW
            lot_pierre.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
    lot_pierre.bm.faces.new(list(reversed(anneaux_m[0])))
    lot_pierre.bm.faces.new(anneaux_m[-1])

    # Fond sombre discret tout au fond du gosier uniquement (s = 0,85..0,89 m, invisible de profil)
    if lot_sombre is not None:
        lot_sombre.boite(px + gx * 0.875, pz + gz * 0.875, alt - 0.012, 0.065, 0.032, 0.035, ux, uz)

    # 4. Deux oreilles dressées sculptées (loft à 6 sections avec conque creusée et sommet légèrement décalé comme sur gargouille-face.jpg)
    for su in (-1, 1):
        ds_ear = 0.014 * su
        ear_sec = [
            # (dh au-dessus de alt, centre s, centre u, demi-épaisseur s, demi-largeur u, creux conque)
            (0.075, 0.790 + ds_ear, su * 0.044, 0.038, 0.020, 0.000),
            (0.105, 0.785 + ds_ear, su * 0.052, 0.034, 0.022, 0.010),
            (0.135, 0.780 + ds_ear, su * 0.058, 0.028, 0.020, 0.012),
            (0.162, 0.777 + ds_ear, su * 0.062, 0.021, 0.016, 0.008),
            (0.182, 0.775 + ds_ear, su * 0.064, 0.013, 0.010, 0.003),
            (0.192, 0.774 + ds_ear, su * 0.065, 0.005, 0.005, 0.000),
        ]
        M_EAR = 12
        rings_e = []
        for y_e, sc_e, uc_e, rs_e, ru_e, creux_e in ear_sec:
            r_e = []
            for j in range(M_EAR):
                th = 2 * math.pi * j / M_EAR
                cs, sn = math.cos(th), math.sin(th)
                s_pt = sc_e + rs_e * cs
                u_pt = uc_e + ru_e * sn
                # Conque creusée vers l'avant-extérieur
                if cs > 0 and sn * su > -0.2:
                    s_pt -= creux_e * cs
                r_e.append(lot_pierre.bm.verts.new(W(s_pt, u_pt, y_e)))
            rings_e.append(r_e)
        for r1, r2 in zip(rings_e, rings_e[1:]):
            for j in range(M_EAR):
                jn = (j + 1) % M_EAR
                lot_pierre.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
        lot_pierre.bm.faces.new(list(reversed(rings_e[0])))
        lot_pierre.bm.faces.new(rings_e[-1])


def _anneau_moulure_rect(lot, x, z, alt, l, p, profil_dh_d, ux, uz):
    """Balaye un profil mouluré (dh, saillie_d) tout autour d'une souche rectangulaire (l x p)."""
    nx, nz = -uz, ux
    anneaux = []
    for dh, d in profil_dh_d:
        L2, P2 = l / 2 + d, p / 2 + d
        coins = [(-L2, -P2), (L2, -P2), (L2, P2), (-L2, P2)]
        ring = [lot.bm.verts.new(lot._v3(x + ux * du + nx * dp, z + uz * du + nz * dp, alt + dh)) for du, dp in coins]
        anneaux.append(ring)
    for r1, r2 in zip(anneaux, anneaux[1:]):
        for j in range(4):
            jn = (j + 1) % 4
            lot.bm.faces.new((r1[j], r1[jn], r2[jn], r2[j]))
    lot.bm.faces.new(list(reversed(anneaux[0])))
    lot.bm.faces.new(anneaux[-1])


def souche(x, z, l, p, sommet, ux, uz, base, type_='A', pente_toit=0.0):
    """Souche de cheminée reconstruite sur la grille centimétrique des planches 2D validées
    (cheminees-face.jpg et cheminees-profil.jpg, 16 nov. 2026) :
    - type A (corps de logis, 1,30 x 0,60 m) : fût de brique à joints d'assises, solin en zinc à la base,
      bandeau de pierre mouluré à -1,12 m sous le couronnement, couronnement de pierre mouluré en doucine/larmier,
      dalle à glacis (+0,32 m) avec agrafe de fer, et 3 chapeaux de tôle inclinée (+0,30 m) à rebord plié,
      joues triangulaires et solin de mortier galbé au pied.
    - type B (pavillon, ~0,55 x 0,55 m) : fût de brique seule, solin à noquets, 2 rangs de brique en encorbellement
      et débouché de conduit trapézoïdal au sommet.
    - type C (tour octogonale, ~0,50 x 0,50 m) : fût de brique brute à arase simple, solin en zinc et grande ancre
      de fer forgé en double C (avec barre centrale) sur la face."""
    nx, nz = -uz, ux
    B = lambda alt0, alt1, d, lot: lot.boite(x, z, (alt0 + alt1) / 2, l + 2 * d, alt1 - alt0, p + 2 * d, ux, uz)

    if type_ == 'B':
        h_top = sommet + 0.16
        B(base, h_top, 0.0, brique)
        # 2 rangs de brique en encorbellement (7 cm chacun, saillies 3 cm et 5,5 cm) + arase
        B(h_top, h_top + 0.065, 0.032, brique)
        B(h_top + 0.065, h_top + 0.135, 0.058, brique)
        B(h_top + 0.135, h_top + 0.165, 0.025, pierre)
        # Débouché de conduit en terre cuite / brique au sommet (largeur 18 cm, hauteur 17 cm sur cheminees-profil.jpg)
        _anneau_moulure_rect(brique, x, z, h_top + 0.165, 0.19, 0.19, [(0.0, 0.0), (0.17, -0.018)], ux, uz)
        if vitre is not None:
            vitre.boite(x, z, h_top + 0.325, 0.12, 0.02, 0.12, ux, uz)
        return

    if type_ == 'C':
        h_top = sommet + 0.10
        B(base, h_top, 0.0, brique)
        B(h_top, h_top + 0.025, 0.008, brique)  # arase brute
        # Ancre de fer forgé en double C avec tige verticale centrale et bouton d'ancrage (cheminees-profil.jpg)
        z_anc = h_top - 0.52
        n_anc = p / 2 + 0.012
        # Tige verticale centrale + boulon d'ancrage
        zinc.boite(x + nx * n_anc, z + nz * n_anc, z_anc, 0.024, 0.28, 0.018, ux, uz)
        zinc.boite(x + nx * (n_anc + 0.008), z + nz * (n_anc + 0.008), z_anc, 0.045, 0.035, 0.022, ux, uz)
        # Deux C adossés à volutes enroulées en haut et en bas
        for s_u in (-1, 1):
            pts_c = []
            for k_c in range(19):
                ang = -math.pi * 0.78 + (2 * math.pi * 0.78) * k_c / 18.0
                u_pt = s_u * (0.012 + 0.095 * (1.0 - math.cos(ang)) * 0.65)
                h_pt = 0.135 * math.sin(ang)
                pts_c.append((u_pt, h_pt))
            for k_c in range(len(pts_c) - 1):
                u1_c, h1_c = pts_c[k_c]
                u2_c, h2_c = pts_c[k_c + 1]
                du_c, dh_c = u2_c - u1_c, h2_c - h1_c
                lg_c = math.hypot(du_c, dh_c) or 1.0
                nu_c, nh_c = -dh_c / lg_c * 0.011, du_c / lg_c * 0.011
                poly_c = [(u1_c + nu_c, h1_c + nh_c), (u2_c + nu_c, h2_c + nh_c),
                          (u2_c - nu_c, h2_c - nh_c), (u1_c - nu_c, h1_c - nh_c)]
                zinc.lames(poly_c, (p / 2 + 0.002, p / 2 + 0.022), x, z, z_anc, ux, uz, nx, nz)
        return

    # --- Type A (Corps de logis : 1,30 x 0,60 m) ---
    B(base, sommet, 0.0, brique)

    # 1. Bandeau de pierre mouluré à 1,12 m sous le couronnement (17 rangs de brique : de sommet-1,24 à sommet-1,12 m)
    profil_bandeau = [
        (0.000, 0.000),
        (0.030, 0.042),   # chanfrein / doucine basse
        (0.085, 0.046),   # face verticale du bandeau
        (0.105, 0.052),   # listel haut
        (0.125, 0.000),   # glacis supérieur rejoignant le fût
    ]
    _anneau_moulure_rect(pierre, x, z, sommet - 1.24, l, p, profil_bandeau, ux, uz)

    # 2. Couronnement de pierre mouluré (corniche à cavet, larmier saillant et dalle à glacis : de sommet à sommet+0,32 m)
    profil_couronnement = [
        (0.000, 0.000),
        (0.005, 0.020),   # astragale / listel bas
        (0.040, 0.020),
        (0.065, 0.042),   # départ du cavet
        (0.100, 0.072),   # évasement du cavet
        (0.135, 0.095),   # bec du larmier
        (0.195, 0.098),   # grand bandeau vertical du larmier
        (0.210, 0.105),   # listel supérieur du larmier
        (0.225, 0.090),   # retrait sous le glacis
        (0.320, 0.035),   # dalle supérieure à glacis (1,37 x 0,67 m au sommet)
    ]
    _anneau_moulure_rect(pierre, x, z, sommet, l, p, profil_couronnement, ux, uz)

    # Petite agrafe de fer scellée sur le glacis du couronnement (cheminees-face.jpg)
    zinc.boite(x + ux * 0.02 + nx * (p / 2 + 0.065), z + uz * 0.02 + nz * (p / 2 + 0.065), sommet + 0.27, 0.018, 0.09, 0.025, ux, uz)
    zinc.boite(x + ux * 0.02 + nx * (p / 2 + 0.045), z + uz * 0.02 + nz * (p / 2 + 0.045), sommet + 0.322, 0.09, 0.015, 0.045, ux, uz)

    # 3. Chapeaux de tôle inclinée (hauteur 0,30 m : de sommet+0,32 à sommet+0,62 m) + joues triangulaires + solin de mortier
    if l >= p:
        lg, ct, ul, vl, ut, vt = l, p, ux, uz, nx, nz
    else:
        lg, ct, ul, vl, ut, vt = p, l, nx, nz, ux, uz
    n_c = max(1, round(lg / 0.43))
    pas = (lg - 0.10) / n_c
    w = pas - 0.11                  # largeur d'un chapeau (~0,29 m sur cheminees-face.jpg)
    a = ct / 2 - 0.10               # demi-profondeur (~0,20 m)
    h0, hc = sommet + 0.32, 0.30
    for i in range(n_c):
        c = -(n_c - 1) * 0.40 / 2 + i * 0.40 if n_c == 3 else -lg / 2 + 0.05 + pas * (i + 0.5)
        P = lambda dl, dt, dh: (x + ul * (c + dl) + ut * dt, z + vl * (c + dl) + vt * dt, h0 + dh)
        # Solin de mortier bombé au pied du chapeau (cheminees-face.jpg et cheminees-profil.jpg)
        pts_mortier = [(-w / 2 - 0.03, 0.0), (-w / 2, 0.042), (0.0, 0.055), (w / 2, 0.042), (w / 2 + 0.03, 0.0)]
        pierre.lames(pts_mortier, (-a - 0.04, a + 0.02), x + ul * c, z + vl * c, h0 - 0.002, ul, vl, ut, vt)
        # Plaque de tôle inclinée (épaisseur 1,2 cm) avec petit rebord plié au sommet (comme sur cheminees-profil.jpg)
        for e in (0.0, 0.012):
            zinc.face([P(-w / 2 - 0.01, -a, e), P(w / 2 + 0.01, -a, e), P(w / 2 + 0.01, a * 0.65, hc + e), P(-w / 2 - 0.01, a * 0.65, hc + e)])
        # Rebord horizontal/plié en haut du chapeau
        zinc.boite(x + ul * c + ut * (a * 0.65 + 0.018), z + vl * c + vt * (a * 0.65 + 0.018), h0 + hc - 0.005, w + 0.02, 0.028, 0.045, ul, vl)
        # Deux joues latérales triangulaires en tôle sombre
        for sl in (-w / 2, w / 2):
            zinc.boite(x + ul * (c + sl), z + vl * (c + sl), h0 + hc * 0.38, 0.012, 0.01, 0.01, ul, vl)
            zinc.face([P(sl, -a, 0.0), P(sl, a * 0.72, 0.0), P(sl, a * 0.62, hc - 0.01)])
            zinc.face([P(sl, a * 0.62, hc - 0.01), P(sl, a * 0.72, 0.0), P(sl, -a, 0.0)])


def epi_faitage(lot_zinc, x, z, alt_sommet, style='octogonale'):
    """Épi de faîtage travaillé en zinc : base conique, bague, boule, tige fine, croisillon et pointe."""
    if style == 'tourelle':
        lot_zinc.cone(x, z, alt_sommet - 0.08, alt_sommet + 0.18, 0.16, 0.06, 12)
        if hasattr(lot_zinc, 'revolution'):
            lot_zinc.revolution(x, z, alt_sommet + 0.18, [(0.06, 0.0), (0.075, 0.02), (0.05, 0.04)], cotes=12)
        lot_zinc.sphere(x, z, alt_sommet + 0.28, 0.065, subdiv=2)
        lot_zinc.cone(x, z, alt_sommet + 0.35, alt_sommet + 1.05, 0.024, 0.010, 8)
        lot_zinc.cone(x, z, alt_sommet + 1.05, alt_sommet + 1.25, 0.010, 0.002, 6)
        return

    # Épi principal de la tour octogonale (photo 2026-hugues-octogonale-machicoulis-detail)
    lot_zinc.cone(x, z, alt_sommet - 0.12, alt_sommet + 0.32, 0.26, 0.09, 16)
    if hasattr(lot_zinc, 'revolution'):
        lot_zinc.revolution(x, z, alt_sommet + 0.30, [(0.09, 0.0), (0.115, 0.025), (0.085, 0.05)], cotes=16)
    lot_zinc.sphere(x, z, alt_sommet + 0.48, 0.125, subdiv=2)
    if hasattr(lot_zinc, 'revolution'):
        lot_zinc.revolution(x, z, alt_sommet + 0.61, [(0.07, 0.0), (0.095, 0.02), (0.05, 0.04)], cotes=16)
    lot_zinc.cone(x, z, alt_sommet + 0.65, alt_sommet + 1.45, 0.032, 0.018, 12)
    alt_cr = alt_sommet + 1.15
    for a_dir in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        ca, sa = math.cos(a_dir), math.sin(a_dir)
        bx = x + ca * 0.14
        bz = z + sa * 0.14
        lot_zinc.boite(bx, bz, alt_cr, 0.26, 0.020, 0.020, ca, sa)
        lot_zinc.cone(x + ca * 0.27, z + sa * 0.27, alt_cr - 0.035, alt_cr + 0.035, 0.025, 0.005, 6)
    lot_zinc.sphere(x, z, alt_sommet + 1.47, 0.045, subdiv=2)
    lot_zinc.cone(x, z, alt_sommet + 1.51, alt_sommet + 1.82, 0.018, 0.002, 8)


def porte_nord(px, pz, sol_p, ux, uz, nx, nz):
    """Porte d'entrée nord du corps de logis — approche hybride (19 nov. 2026) :
    - Structure géométrique recalée sur la photo de face chateau-nord-face.jpg (66 px = 1,46 m) :
      baie 1,46 m, traverse imposte 2,65 m, sommet vitrage 3,33 m, extrados voussures 3,65 m,
      corniche haute 4,53..4,67 m, pilastres posés sur culots moulurés (2,32..2,88 m) à +-1,23 m,
      pinacles à crochets culminant à 5,46 m.
    - Sculptures en bas-relief 2,5D (frise à 4 arcatures trilobées, panneau central à accolade,
      écu à fleur de lys, lancettes des pilastres) chargées depuis porte_nord_sculpture.json
      (extrait de la planche 2D validée porte_nord-face.jpg, recalé ×1,0605 en hauteur, ~1 900 tris).
    Le perron reste construit par l'appelant. Utilisée par chateau.py et par le banc ci-dessous."""
    def cintre(larg, hd, n=24, fl=None):
        r = larg / 2
        fl = r if fl is None else fl
        return [(-r, 0), (r, 0)] + [(r * math.cos(math.pi * i / n), hd + fl * math.sin(math.pi * i / n)) for i in range(0, n + 1)]

    # Cotes mesurées sur chateau-nord-face.jpg (19 nov. 2026, 45,21 px/m) :
    PO_L, PO_NAIS, PO_FLECHE = 1.46, 2.65, 0.68       # traverse 2,65 m, sommet vitrage 3,33 m
    _PO_D = PO_L / 2 - PO_FLECHE                      # 0,05 m : arc légèrement surbaissé

    def cintre_u(l_ext, l_int, hd, n=24):
        """Encadrement en U : contour extérieur cintré, puis contour intérieur à rebours (ouvert en bas)."""
        re_, ri_ = l_ext / 2, l_int / 2
        ext = [(-re_, 0)] + [(re_ * math.cos(math.pi * (1 - i / n)), hd + (re_ - _PO_D) * math.sin(math.pi * (1 - i / n))) for i in range(n + 1)] + [(re_, 0)]
        inte = [(ri_, 0)] + [(ri_ * math.cos(math.pi * i / n), hd + (ri_ - _PO_D) * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-ri_, 0)]
        return ext + inte

    # 1. Archivolte en arc surbaissé : 3 rouleaux moulurés en retrait progressif (extrados à ~3,74 m pour joindre la frise sans jour)
    # Cordon extérieur (l_ext=2,24 -> sommet 2,65 + 1,07 = 3,72 m, chevauche légèrement le bas de la frise)
    pierre.lames(cintre_u(2.24, 1.98, PO_NAIS), (-0.10, 0.065), px, pz, sol_p, ux, uz, nx, nz)
    pierre.lames(cintre_u(2.24, 2.15, PO_NAIS), (0.045, 0.088), px, pz, sol_p, ux, uz, nx, nz)
    # Voussure intermédiaire (cavet et tore)
    pierre.lames(cintre_u(1.98, 1.72, PO_NAIS), (-0.18, 0.035), px, pz, sol_p, ux, uz, nx, nz)
    pierre.lames(cintre_u(1.90, 1.80, PO_NAIS), (0.02, 0.055), px, pz, sol_p, ux, uz, nx, nz)
    # Rouleau intérieur mouluré
    pierre.lames(cintre_u(1.72, PO_L, PO_NAIS), (-0.26, 0.01), px, pz, sol_p, ux, uz, nx, nz)
    pierre.lames(cintre_u(1.56, PO_L, PO_NAIS), (-0.26, -0.015), px, pz, sol_p, ux, uz, nx, nz)
    # Bases moulurées prismatiques en pied des piédroits (0..0,35 m)
    for s_ in (-1, 1):
        pierre.boite(px + ux * s_ * 0.90 + nx * 0.02, pz + uz * s_ * 0.90 + nz * 0.02, sol_p + 0.16, 0.36, 0.32, 0.28, ux, uz)
        pierre.boite(px + ux * s_ * 0.90 + nx * 0.035, pz + uz * s_ * 0.90 + nz * 0.035, sol_p + 0.31, 0.40, 0.05, 0.31, ux, uz)

    # Écoinçons de rebouchage derrière l'arc (la coupe dans le mur est rectangulaire jusqu'à 3,56 m)
    for s_ in (-1, 1):
        r_ = PO_L / 2
        h_coupe = max(PO_NAIS + PO_FLECHE, 3.56)
        pts_ = [(s_ * r_, PO_NAIS)] + [(s_ * r_ * math.cos(math.pi / 2 * i / 12), PO_NAIS + PO_FLECHE * math.sin(math.pi / 2 * i / 12)) for i in range(1, 13)] + [(s_ * r_, h_coupe)]
        pierre.lames(pts_ if s_ < 0 else list(reversed(pts_)), (-0.27, 0.0), px, pz, sol_p, ux, uz, nx, nz)

    # 2. Vitrage et menuiserie blanche (en retrait -22 cm, conforme à porte_nord-profil.jpg)
    vitre.lames(cintre(PO_L, PO_NAIS, fl=PO_FLECHE), (-0.24, -0.22), px, pz, sol_p, ux, uz, nx, nz)
    blanc_x = lambda du: (px + ux * du - nx * 0.21, pz + uz * du - nz * 0.21)
    for du in (-0.70, -0.025, 0.025, 0.70):
        bx, bz = blanc_x(du)
        blanc.boite(bx, bz, sol_p + PO_NAIS / 2, 0.065, PO_NAIS, 0.05, ux, uz)
    for s in (-1, 1):
        # 2x5 carreaux vitrés au-dessus du panneau bas (0,56..2,65 m -> 5 rangs de 0,418 m)
        for k in range(1, 6):
            bx, bz = blanc_x(s * 0.365)
            blanc.boite(bx, bz, sol_p + 0.56 + (k - 1) * 0.418, 0.68, 0.022, 0.03, ux, uz)
        bx, bz = blanc_x(s * 0.365)
        blanc.boite(bx, bz, sol_p + (0.56 + PO_NAIS) / 2, 0.022, PO_NAIS - 0.56, 0.03, ux, uz)
        # Soubassement plein à cadre mouluré et croisillons en X
        blanc.boite(bx, bz, sol_p + 0.28, 0.68, 0.56, 0.05, ux, uz)
        blanc.boite(bx + nx * 0.024, bz + nz * 0.024, sol_p + 0.28, 0.54, 0.42, 0.02, ux, uz)
        for _dx_s in (-1, 1):
            blanc.lames([(-0.24, -0.18 * _dx_s), (-0.21, -0.18 * _dx_s), (0.24, 0.18 * _dx_s), (0.21, 0.18 * _dx_s)],
                        (0.02, 0.042), bx, bz, sol_p + 0.28, ux, uz, nx, nz)
    # Traverse d'imposte et 5 rayons (6 secteurs)
    bx, bz = blanc_x(0)
    blanc.boite(bx, bz, sol_p + PO_NAIS, PO_L, 0.075, 0.05, ux, uz)
    for i in range(1, 6):
        a0 = math.pi * i / 6
        x0, z0 = px - nx * 0.21, pz - nz * 0.21
        l0 = 0.71
        u0, h0 = math.cos(a0) * l0 / 2, math.sin(a0) * l0 / 2 * PO_FLECHE / (PO_L / 2)
        blanc.lames([(u0 * 0.22 - 0.018, 0), (u0 * 0.22 + 0.018, 0), (u0 * 2 + 0.018, h0 * 2), (u0 * 2 - 0.018, h0 * 2)],
                    (-0.02, 0.02), x0, z0, sol_p + PO_NAIS, ux, uz, nx, nz)

    # 3. Sculptures en bas-relief extraites de la planche 2D validée (frise + 4 arcatures trilobées + écu + lancettes pilastres)
    # Sommets créés une seule fois dans le bmesh (solide fermé étanche) pour que recalc_face_normals et le bake soient nets.
    sculpt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'porte_nord_sculpture.json')
    if os.path.exists(sculpt_path):
        sc = json.load(open(sculpt_path, encoding='utf-8'))
        sommets = sc['sommets']
        if hasattr(pierre, 'bm') and hasattr(pierre, '_v3'):
            verts = [pierre.bm.verts.new(pierre._v3(px + ux * su + nx * sp, pz + uz * su + nz * sp, sol_p + sh))
                     for su, sh, sp in sommets]
            for a_, b_, c_ in sc['triangles']:
                try:
                    pierre.bm.faces.new((verts[a_], verts[b_], verts[c_]))
                except ValueError:
                    pass
        else:
            for a_, b_, c_ in sc['triangles']:
                pts_t = []
                for idx in (a_, b_, c_):
                    su, sh, sp = sommets[idx]
                    pts_t.append((px + ux * su + nx * sp, pz + uz * su + nz * sp, sol_p + sh))
                pierre.face(pts_t)

    # 3b. Fleur de lys sculptée en relief sur le haut de l'écu (y ~ 4,14..4,31 m, saillie +0,095..+0,118 m)
    y_lys = sol_p + 4.215
    # Pétale central lancéolé
    pts_lys_c = [(0.0, -0.055), (0.014, -0.015), (0.022, 0.025), (0.012, 0.065), (0.0, 0.090),
                 (-0.012, 0.065), (-0.022, 0.025), (-0.014, -0.015)]
    pierre.lames(pts_lys_c, (0.092, 0.118), px, pz, y_lys, ux, uz, nx, nz)
    # Deux pétales latéraux recourbés
    for s_l in (-1, 1):
        pts_lat = [(s_l * 0.012, -0.015), (s_l * 0.032, 0.005), (s_l * 0.052, 0.035), (s_l * 0.062, 0.020),
                   (s_l * 0.056, -0.010), (s_l * 0.038, -0.025), (s_l * 0.018, -0.028)]
        pierre.lames(pts_lat if s_l > 0 else list(reversed(pts_lat)), (0.092, 0.115), px, pz, y_lys, ux, uz, nx, nz)
    # Bague horizontale (lien) et pied évasé
    pierre.boite(px + nx * 0.108, pz + nz * 0.108, y_lys - 0.022, 0.062, 0.016, 0.026, ux, uz)
    pts_pied = [(-0.026, -0.055), (0.026, -0.055), (0.014, -0.026), (-0.014, -0.026)]
    pierre.lames(pts_pied, (0.092, 0.114), px, pz, y_lys, ux, uz, nx, nz)

    # 4. Corniche moulurée supérieure sous l'appui de la fenêtre R+1 (photo : 4,53..4,67 m)
    pierre.boite(px + nx * 0.06, pz + nz * 0.06, sol_p + 4.58, 2.26, 0.09, 0.22, ux, uz)
    pierre.boite(px + nx * 0.09, pz + nz * 0.09, sol_p + 4.65, 2.34, 0.06, 0.28, ux, uz)

    # 5. Deux pilastres engagés posés sur culots moulurés à mi-hauteur (2,32..2,88 m) et couronnés de gâbles et pinacles à crochets (4,85..5,51 m)
    profil_culot_porte = [
        (0.185, 0.00),
        (0.195, -0.03),
        (0.165, -0.07),
        (0.170, -0.10),
        (0.135, -0.14),
        (0.125, -0.34),
        (0.135, -0.38),
        (0.095, -0.44),
        (0.065, -0.50),
        (0.020, -0.54),
        (0.000, -0.56),
    ]
    for s in (-1, 1):
        u_pil = s * 1.23
        # Culot mouluré sous le pilastre (haut à 2,88 m, pointe à 2,32 m)
        if hasattr(pierre, 'revolution'):
            pierre.revolution(px + ux * u_pil + nx * 0.06, pz + uz * u_pil + nz * 0.06, sol_p + 2.88,
                              profil_culot_porte, cotes=12, ux=ux, uz=uz)
        else:
            pierre.boite(px + ux * u_pil + nx * 0.06, pz + uz * u_pil + nz * 0.06, sol_p + 2.60, 0.28, 0.56, 0.24, ux, uz)
        # Tailloir carré au sommet du culot
        pierre.boite(px + ux * u_pil + nx * 0.06, pz + uz * u_pil + nz * 0.06, sol_p + 2.88, 0.34, 0.06, 0.26, ux, uz)
        # Corps arrière du fût (les faces avant sculptées à lancettes viennent de porte_nord_sculpture.json)
        pierre.boite(px + ux * u_pil + nx * 0.03, pz + uz * u_pil + nz * 0.03, sol_p + 3.86, 0.24, 1.94, 0.16, ux, uz)
        # Gâble triangulaire mouluré à crochets en tête du pilastre (photo 2026-hugues-detail-porte-nord : 4,70..5,02 m)
        pts_gable_ext = [(-0.155, 0.0), (0.155, 0.0), (0.0, 0.30)]
        pierre.lames(pts_gable_ext, (0.02, 0.145), px + ux * u_pil, pz + uz * u_pil, sol_p + 4.72, ux, uz, nx, nz)
        pts_gable_int = [(-0.105, 0.025), (0.105, 0.025), (0.0, 0.22)]
        pierre.lames(pts_gable_int, (0.02, 0.115), px + ux * u_pil, pz + uz * u_pil, sol_p + 4.72, ux, uz, nx, nz)
        # Rampants du gâble en relief + petits crochets
        for s_g in (-1, 1):
            pts_ramp = [(s_g * 0.155, 0.0), (s_g * 0.115, 0.0), (0.0, 0.25), (0.0, 0.31)]
            pierre.lames(pts_ramp if s_g < 0 else list(reversed(pts_ramp)), (0.12, 0.16), px + ux * u_pil, pz + uz * u_pil, sol_p + 4.72, ux, uz, nx, nz)
            crochet_gothique(pierre, px, pz, sol_p + 4.72, u_pil + s_g * 0.11, 0.10, -s_g * 0.15, 0.30, ux, uz, nx, nz, scale=0.65)
        # Flèche du pinacle au-dessus du gâble (4,96..5,52 m)
        pierre.boite(px + ux * u_pil + nx * 0.055, pz + uz * u_pil + nz * 0.055, sol_p + 4.98, 0.18, 0.08, 0.18, ux, uz)
        pts_pin = [(-0.075, 0), (0.075, 0), (0, 0.50)]
        pierre.lames(pts_pin, (-0.01, 0.12), px + ux * u_pil, pz + uz * u_pil, sol_p + 5.02, ux, uz, nx, nz)
        for t_pin, sc_pin in ((0.30, 0.68), (0.65, 0.55)):
            u_cr = 0.075 * (1.0 - t_pin)
            h_cr = 0.50 * t_pin
            for s_cr in (-1, 1):
                crochet_gothique(pierre, px, pz, sol_p + 5.02, u_pil + s_cr * u_cr, h_cr, -s_cr * 0.075, 0.50, ux, uz, nx, nz, scale=sc_pin)
        if hasattr(pierre, 'revolution'):
            pierre.revolution(px + ux * u_pil + nx * 0.055, pz + uz * u_pil + nz * 0.055, sol_p + 5.50,
                              [(0.032, 0.0), (0.042, 0.025), (0.022, 0.05), (0.030, 0.08), (0.0, 0.12)], cotes=12, ux=ux, uz=uz)
        else:
            pierre.cone(px + ux * u_pil + nx * 0.055, pz + uz * u_pil + nz * 0.055, sol_p + 5.50, sol_p + 5.62, 0.042, 0.005, 8)


if __name__ == '__main__':
    import os
    import sys
    import bpy
    import bmesh
    from mathutils import Vector

    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out_dir = os.path.abspath(args[0] if args else '.')
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    def m_uni(nom, col, rugo=0.75, metal=0.0):
        m = bpy.data.materials.new(nom)
        m.use_nodes = True
        p = m.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = (*col, 1)
        p.inputs['Roughness'].default_value = rugo
        p.inputs['Metallic'].default_value = metal
        m.diffuse_color = (*col, 1)
        return m

    class LotStandalone:
        def __init__(self, nom, mat):
            self.nom, self.mat, self.bm = nom, mat, bmesh.new()

        def _v3(self, x, z, alt):
            return Vector((x, -z, alt))

        def boite(self, x, z, alt, large, haut, prof, ux, uz):
            nx, nz = -uz, ux
            v = []
            for su, sn, sh in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
                v.append(self.bm.verts.new(self._v3(x + ux * su * large / 2 + nx * sn * prof / 2, z + uz * su * large / 2 + nz * sn * prof / 2, alt + sh * haut / 2)))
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
                        v = self.bm.verts.new(self._v3(x + nx * dn, z + nz * dn, alt))
                        anneaux.append([v])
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
                        v = self.bm.verts.new(self._v3(x, z, alt + dh))
                        anneaux.append([v])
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

        def face(self, pts):
            self.bm.faces.new([self.bm.verts.new(self._v3(*p)) for p in pts])

        def lames(self, pts_plan, profondeur, x, z, alt, ux, uz, nx, nz):
            av = [self.bm.verts.new(self._v3(x + ux * u + nx * profondeur[1], z + uz * u + nz * profondeur[1], alt + h)) for u, h in pts_plan]
            ar = [self.bm.verts.new(self._v3(x + ux * u + nx * profondeur[0], z + uz * u + nz * profondeur[0], alt + h)) for u, h in pts_plan]
            self.bm.faces.new(av)
            self.bm.faces.new(list(reversed(ar)))
            for i in range(len(av)):
                j = (i + 1) % len(av)
                self.bm.faces.new((av[i], ar[i], ar[j], av[j]))

        def cone(self, x, z, bas, haut, r1, r2=0.0, cotes=16):
            mat = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=cotes, radius1=r1, radius2=r2, depth=haut - bas)
            for v in mat['verts']:
                v.co += self._v3(x, z, (bas + haut) / 2)

        def sphere(self, x, z, alt, r, subdiv=2):
            mat = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=r)
            for v in mat['verts']:
                v.co += self._v3(x, z, alt)

        def fini(self):
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
            me = bpy.data.meshes.new(self.nom)
            self.bm.to_mesh(me)
            self.bm.free()
            ob = bpy.data.objects.new(self.nom, me)
            scene.collection.objects.link(ob)
            me.materials.append(self.mat)
            return ob

    MAT = {
        'pierre': m_uni('pierre', (0.72, 0.67, 0.58), 0.85),
        'blanc': m_uni('blanc', (0.96, 0.96, 0.94), 0.42),
        'vitre': m_uni('vitre', (0.04, 0.06, 0.08), 0.08),
        'ardoise': m_uni('ardoise', (0.14, 0.16, 0.20), 0.60),
        'brique': m_uni('brique', (0.45, 0.16, 0.11), 0.82),
        'zinc': m_uni('zinc', (0.35, 0.37, 0.39), 0.42, 0.75),
        'enduit': m_uni('enduit', (0.64, 0.54, 0.42), 0.90),
        'marche': m_uni('marche', (0.28, 0.26, 0.22), 0.90),
    }
    lots = {k: LotStandalone(k, MAT[k]) for k in ('pierre', 'blanc', 'vitre', 'ardoise', 'brique', 'zinc')}
    mur_lot = LotStandalone('enduit', MAT['enduit'])
    coupes_local = {'demo': []}
    init_lots(lots['pierre'], lots['blanc'], lots['vitre'], lots['ardoise'], lots['brique'], lots['zinc'], coupes_local)

    ux, uz, nx, nz = 1.0, 0.0, 0.0, 1.0
    # Pan de mur percé autour des 2 fenêtres et socle
    mur_lot.boite(-1.6, -0.35, 0.3, 6.4, 0.6, 0.5, ux, uz)      # allège sous les 2 fenêtres
    mur_lot.boite(-1.6, -0.35, 3.55, 6.4, 1.1, 0.5, ux, uz)     # trumeau haut au-dessus des linteaux
    mur_lot.boite(-4.35, -0.35, 1.8, 0.98, 2.4, 0.5, ux, uz)    # piédroit gauche
    mur_lot.boite(-1.55, -0.35, 1.8, 1.58, 2.4, 0.5, ux, uz)    # trumeau central
    mur_lot.boite(1.2, -0.35, 1.8, 0.88, 2.4, 0.5, ux, uz)      # piédroit droit
    mur_lot.boite(24.5, -0.35, -0.1, 62.0, 0.2, 3.5, ux, uz)    # socle étendu pour les 16 éléments

    # 1. Fenêtre RDC T4 Nord (bois + fronton triangulaire)
    fenetre('demo', -3.1, -0.1, 1.8, 1.52, 2.4, ux, uz, nx, nz, saillies=False, bois=True, rangs_bas=3, rangs_haut=1, consoles=False)
    fronton(-3.1 + nx * 0.04, -0.1 + nz * 0.04, 1.8 + 1.2 + 0.2, 1.52, ux, uz, nx, nz, tympan=True, fleuron=False)

    # 2. Fenêtre R+1 Nord (croisée pierre 1x3 / 1x1 + larmier à crossettes)
    fenetre('demo', 0.0, -0.1, 1.8, 1.52, 2.42, ux, uz, nx, nz, rangs_bas=3, rangs_haut=1, consoles=False, refend=False, larmier_crossettes=True)

    # 3. Grande lucarne Nord (Famille A)
    lucarne(3.2, -0.1, 0.0, 1.36, 1.81, 0, 0, ux, uz, nx, nz, allege=0.22)

    # 4. Balcon gothique Sud (avec pan de mur autour)
    mur_lot.boite(6.4, -0.35, 0.3, 2.6, 0.6, 0.5, ux, uz)
    mur_lot.boite(6.4, -0.35, 3.65, 2.6, 0.9, 0.5, ux, uz)
    mur_lot.boite(5.3, -0.35, 1.9, 0.5, 2.6, 0.5, ux, uz)
    mur_lot.boite(7.5, -0.35, 1.9, 0.5, 2.6, 0.5, ux, uz)
    fenetre('demo', 6.4, -0.1, 1.9, 1.45, 2.6, ux, uz, nx, nz, double=True, traverse=True, saillies=True, balcon=True)

    # 5. Lucarne gothique Sud
    lucarne(9.4, -0.1, 0.0, 1.26, 1.75, 0, 0, ux, uz, nx, nz, style='gothique')

    # 6. Lucarne à redents (baie vitrée)
    lucarne(12.2, -0.1, 0.0, 1.05, 1.55, 0, 0, ux, uz, nx, nz, style='redents_vitre')

    # 7. Lucarne épaulée
    lucarne(14.8, -0.1, 0.0, 1.05, 1.55, 0, 0, ux, uz, nx, nz, style='epaule')

    # 8. Porte (avec pan de mur autour)
    mur_lot.boite(17.6, -0.35, 3.6, 2.6, 1.0, 0.5, ux, uz)
    mur_lot.boite(16.5, -0.35, 1.55, 0.5, 3.1, 0.5, ux, uz)
    mur_lot.boite(18.7, -0.35, 1.55, 0.5, 3.1, 0.5, ux, uz)
    porte('demo', 17.6, -0.1, 0.0, 1.35, 3.1, ux, uz, nx, nz, avec_fronton=True, imposte=True)

    # 9. Lucarne de la tour octogonale (gâble doux sans pointe, amortissement en boule/vase, traverse)
    mur_lot.boite(20.6, -0.35, 0.0, 2.4, 0.3, 0.5, ux, uz)
    lots['ardoise'].boite(20.6, -0.65, 1.3, 2.4, 2.6, 0.6, ux, uz)
    lucarne(20.6, -0.1, 0.0, 0.72, 1.35, 0, 0, ux, uz, nx, nz, style='octogonale', allege=0.15)

    # 10. Tronçon de corniche à mâchicoulis (Tour octogonale : 7 consoles à 3 blocs + 6 arcs trilobés)
    mur_lot.boite(23.6, -0.30, 1.0, 2.2, 2.0, 0.4, ux, uz)
    lots['pierre'].boite(23.6, -0.10, 0.75, 2.2, 0.16, 0.18, ux, uz)   # bandeau inférieur
    p_m = (23.6 - 1.05, -0.10)
    q_m = (23.6 + 1.05, -0.10)
    machicoulis_face(lots['pierre'], lots['vitre'], lots['zinc'], p_m, q_m, alt_corniche=2.0, n_corbeaux=7)
    lots['ardoise'].boite(23.6, -0.40, 2.35, 2.2, 0.55, 0.8, ux, uz)

    # 11. Gargouille chimère (Pavillon Sud-Est : corps arqué nervuré, gouttière, tête de dragon à gueule ouverte)
    mur_lot.boite(26.6 - 0.45, -0.28, 1.0, 1.3, 2.0, 0.4, ux, uz)
    mur_lot.boite(26.6, -0.70, 1.0, 0.4, 2.0, 1.25, ux, uz)
    lots['pierre'].boite(26.6 - 0.45, -0.15, 2.0, 1.35, 0.15, 0.45, ux, uz)
    lots['pierre'].boite(26.6, -0.60, 2.0, 0.45, 0.15, 1.35, ux, uz)
    gargouille_chimere(lots['pierre'], lots['vitre'], 26.6, -0.10, 1.85, 0.707, 0.707)

    # 12. Cul-de-lampe de la tourelle de brique (cul-de-lampe tourné 6 assises + fût de brique + meurtrière)
    mur_lot.boite(29.8, -0.60, 2.0, 2.6, 4.0, 0.5, ux, uz)
    lots['pierre'].revolution(29.8, -0.10, 2.22, profil_cul_de_lampe_tourelle, cotes=28)
    lots['brique'].cone(29.8, -0.10, 2.22, 3.85, 0.90, 0.90, 32)
    lots['pierre'].cone(29.8, -0.10, 3.20, 3.32, 0.94, 0.94, 32)
    lots['vitre'].boite(29.8, -0.10 + 0.90, 3.55, 0.12, 0.55, 0.04, ux, uz)
    lots['pierre'].boite(29.8 - 0.10, -0.10 + 0.90, 3.55, 0.08, 0.65, 0.08, ux, uz)
    lots['pierre'].boite(29.8 + 0.10, -0.10 + 0.90, 3.55, 0.08, 0.65, 0.08, ux, uz)
    lots['pierre'].boite(29.8, -0.10 + 0.90, 3.90, 0.28, 0.09, 0.08, ux, uz)

    # 13. Porte d'entrée nord (planches porte_nord validées le 18 nov. 2026) : même fonction que la maquette, perron de 3 marches
    sol_pn = 0.48
    for s_ in (-1, 1):
        mur_lot.boite(34.5 + s_ * 1.215, -0.35, (sol_pn + 2.99 + 0.57) / 2, 0.97, sol_pn + 2.99 + 0.57, 0.5, ux, uz)  # piédroits
    mur_lot.boite(34.5, -0.35, sol_pn + 3.56 + 0.62, 3.4, 1.24, 0.5, ux, uz)                                       # au-dessus de l'arc
    porte_nord(34.5, -0.1, sol_pn, ux, uz, nx, nz)
    marches_lot = LotStandalone('marche', MAT['marche'])
    for l_m, pr_m, h_m in ((3.6, 1.3, 0.08), (3.2, 0.9, 0.24), (2.9, 0.5, 0.40)):
        marches_lot.boite(34.5, -0.1 + pr_m / 2, h_m, l_m, 0.16, pr_m, ux, uz)
    marches_lot.fini()

    # 14. Baies des tours rondes (planches baies_tours_rondes validées le 18 nov. 2026) : porte étroite à imposte et fenêtre
    # R+1 à meneau sans traverse, chacune sous un fronton triangulaire à médaillons (mur plat ici, courbe sur la maquette)
    for s_ in (-1, 1):
        mur_lot.boite(39.5 + s_ * 0.8625, -0.35, 1.55, 0.875, 3.1, 0.5, ux, uz)
        mur_lot.boite(39.5 + s_ * 0.9125, -0.35, 5.4, 0.775, 2.05, 0.5, ux, uz)
    mur_lot.boite(39.5, -0.35, 3.7375, 2.6, 1.275, 0.5, ux, uz)
    mur_lot.boite(39.5, -0.35, 6.8625, 2.6, 0.875, 0.5, ux, uz)
    porte('demo', 39.5, -0.1, 0.0, 0.85, 3.1, ux, uz, nx, nz, avec_fronton=True, imposte=True, tympan_fronton=True)
    fenetre('demo', 39.5, -0.1, 5.4, 1.05, 2.05, ux, uz, nx, nz, double=True, traverse=False, saillies=False)
    fronton(39.5 + nx * 0.04, -0.1 + nz * 0.04, 5.4 + 2.05 / 2 + 0.2, 1.05, ux, uz, nx, nz, tympan=True, fleuron=False)

    # 15. Souches de cheminées (planches cheminees validées) : type A du corps de logis (1,30 x 0,60 m) et type B du pavillon
    souche(43.6, -0.6, 1.3, 0.6, 3.2, ux, uz, 0.0, 'A')
    souche(45.9, -0.6, 0.55, 0.55, 2.8, ux, uz, 0.0, 'B')

    # 16. Insertion d'une grande lucarne nord dans le toit (planches lucarne_insertion validées le 18 nov. 2026), comme sur
    # chateau.py : lucarne passante posée 0,7 m sous l'égout, corniche et versant d'ardoise (52,7°) coupés au droit de la
    # lucarne (demi-largeur 0,95 m) jusqu'à +1,26 m au-dessus de l'égout ; au-dessus, le versant reprend sur toute la largeur.
    xl, base_l = 50.5, 2.6
    gout_l = base_l + 0.7
    tg_l = math.tan(math.radians(52.7))
    R_l, zt_l, demi_l = 2.4, 1.26, 0.95
    D_l, dt_l = R_l / tg_l, zt_l / tg_l
    x0_l, x1_l = xl - 2.0, xl + 2.0
    mur_lot.boite(xl, -0.35, (base_l + 0.22) / 2, 4.0, base_l + 0.22, 0.5, ux, uz)                    # mur sous l'appui
    for s_ in (-1, 1):                                                                               # mur coupé par la baie
        mur_lot.boite(xl + s_ * (0.68 + 1.32 / 2), -0.35, (base_l + 0.22 + gout_l) / 2, 1.32, gout_l - base_l - 0.22, 0.5, ux, uz)
    mur_lot.boite(xl, (-0.6 - 0.1 - D_l) / 2, gout_l / 2, 4.0, gout_l, D_l - 0.5 + 0.1 - 0.1, ux, uz)   # comble sous le versant
    for xs in (x0_l, x1_l):                                                                          # pignons du tronçon
        mur_lot.face([(xs, -0.1, gout_l), (xs, -0.1 - D_l, gout_l + R_l), (xs, -0.1 - D_l, gout_l)])
    mur_lot.face([(x0_l, -0.1 - D_l, gout_l), (x1_l, -0.1 - D_l, gout_l), (x1_l, -0.1 - D_l, gout_l + R_l), (x0_l, -0.1 - D_l, gout_l + R_l)])
    for a_, b_ in ((x0_l, xl - demi_l), (xl + demi_l, x1_l)):                                       # corniche coupée
        m_, l_c = (a_ + b_) / 2, b_ - a_
        lots['pierre'].boite(m_, -0.1, gout_l - 0.1, l_c, 0.16, 0.42, ux, uz)
        lots['pierre'].boite(m_, -0.1, gout_l + 0.05, l_c, 0.13, 0.66, ux, uz)
        lots['zinc'].boite(m_, -0.1, gout_l + 0.15, l_c, 0.05, 0.76, ux, uz)
        lots['ardoise'].face([(a_, -0.1, gout_l), (b_, -0.1, gout_l), (b_, -0.1 - D_l, gout_l + R_l), (a_, -0.1 - D_l, gout_l + R_l)])
    lots['ardoise'].face([(xl - demi_l, -0.1 - dt_l, gout_l + zt_l), (xl + demi_l, -0.1 - dt_l, gout_l + zt_l),
                          (xl + demi_l, -0.1 - D_l, gout_l + R_l), (xl - demi_l, -0.1 - D_l, gout_l + R_l)])
    lucarne(xl, -0.1, base_l, 1.36, 1.81, 0, 0, ux, uz, nx, nz, allege=0.22)

    mur_lot.fini()
    for l_ in lots.values():
        l_.fini()

    glb_path = os.path.join(out_dir, 'elements.glb')
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB')

    # Rendus rapides de contrôle (face + 3/4)
    cam_data = bpy.data.cameras.new('cam')
    cam_obj = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
    sh.show_shadows, sh.show_cavity = True, True
    sh.cavity_type = 'BOTH'
    scene.display.render_aa = '8'
    scene.render.resolution_x, scene.render.resolution_y = 1400, 800
    scene.world = bpy.data.worlds.new('W')
    scene.world.color = (0.78, 0.82, 0.86)

    for nom, loc, cible in (
        ('elements-face.png', (0.0, -10.5, 2.2), (0.0, 0.0, 1.8)),
        ('elements-3quart.png', (7.5, -8.5, 3.8), (0.0, 0.0, 1.8)),
        ('nouveaux-face.png', (12.0, -14.5, 2.2), (12.0, 0.0, 1.8)),
        ('sculptures-face.png', (25.0, -14.5, 2.2), (25.0, 0.0, 1.8)),
        ('sculptures-3quart.png', (28.5, -10.5, 3.5), (25.0, 0.0, 1.8)),
        ('nouveaux-18nov-face.png', (40.0, -17.0, 3.4), (40.0, 0.0, 3.2)),
        ('nouveaux-18nov-3quart.png', (45.5, -12.5, 5.0), (40.0, 0.0, 3.0)),
        ('porte-nord-face.png', (34.5, -10.5, 3.6), (34.5, 0.0, 3.5)),
        ('porte-nord-3quart.png', (38.8, -8.5, 4.4), (34.5, 0.0, 3.7)),
        ('lucarne-insertion-3quart.png', (54.5, -6.5, 6.0), (50.5, -0.8, 3.8)),
    ):
        cam_obj.location = Vector(loc)
        cam_obj.rotation_euler = (Vector(cible) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, nom)
        bpy.ops.render.render(write_still=True)
    print('ELEMENTS 3D OK:', glb_path)
