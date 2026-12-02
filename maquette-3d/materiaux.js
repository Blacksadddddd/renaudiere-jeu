// Textures dessinées par le code : aucun fichier image à télécharger ni à gérer.
import * as THREE from 'three';

function toile(taille, dessin) {
  const c = document.createElement('canvas'); c.width = c.height = taille;
  dessin(c.getContext('2d'), taille);
  return c;
}
function texture(c, parMetre, srgb = true) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(parMetre, parMetre);
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
let graine = 1;
const hasard = () => { graine = (graine * 16807) % 2147483647; return graine / 2147483647; };

function taches(g, t, n, couleurs, rmin, rmax) {
  for (let i = 0; i < n; i++) {
    g.fillStyle = couleurs[Math.floor(hasard() * couleurs.length)];
    g.beginPath();
    g.arc(hasard() * t, hasard() * t, rmin + hasard() * (rmax - rmin), 0, 7);
    g.fill();
  }
}

export function creerMateriaux() {
  // Grès roussard sarthois : ocre chaud ferrugineux, inclusions minérales et grains de quartz
  const pierre = toile(512, (g, t) => {
    g.fillStyle = '#bfa175'; g.fillRect(0, 0, t, t);
    taches(g, t, 1200, ['#a8845233', '#c9aa7c33', '#966d3a33', '#d6be9630', '#aa7e4833'], 4, 24);
    // Veines et encroûtements ferrugineux roux caractéristiques du grès roussard
    taches(g, t, 120, ['#823e1c40', '#9c502636', '#6e301236', '#ba643030'], 6, 28);
    // Grains de quartz et points clairs
    taches(g, t, 800, ['#eee5d344', '#f5ebd955'], 1, 3);
    g.strokeStyle = '#7c654818'; g.lineWidth = 1.2;
    for (let y = 0; y < t; y += 43) {
      g.beginPath(); g.moveTo(0, y); g.lineTo(t, y); g.stroke();
      for (let x = (y / 43) % 2 ? 0 : 42; x < t; x += 85) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 43); g.stroke(); }
    }
  });

  // Brique flammée traditionnelle cuite au bois : nuances rouge garance, têtes sombres au coup de feu
  const brique = toile(256, (g, t) => {
    g.fillStyle = '#ded5be'; g.fillRect(0, 0, t, t); // mortier de chaux sableux
    for (let r = 0; r < 16; r++) for (let c = -1; c < 8; c++) {
      const h_alea = hasard();
      let col;
      if (h_alea < 0.22) {
        // Tête de brique flammée / violacée sombre au coup de feu
        col = `rgb(${80 + Math.floor(hasard() * 25)}, ${36 + Math.floor(hasard() * 15)}, ${30 + Math.floor(hasard() * 14)})`;
      } else if (h_alea < 0.65) {
        // Brique rouge garance chaude
        col = `rgb(${148 + Math.floor(hasard() * 30)}, ${52 + Math.floor(hasard() * 22)}, ${36 + Math.floor(hasard() * 16)})`;
      } else {
        // Brique ocre-rouge cuite
        col = `rgb(${172 + Math.floor(hasard() * 32)}, ${74 + Math.floor(hasard() * 24)}, ${44 + Math.floor(hasard() * 18)})`;
      }
      g.fillStyle = col;
      const bx = c * 36 + (r % 2 ? 18 : 0) + 1, by = r * 16 + 1;
      g.fillRect(bx, by, 34, 14);
      // Subtil grain de terre cuite
      g.fillStyle = '#ffffff12';
      g.fillRect(bx + Math.floor(hasard() * 20), by + 1, 8, 3);
    }
  });

  // Ardoises d'Angers-Trélazé clivées : bleu-gris profond avec clivage satiné
  const ardoise = toile(512, (g, t) => {
    g.fillStyle = '#393f48'; g.fillRect(0, 0, t, t);
    for (let r = 0; r < 26; r++) for (let c = -1; c < 22; c++) {
      const v = 62 + Math.floor(hasard() * 24);
      g.fillStyle = `rgb(${v}, ${v + 6}, ${v + 15})`;
      const ax = c * 24 + (r % 2 ? 12 : 0) + 0.5, ay = r * 20 + 0.5;
      g.fillRect(ax, ay, 23, 19);
      // Fines stries de clivage ardoisier horizontal
      g.fillStyle = '#ffffff10';
      g.fillRect(ax + 2, ay + 4, 19, 1.2);
      g.fillStyle = '#00000014';
      g.fillRect(ax, ay + 17, 23, 2);
    }
  });
  const tuile = toile(256, (g, t) => {
    g.fillStyle = '#6f4436'; g.fillRect(0, 0, t, t);
    for (let r = 0; r < 12; r++) for (let c = -1; c < 13; c++) {
      const v = 110 + Math.floor(hasard() * 50);
      g.fillStyle = `rgb(${v + 30},${v * 0.62},${v * 0.48})`;
      g.fillRect(c * 21 + (r % 2 ? 10 : 0), r * 21.4, 20, 20);
    }
  });
  const details = toile(512, (g, t) => {
    g.fillStyle = '#808080'; g.fillRect(0, 0, t, t);
    taches(g, t, 5000, ['#ffffff30', '#00000030', '#ffffff18', '#00000018'], 1, 7);
    taches(g, t, 300, ['#ffffff18', '#00000020'], 15, 45);
  });
  const feuilles = toile(256, (g, t) => {
    g.clearRect(0, 0, t, t);
    for (let i = 0; i < 210; i++) {
      const x = 16 + hasard() * (t - 32), y = 16 + hasard() * (t - 32), v = 140 + Math.floor(hasard() * 115);
      g.fillStyle = `rgb(${v},${v},${v})`;
      g.save(); g.translate(x, y); g.rotate(hasard() * 7);
      g.beginPath(); g.ellipse(0, 0, 13 * (0.5 + hasard() * 0.6), 6, 0, 0, 7); g.fill();
      g.restore();
    }
  });

  // Fenêtre : cadre blanc, deux vantaux, imposte en haut, petits carreaux
  const carreaux = (g, x, y, l, h, cols, rangs) => {
    g.fillStyle = '#26323b'; g.fillRect(x, y, l, h);
    g.fillStyle = '#3a4a55'; g.fillRect(x, y, l, h * 0.45);
    g.strokeStyle = '#eef0ea'; g.lineWidth = 3;
    for (let c = 1; c < cols; c++) { g.beginPath(); g.moveTo(x + l * c / cols, y); g.lineTo(x + l * c / cols, y + h); g.stroke(); }
    for (let r = 1; r < rangs; r++) { g.beginPath(); g.moveTo(x, y + h * r / rangs); g.lineTo(x + l, y + h * r / rangs); g.stroke(); }
  };
  // Fenêtre double : meneau et traverse en pierre, cadres blancs, petits carreaux dessous
  const fenetre = toile(256, (g, t) => {
    g.fillStyle = '#a79e8c'; g.fillRect(0, 0, t, t);
    [[8, 8, 110, 62, 2, 2], [138, 8, 110, 62, 2, 2], [8, 84, 110, 164, 2, 4], [138, 84, 110, 164, 2, 4]].forEach(([x, y, l, h, c, r]) => {
      g.fillStyle = '#eef0ea'; g.fillRect(x, y, l, h);
      carreaux(g, x + 6, y + 6, l - 12, h - 12, c, r);
    });
  });
  const fenetreEtroite = toile(128, (g, t) => {
    g.fillStyle = '#eef0ea'; g.fillRect(0, 0, t, t);
    carreaux(g, 10, 8, t - 20, t - 16, 2, 5);
  });
  // Allège de la porte : arcades gothiques, et le blason au centre
  const decorPorte = toile(256, (g, t) => {
    g.fillStyle = '#a79e8c'; g.fillRect(0, 0, t, t);
    taches(g, t, 90, ['#9a917f55', '#b5ad9a55', '#8e866f44'], 3, 14);
    g.strokeStyle = '#6f685a'; g.lineWidth = 7;
    [[42, 74], [214, 74]].forEach(([x]) => {
      [-28, 28].forEach(d0 => { g.beginPath(); g.moveTo(x + d0 - 20, 210); g.lineTo(x + d0 - 20, 110); g.quadraticCurveTo(x + d0, 60, x + d0 + 20, 110); g.lineTo(x + d0 + 20, 210); g.stroke(); });
    });
    g.fillStyle = '#c0b8a6'; g.strokeStyle = '#6f685a'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(98, 84); g.lineTo(158, 84); g.lineTo(158, 150); g.quadraticCurveTo(128, 196, 98, 150); g.closePath(); g.fill(); g.stroke();
  });
  const porte = toile(256, (g, t) => {
    g.fillStyle = '#eef0ea'; g.fillRect(0, 0, t, t);
    g.fillStyle = '#26323b'; g.beginPath(); g.arc(128, 70, 110, Math.PI, 0); g.fill();
    g.strokeStyle = '#eef0ea'; g.lineWidth = 4;
    for (let a = 0; a < 5; a++) { const k = Math.PI * (a + 1) / 6; g.beginPath(); g.moveTo(128, 70); g.lineTo(128 - Math.cos(k) * 110, 70 - Math.sin(k) * 110); g.stroke(); }
    [14, 134].forEach(x => { carreaux(g, x, 80, 108, 118, 3, 5); });
    g.strokeStyle = '#c8cbc4'; g.lineWidth = 3;
    [14, 134].forEach(x => { g.strokeRect(x, 204, 108, 42); g.beginPath(); g.moveTo(x, 204); g.lineTo(x + 108, 246); g.moveTo(x + 108, 204); g.lineTo(x, 246); g.stroke(); });
  });
  const gravier = toile(512, (g, t) => {
    g.fillStyle = '#c4beb2'; g.fillRect(0, 0, t, t);
    taches(g, t, 9000, ['#d6d1c6', '#aaa498', '#bdb7ab', '#e0dcd2', '#9a9488'], 1, 3.2);
  });

  // Écuries : parement / enduit rouge au sable ferrugineux, sec et mat (façades sur cour, pavillon, tourelle)
  const ecuriesParement = toile(256, (g, t) => {
    g.fillStyle = '#73493e'; g.fillRect(0, 0, t, t);
    taches(g, t, 900, ['#663f3536', '#80554836', '#59352c2e', '#8c615328'], 1, 6);
    taches(g, t, 500, ['#4f312822', '#9e7a671c'], 1, 3);
  });

  // Écuries : moellons de grès roussard et mortier de chaux (pignons, côté potager)
  const ecuriesRoussard = toile(256, (g, t) => {
    g.fillStyle = '#7d5a4b'; g.fillRect(0, 0, t, t);
    taches(g, t, 240, ['#8a675744', '#6d4b3d44', '#9e7d6936'], 2, 10);
    for (let r = 0; r < 16; r++) {
      let x = (r % 2) * -12;
      const y = r * 16;
      while (x < t) {
        const w = 15 + Math.floor(hasard() * 18);
        const h = 9 + Math.floor(hasard() * 4);
        const c = hasard();
        g.fillStyle = c < 0.35 ? '#52362a' : c < 0.7 ? '#664536' : '#785443';
        g.fillRect(x + 1.5, y + 1.5, w - 2.5, h);
        x += w;
      }
    }
    taches(g, t, 180, ['#8a675736', '#b0947c24'], 2, 7);
  });

  // Maison du jardinier : enduit ocre-sable chaud
  const ecuriesEnduitJard = toile(256, (g, t) => {
    g.fillStyle = '#b6986a'; g.fillRect(0, 0, t, t);
    taches(g, t, 700, ['#a4865838', '#c8ab7d38', '#91744930', '#d4bb9128'], 2, 14);
  });

  // Basse Cour : enduit ocre-pêche chaud, tuffeau crème, roussard brun-gris sombre, tuiles plates anciennes moussues
  const bcEnduit = toile(256, (g, t) => {
    g.fillStyle = '#cfa372'; g.fillRect(0, 0, t, t);
    taches(g, t, 800, ['#c0926036', '#dcb28236', '#b3855428', '#e3bd9024'], 1, 7);
  });
  const bcPierre = toile(256, (g, t) => {
    g.fillStyle = '#d6ceb8'; g.fillRect(0, 0, t, t);
    taches(g, t, 500, ['#c7bea638', '#e3dcc938', '#b8af9828'], 1, 6);
  });
  const bcRoussard = toile(256, (g, t) => {
    g.fillStyle = '#8b7a66'; g.fillRect(0, 0, t, t);
    for (let r = 0; r < 14; r++) {
      let x = (r % 2) * -14;
      const y = r * 18.3;
      while (x < t) {
        const w = 18 + Math.floor(hasard() * 24);
        const h = 11 + Math.floor(hasard() * 5);
        const c = hasard();
        g.fillStyle = c < 0.35 ? '#46362b' : c < 0.7 ? '#5c4738' : '#705846';
        g.fillRect(x + 2, y + 2, w - 3, h);
        x += w;
      }
    }
    taches(g, t, 160, ['#6b564430', '#a6988228'], 2, 6);
  });
  const bcTuile = toile(256, (g, t) => {
    g.fillStyle = '#472c21'; g.fillRect(0, 0, t, t);
    for (let r = 0; r < 22; r++) for (let c = -1; c < 18; c++) {
      const a = hasard();
      if (a < 0.25) g.fillStyle = '#5c5832';
      else if (a < 0.6) g.fillStyle = '#6b3b2a';
      else g.fillStyle = '#543426';
      g.fillRect(c * 15 + (r % 2 ? 7 : 0) + 0.5, r * 11.6 + 0.5, 14, 10.6);
    }
  });

  const chapEnduit = toile(256, (g, t) => {
    g.fillStyle = '#d4b98d'; g.fillRect(0, 0, 256, 256);
    taches(g, 256, 110, 4, 12, '#cbb082', 0.25);
    taches(g, 256, 70, 3, 9, '#b89d72', 0.18);
    taches(g, 256, 45, 2, 6, '#e0caa0', 0.16);
    for (let i = 0; i < 650; i++) {
      g.fillStyle = Math.random() > 0.5 ? 'rgba(95, 78, 52, 0.08)' : 'rgba(245, 232, 205, 0.08)';
      g.fillRect(Math.random() * 256, Math.random() * 256, 2, 2);
    }
  });

  const chapPierre = toile(256, (g, t) => {
    g.fillStyle = '#b8b2a2'; g.fillRect(0, 0, 256, 256);
    taches(g, 256, 95, 3, 10, '#a39d8e', 0.28);
    taches(g, 256, 60, 2, 7, '#8f8878', 0.22);
    taches(g, 256, 40, 2, 5, '#ccc7b8', 0.18);
    for (let y = 0; y < 256; y += 32) {
      g.fillStyle = 'rgba(75, 70, 60, 0.16)';
      g.fillRect(0, y, 256, 1.5);
      const dec = (Math.floor(y / 32) % 2) * 32;
      for (let x = dec; x < 256; x += 64) {
        g.fillRect(x, y, 1.5, 32);
      }
    }
  });

  // Murs d'enceinte : moellons de pays (gris-brun, beige-ocre, mortier sable-gris) d'après les photos (Maison de la Grille, potager, douve)
  const murEnceinte = toile(512, (g, t) => {
    g.fillStyle = '#8b8170'; g.fillRect(0, 0, t, t);
    taches(g, t, 4500, ['#ffffff14', '#00000018', '#5e554822'], 2, 10);
    const rangs = 14, hR = t / rangs;
    const teintes = ['#786d5c', '#887b68', '#685e50', '#948774', '#5b5245', '#827158', '#6f6659'];
    for (let r = 0; r < rangs; r++) {
      let x = (r % 2) * 18 - 10;
      while (x < t) {
        const w = 22 + Math.floor(hasard() * 34), h = hR * (0.68 + hasard() * 0.24);
        const y = r * hR + (hR - h) * 0.5 + (hasard() - 0.5) * 3;
        g.fillStyle = teintes[Math.floor(hasard() * teintes.length)];
        g.beginPath();
        g.roundRect(x + 2, y + 1.5, w - 4, h - 2, 3);
        g.fill();
        g.fillStyle = 'rgba(255,250,240,0.08)';
        g.fillRect(x + 4, y + 2.5, w - 8, 2);
        g.fillStyle = 'rgba(30,26,20,0.16)';
        g.fillRect(x + 4, y + h - 3, w - 8, 2);
        x += w;
      }
    }
    taches(g, t, 420, ['#434a3426', '#2e2a2322', '#a89f8e1c'], 8, 28);
  });

  const M = (map, o = {}) => new THREE.MeshStandardMaterial({ map, roughness: 0.88, ...o });
  return {
    pierre: M(texture(pierre, 1 / 3.2), { color: 0xe8dcce, roughness: 0.88, envMapIntensity: 0.45 }),
    murEnceinte: M(texture(murEnceinte, 1 / 2.8), { roughness: 0.92, envMapIntensity: 0.35 }),
    brique: M(texture(brique, 1 / 1.3), { roughness: 0.82, envMapIntensity: 0.4 }),
    ardoise: M(texture(ardoise, 1 / 2.6), { roughness: 0.58, side: THREE.DoubleSide, color: 0xb0b6bf, envMapIntensity: 0.85 }),
    tuile: M(texture(tuile, 1 / 2.4), { roughness: 0.88, side: THREE.DoubleSide }),
    zinc: new THREE.MeshStandardMaterial({ color: 0x767d87, roughness: 0.42, metalness: 0.55, envMapIntensity: 1.2 }),
    encadrement: new THREE.MeshStandardMaterial({ color: 0xbeaf99, roughness: 0.95, envMapIntensity: 0.45 }),
    marche: new THREE.MeshStandardMaterial({ color: 0x8a8479, roughness: 0.96 }),
    fenetre: new THREE.MeshStandardMaterial({ map: texture(fenetre, 1), roughness: 0.2, metalness: 0.15, envMapIntensity: 1.6 }),
    fenetreEtroite: new THREE.MeshStandardMaterial({ map: texture(fenetreEtroite, 1), roughness: 0.2, metalness: 0.15, envMapIntensity: 1.6 }),
    decorPorte: new THREE.MeshStandardMaterial({ map: texture(decorPorte, 1), color: 0xe6e0d4, roughness: 0.92, envMapIntensity: 0.45 }),
    chaine: new THREE.MeshStandardMaterial({ color: 0xbcae97, roughness: 0.95, envMapIntensity: 0.45 }),
    porte: new THREE.MeshStandardMaterial({ map: texture(porte, 1), roughness: 0.4 }),
    gravier: texture(gravier, 1),
    vitre: new THREE.MeshStandardMaterial({ color: 0x1c2b38, roughness: 0.08, metalness: 0.12, envMapIntensity: 2.2 }),
    detailsSol: texture(details, 1, false),
    feuilles: texture(feuilles, 1),
    ecuriesParement: M(texture(ecuriesParement, 1 / 1.4), { roughness: 0.90, envMapIntensity: 0.35 }),
    ecuriesRoussard: M(texture(ecuriesRoussard, 1 / 1.8), { roughness: 0.92, envMapIntensity: 0.38 }),
    ecuriesEnduitJard: M(texture(ecuriesEnduitJard, 1 / 2.4), { roughness: 0.85, envMapIntensity: 0.45 }),
    bcEnduit: M(texture(bcEnduit, 1 / 2.0), { roughness: 0.88, envMapIntensity: 0.4 }),
    bcPierre: M(texture(bcPierre, 1 / 1.8), { roughness: 0.84, envMapIntensity: 0.45 }),
    bcRoussard: M(texture(bcRoussard, 1 / 1.6), { roughness: 0.92, envMapIntensity: 0.38 }),
    bcTuile: M(texture(bcTuile, 1 / 1.6), { roughness: 0.88, side: THREE.DoubleSide, envMapIntensity: 0.4 }),
    chapEnduit: M(texture(chapEnduit, 1 / 2.2), { roughness: 0.90, envMapIntensity: 0.38 }),
    chapPierre: M(texture(chapPierre, 1 / 1.6), { roughness: 0.85, envMapIntensity: 0.42 })
  };
}
