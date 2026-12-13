// Multijoueur : chaque joueur calcule son propre kart et envoie son état 20 fois par seconde ;
// le serveur le relaie aux autres. Les karts des autres sont affichés avec un léger retard
// pour pouvoir glisser en douceur entre deux positions reçues.
// Latence (v2.15.0) : chaque état part avec l'heure de l'envoyeur ; le retard d'affichage n'est plus fixé à
// 100 ms mais s'ajuste à la connexion de chacun (environ 55 à 70 ms en local, plus si la liaison est irrégulière),
// et si un état tarde on prolonge la trajectoire au lieu de figer le kart puis de le faire sauter.
import * as THREE from 'three';
import { ECHELLE_KART } from './kart.js';
import { creerVehicule, vehiculeValide, profilDe } from './vehicules.js';
import { obstacles } from './monde.js';

const ENVOIS_PAR_S = 20, PERIODE = 1000 / ENVOIS_PAR_S;
const DEPART = { x: 0, z: -45, cap: 0 };   // pelouse au nord du château, face au château (comme new Kart dans jeu.js)
const RETARD = { depart: 100, min: 55, max: 220 };   // ms d'affichage en retard pour interpoler (ajusté en jeu)
const IMMOBILE = 500;       // ms : un kart arrêté qui ne change pas ne renvoie son état que 2 fois par seconde
const PROLONGE = 150;       // ms : au plus, trajectoire prolongée quand l'état suivant tarde
const angle = (a, b, u) => a + (Math.atan2(Math.sin(b - a), Math.cos(b - a))) * u;   // interpolation par le plus court
const qA = new THREE.Quaternion(), qB = new THREE.Quaternion(), eInterp = new Array(13).fill(0);
// Chocs entre karts (façon auto-tamponneuse) : celui qui va le plus vite « décide » du choc,
// applique sa part et envoie à l'autre la poussée qu'il reçoit. Évite que les deux comptent double.
const CHOC = {
  rebond: 0.8,          // 0 = choc mou, 1 = parfaitement élastique
  partTamponneur: 0.6,  // le tamponneur garde un peu plus de son élan…
  partTamponne: 1.15,   // …et le tamponné est poussé un peu plus fort (plus fun)
  pousseeMin: 2.5,      // m/s : même un petit contact écarte franchement les karts
  pause: 400,           // ms sans nouveau choc entre les deux mêmes karts
};

export class Reseau {
  constructor(scene, kart, surChangement) {
    this.scene = scene; this.kart = kart; this.surChangement = surChangement || (() => {});
    this.autres = new Map(); // id -> { modele, etiquette, nom, couleur, instantanes: [] }
    this.id = null; this.connecte = false; this.dernierEnvoi = 0;
    this.records = [];     // meilleurs tours (serveur)
    this.surCourse = null; // rappel pour les messages de course
    this.chocs = new Map(); // id -> instant du dernier choc avec ce joueur
    kart.surChocKart = (c, nx, nz) => this.chocLocal(c, nx, nz);
    this.nom = lireNom();
    const choix = lireVehicule();
    this.vehicule = choix || 'kart';
    this.vehiculeChoisi = !!choix;   // sinon on prend celui que le serveur donne selon l'ordre d'arrivée
    this.connecter();
  }

  connecter() {
    const url = 'wss://renaudiere-multiplayer.onrender.com/ws';
    const ws = this.ws = new WebSocket(url);
    ws.onopen = () => { this.connecte = true; this.envoyer({ t: 'nom', nom: this.nom }); if (this.vehiculeChoisi) this.envoyer({ t: 'vehicule', v: this.vehicule }); this.surChangement(); };
    ws.onmessage = ev => this.recevoir(JSON.parse(ev.data));
    ws.onclose = () => {
      this.connecte = false;
      for (const id of [...this.autres.keys()]) this.retirer(id);
      this.surChangement();
      setTimeout(() => this.connecter(), 2000); // on retente tant que la page est ouverte
    };
  }
  envoyer(msg) {
  if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
    console.warn('ENVOI IMPOSSIBLE :', msg.t, this.ws?.readyState);
    return false;
  }

