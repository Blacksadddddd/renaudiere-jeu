"""Cherche le décalage latéral des deux rangées d'ifs qui explique le mieux les photos du perron et de la lucarne
(appareil tenu à sa place). Lancer depuis maquette-3d/outils. Résultat du 13 nov. 2026 : rangées ~1,2 m plus serrées
que le LiDAR (écart 9,2 -> 2,6 px), partage entre les rangées non déterminé par les photos."""
import json, sys, math, numpy as np, os
sys.path.insert(0, os.getcwd())
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
import io, contextlib
import caler_photo as cp
base = json.load(open('photos-points.json', encoding='utf-8'))
# direction perpendiculaire à l'allée (cap -16°) : vers l'est
cap = math.radians(-16.0); perp = np.array([math.cos(cap), -math.sin(cap)])   # (est, nord) unitaire, vers l'est
def score(de, dw):
    tot, n = 0.0, 0
    for k in ('ifs-perron', 'ifs-lucarne'):
        cfg = json.loads(json.dumps(base[k]))
        for q in cfg['points']:
            if q['nom'].startswith('if est'): q['monde'][0] += de * perp[0]; q['monde'][1] += de * perp[1]
            if q['nom'].startswith('if ouest'): q['monde'][0] += dw * perp[0]; q['monde'][1] += dw * perp[1]
        with contextlib.redirect_stdout(io.StringIO()):
            r = cp.caler(k, cfg)
        U = np.array([[np.nan if v is None else v for v in q['px']] for q in cfg['points']], float)
        P = np.array([q['px'] for q in r['points']])
        e = (P - U)[~np.array([q.get('controle', False) for q in cfg['points']])]
        tot += np.nansum(e ** 2); n += np.sum(~np.isnan(e))
    return math.sqrt(tot / n)
best = []
for de in np.arange(-1.0, 0.41, 0.2):
    for dw in np.arange(-0.4, 1.61, 0.2):
        best.append((score(de, dw), de, dw))
best.sort()
for s, de, dw in best[:6]: print("écart %.2f px : rangée est %+.1f m, rangée ouest %+.1f m (vers l'est +)" % (s, de, dw))
print("sans décalage : %.2f px" % score(0, 0))
