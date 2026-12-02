// Les véhicules au choix : le kart, des tondeuses autoportées et des petits tracteurs (demande de Hugues, 19 nov.
// 2026, « garde les logos »). Pas de modèle gratuit fidèle trouvé en ligne (les modèles John Deere / Kubota sont
// payants ou réservés à l'usage éditorial) : ils sont dessinés ici en formes simples, comme le reste du jeu, et
// les logos sont peints sur le capot (dessin simplifié, pas les fichiers officiels).
// Tous ont la même interface que le kart : .caisse (matériau à la couleur du joueur : combinaison et casquette),
// .roues [{ pivot, axe, avant, rayon }]. Échelle 1 : environ 2 m de long ; le jeu les réduit comme le kart.
import * as THREE from 'three';
import { creerModeleKart } from './kart.js';

export const VEHICULES = {
  kart: { nom: 'Kart' },
  'tondeuse-deere': { nom: 'Tondeuse John Deere', marque: 'deere', forme: 'tondeuse' },
  'tondeuse-kubota': { nom: 'Tondeuse Kubota', marque: 'kubota', forme: 'tondeuse' },
  'tracteur-deere': { nom: 'Tracteur John Deere', marque: 'deere', forme: 'tracteur' },
  'tracteur-kubota': { nom: 'Tracteur Kubota', marque: 'kubota', forme: 'tracteur' },
  // Vieux tracteur Deutz (bleu-vert et gris, sans arceau), plus gros que les autres (Hugues, 19 nov. soir).
  // D'abord pris pour un Ford : c'est un Deutz avec le vieux logo (Hugues, 20 nov.). L'identifiant
  // « tracteur-ford » est gardé pour que les choix enregistrés et les records restent valables.
  'tracteur-ford': { nom: 'Tracteur Deutz', marque: 'deutz', forme: 'tracteur', ancien: true, taille: 1.2 },
};
// Conduite selon le véhicule (Hugues, 19 nov. soir) : tous différents.
//  - tracteurs : plus lourds et plus rapides en pointe, mais accélèrent moins vite ; le vieux Deutz encore plus ;
//  - tondeuses : vives mais légères (on les pousse facilement) ;
//  - à forme égale, Kubota accélère plus mais va moins vite que John Deere ; le kart est au milieu.
// vitesse et acceleration multiplient celles du sol (kart.js) ; masse sert aux chocs entre joueurs (reseau.js) :
// le plus lourd pousse plus et est moins poussé.
// son : hauteur du moteur, du plus petit (aigu) au plus gros (grave) (Hugues, 19 nov. soir)
export const PROFILS = {
  kart: { vitesse: 1, acceleration: 1, masse: 1, son: 1.35 },
  'tondeuse-kubota': { vitesse: 0.86, acceleration: 1.32, masse: 0.75, son: 1.25 },
  'tondeuse-deere': { vitesse: 0.94, acceleration: 1.15, masse: 0.8, son: 1.12 },
  'tracteur-kubota': { vitesse: 1.08, acceleration: 0.8, masse: 1.6, son: 0.94 },
  'tracteur-deere': { vitesse: 1.18, acceleration: 0.62, masse: 1.8, son: 0.84 },
  'tracteur-ford': { vitesse: 1.28, acceleration: 0.45, masse: 2.3, son: 0.74 },
};
export const profilDe = v => PROFILS[vehiculeValide(v)];
export const vehiculeValide = v => Object.hasOwn(VEHICULES, v) ? v : 'kart';

const MARQUES = {
  deere: { corps: 0x367c2b, accent: 0xffde00, jante: 0xffde00, siege: 0x1d1d1f },
  kubota: { corps: 0xe8620f, accent: 0x2a2a2c, jante: 0x9a9a9a, siege: 0x1d1d1f },
  deutz: { corps: 0x1d7a74, accent: 0xc9ccd0, jante: 0xc9ccd0, siege: 0x2a2a2c },   // bleu-vert et gris clair
};

