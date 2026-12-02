// Le son du jeu : bruitages fabriqués dans le navigateur (aucun fichier) et sons enregistrés.
//  - fabriqués (Web Audio) : moteur, roulement sur gravier / herbe, dérapage, chocs, atterrissages,
//    bips du départ ; le plouf en secours si le fichier manque ;
//  - enregistrés (dossier sons/, voir sons/SOURCES.md) : animaux près de leurs lieux, plouf,
//    musique (Vivaldi) selon l'endroit ou la course. Un fichier absent est simplement ignoré.
// Les lieux sont retrouvés par leur nom dans les données de la maquette (donnees.js) : si la carte
// bouge (nouvelle version de la maquette), les sons suivent sans rien changer ici.
import { eaux } from './monde.js';
import * as B from './bruitages.js';
import { animaux } from './animaux.js';
import { profilDe } from './vehicules.js';

const D = window.RENAUDIERE;
let ctx = null, maitre = null, bus = null, busMusique = null;
const reglages = lireReglages();
const tampons = new Map(); // nom de fichier -> AudioBuffer (ou null si absent)

// --- Les lieux sonores, tirés des données de la carte -------------------------------------
const centre = c => { let x = 0, z = 0; for (const p of c) { x += p[0]; z += p[1]; } return [x / c.length, z / c.length]; };
const batiment = nom => D.batiments.filter(b => b.nom === nom && b.contour?.length > 2).map(b => centre(b.contour));
// Quand plusieurs enregistrements sont en lice, celui retenu pour le jeu (les autres restent
// écoutables dans ecoute.html) : changer ici pour en essayer un autre.
const CHOIX = { chien: 'chien-2955', boing: 'boing-2278', choc: 'choc-1266', ane: 'ane-1550' };
const fichierDe = nom => CHOIX[nom] || nom;
const positions = nom => animaux.filter(a => a.nom === nom).map(a => [a.x, a.z]);
const LIEUX = [
  // fichier, positions, portée (m), « boucle » (continu) ou intervalle entre deux cris (s)
  // Le cheval hennit dans l'écurie et dans son champ ; le coq et la vache se promènent (animaux.js)
  { fichier: 'cheval', points: () => [...batiment('Écuries'), ...positions('cheval')], portee: 40, intervalle: [6, 14], volume: 0.9 },
  { fichier: 'chien', points: batiment('Chenil'), portee: 45, intervalle: [3, 8], volume: 0.8 },
  // Bourdonnement : autour de l'abeille géante qui tourne près de la grange (animaux.js, Hugues 19 nov.)
  { fichier: 'abeilles', points: () => positions('abeille'), portee: 22, boucle: true, volume: 0.9 },
  { fichier: 'coq', points: () => positions('coq'), portee: 50, intervalle: [10, 25], volume: 0.8 },
  // Pas d'enregistrement de vache : un meuh fabriqué (bruitages.js)
  { fabrique: 'meuh', points: () => positions('vache'), portee: 60, intervalle: [12, 30], volume: 1 },
  // Chevreuils près des vaches : petit aboiement rauque fabriqué (bruitages.js)
  { fabrique: 'aboiementChevreuil', points: () => positions('chevreuil'), portee: 55, intervalle: [14, 32], volume: 0.85 },
  // Cochons dans le hangar de la ferme au nord : grognements fabriqués (bruitages.js)
  { fabrique: 'groin', points: () => positions('cochon'), portee: 45, intervalle: [8, 20], volume: 0.9 },
  // L'âne : dans le champ au nord du jardin [emplacement à confirmer]
  { fichier: 'ane', points: () => positions('ane'), portee: 50, intervalle: [8, 20], volume: 0.9 },
  // Les cloches de la chapelle s'entendent de loin, de temps en temps
  { fichier: 'cloche', points: batiment('Chapelle'), portee: 160, intervalle: [45, 90], volume: 0.6, entier: true },
  // Les canards : au bord de l'eau le plus proche (étangs et douve)
  { fichier: 'canard', etangs: true, portee: 35, intervalle: [5, 12], volume: 0.8 },
];
// Musique : Guillaume Tell (Rossini) pour les courses, Le Barbier de Séville (Rossini) pour Policiers/Voleurs,
// Vivaldi ailleurs (l'automne devant le château, le printemps dans le jardin et en mode abeille).
// debut : en secondes dans le morceau, aussi au retour de boucle.
const chateau = batiment('Château')[0] || [0, 0];
const MUSIQUES = {
  guillaumeTell: { fichier: 'musique-guillaume-tell', debut: 0 },
  barbier: { fichier: 'musique-barbier', debut: 0 },
  ete: { fichier: 'musique-ete', debut: 60 },
  automne: { fichier: 'musique-automne', debut: 0 },
  printemps: { fichier: 'musique-printemps', debut: 0 },
};
function musiqueDuLieu(x, z, enCourse) {
  if (enCourse) return 'guillaumeTell';
  // Jardin : le potager et ses allées à l'est des communs [zone à confirmer]
  if (x > 36 && x < 100 && z > -62 && z < 16) return 'printemps';
  if (Math.hypot(x - chateau[0], z - chateau[1]) < 45) return 'automne';
  return null;
}

