// Traces de dérapage au sol, qui restent 5 minutes (Hugues, 19 nov. 2026).
// Un kart dérape quand il glisse de côté (vitesse latérale) : chaque roue arrière laisse alors une bande sombre.
// Les traces des autres karts sont calculées ici à partir de leur position, cap et vitesse reçus par le réseau :
// rien de plus n'est échangé, et chacun voit les traces de tout le monde.
// Toutes les marques sont les instances d'un seul maillage (rapide) ; au-delà de MAX, les plus anciennes partent.
import * as THREE from 'three';
import { altitude } from './monde.js';

const DUREE = 300;        // s : 5 minutes
const MAX = 12000;        // marques au plus
const GLISSE = 1.6;       // m/s de vitesse latérale à partir de laquelle on marque le sol
const PAS = 0.35;         // m entre deux marques
const LARGEUR = 0.17;     // m : largeur d'une trace de pneu
const ROUES = [[-0.36, -0.5], [0.36, -0.5]];   // roues arrière (x latéral, z vers l'avant), en m

export class Traces {
  constructor(scene) {
    const geo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);   // à plat, 1 × 1 : étiré à chaque marque
    const mat = new THREE.MeshBasicMaterial({ color: 0x1b1712, transparent: true, opacity: 0.55, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
    this.maillage = new THREE.InstancedMesh(geo, mat, MAX);
    this.maillage.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.maillage.frustumCulled = false; this.maillage.count = 0;
    this.naissance = new Float64Array(MAX);
    this.suivant = 0;
    this.dernier = new Map();   // clé kart -> dernières positions des roues [[x, z], [x, z]] ou null
    this.prochainMenage = 0;
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.axeY = new THREE.Vector3(0, 1, 0);
    this.p = new THREE.Vector3(); this.s = new THREE.Vector3();
    scene.add(this.maillage);
  }

  // karts : [{ cle, x, z, cap, vx, vz, auSol }] ; temps en s
  maj(karts, temps) {
    for (const k of karts) {
      const fx = Math.sin(k.cap), fz = Math.cos(k.cap), lx = fz, lz = -fx;
      const lat = Math.abs(k.vx * lx + k.vz * lz);
      const roues = ROUES.map(([a, b]) => [k.x + lx * a + fx * b, k.z + lz * a + fz * b]);
      const avant = this.dernier.get(k.cle);
      if (!(k.auSol !== false && lat > GLISSE)) { this.dernier.set(k.cle, null); continue; }
      if (!avant) { this.dernier.set(k.cle, roues); continue; }
      const d = Math.hypot(roues[0][0] - avant[0][0], roues[0][1] - avant[0][1]);
      if (d < PAS) continue;
      if (d > 4) { this.dernier.set(k.cle, roues); continue; }   // téléporté : pas de trait à travers la carte
      roues.forEach((r, i) => this.marque(avant[i], r, temps));
      this.dernier.set(k.cle, roues);
    }
    if (temps > this.prochainMenage) { this.prochainMenage = temps + 1; this.menage(temps); }
  }

  marque([ax, az], [bx, bz], temps) {
    const x = (ax + bx) / 2, z = (az + bz) / 2, l = Math.hypot(bx - ax, bz - az);
    this.q.setFromAxisAngle(this.axeY, Math.atan2(bx - ax, bz - az));
    // Au-dessus du gravier et de l'asphalte, posés 5 cm au-dessus du terrain (monde.js) : à 4 cm, les traces
    // passaient dessous et ne se voyaient que sur l'herbe, pas devant le château (Hugues, 20 nov.)
    this.p.set(x, altitude(x, z) + 0.1, z); this.s.set(LARGEUR, 1, l + 0.02);
    this.m.compose(this.p, this.q, this.s);
    const i = this.suivant;
    this.maillage.setMatrixAt(i, this.m); this.naissance[i] = temps;
    this.suivant = (i + 1) % MAX;
    this.maillage.count = Math.max(this.maillage.count, i + 1);
    this.maillage.instanceMatrix.needsUpdate = true;
  }

  // Les marques de plus de 5 minutes disparaissent (réduites à rien)
  menage(temps) {
    const vide = new THREE.Matrix4().makeScale(0, 0, 0);
    let change = false;
    for (let i = 0; i < this.maillage.count; i++) {
      if (this.naissance[i] && temps - this.naissance[i] > DUREE) { this.maillage.setMatrixAt(i, vide); this.naissance[i] = 0; change = true; }
    }
    if (change) this.maillage.instanceMatrix.needsUpdate = true;
  }
}
