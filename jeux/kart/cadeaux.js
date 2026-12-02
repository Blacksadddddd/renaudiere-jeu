// Cadeaux façon Mario Kart (Hugues, 19 nov. 2026).
//  - Des boîtes « ? » en rangées de trois sur les lignes droites du circuit. En passer une donne un objet tiré au
//    hasard ; la boîte revient au bout de 5 s. Les boîtes sont propres à chaque joueur (pas d'échange réseau).
//  - Les objets :
//      peau de banane : posée derrière soi ; celui qui roule dessus fait un tête-à-queue ;
//      noix (carapace verte) : part tout droit et rebondit sur les murs ;
//      marron (carapace rouge) : file vers le kart le plus proche devant soi ;
//      châtaigne (carapace bleue) : vole au-dessus de tout et tombe sur le premier de la course.
//    En course, les derniers reçoivent plus souvent marrons et châtaignes (pour la remontada).
//  - Touche E (ou le bouton sur téléphone) : utiliser l'objet.
//  - Multijoueur : les bananes sont gardées par le serveur ; les projectiles sont calculés par celui qui les lance
//    (position envoyée 20 fois par seconde) ; chacun vérifie s'il est touché et le dit ; tout le monde l'entend.
import * as THREE from 'three';
import { altitude, obstacles, dansPolygone } from './monde.js';
import { CIRCUIT } from './circuit.js';

const RETOUR_BOITE = 5;        // s avant qu'une boîte prise revienne
const PROTECTION = 1.5;        // s pendant lesquelles on ne glisse pas sur sa propre banane
const RAYON_BOITE = 1.3, RAYON_BANANE = 0.85, RAYON_PROJ = 1.1, RAYON_CHUTE = 3;
// Rangées de boîtes : au milieu des lignes droites (entre deux portes du circuit), en travers de l'allée
const RANGEES = [[8, 9], [17, 18], [29, 30], [36, 37]];
const SVG_NOIX = '<svg viewBox="0 0 40 40" width="38" height="38" style="display:block;margin:0 auto" aria-hidden="true"><ellipse cx="20" cy="20" rx="14" ry="17" fill="#c99a5b" stroke="#7a5022" stroke-width="2"/><path d="M20 3 C18.5 12 21.5 28 20 37" fill="none" stroke="#7a5022" stroke-width="2.2"/><path d="M11 12 Q15 15 12 20 Q16 24 12 29 M29 12 Q25 15 28 20 Q24 24 28 29 M14 8 Q17 11 15 14 M26 8 Q23 11 25 14" fill="none" stroke="#8f612d" stroke-width="1.6" stroke-linecap="round"/><ellipse cx="14.5" cy="13" rx="2.5" ry="4" fill="#f0d3a0" opacity="0.45"/></svg>';
export const OBJETS = {
  banane: { nom: 'Peau de banane', icone: '🍌', couleur: '#ffd21f' },
  noix: { nom: 'Noix', icone: SVG_NOIX, couleur: '#3ecf6a', vitesse: 24, vie: 8 },
  marron: { nom: 'Marron', icone: '🌰', couleur: '#e5383b', vitesse: 22, vie: 8 },
  chataigne: { nom: 'Châtaigne', icone: '🌰', couleur: '#3a8bff', vitesse: 30, vie: 15 },
  champignon: { nom: 'Champignon', icone: '🍄', couleur: '#ff7a1a' },   // gros coup d'accélération (Hugues, 19 nov.)
};
// Chances (en %) selon la place en course : premier, milieu, dernier ; hors course : « libre »
const CHANCES = {
  premier: { banane: 40, noix: 35, marron: 10, chataigne: 0, champignon: 15 },
  milieu: { banane: 20, noix: 25, marron: 25, chataigne: 10, champignon: 20 },
  dernier: { banane: 5, noix: 15, marron: 30, chataigne: 25, champignon: 25 },
  libre: { banane: 30, noix: 25, marron: 20, chataigne: 5, champignon: 20 },
};

export class Cadeaux {
  // ordre() : ids des joueurs du premier au dernier pendant une course en direct (null hors course)
  constructor(scene, kart, reseau, ombres, ordre = () => null) {
    Object.assign(this, { scene, kart, reseau, ombres, ordre });
    this.objet = null;
    this.bananes = new Map();        // id -> { x, z, par, pose, mesh }
    this.projectiles = new Map();    // les nôtres : id -> { k, x, y, z, vx, vz, vie, cible, phase, mesh }
    this.distants = new Map();       // ceux des autres : id -> { k, x, y, z, par, vu, mesh }
    this.compteur = 0; this.dernierEnvoi = 0;
    this.sons = [];                  // bruits à jouer (lus par jeu.js)
    this.effets = [];                // explosions en cours
    this.finsVues = new Set();       // projectiles dont on a déjà montré la fin (plusieurs victimes possibles)
    this.annonces = [];              // messages pour l'écran (lus par jeu.js)
    this.boites = [];
    const geo = new THREE.BoxGeometry(0.9, 0.9, 0.9);
    const mat = new THREE.MeshStandardMaterial({ map: textureBoite(), transparent: true, opacity: 0.88, emissive: 0x222222, roughness: 0.3 });
    for (const [i, j] of RANGEES) {
      const [ax, az] = CIRCUIT.portes[i], [bx, bz] = CIRCUIT.portes[j];
      const mx = (ax + bx) / 2, mz = (az + bz) / 2, l = Math.hypot(bx - ax, bz - az), px = -(bz - az) / l, pz = (bx - ax) / l;
      for (const d of [-1.8, 0, 1.8]) {
        const x = mx + px * d, z = mz + pz * d, mesh = new THREE.Mesh(geo, mat);
        mesh.castShadow = ombres; scene.add(mesh);
        this.boites.push({ x, z, y: altitude(x, z) + 0.85, mesh, retour: 0, phase: Math.random() * 6 });
      }
    }
    reseau.surCadeau = m => this.recevoir(m);
  }