// --- Mise en route : le navigateur n'autorise le son qu'après un geste du joueur ----------
export function installerSon() {
  const demarrer = () => {
    if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return; }
    // Téléphone : tampon audio plus long (« playback ») pour que le son ne saute pas quand l'image rame
    // (un peu plus de retard, sans gêne pour le jeu) ; ordinateur : réglage par défaut (Hugues, 20 nov.)
    const tel = matchMedia('(pointer: coarse)').matches;
    const C = window.AudioContext || window.webkitAudioContext;
    try { ctx = new C(tel ? { latencyHint: 'playback' } : undefined); } catch { ctx = new C(); }
    // Limiteur en sortie : quand beaucoup de sons s'additionnent (moteurs, musique, animaux), il baisse
    // le volume au lieu de laisser saturer les haut-parleurs
    const limiteur = ctx.createDynamicsCompressor();
    limiteur.threshold.value = -8; limiteur.knee.value = 6; limiteur.ratio.value = 12;
    limiteur.attack.value = 0.003; limiteur.release.value = 0.25;
    limiteur.connect(ctx.destination);
    maitre = ctx.createGain(); maitre.connect(limiteur);
    bus = ctx.createGain(); bus.connect(maitre);
    busMusique = ctx.createGain(); busMusique.connect(maitre);
    appliquerReglages();
    B.preparer(ctx);
    moteur = B.creerMoteur(bus); moteur.regime = 0;
    roul = B.creerRoulement(bus);
    for (const l of LIEUX) if (l.fichier) charger(fichierDe(l.fichier));
    for (const n of ['plouf', 'boing', 'choc']) charger(fichierDe(n));
    for (const v of ['kart', 'tondeuse-deere', 'tondeuse-kubota', 'tracteur-deere', 'tracteur-kubota', 'tracteur-ford']) charger('klaxon-' + v);
  };
  for (const ev of ['keydown', 'pointerdown', 'touchstart']) addEventListener(ev, demarrer, { passive: true });
}
export const son = {
  get actif() { return reglages.son; }, get musique() { return reglages.musique; },
  basculerSon() { reglages.son = !reglages.son; sauver(); appliquerReglages(); },
  basculerMusique() { reglages.musique = !reglages.musique; sauver(); appliquerReglages(); },
  // Pour les essais depuis la console : jeu.son.etat()
  etat: () => ctx && {
    contexte: ctx.state, moteurHz: Math.round(moteur?.o1.frequency.value), volumeMoteur: +moteur?.volume.gain.value.toFixed(3),
    gravier: +roul?.gGravier.gain.value.toFixed(3), herbe: +roul?.gHerbe.gain.value.toFixed(3), glisse: +roul?.gGlisse.gain.value.toFixed(3),
    fichiers: Object.fromEntries([...tampons].map(([n, b]) => [n, !!b])), musique: morceau,
    positionMusique: morceau && lecteurs[morceau] ? Math.round(lecteurs[morceau].audio.currentTime) : null,
  },
};
function lireReglages() {
  try { return { son: true, musique: true, ...JSON.parse(localStorage.getItem('kart-son') || '{}') }; } catch { return { son: true, musique: true }; }
}
function sauver() { try { localStorage.setItem('kart-son', JSON.stringify(reglages)); } catch {} }
function appliquerReglages() {
  if (!ctx) return;
  maitre.gain.setTargetAtTime(reglages.son ? 0.85 : 0, ctx.currentTime, 0.05);
  busMusique.gain.setTargetAtTime(reglages.musique ? 0.35 : 0, ctx.currentTime, 0.3);
}

