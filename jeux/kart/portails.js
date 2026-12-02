// Portails : des anneaux lumineux qui téléportent le kart.
//  - Les deux bouts de la route (le village au sud, le bout au nord-ouest de la carte) sont reliés entre eux.
//  - Les portails des bâtiments (porche des écuries, auvent de la Dépendance-caves, perron du château,
//    porte de la chapelle, chenil) envoient vers un autre portail tiré au hasard.
//  - Tomber dans l'eau envoie aussi vers un portail au hasard (voir kart.js).
// Positions relevées sur les modèles Blender chargés dans le jeu (19 nov. 2026) : porte, perron ou auvent,
// puis 1,5 à 2 m devant la façade, là où le kart peut aller (les bâtiments sont des obstacles).
import * as THREE from 'three';
import { altitude } from './monde.js';

const D = window.RENAUDIERE;

// Portails devant une façade : (x, z) de l'anneau, normale sortante (nx, nz), rayon de déclenchement r.
// L'arrivée se fait à « recul » m devant l'anneau, tournée vers l'extérieur.
const BATIMENTS = [
  { nom: 'Écuries', x: 24.6, z: -49.4, nx: -1, nz: 0, r: 1.8 },             // grand porche au milieu de la façade ouest
  // auvent est de la Dépendance-caves, ouvert au sud ; on ressort tourné vers le passage entre les murets de la cour (x ≈ 21, z ≈ -72)
  { nom: 'Auvent de la Basse Cour', x: 27.2, z: -85.6, nx: 0.36, nz: 0.93, r: 2, vise: [21, -71] },
  { nom: 'Perron du château', x: 1.3, z: -7.4, nx: -0.14, nz: -0.99, r: 2.1 },  // perron de la porte nord
  { nom: 'Chapelle', x: -58.1, z: -6.1, nx: 0.46, nz: -0.89, r: 2 },        // portail d'entrée
  { nom: 'Chenil', x: -72.7, z: -60.4, nx: 0, nz: -1, r: 1.6 },              // porte, dans le parc grillagé (côté nord)
  // Bout est de l'allée des arcades du jardin (x 61 → 96, entre deux petites haies) ; on ressort en repartant dans
  // l'allée vers l'ouest (Hugues, 19 nov. soir)
  { nom: 'Arcades du jardin', x: 96.6, z: -22.6, nx: -0.997, nz: 0.076, r: 1.8 },
];

// Point et direction à la distance s le long d'une ligne (points [[x, z], ...])
function lelong(points, s) {
  for (let i = 0; i + 1 < points.length; i++) {
    const [ax, az] = points[i], [bx, bz] = points[i + 1], l = Math.hypot(bx - ax, bz - az);
    if (s <= l || i + 2 === points.length) {
      const t = l ? Math.min(1, s / l) : 0;
      return { x: ax + (bx - ax) * t, z: az + (bz - az) * t, dx: (bx - ax) / (l || 1), dz: (bz - az) / (l || 1) };
    }
    s -= l;
  }
}
// Le bout de route le plus proche d'un point, et la route vue depuis ce bout (points dans le sens bout -> intérieur).
// Une route est faite de plusieurs tronçons : on enchaîne ceux qui se touchent, sur 60 m au moins.
function boutDeRoute(px, pz) {
  const sens = r => [r.points, [...r.points].reverse()];
  let meilleur = null;
  for (const r of D.routes || []) for (const pts of sens(r)) {
    const d = Math.hypot(pts[0][0] - px, pts[0][1] - pz);
    if (!meilleur || d < meilleur.d) meilleur = { d, pts, r };
  }
  if (!meilleur || meilleur.d > 30) return null;
  let pts = [...meilleur.pts], utilises = new Set([meilleur.r]);
  const longueur = () => pts.reduce((s, p, i) => i ? s + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0, 0);
  while (longueur() < 60) {
    const [fx, fz] = pts[pts.length - 1];
    const suite = (D.routes || []).filter(r => !utilises.has(r)).flatMap(r => sens(r).map(p => ({ r, p })))
      .find(({ p }) => Math.hypot(p[0][0] - fx, p[0][1] - fz) < 1);
    if (!suite) break;
    utilises.add(suite.r); pts = pts.concat(suite.p.slice(1));
  }
  return pts;
}

export const portails = [];

