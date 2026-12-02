// Animaux qui se baladent : coq, canard, cheval, vache, âne, chevreuil, cochon, abeille, ragondin, en formes simples (boîtes, boules, cylindres).
// Leur promenade ne dépend que de l'heure : tous les joueurs les voient au même endroit sans rien échanger
// par le réseau (à quelques secondes près si les horloges des appareils diffèrent).
// Un animal est un obstacle (un cercle) : on rebondit dessus ; il sursaute et crie (son.js).
import * as THREE from 'three';
import { altitude, obstacles } from './monde.js';

const D = window.RENAUDIERE;

// --- Formes ------------------------------------------------------------------------------------
const mat = c => new THREE.MeshStandardMaterial({ color: c, roughness: 0.9 });
function piece(groupe, geo, materiau, x, y, z, ombres) {
  const m = new THREE.Mesh(geo, materiau); m.position.set(x, y, z); m.castShadow = ombres; groupe.add(m); return m;
}
// Une patte qui pivote à la hanche (pour la marche)
function patte(groupe, x, y, z, longueur, epaisseur, materiau, ombres) {
  const pivot = new THREE.Group(); pivot.position.set(x, y, z); groupe.add(pivot);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(epaisseur, epaisseur * 0.8, longueur, 6), materiau);
  m.position.y = -longueur / 2; m.castShadow = ombres; pivot.add(m);
  return pivot;
}
const boule = (r, sx = 1, sy = 1, sz = 1) => new THREE.SphereGeometry(r, 12, 8).scale(sx, sy, sz);
// Boule allégée pour les petites pièces (yeux, crête…) : moins de triangles, même silhouette
const bouleL = (r, sx = 1, sy = 1, sz = 1, w = 8, h = 5) => new THREE.SphereGeometry(r, w, h).scale(sx, sy, sz);
const boite = (l, h, p) => new THREE.BoxGeometry(l, h, p);
const cone = (r, h, s = 6) => new THREE.ConeGeometry(r, h, s);