async function charger(nom) {
  if (tampons.has(nom)) return tampons.get(nom);
  tampons.set(nom, null);
  for (const ext of ['ogg', 'mp3']) {
    try {
      const r = await fetch(`sons/${nom}.${ext}`);
      if (!r.ok) continue;
      const b = await ctx.decodeAudioData(await r.arrayBuffer());
      tampons.set(nom, b); return b;
    } catch {}
  }
  return null;
}

let moteur = null, roul = null;
// Un fichier joué tel quel (sans position) ; sinon le son fabriqué de secours
function jouer(nom, volume, secours) {
  const b = tampons.get(fichierDe(nom));
  if (!b) return secours?.();
  const s = ctx.createBufferSource(), g = ctx.createGain(); g.gain.value = volume; s.buffer = b; s.connect(g).connect(bus); s.start();
}
const plouf = () => jouer('plouf', 0.9, () => B.plouf(bus));
export const bip = (aigu) => ctx && B.bip(bus, aigu);
// Top départ : la cloche de la chapelle, jouée en entier (sinon le bip aigu)
export function cloche() {
  if (!ctx) return;
  const t = tampons.get('cloche');
  if (!t) return B.bip(bus, true);
  const s = ctx.createBufferSource(), g = ctx.createGain(); g.gain.value = 0.9; s.buffer = t; s.connect(g).connect(bus); s.start();
}
export const fanfare = () => ctx && B.fanfare(bus);
// Petits bruits des cadeaux (bruitages.js) : 'ramasse', 'pose', 'glisse'
export const bruit = nom => ctx && B[nom]?.(bus);
// Klaxon : enregistrement rétro par véhicule (BigSoundBank CC0) ; sinon le son fabriqué de secours.
// Le nôtre sans effet de distance ; celui d'un autre joueur placé à sa position (on l'entend jusqu'à 80 m).
export function klaxon(vehicule, ou = null) {
  if (!ctx) return;
  const t = tampons.get('klaxon-' + (vehicule || 'kart')) || tampons.get('klaxon-kart');
  if (t) {
    if (ou) return jouerA(t, ou.x, ou.y + 0.5, ou.z, 1, 80, false, true);
    const s = ctx.createBufferSource(), g = ctx.createGain();
    g.gain.value = 0.85; s.buffer = t; s.connect(g).connect(bus); s.start();
    return;
  }
  B.klaxon(ou ? pannerA(ou.x, ou.y + 0.5, ou.z, 80, 1.6) : bus, vehicule);
}
// Arrivée d'une course : l'air de victoire, la musique de fond baissée le temps qu'il joue
export function arrivee() {
  if (!ctx) return;
  const duree = B.victoire(bus);
  busMusique.gain.setTargetAtTime(reglages.musique ? 0.05 : 0, ctx.currentTime, 0.2);
  setTimeout(appliquerReglages, duree * 1000);
}

