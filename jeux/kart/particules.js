// Effets visuels de conduite : poussière sur le gravier, touffes d'herbe, fumée de dérapage,
// flammes de turbo et gerbes d'eau (plouf).
// Un seul InstancedMesh pour toutes les particules (rapide sur téléphone, zéro allocation en jeu).
import * as THREE from 'three';
import { altitude, natureDuSol } from './monde.js';

const TACTILE = matchMedia('(pointer: coarse)').matches;
const MAX = TACTILE ? 90 : 220;
const ROUES = [[-0.36, -0.52], [0.36, -0.52]];

const COULEURS = {
  gravier: new THREE.Color(0xd8c8a8),
  herbe: new THREE.Color(0x6da844),
  herbeHaute: new THREE.Color(0x4f8432),
  asphalte: new THREE.Color(0xdcdcdc),
  turbo: new THREE.Color(0xff9e1b),
  eau: new THREE.Color(0xdcf4ff),
};

export class Particules {
  constructor(scene) {
    const geo = new THREE.IcosahedronGeometry(1, 0);
    const mat = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0, flatShading: true });
    this.mesh = new THREE.InstancedMesh(geo, mat, MAX);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    // Initialisation des couleurs d'instance (nécessaire avant la première mise à jour)
    const blanc = new THREE.Color(0xffffff);
    const vide = new THREE.Matrix4().makeScale(0, 0, 0);
    for (let i = 0; i < MAX; i++) {
      this.mesh.setColorAt(i, blanc);
      this.mesh.setMatrixAt(i, vide);
    }
    this.mesh.instanceColor.needsUpdate = true;
    this.mesh.instanceMatrix.needsUpdate = true;
    scene.add(this.mesh);

    this.x = new Float32Array(MAX); this.y = new Float32Array(MAX); this.z = new Float32Array(MAX);
    this.vx = new Float32Array(MAX); this.vy = new Float32Array(MAX); this.vz = new Float32Array(MAX);
    this.age = new Float32Array(MAX); this.vie = new Float32Array(MAX);
    this.taille = new Float32Array(MAX); this.gravite = new Float32Array(MAX);
    this.suivant = 0;
    this.accum = 0;
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion();
    this.p = new THREE.Vector3(); this.s = new THREE.Vector3();
  }

  emettre(x, y, z, vx, vy, vz, taille, vie, gravite, couleur) {
    const i = this.suivant;
    this.suivant = (this.suivant + 1) % MAX;
    this.x[i] = x; this.y[i] = y; this.z[i] = z;
    this.vx[i] = vx; this.vy[i] = vy; this.vz[i] = vz;
    this.age[i] = 0; this.vie[i] = vie;
    this.taille[i] = taille; this.gravite[i] = gravite;
    this.mesh.setColorAt(i, couleur);
    this.mesh.instanceColor.needsUpdate = true;
  }

  // Gerbe d'eau (plouf dans un étang)
  eclabousser(x, y, z) {
    const n = TACTILE ? 14 : 26;
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, v = 1.5 + Math.random() * 3.5;
      this.emettre(x, y + 0.15, z, Math.cos(a) * v, 3.2 + Math.random() * 3.2, Math.sin(a) * v,
        0.10 + Math.random() * 0.10, 0.55 + Math.random() * 0.35, 9.5, COULEURS.eau);
    }
  }

  // karts : [{ x, z, cap, vx, vz, auSol, sol, turbo, plouf, atterrissage }]
  maj(dt, karts) {
    this.accum += dt;
    const pas = TACTILE ? 0.06 : 0.032;
    const peutEmettre = this.accum >= pas;
    if (peutEmettre) this.accum = 0;

    for (const k of karts) {
      if (k.plouf) this.eclabousser(k.x, altitude(k.x, k.z), k.z);
      if (k.atterrissage > 2.2) {
        const col = COULEURS[k.sol || natureDuSol(k.x, k.z)] || COULEURS.gravier;
        for (let i = 0; i < 8; i++) {
          const a = i * (Math.PI / 4) + Math.random() * 0.4, v = 1.2 + Math.random() * 1.6;
          this.emettre(k.x, altitude(k.x, k.z) + 0.12, k.z, Math.cos(a) * v, 1.1 + Math.random(), Math.sin(a) * v,
            0.14, 0.45, 3.5, col);
        }
      }
      if (!peutEmettre || k.auSol === false) continue;
      const fx = Math.sin(k.cap), fz = Math.cos(k.cap), lx = fz, lz = -fx;
      const vit = Math.hypot(k.vx, k.vz);
      const lat = Math.abs(k.vx * lx + k.vz * lz);
      const derape = lat > 1.5;
      const sol = k.sol || natureDuSol(k.x, k.z);

      // Flammes / étincelles de turbo
      if (k.turbo) {
        const bx = k.x - fx * 0.72, bz = k.z - fz * 0.72, by = altitude(bx, bz) + 0.28;
        this.emettre(bx + (Math.random() - 0.5) * 0.22, by, bz + (Math.random() - 0.5) * 0.22,
          -fx * 2.5 + (Math.random() - 0.5), 0.7 + Math.random() * 0.6, -fz * 2.5 + (Math.random() - 0.5),
          0.14 + Math.random() * 0.06, 0.28, -0.8, COULEURS.turbo);
      }

      // Poussière / herbe / fumée derrière les roues arrière
      if (!derape && !(sol === 'gravier' && vit > 4.2) && !(sol === 'herbeHaute' && vit > 3.5)) continue;
      const col = COULEURS[sol] || COULEURS.gravier;
      const grav = sol === 'herbe' || sol === 'herbeHaute' ? 5.5 : -0.6;   // poussière monte, herbe retombe
      for (const [rx, rz] of ROUES) {
        if (!derape && Math.random() > 0.55) continue;
        const wx = k.x + lx * rx + fx * rz, wz = k.z + lz * rx + fz * rz;
        const wy = altitude(wx, wz) + 0.14;
        const t = derape ? 0.14 + Math.random() * 0.08 : 0.09 + Math.random() * 0.05;
        this.emettre(
          wx + (Math.random() - 0.5) * 0.12, wy, wz + (Math.random() - 0.5) * 0.12,
          -fx * (0.8 + vit * 0.08) + (Math.random() - 0.5) * 1.1,
          (derape ? 1.3 : 0.75) + Math.random() * 0.7,
          -fz * (0.8 + vit * 0.08) + (Math.random() - 0.5) * 1.1,
          t, derape ? 0.55 : 0.42, grav, col
        );
      }
    }

    // Intégration des particules vivantes
    let actif = false;
    for (let i = 0; i < MAX; i++) {
      if (this.vie[i] <= 0) continue;
      this.age[i] += dt;
      if (this.age[i] >= this.vie[i]) {
        this.vie[i] = 0;
        this.s.set(0, 0, 0); this.p.set(0, -999, 0);
        this.m.compose(this.p, this.q, this.s);
        this.mesh.setMatrixAt(i, this.m);
        actif = true;
        continue;
      }
      const f = this.age[i] / this.vie[i];
      this.vy[i] -= this.gravite[i] * dt;
      this.x[i] += this.vx[i] * dt; this.y[i] += this.vy[i] * dt; this.z[i] += this.vz[i] * dt;
      this.vx[i] *= 0.96; this.vz[i] *= 0.96;
      // Gonfle légèrement au début puis rétrécit jusqu'à 0
      const sc = this.taille[i] * (f < 0.25 ? 0.6 + f * 1.6 : Math.max(0, 1 - (f - 0.25) / 0.75));
      this.p.set(this.x[i], this.y[i], this.z[i]);
      this.s.setScalar(sc);
      this.m.compose(this.p, this.q, this.s);
      this.mesh.setMatrixAt(i, this.m);
      actif = true;
    }
    if (actif) this.mesh.instanceMatrix.needsUpdate = true;
  }
}