// L'avant de chaque animal est vers +z (comme le kart).
// Coq gaulois roux : crête et barbillons rouges, queue en panache noir à reflets vert-bleu, pattes jaunes à 3 doigts
function coq(o) {
  const g = new THREE.Group(), pattes = [];
  const roux = mat(0xa8431f), rouxF = mat(0x8a3418), poitrine = mat(0xc25a28), noir = mat(0x14201c),
    vertBleu = mat(0x1d4a4a), jaune = mat(0xe0a020), rouge = mat(0xd01818), oeil = mat(0x111111);
  piece(g, boule(0.17, 1, 0.95, 1.25), roux, 0, 0.36, 0, o);                // corps
  piece(g, bouleL(0.12, 1, 1.1, 1.2), poitrine, 0, 0.3, 0.1, o);           // poitrine plus claire
  for (const s of [-1, 1]) {                                                 // ailes repliées
    const a = piece(g, bouleL(0.13, 0.4, 0.85, 1.3), rouxF, s * 0.15, 0.38, -0.02, o);
    a.rotation.z = s * 0.35;
  }
  piece(g, bouleL(0.07), roux, 0, 0.52, 0.14, o);                           // cou
  piece(g, boule(0.085, 1, 1.05, 1), roux, 0, 0.63, 0.19, o);               // tête
  for (let i = -1; i <= 1; i++)                                              // crête à 3 dents
    piece(g, bouleL(0.032, 1, 1.5, 0.7, 6, 4), rouge, i * 0.03, 0.72 + (i ? 0.005 : 0.03), 0.19, o);
  for (const s of [-1, 1]) piece(g, bouleL(0.028, 1, 1.7, 1, 6, 4), rouge, s * 0.045, 0.58, 0.26, o); // barbillons
  piece(g, cone(0.03, 0.08).rotateX(Math.PI / 2), jaune, 0, 0.63, 0.3, o);   // bec
  for (const s of [-1, 1]) piece(g, bouleL(0.02, 1, 1, 1, 6, 4), oeil, s * 0.055, 0.67, 0.24, o); // yeux
  // Queue en panache : 4 plumes courbées vers le haut, noires à reflets vert-bleu
  for (const [dz, dy, rx, c] of [[-0.05, 0.1, -0.9, noir], [0, 0.17, -1.05, vertBleu], [0.06, 0.1, -0.7, vertBleu], [0, 0.04, -0.5, noir]]) {
    const p = piece(g, cone(0.05, 0.34, 5).scale(1, 1, 0.35), c, 0, 0.55 + dy, -0.22 + dz, o);
    p.rotation.x = rx;
  }
  for (const x of [-0.06, 0.06]) {
    const p = patte(g, x, 0.24, 0, 0.24, 0.015, jaune, o);
    for (let d = -1; d <= 1; d++) {                                          // 3 doigts par patte
      const doigt = new THREE.Mesh(cone(0.008, 0.07, 4).rotateX(Math.PI / 2 + 0.3), jaune);
      doigt.position.set(d * 0.015, -0.24, 0.03); p.add(doigt);
    }
    pattes.push(p);
  }
  return { g, pattes, rayon: 0.25, vitesse: 0.7, pas: 9, amplitude: 0.5 };
}
// Canard colvert : tête vert bouteille, collier blanc, bec plat orange, miroir bleu sur chaque aile
function canard(o) {
  const g = new THREE.Group(), pattes = [];
  const brun = mat(0x8a6a4a), brunF = mat(0x6e5238), poitrine = mat(0xa8875f), vert = mat(0x1f5e3a),
    orange = mat(0xe08a20), blanc = mat(0xeeeeee), bleu = mat(0x2a4bd8), oeil = mat(0x111111);
  piece(g, boule(0.17, 1, 0.72, 1.5), brun, 0, 0.22, -0.02, o);            // corps
  piece(g, bouleL(0.12, 1, 0.9, 1.2), poitrine, 0, 0.2, 0.12, o);          // poitrine
  for (const s of [-1, 1]) {                                                 // ailes
    const a = piece(g, bouleL(0.11, 0.35, 0.6, 1.3), brunF, s * 0.16, 0.26, -0.05, o);
    a.rotation.z = s * 0.25;
    piece(g, bouleL(0.035, 1.6, 0.4, 1.2, 6, 4), bleu, s * 0.175, 0.27, 0.02, o); // miroir bleu
  }
  const queue = piece(g, cone(0.05, 0.18, 5), brunF, 0, 0.3, -0.3, o); queue.rotation.x = -2.2; // queue relevée
  piece(g, boule(0.075), vert, 0, 0.44, 0.2, o);                            // tête vert bouteille
  piece(g, bouleL(0.078, 1, 0.32, 1), blanc, 0, 0.36, 0.2, o);              // collier blanc
  piece(g, boite(0.07, 0.025, 0.1), orange, 0, 0.42, 0.3, o);               // bec plat
  for (const s of [-1, 1]) piece(g, bouleL(0.018, 1, 1, 1, 6, 4), oeil, s * 0.05, 0.48, 0.25, o); // yeux
  for (const x of [-0.06, 0.06]) {
    const p = patte(g, x, 0.1, 0, 0.1, 0.012, orange, o);
    const palme = new THREE.Mesh(boite(0.07, 0.012, 0.09), orange); palme.position.set(0, -0.1, 0.03); p.add(palme); // patte palmée
    pattes.push(p);
  }
  return { g, pattes, rayon: 0.25, vitesse: 0.45, pas: 10, amplitude: 0.6, dandine: true };
}
// Cheval de selle bai. Toutes les pièces « bai » gardent exactement la couleur 0x6b3f22 :
// le deuxième cheval a une robe plus sombre, remplacée après coup (construireAnimaux).
function cheval(o) {
  const g = new THREE.Group(), pattes = [];
  const bai = mat(0x6b3f22), crin = mat(0x1e1510), sabot = mat(0x2a2a2a), oeil = mat(0x111111);
  piece(g, boule(0.36, 1, 1, 2.1), bai, 0, 1.25, 0, o);                   // corps
  const cou = piece(g, boite(0.24, 0.8, 0.3), bai, 0, 1.6, 0.75, o); cou.rotation.x = 0.55;   // encolure
  const tete = piece(g, boite(0.2, 0.22, 0.55), bai, 0, 1.95, 1.05, o); tete.rotation.x = 0.5; // tête
  const museau = piece(g, boite(0.14, 0.16, 0.2), bai, 0, 1.82, 1.3, o); museau.rotation.x = 0.9; // museau
  piece(g, boite(0.06, 0.75, 0.12), crin, 0, 1.68, 0.68, o).rotation.x = 0.55; // crinière le long de l'encolure
  for (const x of [-0.06, 0.06]) piece(g, cone(0.035, 0.12, 5), bai, x, 2.12, 0.9, o); // oreilles
  for (const s of [-1, 1]) piece(g, bouleL(0.02, 1, 1, 1, 6, 4), oeil, s * 0.11, 2.0, 1.18, o);  // yeux
  const queue = piece(g, cone(0.06, 0.65), crin, 0, 1.15, -0.82, o); queue.rotation.x = -0.5;      // queue
  piece(g, bouleL(0.07, 1, 1, 0.6, 6, 4), crin, 0, 0.85, -0.9, o);          // touffe au bout de la queue
  for (const [x, z] of [[-0.18, 0.5], [0.18, 0.5], [-0.18, -0.5], [0.18, -0.5]]) {
    const p = patte(g, x, 1.1, z, 1.1, 0.065, bai, o);
    const s = new THREE.Mesh(boite(0.12, 0.08, 0.14), sabot); s.position.y = -1.1; p.add(s); // sabot
    pattes.push(p);
  }
  return { g, pattes, rayon: 0.9, vitesse: 1.3, pas: 4.5, amplitude: 0.35, diagonale: true };
}
// L'âne : un petit cheval gris, grandes oreilles, museau clair, ventre pâle, croix sombre sur le dos
function ane(o) {
  const g = new THREE.Group(), pattes = [];
  const gris = mat(0x8a8580), clair = mat(0xd9d4cc), fonce = mat(0x2a2624), oeil = mat(0x111111);
  piece(g, boule(0.3, 1, 0.95, 1.8), gris, 0, 1.0, 0, o);                 // corps
  piece(g, boule(0.25, 1, 0.5, 1.5), clair, 0, 0.86, 0, o);               // ventre pâle
  // Croix sombre sur le dos : bande en travers des épaules + le long de l'échine (plaquée sur le dos)
  piece(g, boite(0.38, 0.04, 0.08), fonce, 0, 1.25, 0.22, o);
  piece(g, boite(0.07, 0.04, 0.66), fonce, 0, 1.27, 0.0, o);
  const cou = piece(g, boite(0.2, 0.6, 0.26), gris, 0, 1.28, 0.58, o); cou.rotation.x = 0.6;
  const tete = piece(g, boite(0.2, 0.22, 0.48), gris, 0, 1.52, 0.86, o); tete.rotation.x = 0.55;
  piece(g, boite(0.19, 0.16, 0.16), clair, 0, 1.36, 1.06, o).rotation.x = 0.55;   // museau clair
  for (const s of [-1, 1]) {
    const or = piece(g, cone(0.05, 0.42, 5), gris, s * 0.08, 1.82, 0.72, o);         // grandes oreilles
    or.rotation.z = -s * 0.25;
    piece(g, bouleL(0.02, 1, 1, 1, 6, 4), oeil, s * 0.11, 1.58, 1.0, o);              // yeux
  }
  piece(g, boite(0.05, 0.45, 0.1), fonce, 0, 1.38, 0.5, o).rotation.x = 0.6;     // crinière courte
  const queue = piece(g, new THREE.CylinderGeometry(0.03, 0.03, 0.5, 5), gris, 0, 0.85, -0.6, o); queue.rotation.x = -0.3; // queue
  piece(g, bouleL(0.05, 1, 1.3, 1, 6, 4), fonce, 0, 0.58, -0.72, o);            // toupet de la queue
  for (const [x, z] of [[-0.15, 0.4], [0.15, 0.4], [-0.15, -0.4], [0.15, -0.4]]) pattes.push(patte(g, x, 0.85, z, 0.85, 0.05, gris, o));
  return { g, pattes, rayon: 0.75, vitesse: 0.6, pas: 4, amplitude: 0.3, diagonale: true };
}
// Vache Prim'Holstein (pie noire) : cornes courtes, pis rose à 4 trayons, queue à toupet
function vache(o) {
  const g = new THREE.Group(), pattes = [];
  const blanc = mat(0xf2efe6), noir = mat(0x222222), rose = mat(0xe3a3a0), corne = mat(0xd9cfb0), oeil = mat(0x111111);
  piece(g, boite(0.75, 0.75, 1.7), blanc, 0, 1.05, 0, o);                 // corps
  piece(g, boite(0.77, 0.4, 0.5), noir, 0, 1.2, 0.3, o);                  // taches noires (Prim'Holstein)
  piece(g, boite(0.5, 0.5, 0.45), noir, 0.14, 1.12, -0.5, o);
  // Deux taches de plus sur les flancs, en boules aplaties contre le corps
  piece(g, bouleL(0.16, 0.3, 0.7, 1.2, 6, 5), noir, -0.39, 1.05, 0.1, o);
  piece(g, bouleL(0.13, 0.3, 0.7, 1.1, 6, 5), noir, 0.38, 0.95, -0.2, o);
  piece(g, boite(0.36, 0.42, 0.5), blanc, 0, 1.2, 1.05, o).rotation.x = 0.35; // tête
  piece(g, boite(0.3, 0.2, 0.16), rose, 0, 1.06, 1.31, o);                // museau rose
  piece(g, boite(0.38, 0.2, 0.2), noir, 0, 1.38, 1.0, o);                 // front noir
  for (const s of [-1, 1]) {
    piece(g, new THREE.CylinderGeometry(0.025, 0.04, 0.22, 5).rotateZ(s * 1.1), corne, s * 0.24, 1.48, 1.0, o); // cornes courtes
    piece(g, bouleL(0.07, 1.4, 0.5, 0.9, 6, 4), blanc, s * 0.23, 1.3, 0.98, o);   // oreilles
    piece(g, bouleL(0.025, 1, 1, 1, 6, 4), oeil, s * 0.1, 1.3, 1.22, o);         // yeux
  }
  piece(g, boule(0.16, 1.1, 0.7, 1), rose, 0, 0.62, -0.4, o);             // pis
  for (const [dx, dz] of [[-0.06, -0.32], [0.06, -0.32], [-0.06, -0.48], [0.06, -0.48]]) // 4 trayons
    piece(g, new THREE.CylinderGeometry(0.015, 0.015, 0.07, 5), rose, dx, 0.52, dz, o);
  piece(g, boite(0.05, 0.7, 0.05), blanc, 0, 0.95, -0.87, o);             // queue
  piece(g, bouleL(0.05, 1, 1.3, 1, 6, 4), noir, 0, 0.58, -0.9, o);         // toupet de la queue
  for (const [x, z] of [[-0.25, 0.6], [0.25, 0.6], [-0.25, -0.6], [0.25, -0.6]]) pattes.push(patte(g, x, 0.75, z, 0.75, 0.08, blanc, o));
  return { g, pattes, rayon: 0.9, vitesse: 0.5, pas: 3.5, amplitude: 0.3, diagonale: true };
}
// Chevreuil : silhouette fine et élancée, pelage fauve-roux, ventre clair, miroir blanc sur la croupe,
// grandes oreilles dressées ; le brocard porte de petits bois ramifiés, le faon est plus petit et tacheté
function chevreuil(o, { bois = false, faon = false } = {}) {
  const g = new THREE.Group(), pattes = [];
  const roux = mat(0xb56936), ventre = mat(0xdab282), blanc = mat(0xf2efe8),
    museau = mat(0x221c18), sabot = mat(0x241e1a), corne = mat(0xd8ccb4), oeil = mat(0x111111);
  piece(g, boule(0.22, 0.92, 0.95, 1.95), roux, 0, 0.78, 0, o);               // corps élancé
  piece(g, bouleL(0.18, 0.85, 0.55, 1.5), ventre, 0, 0.66, 0.02, o);          // ventre clair
  piece(g, bouleL(0.14, 1.05, 1.15, 0.45), blanc, 0, 0.78, -0.39, o);         // miroir blanc (croupe)
  piece(g, bouleL(0.035, 1, 1.4, 0.8, 6, 4), blanc, 0, 0.86, -0.43, o);       // courte queue
  const cou = piece(g, new THREE.CylinderGeometry(0.075, 0.11, 0.42, 7), roux, 0, 1.02, 0.36, o);
  cou.rotation.x = 0.42;                                                       // encolure dressée
  const tete = piece(g, boule(0.1, 0.85, 0.9, 1.55), roux, 0, 1.24, 0.52, o); tete.rotation.x = 0.25;
  piece(g, bouleL(0.055, 0.85, 0.8, 1.35, 6, 4), ventre, 0, 1.2, 0.68, o);    // museau fin
  piece(g, bouleL(0.03, 1.1, 0.9, 0.9, 6, 4), museau, 0, 1.21, 0.75, o);      // truffe noire
  for (const s of [-1, 1]) {
    piece(g, bouleL(0.022, 1, 1, 1, 6, 4), oeil, s * 0.078, 1.27, 0.58, o);   // yeux
    const or = piece(g, cone(0.045, 0.22, 5).scale(1, 1, 0.5), roux, s * 0.085, 1.38, 0.46, o);
    or.rotation.set(-0.2, 0, -s * 0.38);                                       // grandes oreilles dressées
    const orIn = piece(g, cone(0.028, 0.15, 4).scale(1, 1, 0.35), ventre, s * 0.085, 1.37, 0.48, o);
    orIn.rotation.set(-0.2, 0, -s * 0.38);
    if (bois) {                                                                // petits bois du brocard
      const m = piece(g, new THREE.CylinderGeometry(0.008, 0.014, 0.22, 5), corne, s * 0.045, 1.41, 0.5, o);
      m.rotation.set(-0.15, 0, -s * 0.18);
      const a1 = piece(g, new THREE.CylinderGeometry(0.005, 0.009, 0.09, 4), corne, s * 0.06, 1.43, 0.54, o);
      a1.rotation.set(0.65, 0, -s * 0.2);
      const a2 = piece(g, new THREE.CylinderGeometry(0.005, 0.008, 0.08, 4), corne, s * 0.065, 1.47, 0.46, o);
      a2.rotation.set(-0.7, 0, -s * 0.25);
    }
  }
  if (faon) {                                                                  // taches claires du faon
    for (const s of [-1, 1]) for (const [dy, dz] of [[0.86, 0.16], [0.89, -0.02], [0.84, -0.18], [0.78, 0.06], [0.76, -0.12]])
      piece(g, bouleL(0.028, 0.4, 1, 1.1, 5, 4), blanc, s * 0.185, dy, dz, o);
  }
  for (const [x, z] of [[-0.11, 0.3], [0.11, 0.3], [-0.11, -0.3], [0.11, -0.3]]) {
    const p = patte(g, x, 0.66, z, 0.66, 0.032, roux, o);
    const s = new THREE.Mesh(boite(0.045, 0.05, 0.06), sabot); s.position.y = -0.66; p.add(s);
    pattes.push(p);
  }
  if (faon) g.scale.setScalar(0.74);
  return { g, pattes, rayon: faon ? 0.48 : 0.6, vitesse: 1.5, pas: faon ? 7.5 : 6.5, amplitude: 0.45, diagonale: true, hauteurBond: 0.85 };
}
// Cochon rose de ferme : corps rond, groin plat à 2 narines, oreilles rabattues, petite queue en tire-bouchon
function cochon(o, { porcelet = false } = {}) {
  const g = new THREE.Group(), pattes = [];
  const rose = mat(porcelet ? 0xf5b5b8 : 0xeea2a4), groin = mat(0xe07e86),
    narine = mat(0x5a282c), sabot = mat(0x3a2e2a), oeil = mat(0x111111);
  piece(g, boule(0.32, 1.05, 0.92, 1.55), rose, 0, 0.56, 0, o);              // corps dodu
  piece(g, boule(0.21, 1.02, 0.95, 1.05), rose, 0, 0.62, 0.46, o);           // tête
  const m = piece(g, new THREE.CylinderGeometry(0.085, 0.095, 0.12, 10).rotateX(Math.PI / 2), groin, 0, 0.58, 0.68, o); // groin
  for (const s of [-1, 1]) {
    piece(g, bouleL(0.018, 0.8, 1.2, 0.6, 5, 4), narine, s * 0.032, 0.59, 0.74, o); // narines
    piece(g, bouleL(0.022, 1, 1, 1, 6, 4), oeil, s * 0.1, 0.68, 0.6, o);            // yeux
    const or = piece(g, cone(0.08, 0.18, 4).scale(1, 1, 0.35), rose, s * 0.14, 0.77, 0.46, o);
    or.rotation.set(0.85, 0, -s * 0.45);                                             // oreilles rabattues vers l'avant
  }
  const q = piece(g, new THREE.TorusGeometry(0.055, 0.014, 5, 10, Math.PI * 1.6), groin, 0, 0.64, -0.5, o); // queue en tire-bouchon
  q.rotation.y = Math.PI / 2;
  for (const [x, z] of [[-0.17, 0.28], [0.17, 0.28], [-0.17, -0.28], [0.17, -0.28]]) {
    const p = patte(g, x, 0.36, z, 0.36, 0.055, rose, o);
    const s = new THREE.Mesh(boite(0.08, 0.05, 0.09), sabot); s.position.y = -0.36; p.add(s);
    pattes.push(p);
  }
  if (porcelet) g.scale.setScalar(0.62);
  return { g, pattes, rayon: porcelet ? 0.38 : 0.6, vitesse: 0.55, pas: porcelet ? 8 : 6, amplitude: 0.35, diagonale: true };
}

