"""Petit serveur web local pour prévisualiser le projet dans le navigateur.

Pas indispensable : un double-clic sur plan-masse/index.html suffit. Il sert
surtout aux tests automatiques. Le serveur standard de Python
(« py -m http.server ») coupait certains fichiers avant la fin sous Windows ;
celui-ci envoie chaque fichier d'un seul bloc et interdit la mise en cache.

Usage (depuis la racine du projet) :  py plan-masse/outils/serveur_local.py
puis ouvrir http://localhost:8765/plan-masse/index.html
"""
import http.server, json, os, re, shutil, socket, sys, time, urllib.parse

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Le port : la variable d'environnement PORT (posée par l'aperçu de Claude quand 8765 est déjà pris),
# sinon le premier argument, sinon 8765.
PORT = int(os.environ.get('PORT') or (sys.argv[1] if len(sys.argv) > 1 else 8765))


CIBLE = os.path.join(RACINE, 'plan-masse', 'zones.json')
GARDE = os.path.join(RACINE, 'prive', 'zones-sauvegardes')


def lire_json(chemin, defaut):
    try:
        with open(chemin, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def lire_zones():
    with open(CIBLE, encoding='utf-8') as f:
        return json.load(f)


def chemin_version(version):
    return os.path.join(GARDE, 'versions', re.sub(r'[^0-9A-Za-z]+', '-', str(version)) + '.json')


def garder_version(donnees):
    chemin = chemin_version(donnees.get('version'))
    if not os.path.exists(chemin):
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, 'w', encoding='utf-8') as f:
            json.dump(donnees, f, ensure_ascii=False)


def ecrire_zones(donnees):
    with open(CIBLE, 'w', encoding='utf-8') as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    with open(os.path.join(RACINE, 'plan-masse', 'zones.js'), 'w', encoding='utf-8') as f:
        f.write('// Fichier généré à partir de zones.json : ne pas modifier à la main.\nwindow.ZONES = ')
        json.dump(donnees, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')


def fusionner(base, page, disque):
    """Fusion zone par zone. base : la version dont la page est partie ; page : ce qu'elle enregistre ;
    disque : le fichier actuel. Une zone que la page a modifiée, ajoutée ou supprimée garde le choix de la page ;
    pour toutes les autres, c'est le disque qui compte."""
    cle = lambda f: f['properties']['id']
    B, P = {cle(f): f for f in base['features']}, {cle(f): f for f in page['features']}
    vus, sortie, en_double = set(), [], []
    for f in disque['features']:
        i = cle(f)
        vus.add(i)
        if i in P:
            if i in B:
                sortie.append(P[i] if P[i] != B[i] else f)
            else:                                   # même numéro créé des deux côtés
                sortie.append(f)
                if P[i] != f:
                    en_double.append(P[i])
        elif i not in B:
            sortie.append(f)                        # ajoutée sur le disque
    for i, f in P.items():
        if i not in vus and (i not in B or f != B[i]):
            sortie.append(f)                        # ajoutée par la page, ou modifiée par elle et retirée du disque
    numero = max([int(cle(f)[1:]) for f in sortie if cle(f)[1:].isdigit()] or [0])
    for f in en_double:
        numero += 1
        f['properties']['id'] = 'z%03d' % numero
        sortie.append(f)
    types = list(page['types']) + [t for t in disque['types'] if t['id'] not in {u['id'] for u in page['types']}]
    return dict(disque, version=page.get('version'), types=types, features=sortie)


class Gestionnaire(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'      # garde la connexion ouverte : évite les coupures

    def __init__(self, *a, **k):
        super().__init__(*a, directory=RACINE, **k)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_GET(self):
        # Quand la page de l'éditeur charge les zones, on garde une copie de cette version : elle servira de
        # point de départ si le fichier change sur le disque avant le prochain enregistrement (voir do_POST).
        if self.path.split('?')[0] == '/plan-masse/zones.js':
            try:
                garder_version(lire_zones())
            except (OSError, ValueError):
                pass
        super().do_GET()

    def do_POST(self):
        """Enregistrement de l'éditeur de zones (plan-masse/zones.html) : seul fichier que le serveur accepte
        d'écrire. Il écrit zones.json (la référence) et zones.js (la copie lue par la page), après avoir gardé
        l'ancienne version dans prive/zones-sauvegardes/.

        Si zones.json a changé sur le disque depuis que la page l'a chargé (une correction faite par Claude
        pendant que Hugues travaillait), on ne l'écrase pas : on fusionne zone par zone. La page dit de quelle
        version elle est partie (en-tête X-Base-Version)."""
        origine = self.headers.get('Origin')
        if self.path != '/plan-masse/zones.json' or (origine and origine not in (
                f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}')):
            return self.send_error(403)
        try:
            donnees = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 20_000_000)))
            assert isinstance(donnees['features'], list) and isinstance(donnees['types'], list)
        except Exception:
            return self.send_error(400, 'Fichier de zones invalide')
        fusionne = False
        if os.path.exists(CIBLE):
            disque = lire_zones()
            os.makedirs(GARDE, exist_ok=True)
            shutil.copy2(CIBLE, os.path.join(GARDE, time.strftime('zones-%Y-%m-%d-%Hh%Mm%S.json')))
            # Version de départ de la page ; une page ancienne ne la dit pas : on prend le dernier enregistrement.
            depart = urllib.parse.unquote(self.headers.get('X-Base-Version') or '') or lire_json(
                os.path.join(GARDE, 'dernier-enregistrement.json'), {}).get('version')
            if depart and depart != disque.get('version'):
                base = lire_json(chemin_version(depart), None)
                if base is not None:
                    donnees = fusionner(base, donnees, disque)
                    fusionne = True
        ecrire_zones(donnees)
        garder_version(donnees)
        with open(os.path.join(GARDE, 'dernier-enregistrement.json'), 'w', encoding='utf-8') as f:
            json.dump(donnees, f, ensure_ascii=False)
        corps = json.dumps({'ok': True, 'fusion': fusionne, 'donnees': donnees if fusionne else None},
                           ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def copyfile(self, source, outputfile):
        outputfile.write(source.read())   # tout le fichier d'un coup
        outputfile.flush()

    def finish(self):
        # Sous Windows, fermer la connexion trop vite fait perdre la fin des gros
        # fichiers. On signale d'abord « j'ai fini d'envoyer », puis on attend
        # que le navigateur ferme de son côté.
        super().finish()
        try:
            self.connection.shutdown(socket.SHUT_WR)
            self.connection.settimeout(2)
            while self.connection.recv(4096):
                pass
        except OSError:
            pass


http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Gestionnaire).serve_forever()