  moi() { return this.reseau.id ?? 0; }
  nomDe(id) { return this.reseau.nomDe(id); }

  // --- À chaque image ------------------------------------------------------------------------------
  maj(dt, temps) {
    this.temps = temps;
    const k = this.kart;
    this.majEffets(dt);
    for (const b of this.boites) {
      const visible = temps >= b.retour;
      b.mesh.visible = visible;
      b.mesh.position.set(b.x, b.y + Math.sin(temps * 2 + b.phase) * 0.12, b.z);
      b.mesh.rotation.set(0.4, temps * 1.5 + b.phase, 0.3);
      if (visible && Math.hypot(k.x - b.x, k.z - b.z) < RAYON_BOITE && Math.abs(k.y - b.y) < 2) {
        b.retour = temps + RETOUR_BOITE;
        if (!this.objet) { this.objet = this.tirage(); k.evenement = OBJETS[this.objet].nom + ' !'; this.sons.push('ramasse'); }
      }
    }
    // Bananes
    for (const [id, b] of this.bananes) {
      if (b.par === this.moi() && temps - b.pose < PROTECTION) continue;
      if (Math.hypot(k.x - b.x, k.z - b.z) < RAYON_BANANE && Math.abs(k.y - altitude(b.x, b.z)) < 1) {
        this.retirerBanane(id);
        this.reseau.envoyer({ t: 'banane-touchee', id });
        this.toucher('Glissade !', 'banane');
      }
    }
    // Nos projectiles : trajectoire, envoi, touche sur nous-mêmes (une noix qui revient après un rebond…)
    for (const [id, p] of this.projectiles) {
      const ax = p.x, az = p.z;
      this.avancer(p, dt);
      if (p.vie <= 0) {
        this.finProjectile(id, true); continue;
      }
      // Noix et marrons explosent sur une peau de banane, qui disparaît (Hugues, 19 nov.)
      if (p.k !== 'chataigne') {
        const bid = this.bananeSurTrajet(ax, az, p.x, p.z);
        if (bid != null) {
          const b = this.retirerBanane(bid);
          this.reseau.envoyer({ t: 'banane-detruite', id: bid });
          this.eclat(p.k, b.x, altitude(b.x, b.z) + 0.3, b.z);
          this.finProjectile(id, true); continue;
        }
      }
      // Châtaigne : quand elle arrive au sol, elle touche tous les joueurs à moins de 3 m (Hugues, 19 nov.)
      if (p.k === 'chataigne') {
        if (p.y - altitude(p.x, p.z) < 1.2) this.exploserChataigne(id, p);
        continue;
      }
      // Le lanceur décide d'après ce qu'il voit : les autres karts sont affichés avec un peu de retard, et la
      // victime, à sa vraie position, est déjà plus loin ; sans cela noix et marrons semblaient les traverser.
      const victime = this.autreTouche(p, ax, az);
      if (victime != null) {
        const o = this.reseau.autres.get(victime).obstacle, ch = p.k === 'chataigne';
        this.eclat(p.k, ch ? o.x : p.x, ch ? o.y : p.y, ch ? o.z : p.z);
        this.finProjectile(id, false);
        this.reseau.envoyer({ t: 'proj-frappe', id, a: victime, k: p.k });
        this.annonces.push(this.nomDe(victime) + ' est touché !'); this.sons.push('glisse');
        continue;
      }
      if (this.nousTouche(p, temps - p.depart > 0.6)) {
        this.eclatSurNous(p.k);
        this.finProjectile(id, false); this.reseau.envoyer({ t: 'proj-touche', id }); this.toucher(OBJETS[p.k].nom + ' !', p.k);
      }
    }
    // Pas fixe de 50 ms (avant : « plus de 50 ms » ne tombait qu'une image sur 4, soit 15 envois/s irréguliers)
    if (this.projectiles.size && temps - this.dernierEnvoi >= 0.05) {
      this.dernierEnvoi = temps - this.dernierEnvoi > 0.15 ? temps : this.dernierEnvoi + 0.05;
      const r = v => Math.round(v * 100) / 100;
      for (const [id, p] of this.projectiles) this.reseau.envoyer({ t: 'proj', id, k: p.k, x: r(p.x), y: r(p.y), z: r(p.z) });
    }
    // Projectiles des autres : on les dessine ; s'ils nous touchent, on le dit
    for (const [id, p] of this.distants) {
      if (temps - p.vu > 1.5) { this.retirerDistant(id); continue; }   // plus de nouvelles : le lanceur est parti
      p.mesh.position.lerp(new THREE.Vector3(p.x, p.y, p.z), Math.min(1, dt * 15));
      p.mesh.rotation.y += dt * 8;
      if (this.nousTouche(p, true)) {
        (this.dejaTouche ??= new Set()).add(id); this.finsVues.add(id);
        this.eclatSurNous(p.k);
        this.retirerDistant(id);
        this.reseau.envoyer({ t: 'proj-touche', id });
        this.toucher(OBJETS[p.k].nom + ' de ' + this.nomDe(p.par) + ' !', p.k);
      }
    }
  }

