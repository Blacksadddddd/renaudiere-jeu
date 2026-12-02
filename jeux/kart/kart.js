// Le kart : son modèle 3D et sa physique « arcade ».
// La physique se fait surtout à plat (x, z) : vitesse, adhérence, dérapage, collisions 2D.
// La hauteur suit le terrain, avec des sauts quand le sol se dérobe. Simple, stable,
// et facile à synchroniser en réseau plus tard (l'état tient en quelques nombres).
import * as THREE from 'three';
import { altitude, obstacles, eaux, dansPolygone, limites, natureDuSol } from './monde.js';
import { portailTouche, destination } from './portails.js';

const REGLAGES = {
  vitesseMaxArriere: 5,
  acceleration: 9,
  freinage: 22,
  roulement: 0.35,       // ralentissement naturel sans gaz
  adherenceDerapage: 2.6,
  braquage: 2.3,         // rad/s au maximum
  pesanteur: 20,
  rayon: 0.5,            // rayon de collision du kart
  echelle: 0.5,          // taille du modèle (1 = kart de 1,9 m de long)
};
// Animations quand on est touché (voir Kart.encaisser) : durée (s) et freinage (taux par seconde)
// garde : part de la vitesse gardée au moment du choc. arret : le kart est cloué sur place (0 km/h) pendant toute
// l'animation (Hugues, 19 nov. soir : « marrons et noix doivent arrêter le joueur au moins une seconde et le
// réduire à 0 km/h, la châtaigne 2 secondes »).
const ANIMS = {
  toupie: { nom: 'toupie', duree: 1.1, freinage: 2.2, garde: 1 },           // banane : glisse en tournant
  salto: { nom: 'salto', duree: 1.2, freinage: 0, garde: 0, arret: true },   // noix
  saltoFort: { nom: 'salto', duree: 1.5, freinage: 0, garde: 0, arret: true }, // marron
  explosion: { nom: 'explosion', duree: 2.0, freinage: 0, garde: 0, arret: true }, // châtaigne
};
// Selon le sol : le gravier des allées est plus rapide, l'herbe glisse un peu, l'herbe haute des bois
// freine, l'asphalte de la route vers le village est le plus rapide. Valeurs de l'herbe haute et de
// l'asphalte : premier réglage, à ajuster en jouant.
const SOLS = {
  asphalte:   { vitesseMax: 27.5, acceleration: 12,  adherence: 18 },  // ~99 km/h (Hugues : « quasi 100 »)
  gravier:    { vitesseMax: 19.5, acceleration: 10,  adherence: 14 },
  herbe:      { vitesseMax: 16,   acceleration: 8.5, adherence: 6 },
  herbeHaute: { vitesseMax: 9,    acceleration: 6,   adherence: 5 },
};

export const ECHELLE_KART = REGLAGES.echelle;

export function creerModeleKart(couleur = 0xd23a2a) {
  const kart = new THREE.Group();
  const caisse = new THREE.MeshStandardMaterial({ color: couleur, roughness: 0.45, metalness: 0.2 });
  const noir = new THREE.MeshStandardMaterial({ color: 0x1d1d1f, roughness: 0.8 });
  const peau = new THREE.MeshStandardMaterial({ color: 0xe0b48f, roughness: 0.8 });
  const ajouter = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; kart.add(m); return m; };
  ajouter(new THREE.BoxGeometry(1.15, 0.18, 1.9), caisse, 0, 0.25, 0);          // châssis
  ajouter(new THREE.BoxGeometry(1.3, 0.22, 0.3), caisse, 0, 0.3, 1.05);          // pare-chocs avant
  ajouter(new THREE.BoxGeometry(0.7, 0.35, 0.5), caisse, 0, 0.45, 0.65);         // nez
  ajouter(new THREE.BoxGeometry(0.55, 0.45, 0.12), noir, 0, 0.55, -0.45);        // dossier
  ajouter(new THREE.BoxGeometry(0.5, 0.5, 0.35), caisse, 0, 0.75, -0.2);         // pilote (corps)
  ajouter(new THREE.SphereGeometry(0.2, 12, 10), peau, 0, 1.15, -0.2);           // tête
  ajouter(new THREE.SphereGeometry(0.23, 12, 10, 0, Math.PI * 2, 0, Math.PI / 2), caisse, 0, 1.18, -0.2); // casque
  ajouter(new THREE.TorusGeometry(0.17, 0.03, 6, 16), noir, 0, 0.75, 0.25).rotation.x = -0.9; // volant
  kart.caisse = caisse;
  kart.roues = [];
  for (const [x, z] of [[-0.62, 0.68], [0.62, 0.68], [-0.62, -0.68], [0.62, -0.68]]) {
    const pivot = new THREE.Group(); pivot.position.set(x, 0.24, z); kart.add(pivot);
    const roue = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.26, 14), noir);
    roue.rotation.z = Math.PI / 2; roue.castShadow = true;
    const axe = new THREE.Group(); axe.add(roue); pivot.add(axe);
    kart.roues.push({ pivot, axe, avant: z > 0 });
  }
  return kart;
}