// L'abeille géante (taille d'un gros oiseau, ~0,8 m) : abdomen rayé jaune et noir, thorax velu brun,
// gros yeux noirs, antennes, quatre ailes translucides qui battent (pivots `ailes`, userData.cote = ±1)
export function abeille(o) {
  const g = new THREE.Group(), ailes = [];
  const jaune = mat(0xf2b81c), noir = mat(0x1c1a14), brun = mat(0x6b4a1a), aile = new THREE.MeshStandardMaterial({ color: 0xdfefff, transparent: true, opacity: 0.45, side: THREE.DoubleSide, roughness: 0.2 });
  piece(g, boule(0.2, 1, 1, 1.5), jaune, 0, 0, -0.12, o);                   // abdomen
  for (const z of [0.03, -0.07, -0.17, -0.27]) piece(g, boule(0.205, 1, 1, 0.18), noir, 0, 0, z, o); // 4 rayures
  piece(g, cone(0.04, 0.12).rotateX(-Math.PI / 2), noir, 0, 0, -0.45, o);   // dard
  piece(g, boule(0.15, 1, 1, 1.1), brun, 0, 0.02, 0.17, o);                 // thorax
  // Poils du thorax (petits cônes fins, symétriques)
  for (const s of [-1, 1]) {
    const p1 = piece(g, cone(0.008, 0.09, 4), noir, s * 0.1, 0.08, 0.12, o); p1.rotation.z = -s * 0.6;
    const p2 = piece(g, cone(0.008, 0.09, 4), noir, s * 0.08, 0.04, 0.26, o); p2.rotation.z = -s * 0.8;
  }
  piece(g, cone(0.008, 0.09, 4), noir, 0, 0.14, 0.12, o);
  piece(g, boule(0.11), noir, 0, 0.02, 0.34, o);                            // tête
  for (const s of [-1, 1]) {
    piece(g, bouleL(0.055, 1, 1.2, 1, 8, 5), noir, s * 0.075, 0.05, 0.42, o); // gros yeux
    const an = piece(g, new THREE.CylinderGeometry(0.008, 0.008, 0.18, 4), noir, s * 0.05, 0.16, 0.42, o); an.rotation.set(0.5, 0, -s * 0.4); // antenne
    piece(g, bouleL(0.02, 1, 1, 1, 5, 3), noir, s * 0.085, 0.233, 0.46, o); // bout de l'antenne (symétrique)
    for (const [z, l] of [[0.2, 0.42], [0.08, 0.3]]) {                     // deux paires d'ailes (pivots conservés)
      const pivot = new THREE.Group(); pivot.position.set(s * 0.1, 0.13, z); g.add(pivot);
      const m = new THREE.Mesh(new THREE.CircleGeometry(1, 16).scale(l, 0.01, l * 0.45), aile);
      m.geometry.rotateX(Math.PI / 2); m.rotation.x = Math.PI / 2; m.position.x = s * l; pivot.add(m);
      pivot.userData.cote = s; ailes.push(pivot);
    }
  }
  // 6 petites pattes repliées sous le thorax (3 paires, visuelles seulement : `pattes` reste vide, elle vole)
  for (const s of [-1, 1]) for (const z of [0.22, 0.14, 0.06]) {
    const p = piece(g, new THREE.CylinderGeometry(0.01, 0.008, 0.12, 4), noir, s * 0.09, -0.09, z, o);
    p.rotation.set(1.1, 0, s * 0.2);
  }
  return { g, pattes: [], ailes, rayon: 0.5, vitesse: 2.2, pas: 0, amplitude: 0 };
}
// Le ragondin : gros rongeur brun, grandes incisives orange, moustaches, petites oreilles, longue queue de rat,
// pattes arrière palmées ; il mord (vie.js)
function ragondin(o) {
  const g = new THREE.Group(), pattes = [];
  const brun = mat(0x5a4632), fonce = mat(0x3a2c20), orange = mat(0xe07818), rose = mat(0x9a7a6a),
    moustache = mat(0xd9d4cc), oeil = mat(0x111111);
  piece(g, boule(0.24, 1, 0.85, 1.5), brun, 0, 0.24, 0, o);                // corps
  piece(g, boule(0.13, 1, 0.9, 1.25), brun, 0, 0.3, 0.38, o);              // tête
  piece(g, boule(0.065, 1.4, 0.8, 1), fonce, 0, 0.27, 0.52, o);            // museau
  for (const s of [-1, 1]) piece(g, boite(0.028, 0.09, 0.02), orange, s * 0.016, 0.19, 0.56, o); // 2 grandes incisives orange
  for (const s of [-1, 1]) {
    piece(g, bouleL(0.025, 1, 1, 1, 6, 4), oeil, s * 0.07, 0.36, 0.47, o);   // œil
    piece(g, bouleL(0.03, 1, 1, 1, 6, 4), fonce, s * 0.09, 0.42, 0.34, o);  // petite oreille ronde
    for (let i = 0; i < 3; i++) {                                            // 3 moustaches de chaque côté
      const m = piece(g, new THREE.CylinderGeometry(0.004, 0.004, 0.16, 3), moustache, s * 0.08, 0.3, 0.55, o);
      m.rotation.z = s * (1.2 - i * 0.25); m.rotation.y = s * 0.2;
    }
  }
  const queue = piece(g, new THREE.CylinderGeometry(0.012, 0.035, 0.5, 6), rose, 0, 0.12, -0.55, o); queue.rotation.x = 1.35; // longue queue
  [[-0.12, 0.2], [0.12, 0.2], [-0.13, -0.2], [0.13, -0.2]].forEach(([x, z], i) => {
    const p = patte(g, x, 0.14, z, 0.13, 0.03, fonce, o);
    if (i >= 2) {                                                            // pattes arrière palmées
      const palme = new THREE.Mesh(boite(0.09, 0.012, 0.07), fonce); palme.position.set(0, -0.13, 0.02); p.add(palme);
    }
    pattes.push(p);
  });
  return { g, pattes, rayon: 0.45, vitesse: 0.5, pas: 9, amplitude: 0.5, diagonale: true };
}