  // La châtaigne touche le sol : grosse explosion ; tous les karts à moins de 3 m (nous compris) sont touchés
  exploserChataigne(id, p) {
    const c = this.positionDe(p.cible) || p;
    this.eclat('chataigne', c.x, altitude(c.x, c.z), c.z);
    this.finsVues.add(id);
    this.finProjectile(id, false);
    let victimes = 0;
    for (const [aid, a] of this.reseau.autres) {
      const o = a.obstacle;
      if (o.actif && Math.hypot(o.x - c.x, o.z - c.z) < RAYON_CHUTE) {
        this.reseau.envoyer({ t: 'proj-frappe', id, a: aid, k: 'chataigne' }); victimes++;
        this.annonces.push(this.nomDe(aid) + ' est touché !');
      }
    }
    const K = this.kart;
    if (Math.hypot(K.x - c.x, K.z - c.z) < RAYON_CHUTE) {
      this.reseau.envoyer({ t: 'proj-touche', id }); victimes++;
      this.toucher('Châtaigne !', 'chataigne');
    } else if (victimes) this.sons.push('glisse');
    if (!victimes) this.reseau.envoyer({ t: 'proj-fin', id });
  }

  // Un autre kart (tel qu'affiché) sur le trajet du projectile pendant cette image ?
  autreTouche(p, ax, az) {
    for (const [aid, a] of this.reseau.autres) {
      const o = a.obstacle;
      if (!o.actif) continue;
      if (p.k === 'chataigne') {
        if (Math.hypot(o.x - p.x, o.z - p.z) < RAYON_CHUTE && p.y - altitude(p.x, p.z) < 1.2) return aid;
        continue;
      }
      const dx = p.x - ax, dz = p.z - az, l2 = dx * dx + dz * dz;
      const t = l2 ? Math.max(0, Math.min(1, ((o.x - ax) * dx + (o.z - az) * dz) / l2)) : 0;
      if (Math.hypot(o.x - (ax + t * dx), o.z - (az + t * dz)) < RAYON_PROJ && Math.abs(p.y - o.y) < 1.5) return aid;
    }
    return null;
  }

  // Touché : l'animation dépend de l'objet (banane : tête-à-queue ; noix, marron : salto ; châtaigne : 540° en l'air)
  toucher(message, genre) {
    const k = this.kart;
    k.encaisser(genre); k.evenement = message; this.sons.push('glisse');
    if (this.objetsBlessent) k.blessure = 'objet';   // bataille de cœurs : un objet reçu coûte un cœur
  }
  eclatSurNous(k) {
    const K = this.kart;
    this.eclat(k, K.x, K.y + (k === 'chataigne' ? 0 : 0.3), K.z);
  }
  bananeSurTrajet(ax, az, bx, bz) {
    const dx = bx - ax, dz = bz - az, l2 = dx * dx + dz * dz;
    for (const [id, b] of this.bananes) {
      const t = l2 ? Math.max(0, Math.min(1, ((b.x - ax) * dx + (b.z - az) * dz) / l2)) : 0;
      if (Math.hypot(b.x - (ax + t * dx), b.z - (az + t * dz)) < 0.7) return id;
    }
    return null;
  }