// --- Sons placés dans l'espace (animaux) : volume et gauche/droite selon la caméra --------
function jouerA(tampon, x, y, z, volume, portee, enBoucle = false, entier = false) {
  const s = ctx.createBufferSource(), p = ctx.createPanner(), g = ctx.createGain();
  s.buffer = tampon; s.loop = enBoucle;
  // Long enregistrement (plusieurs cris) : on n'en joue qu'un passage de 3,5 s pris au hasard, en fondu
  let debut = 0, duree;
  if (!enBoucle && !entier && tampon.duration > 6) {
    duree = 3.5; debut = Math.random() * (tampon.duration - duree);
    g.gain.setValueAtTime(volume, ctx.currentTime + duree - 0.4); g.gain.linearRampToValueAtTime(0, ctx.currentTime + duree);
  }
  Object.assign(p, { panningModel: 'equalpower', distanceModel: 'linear', refDistance: 3, maxDistance: portee, rolloffFactor: 1 });
  p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z;
  g.gain.value = volume;
  s.connect(g).connect(p).connect(bus); s.start(0, debut, duree);
  return { s, p, g, duree: duree ?? tampon.duration };
}
// Un point d'écoute placé dans l'espace, pour les sons fabriqués
function pannerA(x, y, z, portee, volume) {
  const p = ctx.createPanner(), g = ctx.createGain(); g.gain.value = volume;
  Object.assign(p, { panningModel: 'equalpower', distanceModel: 'linear', refDistance: 3, maxDistance: portee, rolloffFactor: 1 });
  p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z;
  g.connect(p).connect(bus);
  return g;
}
// Un animal bousculé crie tout de suite
const CRIS = { coq: 'coq', canard: 'canard', cheval: 'cheval', ane: 'ane' };
function crier(a) {
  const y = a.y + 1;
  if (a.nom === 'vache') return B.meuh(pannerA(a.x, y, a.z, 60, 1));
  if (a.nom === 'chevreuil') return B.aboiementChevreuil(pannerA(a.x, y, a.z, 55, 1));
  if (a.nom === 'cochon') return B.groin(pannerA(a.x, y, a.z, 45, 1));
  if (a.nom === 'ragondin') return B.couic(pannerA(a.x, a.y + 0.3, a.z, 40, 1));
  const t = tampons.get(fichierDe(CRIS[a.nom]));
  if (t) jouerA(t, a.x, y, a.z, 1, 60);
}
const pointEau = (x, z) => {
  // Le point de berge le plus proche (étangs, douve, piscine exclue : pas de canards au bord de la piscine)
  let meilleur = null, dMin = Infinity;
  for (const e of eaux) {
    if (e.nom.startsWith('Piscine')) continue;
    for (const [px, pz] of e.contour) { const d = Math.hypot(px - x, pz - z); if (d < dMin) { dMin = d; meilleur = [px, pz, e.niveau]; } }
  }
  return meilleur && { x: meilleur[0], z: meilleur[1], y: meilleur[2], d: dMin };
};
const etatLieux = LIEUX.map(() => ({ prochain: 0, boucle: null }));
function majLieux(x, y, z, temps) {
  LIEUX.forEach((l, i) => {
    const tampon = l.fichier ? tampons.get(fichierDe(l.fichier)) : null, e = etatLieux[i];
    if (!tampon && !l.fabrique) return;
    let p;
    if (l.etangs) { const b = pointEau(x, z); p = b && { x: b.x, y: b.y, z: b.z, d: b.d }; }
    else for (const [px, pz] of (typeof l.points === 'function' ? l.points() : l.points)) { const d = Math.hypot(px - x, pz - z); if (!p || d < p.d) p = { x: px, z: pz, y, d }; }
    if (!p) return;
    const proche = p.d < l.portee;
    if (l.boucle) {
      if (proche && !e.boucle) e.boucle = jouerA(tampon, p.x, p.y + 1, p.z, l.volume, l.portee, true);
      if (!proche && e.boucle) { e.boucle.s.stop(); e.boucle = null; }
      if (e.boucle) { e.boucle.p.positionX.value = p.x; e.boucle.p.positionZ.value = p.z; }
    } else if (proche && temps > e.prochain) {
      const j = l.fabrique ? { duree: B[l.fabrique](pannerA(p.x, p.y + 1, p.z, l.portee, l.volume)) } : jouerA(tampon, p.x, p.y + 1, p.z, l.volume, l.portee, false, l.entier);
      e.prochain = temps + j.duree + l.intervalle[0] + Math.random() * (l.intervalle[1] - l.intervalle[0]);
    }
  });
}