// --- Promenades ---------------------------------------------------------------------------------
// Dans un enclos rectangulaire : une courbe de Lissajous (fréquences sans rapport simple : la promenade
// ne se répète pas avant longtemps). Le long d'un contour : on en fait le tour.
const enclos = (cx, cz, ax, az) => u => [cx + ax * Math.sin(u * 0.61 + 1.3) * Math.cos(u * 0.23), cz + az * Math.sin(u * 0.37 + 0.4)];
function tourDe(contour, decalage) {
  // Contour décalé vers l'extérieur de « decalage » m, puis paramétré par la distance parcourue
  const n = contour.length, aire = contour.reduce((s, [x, z], i) => { const [x2, z2] = contour[(i + 1) % n]; return s + x * z2 - x2 * z; }, 0);
  const sens = aire > 0 ? 1 : -1;
  const pts = contour.map((p, i) => {
    const a = contour[(i - 1 + n) % n], b = contour[(i + 1) % n];
    let nx = (b[1] - a[1]) * sens, nz = -(b[0] - a[0]) * sens; const l = Math.hypot(nx, nz) || 1;
    return [p[0] + nx / l * decalage, p[1] + nz / l * decalage];
  });
  const cumul = [0];
  for (let i = 0; i < n; i++) { const [x, z] = pts[i], [x2, z2] = pts[(i + 1) % n]; cumul.push(cumul[i] + Math.hypot(x2 - x, z2 - z)); }
  const L = cumul[n];
  return s => {
    s = ((s % L) + L) % L;
    let i = 0; while (cumul[i + 1] < s) i++;
    const t = (s - cumul[i]) / ((cumul[i + 1] - cumul[i]) || 1), [x, z] = pts[i], [x2, z2] = pts[(i + 1) % n];
    return [x + (x2 - x) * t, z + (z2 - z) * t];
  };
}

