// Mode « tondeuse » (idée de Hugues, 20 nov. 2026), comme l'abeille : bouton « Tondeuse » ou touche J
// (d'abord caché derrière 3 coups de klaxon, puis un vrai bouton, Hugues, 20 nov.).
// On roule avec une tondeuse, vue plus haute et plongeante, et l'herbe devient plus claire là où on passe.
// Les bandes tondues sont les instances d'un seul maillage (comme traces.js). L'herbe repousse : chaque bande
// reste bien claire 4 minutes puis s'efface doucement, et a disparu au bout de 5 minutes (Hugues, 20 nov.).
// Au-delà de MAX, les plus anciennes partent. Visible seulement chez soi.
import * as THREE from 'three';
import { altitude } from './monde.js';

const MAX = 20000;        // bandes au plus
const PAS = 0.3;          // m entre deux bandes
const LARGEUR = 1.05;     // m : largeur de coupe du plateau
const RECUL = -0.2;       // m : le plateau est sous le milieu de la tondeuse, un peu en arrière
const REPOUSSE = 240;     // s : l'herbe commence à repousser au bout de 4 minutes…
const DUREE = 300;        // s : …et a tout à fait repoussé au bout de 5 minutes

export class Tonte {
  constructor(scene) {
    const geo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);   // à plat, 1 × 1 : étiré à chaque bande
    // Herbe coupée : un voile vert clair posé sur le gazon. Deux passages qui se chevauchent sont encore
    // un peu plus clairs, comme une vraie double tonte.
    const mat = new THREE.MeshStandardMaterial({ color: 0xa8dc5c, roughness: 1, transparent: true, opacity: 0.3,
      depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
    // Repousse : chaque bande connaît son heure de tonte (attribut aNaissance) ; le shader la rend plus
    // transparente avec l'âge, sans rien recalculer image par image côté JavaScript.
    this.uTemps = { value: 0 };
    mat.onBeforeCompile = sh => {
      sh.uniforms.uTemps = this.uTemps;
      sh.vertexShader = 'attribute float aNaissance;\nuniform float uTemps;\nvarying float vAge;\n' +
        sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vAge = uTemps - aNaissance;');
      sh.fragmentShader = 'varying float vAge;\n' + sh.fragmentShader.replace('#include <color_fragment>',
        `#include <color_fragment>\n  diffuseColor.a *= 1.0 - smoothstep(${REPOUSSE.toFixed(1)}, ${DUREE.toFixed(1)}, vAge);`);
    };
    this.naissance = new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1);
    this.naissance.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute('aNaissance', this.naissance);
    this.maillage = new THREE.InstancedMesh(geo, mat, MAX);
    this.maillage.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.maillage.frustumCulled = false; this.maillage.count = 0;
    this.maillage.renderOrder = -1;   // sous les traces de dérapage
    this.suivant = 0;
    this.actif = false;
    this.dernier = null;               // dernière position du plateau [x, z], ou null
    this.t0 = null;                    // origine des temps (garde des nombres petits pour le shader)
    this.prochainMenage = 0;
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.axeY = new THREE.Vector3(0, 1, 0);
    this.p = new THREE.Vector3(); this.s = new THREE.Vector3();
    scene.add(this.maillage);
  }

  entrer() { this.actif = true; this.dernier = null; }
  sortir() { this.actif = false; this.dernier = null; }

  // Appelé à chaque image avec notre kart et le temps (s) ; l'herbe repousse même hors du mode tondeuse
  maj(k, temps) {
    this.t0 ??= temps;
    const t = temps - this.t0;
    this.uTemps.value = t;
    if (t > this.prochainMenage) { this.prochainMenage = t + 2; this.menage(t); }
    if (!this.actif) return;
    const fx = Math.sin(k.cap), fz = Math.cos(k.cap);
    const x = k.x + fx * RECUL, z = k.z + fz * RECUL;
    // On ne coupe que le gazon (pas l'herbe haute des bois, ni le gravier), roues au sol
    if (!k.auSol || k.sol !== 'herbe') { this.dernier = null; return; }
    if (!this.dernier) { this.dernier = [x, z]; return; }
    const [ax, az] = this.dernier, d = Math.hypot(x - ax, z - az);
    if (d < PAS) return;
    if (d > 4) { this.dernier = [x, z]; return; }   // téléporté : pas de bande à travers la carte
    this.bande(ax, az, x, z, t);
    this.dernier = [x, z];
  }

  bande(ax, az, bx, bz, t) {
    const x = (ax + bx) / 2, z = (az + bz) / 2, l = Math.hypot(bx - ax, bz - az);
    this.q.setFromAxisAngle(this.axeY, Math.atan2(bx - ax, bz - az));
    this.p.set(x, altitude(x, z) + 0.08, z); this.s.set(LARGEUR, 1, l);
    this.m.compose(this.p, this.q, this.s);
    const i = this.suivant;
    this.maillage.setMatrixAt(i, this.m);
    this.naissance.setX(i, t); this.naissance.needsUpdate = true;
    this.suivant = (i + 1) % MAX;
    this.maillage.count = Math.max(this.maillage.count, i + 1);
    this.maillage.instanceMatrix.needsUpdate = true;
  }

  // Les bandes tout à fait repoussées sont réduites à rien (elles ne coûtent plus rien à dessiner)
  menage(t) {
    const vide = new THREE.Matrix4().makeScale(0, 0, 0), a = this.naissance.array;
    let change = false;
    for (let i = 0; i < this.maillage.count; i++) {
      if (a[i] >= 0 && t - a[i] > DUREE) { this.maillage.setMatrixAt(i, vide); a[i] = -1e9; change = true; }
    }
    if (change) this.maillage.instanceMatrix.needsUpdate = true;
  }
}
