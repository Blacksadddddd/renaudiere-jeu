// Le circuit : un tour du parc par les allées en gravier, avec portes de passage, tours et chrono.
// Deux façons de jouer :
//  - contre la montre (seul, à tout moment) : franchir la ligne lance le chrono du tour ;
//  - course en direct : un joueur la lance, tout le monde se retrouve sur la grille, 3, 2, 1, partez.
// Les meilleurs tours sont gardés par le serveur (classement des temps).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { altitude } from './monde.js';

const ZERO = new THREE.Matrix4().makeScale(0, 0, 0);   // copie cachée d'un objet instancié

// Tracé (x, z en mètres, le nord vers −z). Départ dans la cour, côté est, vers le nord ; le
// rond-point (passage étroit entre les murets), la grande allée vers le nord, le virage du haut,
// l'allée ouest, la bretelle sud-ouest, l'épingle sur l'allée est-ouest, puis le tour du château par
// derrière : l'allée qui descend à l'ouest, le chemin entre les deux rangées d'ifs au sud, l'épingle
// au pied du jardin, la remontée à l'est du château, puis l'entrée dans la cour entre les petits ifs et le
// massif rond, qu'on contourne par la gauche (ouest) avant de repartir vers la ligne (Hugues, 19 nov.).
// Les portes doivent être passées dans l'ordre.
export const CIRCUIT = {
  nom: 'Grand tour du parc',
  tours: 3,
  ligne: { x: 22, z: -42, demiLargeur: 4, cap: Math.PI }, // ligne d'arrivée, franchie vers le nord
  portes: [
    [21, -50], [17, -56.5], [8, -57.5], [-6, -57.5],
    [-13, -59], [-16, -62.5], [-17, -66], [-20, -75], [-28, -105], [-35, -130], [-40, -146.5],
    [-44.5, -153.5], [-50.5, -158.5], [-58, -162], [-67, -164.5], [-72.5, -162], [-68.6, -143],
    [-68, -125], [-65.5, -106], [-62, -82], [-63.4, -65], [-62.5, -56], [-59, -46], [-64, -36.5],
    [-69, -30.5], [-77, -22.5], [-80, -18], [-72, -15.8], [-60, -15.2],
    [-48, -13], [-38, -10], [-31, -6.5], [-26.5, -1.5], [-22.5, 6], [-21, 12], [-17, 17.5],
    [-5, 17], [8, 16], [20, 15], [29, 14.5], [29.5, 9.5], [25.5, 4], [23.5, -3],
    [24, -11], [19, -16.3], [12, -16.5], [9.5, -21.5], [11.5, -27], [17.5, -29], [21, -34],
  ],
  rayonPorte: 8,     // m : passer à moins de cette distance du centre d'une porte la valide
  tempsMin: 15,      // s : un tour plus court est impossible (sécurité du classement)
  pauseRetour: 0.5,  // s : arrêt après un retour à la dernière porte (touche R) avant de repartir (Hugues, 19 nov.)
  sansPorte: 60,     // s : sans passer de porte pendant ce temps, on sort de la course ou du chrono (Hugues, 19 nov.)
};
const N = CIRCUIT.portes.length;

// Places sur la grille, derrière la ligne (rangées de 2, en quinconce)
export function placeGrille(rang) {
  const L = CIRCUIT.ligne;
  const fx = Math.sin(L.cap), fz = Math.cos(L.cap), lx = fz, lz = -fx;
  const recul = 4 + Math.floor(rang / 2) * 2.4, cote = (rang % 2 ? -1 : 1) * 0.9;
  return { x: L.x - fx * recul + lx * cote, z: L.z - fz * recul + lz * cote, cap: L.cap };
}

export const formatTemps = s => {
  if (s == null || !isFinite(s)) return '–';
  const m = Math.floor(s / 60), r = s - m * 60;
  return (m ? m + ':' + (r < 10 ? '0' : '') : '') + r.toFixed(2).replace('.', ',');
};