export const animaux = [];

export function construireAnimaux(scene, ombres) {
  const douve = D.eaux.find(e => e.nom === 'Douve');
  const etang = nom => D.eaux.find(e => e.nom === nom);
  const liste = [
    // Le coq dans la cour de la Basse Cour : à l'est de la longère, entre la Dépendance-caves (nord)
    // et le muret de la cour (sud, z ≈ -72, modèle basse-cour.glb)
    { nom: 'coq', cri: 'Cocorico !', forme: coq, chemin: enclos(16, -78, 4, 3.8), echelle: 2 },
    // Le canard fait le tour de la douve, sur la berge
    douve && { nom: 'canard', cri: 'Coin coin !', forme: canard, chemin: tourDe(douve.contour, 1.3), longueur: true },
    // Un deuxième de chaque (Hugues, 19 nov.) : même champ, décalé dans le temps (decalage, en s)
    douve && { nom: 'canard', cri: 'Coin coin !', forme: canard, chemin: tourDe(douve.contour, 1.6), longueur: true, decalage: 190 },
    // Le cheval dans le champ au sud de l'allée qui part vers l'ouest
    { nom: 'cheval', cri: 'Hiiii !', forme: cheval, chemin: enclos(-170, 26, 38, 18), echelle: 22 },
    { nom: 'cheval', cri: 'Hiiii !', forme: cheval, chemin: enclos(-170, 26, 38, 18), echelle: 22, decalage: 430, robe: 0x3a2416 },
    // La vache dans le champ au sud du mur sud du château
    { nom: 'vache', cri: 'Meuh !', forme: vache, chemin: enclos(24, 52, 20, 15), echelle: 12 },
    { nom: 'vache', cri: 'Meuh !', forme: vache, chemin: enclos(24, 52, 20, 15), echelle: 12, decalage: 260 },
    // Des chevreuils près des vaches (un brocard avec ses bois, une chevrette et son faon qui la suit)
    { nom: 'chevreuil', cri: 'Rau ! Un chevreuil !', forme: o => chevreuil(o, { bois: true }), chemin: enclos(32, 74, 22, 16), echelle: 15 },
    { nom: 'chevreuil', cri: 'Rau ! Un chevreuil !', forme: o => chevreuil(o), chemin: enclos(32, 74, 22, 16), echelle: 15, decalage: 145 },
    { nom: 'chevreuil', cri: 'Rau ! Un chevreuil !', forme: o => chevreuil(o, { faon: true }), chemin: enclos(32, 74, 22, 16), echelle: 15, decalage: 142 },
    // Des cochons dans le hangar de la ferme au nord (FN_HangarBleu, ouvert côté sud : x -25..-9, z -192..-180)
    { nom: 'cochon', cri: 'Groin groin !', forme: o => cochon(o), chemin: enclos(-17.3, -185.2, 5.2, 3.2), echelle: 4.5 },
    { nom: 'cochon', cri: 'Groin groin !', forme: o => cochon(o), chemin: enclos(-17.3, -185.2, 5.2, 3.2), echelle: 4.5, decalage: 110 },
    { nom: 'cochon', cri: 'Groin groin !', forme: o => cochon(o), chemin: enclos(-17.3, -185.2, 5.2, 3.2), echelle: 4.5, decalage: 230 },
    { nom: 'cochon', cri: 'Groin groin !', forme: o => cochon(o, { porcelet: true }), chemin: enclos(-17.3, -185.2, 5.2, 3.2), echelle: 4.5, decalage: 106 },
    // L'âne dans le champ au nord du jardin, là où on l'entendait déjà braire (son.js) [emplacement à confirmer]
    { nom: 'ane', cri: 'Hi-han !', forme: ane, chemin: enclos(78, -95, 14, 18), echelle: 9 },
    { nom: 'ane', cri: 'Hi-han !', forme: ane, chemin: enclos(78, -95, 14, 18), echelle: 9, decalage: 330 },
    // L'abeille géante tourne en volant autour de la grange, le bâtiment juste au nord de la jeune forêt
    // de feuillus (x -116..-99, z -157..-151 ; Hugues, 19 nov.) ; on passe dessous sans la toucher
    { nom: 'abeille', cri: 'Bzzz !', forme: abeille, chemin: u => [-107.5 + Math.cos(u) * (13 + 2 * Math.sin(u * 3.1)), -154 + Math.sin(u) * (8 + 2 * Math.cos(u * 2.3))], echelle: 11, vol: 3 },  // en ellipse autour, sans traverser le toit
    // Ragondins sur les berges des étangs du bas (Hugues, 19 nov.) : ils mordent, on perd un point de vie (vie.js)
    ...[['Étang droit', 0], ['Étang du milieu', 0], ['Étang gauche', 0], ['Étang gauche', 260]].map(([n, d]) => etang(n) &&
      { nom: 'ragondin', cri: 'Aïe ! Un ragondin !', forme: ragondin, chemin: tourDe(etang(n).contour, 1.2), longueur: true, decalage: d, mord: true }),
  ].filter(Boolean);
  for (const a of liste) {
    const f = a.forme(ombres);
    if (a.robe) f.g.traverse(m => { if (m.material?.color?.getHex() === 0x6b3f22) m.material = mat(a.robe); }); // cheval plus sombre
    scene.add(f.g);
    const obstacle = { x: 0, z: 0, r: f.rayon };
    if (!a.vol) obstacles.cercles.push(obstacle);   // l'abeille vole : on passe dessous
    // echelle : longueur (en m) d'une unité du paramètre de la courbe, pour une vitesse de marche juste
    animaux.push({ ...a, ...f, obstacle, x: 0, z: 0, y: 0, cap: 0, saut: 0, finSaut: 0, crie: false });
  }
}