export class Kart {
  constructor(x, z, cap) {
    this.modele = creerModeleKart();
    this.modele.scale.setScalar(REGLAGES.echelle);
    this.sol = 'herbe';
    this.turboT = 0;   // sans cela Math.max(undefined, 1,5) = NaN : le 1er champignon ne donnait pas de turbo
    this.depart = { x, z, cap };
    this.reinitialiser(x, z, cap);
    this.dernierSur = { x, z, cap };
    this.minuteurSur = 0;
    this.evenement = null; // message ponctuel pour l'interface (« Plouf ! »)
    // Pour les bruitages (son.js) : force du dernier choc (m/s), d'un atterrissage, plongeon dans l'eau
    this.impact = 0; this.atterrissage = 0; this.plouf = false;
  }
  reinitialiser(x, z, cap) {
    this.x = x; this.z = z; this.cap = cap;
    this.y = altitude(x, z); this.vy = 0;
    this.vx = 0; this.vz = 0;
    this.braquage = 0; this.auSol = true; this.tourRoues = 0; this.secousse = 0;
    this.orientation = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), cap);
  }
  // Retour en arrière (touche R) : on repart d'ici après « duree » secondes d'arrêt
  revenir(x, z, cap, duree = 0.5) {
    this.reinitialiser(x, z, cap);
    this.posGel = { x, z, cap }; this.gel = duree;
  }
  // Arrivée par un portail : devant lui, tourné vers l'extérieur, à la vitesse donnée
  teleporter(p, vitesse) {
    const a = p.arrivee;
    this.reinitialiser(a.x, a.z, a.cap);
    this.vx = Math.sin(a.cap) * vitesse; this.vz = Math.cos(a.cap) * vitesse;
    this.dernierSur = { x: a.x, z: a.z, cap: a.cap };
    this.attentePortail = 1.5;
    this.sortiDe = p;   // le portail par lequel on vient de ressortir (ne compte pas si on y rentre aussitôt)
    this.arrivees = (this.arrivees || 0) + 1;   // la caméra suit d'un coup (jeu.js)
  }
  // Poussée reçue lors d'un choc entre karts ; le tamponné fait un petit bond et se secoue
  appliquerChoc(dvx, dvz, tamponne) {
    this.vx += dvx; this.vz += dvz;
    this.impact = Math.max(this.impact, Math.hypot(dvx, dvz)); this.chocKart = true; // choc entre karts : « boing »
    if (tamponne) {
      this.secousse = 0.6;
      // Percuté fort (plus de 4 m/s de poussée, ~15 km/h) : on perd un point de vie (vie.js ; Hugues, 19 nov.)
      if (Math.hypot(dvx, dvz) > 4) this.blessure = 'choc';
      if (this.auSol) { this.auSol = false; this.vy = Math.min(3, 1 + Math.hypot(dvx, dvz) * 0.15); }
      this.evenement = this.evenement || 'Bing !';
    }
  }
  couleur(c) { this.modele.caisse.color.setHex(c); }
  get vitesse() { return this.vx * Math.sin(this.cap) + this.vz * Math.cos(this.cap); }

  // Touché par un objet : l'animation et la perte de vitesse dépendent de l'objet (Hugues, 19 nov. soir).
  // Pendant l'animation les commandes sont coupées et l'élan fond (freinage : taux par seconde).
  //  - banane : tête-à-queue, deux tours sur soi-même (1,1 s) ;
  //  - noix, marron : petit salto sur place, le kart est arrêté net (noix 1,2 s, marron 1,5 s) ;
  //  - châtaigne : projeté en l'air, 540° sur soi-même : on retombe dans l'autre sens, arrêté 2 s.
  encaisser(genre) {
    const A = ANIMS[{ noix: 'salto', marron: 'saltoFort', chataigne: 'explosion' }[genre] || 'toupie'];
    this.anim = { ...A, t: 0 }; this.turboT = 0;
    this.vx *= A.garde; this.vz *= A.garde;
    if (A.nom === 'salto') { this.auSol = false; this.vy = 4; }
    if (A.nom === 'explosion') {
      this.auSol = false; this.vy = 8;
      // Le kart finit dans l'autre sens : son cap est retourné tout de suite, le dessin rattrape en tournant
      this.cap += Math.PI;
      this.orientation.premultiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI));
    }
  }
  toupie() { this.encaisser('banane'); }
  get sonne() { return !!this.anim; }
  // Champignon ou départ turbo : boost temporaire (vitesse de pointe ×1,5, accélération ×3) + coup de pouce immédiat
  turbo(duree = 1.5, impulsion = 7) {
    this.turboT = Math.max(this.turboT, duree);
    const fx = Math.sin(this.cap), fz = Math.cos(this.cap);
    this.vx += fx * impulsion; this.vz += fz * impulsion;
  }

  pas(dt, ent) {
    // Arrêt après un retour (touche R) : le kart reste sur place, commandes sans effet (Hugues, 19 nov.)
    if (this.gel > 0) { this.gel = Math.max(0, this.gel - dt); const g = this.posGel; this.reinitialiser(g.x, g.z, g.cap); return; }
    const R = REGLAGES;
    if (this.anim) {
      this.anim.t += dt;
      if (this.anim.t >= this.anim.duree) this.anim = null;
      else {
        ent = {};
        if (this.anim.arret) { this.vx = 0; this.vz = 0; }
        else { const f = Math.exp(-this.anim.freinage * dt); this.vx *= f; this.vz *= f; }
      }
    }
    const fx = Math.sin(this.cap), fz = Math.cos(this.cap);  // avant
    const lx = fz, lz = -fx;                                  // côté
    let vAv = this.vx * fx + this.vz * fz, vLat = this.vx * lx + this.vz * lz;
    // « Près du sol » : tolère les micro-sauts sur les plis du terrain LiDAR
    const presDuSol = this.y - altitude(this.x, this.z) < 0.15;
    const adh = presDuSol ? 1 : 0.05;
    this.sol = natureDuSol(this.x, this.z);
    // Profil du véhicule (vehicules.js) : vitesse de pointe et accélération propres
    const P = this.profil || { vitesse: 1, acceleration: 1 }, R0 = this.modRole || { vitesse: 1, acceleration: 1 }, S0 = SOLS[this.sol];
    const S = { vitesseMax: S0.vitesseMax * P.vitesse * R0.vitesse, acceleration: S0.acceleration * P.acceleration * R0.acceleration, adherence: S0.adherence };
    if (this.turboT > 0) { this.turboT -= dt; S.vitesseMax *= 1.5; S.acceleration *= 3; ent = { ...ent, avant: true, gaz: 1 }; }

    // Gaz, frein, marche arrière
    // ent.gaz (0 à 1) et ent.direction (-1 à 1) : commandes progressives du joystick tactile
    const gaz = ent.gaz ?? 1;
    if (ent.avant && vAv < S.vitesseMax * gaz) vAv += S.acceleration * gaz * dt * adh * (1 - Math.max(0, vAv) / (S.vitesseMax * 1.15));
    // Plus vite que le sol ne le permet (passage du gravier à l'herbe) : on ralentit en douceur
    if (vAv > S.vitesseMax) vAv -= (vAv - S.vitesseMax) * Math.min(1, dt * 1.5);
    if (ent.arriere) vAv -= (vAv > 0.5 ? R.freinage : R.acceleration * 0.7) * dt * adh;
    vAv = Math.max(-R.vitesseMaxArriere, vAv);
    if (!ent.avant && !ent.arriere) vAv *= Math.exp(-R.roulement * dt * adh);
    if (this.auSol && !ent.avant && !ent.arriere && Math.abs(vAv) < 0.15) vAv = 0;
    // Adhérence latérale : faible en dérapage (frein à main)
    vLat *= Math.exp(-(ent.derapage ? R.adherenceDerapage : S.adherence) * dt * adh);

    // Direction : progressive, plus douce à haute vitesse, inversée en marche arrière
    const cible = ent.direction ?? ((ent.gauche ? 1 : 0) - (ent.droite ? 1 : 0));
    this.braquage += (cible - this.braquage) * Math.min(1, dt * 8);
    const facteur = Math.min(1, Math.abs(vAv) / 3) * (1 - 0.4 * Math.min(1, Math.abs(vAv) / S.vitesseMax));
    this.cap += this.braquage * R.braquage * facteur * Math.sign(vAv) * dt * (ent.derapage ? 1.35 : 1) * (presDuSol ? 1 : 0.4);

    // La vitesse est recomposée dans l'ancien cap : quand le kart tourne, son élan garde
    // un peu sa direction (glissement latéral), que l'adhérence du sol résorbe ensuite.
    this.vx = fx * vAv + lx * vLat;
    this.vz = fz * vAv + lz * vLat;
    const nfx = Math.sin(this.cap), nfz = Math.cos(this.cap);

    // Pente : la pesanteur tire le kart vers le bas de la côte
    if (presDuSol) {
      const gx = (altitude(this.x + 0.5, this.z) - altitude(this.x - 0.5, this.z));
      const gz = (altitude(this.x, this.z + 0.5) - altitude(this.x, this.z - 0.5));
      this.vx -= gx * R.pesanteur * 0.45 * dt;
      this.vz -= gz * R.pesanteur * 0.45 * dt;
      // À l'arrêt sur une pente douce, les roues tiennent (frottement statique)
      const auRepos = !ent.avant && !ent.arriere && Math.hypot(this.vx, this.vz) < 0.6;
      if (auRepos && Math.hypot(gx, gz) < 0.25) { this.vx = 0; this.vz = 0; }
    }

    this.x += this.vx * dt; this.z += this.vz * dt;
    this.collisions();

    // Vertical : suivre le sol, ou voler quand il se dérobe
    const sol = altitude(this.x, this.z);
    if (this.auSol) {
      const vySol = (sol - this.y) / dt;
      if (vySol < this.vy - R.pesanteur * dt * 1.5) {
        this.auSol = false; // le sol descend plus vite que la chute : on décolle
      } else { this.vy = vySol; this.y = sol; }
    }
    if (!this.auSol) {
      this.vy -= R.pesanteur * dt; this.y += this.vy * dt;
      if (this.y <= sol) { this.atterrissage = Math.max(this.atterrissage, -this.vy); this.y = sol; this.vy = 0; this.auSol = true; }
    }

    // Eau : plouf, et on ressort par un portail tiré au hasard (Hugues, 19 nov. 2026)
    for (const e of eaux) {
      const b = e.boite;
      if (this.x < b.o || this.x > b.e || this.z < b.n || this.z > b.s) continue;
      if (this.y < e.niveau + 0.25 && dansPolygone(this.x, this.z, e.contour)) {
        this.plouf = true;
        const p = destination(null);
        if (p) { this.teleporter(p, 0); this.evenement = 'Plouf ! ' + p.nom; }
        else { this.evenement = 'Plouf !'; const s = this.dernierSur; this.reinitialiser(s.x, s.z, s.cap); }
        return;
      }
    }
    // Portails : on ressort ailleurs avec son élan (petite pause pour ne pas repartir aussitôt)
    this.attentePortail = Math.max(0, (this.attentePortail || 0) - dt);
    if (!this.attentePortail) {
      const p = portailTouche(this.x, this.z, this.portailsActifs !== false);
      if (p) {
        // Course aux portails (minijeu.js) : chaque portail ne compte qu'une fois (Hugues, 19 nov.), et pas
        // celui dont on vient de sortir (demi-tour aussitôt)
        this.portailsVus ??= new Set();
        if (p !== this.sortiDe && !this.portailsVus.has(p)) { this.portailsVus.add(p); this.portailsFranchis = (this.portailsFranchis || 0) + 1; }
        const q = destination(p);
        this.teleporter(q, Math.max(Math.abs(vAv), 5)); this.teleporte = true;
        this.evenement = 'Pouf ! ' + q.nom;
        return;
      }
    }
    this.minuteurSur += dt;
    if (this.auSol && this.minuteurSur > 1 && Math.abs(vAv) > 1) {
      this.minuteurSur = 0; this.dernierSur = { x: this.x - nfx * 4, z: this.z - nfz * 4, cap: this.cap };
    }
    this.tourRoues += vAv * dt / (0.24 * REGLAGES.echelle);
  }

  // Le kart est un cercle ; on le repousse hors des bâtiments, murs, haies et troncs,
  // et on retire la part de vitesse qui fonce dans l'obstacle (avec un petit rebond).
  collisions() {
    const r = REGLAGES.rayon;
    const repousser = (nx, nz, prof) => {
      this.x += nx * prof; this.z += nz * prof;
      const vn = this.vx * nx + this.vz * nz;
      if (vn < 0) { this.impact = Math.max(this.impact, -vn); this.vx -= nx * vn * 1.25; this.vz -= nz * vn * 1.25; this.vx *= 0.85; this.vz *= 0.85; }
    };
    const pointSegment = (px, pz, ax, az, bx, bz) => {
      const dx = bx - ax, dz = bz - az, l2 = dx * dx + dz * dz;
      const t = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / l2)) : 0;
      return [ax + t * dx, az + t * dz];
    };
    const dedansBoite = b => this.x > b.o && this.x < b.e && this.z > b.n && this.z < b.s;

    for (const p of obstacles.polygones) {
      if (!dedansBoite(p.boite)) continue;
      const c = p.contour;
      let meilleur = null, dMin = Infinity;
      for (let i = 0; i < c.length; i++) {
        const a = c[i], b = c[(i + 1) % c.length];
        const [qx, qz] = pointSegment(this.x, this.z, a[0], a[1], b[0], b[1]);
        const d = Math.hypot(this.x - qx, this.z - qz);
        if (d < dMin) { dMin = d; meilleur = [qx, qz]; }
      }
      const dedans = dansPolygone(this.x, this.z, c);
      if (!dedans && dMin >= r) continue;
      let nx = (this.x - meilleur[0]) / (dMin || 1), nz = (this.z - meilleur[1]) / (dMin || 1);
      if (dedans) { nx = -nx; nz = -nz; repousser(nx, nz, dMin + r); }
      else repousser(nx, nz, r - dMin);
    }
    for (const s of obstacles.segments) {
      if (!dedansBoite(s.boite)) continue;
      const [qx, qz] = pointSegment(this.x, this.z, s.a[0], s.a[1], s.b[0], s.b[1]);
      const d = Math.hypot(this.x - qx, this.z - qz), lim = r + s.r;
      if (d < lim && d > 1e-6) repousser((this.x - qx) / d, (this.z - qz) / d, lim - d);
    }
    // Troncs, buissons, animaux : petit rebond pour ne pas rester collé contre (Hugues, 21 nov.) —
    // on ressort à au moins 1,2 m/s, et un léger glissement de côté fait contourner l'obstacle pris de face
    const rebondirCercle = (nx, nz, prof) => {
      this.x += nx * (prof + 0.03); this.z += nz * (prof + 0.03);
      const vn = this.vx * nx + this.vz * nz;
      if (vn >= 1.2) return;
      if (vn < 0) this.impact = Math.max(this.impact, -vn);
      const sortie = Math.max(-vn * 0.45, 1.2);
      this.vx += nx * (sortie - vn); this.vz += nz * (sortie - vn);
      const tx = -nz, tz = nx, vt = this.vx * tx + this.vz * tz;
      if (Math.abs(vt) < 0.8) { const s = vt >= 0 ? 1 : -1; this.vx += tx * s * (0.8 - Math.abs(vt)); this.vz += tz * s * (0.8 - Math.abs(vt)); }
      this.vx *= 0.9; this.vz *= 0.9;
    };
    for (const c of obstacles.cercles) {
      const dx = this.x - c.x, dz = this.z - c.z, lim = r + c.r;
      if (Math.abs(dx) > lim || Math.abs(dz) > lim) continue;
      const d = Math.hypot(dx, dz);
      if (d < lim && d > 1e-6) rebondirCercle(dx / d, dz / d, lim - d);
    }
    // Les karts des autres joueurs (chacun gère son propre choc : c'est symétrique)
    // On se sépare ici ; l'échange d'élan (qui pousse qui) est réglé par le réseau
    for (const c of obstacles.karts) {
      if (!c.actif || Math.abs(c.y - this.y) > 1.5) continue;
      const dx = this.x - c.x, dz = this.z - c.z, lim = r + c.r, d = Math.hypot(dx, dz);
      if (d < lim && d > 1e-6) {
        this.x += dx / d * (lim - d); this.z += dz / d * (lim - d);
        this.surChocKart?.(c, dx / d, dz / d);
      }
    }
    // Bord de la carte
    this.x = Math.max(limites.ouest, Math.min(limites.est, this.x));
    this.z = Math.max(limites.nord, Math.min(limites.sud, this.z));
  }

  // Met le modèle 3D à jour : position, inclinaison selon le terrain, roues qui tournent
  majModele(dt) {
    const m = this.modele;
    m.position.set(this.x, this.y, this.z);
    const cible = new THREE.Quaternion();
    if (this.auSol) {
      const e = 0.5;
      const n = new THREE.Vector3(
        altitude(this.x - e, this.z) - altitude(this.x + e, this.z), 2 * e,
        altitude(this.x, this.z - e) - altitude(this.x, this.z + e)).normalize();
      const avant = new THREE.Vector3(Math.sin(this.cap), 0, Math.cos(this.cap));
      avant.addScaledVector(n, -avant.dot(n)).normalize();
      const cote = new THREE.Vector3().crossVectors(n, avant);
      cible.setFromRotationMatrix(new THREE.Matrix4().makeBasis(cote, n, avant));
      this.orientation.slerp(cible, Math.min(1, dt * 12));
    } else {
      const cap = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), this.cap);
      this.orientation.slerp(cap, Math.min(1, dt * 2));
    }
    m.quaternion.copy(this.orientation);
    if (this.anim) {
      const A = this.anim, u = A.t / A.duree, sortie = x => 1 - (1 - x) ** 3, douce = x => x * x * (3 - 2 * x);
      if (A.nom === 'toupie') {
        m.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), u * Math.PI * 4));
      } else if (A.nom === 'salto') {
        // Un tour complet vers l'avant (le nez plonge d'abord), un peu soulevé pour ne pas rentrer dans le sol
        const e = douce(Math.min(1, A.t / 0.8));
        m.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), e * Math.PI * 2));
        m.position.y += Math.sin(e * Math.PI) * 0.5;
      } else {
        // 540° pendant le vol (0,8 s), en ralentissant : le dessin part de l'ancien sens et finit dans le nouveau
        const e = sortie(Math.min(1, A.t / 0.8));
        m.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -3 * Math.PI * (1 - e)));
      }
    }
    // Secousse après un choc : le kart tangue quelques instants
    if (this.secousse > 0) {
      this.secousse = Math.max(0, this.secousse - dt);
      const a = this.secousse * 0.5 * Math.sin(this.secousse * 40);
      m.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, a * 1.5, a)));
    }
    for (const r of m.roues) {
      if (r.avant) r.pivot.rotation.y = this.braquage * 0.45;
      r.axe.rotation.x = this.tourRoues * 0.24 / (r.rayon || 0.24);   // les grandes roues tournent moins vite
    }
  }
}
