// Petit serveur pour le jeu de kart, sans aucune dépendance à installer (seulement Node.js).
//   node jeux/kart/serveur.js        puis ouvrir http://localhost:8090/
// Deux rôles :
//  1. servir les fichiers du jeu, et SEULEMENT ceux-là (liste blanche ci-dessous) : le dépôt
//     contient des plans et des photos privés qui ne doivent pas sortir, même via un tunnel ;
//  2. relayer les positions des karts entre joueurs (WebSocket sur /ws).
const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const PORT = Number(process.env.PORT || process.argv[2] || 8090);
const RACINE = path.resolve(__dirname, '..', '..');
const AUTORISES = [
  /^\/jeux\/kart\/[\w-]+\.(html|js)$/,
  /^\/maquette-3d\/donnees\.js$/,
  /^\/maquette-3d\/VERSION$/,
  /^\/jeux\/kart\/sons\/[\w-]+\.(ogg|mp3)$/,
  /^\/maquette-3d\/blender\/[\w-]+\.glb$/,
];
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.glb': 'model/gltf-binary', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '': 'text/plain; charset=utf-8' };

const serveur = http.createServer((req, res) => {
  let chemin;
  try { chemin = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { res.writeHead(400); return res.end(); }
  if (chemin === '/' || chemin === '/jeux/kart') { res.writeHead(302, { Location: '/jeux/kart/' }); return res.end(); }
  if (chemin.endsWith('/')) chemin += 'index.html';
  if (!AUTORISES.some(r => r.test(chemin)) || serveurExclu(chemin)) { res.writeHead(404); return res.end('Introuvable'); }
  const fichier = path.join(RACINE, chemin);
  const type = TYPES[path.extname(fichier)] || 'application/octet-stream';
  if (COMPRESSIBLE.test(fichier)) {
    // Code et modèles 3D : envoyés compressés, et pas du tout si le navigateur a déjà la bonne version
    return preparer(fichier).then(f => {
      if (req.headers['if-none-match'] === f.etag) { res.writeHead(304, { ETag: f.etag, 'Cache-Control': 'no-cache' }); return res.end(); }
      const accepte = req.headers['accept-encoding'] || '';
      const [corps, codage] = /\bbr\b/.test(accepte) ? [f.br, 'br'] : /\bgzip\b/.test(accepte) ? [f.gz, 'gzip'] : [f.brut, null];
      res.writeHead(200, { 'Content-Type': type, 'Content-Length': corps.length, ETag: f.etag, 'Cache-Control': 'no-cache', Vary: 'Accept-Encoding', ...(codage && { 'Content-Encoding': codage }) });
      res.end(corps);
    }, () => { res.writeHead(404); res.end('Introuvable'); });
  }
  fs.readFile(fichier, (err, data) => {
    if (err) { res.writeHead(404); return res.end('Introuvable'); }
    // Sons et musiques (déjà compressés en Ogg) : gardés par le navigateur tant qu'ils n'ont pas changé
    const etag = `"${data.length}-${crypto.createHash('sha1').update(data).digest('hex').slice(0, 12)}"`;
    if (req.headers['if-none-match'] === etag) { res.writeHead(304, { ETag: etag, 'Cache-Control': 'no-cache' }); return res.end(); }
    // Musique : le navigateur la lit par morceaux (requêtes « Range ») pour la jouer en flux et en boucle
    const plage = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
    if (plage && (plage[1] || plage[2])) {
      const debut = plage[1] ? +plage[1] : Math.max(0, data.length - +plage[2]);
      const fin = plage[1] && plage[2] ? Math.min(+plage[2], data.length - 1) : data.length - 1;
      if (debut >= data.length || debut > fin) { res.writeHead(416, { 'Content-Range': `bytes */${data.length}` }); return res.end(); }
      res.writeHead(206, { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${debut}-${fin}/${data.length}`, 'Content-Length': fin - debut + 1, ETag: etag, 'Cache-Control': 'no-cache' });
      return res.end(data.subarray(debut, fin + 1));
    }
    res.writeHead(200, { 'Cache-Control': 'no-cache', ETag: etag, 'Content-Type': type, 'Accept-Ranges': 'bytes' });
    res.end(data);
  });
});
const serveurExclu = chemin => chemin === '/jeux/kart/serveur.js';

// --- Compression et cache (v2.15.0) ------------------------------------------------------------
// Chaque arrivée téléchargeait 19 Mo (modèles 3D et code envoyés bruts, « no-store »). Compressés en Brotli, c'est
// environ 5 Mo, sans rien perdre (le navigateur décompresse à l'identique). L'étiquette ETag (taille + date du
// fichier) permet au navigateur de garder ce qu'il a déjà : à la visite suivante, le serveur répond « 304, rien de
// neuf » et rien n'est retéléchargé. Un fichier modifié change d'étiquette : il est recompressé et renvoyé.
// Brotli au plus fort (niveau 11) prend ~27 s pour le château : on sert d'abord un niveau 5 (moins de 0,3 s),
// remplacé par le niveau 11 quand il est prêt, en tâche de fond (le jeu n'est jamais bloqué).
const zlib = require('zlib');
const { promisify } = require('util');
const brotli = promisify(zlib.brotliCompress), gzip = promisify(zlib.gzip);
const COMPRESSIBLE = /\.(html|js|glb)$|[\\/]VERSION$/;
const prets = new Map();   // fichier -> { cle, promesse de { etag, brut, br, gz } }
let fileLente = Promise.resolve();
const optionsBr = (q, taille) => ({ params: { [zlib.constants.BROTLI_PARAM_QUALITY]: q, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: taille } });
function preparer(fichier) {
  return fs.promises.stat(fichier).then(st => {
    const cle = `${st.size}-${Math.round(st.mtimeMs)}`, deja = prets.get(fichier);
    if (deja && deja.cle === cle) return deja.promesse;
    const promesse = fs.promises.readFile(fichier).then(async brut => {
      const [br, gz] = await Promise.all([brotli(brut, optionsBr(5, brut.length)), gzip(brut, { level: 9 })]);
      const f = { etag: `"${cle}"`, brut, br, gz };
      // Puis la meilleure compression, en tâche de fond et une à la fois (le serveur garde de quoi lire les
      // sons et relayer les karts) ; même contenu, même étiquette
      fileLente = fileLente.then(() => brotli(brut, optionsBr(11, brut.length))).then(mieux => { if (mieux.length < f.br.length) f.br = mieux; }, () => {});
      return f;
    });
    prets.set(fichier, { cle, promesse });
    promesse.catch(() => prets.delete(fichier));
    return promesse;
  });
}
// Au démarrage : on prépare déjà les modèles 3D et le code, pour que le premier joueur n'attende pas
for (const dossier of ['maquette-3d/blender', 'jeux/kart']) {
  fs.readdir(path.join(RACINE, dossier), (err, noms) => {
    for (const n of noms || []) {
      const chemin = `/${dossier}/${n}`;
      if (AUTORISES.some(r => r.test(chemin)) && !serveurExclu(chemin)) preparer(path.join(RACINE, dossier, n)).catch(() => {});
    }
  });
}
preparer(path.join(RACINE, 'maquette-3d', 'donnees.js')).catch(() => {});

// --- Multijoueur : WebSocket minimal (messages texte JSON) --------------------------------
const COULEURS = [0xd23a2a, 0x2a6fd2, 0xf2c230, 0x2fae4e, 0x9b4fd6, 0xf07a1a, 0x1fb5b5, 0xe85aa8];
const VEHICULES = ['kart', 'tondeuse-deere', 'tondeuse-kubota', 'tracteur-deere', 'tracteur-kubota', 'tracteur-ford']; // voir vehicules.js
// Véhicule par défaut selon l'ordre d'arrivée (Hugues, 19 nov.) : le premier libre de cette liste
const ORDRE_VEHICULES = ['tondeuse-deere', 'tracteur-deere', 'tondeuse-kubota', 'tracteur-kubota', 'tracteur-ford', 'kart'];
const joueurs = new Map(); // id -> { socket, nom, couleur, dernierEtat }
let prochainId = 1;
// Peaux de banane posées sur la piste (cadeaux.js) : id -> { id, x, z, par }. Au plus 40 : la plus ancienne part.
const bananes = new Map();
const MAX_BANANES = 40;
// Fruits mangés (fruits.js) : numéro -> instant (ms) où il repousse
const fruits = new Map(), REPOUSSE_FRUIT = 25000;
const fruitsManges = () => [...fruits].filter(([, t]) => t > Date.now()).map(([i, t]) => [i, t - Date.now()]);

serveur.on('upgrade', (req, socket) => {
  if (new URL(req.url, 'http://x').pathname !== '/ws' || !req.headers['sec-websocket-key']) return socket.destroy();
  const cle = crypto.createHash('sha1').update(req.headers['sec-websocket-key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
  socket.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n' + `Sec-WebSocket-Accept: ${cle}\r\n\r\n`);
  socket.setNoDelay(true);

  const id = prochainId++;
  const utilisees = new Set([...joueurs.values()].map(j => j.couleur));
  const couleur = COULEURS.find(c => !utilisees.has(c)) ?? COULEURS[id % COULEURS.length];
  const pris = new Set([...joueurs.values()].map(j => j.vehicule));
  const vehicule = ORDRE_VEHICULES.find(v => !pris.has(v)) ?? ORDRE_VEHICULES[joueurs.size % ORDRE_VEHICULES.length];
  const joueur = { socket, nom: `Pilote ${id}`, couleur, vehicule, pv: 5, dernierEtat: null };
  joueurs.set(id, joueur);
  envoyer(socket, { t: 'bienvenue', id, couleur, vehicule, records, dernier: dernierPodium, fruits: fruitsManges(), fantome, enCourse: occupe(), bananes: [...bananes.values()], autres: [...joueurs].filter(([i]) => i !== id).map(([i, j]) => ({ id: i, nom: j.nom, couleur: j.couleur, vehicule: j.vehicule, pv: j.pv, etat: j.dernierEtat })) });
  diffuser(id, { t: 'arrivee', id, nom: joueur.nom, couleur, vehicule });
  console.log(`+ joueur ${id} (${joueurs.size} en ligne)`);

  let tampon = Buffer.alloc(0);
  let fragmento = null;
  socket.on('data', morceau => {
    tampon = Buffer.concat([tampon, morceau]);
    for (;;) {
     const trame = lireTrame(tampon);
if (!trame) {
  if (tampon.length > 10000) {
    console.log('TRAME FANTOME INCOMPLETE :', tampon.length);
  }
  break;
}
if (trame.donnees.length > 10000) {
  console.log('TRAME FANTOME DECODEE :', trame.donnees.length);
}
      tampon = tampon.subarray(trame.taille);
      if (trame.code === 8) return socket.end();                           // fermeture
      if (trame.code === 9) { socket.write(trame_(10, trame.donnees)); continue; } // ping -> pong
      let donnees;

if (trame.code === 1) {
  if (trame.fin) {
    donnees = trame.donnees;
  } else {
    fragmento = Buffer.from(trame.donnees);
    continue;
  }
} else if (trame.code === 0) {
  if (!fragmento) continue;
  fragmento = Buffer.concat([fragmento, trame.donnees]);
  if (!trame.fin) continue;
  donnees = fragmento;
  fragmento = null;
} else {
  continue;
}

let msg;
try {
  msg = JSON.parse(donnees.toString('utf8'));
} catch {
  continue;
}
      if (msg.t !== 'etat') console.log('MESSAGE CLIENT REÇU :', msg.t);
      if (msg.t === 'fantome') {
  console.log('DIAGNOSTIC FANTOME :', {
    temps: msg.temps,
    test: msg.test,
    tempsMinimum: TEMPS_MIN,
    tempsValide: Number.isFinite(msg.temps) && msg.temps >= TEMPS_MIN,
    nombrePoints: msg.points?.length,
    pointsValides: Array.isArray(msg.points) && msg.points.every(p => Array.isArray(p) && p.length === 8 && p.every(Number.isFinite)),
    fantomeActuel: fantome?.temps ?? null
  });
}
      if (msg.t === 'etat' && Array.isArray(msg.e)) {
        joueur.dernierEtat = msg.e;
        // s : heure d'envoi (horloge du joueur), pour que les autres l'affichent au bon rythme (reseau.js)
        diffuser(id, Number.isFinite(msg.s) ? { t: 'etat', id, e: msg.e, s: msg.s } : { t: 'etat', id, e: msg.e });
      } else if (msg.t === 'choc' && joueurs.has(msg.a) && Array.isArray(msg.dv) && msg.dv.length === 2) {
        // Poussée calculée par le tamponneur, transmise au seul kart tamponné (bornée par sécurité)
        const dv = msg.dv.map(v => Math.max(-40, Math.min(40, Number(v) || 0)));
        envoyer(joueurs.get(msg.a).socket, { t: 'choc', de: id, dv });
      } else if (msg.t === 'nom' && typeof msg.nom === 'string') {
        joueur.nom = msg.nom.replace(/[<>]/g, '').trim().slice(0, 20) || joueur.nom;
        diffuser(null, { t: 'nom', id, nom: joueur.nom });
      } else if (msg.t === 'vehicule' && VEHICULES.includes(msg.v)) {
        joueur.vehicule = msg.v;
        diffuser(id, { t: 'vehicule', id, v: msg.v });
      } else if (msg.t === 'lancer') lancerCourse(id);
      else if (msg.t === 'lancer-chasse') lancerChasse(id);
      else if (msg.t === 'lancer-bataille') lancerBataille(id);
      else if (msg.t === 'lancer-loup') lancerLoup(id, socket);
      else if (msg.t === 'lancer-police') lancerPolice(id, socket);
      // Bataille de cœurs : plus de cœurs, on est éliminé
      else if (msg.t === 'elimine' && bataille?.vivants.delete(id)) {
        bataille.elimines.push(id);
        diffuser(null, { t: 'bataille-elimine', id, restants: bataille.vivants.size });
        verifierFinBataille();
      }
      // Mistigri : le mistigri dit qui il a touché (2 s de répit après chaque passage)
      else if (msg.t === 'loup-touche' && loup && loup.chat === id && loup.participants.has(msg.a) && Date.now() >= loup.depart
        && Date.now() - loup.depuis > 2000) passerLoup(msg.a);
      // Policiers / Voleurs (Contagion) : un policier touche un voleur → le voleur devient policier
      else if (msg.t === 'police-capture' && police && police.policiers.has(id) && police.voleurs.has(msg.a)
        && Date.now() >= police.depart) capturerVoleur(id, msg.a);
      // Fantôme du meilleur tour : la trajectoire du record, gardée dans prive/

      else if (msg.t === 'fantome' && !msg.test && Number.isFinite(msg.temps) && msg.temps >= TEMPS_MIN && Array.isArray(msg.points)
        && msg.points.length > 10 && msg.points.length < 6000 && msg.points.every(p => Array.isArray(p) && p.length === 8 && p.every(Number.isFinite))
        && (!fantome || msg.temps < fantome.temps)) {
        console.log('Message fantôme reçu du joueur', joueur.nom);
        fantome = { nom: joueur.nom, vehicule: joueur.vehicule, temps: msg.temps, points: msg.points };
        diffuser(null, { t: 'fantome', fantome });
        fs.mkdir(path.dirname(FICHIER_FANTOME), { recursive: true }, () => fs.writeFile(FICHIER_FANTOME, JSON.stringify(fantome), () => {}));
sauvegarderGitHub('jeux/kart/fantome-record.json', fantome, 'Sauvegarder le fantôme du record');
      }
      // Fruits partagés (fruits.js) : le premier qui demande un fruit le mange ; il revient 25 s plus tard
      else if (msg.t === 'manger' && Number.isInteger(msg.i) && msg.i >= 0 && msg.i < 1000) {
        const reste = (fruits.get(msg.i) || 0) - Date.now();
        if (reste > 0) envoyer(socket, { t: 'mange', i: msg.i, ok: false, dans: reste });
        else {
          fruits.set(msg.i, Date.now() + REPOUSSE_FRUIT);
          envoyer(socket, { t: 'mange', i: msg.i, ok: true, dans: REPOUSSE_FRUIT });
          diffuser(id, { t: 'fruit-mange', i: msg.i, dans: REPOUSSE_FRUIT });
        }
      }
      // Points de vie (vie.js) : relayés pour la liste des pilotes
      else if (msg.t === 'pv' && Number.isInteger(msg.pv) && msg.pv >= 0 && msg.pv <= 5) { joueur.pv = msg.pv; diffuser(id, { t: 'pv', id, pv: msg.pv }); }
      // Sorti de la course : 1 minute sans passer de porte (circuit.js)
      else if (msg.t === 'abandon' && course?.participants.delete(id)) { diffuser(null, { t: 'abandon', id }); verifierFinCourse(); }
      // Course aux portails : un portail de plus (le compte ne peut monter que d'un à la fois)
      else if (msg.t === 'portail' && chasse?.scores.has(id) && Date.now() >= chasse.depart && (msg.n | 0) === chasse.scores.get(id) + 1) {
        chasse.scores.set(id, msg.n | 0);
        diffuser(null, { t: 'chasse-avance', id, n: msg.n | 0 });
        if (msg.n >= BUT_CHASSE) finirChasse(id);
      }
      else if (msg.t === 'avance' && course?.participants.has(id)) {
        diffuser(id, { t: 'avance', id, tour: msg.tour | 0, porte: msg.porte | 0, temps: Number(msg.temps) || 0 });
      } else if (msg.t === 'arrivee' && course?.participants.has(id) && !course.arrivees.some(a => a.id === id)) {
        const temps = Number(msg.temps);
        if (!(temps >= TEMPS_MIN * course.tours)) continue;
        course.arrivees.push({ id, nom: joueur.nom, vehicule: joueur.vehicule, temps });
        diffuser(null, { t: 'arrive', id, temps, place: course.arrivees.length });
        // Les retardataires ont encore 60 s pour finir
        if (course.arrivees.length === 1) course.minuteur = setTimeout(finirCourse, 60000);
        verifierFinCourse();
        console.log('TOUR REÇU :', joueur.nom, msg.temps);
      } else if (msg.t === 'tour') noterTour(joueur.nom, joueur.vehicule, Number(msg.temps));
      else if (msg.t === 'banane' && typeof msg.id === 'string' && msg.id.length <= 24 && Number.isFinite(msg.x) && Number.isFinite(msg.z)) {
        const b = { id: msg.id, x: msg.x, z: msg.z, par: id };
        bananes.set(b.id, b);
        if (bananes.size > MAX_BANANES) {
          const vieille = bananes.keys().next().value;
          bananes.delete(vieille); diffuser(null, { t: 'banane-retiree', id: vieille });
        }
        diffuser(id, { t: 'banane', ...b });
      } else if (msg.t === 'banane-touchee' && bananes.delete(msg.id)) {
        // Tout le monde entend la glissade (Hugues, 19 nov.) : on dit aussi qui a glissé
        diffuser(id, { t: 'banane-retiree', id: msg.id, touche: id });
      }
      // Une noix ou un marron a fait exploser une banane : elle disparaît chez tout le monde, avec une explosion
      else if (msg.t === 'banane-detruite' && bananes.delete(msg.id)) diffuser(id, { t: 'banane-retiree', id: msg.id, explosion: true });
      // Noix, marrons, châtaignes (cadeaux.js) : le lanceur calcule la trajectoire et envoie la position
      // 20 fois par seconde ; celui qui est touché le dit, le serveur prévient tout le monde.
      else if (msg.t === 'proj' && typeof msg.id === 'string' && msg.id.length <= 24 && ['noix', 'marron', 'chataigne'].includes(msg.k)
        && [msg.x, msg.y, msg.z].every(Number.isFinite)) {
        diffuser(id, { t: 'proj', id: msg.id, k: msg.k, x: msg.x, y: msg.y, z: msg.z, par: id });
      } else if (msg.t === 'proj-fin' && typeof msg.id === 'string') diffuser(id, { t: 'proj-fin', id: msg.id });
      else if (msg.t === 'proj-touche' && typeof msg.id === 'string') diffuser(id, { t: 'proj-fin', id: msg.id, touche: id });
      // Le lanceur a vu son projectile toucher un autre kart : tout le monde le sait, la victime fait son tête-à-queue
      else if (msg.t === 'proj-frappe' && typeof msg.id === 'string' && joueurs.has(msg.a))
        diffuser(id, { t: 'proj-fin', id: msg.id, touche: msg.a, par: id, k: ['noix', 'marron', 'chataigne'].includes(msg.k) ? msg.k : undefined });
      // Klaxon : relayé aux autres (au plus un toutes les 0,3 s par joueur)
      else if (msg.t === 'klaxon' && Date.now() - (joueur.dernierKlaxon || 0) > 300) { joueur.dernierKlaxon = Date.now(); diffuser(id, { t: 'klaxon', id }); }
      // Messagerie : texte court ; les joueurs l'affichent comme du texte brut (textContent), sans risque de balises
      else if (msg.t === 'chat' && typeof msg.texte === 'string') {
        const texte = msg.texte.trim().slice(0, 140);
        if (texte) diffuser(null, { t: 'chat', id, nom: joueur.nom, texte });
      }
    }
    if (tampon.length > 1 << 20) socket.destroy(); // protection : message trop gros
  });
  const depart = () => {
    if (!joueurs.delete(id)) return;
    diffuser(id, { t: 'depart', id });
    console.log(`- joueur ${id} (${joueurs.size} en ligne)`);
    if (course?.participants.delete(id)) verifierFinCourse();
    if (chasse?.scores.delete(id)) verifierFinChasse();
    if (bataille?.vivants.delete(id)) verifierFinBataille();
    if (loup?.participants.delete(id)) {
      if (loup.participants.size < 2) finirLoup();
      else if (loup.chat === id) passerLoup([...loup.participants][Math.floor(Math.random() * loup.participants.size)]);
    }
    if (police?.participants.delete(id)) {
      police.policiers.delete(id); police.voleurs.delete(id);
      if (police.participants.size < 2 || !police.voleurs.size) finirPolice('policiers');
      else if (!police.policiers.size) {
        const nouveau = [...police.voleurs][Math.floor(Math.random() * police.voleurs.size)];
        police.voleurs.delete(nouveau); police.policiers.add(nouveau);
        diffuser(null, { t: 'police-capture', voleur: nouveau, par: null, policiers: [...police.policiers], voleurs: [...police.voleurs] });
      }
    }
  };
  socket.on('close', depart);
  socket.on('error', depart);
});

// --- Courses en direct et classement des meilleurs tours -----------------------------------
// Une course à la fois : celui qui la lance embarque tous les joueurs connectés. Chaque
// navigateur chronomètre son propre kart et annonce ses passages ; le serveur arbitre l'arrivée.
const TOURS = 3, TEMPS_MIN = 15, DECOMPTE = 5000;
let course = null; // { participants: Set, arrivees: [], tours, minuteur, limite }
// Podium de la dernière course (circuit ou portails), montré à tous, même à ceux qui arrivent après (Hugues, 19 nov.)
let dernierPodium = null; // { genre: 'course' | 'portails', podium: [{ id, nom, vehicule, temps | n }] }
function lancerCourse(parQui) {
  if (occupe()) return;
  const participants = [...joueurs.keys()];
  course = { participants: new Set(participants), arrivees: [], tours: TOURS, minuteur: null, nombre: participants.length };
  // Nouvelle course : piste nettoyée de ses peaux de banane
  bananes.clear(); diffuser(null, { t: 'bananes', liste: [] });
  course.limite = setTimeout(finirCourse, DECOMPTE + 5 * 60000); // 5 minutes après le départ, la course se termine quoi qu'il arrive (Hugues)
  diffuser(null, { t: 'course', dans: DECOMPTE, tours: TOURS, participants, par: parQui });
  console.log(`Course lancée par ${parQui} (${participants.length} pilotes)`);
}
// La course s'arrête quand tout le monde est arrivé, ou quand il ne reste plus qu'un pilote en piste
// (Hugues, 19 nov. soir) ; une course lancée seul va, elle, jusqu'à l'arrivée.
function verifierFinCourse() {
  if (!course) return;
  const enPiste = [...course.participants].filter(id => !course.arrivees.some(a => a.id === id));
  if (!enPiste.length || (course.nombre >= 2 && enPiste.length <= 1)) finirCourse();
}
function finirCourse() {
  if (!course) return;
  clearTimeout(course.minuteur); clearTimeout(course.limite);
  if (course.arrivees.length) dernierPodium = { genre: 'course', podium: course.arrivees.slice(0, 3) };
  diffuser(null, { t: 'fin', resultats: course.arrivees, dernier: dernierPodium });
  course = null;
}

// --- Mini-jeu : la course aux portails (Hugues, 19 nov.) -------------------------------------
// Tout le monde part de la grille ; le premier à franchir 6 portails différents gagne (Hugues, 19 nov.). Chaque navigateur compte
// ses portails et les annonce un par un ; le serveur tient les scores et désigne le gagnant.
const BUT_CHASSE = 6, DUREE_CHASSE = 5 * 60000;
let chasse = null; // { scores: Map id -> n, depart, nombre, limite }
function lancerChasse(parQui) {
  if (occupe()) return;
  const participants = [...joueurs.keys()];
  chasse = { scores: new Map(participants.map(i => [i, 0])), depart: Date.now() + DECOMPTE, nombre: participants.length };
  chasse.limite = setTimeout(() => finirChasse(null), DECOMPTE + DUREE_CHASSE);
  bananes.clear(); diffuser(null, { t: 'bananes', liste: [] });
  diffuser(null, { t: 'chasse', dans: DECOMPTE, but: BUT_CHASSE, participants, par: parQui });
  console.log(`Course aux portails lancée par ${parQui} (${participants.length} pilotes)`);
}
// Seul en lice après les départs des autres : il gagne
function verifierFinChasse() {
  if (chasse && (!chasse.scores.size || (chasse.nombre >= 2 && chasse.scores.size <= 1))) finirChasse(null);
}
// gagnant : celui qui a atteint le but, sinon (temps écoulé) le meilleur score
function finirChasse(gagnant) {
  if (!chasse) return;
  clearTimeout(chasse.limite);
  const scores = [...chasse.scores].map(([i, n]) => ({ id: i, nom: joueurs.get(i)?.nom ?? '?', vehicule: joueurs.get(i)?.vehicule, n })).sort((a, b) => b.n - a.n);
  if (gagnant == null && scores.length && scores[0].n > 0 && (scores.length < 2 || scores[0].n > scores[1].n)) gagnant = scores[0].id;
  if (scores.some(s => s.n > 0)) dernierPodium = { genre: 'portails', podium: scores.filter(s => s.n > 0).slice(0, 3) };
  diffuser(null, { t: 'chasse-fin', gagnant, scores, dernier: dernierPodium });
  chasse = null;
}

// Un seul jeu à la fois : course, course aux portails, bataille de cœurs, mistigri ou policiers/voleurs
const occupe = () => !!(course || chasse || bataille || loup || police);

// --- Bataille de cœurs (Hugues, 20 nov.) ------------------------------------------------------
// Tout le monde part de la grille avec 5 cœurs ; les objets, les gros chocs et les ragondins en retirent.
// Plus de cœurs : éliminé (le navigateur l'annonce). Le dernier en vie gagne ; au bout de 4 minutes,
// celui qui a le plus de cœurs (si personne d'autre n'en a autant).
const DUREE_BATAILLE = 4 * 60000;
let bataille = null; // { vivants: Set, elimines: [], nombre, limite }
function lancerBataille(parQui) {
  if (occupe()) return;
  const participants = [...joueurs.keys()];
  bataille = { vivants: new Set(participants), elimines: [], nombre: participants.length };
  bataille.limite = setTimeout(() => finirBataille(null), DECOMPTE + DUREE_BATAILLE);
  bananes.clear(); diffuser(null, { t: 'bananes', liste: [] });
  diffuser(null, { t: 'bataille', dans: DECOMPTE, participants, duree: DUREE_BATAILLE, par: parQui });
  console.log(`Bataille de cœurs lancée par ${parQui} (${participants.length} pilotes)`);
}
function verifierFinBataille() {
  if (!bataille) return;
  const n = bataille.vivants.size;
  if (!n) finirBataille(null);
  else if (bataille.nombre >= 2 && n === 1) finirBataille([...bataille.vivants][0]);
}
function finirBataille(gagnant) {
  if (!bataille) return;
  clearTimeout(bataille.limite);
  // Temps écoulé : le plus de cœurs gagne (sans ex aequo)
  const pv = i => joueurs.get(i)?.pv ?? 0;
  const vivants = [...bataille.vivants].sort((a, b) => pv(b) - pv(a));
  if (gagnant == null && vivants.length && (vivants.length === 1 || pv(vivants[0]) > pv(vivants[1]))) gagnant = vivants[0];
  const ordre = [...vivants.filter(i => i !== gagnant), ...[...bataille.elimines].reverse()];
  if (gagnant != null) ordre.unshift(gagnant);
  const classement = ordre.map(i => ({ id: i, nom: joueurs.get(i)?.nom ?? '?', vehicule: joueurs.get(i)?.vehicule, pv: bataille.vivants.has(i) ? pv(i) : 0 }));
  if (classement.length) dernierPodium = { genre: 'bataille', podium: classement.slice(0, 3) };
  diffuser(null, { t: 'bataille-fin', gagnant, classement, dernier: dernierPodium });
  bataille = null;
}

// --- Mistigri (ex-Chat perché, Hugues, 20 nov.) ------------------------------------------------
// Un pilote tiré au sort a le mistigri ; il touche quelqu'un et c'est l'autre qui le récupère (2 s de
// répit). Au bout de 3 minutes, celui qui l'a eu le moins longtemps gagne.
const DUREE_LOUP = 3 * 60000;
let loup = null; // { participants: Set, chat, depuis, depart, temps: Map id -> ms, limite }
function lancerLoup(parQui, socket) {
  if (occupe()) return;
  const participants = [...joueurs.keys()];
  if (participants.length < 2) return envoyer(socket, { t: 'info', texte: 'Mistigri : il faut être au moins deux' });
  const chat = participants[Math.floor(Math.random() * participants.length)], depart = Date.now() + DECOMPTE;
  loup = { participants: new Set(participants), chat, depuis: depart, depart, temps: new Map(participants.map(i => [i, 0])) };
  loup.limite = setTimeout(finirLoup, DECOMPTE + DUREE_LOUP);
  diffuser(null, { t: 'loup', dans: DECOMPTE, participants, chat, duree: DUREE_LOUP, par: parQui });
  console.log(`Mistigri lancé par ${parQui} (${participants.length} pilotes)`);
}
function compterLoup() {
  const t = Date.now(), debut = Math.max(loup.depuis, loup.depart);
  if (t > debut) loup.temps.set(loup.chat, (loup.temps.get(loup.chat) || 0) + t - debut);
  loup.depuis = Math.max(t, loup.depart);
}
function passerLoup(a) {
  compterLoup();
  const de = loup.chat; loup.chat = a;
  diffuser(null, { t: 'loup-passe', chat: a, de, temps: Object.fromEntries(loup.temps) });
}
function finirLoup() {
  if (!loup) return;
  clearTimeout(loup.limite); compterLoup();
  const classement = [...loup.temps].filter(([i]) => loup.participants.has(i))
    .map(([i, ms]) => ({ id: i, nom: joueurs.get(i)?.nom ?? '?', vehicule: joueurs.get(i)?.vehicule, temps: ms / 1000 })).sort((a, b) => a.temps - b.temps);
  if (classement.length) dernierPodium = { genre: 'loup', podium: classement.slice(0, 3) };
  diffuser(null, { t: 'loup-fin', gagnant: classement[0]?.id ?? null, classement, dernier: dernierPodium });
  loup = null;
}

// --- Policiers / Voleurs (Contagion, Hugues, 20 nov.) ------------------------------------------
// 1 policier au départ (2 si ≥ 5 joueurs), 8 s d'avance pour les voleurs. Chaque voleur touché
// devient policier. Au bout de 3 min : s'il reste des voleurs ils gagnent, sinon les policiers gagnent.
const DUREE_POLICE = 3 * 60000, DECOMPTE_POLICE = 8000;
let police = null; // { participants: Set, policiers: Set, voleurs: Set, depart, captures: Map, survie: Map, limite }
function lancerPolice(parQui, socket) {
  if (occupe()) return;
  const participants = [...joueurs.keys()];
  if (participants.length < 2) return envoyer(socket, { t: 'info', texte: 'Policiers / Voleurs : il faut être au moins deux' });
  const melange = [...participants].sort(() => Math.random() - 0.5);
  const nbPol = participants.length >= 5 ? 2 : 1;
  const policiers = new Set(melange.slice(0, nbPol)), voleurs = new Set(melange.slice(nbPol));
  const depart = Date.now() + DECOMPTE_POLICE;
  police = { participants: new Set(participants), policiers, voleurs, depart, captures: new Map(), survie: new Map(), limite: null };
  police.limite = setTimeout(() => finirPolice('voleurs'), DECOMPTE_POLICE + DUREE_POLICE);
  diffuser(null, { t: 'police', dans: DECOMPTE_POLICE, duree: DUREE_POLICE, participants, policiers: [...policiers], voleurs: [...voleurs], par: parQui });
  console.log(`Policiers / Voleurs lancé par ${parQui} (${policiers.size} policier(s), ${voleurs.size} voleur(s))`);
}
function capturerVoleur(par, voleur) {
  police.voleurs.delete(voleur); police.policiers.add(voleur);
  police.captures.set(par, (police.captures.get(par) || 0) + 1);
  police.survie.set(voleur, Math.max(0, (Date.now() - police.depart) / 1000));
  diffuser(null, { t: 'police-capture', voleur, par, policiers: [...police.policiers], voleurs: [...police.voleurs] });
  if (!police.voleurs.size) finirPolice('policiers');
}
function finirPolice(camp) {
  if (!police) return;
  clearTimeout(police.limite);
  const surv = [...police.voleurs].map(i => ({ id: i, nom: joueurs.get(i)?.nom ?? '?', vehicule: joueurs.get(i)?.vehicule, role: 'voleur', captures: 0, survie: DUREE_POLICE / 1000 }));
  const pol = [...police.policiers].map(i => ({ id: i, nom: joueurs.get(i)?.nom ?? '?', vehicule: joueurs.get(i)?.vehicule, role: 'policier', captures: police.captures.get(i) || 0, survie: police.survie.get(i) ?? 0 }))
    .sort((a, b) => b.captures - a.captures || b.survie - a.survie);
  const classement = camp === 'voleurs' ? [...surv, ...pol] : [...pol, ...surv];
  if (classement.length) dernierPodium = { genre: 'police', camp, podium: classement.slice(0, 3) };
  diffuser(null, { t: 'police-fin', camp, classement, dernier: dernierPodium });
  police = null;
}


// --- Sauvegarde permanente sur GitHub -----------------------------------------

const URL_GITHUB = 'https://api.github.com/repos/Blacksadddddd/renaudiere-jeu/contents/';
const FICHIER_FANTOME = path.join(RACINE, 'prive', 'kart-fantome.json');
const FICHIER_RECORDS = path.join(RACINE, 'prive', 'kart-records.json');

let fantome = null;
let records = [];

// Les écritures sont mises en file pour éviter les conflits de versions GitHub.
let fileQueue = Promise.resolve();

function entetesGitHub() {
  return {
    Authorization: `Bearer ${process.env.GITHUB_TOKEN}`,
    Accept: 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28'
  };
}

async function lireGitHub(fichier) {
  const r = await fetch(URL_GITHUB + fichier, { headers: entetesGitHub() });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`Lecture ${fichier} : ${r.status} ${await r.text()}`);
  const f = await r.json();
  return JSON.parse(Buffer.from(f.content, 'base64').toString('utf8'));
}

function sauvegarderGitHub(fichier, donnees, message) {
  if (!process.env.GITHUB_TOKEN) {
    console.error('GITHUB_TOKEN absent : sauvegarde GitHub impossible');
    return Promise.resolve();
  }

  const operation = fileQueue.then(async () => {
    const url = URL_GITHUB + fichier;
    const ancien = await fetch(url, { headers: entetesGitHub() });
    let sha;

    if (ancien.ok) {
      sha = (await ancien.json()).sha;
    } else if (ancien.status !== 404) {
      throw new Error(`Lecture avant sauvegarde : ${ancien.status} ${await ancien.text()}`);
    }

    const r = await fetch(url, {
      method: 'PUT',
      headers: { ...entetesGitHub(), 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        content: Buffer.from(JSON.stringify(donnees, null, 2)).toString('base64'),
        ...(sha ? { sha } : {})
      })
    });

    if (!r.ok) throw new Error(`${fichier} : ${r.status} ${await r.text()}`);
    console.log(`Sauvegarde GitHub réussie : ${fichier}`);
  });

  fileQueue = operation.catch(e => console.error('Erreur sauvegarde GitHub :', e.message));
  return operation;
}

// Rechargement AVANT d'accepter les connexions des joueurs.
async function chargerDonneesGitHub() {
  if (!process.env.GITHUB_TOKEN) {
    console.error('ATTENTION : GITHUB_TOKEN absent sur Render');
  }

  try {
    if (process.env.GITHUB_TOKEN) {
      const distant = await lireGitHub('jeux/kart/fantome-record.json');
      if (distant) fantome = distant;
    }
  } catch (e) {
    console.error('Erreur chargement fantôme GitHub :', e.message);
  }

  if (!fantome) {
    try { fantome = JSON.parse(fs.readFileSync(FICHIER_FANTOME, 'utf8')); } catch {}
  }

  try {
    if (process.env.GITHUB_TOKEN) {
      const distant = await lireGitHub('jeux/kart/records.json');
      if (distant) records = distant;
    }
  } catch (e) {
    console.error('Erreur chargement records GitHub :', e.message);
  }

  if (!records.length) {
    try { records = JSON.parse(fs.readFileSync(FICHIER_RECORDS, 'utf8')); } catch {}
  }

  console.log(`Données chargées : ${records.length} records, fantôme ${fantome ? 'présent' : 'absent'}`);
}

function noterTour(nom, vehicule, temps) {
  if (!(temps >= TEMPS_MIN && temps < 3600)) return;

  const ancien = records.find(r => r.nom === nom);
  if (ancien && ancien.temps <= temps) return;

  records = records.filter(r => r.nom !== nom);
  records.push({
    nom,
    vehicule,
    temps: Math.round(temps * 100) / 100,
    date: new Date().toISOString().slice(0, 10)
  });

  records.sort((a, b) => a.temps - b.temps);
  records = records.slice(0, 20);

  if (!records.some(r => r.nom === nom)) return;

  diffuser(null, { t: 'records', records });

  fs.mkdir(path.dirname(FICHIER_RECORDS), { recursive: true }, () =>
    fs.writeFile(FICHIER_RECORDS, JSON.stringify(records, null, 1), () => {})
  );

  sauvegarderGitHub('jeux/kart/records.json', records, 'Sauvegarder les meilleurs tours');
}

function lireTrame(b) {
  if (b.length < 2) return null;
  const code = b[0] & 0x0f, masque = b[1] & 0x80;
  let long = b[1] & 0x7f, pos = 2;
  if (long === 126) { if (b.length < 4) return null; long = b.readUInt16BE(2); pos = 4; }
  else if (long === 127) { if (b.length < 10) return null; long = Number(b.readBigUInt64BE(2)); pos = 10; }
  const cleMasque = masque ? b.subarray(pos, pos + 4) : null;
  if (masque) pos += 4;
  if (b.length < pos + long) return null;
  const donnees = Buffer.from(b.subarray(pos, pos + long));
  if (cleMasque) for (let i = 0; i < donnees.length; i++) donnees[i] ^= cleMasque[i & 3];
  return { code, fin: !!(b[0] & 0x80), donnees, taille: pos + long };
}
function trame_(code, donnees) {
  const n = donnees.length;
  const tete = n < 126 ? Buffer.from([0x80 | code, n])
    : n < 65536 ? Buffer.from([0x80 | code, 126, n >> 8, n & 255])
    : (() => { const h = Buffer.alloc(10); h[0] = 0x80 | code; h[1] = 127; h.writeBigUInt64BE(BigInt(n), 2); return h; })();
  return Buffer.concat([tete, donnees]);
}
function envoyer(socket, msg) { if (!socket.destroyed) socket.write(trame_(1, Buffer.from(JSON.stringify(msg)))); }
function diffuser(sauf, msg) {
  const trame = trame_(1, Buffer.from(JSON.stringify(msg)));
  for (const [i, j] of joueurs) if (i !== sauf && !j.socket.destroyed) j.socket.write(trame);
}

chargerDonneesGitHub().finally(() => {
  serveur.listen(PORT, '0.0.0.0', () => {
    console.log(`Kart Renaudière : http://localhost:${PORT}/`);
  });
});