// Avancée le long du chemin : marche, pauses (la vitesse retombe à zéro par moments)
export function majAnimaux(dt, kart) {
  const t0 = Date.now() / 1000;
  for (const a of animaux) {
    const t = t0 + (a.decalage || 0);
    // s : distance parcourue ; avec 1 - cos, la vitesse varie entre 0 (pause pour brouter) et 2 × la vitesse moyenne
    const w = 0.15, s = a.vitesse * (t - Math.sin(w * t) / w);
    const vitesseNow = a.vitesse * (1 - Math.cos(w * t));
    const u = a.longueur ? s : s / a.echelle, du = a.longueur ? 0.3 : 0.3 / a.echelle;
    const [x, z] = a.chemin(u), [x2, z2] = a.chemin(u + du);
    a.x = x; a.z = z;
    if (Math.hypot(x2 - x, z2 - z) > 1e-4) {
      const cible = Math.atan2(x2 - x, z2 - z);
      let d = cible - a.cap; d = Math.atan2(Math.sin(d), Math.cos(d));
      a.cap += d * Math.min(1, dt * 4);
    }
    // Sursaut quand un kart le bouscule
    const dk = Math.hypot(kart.x - x, kart.z - z);
    if (dk < a.rayon + 0.75 && t > a.finSaut && (!a.vol || kart.y > altitude(x, z) + a.vol - 1.5)) {
      a.finSaut = t + 1.2; a.saut = 0; a.crie = true; kart.evenement ||= a.cri;
      if (a.mord) kart.blessure = 'ragondin';   // vie.js retire un point de vie
    }
    // L'abeille passe au-dessus : on l'entend (son.js) mais elle ne gêne pas ; elle bourdonne « Bzzz » de près
    if (a.vol && dk < 4 && t > a.finSaut) { a.finSaut = t + 4; kart.evenement ||= a.cri; }
    let bond = 0;
    if (t < a.finSaut) { a.saut += dt; bond = Math.max(0, Math.sin(Math.min(1, a.saut / 0.45) * Math.PI)) * (a.hauteurBond ?? (a.rayon > 0.5 ? 0.35 : 0.4)); }
    a.y = altitude(x, z) + (a.vol ? a.vol + Math.sin(t * 1.3) * 0.6 : 0);
    a.g.position.set(x, a.y + bond, z);
    if (a.ailes) for (const p of a.ailes) p.rotation.z = p.userData.cote * Math.sin(t0 * 60) * 0.7;
    a.g.rotation.y = a.cap;
    a.g.rotation.z = a.dandine ? Math.sin(t * a.pas) * 0.12 * Math.min(1, vitesseNow / a.vitesse) : 0;
    // Pattes : balancement proportionnel à la vitesse ; au trot, les diagonales vont ensemble
    const amp = a.amplitude * Math.min(1, vitesseNow / a.vitesse);
    a.pattes.forEach((p, i) => {
      const phase = a.diagonale ? ((i === 0 || i === 3) ? 0 : Math.PI) : i * Math.PI;
      p.rotation.x = Math.sin(t * a.pas + phase) * amp;
    });
    a.obstacle.x = x; a.obstacle.z = z;
  }
}
