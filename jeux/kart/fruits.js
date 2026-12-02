// Fruits à manger pour regagner des points de vie (vie.js ; Hugues, 19 nov. 2026) :
//  - pommes au pied des arbres d'une bande de 20 m le long du mur d'enceinte ouest, au nord de la Maison de la
//    Grille (Hugues, 20 nov. : « beaucoup plus à l'ouest » que le chemin nord-ouest d'abord retenu) ;
//  - poires le long du mur nord du jardin, côté sud (dans l'allée du mur nord, z018, au pied des poiriers z243) ;
//  - framboises au sud du carré sud du potager (z016).
// On mange en roulant dessus (seulement s'il manque des points de vie) ; le fruit revient 25 s plus tard.
// Fruits partagés entre joueurs (Hugues, 19 nov.) : le serveur décide qui a mangé un fruit (le premier qui
// le demande) et il disparaît chez tout le monde. Hors ligne, chacun mange les siens.
// Les fruits sont repérés par leur numéro dans la liste, la même chez tous (calculée depuis la carte).
import * as THREE from 'three';
import { altitude } from './monde.js';

const D = window.RENAUDIERE;
const REPOUSSE = 25;   // s avant qu'un fruit mangé ne revienne
const PORTEE = 1.4;    // m : distance pour le manger

// Mur d'enceinte ouest, du nord (angle nord-ouest) jusqu'à la Maison de la Grille (z -62 à -46), en (x, z)
const MUR_OUEST = [[-254, -144.5], [-254.4, -129.6], [-255.8, -120.9], [-258.8, -94.9], [-261.2, -73.8], [-263.7, -53.6]];
const murX = z => {
  for (let i = 0; i + 1 < MUR_OUEST.length; i++) {
    const [ax, az] = MUR_OUEST[i], [bx, bz] = MUR_OUEST[i + 1];
    if (z >= az && z <= bz) return ax + (bx - ax) * (z - az) / (bz - az);
  }
  return null;
};

function positions() {
  const liste = [];
  // Pommes : 3 au pied de chaque arbre de la bande (jusqu'à 22 m à l'est du mur, au nord de la Maison de la
  // Grille, z < -64) ; 7 arbres le 20 nov., donc 21 pommes. Côté est du tronc, pour ne pas toucher le mur.
  for (const [x, z] of D.arbres) {
    const m = z < -64 ? murX(z) : null;
    if (m == null || x < m || x > m + 22) continue;
    for (const a of [-0.9, 0, 0.9]) liste.push({ sorte: 'pomme', x: x + Math.cos(a) * 2.2, z: z + Math.sin(a) * 2.2 });
  }
  // Poires : 8 dans l'allée du mur nord, de (76,3 ; -57,3) à (94,7 ; -58,8)
  for (let i = 0; i < 8; i++) { const t = i / 7; liste.push({ sorte: 'poire', x: 76.3 + 18.4 * t, z: -57.3 - 1.5 * t }); }
  // Framboises : 6 framboisiers 2,5 m au sud du bord sud du carré sud (de (40,2 ; -0,8) à (57,6 ; -2,1))
  for (let i = 0; i < 6; i++) { const t = (i + 0.5) / 6; liste.push({ sorte: 'framboise', x: 40.2 + 17.4 * t, z: -0.8 - 1.3 * t + 2.5 }); }
  return liste;
}

