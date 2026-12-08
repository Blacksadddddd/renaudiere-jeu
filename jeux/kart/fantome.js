// Fantôme du record (Hugues, 20 nov. 2026) : en contre-la-montre, un kart transparent rejoue le meilleur tour
// du classement, pour courir contre lui. Chaque tour est enregistré (20 points par seconde) ; s'il bat le
// fantôme, il est envoyé au serveur, qui le garde (prive/kart-fantome.json) et le transmet à tout le monde.
import * as THREE from 'three';
import { creerVehicule } from './vehicules.js';
import { formatTemps } from './circuit.js';

const PAS = 0.05;   // s entre deux points enregistrés

export class Fantome {
  constructor(scene, echelle) {
    this.scene = scene; this.echelle = echelle;
    this.donnees = null;     // { nom, vehicule, temps, points }
    this.modele = null;
    this.enreg = null;       // le tour en cours d'enregistrement
    this.dernierT = -1;
  }

  recevoir(f) {
    if (!f?.points?.length) return;
    this.donnees = f;
    if (this.modele) this.scene.remove(this.modele);
    const m = creerVehicule(f.vehicule, 0xbfe3ff);
    m.traverse(o => {
      if (!o.material) return;
      o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.35; o.material.depthWrite = false;
      o.castShadow = false;
    });
    m.scale.setScalar(this.echelle); m.visible = false;
    this.modele = m; this.scene.add(m);
  }

  // À chaque image : enregistre le tour en contre-la-montre (pas en course)
  enregistrer(circuit, kart) {
    const actif = circuit.enTour && !circuit.course, t = circuit.tempsTour;
    if (!actif) { this.enreg = null; this.dernierT = -1; return; }
    if (t < this.dernierT || this.dernierT < 0) this.enreg = t < 0.3 ? [] : null;   // nouveau tour (pris depuis la ligne)
    this.dernierT = t;
    if (!this.enreg) return;
    const dernier = this.enreg[this.enreg.length - 1];
    if (dernier && t - dernier[0] < PAS) return;
    const p = kart.modele.position, q = kart.modele.quaternion, r = (v, n = 100) => Math.round(v * n) / n;
    this.enreg.push([r(t), r(p.x), r(p.y), r(p.z), r(q.x, 1000), r(q.y, 1000), r(q.z, 1000), r(q.w, 1000)]);
  }

  // Tour complet (appelé avant la remise à zéro du chrono) : les points à envoyer s'il bat le fantôme, sinon null
tourFini(temps) {
  const e = this.enreg;
  console.log('FIN TOUR FANTOME :', {
    temps,
    points: e?.length ?? 0,
    recordActuel: this.donnees?.temps ?? null
  });
  if (!e || e.length < 20 || temps < 15 || (this.donnees && temps >= this.donnees.temps)) return null;
  return e;
}

  // À chaque image : place le fantôme au même instant du tour que nous
  afficher(circuit) {
    const m = this.modele, P = this.donnees?.points;
    const visible = !!(m && P && circuit.enTour && !circuit.course && circuit.tempsTour <= this.donnees.temps);
    if (m) m.visible = visible;
    if (!visible) return;
    const t = circuit.tempsTour;
    let i = Math.min(P.length - 1, Math.max(0, Math.floor(t / PAS)));
    while (i > 0 && P[i][0] > t) i--;
    while (i < P.length - 1 && P[i + 1][0] <= t) i++;
    const A = P[i], B = P[Math.min(P.length - 1, i + 1)], u = B[0] > A[0] ? Math.min(1, (t - A[0]) / (B[0] - A[0])) : 0;
    m.position.set(A[1] + (B[1] - A[1]) * u, A[2] + (B[2] - A[2]) * u, A[3] + (B[3] - A[3]) * u);
    m.quaternion.set(A[4], A[5], A[6], A[7]).slerp(new THREE.Quaternion(B[4], B[5], B[6], B[7]), u);
  }

  get description() { return this.donnees ? `Fantôme : ${this.donnees.nom} ${formatTemps(this.donnees.temps)}` : null; }
}