// --- Musique : un morceau par lieu, fondu enchaîné, lu en flux (pas de long téléchargement) --
const lecteurs = {}; let morceau = null;
function majMusique(nom) {
  if (nom === morceau) return;
  if (morceau && lecteurs[morceau]) { const l = lecteurs[morceau]; l.g.gain.setTargetAtTime(0, ctx.currentTime, 0.8); setTimeout(() => { if (morceau !== l.nom) l.audio.pause(); }, 4000); }
  morceau = nom;
  if (!nom) return;
  let l = lecteurs[nom];
  if (!l) {
    const M = MUSIQUES[nom], audio = new Audio(); audio.preload = 'none';
    audio.src = `sons/${M.fichier}.ogg`;
    audio.onerror = () => { if (!audio.src.endsWith('.mp3')) audio.src = `sons/${M.fichier}.mp3`; else l.absent = true; };
    // Départ (et retour de boucle) au moment choisi du morceau
    audio.addEventListener('loadedmetadata', () => { if (audio.currentTime < M.debut) audio.currentTime = M.debut; });
    audio.addEventListener('ended', () => { audio.currentTime = M.debut; audio.play().catch(() => {}); });
    const g = ctx.createGain(); g.gain.value = 0;
    ctx.createMediaElementSource(audio).connect(g).connect(busMusique);
    l = lecteurs[nom] = { nom, audio, g, absent: false };
  }
  if (l.absent) return;
  l.audio.play().catch(() => {});
  l.g.gain.setTargetAtTime(1, ctx.currentTime, 0.8);
}

// --- Moteurs des autres joueurs : on les entend venir (les 4 plus proches) ----------------
const moteursAutres = new Map(); // id -> { moteur, panner, regime }
function majAutres(autres) {
  const L = ctx.listener, ox = L.positionX ? L.positionX.value : 0, oz = L.positionZ ? L.positionZ.value : 0;
  const proches = autres.map(a => ({ ...a, d: Math.hypot(a.x - ox, a.z - oz) })).filter(a => a.d < 70).sort((a, b) => a.d - b.d).slice(0, 4);
  const gardes = new Set(proches.map(a => a.id));
  for (const [id, m] of moteursAutres) if (!gardes.has(id)) { m.moteur.arreter(); setTimeout(() => m.panner.disconnect(), 400); moteursAutres.delete(id); }
  for (const a of proches) {
    let m = moteursAutres.get(a.id);
    if (!m) {
      const panner = ctx.createPanner();
      Object.assign(panner, { panningModel: 'equalpower', distanceModel: 'inverse', refDistance: 4, maxDistance: 70, rolloffFactor: 1.2 });
      const g = ctx.createGain(); g.gain.value = 0.8; g.connect(panner).connect(bus);
      m = { moteur: B.creerMoteur(g), panner, regime: 0 };
      moteursAutres.set(a.id, m);
    }
    m.panner.positionX.value = a.x; m.panner.positionY.value = a.y + 0.4; m.panner.positionZ.value = a.z;
    // Sans connaître leurs commandes, on déduit les gaz de la vitesse
    const v = Math.abs(a.vitesse || 0), gaz = v > 1 ? 0.7 : 0;
    m.regime += ((v / 19.5) * 0.8 + gaz * 0.25 - m.regime) * 0.1;
    m.moteur.regler(m.regime, gaz, profilDe(a.vehicule).son);
  }
}