// --- Logos peints (canevas) -------------------------------------------------------------------
const textures = {};
function logo(marque) {
  if (textures[marque]) return textures[marque];
  const c = document.createElement('canvas'); c.width = 512; c.height = 160;
  const g = c.getContext('2d');
  if (marque === 'deere') {
    g.fillStyle = '#367c2b'; g.fillRect(0, 0, 512, 160);
    // cerf bondissant, silhouette simplifiée
    g.fillStyle = '#ffde00'; g.beginPath();
    const p = [[18, 110], [40, 92], [62, 88], [78, 70], [96, 66], [104, 50], [96, 36], [110, 44], [116, 30], [120, 48],
      [126, 40], [124, 58], [138, 64], [132, 72], [116, 74], [104, 86], [96, 104], [112, 128], [100, 130], [84, 108],
      [66, 108], [50, 126], [38, 126], [54, 104], [36, 108]];
    g.moveTo(...p[0]); for (const q of p.slice(1)) g.lineTo(...q); g.closePath(); g.fill();
    g.font = 'bold 62px Arial, sans-serif'; g.textBaseline = 'middle';
    g.fillText('JOHN DEERE', 156, 84, 340);
  } else if (marque === 'deutz') {
    // Vieux logo Deutz (KHD, à partir de 1964) : le « M » de Magirus dont le milieu monte en flèche (le clocher
    // de la cathédrale d'Ulm), en métal clair, puis « DEUTZ » en capitales (dessin simplifié)
    g.fillStyle = '#1d7a74'; g.fillRect(0, 0, 512, 160);
    g.fillStyle = '#e4e6e8'; g.strokeStyle = '#2a2a2c'; g.lineWidth = 3; g.beginPath();
    const p = [[22, 142], [22, 46], [40, 34], [66, 92], [80, 8], [94, 92], [120, 34], [138, 46], [138, 142],
      [116, 142], [116, 82], [100, 118], [60, 118], [44, 82], [44, 142]];
    g.moveTo(...p[0]); for (const q of p.slice(1)) g.lineTo(...q); g.closePath(); g.fill(); g.stroke();
    g.font = 'bold 84px Arial, sans-serif'; g.textBaseline = 'middle';
    g.fillText('DEUTZ', 162, 82, 330);
  } else {
    g.fillStyle = '#e8620f'; g.fillRect(0, 0, 512, 160);
    g.fillStyle = '#ffffff'; g.font = 'italic bold 96px Arial, sans-serif'; g.textBaseline = 'middle'; g.textAlign = 'center';
    g.fillText('KUBOTA', 256, 84, 470);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return (textures[marque] = t);
}

export function creerVehicule(type = 'kart', couleur = 0xd23a2a) {
  const def = VEHICULES[vehiculeValide(type)];
  if (!def.marque) {
    const k = creerModeleKart(couleur);
    for (const r of k.roues) r.rayon = 0.24;
    return k;
  }
  const M = MARQUES[def.marque];
  // Un véhicule plus gros (taille) : dessiné dans un groupe agrandi ; le jeu règle l'échelle du groupe extérieur
  const dehors = new THREE.Group(), v = new THREE.Group();
  dehors.add(v); v.scale.setScalar(def.taille || 1);
  const mat = (color, r = 0.6, m = 0.1) => new THREE.MeshStandardMaterial({ color, roughness: r, metalness: m });
  const corps = mat(M.corps, 0.4, 0.15), accent = mat(M.accent), noir = mat(0x1d1d1f, 0.85), siege = mat(M.siege, 0.7);
  const jante = mat(M.jante, 0.5, 0.2), peau = mat(0xe0b48f, 0.8), caisse = mat(couleur, 0.6);
  const matLogo = new THREE.MeshStandardMaterial({ map: logo(def.marque), roughness: 0.5 });
  const boite = (w, h, l, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), m); o.position.set(x, y, z); o.castShadow = true; v.add(o); return o; };
  const plaqueLogo = (w, h, x, y, z, ry) => {
    const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), matLogo); o.position.set(x, y, z); o.rotation.y = ry; v.add(o); return o;
  };
  v.roues = [];
  const roue = (r, larg, x, y, z, avant) => {
    const pivot = new THREE.Group(); pivot.position.set(x, y, z); v.add(pivot);
    const axe = new THREE.Group(); pivot.add(axe);
    const pneu = new THREE.Mesh(new THREE.CylinderGeometry(r, r, larg, 16), noir); pneu.rotation.z = Math.PI / 2; pneu.castShadow = true;
    const j = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.55, r * 0.55, larg + 0.02, 10), jante); j.rotation.z = Math.PI / 2;
    axe.add(pneu, j);
    v.roues.push({ pivot, axe, avant, rayon: r });
  };
  // Le conducteur : combinaison et casquette à la couleur du joueur
  const pilote = (y, z) => {
    boite(0.48, 0.5, 0.32, caisse, 0, y + 0.25, z);
    const tete = new THREE.Mesh(new THREE.SphereGeometry(0.19, 12, 10), peau); tete.position.set(0, y + 0.66, z); v.add(tete);
    const cas = new THREE.Mesh(new THREE.SphereGeometry(0.21, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), caisse); cas.position.set(0, y + 0.7, z); v.add(cas);
    boite(0.3, 0.03, 0.18, caisse, 0, y + 0.71, z + 0.18);              // visière
  };

  if (def.forme === 'tondeuse') {
    boite(1.35, 0.12, 0.85, noir, 0, 0.16, 0.05);                        // plateau de coupe
    boite(0.86, 0.36, 0.78, corps, 0, 0.52, 0.62);                       // capot
    boite(0.88, 0.06, 0.8, corps, 0, 0.72, 0.6).rotation.x = -0.12;      // dessus du capot
    boite(0.6, 0.12, 0.05, accent, 0, 0.5, 1.02);                        // calandre
    boite(1.0, 0.3, 0.95, corps, 0, 0.48, -0.42);                        // arrière
    boite(1.14, 0.08, 0.5, corps, 0, 0.66, -0.55);                       // garde-boue
    boite(0.55, 0.12, 0.45, siege, 0, 0.7, -0.4);                        // siège
    boite(0.55, 0.45, 0.1, siege, 0, 0.95, -0.62);                       // dossier
    const volant = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.03, 6, 16), noir); volant.position.set(0, 1.0, 0.2); volant.rotation.x = -1.0; v.add(volant);
    boite(0.04, 0.4, 0.04, noir, 0, 0.82, 0.28).rotation.x = -0.5;       // colonne
    plaqueLogo(0.7, 0.22, 0.435, 0.52, 0.62, Math.PI / 2);
    plaqueLogo(0.7, 0.22, -0.435, 0.52, 0.62, -Math.PI / 2);
    pilote(0.72, -0.35);
    roue(0.17, 0.14, -0.42, 0.17, 0.72, true); roue(0.17, 0.14, 0.42, 0.17, 0.72, true);
    roue(0.28, 0.22, -0.56, 0.28, -0.5, false); roue(0.28, 0.22, 0.56, 0.28, -0.5, false);
  } else {
    boite(0.56, 0.5, 1.15, corps, 0, 0.78, 0.5);                         // capot
    boite(0.5, 0.12, 0.05, accent, 0, 0.72, 1.08);                       // calandre
    boite(0.4, 0.2, 1.2, noir, 0, 0.45, 0.45);                           // châssis
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.5, 8), noir); pot.position.set(0.2, 1.25, 0.75); v.add(pot);
    boite(0.8, 0.35, 0.7, corps, 0, 0.75, -0.45);                        // carter arrière
    for (const s of [-1, 1]) boite(0.26, 0.08, 0.95, corps, s * 0.6, 1.1, -0.48);   // ailes des grandes roues
    boite(0.5, 0.12, 0.42, siege, 0, 1.0, -0.45);                        // siège
    boite(0.5, 0.4, 0.1, siege, 0, 1.22, -0.68);                         // dossier
    if (def.ancien) {
      // Années 60 : pas d'arceau ; grosse calandre grise, phares ronds de part et d'autre, capot gris dessous
      boite(0.6, 0.55, 0.08, accent, 0, 0.78, 1.1);
      for (const s of [-1, 1]) { const ph = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.06, 12), mat(0xfff6d0, 0.3)); ph.rotation.x = Math.PI / 2; ph.position.set(s * 0.22, 0.9, 1.15); v.add(ph); }
      boite(0.58, 0.14, 1.1, accent, 0, 0.55, 0.5);
    } else {
      for (const [x, z] of [[-0.42, -0.85], [0.42, -0.85]]) boite(0.06, 1.25, 0.06, noir, x, 1.55, z);  // arceau
      boite(0.9, 0.06, 0.12, noir, 0, 2.17, -0.85);
    }
    const volant = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.03, 6, 16), noir); volant.position.set(0, 1.3, -0.08); volant.rotation.x = -0.9; v.add(volant);
    plaqueLogo(0.9, 0.28, 0.285, 0.85, 0.5, Math.PI / 2);
    plaqueLogo(0.9, 0.28, -0.285, 0.85, 0.5, -Math.PI / 2);
    pilote(1.02, -0.42);
    roue(0.3, 0.2, -0.52, 0.3, 0.75, true); roue(0.3, 0.2, 0.52, 0.3, 0.75, true);
    roue(0.52, 0.36, -0.62, 0.52, -0.48, false); roue(0.52, 0.36, 0.62, 0.52, -0.48, false);
  }
  // Le rayon sert à faire tourner les roues à la bonne vitesse : il grandit avec le véhicule
  for (const r of v.roues) r.rayon *= def.taille || 1;
  dehors.roues = v.roues; dehors.caisse = caisse;
  return dehors;
}