  const donnees = JSON.stringify(msg);

  try {
    this.ws.send(donnees);
    if (msg.t === 'fantome') {
      console.log('FANTOME TRANSMIS PAR WEBSOCKET :', donnees.length, 'octets');
    }
    return true;
  } catch (e) {
    console.error('ERREUR ENVOI WEBSOCKET :', e);
    return false;
  }
}

  recevoir(m) {
    if (m.t === 'bienvenue') {
      this.id = m.id; this.couleur = m.couleur;
      if (!this.vehiculeChoisi && m.vehicule) { this.vehicule = vehiculeValide(m.vehicule); this.surVehicule?.(this.vehicule); }
      this.kart.couleur(m.couleur);
      // Chacun sa place sur la pelouse au nord du château : 2 rangées de 4, côte à côte. Le numéro de joueur ne fait
      // que monter (98 le 20 nov.) : avant, chaque rangée de 4 reculait de 3 m sans fin (on apparaissait au bord de
      // la carte), et une reconnexion reculait encore depuis la place déjà reculée. Maintenant 8 places qui tournent,
      // toujours comptées depuis le point de départ fixe.
      const k = this.kart, place = (m.id - 1) % 8, dx = (place % 4 - 1.5) * 2;
      k.depart = { x: DEPART.x + dx, z: DEPART.z - Math.floor(place / 4) * 3, cap: DEPART.cap };
      k.dernierSur = { ...k.depart };
      k.reinitialiser(k.depart.x, k.depart.z, k.depart.cap);
      for (const a of m.autres) { this.ajouter(a.id, a.nom, a.couleur, a.vehicule); if (a.etat) this.instantane(a.id, a.etat); if (this.autres.has(a.id)) this.autres.get(a.id).pv = a.pv; }
      this.records = m.records || [];
      this.surCourse?.(m);
      this.surCadeau?.({ t: 'bananes', liste: m.bananes || [] });
      this.surFruit?.({ t: 'fruits', liste: m.fruits || [] });
      if (m.fantome) this.surFantome?.(m.fantome);
    }
    // Peaux de banane : traitées par cadeaux.js
    else if (['banane', 'banane-retiree', 'bananes', 'proj', 'proj-fin'].includes(m.t)) this.surCadeau?.(m);
    else if (m.t === 'chat') this.surChat?.(m);
    else if (m.t === 'mange' || m.t === 'fruit-mange') this.surFruit?.(m);   // fruits.js
    else if (m.t === 'klaxon') this.surKlaxon?.(m);
    // Course et classement : traités par le jeu (jeu.js)
    else if (m.t === 'fantome') this.surFantome?.(m.fantome);
    else if (['course', 'avance', 'arrive', 'fin', 'records', 'abandon', 'chasse', 'chasse-avance', 'chasse-fin',
      'bataille', 'bataille-elimine', 'bataille-fin', 'loup', 'loup-passe', 'loup-fin',
      'police', 'police-capture', 'police-fin', 'info'].includes(m.t)) {
      if (m.t === 'records') this.records = m.records;
      this.surCourse?.(m);
    } else if (m.t === 'arrivee') this.ajouter(m.id, m.nom, m.couleur, m.vehicule);
    else if (m.t === 'vehicule') this.changerModele(m.id, m.v);
    else if (m.t === 'depart') this.retirer(m.id);
    else if (m.t === 'pv') { const a = this.autres.get(m.id); if (a) a.pv = m.pv; }
    else if (m.t === 'etat') this.instantane(m.id, m.e, m.s);
    else if (m.t === 'choc') {
      // Un autre kart nous a percutés : on reçoit la poussée qu'il a calculée
      this.chocs.set(m.de, performance.now());
      this.kart.appliquerChoc(m.dv[0], m.dv[1], true);
    }
    else if (m.t === 'nom') {
      const a = this.autres.get(m.id);
      if (a) { a.nom = m.nom; this.scene.remove(a.etiquette); a.etiquette = etiquette(m.nom, a.couleur); this.scene.add(a.etiquette); }
    }
    this.surChangement();
  }

  ajouter(id, nom, couleur, vehicule = 'kart') {
    if (id === this.id || this.autres.has(id)) return;
    const modele = creerVehicule(vehicule, couleur);
    modele.scale.setScalar(ECHELLE_KART); modele.visible = false;
    const b = new THREE.Box3().setFromObject(modele), hauteur = b.max.y - b.min.y;
    const et = etiquette(nom, couleur);
    this.scene.add(modele, et);
    this.autres.set(id, { modele, etiquette: et, nom, couleur, vehicule, hauteur, instantanes: [], ecart: null, retard: RETARD.depart, obstacle: { id, x: 0, z: 0, vx: 0, vz: 0, r: 0.5, actif: false } });
    obstacles.karts.push(this.autres.get(id).obstacle);
  }
  retirer(id) {
    const a = this.autres.get(id);
    if (!a) return;
    this.scene.remove(a.modele, a.etiquette);
    obstacles.karts.splice(obstacles.karts.indexOf(a.obstacle), 1);
    this.autres.delete(id);
  }
  // s : heure de l'envoyeur (sa propre horloge). Sans elle (ancienne version du jeu), on prend l'heure d'arrivée.
  instantane(id, e, s) {
    const a = this.autres.get(id);
    if (!a || !Array.isArray(e)) return;
    const arrivee = performance.now(), horloge = Number.isFinite(s) ? 'envoyeur' : 'arrivee';
    if (horloge === 'arrivee') s = arrivee;
    // Les deux horloges ne se comparent pas : on repart de zéro si l'on passe de l'une à l'autre
    if (a.horloge !== horloge) { a.horloge = horloge; a.ecart = a.ecartVu = null; a.instantanes.length = 0; }
    // Écart entre les deux horloges : le plus petit délai vu (le trajet le plus rapide), qui remonte très lentement
    // pour suivre une éventuelle dérive. Heure d'un état chez nous = s + écart.
    // (montée bornée à 0,02 ms par état : un message très en retard, page bloquée par exemple, ne la fausse pas)
    const d = arrivee - s;
    a.ecart = a.ecart == null || d < a.ecart ? d : a.ecart + Math.min(0.02, (d - a.ecart) * 0.002);
    const prec = a.instantanes[a.instantanes.length - 1];
    if (prec && s <= prec.s) return;   // doublon ou désordre : ignoré
    // Après une pause (kart arrêté : rien n'était envoyé), il était encore là juste avant ce nouvel état
    if (prec && s - prec.s > PERIODE * 1.5 && Math.abs(prec.e[10]) < 0.05 && Math.hypot(prec.e[11], prec.e[12]) < 0.05) prec.s = s - PERIODE;
    a.instantanes.push({ s, e });
    if (a.instantanes.length > 30) a.instantanes.shift();
  }

  // Appelé par la physique quand notre kart touche celui d'un autre (n : de l'autre vers nous)
  chocLocal(c, nx, nz) {
    const k = this.kart, maintenant = performance.now();
    if (maintenant - (this.chocs.get(c.id) || 0) < CHOC.pause) return;
    const moi = Math.hypot(k.vx, k.vz), lui = Math.hypot(c.vx, c.vz);
    const decideur = moi > lui + 0.5 || (Math.abs(moi - lui) <= 0.5 && this.id < c.id);
    if (!decideur) return; // l'autre va nous envoyer la poussée
    const vn = (k.vx - c.vx) * nx + (k.vz - c.vz) * nz; // < 0 : on se rapproche
    const J = Math.max(CHOC.pousseeMin, vn < 0 ? -(1 + CHOC.rebond) * vn / 2 : 0);
    this.chocs.set(c.id, maintenant);
    // Masses (vehicules.js) : le plus lourd est moins poussé et pousse plus fort
    const mMoi = profilDe(this.vehicule).masse, mLui = profilDe(this.autres.get(c.id)?.vehicule).masse;
    const fMoi = 2 * mLui / (mMoi + mLui), fLui = 2 * mMoi / (mMoi + mLui);
    k.appliquerChoc(J * CHOC.partTamponneur * fMoi * nx, J * CHOC.partTamponneur * fMoi * nz, false);
    this.envoyer({ t: 'choc', a: c.id, dv: [-J * CHOC.partTamponne * fLui * nx, -J * CHOC.partTamponne * fLui * nz].map(v => Math.round(v * 100) / 100) });
  }

  nomDe(id) { return id === this.id ? (this.nom || 'Vous') : (this.autres.get(id)?.nom ?? 'Pilote ' + id); }
  couleurDe(id) { return id === this.id ? (this.couleur ?? 0xffffff) : (this.autres.get(id)?.couleur ?? 0xffffff); }

  // Un autre joueur change de véhicule : on remplace son modèle 3D
  changerModele(id, v) {
    const a = this.autres.get(id);
    if (!a || a.vehicule === v) return;
    const neuf = creerVehicule(v, a.couleur);
    neuf.scale.setScalar(ECHELLE_KART);
    const b = new THREE.Box3().setFromObject(neuf); a.hauteur = b.max.y - b.min.y;
    neuf.visible = a.modele.visible;
    neuf.position.copy(a.modele.position); neuf.quaternion.copy(a.modele.quaternion);
    this.scene.remove(a.modele); this.scene.add(neuf);
    a.modele = neuf; a.vehicule = v;
  }

  changerVehicule(v) {
    this.vehicule = vehiculeValide(v); this.vehiculeChoisi = true;
    try { localStorage.setItem('kart-vehicule', this.vehicule); } catch {}
    this.envoyer({ t: 'vehicule', v: this.vehicule });
  }

  changerNom(nom) {
    this.nom = nom.trim().slice(0, 20) || this.nom;
    try { localStorage.setItem('kart-nom', this.nom); } catch {}
    this.envoyer({ t: 'nom', nom: this.nom });
  }

  // À chaque image : envoyer notre état (20 fois/s) et placer les karts des autres
  maj(maintenant, dt) {
    // Cadence régulière : avant, « plus de 50 ms depuis le dernier envoi » ne tombait qu'une image sur 4 à
    // 60 images/s, soit 15 envois/s irréguliers. On avance maintenant d'un pas fixe de 50 ms.
    if (this.connecte && maintenant - this.dernierEnvoi >= PERIODE) {
      this.dernierEnvoi = maintenant - this.dernierEnvoi > PERIODE * 3 ? maintenant : this.dernierEnvoi + PERIODE;
      const k = this.kart, q = k.modele.quaternion;   // tel que dessiné : les autres voient aussi les tête-à-queue
      const r = (v, n = 100) => Math.round(v * n) / n;
      const e = [r(k.x), r(k.y), r(k.z), r(k.cap, 1000), r(q.x, 1000), r(q.y, 1000), r(q.z, 1000), r(q.w, 1000), r(k.braquage), r(k.tourRoues % (Math.PI * 2)), r(k.vitesse), r(k.vx), r(k.vz)];
      // Kart arrêté et rien de changé : inutile de le renvoyer 20 fois par seconde
      const pareil = this.dernierEtat && e.every((v, i) => v === this.dernierEtat[i]);
      if (!pareil || maintenant - this.dernierEnvoiReel >= IMMOBILE) {
        this.envoyer({ t: 'etat', e, s: Math.round(maintenant) });
        this.dernierEtat = e; this.dernierEnvoiReel = maintenant;
      }
    }
    for (const a of this.autres.values()) {
      const s = a.instantanes;
      if (!s.length) continue;
      // Le calage d'horloge affiché rejoint le calage mesuré en douceur (au plus 2 % de vitesse en plus ou en moins),
      // sauf grand écart (reconnexion) : pas d'à-coup quand on découvre un trajet un peu plus rapide
      const ecartVu = a.ecartVu ?? a.ecart, diff = a.ecart - ecartVu;
      a.ecartVu = Math.abs(diff) > 250 ? a.ecart : ecartVu + Math.max(-dt * 20, Math.min(dt * 20, diff));
      const cible = maintenant - a.ecartVu - a.retard;   // instant à afficher, dans l'horloge de l'envoyeur
      // Les deux instantanés qui encadrent l'instant à afficher
      let i = s.length - 1;
      while (i > 0 && s[i - 1].s > cible) i--;
      const B = s[i], A = s[Math.max(0, i - 1)];
      const u = B === A ? 1 : Math.min(1, Math.max(0, (cible - A.s) / (B.s - A.s)));
      const e = eInterp;
      for (let k = 0; k < 13; k++) e[k] = A.e[k] + (B.e[k] - A.e[k]) * u;
      e[3] = angle(A.e[3], B.e[3], u); e[9] = angle(A.e[9], B.e[9], u);
      // Retard ajusté en continu : s'il manque l'état suivant alors que le kart roule, on attend un peu plus ;
      // sinon on se rapproche doucement du direct. Plus la connexion est régulière, plus on voit les autres « en direct ».
      const enAvance = cible - B.s;
      if (enAvance > 0 && Math.abs(B.e[10]) > 0.05 && B === s[s.length - 1]) {
        a.retard = Math.min(RETARD.max, a.retard + 2);
        // En attendant l'état suivant, on prolonge la trajectoire avec la vitesse connue
        const h = Math.min(enAvance, PROLONGE) / 1000;
        e[0] += (B.e[11] || 0) * h; e[2] += (B.e[12] || 0) * h;
      } else a.retard = Math.max(RETARD.min, a.retard - dt * 10);
      const m = a.modele;
      m.visible = true;
      m.position.set(e[0], e[1], e[2]);
      m.quaternion.copy(qA.set(A.e[4], A.e[5], A.e[6], A.e[7])).slerp(qB.set(B.e[4], B.e[5], B.e[6], B.e[7]), u);
      // Roues : une valeur invalide reçue une seule fois (NaN) les faisait disparaître pour de bon
      // (« le kart de Gabriel n'a pas de roues », 19 nov.) ; on l'ignore et on garde l'angle dans [0, 2π[
      const braq = Number.isFinite(e[8]) ? e[8] : 0, vit = Number.isFinite(e[10]) ? e[10] : 0;
      for (const roue of m.roues) {
        if (roue.avant) roue.pivot.rotation.y = braq * 0.45;
        const ax = roue.axe.rotation.x + vit * dt / ((roue.rayon || 0.24) * ECHELLE_KART);
        roue.axe.rotation.x = Number.isFinite(ax) ? ax % (Math.PI * 2) : 0;
      }
      a.etiquette.position.set(e[0], e[1] + 0.95, e[2]);
      Object.assign(a.obstacle, { x: e[0], z: e[2], y: e[1], vx: e[11] || 0, vz: e[12] || 0, actif: true });
      a.vitesse = e[10]; a.cap = e[3]; a.y = e[1];
    }
  }
}

function lireVehicule() {
  try { const v = localStorage.getItem('kart-vehicule'); return v ? vehiculeValide(v) : null; } catch { return null; }
}

function lireNom() {
  try { const n = localStorage.getItem('kart-nom'); if (n) return n; } catch {}
  return '';
}

// Nom flottant au-dessus du kart
function etiquette(nom, couleur) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 64;
  const g = c.getContext('2d');
  g.font = 'bold 34px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  const l = Math.min(250, g.measureText(nom || 'Pilote').width + 28);
  g.fillStyle = 'rgba(0,0,0,0.55)'; g.beginPath(); g.roundRect(128 - l / 2, 6, l, 52, 14); g.fill();
  g.fillStyle = '#' + couleur.toString(16).padStart(6, '0'); g.fillRect(128 - l / 2 + 10, 26, 8, 12);
  g.fillStyle = '#fff'; g.fillText(nom || 'Pilote', 128 + 6, 33);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: true, transparent: true }));
  s.scale.set(1.6, 0.4, 1);
  return s;
}