  // --- Explosions : petite pour une noix ou un marron, grosse pour la châtaigne ------------------------
  eclat(k, x, y, z) {
    const gros = k === 'chataigne';
    const g = new THREE.Group(); g.position.set(x, y + (gros ? 0.6 : 0.2), z);
    const coeur = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: gros ? 0xdfeaff : 0xfff2b0, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    const feu = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: gros ? 0x3a8bff : HALO[k], transparent: true, depthWrite: false, opacity: 0.7 }));
    g.add(feu, coeur);
    let onde = null, colonne = null;
    if (gros) {   // onde de choc au sol et colonne de flammes
      onde = new THREE.Mesh(new THREE.RingGeometry(0.8, 1, 40), new THREE.MeshBasicMaterial({ color: 0xffb040, transparent: true, side: THREE.DoubleSide, depthWrite: false }));
      onde.rotation.x = -Math.PI / 2; onde.position.y = -0.5; g.add(onde);
      colonne = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 1.4, 1, 16, 1, true), new THREE.MeshBasicMaterial({ color: 0xff8a2a, transparent: true, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      colonne.position.y = 0.5; g.add(colonne);
    }
    this.scene.add(g);
    this.effets.push({ g, coeur, feu, onde, colonne, t: 0, duree: gros ? 1.1 : 0.4, taille: gros ? 5 : 1.1 });
    this.sons.push(gros ? 'boum' : 'eclat');
  }
  majEffets(dt) {
    for (const e of [...this.effets]) {
      e.t += dt;
      const u = Math.min(1, e.t / e.duree), s = e.taille * (0.2 + 0.8 * Math.sqrt(u));
      e.feu.scale.setScalar(s); e.feu.material.opacity = 0.75 * (1 - u);
      e.coeur.scale.setScalar(s * 0.6 * (1 - u * 0.5)); e.coeur.material.opacity = 1 - u;
      if (e.onde) { e.onde.scale.setScalar(e.taille * 2.2 * u + 0.5); e.onde.material.opacity = 1 - u; }
      if (e.colonne) { e.colonne.scale.set(s * 0.5, e.taille * 1.6 * Math.min(1, u * 3), s * 0.5); e.colonne.material.opacity = 0.8 * (1 - u); }
      if (u >= 1) { this.scene.remove(e.g); this.effets.splice(this.effets.indexOf(e), 1); }
    }
  }
  nousTouche(p, permis) {
    if (!permis) return false;
    const k = this.kart;
    if (p.k === 'chataigne') return Math.hypot(k.x - p.x, k.z - p.z) < RAYON_CHUTE && p.y - altitude(p.x, p.z) < 1.2;
    // Distance au trajet depuis la position précédente : à 24 m/s, un projectile avance de plus d'1 m
    // entre deux positions reçues et sauterait par-dessus le kart
    const ax = p.px ?? p.x, az = p.pz ?? p.z, dx = p.x - ax, dz = p.z - az, l2 = dx * dx + dz * dz;
    const t = l2 ? Math.max(0, Math.min(1, ((k.x - ax) * dx + (k.z - az) * dz) / l2)) : 0;
    const d = Math.hypot(k.x - (ax + t * dx), k.z - (az + t * dz));
    p.px = p.x; p.pz = p.z;
    return d < RAYON_PROJ && Math.abs(p.y - k.y) < 1.2;
  }

  // Tirage selon la place en course
  tirage() {
    const ordre = this.ordre(), n = ordre?.length || 0, i = ordre ? ordre.indexOf(this.moi()) : -1;
    // En course : le premier (et aussi un pilote seul, ou déjà arrivé) ne gagne jamais de châtaigne (Hugues)
    const table = !ordre ? CHANCES.libre : i <= 0 || n < 2 ? CHANCES.premier : i === n - 1 ? CHANCES.dernier : CHANCES.milieu;
    let t = Math.random() * 100;
    for (const [nom, c] of Object.entries(table)) if ((t -= c) < 0) return nom;
    return 'banane';
  }

  // Champignon du turbo : appelé APRÈS la physique et le dessin du kart (jeu.js), sinon il est dessiné
  // à la position de l'image précédente et traîne derrière le kart lancé à pleine vitesse.
  // Il suit le vrai turbo du kart : il disparaît si le turbo s'arrête (banane, explosion…).
  majChampignon(dt, temps) {
    const c = this.champi, k = this.kart;
    if (!c) return;
    c.t += dt;
    if (k.turboT <= 0) { this.scene.remove(c.mesh); this.champi = null; return; }
    // Apparition « pop » (grossit avec un léger rebond), puis rétrécit pendant les 0,25 dernières secondes
    const entree = Math.min(1, c.t / 0.2), pop = entree < 1 ? entree * (1 + 0.35 * Math.sin(entree * Math.PI)) : 1;
    const m = c.mesh, p = k.modele.position;
    m.visible = k.modele.visible;
    m.scale.setScalar(Math.max(0.01, pop * Math.min(1, k.turboT / 0.25)));
    m.position.set(p.x, p.y + (k.hauteur ?? 0.6) + 0.45 + Math.sin(temps * 6) * 0.08, p.z);
    m.rotation.y = temps * 5;
  }

  // --- Utiliser l'objet (touche E / bouton) ---------------------------------------------------------
  utiliser() {
    const o = this.objet;
    if (!o) return;
    this.objet = null;
    const k = this.kart, fx = Math.sin(k.cap), fz = Math.cos(k.cap);
    if (o === 'champignon') {
      k.turbo(); k.evenement = 'Turbo !'; this.sons.push('pouf');
      // Petit champignon 3D qui flotte au-dessus du kart pendant le turbo (visuel uniquement)
      if (!this.champi) {
        this.champi = { mesh: dessinChampignon(), t: 0 };
        this.scene.add(this.champi.mesh);
      } else this.champi.t = 0;
      return;
    }
    if (o === 'banane') {
      const x = k.x - fx * 1.4, z = k.z - fz * 1.4, id = `${this.moi()}-${++this.compteur}`;
      this.ajouterBanane(id, x, z, this.moi());
      this.reseau.envoyer({ t: 'banane', id, x: Math.round(x * 100) / 100, z: Math.round(z * 100) / 100 });
      this.sons.push('pose'); return;
    }
    const def = OBJETS[o], id = `${this.moi()}-${++this.compteur}`;
    const x = k.x + fx * 1.3, z = k.z + fz * 1.3;
    const p = { k: o, x, z, y: altitude(x, z) + 0.35, vx: fx * def.vitesse, vz: fz * def.vitesse, vie: def.vie, depart: this.temps, rebonds: 0,
      cible: o === 'noix' ? null : this.choisirCible(o), mesh: dessinProjectile(o) };
    this.scene.add(p.mesh);
    this.projectiles.set(id, p);
    this.sons.push('lance');
  }

  // La cible : un id de joueur (le nôtre compris) ou null
  choisirCible(k) {
    const moi = this.moi(), K = this.kart, autres = [...this.reseau.autres.entries()].filter(([, a]) => a.obstacle.actif);
    if (k === 'chataigne') {
      // Le premier de la course ; hors course, un autre joueur au hasard ; seul : soi-même (attention !)
      const ordre = this.ordre();
      if (ordre?.length) return ordre[0];
      if (!autres.length) return moi;
      return autres[Math.floor(Math.random() * autres.length)][0];
    }
    // Marron : le plus proche devant soi (dans un cône de ±60°)
    const fx = Math.sin(K.cap), fz = Math.cos(K.cap);
    let meilleur = null, dMin = Infinity;
    for (const [id, a] of autres) {
      const dx = a.obstacle.x - K.x, dz = a.obstacle.z - K.z, d = Math.hypot(dx, dz);
      if (d > 2 && (dx * fx + dz * fz) / d > 0.5 && d < dMin) { dMin = d; meilleur = id; }
    }
    return meilleur;
  }
  positionDe(id) {
    if (id === this.moi()) return { x: this.kart.x, y: this.kart.y, z: this.kart.z };
    const a = this.reseau.autres.get(id);
    return a?.obstacle.actif ? { x: a.obstacle.x, y: a.obstacle.y, z: a.obstacle.z } : null;
  }

  // Trajectoire d'un de nos projectiles
  avancer(p, dt) {
    p.vie -= dt;
    p.mesh.rotation.y += dt * 10;
    if (p.k === 'chataigne') {
      const c = this.positionDe(p.cible);
      if (!c) { p.vie = 0; return; }
      const dx = c.x - p.x, dz = c.z - p.z, d = Math.hypot(dx, dz), sol = altitude(p.x, p.z);
      if (d > 2) {   // en vol, haut au-dessus de tout
        const v = OBJETS.chataigne.vitesse * dt;
        p.x += dx / d * Math.min(v, d); p.z += dz / d * Math.min(v, d);
        p.y += (sol + 8 - p.y) * Math.min(1, dt * 3);
      } else {       // au-dessus de la cible : elle tombe
        p.x += dx * Math.min(1, dt * 8); p.z += dz * Math.min(1, dt * 8);
        p.y -= 18 * dt;
        p.y = Math.max(p.y, sol + 0.2);   // au sol : exploserChataigne s'en charge (maj)
      }
      p.mesh.position.set(p.x, p.y, p.z);
      return;
    }
    if (p.k === 'marron' && p.cible != null) {
      const c = this.positionDe(p.cible);
      if (c) {   // il tourne vers sa cible (5 rad/s au plus, pour rater moins souvent)
        const voulu = Math.atan2(c.x - p.x, c.z - p.z), cap = Math.atan2(p.vx, p.vz);
        let d = voulu - cap; d = Math.atan2(Math.sin(d), Math.cos(d));
        const nc = cap + Math.max(-5 * dt, Math.min(5 * dt, d)), v = OBJETS.marron.vitesse;
        p.vx = Math.sin(nc) * v; p.vz = Math.cos(nc) * v;
      }
    }
    // Petits pas pour ne pas traverser les murs, rebond sur les obstacles
    const n = Math.ceil(Math.hypot(p.vx, p.vz) * dt / 0.3);
    for (let i = 0; i < n; i++) {
      p.x += p.vx * dt / n; p.z += p.vz * dt / n;
      if (rebondir(p, 0.25) && ++p.rebonds > 8) p.vie = 0;
    }
    p.y = altitude(p.x, p.z) + 0.35;
    p.mesh.position.set(p.x, p.y, p.z);
  }

  finProjectile(id, prevenir) {
    const p = this.projectiles.get(id);
    if (!p) return;
    this.scene.remove(p.mesh); this.projectiles.delete(id);
    if (prevenir) this.reseau.envoyer({ t: 'proj-fin', id });
  }
  retirerDistant(id) {
    const p = this.distants.get(id);
    if (!p) return;
    this.scene.remove(p.mesh); this.distants.delete(id);
  }

  ajouterBanane(id, x, z, par) {
    if (this.bananes.has(id)) return;
    const mesh = new THREE.Group();                                     // peau + cœur de chair blanche (géométrie/matériau partagés)
    const peau = new THREE.Mesh(geoBanane(), matBanane); peau.castShadow = this.ombres; mesh.add(peau);
    const chair = new THREE.Mesh(geoChairBanane(), matChairBanane);
    chair.position.y = 0.03; mesh.add(chair);
    mesh.position.set(x, altitude(x, z) + 0.06, z);
    mesh.rotation.y = Math.random() * Math.PI * 2;
    this.scene.add(mesh);
    this.bananes.set(id, { x, z, par, pose: this.temps ?? 0, mesh });
  }
  retirerBanane(id) {
    const b = this.bananes.get(id);
    if (!b) return null;
    this.scene.remove(b.mesh); this.bananes.delete(id);
    return b;
  }

  // --- Messages du serveur ----------------------------------------------------------------------------
  recevoir(m) {
    if (m.t === 'banane') this.ajouterBanane(m.id, m.x, m.z, m.par);
    else if (m.t === 'banane-retiree') {
      const b = this.retirerBanane(m.id);
      if (m.explosion && b) this.eclat('noix', b.x, altitude(b.x, b.z) + 0.3, b.z);
      if (m.touche != null && m.touche !== this.moi()) { this.annonces.push(this.nomDe(m.touche) + ' glisse !'); this.sons.push('glisse'); }
    } else if (m.t === 'bananes') {
      for (const id of [...this.bananes.keys()]) this.retirerBanane(id);
      for (const b of m.liste || []) this.ajouterBanane(b.id, b.x, b.z, b.par);
    } else if (m.t === 'proj') {
      if (this.projectiles.has(m.id)) return;
      let p = this.distants.get(m.id);
      if (!p) {
        p = { k: m.k, par: m.par, mesh: dessinProjectile(m.k) };
        p.mesh.position.set(m.x, m.y, m.z); this.scene.add(p.mesh); this.distants.set(m.id, p);
      }
      Object.assign(p, { x: m.x, y: m.y, z: m.z, vu: this.temps ?? 0 });
    } else if (m.t === 'proj-fin') {
      const p = this.distants.get(m.id), k = p?.k || m.k;
      // Touché (ou châtaigne tombée) chez un autre : on voit l'explosion aussi, une seule fois par projectile
      if (k && m.touche !== this.moi() && (m.touche != null || k === 'chataigne') && !this.finsVues.has(m.id)) {
        this.finsVues.add(m.id);
        const v = m.touche != null ? this.reseau.autres.get(m.touche)?.obstacle : null;
        if (k === 'chataigne' && v) this.eclat('chataigne', v.x, v.y, v.z);
        else if (p) this.eclat(k, p.x, p.y, p.z);
      }
      this.retirerDistant(m.id);
      this.finProjectile(m.id, false);
      if (m.touche === this.moi()) {
        // Le lanceur nous a vus touchés (si on ne l'avait pas déjà vu nous-mêmes)
        const deja = this.dejaTouche ??= new Set();
        if (k && !deja.has(m.id)) {
          deja.add(m.id); this.finsVues.add(m.id);
          this.eclatSurNous(k); this.toucher(OBJETS[k].nom + ' de ' + this.nomDe(p?.par ?? m.par) + ' !', k);
        }
      } else if (m.touche != null) { this.annonces.push(this.nomDe(m.touche) + ' est touché !'); this.sons.push('glisse'); }
    }
  }
}