// --- Sirènes des policiers (Policiers / Voleurs, les 3 plus proches à moins de 95 m) --------
const sirenesActives = new Map(); // id -> { sirene, panner }
function majSirenes(policiers, temps) {
  const L = ctx.listener, ox = L.positionX ? L.positionX.value : 0, oz = L.positionZ ? L.positionZ.value : 0;
  const proches = policiers.map(p => ({ ...p, d: p.moi ? 0 : Math.hypot(p.x - ox, p.z - oz) }))
    .filter(p => p.d < 95).sort((a, b) => a.d - b.d).slice(0, 3);
  const gardes = new Set(proches.map(p => p.id));
  for (const [id, s] of sirenesActives) if (!gardes.has(id)) { s.sirene.arreter(); setTimeout(() => s.panner?.disconnect(), 400); sirenesActives.delete(id); }
  for (const p of proches) {
    let s = sirenesActives.get(p.id);
    if (!s) {
      if (p.moi) {
        s = { sirene: B.creerSirene(bus), panner: null };
      } else {
        const panner = ctx.createPanner();
        Object.assign(panner, { panningModel: 'equalpower', distanceModel: 'linear', refDistance: 6, maxDistance: 95, rolloffFactor: 1 });
        panner.connect(bus);
        s = { sirene: B.creerSirene(panner), panner };
      }
      sirenesActives.set(p.id, s);
    }
    if (s.panner) { s.panner.positionX.value = p.x; s.panner.positionY.value = p.y + 1.2; s.panner.positionZ.value = p.z; }
    s.sirene.regler(temps + (Number(p.id) || 0) * 0.13, p.moi ? 0.045 : 0.11);
  }
}

// --- À chaque image -----------------------------------------------------------------------
// musiqueForcee : 'printemps' en mode abeille (spectateur.js), 'barbier' en Policiers / Voleurs
export function majSon(dt, kart, camera, ent, enCourse, temps, autres = [], musiqueForcee = null, policiers = []) {
  if (!ctx || ctx.state !== 'running') return;
  const v = Math.abs(kart.vitesse);
  // L'oreille est à la caméra
  const L = ctx.listener, cam = camera.position, dir = camera.getWorldDirection(camera.userData.dirSon ||= camera.position.clone());
  if (L.positionX) {
    L.positionX.value = cam.x; L.positionY.value = cam.y; L.positionZ.value = cam.z;
    L.forwardX.value = dir.x; L.forwardY.value = dir.y; L.forwardZ.value = dir.z;
    L.upX.value = 0; L.upY.value = 1; L.upZ.value = 0;
  } else { L.setPosition(cam.x, cam.y, cam.z); L.setOrientation(dir.x, dir.y, dir.z, 0, 1, 0); }

  // Moteur : le régime monte avec la vitesse, et d'un coup quand on accélère
  const gaz = ent.avant || ent.arriere ? (ent.gaz ?? 1) : 0;
  moteur.regime += ((v / 19.5) * 0.8 + gaz * 0.25 - moteur.regime) * Math.min(1, dt * 4);
  moteur.regler(moteur.regime, gaz, kart.profil?.son ?? 1);
  // Roulement : gravier qui crisse, herbe qui froisse ; rien en l'air ; dérapage selon la glisse de travers
  const lat = Math.abs(kart.vx * Math.cos(kart.cap) - kart.vz * Math.sin(kart.cap));
  roul.regler({ vitesse: v, sol: kart.sol, glisse: lat, auSol: kart.auSol });

  // Événements
  if (kart.chocKart) jouer('boing', 0.3, () => B.boing(bus));   // boing plus discret (Hugues, 19 nov.)
  else if (kart.impact > 1.2) {
    // Contre un mur ou un arbre : le bruit de choc enregistré, sinon le boing, sinon le choc fabriqué
    const f = Math.min(1, kart.impact / 9);
    jouer('choc', 0.25 + 0.6 * f, () => jouer('boing', 0.12 + 0.2 * f, () => B.choc(bus, f)));
  }
  if (kart.atterrissage > 3) B.choc(bus, kart.atterrissage / 14);
  if (kart.plouf) plouf();
  if (kart.teleporte) B.pouf(bus);
  for (const a of animaux) if (a.crie) { a.crie = false; crier(a); }
  kart.impact = 0; kart.atterrissage = 0; kart.plouf = false; kart.chocKart = false; kart.teleporte = false;
  majAutres(autres);
  majSirenes(policiers, temps);

  majLieux(kart.x, kart.y, kart.z, temps);
  majMusique(musiqueForcee || musiqueDuLieu(kart.x, kart.z, enCourse));
}