export function construirePortails(scene) {
  for (const b of BATIMENTS) {
    const n = Math.hypot(b.nx, b.nz), nx = b.nx / n, nz = b.nz / n;
    portails.push({
      nom: b.nom, x: b.x, z: b.z, r: b.r, rayonAnneau: 1.5, batiment: true,
      cap: Math.atan2(nx, nz),
      arrivee: { x: b.x + nx * 4.5, z: b.z + nz * 4.5,
        cap: b.vise ? Math.atan2(b.vise[0] - (b.x + nx * 4.5), b.vise[1] - (b.z + nz * 4.5)) : Math.atan2(nx, nz) },
    });
  }
  // Les deux bouts de la route goudronnée, reliés entre eux
  const village = boutDeRoute(-223, 437), nord = boutDeRoute(-324, -242);
  if (village && nord) {
    const bout = (pts, nom) => {
      const a = lelong(pts, 7), b = lelong(pts, 26);
      return { nom, x: a.x, z: a.z, r: 6, rayonAnneau: 3.4, cap: Math.atan2(a.dx, a.dz),
        arrivee: { x: b.x, z: b.z, cap: Math.atan2(b.dx, b.dz) } };
    };
    const pv = bout(village, 'Bout de la route (village)'), pn = bout(nord, 'Bout de la route (nord)');
    pv.vers = pn; pn.vers = pv;
    portails.push(pv, pn);
  }

  // Dessin : un voile en spirale qui tourne (sans l'anneau violet autour : retiré à la demande de Hugues, 19 nov.)
  const spirale = textureSpirale();
  for (const p of portails) {
    const g = new THREE.Group();
    const R = p.rayonAnneau;
    const voile = new THREE.Mesh(new THREE.CircleGeometry(R * 0.97, 40),
      new THREE.MeshBasicMaterial({ map: spirale, transparent: true, opacity: 0.75, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
    g.add(voile);
    g.position.set(p.x, altitude(p.x, p.z) + R + 0.1, p.z);
    g.rotation.y = p.cap;
    scene.add(g);
    p.dessin = { groupe: g, voile };
  }
}

// Les portails des bâtiments sont éteints pendant une course en direct (le porche des écuries est sur la ligne
// de départ) ; ceux de la route restent actifs.
export function majPortails(temps, actifs) {
  for (const p of portails) {
    const on = actifs || !p.batiment;
    p.dessin.voile.rotation.z = -temps * 2.2;
    p.dessin.voile.material.opacity = on ? 0.6 + 0.2 * Math.sin(temps * 3) : 0.12;  }
}

// Le portail dans lequel entre le kart (ou null)
export function portailTouche(x, z, actifs) {
  for (const p of portails) {
    if (!actifs && p.batiment) continue;
    if (Math.hypot(x - p.x, z - p.z) < p.r) return p;
  }
  return null;
}

// Destination : l'autre bout pour la route, sinon un portail au hasard (autre que celui de départ)
export function destination(depuis) {
  if (depuis?.vers) return depuis.vers;
  const choix = portails.filter(p => p !== depuis);
  return choix[Math.floor(Math.random() * choix.length)];
}

// Spirale lumineuse violette à 4 bras (le voile du portail tourne : voir majPortails, rotation.z)
function textureSpirale() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'), m = 128;
  // Fond : cœur blanc lumineux, halo violet vif, bord violet foncé qui s'efface
  const fond = g.createRadialGradient(m, m, 4, m, m, m);
  fond.addColorStop(0, 'rgba(255,255,255,0.98)');
  fond.addColorStop(0.35, 'rgba(216,180,255,0.85)');
  fond.addColorStop(0.7, 'rgba(150,80,255,0.45)');
  fond.addColorStop(1, 'rgba(80,30,190,0.05)');
  g.fillStyle = fond; g.fillRect(0, 0, 256, 256);
  // 4 bras en spirale, chacun tracé deux fois : halo large translucide + trait fin lumineux
  for (let bras = 0; bras < 4; bras++) {
    for (const [lw, style] of [[11, 'rgba(150,80,255,0.35)'], [4.5, 'rgba(255,255,255,0.9)']]) {
      g.strokeStyle = style; g.lineWidth = lw; g.lineCap = 'round';
      g.beginPath();
      for (let t = 0; t < 1; t += 0.015) {
        const a = bras * 2 * Math.PI / 4 + t * 6.5, r = t * 122;
        const x = m + Math.cos(a) * r, y = m + Math.sin(a) * r;
        t ? g.lineTo(x, y) : g.moveTo(x, y);
      }
      g.stroke();
    }
  }
  // Point central très lumineux
  const coeur = g.createRadialGradient(m, m, 0, m, m, 16);
  coeur.addColorStop(0, 'rgba(255,255,255,1)'); coeur.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = coeur; g.beginPath(); g.arc(m, m, 16, 0, Math.PI * 2); g.fill();
  // Petites étincelles entre les bras
  g.fillStyle = 'rgba(255,255,255,0.8)';
  for (let i = 0; i < 8; i++) {
    const a = i * Math.PI / 4 + 0.4, r = 40 + (i % 3) * 26;
    g.beginPath(); g.arc(m + Math.cos(a) * r, m + Math.sin(a) * r, 1.8, 0, Math.PI * 2); g.fill();
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