// --- Rebond d'un projectile (cercle de rayon r) sur les bâtiments, murs et troncs ---------------------
function rebondir(p, r) {
  const reflechir = (nx, nz, prof) => {
    p.x += nx * prof; p.z += nz * prof;
    const vn = p.vx * nx + p.vz * nz;
    if (vn < 0) { p.vx -= 2 * vn * nx; p.vz -= 2 * vn * nz; }
    return true;
  };
  const pointSegment = (ax, az, bx, bz) => {
    const dx = bx - ax, dz = bz - az, l2 = dx * dx + dz * dz;
    const t = l2 ? Math.max(0, Math.min(1, ((p.x - ax) * dx + (p.z - az) * dz) / l2)) : 0;
    return [ax + t * dx, az + t * dz];
  };
  const dans = b => p.x > b.o && p.x < b.e && p.z > b.n && p.z < b.s;
  for (const o of obstacles.polygones) {
    if (!dans(o.boite)) continue;
    const c = o.contour, dedans = dansPolygone(p.x, p.z, c);
    let q = null, dMin = Infinity;
    for (let i = 0; i < c.length; i++) {
      const [qx, qz] = pointSegment(c[i][0], c[i][1], c[(i + 1) % c.length][0], c[(i + 1) % c.length][1]);
      const d = Math.hypot(p.x - qx, p.z - qz);
      if (d < dMin) { dMin = d; q = [qx, qz]; }
    }
    if (!dedans && dMin >= r) continue;
    let nx = (p.x - q[0]) / (dMin || 1), nz = (p.z - q[1]) / (dMin || 1);
    return dedans ? reflechir(-nx, -nz, dMin + r) : reflechir(nx, nz, r - dMin);
  }
  for (const s of obstacles.segments) {
    if (!dans(s.boite)) continue;
    const [qx, qz] = pointSegment(s.a[0], s.a[1], s.b[0], s.b[1]), d = Math.hypot(p.x - qx, p.z - qz), lim = r + s.r;
    if (d < lim && d > 1e-6) return reflechir((p.x - qx) / d, (p.z - qz) / d, lim - d);
  }
  for (const c of obstacles.cercles) {
    const dx = p.x - c.x, dz = p.z - c.z, lim = r + c.r;
    if (Math.abs(dx) > lim || Math.abs(dz) > lim) continue;
    const d = Math.hypot(dx, dz);
    if (d < lim && d > 1e-6) return reflechir(dx / d, dz / d, lim - d);
  }
  return false;
}