// --- Formes (un peu plus gros que nature, pour qu'on les voie depuis le kart) -------------------
const mat = c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55 });
function dessin(sorte, ombres) {
  const g = new THREE.Group();
  const ajoute = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = ombres; g.add(o); return o; };
  const queue = mat(0x5a3a1a), feuille = mat(0x3f8a2a);
  if (sorte === 'pomme') {
    // Pomme rouge vif légèrement brillante, aplatie, avec le creux du sommet, queue et feuille
    ajoute(new THREE.SphereGeometry(0.16, 12, 8).scale(1, 0.88, 1), new THREE.MeshStandardMaterial({ color: 0xd4231c, roughness: 0.3 }), 0, 0.15, 0);
    ajoute(new THREE.SphereGeometry(0.05, 8, 5).scale(1, 0.5, 1), mat(0xb81a14), 0, 0.26, 0); // creux du sommet
    ajoute(new THREE.CylinderGeometry(0.016, 0.012, 0.09, 5), queue, 0, 0.32, 0);
    ajoute(new THREE.SphereGeometry(0.055, 6, 4).scale(1, 0.25, 1.9), feuille, 0.05, 0.34, 0.03);
  } else if (sorte === 'poire') {
    // Poire jaune-vert : grosse boule basse, petite boule haute, longue queue et feuille
    ajoute(new THREE.SphereGeometry(0.15, 12, 8).scale(1, 1.1, 1), mat(0xb8c23a), 0, 0.15, 0);
    ajoute(new THREE.SphereGeometry(0.1, 10, 8).scale(1, 1.35, 1), mat(0xc9d24a), 0, 0.33, 0);
    const q = ajoute(new THREE.CylinderGeometry(0.014, 0.014, 0.11, 5), queue, 0.02, 0.47, 0); q.rotation.z = 0.2;
    ajoute(new THREE.SphereGeometry(0.045, 6, 4).scale(1, 0.25, 1.8), feuille, 0.07, 0.48, 0.02);
  } else {
    // Framboisier : buisson de 3 boules vertes sur tiges, 12 framboises posées sur la surface des boules
    const boules = [
      [-0.14, 0.30, 0.05, 0.34, 0.80, 0x4c9a3a],
      [0.16, 0.28, -0.06, 0.30, 0.85, 0x55a844],
      [0.02, 0.34, -0.12, 0.36, 0.75, 0x448c34],
    ];
    for (const [cx, cy, cz, r, sy, c] of boules) {
      ajoute(new THREE.SphereGeometry(r, 10, 8).scale(1, sy, 1), mat(c), cx, cy, cz);
      ajoute(new THREE.CylinderGeometry(0.02, 0.03, 0.22, 5), mat(0x3a6a28), cx, 0.1, cz);   // tige
    }
    const rouge = mat(0xd0204a), geoBaie = new THREE.SphereGeometry(0.06, 8, 6).scale(1, 1.15, 1);
    // 4 framboises par boule, orientées vers l'extérieur du buisson pour être bien visibles de partout
    const secteurs = [[2.4, 3.6, 1.5, 4.3], [-0.4, 0.7, -1.3, 0.2], [-1.9, -1.1, -2.6, 1.1]];
    boules.forEach(([cx, cy, cz, r, sy], bi) => {
      secteurs[bi].forEach((a, k) => {
        const el = 0.25 + (k % 2) * 0.45, cr = r * Math.cos(el);
        ajoute(geoBaie, rouge, cx + Math.cos(a) * cr, cy + Math.sin(el) * r * sy, cz + Math.sin(a) * cr);
      });
    });
  }
  return g;
}

export class Fruits {
  constructor(scene, kart, vie, ombres, reseau) {
    this.kart = kart; this.vie = vie; this.reseau = reseau;
    this.liste = positions().map(f => {
      const g = dessin(f.sorte, ombres);
      g.position.set(f.x, altitude(f.x, f.z), f.z);
      g.rotation.y = Math.random() * Math.PI * 2;
      scene.add(g);
      return { ...f, g, retour: 0, demande: 0 };
    });
    reseau.surFruit = m => this.recevoir(m);
  }
  // Un fruit mangé (par nous ou un autre) : caché pour « dans » ms
  cacher(i, dans) {
    const f = this.liste[i];
    if (!f) return;
    f.g.visible = false; f.retour = performance.now() / 1000 + dans / 1000; f.demande = 0;
  }
  recevoir(m) {
    if (m.t === 'fruits') { for (const f of this.liste) if (f.retour) { f.retour = 0; f.g.visible = true; } for (const [i, dans] of m.liste) this.cacher(i, dans); }
    else if (m.t === 'fruit-mange') this.cacher(m.i, m.dans);
    else if (m.t === 'mange') { if (m.ok) this.vie.soigner(); this.cacher(m.i, m.dans); }
  }
  maj(temps) {
    const k = this.kart, enLigne = this.reseau.connecte;
    for (const [i, f] of this.liste.entries()) {
      if (f.retour) { if (temps < f.retour) continue; f.retour = 0; f.g.visible = true; }
      // Petit balancement pour qu'on repère les fruits (le framboisier, lui, ne bouge pas)
      if (f.sorte !== 'framboise') f.g.rotation.y += 0.01;
      if (Math.hypot(k.x - f.x, k.z - f.z) >= PORTEE || !this.vie.peutManger()) continue;
      if (enLigne) {   // on demande au serveur (une fois toutes les 2 s au plus) ; il répond « mange »
        if (temps > f.demande) { f.demande = temps + 2; this.reseau.envoyer({ t: 'manger', i }); }
      } else if (this.vie.soigner()) { f.g.visible = false; f.retour = temps + REPOUSSE; }
    }
  }
}