export class Circuit {
  constructor(scene, kart) {
    this.kart = kart;
    this.scene = scene;
    // État du joueur
    this.enTour = false;        // chrono lancé (contre la montre ou course)
    this.porte = 0;             // prochaine porte à passer
    this.tempsTour = 0;         // s depuis le début du tour
    this.meilleurTour = null;   // meilleur tour de la session
    this.dernierTour = null;
    // Course en direct
    this.course = null;         // { tours, depart (performance.now), participants, tour, temps, fini }
    this.surTour = null;        // rappel : un tour complet (temps) → envoyé au serveur
    this.surAvance = null;      // rappel : porte passée en course (tour, porte, temps)
    this.surArrivee = null;     // rappel : course finie (temps total)
    this.surAbandon = null;     // rappel : sorti de la course (1 minute sans porte)
    this.depuisPorte = 0;       // s depuis la dernière porte (ou la ligne)
    this.message = null;        // message ponctuel pour l'interface
    this.dernierePorte = { x: CIRCUIT.ligne.x, z: CIRCUIT.ligne.z, cap: CIRCUIT.ligne.cap };
    this.construire();
  }

  // --- Décor : arche de départ en damier, portes à piquets et banderole, flèche de guidage ----
  construire() {
    const g = this.groupe = new THREE.Group();
    const matPiquet = new THREE.MeshStandardMaterial({ color: 0xf4f4f4, roughness: 0.6 });
    this.matPorte = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6, transparent: true, opacity: 0.35 });
    this.matSuivante = new THREE.MeshStandardMaterial({ color: 0xffd21f, emissive: 0xffb000, emissiveIntensity: 0.6, roughness: 0.5 });
    const piquet = new THREE.CylinderGeometry(0.06, 0.06, 1.8, 6);
    const banderole = new THREE.BoxGeometry(1, 0.35, 0.04);
    const fanionGeo = new THREE.SphereGeometry(0.12, 6, 5);
    // Fanions (boules au sommet des piquets) : géométrie et matériau partagés, passés en jaune avec la banderole
    this.matFanion = new THREE.MeshStandardMaterial({ color: 0xfff6e0, roughness: 0.6 });
    // Performance (v2.15.0) : 50 portes × 5 pièces = 250 objets à dessiner un par un. Les piquets sont fusionnés en
    // un seul objet ; banderoles et fanions sont « instanciés » (une seule commande pour toutes les copies). La
    // porte suivante, en jaune, est dessinée à part : on cache sa copie blanche (échelle nulle) tant qu'elle est jaune.
    const piquets = [];
    this.portes = CIRCUIT.portes.map(([x, z], i) => {
      // La porte est perpendiculaire au tracé (direction moyenne avant / après)
      const [ax, az] = CIRCUIT.portes[(i - 1 + N) % N], [bx, bz] = CIRCUIT.portes[(i + 1) % N];
      const cap = Math.atan2(bx - ax, bz - az), lx = Math.cos(cap), lz = -Math.sin(cap), d = 2.6;
      const porte = new THREE.Group();
      const ban = new THREE.Mesh(banderole, this.matSuivante);
      const ya = altitude(x + lx * d, z + lz * d), yb = altitude(x - lx * d, z - lz * d);
      porte.fanions = [];
      for (const [s, y] of [[1, ya], [-1, yb]]) {
        piquets.push(piquet.clone().translate(x + lx * d * s, y + 0.9, z + lz * d * s));
        const f = new THREE.Mesh(fanionGeo, this.matSuivante);
        f.position.set(x + lx * d * s, y + 1.86, z + lz * d * s); porte.add(f); porte.fanions.push(f);
      }
      ban.position.set(x, Math.max(ya, yb) + 1.6, z); ban.scale.x = d * 2; ban.rotation.y = cap;
      porte.add(ban); porte.banderole = ban;
      porte.visible = false;   // seulement la porte suivante (en jaune)
      porte.updateMatrixWorld(true);
      g.add(porte);
      return porte;
    });
    g.add(new THREE.Mesh(mergeGeometries(piquets), matPiquet));
    piquets.forEach(p => p.dispose());
    this.banderoles = new THREE.InstancedMesh(banderole, this.matPorte, N);
    this.fanions = new THREE.InstancedMesh(fanionGeo, this.matFanion, N * 2);
    this.portes.forEach((p, i) => {
      this.banderoles.setMatrixAt(i, p.banderole.matrixWorld);
      p.fanions.forEach((f, k) => this.fanions.setMatrixAt(i * 2 + k, f.matrixWorld));
    });
    for (const im of [this.banderoles, this.fanions]) { im.computeBoundingSphere(); g.add(im); }
    this.cachee = -1;   // porte dont la copie blanche est cachée (elle est en jaune)
    // Arche de départ : deux poteaux et une banderole à damier
    const L = CIRCUIT.ligne, lx = Math.cos(L.cap), lz = -Math.sin(L.cap), d = L.demiLargeur;
    const damier = document.createElement('canvas'); damier.width = 256; damier.height = 32;
    const c = damier.getContext('2d');
    for (let i = 0; i < 16; i++) for (let j = 0; j < 2; j++) { c.fillStyle = (i + j) % 2 ? '#111' : '#fff'; c.fillRect(i * 16, j * 16, 16, 16); }
    const tex = new THREE.CanvasTexture(damier); tex.colorSpace = THREE.SRGBColorSpace;
    const ya = altitude(L.x + lx * d, L.z + lz * d), yb = altitude(L.x - lx * d, L.z - lz * d);
    const matPoteau = new THREE.MeshStandardMaterial({ color: 0xc8202a, roughness: 0.5 });
    const matOr = new THREE.MeshStandardMaterial({ color: 0xffd21f, roughness: 0.3, metalness: 0.4 });
    for (const [s, y] of [[1, ya], [-1, yb]]) {
      const p = new THREE.Mesh(new THREE.BoxGeometry(0.2, 2.4, 0.2), matPoteau);
      p.position.set(L.x + lx * d * s, y + 1.2, L.z + lz * d * s); p.castShadow = true; g.add(p);
      // Boule dorée au sommet du poteau
      const boule = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), matOr);
      boule.position.set(L.x + lx * d * s, y + 2.55, L.z + lz * d * s); boule.castShadow = true; g.add(boule);
    }
    const arche = new THREE.Mesh(new THREE.BoxGeometry(d * 2 + 0.2, 0.45, 0.08), new THREE.MeshStandardMaterial({ map: tex }));
    arche.position.set(L.x, Math.max(ya, yb) + 2.2, L.z); arche.rotation.y = L.cap; arche.castShadow = true; g.add(arche);
    // Ligne au sol, en damier
    const sol = new THREE.Mesh(new THREE.PlaneGeometry(d * 2, 0.8), new THREE.MeshBasicMaterial({ map: tex, polygonOffset: true, polygonOffsetFactor: -4 }));
    sol.rotation.x = -Math.PI / 2; sol.rotation.z = L.cap;
    sol.position.set(L.x, altitude(L.x, L.z) + 0.08, L.z); g.add(sol);
    this.scene.add(g);

    // Flèche au-dessus du kart vers la prochaine porte
    const fl = this.fleche = new THREE.Group();
    const matFl = new THREE.MeshStandardMaterial({ color: 0xffd21f, emissive: 0xffa000, emissiveIntensity: 0.5 });
    matFl.side = THREE.DoubleSide; matFl.transparent = true; matFl.opacity = 0.85;
    // Flèche en relief (extrudée), légèrement relevée pour qu'on la voie bien depuis la caméra de poursuite
    const forme = new THREE.Shape([[0, 0.3], [0.24, 0.02], [0.1, 0.02], [0.1, -0.22], [-0.1, -0.22], [-0.1, 0.02], [-0.24, 0.02]].map(([a, b]) => new THREE.Vector2(a, b)));
    const geo = new THREE.ExtrudeGeometry(forme, { depth: 0.06, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 1 });
    geo.rotateX(Math.PI / 2);
    const plate = new THREE.Mesh(geo, matFl); plate.rotation.x = -0.45;
    fl.add(plate); fl.visible = false;
    this.scene.add(fl);
    this.majPortes();
  }

  majPortes() {
    const jaune = this.enTour && this.porte < N ? this.porte : -1;
    if (jaune === this.cachee) return;
    const montrer = (i, oui) => {
      if (i < 0) return;
      const p = this.portes[i];
      p.visible = !oui;
      this.banderoles.setMatrixAt(i, oui ? p.banderole.matrixWorld : ZERO);
      p.fanions.forEach((f, k) => this.fanions.setMatrixAt(i * 2 + k, oui ? f.matrixWorld : ZERO));
    };
    montrer(this.cachee, true); montrer(jaune, false);
    this.cachee = jaune;
    this.banderoles.instanceMatrix.needsUpdate = this.fanions.instanceMatrix.needsUpdate = true;
  }

  // --- Course en direct ----------------------------------------------------------------------
  // depart : instant (performance.now) du « Partez ! » ; rang : place sur la grille
  preparerCourse(depart, rang, participants, tours = CIRCUIT.tours) {
    const p = placeGrille(rang);
    this.kart.reinitialiser(p.x, p.z, p.cap); this.kart.gel = 0;
    this.kart.dernierSur = { ...p };
    this.course = { depart, tours, participants, tour: 1, temps: 0, fini: null, lance: false, decompte: null, chargeDepart: 0, vertJusqua: 0 };
    this.enTour = false; this.porte = 0;
    this.dernierePorte = { ...p };
    this.majPortes();
  }
  abandonnerCourse() { this.course = null; this.enTour = false; this.majPortes(); }
  // En course, les commandes sont bloquées pendant le décompte
  bloque(maintenant) { return !!this.course && !this.course.lance && maintenant < this.course.depart + 50; }

  // Retour en piste (touche R) : à la dernière porte passée, face à la suivante, arrêté une demi-seconde
  // (le chrono continue de tourner pendant l'arrêt)
  revenirEnPiste() {
    const d = this.dernierePorte;
    this.kart.revenir(d.x, d.z, d.cap, CIRCUIT.pauseRetour);
  }

  // Appelé à chaque pas de physique, avec la position d'avant ce pas
  pas(dt, px, pz, maintenant, gazDepart = false) {
    const k = this.kart, C = this.course;
    if (C && !C.lance) {
      // Décompte : 3, 2, 1, partez !
      const resteMs = C.depart - maintenant;
      const reste = Math.ceil(resteMs / 1000);
      if (reste !== C.decompte && reste > 0 && reste <= 3) { C.decompte = reste; this.message = String(reste); }
      // Départ turbo (façon Mario Kart, sans malus) : accélérer pendant les bips charge le boost
      if (resteMs <= 3000 && gazDepart) C.chargeDepart = Math.min(1, C.chargeDepart + dt / 1.8);
      if (maintenant >= C.depart) {
        C.lance = true; C.vertJusqua = maintenant + 1500;
        this.enTour = true; this.tempsTour = 0; this.depuisPorte = 0;
        if (C.chargeDepart > 0.15) {
          const f = 0.5 + 0.5 * C.chargeDepart;
          k.turbo(0.95 * f, 4.8 * f);
          this.message = 'Partez ! 🔥 Départ turbo !';
        } else {
          this.message = 'Partez !';
        }
        this.majPortes();
      }
      return;
    }
    if (C && !C.fini) C.temps += dt;
    if (this.enTour) {
      this.tempsTour += dt;
      // Une minute sans passer de porte : on sort de la course, ou le chrono s'arrête
      if ((this.depuisPorte += dt) > CIRCUIT.sansPorte) {
        this.depuisPorte = 0; this.enTour = false; this.porte = 0; this.majPortes();
        if (C && !C.fini) { this.message = 'Hors course : 1 minute sans porte'; this.surAbandon?.(); }
        else this.message = 'Chrono arrêté : 1 minute sans porte';
        return;
      }
    }

    // Porte suivante
    if (this.enTour && this.porte < N) {
      const [x, z] = CIRCUIT.portes[this.porte];
      if (Math.hypot(k.x - x, k.z - z) < CIRCUIT.rayonPorte) {
        const [nx, nz] = CIRCUIT.portes[(this.porte + 1) % N];
        this.dernierePorte = { x, z, cap: Math.atan2(nx - x, nz - z) };
        this.porte++; this.depuisPorte = 0;
        if (C && !C.fini) this.surAvance?.(C.tour, this.porte, C.temps);
        this.majPortes();
      }
    }

    // Ligne d'arrivée franchie (vers l'avant) ?
    const L = CIRCUIT.ligne;
    const fx = Math.sin(L.cap), fz = Math.cos(L.cap);
    const avant = (px - L.x) * fx + (pz - L.z) * fz, apres = (k.x - L.x) * fx + (k.z - L.z) * fz;
    const lat = Math.abs((k.x - L.x) * fz - (k.z - L.z) * fx);
    if (!(avant < 0 && apres >= 0 && lat < L.demiLargeur + 1)) return;

    if (this.enTour && this.porte >= N) {
      // Tour complet
      const t = this.tempsTour;
      this.dernierTour = t;
      const record = this.meilleurTour == null || t < this.meilleurTour;
      if (record) this.meilleurTour = t;
      if (t >= CIRCUIT.tempsMin) this.surTour?.(t);
      this.dernierePorte = { x: L.x, z: L.z, cap: L.cap };
      if (C && !C.fini) {
        if (C.tour >= C.tours) {
          C.fini = C.temps;
          this.message = 'Arrivée ! ' + formatTemps(C.temps);
          this.surArrivee?.(C.temps);
          this.enTour = false; this.porte = 0; this.majPortes();
          return;
        }
        C.tour++;
        this.message = C.tour === C.tours ? 'Dernier tour !' : `Tour ${C.tour}`;
        this.surAvance?.(C.tour, 0, C.temps);
      } else {
        this.message = (record ? 'Record ! ' : 'Tour : ') + formatTemps(t);
      }
    } else if (!C) {
      // Contre la montre : la ligne (re)lance le chrono
      if (!this.enTour) this.message = 'Chrono lancé !';
      this.dernierePorte = { x: L.x, z: L.z, cap: L.cap };
    } else return;
    this.enTour = !C || !C.fini;
    this.porte = 0; this.tempsTour = 0; this.depuisPorte = 0;
    this.majPortes();
  }

  // À chaque image : la flèche de guidage
  majVisuel(temps) {
    const k = this.kart, fl = this.fleche;
    fl.visible = true;
    const L = CIRCUIT.ligne, fx = Math.sin(L.cap), fz = Math.cos(L.cap);
    let x, z;
    if (this.enTour || this.course) [x, z] = this.porte < N ? CIRCUIT.portes[this.porte] : [L.x, L.z];
    else {
      // Hors chrono : on guide vers l'arche, en passant par l'arrière pour la franchir dans le bon sens
      const derriere = (k.x - L.x) * fx + (k.z - L.z) * fz < -1;
      [x, z] = derriere ? [L.x + fx * 3, L.z + fz * 3] : [L.x - fx * 8, L.z - fz * 8];
    }
    // Au-dessus de la tête du pilote, selon la hauteur du véhicule choisi (k.hauteur, mesurée dans jeu.js) :
    // à 0,95 m fixe, elle rentrait dans la tête des pilotes redessinés (Hugues, 20 nov.)
    fl.position.set(k.x, k.y + (k.hauteur ?? 0.6) + 0.35 + Math.sin(temps * 4) * 0.04, k.z);
    fl.rotation.y = Math.atan2(x - k.x, z - k.z);
  }
}