// --- Dessins ------------------------------------------------------------------------------------------
const matBanane = new THREE.MeshStandardMaterial({ color: 0xf2d22e, roughness: 0.6 });
const matChairBanane = new THREE.MeshStandardMaterial({ color: 0xfff3c0, roughness: 0.7 });
let _geoBanane = null, _geoChairBanane = null;
// Une peau de banane ouverte en étoile : la queue au centre, 4 lambeaux de peau étalés autour (un peu bombés).
// Toute la peau est fusionnée en UNE géométrie (perf téléphone) ; le cœur de chair est partagé à part.
function geoBanane() {
  if (_geoBanane) return _geoBanane;
  const parts = [];
  for (let i = 0; i < 4; i++) {
    const g = new THREE.SphereGeometry(0.2, 8, 5, 0, Math.PI * 2, 0, Math.PI / 2).scale(0.5, 0.32, 1.3);
    g.translate(0, 0, 0.22); g.rotateY(i * Math.PI / 2 + Math.PI / 4); parts.push(g.toNonIndexed());
  }
  const q = new THREE.CylinderGeometry(0.05, 0.07, 0.16, 6); q.translate(0, 0.08, 0); parts.push(q.toNonIndexed());
  _geoBanane = fusion(parts).scale(1.4, 1.4, 1.4);   // un peu plus grande que nature, pour qu'on la voie arriver
  return _geoBanane;
}
function geoChairBanane() {
  if (!_geoChairBanane) _geoChairBanane = new THREE.SphereGeometry(0.09, 8, 5, 0, Math.PI * 2, 0, Math.PI / 2).scale(1.4, 0.5, 1.4);
  return _geoChairBanane;
}
function fusion(parts) {
  const total = parts.reduce((n, g) => n + g.attributes.position.count, 0);
  const pos = new Float32Array(total * 3), nor = new Float32Array(total * 3);
  let o = 0;
  for (const g of parts) { pos.set(g.attributes.position.array, o * 3); nor.set(g.attributes.normal.array, o * 3); o += g.attributes.position.count; }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  return geo;
}
// Noix (coque claire et sa couture), marron (brun-rouge brillant), châtaigne (dans sa bogue à piquants),
// chacun dans un halo de sa couleur pour qu'on le reconnaisse de loin
const HALO = { noix: 0x3ecf6a, marron: 0xe5383b, chataigne: 0x3a8bff };
function dessinProjectile(k) {
  const g = new THREE.Group();
  if (k === 'noix') {
    // Une vraie noix (Hugues : « elles ressemblent à des noisettes ») : coque beige bosselée et ridée, un peu
    // allongée avec une pointe, deux moitiés séparées par une arête saillante
    const coque = new THREE.IcosahedronGeometry(0.24, 4), p = coque.attributes.position, v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      const n = v.clone().normalize();
      // Sillons profonds et sinueux (creux en « valeur absolue » : arêtes vives entre les creux), plus de petites bosses
      const rides = -0.09 * Math.abs(Math.sin(n.x * 11 + n.z * 6 + Math.sin(n.y * 9) * 1.5) * Math.cos(n.y * 10 - n.z * 7))
        - 0.05 * Math.abs(Math.sin(n.z * 19 + n.y * 13)) + 0.02 * Math.sin(n.y * 37 + n.x * 29) + 0.06;
      const pointe = 1 + 0.18 * Math.max(0, n.z) ** 3;                  // le bout pointu
      const sillon = -0.03 * Math.exp(-(n.x * n.x) * 400);               // creux le long de l'arête
      v.copy(n).multiplyScalar(0.24 * (1 + rides + sillon)).multiply(new THREE.Vector3(1, 0.92, 1.12 * pointe));
      p.setXYZ(i, v.x, v.y, v.z);
    }
    coque.computeVertexNormals();
    g.add(new THREE.Mesh(coque, new THREE.MeshStandardMaterial({ color: 0xc8a06a, roughness: 0.95, flatShading: true })));
    // L'arête entre les deux moitiés, dans le sens de la longueur
    const arete = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.018, 5, 28).scale(1.12, 0.94, 1), new THREE.MeshStandardMaterial({ color: 0xa8804c, roughness: 0.9 }));
    arete.rotation.y = Math.PI / 2; g.add(arete);
    // Petite tache à la base (bout rond, opposé à la pointe)
    const base = new THREE.Mesh(new THREE.CircleGeometry(0.05, 8), new THREE.MeshStandardMaterial({ color: 0xa8804c, roughness: 0.9 }));
    base.position.y = -0.225; base.rotation.x = -Math.PI / 2; g.add(base);
  } else if (k === 'marron') {
    // Marron brillant brun-rouge, en forme de goutte (base aplatie, pointe en haut), tache claire à la base
    const corpsM = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 9).scale(1, 1.15, 1), new THREE.MeshStandardMaterial({ color: 0x7a2e12, roughness: 0.15, metalness: 0.15 }));
    g.add(corpsM);
    const pointe = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.12, 8), new THREE.MeshStandardMaterial({ color: 0x7a2e12, roughness: 0.2 }));
    pointe.position.y = 0.27; g.add(pointe);
    const pale = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 6).scale(1, 0.35, 1), new THREE.MeshStandardMaterial({ color: 0xd9b98a, roughness: 0.6 }));
    pale.position.y = -0.23; g.add(pale);                                  // tache claire de la base (visible de côté et dessous)
  } else {
    // Châtaigne BLEUE dans sa bogue verte à piquants, ouverte en haut : on voit la châtaigne dépasser.
    // Tous les piquants sont fusionnés en UNE géométrie (perf téléphone : 1 pièce au lieu de 60+).
    g.add(new THREE.Mesh(geoBogue(), new THREE.MeshStandardMaterial({ color: 0x4c9a2a, roughness: 0.9, flatShading: true, side: THREE.DoubleSide })));
    const fruit = new THREE.Mesh(new THREE.SphereGeometry(0.145, 10, 8), new THREE.MeshStandardMaterial({ color: 0x2a6adf, roughness: 0.35 }));
    fruit.position.y = 0.12; fruit.scale.set(1, 1.15, 1); g.add(fruit);    // la châtaigne bleue, bien visible
  }
  g.add(new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 9), new THREE.MeshBasicMaterial({ color: HALO[k], transparent: true, opacity: 0.3, depthWrite: false })));
  return g;
}
// Bogue de la châtaigne : coupe fermée en bas, ouverte en haut (phi de 1,05 à π) + piquants fusionnés
let _geoBogue = null;
function geoBogue() {
  if (_geoBogue) return _geoBogue;
  const parts = [];
  const coque = new THREE.SphereGeometry(0.24, 10, 7, 0, Math.PI * 2, 1.05, Math.PI - 1.05); // coupe basse fermée, ouverte en haut
  parts.push(coque.toNonIndexed());
  const pique = new THREE.ConeGeometry(0.028, 0.15, 4);
  const ico = new THREE.IcosahedronGeometry(0.24, 1).attributes.position, v = new THREE.Vector3(), haut = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i < ico.count; i += 2) {
    v.fromBufferAttribute(ico, i).normalize();
    if (v.y > 0.45) continue;                                              // dessus ouvert : pas de piquants
    const c = pique.clone();
    c.translate(0, 0.075, 0);
    c.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(haut, v));
    c.translate(v.x * 0.24, v.y * 0.24, v.z * 0.24);
    parts.push(c.toNonIndexed());
  }
  _geoBogue = fusion(parts);
  return _geoBogue;
}
// Champignon turbo : chapeau rouge à pois blancs sur un pied crème (affiché au-dessus du kart pendant le turbo)
function dessinChampignon() {
  const g = new THREE.Group();
  const pied = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.12, 0.22, 10), new THREE.MeshStandardMaterial({ color: 0xf5ead0, roughness: 0.8 }));
  pied.position.y = 0.11; g.add(pied);
  const chapeau = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xd42a1e, roughness: 0.4 }));
  chapeau.scale.set(1, 0.75, 1); chapeau.position.y = 0.2; g.add(chapeau);
  const pois = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5 });
  // Pois posés sur la surface du chapeau (centré en y = 0,2, demi-axes 0,22 × 0,165 × 0,22)
  for (const [x, y, z, r] of [[-0.13, 0.115, 0.06, 0.042], [0.13, 0.11, -0.07, 0.04], [0.04, 0.12, 0.13, 0.038], [-0.05, 0.12, -0.13, 0.036], [0, 0.155, 0, 0.042]]) {
    const p = new THREE.Mesh(new THREE.SphereGeometry(r, 6, 4), pois);
    p.position.set(x, 0.2 + y, z); g.add(p);
  }
  return g;
}
function textureBoite() {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  // Dégradé vertical vif, coins légèrement arrondis
  const f = g.createLinearGradient(0, 0, 0, 128);
  f.addColorStop(0, '#ffd21f'); f.addColorStop(0.35, '#ff9a1f'); f.addColorStop(0.7, '#ff5a5a'); f.addColorStop(1, '#e5383b');
  g.fillStyle = f;
  g.beginPath(); g.roundRect(2, 2, 124, 124, 14); g.fill();
  // Cadre blanc épais, coins renforcés (rivets lumineux)
  g.strokeStyle = '#ffffff'; g.lineWidth = 9; g.stroke();
  g.fillStyle = '#ffffff';
  for (const [x, y] of [[16, 16], [112, 16], [16, 112], [112, 112]]) { g.beginPath(); g.arc(x, y, 6, 0, Math.PI * 2); g.fill(); }
  // Point d'interrogation bien lisible, avec ombre portée
  g.fillStyle = '#fff'; g.font = 'bold 88px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.shadowColor = '#0009'; g.shadowBlur = 8; g.shadowOffsetY = 4; g.fillText('?', 64, 68);
  g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0;
  // Petites étincelles autour du « ? »
  g.fillStyle = '#fff8';
  for (const [x, y, r] of [[30, 34, 4], [100, 40, 3], [34, 98, 3], [98, 96, 4]]) { g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
