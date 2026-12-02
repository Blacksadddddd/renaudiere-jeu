// La Renaudière en 3D : terrain, château, bâtiments, arbres, eau, herbe et promenade.
// Toutes les positions viennent de donnees.js (voir outils/preparer_donnees.py).
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { creerMateriaux } from './materiaux.js';
import { construireChateau } from './chateau.js';

const D = window.RENAUDIERE, T = D.terrain;
const tactile = matchMedia('(pointer: coarse)').matches || Math.min(innerWidth, innerHeight) < 600;
const ombres = !tactile;
const HERBES = tactile ? 12000 : 68000, QUADS_ARBRE = tactile ? 20 : 110;

const scene = new THREE.Scene();
const BRUME = 0xcfe0ea;
scene.fog = new THREE.Fog(BRUME, 260, 1250);
const camera = new THREE.PerspectiveCamera(58, innerWidth / innerHeight, 0.25, 2500);
const renderer = new THREE.WebGLRenderer({ antialias: !tactile });
renderer.setPixelRatio(Math.min(devicePixelRatio, tactile ? 1.5 : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.65;
renderer.shadowMap.enabled = ombres;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.prepend(renderer.domElement);
const mat = creerMateriaux();

// --- Ciel et lumière : le soleil vient du sud-ouest, l'après-midi ------------------------
const dirSoleil = new THREE.Vector3(-0.55, 0.62, 0.56).normalize();
const ciel = new Sky();
ciel.scale.setScalar(5000);
Object.assign(ciel.material.uniforms.turbidity, { value: 2.4 });
Object.assign(ciel.material.uniforms.rayleigh, { value: 1.5 });
ciel.material.uniforms.mieCoefficient.value = 0.004;
ciel.material.uniforms.mieDirectionalG.value = 0.8;
ciel.material.uniforms.sunPosition.value.copy(dirSoleil);
scene.add(ciel);
const pmrem = new THREE.PMREMGenerator(renderer);
const sceneCiel = new THREE.Scene(); const cielEnv = ciel.clone(); sceneCiel.add(cielEnv);
scene.environment = pmrem.fromScene(sceneCiel, 0.02).texture;
const hemi = new THREE.HemisphereLight(0xcfe3ff, 0x5c6a3e, 0.75);
scene.add(hemi);
const soleil = new THREE.DirectionalLight(0xffedd0, 3.4);
soleil.castShadow = ombres;
soleil.shadow.mapSize.set(2048, 2048);
soleil.shadow.bias = -0.0004; soleil.shadow.normalBias = 0.5;
Object.assign(soleil.shadow.camera, { left: -110, right: 110, top: 110, bottom: -110, near: 10, far: 900 });
scene.add(soleil, soleil.target);

// --- Ambiances lumineuses (heure du jour) : soleil, ciel Sky, lumière hémisphérique et brouillard ---
let facteurBrouillard = 1;
const AMBIANCES = {
  'Matin': { dir: [0.78, 0.20, 0.42], couleur: 0xffe3b3, intensite: 2.1, cielHemi: 0xd9ecff, solHemi: 0x6a7448, hemi: 0.55, turbidity: 3.2, rayleigh: 2.6, mie: 0.006, mieG: 0.85, brouillard: 0xcfe4f0, facteur: 1, expo: 0.6 },
  'Plein soleil': { dir: [-0.55, 0.62, 0.56], couleur: 0xffedd0, intensite: 3.4, cielHemi: 0xcfe3ff, solHemi: 0x5c6a3e, hemi: 0.75, turbidity: 2.4, rayleigh: 1.5, mie: 0.004, mieG: 0.8, brouillard: 0xcfe0ea, facteur: 1, expo: 0.65 },
  'Fin d\'après-midi': { dir: [-0.82, 0.17, 0.40], couleur: 0xffb26b, intensite: 2.5, cielHemi: 0xf7d9b0, solHemi: 0x5c5a40, hemi: 0.6, turbidity: 4.6, rayleigh: 2.2, mie: 0.009, mieG: 0.9, brouillard: 0xe6d3b8, facteur: 1, expo: 0.62 },
  'Brume légère': { dir: [-0.40, 0.50, 0.50], couleur: 0xdfe8f2, intensite: 1.0, cielHemi: 0xe8edf2, solHemi: 0x8a8f7a, hemi: 0.95, turbidity: 9, rayleigh: 3.2, mie: 0.02, mieG: 0.7, brouillard: 0xd9e0e6, facteur: 0.28, expo: 0.7 }
};
function appliquerAmbiance(nom) {
  const a = AMBIANCES[nom]; if (!a) return;
  dirSoleil.set(a.dir[0], a.dir[1], a.dir[2]).normalize();
  ciel.material.uniforms.sunPosition.value.copy(dirSoleil);
  ciel.material.uniforms.turbidity.value = a.turbidity;
  ciel.material.uniforms.rayleigh.value = a.rayleigh;
  ciel.material.uniforms.mieCoefficient.value = a.mie;
  ciel.material.uniforms.mieDirectionalG.value = a.mieG;
  soleil.color.set(a.couleur); soleil.intensity = a.intensite;
  hemi.color.set(a.cielHemi); hemi.groundColor.set(a.solHemi); hemi.intensity = a.hemi;
  scene.fog.color.set(a.brouillard);
  facteurBrouillard = a.facteur;
  renderer.toneMappingExposure = a.expo;
  document.querySelectorAll('#liste-ambiances button').forEach(b => b.classList.toggle('actif', b.textContent === nom));
}

// --- Terrain -----------------------------------------------------------------------------
const brut = Uint8Array.from(atob(T.donnees), c => c.charCodeAt(0));
const alt = new Uint16Array(brut.buffer);
const altitude = (x, z) => {
  const u = (x - T.ouest) / (T.est - T.ouest) * (T.l - 1), v = (z - T.nord) / (T.sud - T.nord) * (T.h - 1);
  const i = Math.max(0, Math.min(T.l - 2, Math.floor(u))), j = Math.max(0, Math.min(T.h - 2, Math.floor(v)));
  const a = u - i, b = v - j, g = (ii, jj) => alt[jj * T.l + ii] / 100 + T.base;
  return g(i, j) * (1 - a) * (1 - b) + g(i + 1, j) * a * (1 - b) + g(i, j + 1) * (1 - a) * b + g(i + 1, j + 1) * a * b;
};
const pos = new Float32Array(T.l * T.h * 3), uv = new Float32Array(T.l * T.h * 2);
for (let j = 0; j < T.h; j++) for (let i = 0; i < T.l; i++) {
  const k = j * T.l + i, u = i / (T.l - 1), v = j / (T.h - 1);
  pos[k * 3] = T.ouest + u * (T.est - T.ouest);
  pos[k * 3 + 1] = alt[k] / 100 + T.base;
  pos[k * 3 + 2] = T.nord + v * (T.sud - T.nord);
  uv[k * 2] = u; uv[k * 2 + 1] = 1 - v;
}
const idx = new Uint32Array((T.l - 1) * (T.h - 1) * 6);
let n = 0;
for (let j = 0; j < T.h - 1; j++) for (let i = 0; i < T.l - 1; i++) {
  const a = j * T.l + i, b = a + 1, c = a + T.l, d = c + 1;
  idx.set([a, c, b, b, c, d], n); n += 6;
}
const solG = new THREE.BufferGeometry();
solG.setAttribute('position', new THREE.BufferAttribute(pos, 3));
solG.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
solG.setIndex(new THREE.BufferAttribute(idx, 1));
solG.computeVertexNormals();
const solM = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, envMapIntensity: 0.25 });
// La photo a été prise par un été sec : on rend l'herbe plus verte et on ajoute du grain de près
solM.onBeforeCompile = s => {
  s.uniforms.tDetails = { value: mat.detailsSol };
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde;')
    .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMonde = (modelMatrix * vec4(transformed, 1.0)).xyz;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde;\nuniform sampler2D tDetails;')
    .replace('#include <map_fragment>', `#include <map_fragment>
      vec3 ph = pow(diffuseColor.rgb, vec3(0.8));
      float lum = dot(ph, vec3(0.3, 0.6, 0.1));
      float herbe = smoothstep(0.66, 0.42, lum);
      float grain = texture2D(tDetails, vMonde.xz / 2.3).r * 0.6 + texture2D(tDetails, vMonde.xz / 13.0).r * 0.4;
      ph = mix(ph, vec3(lum * 0.72, lum * 1.12, lum * 0.42) + vec3(0.0, 0.02, 0.0), herbe * 0.68);
      diffuseColor.rgb = ph * mix(1.0, 0.55 + 0.9 * grain, 0.35 + herbe * 0.55);`);
};
const sol = new THREE.Mesh(solG, solM);
sol.receiveShadow = ombres;
scene.add(sol);
// Autour de la zone couverte : une campagne simple qui se fond dans la brume
const fond = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), new THREE.MeshStandardMaterial({ color: 0x6f8450, roughness: 1 }));
fond.rotation.x = -Math.PI / 2; fond.position.y = T.base - 3;
scene.add(fond);

// --- Gravier : la cour devant la façade nord (photos) et l'allée, posés sur le relief ---------------
const zonesGravier = [];
function polygonePose(c, materiau, surelevation = 0.08) {
  if (c.length < 3) return;
  const tris = THREE.ShapeUtils.triangulateShape(c.map(p => new THREE.Vector2(p[0], p[1])), []);
  const pos = [], uvs = [];
  const sub = (ax, az, bx, bz, cx, cz, prof) => {
    const m2 = Math.max((bx - ax) ** 2 + (bz - az) ** 2, (cx - bx) ** 2 + (cz - bz) ** 2, (ax - cx) ** 2 + (az - cz) ** 2);
    if (prof < 5 && m2 > 4.0) {
      const abx = (ax + bx) / 2, abz = (az + bz) / 2;
      const bcx = (bx + cx) / 2, bcz = (bz + cz) / 2;
      const cax = (cx + ax) / 2, caz = (cz + az) / 2;
      sub(ax, az, abx, abz, cax, caz, prof + 1);
      sub(abx, abz, bx, bz, bcx, bcz, prof + 1);
      sub(cax, caz, bcx, bcz, cx, cz, prof + 1);
      sub(abx, abz, bcx, bcz, cax, caz, prof + 1);
      return;
    }
    [[ax, az], [cx, cz], [bx, bz]].forEach(([x, z]) => {
      pos.push(x, altitude(x, z) + surelevation, z);
      uvs.push(x / 1.8, z / 1.8);
    });
  };
  tris.forEach(([i, j, k]) => sub(c[i][0], c[i][1], c[j][0], c[j][1], c[k][0], c[k][1], 0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.computeVertexNormals();
  const o = new THREE.Mesh(g, materiau); o.receiveShadow = ombres; scene.add(o);
}
{
  mat.gravier.repeat.set(1, 1);
  const gris = new THREE.MeshStandardMaterial({ map: mat.gravier, color: 0xfff6e8, roughness: 1, envMapIntensity: 0.2, emissive: 0xffffff, emissiveMap: mat.gravier, emissiveIntensity: 0.16 });
  // La cour devant la façade nord et toutes les allées proviennent de D.sols / D.allees (issues de zones.json)
  (D.allees || []).forEach(al => {
    const pts = al.points, l2 = al.largeur / 2;
    const xs = pts.map(q => q[0]), zs = pts.map(q => q[1]);
    const x0 = Math.min(...xs) - l2 - 1, x1 = Math.max(...xs) + l2 + 1, z0 = Math.min(...zs) - l2 - 1, z1 = Math.max(...zs) + l2 + 1;
    const dansAllee = (x, z) => {
      if (x < x0 || x > x1 || z < z0 || z > z1) return false;
      for (let i = 0; i < pts.length - 1; i++) {
        const [ax, az] = pts[i], [bx, bz] = pts[i + 1], dx = bx - ax, dz = bz - az;
        const t = THREE.MathUtils.clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1);
        if (Math.hypot(x - ax - t * dx, z - az - t * dz) < l2) return true;
      }
      return false;
    };
    zonesGravier.push(dansAllee);
    // Un ruban continu qui épouse le relief : les bords restent nets
    const pos = [], uvs = [], ind = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [ax, az] = pts[i], [bx, bz] = pts[i + 1], lg = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(lg)), ux = (bx - ax) / lg, uz = (bz - az) / lg;
      for (let k = 0; k <= n; k++) {
        const x = ax + ux * lg * k / n, z = az + uz * lg * k / n, v = pos.length / 3;
        [[-1, 0], [0, 0.5], [1, 1]].forEach(([s, u]) => { const px = x - uz * s * l2, pz = z + ux * s * l2; pos.push(px, altitude(px, pz) + 0.1, pz); uvs.push(px / 1.8, pz / 1.8); });
        if (k < n) ind.push(v, v + 1, v + 3, v + 1, v + 4, v + 3, v + 1, v + 2, v + 4, v + 2, v + 5, v + 4);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(ind); g.computeVertexNormals();
    const o = new THREE.Mesh(g, gris); o.receiveShadow = ombres; scene.add(o);
  });
  (D.sols || []).forEach(c => {
    const dansSol = (x, z) => { let r = false; for (let i = 0, j = c.length - 1; i < c.length; j = i++) if ((c[i][1] > z) !== (c[j][1] > z) && x < (c[j][0] - c[i][0]) * (z - c[i][1]) / (c[j][1] - c[i][1]) + c[i][0]) r = !r; return r; };
    zonesGravier.push(dansSol);
    polygonePose(c, gris, 0.08);
  });

  // Routes goudronnées (D.routes : réseau IGN recalé sur la photo par routes_v1.py, largeur ajustée à la route de campagne)
  const asphalteM = new THREE.MeshStandardMaterial({ color: 0x46494d, roughness: 0.92, map: mat.detailsSol, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  const lotsRoutes = [];
  (D.routes || []).forEach(r => {
    const pts = r.points || [];
    if (pts.length < 2) return;
    const largAt = i => THREE.MathUtils.clamp(((Array.isArray(r.largeurs) ? r.largeurs[i] : r.largeur) || 4.5) * 0.78, 2.6, 4.2);
    const maxL2 = Math.max(...pts.map((_, i) => largAt(i))) / 2;
    const xs = pts.map(p => p[0]), zs = pts.map(p => p[1]);
    const x0 = Math.min(...xs) - maxL2 - 1, x1 = Math.max(...xs) + maxL2 + 1, z0 = Math.min(...zs) - maxL2 - 1, z1 = Math.max(...zs) + maxL2 + 1;
    zonesGravier.push((x, z) => {
      if (x < x0 || x > x1 || z < z0 || z > z1) return false;
      for (let i = 0; i < pts.length - 1; i++) {
        const [ax, az] = pts[i], [bx, bz] = pts[i + 1], dx = bx - ax, dz = bz - az, d2 = dx * dx + dz * dz;
        if (d2 < 1e-4) continue;
        const t = THREE.MathUtils.clamp(((x - ax) * dx + (z - az) * dz) / d2, 0, 1);
        const l2 = (largAt(i) * (1 - t) + largAt(i + 1) * t) / 2;
        if (Math.hypot(x - ax - t * dx, z - az - t * dz) < l2) return true;
      }
      return false;
    });
    // Ruban continu subdivisé tous les 2 m avec raccords en onglet sur le relief
    const sub = [];
    for (let i = 0; i < pts.length; i++) {
      if (i === 0) { sub.push([pts[0][0], pts[0][1], largAt(0) / 2]); continue; }
      const [ax, az] = pts[i - 1], [bx, bz] = pts[i], lg = Math.hypot(bx - ax, bz - az);
      if (lg < 0.05) continue;
      const n = Math.max(1, Math.ceil(lg / 2)), la = largAt(i - 1) / 2, lb = largAt(i) / 2;
      for (let k = 1; k <= n; k++) { const t = k / n; sub.push([ax + (bx - ax) * t, az + (bz - az) * t, la + (lb - la) * t]); }
    }
    const m = sub.length;
    if (m < 2) return;
    const segN = [];
    for (let i = 0; i < m - 1; i++) {
      const dx = sub[i + 1][0] - sub[i][0], dz = sub[i + 1][1] - sub[i][1], d = Math.hypot(dx, dz) || 1;
      segN.push([-dz / d, dx / d]);
    }
    const pos = [], uvs = [], ind = [];
    for (let k = 0; k < m; k++) {
      const [x, z, l2] = sub[k];
      let nx, nz;
      if (k === 0) { nx = segN[0][0] * l2; nz = segN[0][1] * l2; }
      else if (k === m - 1) { nx = segN[m - 2][0] * l2; nz = segN[m - 2][1] * l2; }
      else {
        const n0 = segN[k - 1], n1 = segN[k], mx = n0[0] + n1[0], mz = n0[1] + n1[1], ml = Math.hypot(mx, mz);
        if (ml < 1e-4) { nx = n1[0] * l2; nz = n1[1] * l2; }
        else { const ux = mx / ml, uz = mz / ml, e = l2 / Math.max(0.5, ux * n1[0] + uz * n1[1]); nx = ux * e; nz = uz * e; }
      }
      const v0 = pos.length / 3;
      for (const s of [-1, 0, 1]) {
        const px = x + nx * s, pz = z + nz * s;
        pos.push(px, altitude(px, pz) + 0.09, pz);
        uvs.push(px / 2.2, pz / 2.2);
      }
      if (k < m - 1) ind.push(v0, v0 + 1, v0 + 3, v0 + 1, v0 + 4, v0 + 3, v0 + 1, v0 + 2, v0 + 4, v0 + 2, v0 + 5, v0 + 4);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(ind); g.computeVertexNormals();
    lotsRoutes.push(g);
  });
  if (lotsRoutes.length) {
    const o = new THREE.Mesh(mergeGeometries(lotsRoutes), asphalteM);
    o.receiveShadow = ombres; scene.add(o);
  }
}

// --- Bâtiments simples --------------------------------------------------------------------
const couleurs = { 'Chapelle': 0xe8dcbc, 'Basse Cour': 0xe8d3a5, 'Maison de la Grille': 0xf0d68c, 'Dépendance-caves': 0xd8c5a2 };
function axePrincipal(c) {
  let mx = 0, mz = 0; c.forEach(p => { mx += p[0]; mz += p[1]; }); mx /= c.length; mz /= c.length;
  let xx = 0, zz = 0, xz = 0; c.forEach(p => { const a = p[0] - mx, b = p[1] - mz; xx += a * a; zz += b * b; xz += a * b; });
  const t = 0.5 * Math.atan2(2 * xz, xx - zz);
  return { mx, mz, ux: Math.cos(t), uz: Math.sin(t) };
}
const fenetres = [];
function construire(b) {
  const cxB = b.contour && b.contour.length >= 3 ? b.contour.reduce((s, p) => s + p[0], 0) / b.contour.length : 0;
  const czB = b.contour && b.contour.length >= 3 ? b.contour.reduce((s, p) => s + p[1], 0) / b.contour.length : 0;
  const estGrangeNord = b.contour && Math.hypot(cxB + 92.4, czB + 200.0) < 10;
  const estGrangeBois = b.contour && Math.hypot(cxB + 107.2, czB + 153.8) < 10;
  const estEglise = b.contour && Math.hypot(cxB + 195.2, czB - 389.2) < 12;
  const estFermeNord = b.contour && (
    b.nom === 'Petit abri près de la Maison de la Grille' ||
    [[9.1, -140.6], [36.6, -129.8], [5.9, -175.5], [-16.0, -187.0], [-6.6, -188.7], [-41.2, -198.5], [243.7, -190.1]]
      .some(([fx, fz]) => Math.hypot(cxB - fx, czB - fz) < 12)
  );
  if (b.nom === 'Château' || (b.nom === 'Basse Cour' && window.RENAUDIERE_BASSE_COUR) || (['Écuries', 'Maison du jardinier'].includes(b.nom) && window.RENAUDIERE_ECURIES) || (b.nom === 'Chapelle' && window.RENAUDIERE_CHAPELLE) || (b.nom === 'Maison de la Grille' && window.RENAUDIERE_MAISON_GRILLE) || (b.nom === 'Dépendance-caves' && window.RENAUDIERE_CAVES) || (b.nom === 'Chenil' && window.RENAUDIERE_CHENIL) || (b.nom === 'Annexe de jardin (grange ou cabane du jardinier)' && window.RENAUDIERE_PISCINE) || (estGrangeNord && window.RENAUDIERE_GRANGE) || (estGrangeBois && window.RENAUDIERE_GRANGE_BOIS) || (estEglise && window.RENAUDIERE_EGLISE) || (estFermeNord && window.RENAUDIERE_FERME_NORD)) return;
  const c = b.contour.slice(0, -1); if (c.length < 3) return;
  // Le chenil est bien plus petit que le volume IGN : environ 4 m de haut (Hugues), emprise à confirmer
  const reduit = b.nom === 'Chenil';
  if (reduit) {
    // 4 m sur 4 m (Hugues), dans l'orientation du contour IGN
    const cx = c.reduce((a, p) => a + p[0], 0) / c.length, cz = c.reduce((a, p) => a + p[1], 0) / c.length;
    const lg = Math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]), ux = (c[1][0] - c[0][0]) / lg, uz = (c[1][1] - c[0][1]) / lg;
    c.length = 0;
    [[-2, -2], [2, -2], [2, 2], [-2, 2]].forEach(([u, v]) => c.push([cx + ux * u - uz * v, cz + uz * u + ux * v]));
  }
  const bas = b.sol - 1.5, gout = b.sol + (reduit ? 2.8 : b.gouttiere), haut = b.sol + (reduit ? 4 : b.faitage);
  const brique = ['Écuries', 'Maison du jardinier'].includes(b.nom);
  const pos = [], uv = [], ind = []; let u = 0;
  c.forEach((p, i) => {
    const q = c[(i + 1) % c.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]), k = pos.length / 3;
    pos.push(p[0], bas, p[1], q[0], bas, q[1], q[0], gout, q[1], p[0], gout, p[1]);
    uv.push(u, bas, u + l, bas, u + l, gout, u, gout);
    ind.push(k, k + 1, k + 2, k, k + 2, k + 3);
    u += l;
    if (b.domaine && !reduit && l > 5 && b.gouttiere > 2.4) {
      const nb = Math.max(1, Math.floor(l / 4.2));
      for (let w = 0; w < nb; w++) {
        const t = (w + 0.5) / nb, x = p[0] + (q[0] - p[0]) * t, z = p[1] + (q[1] - p[1]) * t;
        fenetres.push({ x, y: b.sol + Math.min(1.5, b.gouttiere * 0.45), z, ang: Math.atan2(q[1] - p[1], q[0] - p[0]) });
      }
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(ind); g.computeVertexNormals();
  const m = brique ? mat.brique : mat.pierre.clone();
  m.side = THREE.DoubleSide;
  const teintesVoisins = [0xd8d3c8, 0xe8dcc0, 0xdcc5a1];
  const idxVoisin = Math.abs(Math.round(c[0][0] + c[0][1])) % teintesVoisins.length;
  if (!brique) m.color.set(couleurs[b.nom] || (b.domaine ? 0xe8dcc0 : teintesVoisins[idxVoisin]));
  const mm = new THREE.Mesh(g, m); mm.castShadow = mm.receiveShadow = ombres; scene.add(mm);
  // Toit simple : chaque coin du contour remonte vers une ligne de faîtage centrale
  const { mx, mz, ux, uz } = axePrincipal(c);
  const proj = c.map(p => (p[0] - mx) * ux + (p[1] - mz) * uz);
  const lat = c.map(p => Math.abs(-(p[0] - mx) * uz + (p[1] - mz) * ux));
  const demi = lat.reduce((a, v) => a + v, 0) / lat.length;
  const mini = Math.min(...proj) + demi, maxi = Math.max(...proj) - demi;
  const v = [], vu = [];
  c.forEach((p, i) => {
    const j = (i + 1) % c.length, q = c[j];
    const lo = Math.min(mini, maxi), hi = Math.max(mini, maxi);
    const tp = THREE.MathUtils.clamp(proj[i], lo, hi), tq = THREE.MathUtils.clamp(proj[j], lo, hi);
    const rp = [mx + ux * tp, haut, mz + uz * tp], rq = [mx + ux * tq, haut, mz + uz * tq];
    v.push(p[0], gout, p[1], q[0], gout, q[1], ...rq, p[0], gout, p[1], ...rq, ...rp);
    const dd = (x, z) => [x * ux + z * uz, -x * uz + z * ux];
    [[p[0], p[1]], [q[0], q[1]], [rq[0], rq[2]], [p[0], p[1]], [rq[0], rq[2]], [rp[0], rp[2]]].forEach(s => vu.push(...dd(s[0], s[1])));
  });
  const gr = new THREE.BufferGeometry();
  gr.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  gr.setAttribute('uv', new THREE.Float32BufferAttribute(vu, 2));
  gr.computeVertexNormals();
  const ardoise = ['Écuries', 'Maison du jardinier', 'Chapelle', 'Maison de la Grille', 'Basse Cour'].includes(b.nom)
    || (!b.domaine && Math.abs(Math.round(c[0][0] * 3 + c[0][1] * 7)) % 3 !== 0);
  const rm = new THREE.Mesh(gr, ardoise ? mat.ardoise : mat.tuile);
  rm.castShadow = ombres; scene.add(rm);
}
D.batiments.forEach(construire);
// Chapelle : le petit clocher, à l'extrémité est du toit
{
  const ch = D.batiments.find(b => b.nom === 'Chapelle');
  if (ch && !window.RENAUDIERE_CHAPELLE) {  // seulement sans le modèle Blender
    const est = ch.contour.reduce((a, p) => p[0] > a[0] ? p : a), cx = ch.contour.reduce((a, p) => a + p[0], 0) / ch.contour.length, cz = ch.contour.reduce((a, p) => a + p[1], 0) / ch.contour.length;
    const x = cx + (est[0] - cx) * 0.7, z = cz + (est[1] - cz) * 0.7, y0 = ch.sol + ch.faitage - 1.2, sommet = ch.sol + 14.6;
    const tour = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.2, 1.1), mat.pierre); tour.position.set(x, y0 + 1.1, z); tour.castShadow = ombres;
    const fl = new THREE.Mesh(new THREE.ConeGeometry(0.85, sommet - y0 - 2.2, 4), mat.ardoise); fl.rotation.y = Math.PI / 4; fl.position.set(x, (y0 + 2.2 + sommet) / 2, z); fl.castShadow = ombres;
    scene.add(tour, fl);
  }
}
// Le château et la Basse Cour viennent de Blender (blender/chateau.py et basse_cour.py)
async function ajouterModeleGlb(cle) {
  const octets = Uint8Array.from(atob(window[cle]), c => c.charCodeAt(0));
  const modele = await new GLTFLoader().parseAsync(octets.buffer, '');
  modele.scene.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = ombres; o.receiveShadow = ombres;
    o.material.envMapIntensity = 0.5;
    if (o.material.map) { o.material.map.anisotropy = 8; o.material.map.minFilter = THREE.LinearMipmapLinearFilter; }
    const nom = (o.material.name || '').toLowerCase();
    if (['vitre', 'verre', 'glass'].some(s => nom.includes(s))) {
      o.material.roughness = 0.08;
      o.material.metalness = 0.1;
      o.material.envMapIntensity = 2.2;
    } else if (nom.includes('zinc')) {
      o.material.roughness = 0.42;
      o.material.metalness = 0.55;
      o.material.envMapIntensity = 1.2;
    } else if (nom.includes('ardoise') || nom.includes('toit')) {
      o.material.roughness = 0.6;
      o.material.envMapIntensity = 0.8;
    } else if (nom.includes('brique')) {
      o.material.roughness = 0.82;
      o.material.envMapIntensity = 0.4;
    } else if (nom.includes('pierre') || nom.includes('roussard')) {
      o.material.roughness = 0.88;
      o.material.envMapIntensity = 0.45;
    }
    if (nom === 'ec_briqueenduit' && mat.ecuriesParement) {
      o.material.map = mat.ecuriesParement.map;
      o.material.color.setHex(0xffffff);
      o.material.roughness = 0.90;
      o.material.needsUpdate = true;
    } else if (nom === 'ec_roussard' && mat.ecuriesRoussard) {
      o.material.map = mat.ecuriesRoussard.map;
      o.material.color.setHex(0xffffff);
      o.material.roughness = 0.92;
      o.material.needsUpdate = true;
    } else if (nom === 'ec_enduitjard' && mat.ecuriesEnduitJard) {
      o.material.map = mat.ecuriesEnduitJard.map;
      o.material.color.setHex(0xffffff);
      o.material.roughness = 0.85;
      o.material.needsUpdate = true;
    } else if (nom === 'ec_ardoise' && mat.ardoise) {
      o.material.map = mat.ardoise.map;
      o.material.color.setHex(0xbcc5d0);
      o.material.roughness = 0.56;
      o.material.envMapIntensity = 0.85;
      o.material.needsUpdate = true;
    } else if (cle === 'RENAUDIERE_BASSE_COUR') {
      if (nom === 'enduit_bc' && mat.bcEnduit) {
        o.material.map = mat.bcEnduit.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.88;
        o.material.needsUpdate = true;
      } else if (nom === 'pierre' && mat.bcPierre) {
        o.material.map = mat.bcPierre.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.84;
        o.material.needsUpdate = true;
      } else if (nom === 'roussard' && mat.bcRoussard) {
        o.material.map = mat.bcRoussard.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      } else if (nom === 'ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x9ca4ae);
        o.material.roughness = 0.62;
        o.material.envMapIntensity = 0.75;
        o.material.needsUpdate = true;
      } else if (nom === 'tuile' && mat.bcTuile) {
        o.material.map = mat.bcTuile.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.88;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_CHAPELLE') {
      if (nom === 'chap_enduit' && mat.chapEnduit) {
        o.material.map = mat.chapEnduit.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.90;
        o.material.needsUpdate = true;
      } else if ((nom === 'chap_pierre' || nom === 'chap_soubass') && mat.chapPierre) {
        o.material.map = mat.chapPierre.map;
        o.material.color.setHex(nom === 'chap_soubass' ? 0xc2bcb0 : 0xffffff);
        o.material.roughness = 0.85;
        o.material.needsUpdate = true;
      } else if (nom === 'chap_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x9ea8b4);
        o.material.roughness = 0.58;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_CAVES') {
      if (nom === 'cave_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x9ca4ae);
        o.material.roughness = 0.62;
        o.material.envMapIntensity = 0.75;
        o.material.needsUpdate = true;
      } else if (nom === 'cave_pierreroussard' && mat.bcPierre) {
        o.material.map = mat.bcPierre.map;
        o.material.color.setHex(0xdfd3be);
        o.material.roughness = 0.88;
        o.material.needsUpdate = true;
      } else if (nom === 'cave_quoinsroussard' && mat.bcRoussard) {
        o.material.map = mat.bcRoussard.map;
        o.material.color.setHex(0xcabaa0);
        o.material.roughness = 0.90;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_MAISON_GRILLE') {
      const objNom = (o.name || '').toLowerCase();
      if (objNom.includes('muret_sud')) {
        o.visible = false;
      } else if (nom === 'mg_roussard' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      } else if (nom === 'mg_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x9ca4ae);
        o.material.roughness = 0.62;
        o.material.envMapIntensity = 0.75;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_PISCINE') {
      if (nom === 'pp_moellon' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      } else if (nom === 'pp_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0xa8b0ba);
        o.material.roughness = 0.60;
        o.material.envMapIntensity = 0.75;
        o.material.needsUpdate = true;
      } else if (nom === 'pp_tuile' && mat.tuile) {
        o.material.map = mat.tuile.map;
        o.material.color.setHex(0xdfb89c);
        o.material.roughness = 0.86;
        o.material.needsUpdate = true;
      } else if (nom === 'pp_brique' && mat.brique) {
        o.material.map = mat.brique.map;
        o.material.color.setHex(0xd6a68c);
        o.material.roughness = 0.84;
        o.material.needsUpdate = true;
      } else if (nom === 'pp_pierre' && mat.pierre) {
        o.material.map = mat.pierre.map;
        o.material.color.setHex(0xdcd3c2);
        o.material.roughness = 0.86;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_GRANGE') {
      if (nom === 'gn_toittole' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x8e7c72);
        o.material.roughness = 0.80;
        o.material.needsUpdate = true;
      } else if (nom === 'gn_soubass' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xb8b2a6);
        o.material.roughness = 0.94;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_GRANGE_BOIS') {
      if (nom === 'gb_enduit' && mat.pierre) {
        o.material.map = mat.pierre.map;
        o.material.color.setHex(0xe2dacb);
        o.material.roughness = 0.90;
        o.material.needsUpdate = true;
      } else if (nom === 'gb_soubass' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.94;
        o.material.needsUpdate = true;
      } else if (nom === 'gb_tuile' && mat.tuile) {
        o.material.map = mat.tuile.map;
        o.material.color.setHex(0xc99682);
        o.material.roughness = 0.86;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_ECURIES') {
      if (nom === 'ec_potmur' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xffffff);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      } else if (nom === 'ec_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0x9ca4ae);
        o.material.roughness = 0.62;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_EGLISE') {
      if (nom === 'eg_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0xa0a8b2);
        o.material.roughness = 0.60;
        o.material.needsUpdate = true;
      } else if (nom === 'eg_enduit' && mat.pierre) {
        o.material.map = mat.pierre.map;
        o.material.color.setHex(0xdcb48e);
        o.material.roughness = 0.90;
        o.material.needsUpdate = true;
      } else if (nom === 'eg_roussard' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xc9a07a);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      }
    } else if (cle === 'RENAUDIERE_FERME_NORD') {
      if (nom === 'fn_ardoise' && mat.ardoise) {
        o.material.map = mat.ardoise.map;
        o.material.color.setHex(0xa0a8b2);
        o.material.roughness = 0.62;
        o.material.needsUpdate = true;
      } else if (nom === 'fn_tuile' && mat.tuile) {
        o.material.map = mat.tuile.map;
        o.material.color.setHex(0xdca88a);
        o.material.roughness = 0.85;
        o.material.needsUpdate = true;
      } else if (nom === 'fn_tuilebrun' && mat.tuile) {
        o.material.map = mat.tuile.map;
        o.material.color.setHex(0xb48c78);
        o.material.roughness = 0.88;
        o.material.needsUpdate = true;
      } else if (nom === 'fn_pierre' && mat.murEnceinte) {
        o.material.map = mat.murEnceinte.map;
        o.material.color.setHex(0xd2cab8);
        o.material.roughness = 0.92;
        o.material.needsUpdate = true;
      }
    }
  });
  scene.add(modele.scene);
  delete window[cle];
}
if (window.RENAUDIERE_CHATEAU) await ajouterModeleGlb('RENAUDIERE_CHATEAU');
else construireChateau(scene, mat, ombres, altitude);
if (window.RENAUDIERE_BASSE_COUR) await ajouterModeleGlb('RENAUDIERE_BASSE_COUR');
if (window.RENAUDIERE_ECURIES) await ajouterModeleGlb('RENAUDIERE_ECURIES');
if (window.RENAUDIERE_CHAPELLE) await ajouterModeleGlb('RENAUDIERE_CHAPELLE');
if (window.RENAUDIERE_MAISON_GRILLE) await ajouterModeleGlb('RENAUDIERE_MAISON_GRILLE');
if (window.RENAUDIERE_CAVES) await ajouterModeleGlb('RENAUDIERE_CAVES');
if (window.RENAUDIERE_CHENIL) await ajouterModeleGlb('RENAUDIERE_CHENIL');
if (window.RENAUDIERE_PISCINE) await ajouterModeleGlb('RENAUDIERE_PISCINE');
if (window.RENAUDIERE_GRANGE) await ajouterModeleGlb('RENAUDIERE_GRANGE');
if (window.RENAUDIERE_GRANGE_BOIS) await ajouterModeleGlb('RENAUDIERE_GRANGE_BOIS');
if (window.RENAUDIERE_EGLISE) await ajouterModeleGlb('RENAUDIERE_EGLISE');
if (window.RENAUDIERE_FERME_NORD) await ajouterModeleGlb('RENAUDIERE_FERME_NORD');
{
  const cadres = new THREE.InstancedMesh(new THREE.BoxGeometry(1.35, 1.75, 0.3), mat.encadrement, fenetres.length);
  const vitres = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1.4, 0.36), mat.vitre, fenetres.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), un = new THREE.Vector3(1, 1, 1), ax = new THREE.Vector3(0, 1, 0);
  fenetres.forEach((w, i) => {
    q.setFromAxisAngle(ax, -w.ang); m.compose(new THREE.Vector3(w.x, w.y, w.z), q, un);
    cadres.setMatrixAt(i, m); vitres.setMatrixAt(i, m);
  });
  scene.add(cadres, vitres);
}

// --- Eau : de vrais reflets sur ordinateur, le reflet du ciel sur téléphone -----------------
const ETANGS = [];
const shaderEau = {
  name: 'Eau',
  uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, temps: { value: 0 } },
  vertexShader: `uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vM;
    void main() { vUv = textureMatrix * vec4(position, 1.0); vM = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform vec3 color; uniform sampler2D tDiffuse; uniform float temps; varying vec4 vUv; varying vec3 vM;
    void main() {
      vec2 rid = vec2(sin(vM.x * 1.7 + temps * 0.9) + sin(vM.z * 2.3 - temps * 0.7), sin(vM.z * 1.9 + temps * 0.8) + sin(vM.x * 2.7 + temps * 0.6));
      vec4 p = vUv; p.xy += rid * 0.001 * p.w;
      vec3 refl = texture2DProj(tDiffuse, p).rgb;
      vec3 vue = normalize(cameraPosition - vM);
      float fres = 0.3 + 0.7 * pow(1.0 - max(vue.y, 0.0), 2.0);
      gl_FragColor = vec4(mix(color, refl, fres), 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
};
D.eaux.forEach(e => {
  const f = new THREE.Shape(e.contour.slice(0, -1).map(p => new THREE.Vector2(p[0], p[1])));
  const g = new THREE.ShapeGeometry(f);
  const pa = g.attributes.position;
  for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), y = pa.getY(i); pa.setXYZ(i, x, 0, y); }
  g.computeVertexNormals();
  const cx = e.contour.reduce((a, p) => a + p[0], 0) / e.contour.length, cz = e.contour.reduce((a, p) => a + p[1], 0) / e.contour.length;
  if (e.nom === 'Piscine') {
    const m = new THREE.Mesh(g.clone(), new THREE.MeshStandardMaterial({ color: 0x3fbcd8, roughness: 0.06, side: THREE.DoubleSide }));
    m.position.y = e.niveau + 0.3; scene.add(m); return;
  }
  if (tactile) {
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x51696f, roughness: 0.16, metalness: 0.92, side: THREE.DoubleSide, envMapIntensity: 1.05 }));
    m.position.y = e.niveau + 0.25; scene.add(m); return;
  }
  // Reflector attend un plan vu de face vers +z : on le prépare dans son propre repère
  // 512x512 + mise à jour 1 image sur 2 (en alternance) : tous les étangs reflètent en restant fluides
  const gr = new THREE.ShapeGeometry(new THREE.Shape(e.contour.slice(0, -1).map(p => new THREE.Vector2(p[0], -p[1]))));
  const r = new Reflector(gr, { clipBias: 0.002, textureWidth: 512, textureHeight: 512, color: 0x24363a, shader: shaderEau, multisample: 0 });
  r.rotation.x = -Math.PI / 2; r.position.y = e.niveau + 0.25; r.visible = false;
  const idxEtang = ETANGS.length;
  // Pendant le calcul du reflet, on ne dessine pas l'herbe ; on alterne 1 image sur 2 par étang
  const avant = r.onBeforeRender;
  r.onBeforeRender = (...a) => {
    if (r.userData.refletPret && (compte + idxEtang) % 2 !== 0) return;
    const v = herbes && herbes.visible; if (herbes) herbes.visible = false;
    avant.apply(r, a);
    r.userData.refletPret = true;
    if (herbes) herbes.visible = v;
  };
  const simple = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: 0x51696f, roughness: 0.16, metalness: 0.92, side: THREE.DoubleSide, envMapIntensity: 1.05 }));
  simple.position.y = e.niveau + 0.25;
  scene.add(r, simple); ETANGS.push({ r, simple, cx, cz });
});

// --- Murs, haies et allées de buis : suivent l'élévation du terrain sans effet escalier --------
{
  const murM = (mat.murEnceinte || mat.pierre).clone(); murM.color.set(0xffffff);
  const haieM = new THREE.MeshStandardMaterial({ color: 0x3f6a30, roughness: 1, map: mat.detailsSol });
  // Bordures du jardin (plan de l'été 2017) : buis vert sombre, lavande gris-mauve, oreilles de lapin argentées
  const planteM = {
    buis: new THREE.MeshStandardMaterial({ color: 0x2f5a28, roughness: 1, map: mat.detailsSol }),
    lavande: new THREE.MeshStandardMaterial({ color: 0x8a80b2, roughness: 1, map: mat.detailsSol }),
    'oreilles de lapin': new THREE.MeshStandardMaterial({ color: 0xb6bcb0, roughness: 1, map: mat.detailsSol })
  };
  const lots = { mur: [], haie: [] };
  Object.keys(planteM).forEach(k => { lots[k] = []; });

  // sommet (facultatif, m NGF) : haut du mur de niveau au lieu de suivre le terrain (murets de la place Saint-Pierre)
  const rubanSurTerrain = (points, ep, hauteur, profondeur = 1.2, sommet = null) => {
    const pts = [];
    for (let i = 0; i < points.length; i++) {
      if (i === 0) { pts.push(points[0]); continue; }
      const [ax, az] = points[i - 1], [bx, bz] = points[i], len = Math.hypot(bx - ax, bz - az);
      if (len < 0.02) continue;
      const pas = Math.max(1, Math.ceil(len / 2));
      for (let k = 1; k <= pas; k++) pts.push([ax + (bx - ax) * k / pas, az + (bz - az) * k / pas]);
    }
    const n = pts.length;
    if (n < 2) return null;
    const segN = [], s = [0];
    for (let i = 0; i < n - 1; i++) {
      const dx = pts[i + 1][0] - pts[i][0], dz = pts[i + 1][1] - pts[i][1], d = Math.hypot(dx, dz) || 1;
      segN.push([dz / d, -dx / d]);
      s.push(s[i] + d);
    }
    const w = ep / 2, L = [], R = [], yTop = [], yBot = [];
    for (let k = 0; k < n; k++) {
      let nx, nz;
      if (k === 0) { nx = segN[0][0] * w; nz = segN[0][1] * w; }
      else if (k === n - 1) { nx = segN[n - 2][0] * w; nz = segN[n - 2][1] * w; }
      else {
        const n0 = segN[k - 1], n1 = segN[k], mx = n0[0] + n1[0], mz = n0[1] + n1[1], ml = Math.hypot(mx, mz);
        if (ml < 1e-4) { nx = n1[0] * w; nz = n1[1] * w; }
        else {
          const ux = mx / ml, uz = mz / ml, ech = w / Math.max(0.5, ux * n1[0] + uz * n1[1]);
          nx = ux * ech; nz = uz * ech;
        }
      }
      const lx = pts[k][0] + nx, lz = pts[k][1] + nz, rx = pts[k][0] - nx, rz = pts[k][1] - nz;
      const yg = altitude(pts[k][0], pts[k][1]);
      L.push([lx, lz]); R.push([rx, rz]);
      yTop.push(sommet ?? yg + hauteur);
      yBot.push(Math.min(yg, altitude(lx, lz), altitude(rx, rz)) - profondeur);
    }
    const pos = [], uvs = [];
    const quad = (a, b, c, d, ua, va, ub, vb, uc, vc, ud, vd) => {
      pos.push(...a, ...b, ...c, ...a, ...c, ...d);
      uvs.push(ua, va, ub, vb, uc, vc, ua, va, uc, vc, ud, vd);
    };
    const ht = hauteur + profondeur;
    for (let k = 0; k < n - 1; k++) {
      const lb0 = [L[k][0], yBot[k], L[k][1]], lb1 = [L[k + 1][0], yBot[k + 1], L[k + 1][1]];
      const lt0 = [L[k][0], yTop[k], L[k][1]], lt1 = [L[k + 1][0], yTop[k + 1], L[k + 1][1]];
      const rb0 = [R[k][0], yBot[k], R[k][1]], rb1 = [R[k + 1][0], yBot[k + 1], R[k + 1][1]];
      const rt0 = [R[k][0], yTop[k], R[k][1]], rt1 = [R[k + 1][0], yTop[k + 1], R[k + 1][1]];
      quad(lb0, lt0, lt1, lb1, s[k], 0, s[k], ht, s[k + 1], ht, s[k + 1], 0);
      quad(rb0, rb1, rt1, rt0, s[k], 0, s[k + 1], 0, s[k + 1], ht, s[k], ht);
      quad(rt0, rt1, lt1, lt0, s[k], 0, s[k + 1], 0, s[k + 1], ep, s[k], ep);
    }
    quad([R[0][0], yBot[0], R[0][1]], [R[0][0], yTop[0], R[0][1]], [L[0][0], yTop[0], L[0][1]], [L[0][0], yBot[0], L[0][1]], 0, 0, 0, ht, ep, ht, ep, 0);
    const e = n - 1;
    quad([R[e][0], yBot[e], R[e][1]], [L[e][0], yBot[e], L[e][1]], [L[e][0], yTop[e], L[e][1]], [R[e][0], yTop[e], R[e][1]], 0, 0, ep, 0, ep, ht, 0, ht);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.computeVertexNormals();
    return g;
  };

  D.lignes.forEach(l => {
    const ep = l.largeur || (l.type === 'mur' ? 0.5 : 1.1);
    const g = rubanSurTerrain(l.points, ep, l.hauteur, l.plante ? 0.3 : 1.2, l.sommet);
    if (g) lots[l.plante && lots[l.plante] ? l.plante : l.type].push(g);
  });

  // Haies taillées tracées en surface dans l'éditeur de zones : suivent la pente du terrain
  (D.haies || []).forEach(h => {
    const brut = h.contour.slice();
    if (brut.length >= 2 && Math.hypot(brut[0][0] - brut[brut.length - 1][0], brut[0][1] - brut[brut.length - 1][1]) < 0.02) brut.pop();
    if (brut.length < 3) return;
    const ring = [];
    for (let i = 0; i < brut.length; i++) {
      const a = brut[i], b = brut[(i + 1) % brut.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const pas = Math.max(1, Math.ceil(len / 2));
      for (let k = 0; k < pas; k++) ring.push([a[0] + (b[0] - a[0]) * k / pas, a[1] + (b[1] - a[1]) * k / pas]);
    }
    let aire = 0;
    for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length]; aire += a[0] * b[1] - b[0] * a[1]; }
    if (aire > 0) ring.reverse();
    const pos = [], uvs = [];
    const tris = THREE.ShapeUtils.triangulateShape(ring.map(p => new THREE.Vector2(p[0], p[1])), []);
    for (const [i, j, k] of tris) {
      for (const idx of [i, k, j]) {
        const [x, z] = ring[idx];
        pos.push(x, altitude(x, z) + h.hauteur, z); uvs.push(x, z);
      }
    }
    let sAcc = 0;
    for (let i = 0; i < ring.length; i++) {
      const a = ring[i], b = ring[(i + 1) % ring.length], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const ya = altitude(a[0], a[1]), yb = altitude(b[0], b[1]);
      const a0 = [a[0], ya - 0.8, a[1]], b0 = [b[0], yb - 0.8, b[1]];
      const b1 = [b[0], yb + h.hauteur, b[1]], a1 = [a[0], ya + h.hauteur, a[1]];
      pos.push(...a0, ...b0, ...b1, ...a0, ...b1, ...a1);
      uvs.push(sAcc, 0, sAcc + d, 0, sAcc + d, h.hauteur + 0.8, sAcc, 0, sAcc + d, h.hauteur + 0.8, sAcc, h.hauteur + 0.8);
      sAcc += d;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.computeVertexNormals();
    lots.haie.push(g);
  });

  Object.entries(lots).forEach(([type, liste]) => {
    if (!liste.length) return;
    const o = new THREE.Mesh(mergeGeometries(liste), type === 'mur' ? murM : planteM[type] || haieM);
    o.castShadow = ombres; scene.add(o);
  });
}

// --- Arbres : positions et tailles réelles du LiDAR, couronne multi-lobes + feuillage en grappes ---
// Lobes d'houppier par espèce : [cx, cy, cz, rx, ry, rz] dans l'espace normalisé de la couronne
const LOBES = {
  feuillu: [
    [0.0, 0.32, 0.0, 0.56, 0.48, 0.56],
    [0.44, 0.02, 0.18, 0.48, 0.38, 0.46],
    [-0.42, 0.08, 0.24, 0.46, 0.36, 0.46],
    [0.14, -0.04, -0.44, 0.46, 0.36, 0.46],
    [-0.24, 0.14, -0.34, 0.44, 0.36, 0.44],
    [0.06, -0.28, 0.16, 0.42, 0.30, 0.42]
  ],
  conifere: [
    [0.0, -0.45, 0.0, 0.62, 0.45, 0.62, 1],
    [0.04, -0.05, -0.03, 0.50, 0.45, 0.50, 1],
    [-0.03, 0.35, 0.03, 0.36, 0.45, 0.36, 1],
    [0.0, 0.72, 0.0, 0.22, 0.42, 0.22, 1]
  ],
  parasol: [
    [0.0, 0.22, 0.0, 0.88, 0.24, 0.88],
    [0.54, 0.10, 0.26, 0.56, 0.20, 0.54],
    [-0.52, 0.12, 0.22, 0.56, 0.20, 0.54],
    [0.08, 0.08, -0.54, 0.58, 0.20, 0.52],
    [-0.36, 0.06, -0.42, 0.48, 0.18, 0.46],
    [0.42, 0.05, -0.34, 0.48, 0.18, 0.46]
  ]
};

function couronneOrganique(lobes) {
  const pos = [], nor = [], col = [], ind = [];
  lobes.forEach((lobe, li) => {
    const [cx, cy, cz, rx, ry, rz, estCone] = lobe;
    const g = estCone
      ? new THREE.ConeGeometry(1, 1.5, 7, 1)
      : new THREE.IcosahedronGeometry(1, 1);
    const p = g.attributes.position, n = g.attributes.normal;
    const base = pos.length / 3;
    const v = new THREE.Vector3(), nv = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      nv.fromBufferAttribute(n, i);
      // Légère irrégularité organique par sommet (déterministe), cœur légèrement en retrait sous le feuillage
      const bruit = 0.78 * (0.88 + 0.22 * Math.sin(v.x * 4.7 + li * 2.1) * Math.cos(v.z * 5.3 - v.y * 3.1));
      const px = cx + v.x * rx * bruit;
      const py = cy + v.y * ry * (v.y < 0 ? 0.85 : bruit);
      const pz = cz + v.z * rz * bruit;
      pos.push(px, py, pz);
      nv.set(nv.x / rx, nv.y / ry, nv.z / rz).normalize();
      nor.push(nv.x, nv.y, nv.z);
      // Ombrage naturel : plus clair en haut et vers l'extérieur, plus sombre dessous
      const lum = THREE.MathUtils.clamp(0.55 + 0.32 * py + 0.18 * nv.y, 0.34, 1.05);
      col.push(lum, lum, lum);
    }
    if (g.index) {
      for (let i = 0; i < g.index.count; i++) ind.push(base + g.index.getX(i));
    } else {
      for (let i = 0; i < p.count; i++) ind.push(base + i);
    }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.setIndex(ind);
  return geo;
}

function feuillage(nb, lobes, taille) {
  const pos = [], nor = [], uvv = [], col = [], ind = [];
  const A = new THREE.Vector3(), B = new THREE.Vector3(), N = new THREE.Vector3();
  for (let i = 0; i < nb; i++) {
    const [lx, ly, lz, rx, ry, rz] = lobes[i % lobes.length];
    const j = Math.floor(i / lobes.length);
    const parLobe = Math.max(1, Math.ceil(nb / lobes.length));
    const a = (i * 2.39996) + lx * 3.1;
    const y = 1 - 2 * ((j + 0.5) / parLobe);
    const r = Math.sqrt(Math.max(0, 1 - y * y));
    N.set(Math.cos(a) * r, y, Math.sin(a) * r).normalize();
    const s = 0.85 + 0.25 * ((i * 0.6180339) % 1);
    const cx = lx + N.x * rx * s;
    const cy = ly + N.y * ry * s;
    const cz = lz + N.z * rz * s;
    A.set(Math.sin(i * 12.9), Math.cos(i * 78.2), Math.sin(i * 37.7)).cross(N).normalize();
    B.copy(N).cross(A).normalize();
    const k = pos.length / 3;
    const lum = THREE.MathUtils.clamp(0.68 + 0.26 * cy + 0.14 * N.y, 0.45, 1.08);
    const tq = taille * (0.8 + 0.35 * ((i * 0.381966) % 1));
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([p, q]) => {
      pos.push(cx + A.x * p * tq + B.x * q * tq, cy + A.y * p * tq + B.y * q * tq, cz + A.z * p * tq + B.z * q * tq);
      nor.push(N.x, N.y, N.z);
      uvv.push((p + 1) / 2, (q + 1) / 2);
      col.push(lum, lum, lum);
    });
    ind.push(k, k + 1, k + 2, k, k + 2, k + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(ind);
  return g;
}
const liste = tactile ? D.arbres.filter((a, i) => Math.hypot(a[0], a[1]) < 160 || a[4] === 2 || i % 2 === 0) : D.arbres;
let majArbres = () => {};
{
  mat.feuilles.repeat.set(1, 1);
  const fm = new THREE.MeshStandardMaterial({ map: mat.feuilles, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.88, envMapIntensity: 0.35, vertexColors: true });
  // La lumière suit la forme de l'arbre, pas chaque plaque de feuilles
  fm.onBeforeCompile = s => {
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;');
  };
  const ESPECES = [
    { lobes: LOBES.feuillu, quads: QUADS_ARBRE, taille: 0.34, h: 0.255, s: 0.46, l: 0.2 },
    { lobes: LOBES.conifere, quads: Math.round(QUADS_ARBRE * 0.7), taille: 0.28, h: 0.35, s: 0.42, l: 0.08 },
    { lobes: LOBES.parasol, quads: Math.round(QUADS_ARBRE * 0.8), taille: 0.32, h: 0.32, s: 0.44, l: 0.16 }
  ];
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(), ax = new THREE.Vector3(0, 1, 0);
  // Arbres détaillés (arbres.js, modèles ez-tree) : de près, chaque arbre devient un vrai arbre, avec tronc, branches
  // et feuilles, choisi selon sa sorte et sa hauteur LiDAR. De loin, il garde sa couronne simple. Sans arbres.js,
  // rien ne change.
  const BIB = window.RENAUDIERE_ARBRES, MODELES = [], ZERO = new THREE.Matrix4().makeScale(0, 0, 0);
  if (BIB) {
    const octets = t => Uint8Array.from(atob(t), ch => ch.charCodeAt(0)).buffer;
    const image = (src, repete) => {
      const t = new THREE.TextureLoader().load(src);
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
      if (repete) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repete[0], repete[1]); }
      return t;
    };
    const geometrie = (g, yCentre) => {
      const pos = Float32Array.from(new Int16Array(octets(g.pos)), v => v / 16000), geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      geo.setAttribute('uv', new THREE.BufferAttribute(Float32Array.from(new Int16Array(octets(g.uv)), v => v / 1024), 2));
      geo.setIndex(new THREE.BufferAttribute(new Uint16Array(octets(g.idx)), 1));
      if (yCentre === undefined) geo.computeVertexNormals();
      else {
        // feuilles : la lumière suit la forme de la couronne, pas chaque feuille
        const nor = new Float32Array(pos.length);
        for (let i = 0; i < pos.length; i += 3) {
          const l = Math.hypot(pos[i], pos[i + 1] - yCentre, pos[i + 2]) || 1;
          nor[i] = pos[i] / l; nor[i + 1] = (pos[i + 1] - yCentre) / l; nor[i + 2] = pos[i + 2] / l;
        }
        geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
      }
      return geo;
    };
    BIB.modeles.forEach(M => {
      const bois = new THREE.MeshStandardMaterial({ map: image(BIB.ecorces[M.ecorce], [M.repeteEcorce[0], M.repeteEcorce[1] * 6]), color: M.sorte === 2 ? 0x241c14 : M.teinteEcorce, roughness: 1, envMapIntensity: 0.3 });
      const feuil = new THREE.MeshStandardMaterial({ map: image(BIB.feuilles[M.feuille]), alphaTest: M.alpha, side: THREE.DoubleSide, roughness: 0.85, envMapIntensity: 0.4 });
      feuil.onBeforeCompile = fm.onBeforeCompile;
      const branches = new THREE.InstancedMesh(geometrie(M.branches), bois, liste.length);
      const feuilles = new THREE.InstancedMesh(geometrie(M.feuilles, (M.basFeuilles + 1) / 2), feuil, liste.length);
      branches.count = feuilles.count = 0;
      branches.castShadow = feuilles.castShadow = ombres; branches.frustumCulled = feuilles.frustumCulled = false;
      feuilles.setColorAt(0, new THREE.Color(0xffffff));
      scene.add(branches, feuilles);
      MODELES.push({ ...M, branches, feuilles, n: 0 });
    });
  }
  const choisirModele = (sorte, h, i, essence) => {
    if (!MODELES.length || essence === 'ombrelle') return -1;
    const taille = h < 10 ? 'Small' : h < 17 ? 'Medium' : 'Large';
    let choix = [];
    if (essence === 'marronnier' || essence === 'chataignier') {
      const pref = essence === 'marronnier' ? 'Marronnier' : 'Chataignier';
      choix = MODELES.map((M, k) => M.nom.startsWith(pref) && M.nom.endsWith(h < 17 ? 'Medium' : 'Large') ? k : -1).filter(k => k >= 0);
      if (!choix.length) choix = MODELES.map((M, k) => M.nom.startsWith(pref) ? k : -1).filter(k => k >= 0);
    }
    if (!choix.length) {
      // les pins parasols (sorte 2) n'ont qu'une taille de modèle
      choix = MODELES.map((M, k) => M.sorte === sorte && (sorte === 2 || M.nom.endsWith(taille)) ? k : -1).filter(k => k >= 0);
    }
    return choix.length ? choix[Math.floor((i * 0.6180339 % 1) * choix.length)] : -1;
  };
  const tronc = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.2, 0.34, 1, 6), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1 }), liste.length);
  tronc.setColorAt(0, new THREE.Color(0x4d3f33));
  let it = 0;
  const especes = [];
  ESPECES.forEach((e, sorte) => {
    const lot = liste.filter(a => (a[4] || 0) === sorte);
    if (!lot.length) return;
    const coeur = new THREE.InstancedMesh(couronneOrganique(e.lobes), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, vertexColors: true }), lot.length);
    const proche = new THREE.InstancedMesh(feuillage(e.quads, e.lobes, e.taille), fm, lot.length);
    const loin = new THREE.InstancedMesh(feuillage(Math.max(tactile ? 16 : 36, Math.round(e.quads * 0.36)), e.lobes, e.taille * 1.22), fm, lot.length);
    const fiches = lot.map(([x, z, h, r, , essence], i) => {
      const y = altitude(x, z), ombrelle = essence === 'ombrelle';
      const rv = ombrelle ? Math.max(r * 1.05, 2.5) : sorte === 1 ? Math.max(r, h * 0.17) : sorte === 2 ? Math.max(r * 1.25, h * 0.32) : Math.max(r * 1.22, h * 0.29);
      // ombrelle : branches basses coupées, on passe dessous (couronne de ~0,9 m d'épaisseur posée vers 2,2 m)
      const ry = ombrelle ? Math.max(0.55, h * 0.16) : sorte === 1 ? h * 0.44 : sorte === 2 ? h * 0.42 : Math.max(rv * 0.95, h * 0.36);
      const cy = ombrelle ? y + h - ry * 0.85 : sorte === 1 ? y + h * 0.56 : y + h - ry * (sorte === 2 ? 0.42 : 0.92);
      const varX = 0.88 + (i * 0.73 % 1) * 0.24, varZ = 0.88 + (i * 0.41 % 1) * 0.24;
      const bas = cy - ry * (sorte === 2 ? 0.2 : sorte === 1 ? 0.55 : 0.65);
      const rt = 0.65 + Math.min(r, 12) * 0.06;
      q.identity();
      m.compose(new THREE.Vector3(x, y + (bas - y) / 2, z), q, new THREE.Vector3(rt, bas - y + 0.5, rt));
      const iTronc = it, mTronc = m.clone();
      tronc.setMatrixAt(it, m);
      tronc.setColorAt(it, new THREE.Color(sorte === 2 ? 0x241c14 : sorte === 1 ? 0x3d3024 : 0x4d3f33));
      it++;
      q.setFromAxisAngle(ax, i * 1.7);
      const mat4 = new THREE.Matrix4().compose(new THREE.Vector3(x, cy, z), q.clone(), new THREE.Vector3(rv * varX, ry, rv * varZ));
      coeur.setMatrixAt(i, mat4);
      const t = i * 0.618 % 1, l = i * 0.37 % 1;
      const teinte = new THREE.Color().setHSL(e.h + t * 0.06, e.s + t * 0.12, e.l + l * 0.08);
      c.copy(teinte).multiplyScalar(0.58); coeur.setColorAt(i, c);
      proche.setColorAt(i, teinte); loin.setColorAt(i, teinte);
      // Pose du modèle détaillé : il fait 1 m de haut, on l'étire à la hauteur LiDAR ; sa largeur suit la couronne mesurée
      const modele = choisirModele(sorte, h, i, essence);
      let pose = null, clair = null;
      if (modele >= 0) {
        const ratio = rv / (MODELES[modele].rayon * h);
        const large = h * THREE.MathUtils.clamp(sorte === 2 ? ratio * 1.18 : ratio, sorte === 2 ? 1.05 : 0.75, sorte === 2 ? 1.55 : 1.4);
        pose = new THREE.Matrix4().compose(new THREE.Vector3(x, y - 0.1, z), q.clone(), new THREE.Vector3(large, h, large));
        clair = new THREE.Color().setHSL(
          sorte === 1 ? 0.35 + t * 0.03 : sorte === 2 ? 0.33 : 0.24 + t * 0.06,
          sorte === 1 ? 0.40 : sorte === 2 ? 0.38 : 0.3,
          sorte === 1 ? 0.28 + l * 0.08 : sorte === 2 ? 0.23 : 0.72 + l * 0.16
        );
      }
      return { x, z, mat4, teinte, iTronc, mTronc, iCoeur: i, modele, pose, clair };
    });
    proche.castShadow = ombres; proche.frustumCulled = loin.frustumCulled = coeur.frustumCulled = false;
    scene.add(coeur, proche, loin);
    especes.push({ proche, loin, coeur, fiches });
  });
  tronc.count = it;
  tronc.castShadow = ombres; tronc.frustumCulled = false;
  scene.add(tronc);
  // Les arbres proches ont tout leur feuillage, les autres une version légère
  let dernierX = 1e9, dernierZ = 1e9;
  majArbres = (px, pz, tout, portee) => {
    if (!tout && Math.hypot(px - dernierX, pz - dernierZ) < 12) return;
    dernierX = px; dernierZ = pz;
    MODELES.forEach(M => { M.n = 0; });
    const cTact = centreDetail(60);
    // Budget : un arbre détaillé pèse environ 10 000 triangles. Dans le périmètre, seuls les plus proches du centre
    // le deviennent (nombre fixé par la qualité), sinon un sous-bois dense ferait chuter l'affichage.
    const candidats = [];
    especes.forEach(({ fiches }) => fiches.forEach(f => {
      f.detail = false;
      if (f.modele < 0) return;
      const d0 = tactile ? Math.hypot(f.x - cTact[0], f.z - cTact[1]) : Math.hypot(f.x - px, f.z - pz);
      if (d0 < (tactile ? Math.min(60, portee) : portee)) candidats.push([d0, f]);
    }));
    candidats.sort((u, v) => u[0] - v[0]);
    const maxi = tout && portee > 1e6 ? 1e9 : Math.round(NIVEAUX[niveau].arbres * (tactile ? 0.12 : 1));
    candidats.slice(0, maxi).forEach(([, f]) => { f.detail = true; });
    especes.forEach(({ proche, loin, coeur, fiches }) => {
      let a = 0, b = 0;
      fiches.forEach(f => {
        const dist = Math.hypot(f.x - px, f.z - pz), pres = dist < portee, detail = f.detail;
        if (MODELES.length) {
          // l'arbre détaillé a son propre tronc : on escamote le tronc et le cœur simples
          tronc.setMatrixAt(f.iTronc, detail ? ZERO : f.mTronc); coeur.setMatrixAt(f.iCoeur, detail ? ZERO : f.mat4);
        }
        if (detail) {
          const M = MODELES[f.modele];
          M.branches.setMatrixAt(M.n, f.pose); M.feuilles.setMatrixAt(M.n, f.pose); M.feuilles.setColorAt(M.n++, f.clair);
        } else if (pres) { proche.setMatrixAt(a, f.mat4); proche.setColorAt(a++, f.teinte); }
        else { loin.setMatrixAt(b, f.mat4); loin.setColorAt(b++, f.teinte); }
      });
      coeur.instanceMatrix.needsUpdate = true;
      proche.count = a; loin.count = b;
      proche.instanceMatrix.needsUpdate = loin.instanceMatrix.needsUpdate = true;
      proche.instanceColor.needsUpdate = loin.instanceColor.needsUpdate = true;
    });
    tronc.instanceMatrix.needsUpdate = true;
    MODELES.forEach(M => {
      M.branches.count = M.feuilles.count = M.n;
      M.branches.instanceMatrix.needsUpdate = M.feuilles.instanceMatrix.needsUpdate = M.feuilles.instanceColor.needsUpdate = true;
    });
  };
}
{
  const ifMat = new THREE.MeshStandardMaterial({ color: 0x3c6238, roughness: 1, map: mat.detailsSol });
  const ifsCones = D.ifs.filter(p => !p[4]);
  const ifsBoules = D.ifs.filter(p => p[4]);
  const placer = (liste, geom, tailleFn, teinteFn) => {
    if (!liste.length) return;
    const matUse = teinteFn ? new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.96, map: mat.detailsSol }) : ifMat;
    const mesh = new THREE.InstancedMesh(geom, matUse, liste.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), ax = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    liste.forEach(([x, z, h, r], i) => {
      const [hf, rf] = tailleFn(x, z, h, r);
      q.setFromAxisAngle(ax, i * 1.9);
      m.compose(new THREE.Vector3(x, altitude(x, z), z), q, new THREE.Vector3(rf, hf, rf));
      mesh.setMatrixAt(i, m);
      if (teinteFn) { teinteFn(c, i); mesh.setColorAt(i, c); }
    });
    mesh.castShadow = ombres; scene.add(mesh);
  };
  const coneGeom = new THREE.LatheGeometry([[0, 0], [0.85, 0], [1, 0.07], [0.78, 0.28], [0.42, 0.62], [0.12, 0.93], [0, 1]].map(p => new THREE.Vector2(p[0], p[1])), 18);
  placer(ifsCones, coneGeom, (x, z) => z > 0 ? [2.35, 0.85] : [1.0, 0.45]);

  // Boules de buis / ifs : silhouette légèrement organique, vraies dimensions (h, r) et nuance par boule
  const bouleGeom = new THREE.IcosahedronGeometry(1, 2);
  const posB = bouleGeom.attributes.position;
  for (let k = 0; k < posB.count; k++) {
    let bx = posB.getX(k), by = posB.getY(k), bz = posB.getZ(k);
    const n = 1 + 0.06 * Math.sin(bx * 6.3 + bz * 4.1) + 0.05 * Math.cos(by * 7.2 - bx * 3.5);
    const y0 = Math.max(0, (by + 0.82) / 1.82); // base aplatie posée au sol, sommet à y=1
    posB.setXYZ(k, bx * n, y0 * n, bz * n);
  }
  bouleGeom.computeVertexNormals();
  placer(ifsBoules, bouleGeom, (x, z, h, r) => [
    THREE.MathUtils.clamp(h || 0.95, 0.5, 2.0),
    THREE.MathUtils.clamp(r || 0.75, 0.4, 1.35)
  ], (c, i) => c.setHex(0x3c6238).multiplyScalar(0.88 + (i * 0.618 % 1) * 0.16));

  // Bordures en boules basses du potager (buis / lavande)
  if ((D.bordures_boules || []).length) {
    placer(D.bordures_boules, bouleGeom, (x, z, h, r) => [h || 0.55, r || 0.45],
      (c, i) => c.setHSL(0.26 + (i * 0.29 % 1) * 0.04, 0.30, 0.27 + (i * 0.53 % 1) * 0.05));
  }

  // Buissons et massifs d'arbustes : couronne multi-lobes basse posée au sol
  if ((D.buissons || []).length) {
    const lobesBuisson = [
      [0.0, 0.48, 0.0, 0.64, 0.52, 0.64],
      [0.42, 0.36, 0.20, 0.52, 0.42, 0.50],
      [-0.40, 0.38, 0.26, 0.50, 0.42, 0.48],
      [0.18, 0.34, -0.42, 0.48, 0.40, 0.48],
      [-0.28, 0.32, -0.34, 0.46, 0.38, 0.46]
    ];
    const parts = lobesBuisson.map(([cx, cy, cz, rx, ry, rz]) => {
      const g = new THREE.IcosahedronGeometry(1, 2);
      const p = g.attributes.position;
      for (let k = 0; k < p.count; k++) {
        const vx = p.getX(k), vy = p.getY(k), vz = p.getZ(k);
        const f = 1 + 0.11 * Math.sin(vx * 5.2 + vz * 4.7) + 0.08 * Math.cos(vy * 6.1);
        p.setXYZ(k, cx + vx * rx * f, Math.max(-0.04, cy + vy * ry * f), cz + vz * rz * f);
      }
      g.computeVertexNormals();
      return g;
    });
    const buissonGeom = mergeGeometries(parts);
    const buissonMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, map: mat.detailsSol });
    const mesh = new THREE.InstancedMesh(buissonGeom, buissonMat, D.buissons.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), ax = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    D.buissons.forEach(([x, z, h, r], i) => {
      q.setFromAxisAngle(ax, i * 2.3);
      const ry = Math.max(0.5, h || 1.6), rx = Math.max(0.45, r || 1.4);
      m.compose(new THREE.Vector3(x, altitude(x, z) - 0.05, z), q, new THREE.Vector3(rx, ry, rx));
      mesh.setMatrixAt(i, m);
      c.setHSL(0.25 + (i * 0.41 % 1) * 0.07, 0.30 + (i * 0.23 % 1) * 0.12, 0.21 + (i * 0.618 % 1) * 0.09);
      mesh.setColorAt(i, c);
    });
    mesh.castShadow = ombres; scene.add(mesh);
  }

  // Pergolas à arceaux métalliques indépendants (arcades du potager) + rosiers grimpants aux pieds (~1,5 m)
  if ((D.pergolas || []).length) {
    const metalM = new THREE.MeshStandardMaterial({ color: 0x2f3b35, roughness: 0.7, metalness: 0.4 });
    const tubes = [];
    const pieds = [];
    const qTube = new THREE.Quaternion(), haut = new THREE.Vector3(0, 1, 0);
    const seg = (a, b, rad) => {
      const dir = new THREE.Vector3().subVectors(b, a), len = dir.length();
      if (len < 0.02) return;
      const g = new THREE.CylinderGeometry(rad, rad, len, 6);
      qTube.setFromUnitVectors(haut, dir.clone().normalize());
      g.applyQuaternion(qTube);
      const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
      g.translate(mid.x, mid.y, mid.z);
      tubes.push(g);
    };
    D.pergolas.forEach(pg => {
      const larg = pg.largeur || 3.5, h = pg.hauteur || 2.5, demi = larg / 2;
      for (let i = 0; i < pg.points.length - 1; i++) {
        const [ax, az] = pg.points[i], [bx, bz] = pg.points[i + 1];
        const len = Math.hypot(bx - ax, bz - az);
        if (len < 1) continue;
        const ux = (bx - ax) / len, uz = (bz - az) / len, nx = -uz, nz = ux;
        const nArc = Math.max(2, Math.round(len / 3.4) + 1);
        for (let k = 0; k < nArc; k++) {
          const t = k / (nArc - 1), cx = ax + (bx - ax) * t, cz = az + (bz - az) * t;
          const gx = cx + nx * demi, gz = cz + nz * demi, dx = cx - nx * demi, dz = cz - nz * demi;
          const yg = altitude(gx, gz), yd = altitude(dx, dz), yc = altitude(cx, cz);
          const pG0 = new THREE.Vector3(gx, yg - 0.1, gz), pG1 = new THREE.Vector3(gx, yg + h * 0.86, gz);
          const pD0 = new THREE.Vector3(dx, yd - 0.1, dz), pD1 = new THREE.Vector3(dx, yd + h * 0.86, dz);
          const pC = new THREE.Vector3(cx, yc + h, cz);
          seg(pG0, pG1, 0.032); seg(pD0, pD1, 0.032); seg(pG1, pC, 0.028); seg(pD1, pC, 0.028);
          pieds.push([gx, yg, gz], [dx, yd, dz]);
        }
      }
    });
    if (tubes.length) {
      const o = new THREE.Mesh(mergeGeometries(tubes), metalM);
      o.castShadow = ombres; scene.add(o);
    }
    // Rosiers grimpants le long des pieds d'arceaux (jusqu'à ~1,5 m)
    if (pieds.length) {
      const lobesRosier = [
        [0.0, 0.28, 0.0, 0.28, 0.30, 0.28],
        [0.08, 0.62, -0.05, 0.24, 0.32, 0.24],
        [-0.07, 0.98, 0.06, 0.22, 0.30, 0.22],
        [0.05, 1.32, 0.04, 0.19, 0.26, 0.19]
      ];
      const partsR = lobesRosier.map(([cx, cy, cz, rx, ry, rz]) => {
        const g = new THREE.IcosahedronGeometry(1, 1);
        const p = g.attributes.position;
        for (let k = 0; k < p.count; k++) {
          const vx = p.getX(k), vy = p.getY(k), vz = p.getZ(k);
          const f = 1 + 0.15 * Math.sin(vx * 6 + vz * 5) + 0.1 * Math.cos(vy * 7);
          p.setXYZ(k, cx + vx * rx * f, Math.max(0, cy + vy * ry * f), cz + vz * rz * f);
        }
        g.computeVertexNormals();
        return g;
      });
      const rosierMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, map: mat.detailsSol });
      const rosiers = new THREE.InstancedMesh(mergeGeometries(partsR), rosierMat, pieds.length);
      const fleurGeom = new THREE.IcosahedronGeometry(0.065, 0);
      const fleurMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.75 });
      const N_FL = 7;
      const fleurs = new THREE.InstancedMesh(fleurGeom, fleurMat, pieds.length * N_FL);
      const m = new THREE.Matrix4(), q = new THREE.Quaternion(), ax = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
      const palettes = [0xe88ca5, 0xf2b5c4, 0xf7e9e4, 0xd95f82];
      let fi = 0;
      pieds.forEach(([px, py, pz], i) => {
        const hR = 0.65 + (i * 0.37 % 1) * 0.95; // ~1 m à ~2,4 m selon l'âge du rosier (Hugues, 20 nov. 2026)
        q.setFromAxisAngle(ax, i * 2.1);
        m.compose(new THREE.Vector3(px, py, pz), q, new THREE.Vector3(1, hR, 1));
        rosiers.setMatrixAt(i, m);
        c.setHSL(0.28 + (i * 0.23 % 1) * 0.04, 0.38, 0.22 + (i * 0.41 % 1) * 0.06);
        rosiers.setColorAt(i, c);
        for (let k = 0; k < N_FL; k++) {
          const ang = i * 1.9 + k * 2.39996;
          const yf = (0.35 + (k / N_FL) * 1.05) * hR;
          const rf = 0.21 + (k % 2) * 0.06;
          m.compose(new THREE.Vector3(px + Math.cos(ang) * rf, py + yf, pz + Math.sin(ang) * rf), q, new THREE.Vector3(1, 1, 1));
          fleurs.setMatrixAt(fi, m);
          fleurs.setColorAt(fi, new THREE.Color(palettes[(i + k) % palettes.length]));
          fi++;
        }
      });
      rosiers.castShadow = ombres;
      scene.add(rosiers, fleurs);
    }
  }

  // Potager de l'été 2017 : un rang = des plants posés le long de la ligne, forme et teinte selon la culture
  if ((D.cultures || []).length) {
    const CULT = {
      courgettes: { pas: 0.9, r: 0.5, h: 0.5, teinte: [0.27, 0.42, 0.22], fruit: 0xe0b020, nFruit: 1, rf: 0.07 },
      persil: { pas: 0.32, r: 0.18, h: 0.3, teinte: [0.30, 0.55, 0.30] },
      potirons: { pas: 1.1, r: 0.7, h: 0.45, teinte: [0.26, 0.38, 0.24], fruit: 0xd9731c, nFruit: 1, rf: 0.2 },
      rhubarbe: { pas: 1.0, r: 0.6, h: 0.75, teinte: [0.25, 0.45, 0.26], fruit: 0xa8323c, nFruit: 2, rf: 0.04 },
      groseilliers: { pas: 1.2, r: 0.55, h: 1.2, teinte: [0.26, 0.36, 0.22], fruit: 0xc8202c, nFruit: 6, rf: 0.035 },
      framboisiers: { pas: 0.45, r: 0.32, h: 1.6, teinte: [0.25, 0.40, 0.26], fruit: 0xc2304a, nFruit: 3, rf: 0.03 }
    };
    const plantGeom = new THREE.IcosahedronGeometry(1, 3);
    const pp = plantGeom.attributes.position;
    for (let k = 0; k < pp.count; k++) {
      const vx = pp.getX(k), vy = pp.getY(k), vz = pp.getZ(k);
      const f = 1 + 0.14 * Math.sin(vx * 6.1 + vz * 5.3) + 0.08 * Math.cos(vy * 5.7);
      pp.setXYZ(k, vx * f, Math.max(0, (vy + 0.85) / 1.85) * (1 + 0.06 * Math.sin(vx * 4 + vz * 3)), vz * f);   // dôme posé au sol, sommet à ~1
    }
    plantGeom.computeVertexNormals();
    const plants = [], fruits = [];
    D.cultures.forEach(rg => {
      const C = CULT[rg.culture]; if (!C) return;
      for (let i = 0; i < rg.points.length - 1; i++) {
        const [ax, az] = rg.points[i], [bx, bz] = rg.points[i + 1], len = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(len / C.pas));
        for (let k = 0; k <= n; k++) {
          const t = k / n, j = (plants.length * 0.618) % 1;
          const x = ax + (bx - ax) * t + (j - 0.5) * 0.12, z = az + (bz - az) * t + ((j * 7) % 1 - 0.5) * 0.12;
          const hh = (rg.hauteur || C.h) * (0.85 + j * 0.3), rr = C.r * (0.85 + ((j * 3) % 1) * 0.3);
          plants.push([x, z, hh, rr, C, j]);
          for (let f = 0; f < (C.nFruit || 0); f++) {
            const a = j * 6.28 + f * 2.4, d = rr * (0.55 + (f % 2) * 0.3);
            fruits.push([x + Math.cos(a) * d, z + Math.sin(a) * d, C.fruit === 0xd9731c ? C.rf : hh * (0.35 + 0.5 * ((f * 0.37 + j) % 1)), C.rf, C.fruit]);
          }
        }
      }
    });
    const mP = new THREE.Matrix4(), qP = new THREE.Quaternion(), axP = new THREE.Vector3(0, 1, 0), cP = new THREE.Color();
    const meshP = new THREE.InstancedMesh(plantGeom, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, map: mat.detailsSol }), plants.length);
    plants.forEach(([x, z, hh, rr, C, j], i) => {
      qP.setFromAxisAngle(axP, j * 6.28);
      mP.compose(new THREE.Vector3(x, altitude(x, z) - 0.03, z), qP, new THREE.Vector3(rr, hh, rr));
      meshP.setMatrixAt(i, mP);
      cP.setHSL(C.teinte[0] + (j - 0.5) * 0.03, C.teinte[1], C.teinte[2] + (j - 0.5) * 0.05);
      meshP.setColorAt(i, cP);
    });
    meshP.castShadow = ombres; scene.add(meshP);
    if (fruits.length) {
      const meshF = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6 }), fruits.length);
      fruits.forEach(([x, z, yf, rf, coul], i) => {
        mP.compose(new THREE.Vector3(x, altitude(x, z) + yf, z), qP.identity(), new THREE.Vector3(rf, rf * (coul === 0xd9731c ? 0.75 : 1), rf));
        meshF.setMatrixAt(i, mP); meshF.setColorAt(i, cP.setHex(coul));
      });
      scene.add(meshF);
    }
  }

  // Portillons de bois (passage dans la haie de buis de la piscine) : deux vantaux à claire-voie
  (D.portillons || []).forEach(pt => {
    const [[ax, az], [bx, bz]] = [pt.points[0], pt.points[pt.points.length - 1]];
    const len = Math.hypot(bx - ax, bz - az), ang = Math.atan2(bz - az, bx - ax), h = pt.hauteur || 1.2;
    const boisM = new THREE.MeshStandardMaterial({ color: 0x7a5a3a, roughness: 0.9 });
    const g = [];
    const lv = len / 2 - 0.04;
    [0, 1].forEach(s => {
      const cx = s ? len - lv / 2 - 0.02 : lv / 2 + 0.02;
      [0.12, h - 0.1].forEach(yy => { const b = new THREE.BoxGeometry(lv, 0.08, 0.05); b.translate(cx, yy, 0); g.push(b); });
      for (let k = 0; k < 5; k++) { const b = new THREE.BoxGeometry(0.07, h - 0.05, 0.04); b.translate(cx - lv / 2 + 0.05 + k * (lv - 0.1) / 4, h / 2, 0); g.push(b); }
    });
    [0, len].forEach(xx => { const b = new THREE.BoxGeometry(0.12, h + 0.15, 0.12); b.translate(xx, (h + 0.15) / 2, 0); g.push(b); });
    const o = new THREE.Mesh(mergeGeometries(g), boisM);
    o.position.set(ax, Math.min(altitude(ax, az), altitude(bx, bz)), az);
    o.rotation.y = -ang;
    o.castShadow = ombres; scene.add(o);
  });

  // Tunnels végétaux (ex. allée du jardin : extérieur taillé plat sur les côtés et le toit, arche arrondie à l'intérieur)
  if ((D.tunnels || []).length) {
    const tunMat = new THREE.MeshStandardMaterial({ color: 0x3f6a30, roughness: 1, map: mat.detailsSol });
    D.tunnels.forEach(tn => {
      const [a, b] = tn.points, len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 1) return;
      const demiInt = Math.max(1.2, (tn.largeur || 3.2) / 2);
      const ep = 0.85;
      const demiExt = demiInt + ep;
      const hExt = tn.hauteur || 3.8;
      const hPied = 1.65;
      const hClef = Math.min(hExt - 0.65, 3.0);
      // Coupe transversale relative au sol (y = 0) : rectangle plat à l'extérieur, arche voûtée à l'intérieur
      const sh = new THREE.Shape();
      sh.moveTo(-demiExt, -0.5);
      sh.lineTo(-demiExt, hExt);
      sh.lineTo(demiExt, hExt);
      sh.lineTo(demiExt, -0.5);
      sh.lineTo(demiInt, -0.5);
      sh.lineTo(demiInt, hPied);
      const N_ARC = 18;
      for (let i = 1; i <= N_ARC; i++) {
        const ang = (i / N_ARC) * Math.PI; // 0 (droite) -> PI (gauche)
        sh.lineTo(Math.cos(ang) * demiInt, hPied + Math.sin(ang) * (hClef - hPied));
      }
      sh.lineTo(-demiInt, -0.5);
      sh.closePath();

      const steps = Math.max(2, Math.ceil(len / 2));
      const g = new THREE.ExtrudeGeometry(sh, { depth: len, bevelEnabled: false, steps });
      // Suivre l'élévation du terrain le long de l'axe du tunnel
      const posT = g.attributes.position;
      for (let k = 0; k < posT.count; k++) {
        const t = THREE.MathUtils.clamp(posT.getZ(k) / len, 0, 1);
        posT.setY(k, posT.getY(k) + altitude(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t));
      }
      // Orienter l'axe +Z de l'extrusion le long de (b - a)
      const angle = Math.atan2(b[0] - a[0], b[1] - a[1]);
      g.rotateY(angle);
      g.translate(a[0], 0, a[1]);
      g.computeVertexNormals();
      const o = new THREE.Mesh(g, tunMat);
      o.castShadow = ombres;
      o.receiveShadow = true;
      scene.add(o);
    });
  }
}

// --- Marcher ---------------------------------------------------------------------------------
const VUES = {
  sud: { x: -4, z: 66, cap: 0.06, tangage: 0.14 },
  'sud-ouest': { x: -25, z: 25, cap: -0.8, tangage: 0.34 },
  nord: { x: -6, z: -50, cap: 3.28, tangage: 0.13 },
  porte: { x: -2.2, z: -21, cap: 3.28, tangage: 0.22 },
  'sud-face': { x: 2, z: 58, cap: 0.02, tangage: 0.2 },
  est: { x: 42, z: -4, cap: 1.5, tangage: 0.28 },
  ouest: { x: -42, z: 2, cap: -1.5, tangage: 0.24 },
  chapelle: { x: -50, z: 33, cap: 0.33, tangage: 0.16 },  // à 36 m, dégagée : un arbre en (-66,13) masquait la vue depuis (-74,37)
  'basse-cour': { x: -18, z: -69, cap: -1.35, tangage: 0.12 },
  ecuries: { x: 10, z: -64, cap: -2.25, tangage: 0.14 },  // cour nord-ouest : façade ouest, porche et tourelle dégagés
  grille: { x: -276, z: -35, cap: -0.77, tangage: 0.12 },  // depuis la route au sud-ouest : piliers de la grille et maison dégagés
  caves: { x: 26, z: -76, cap: -2.8, tangage: 0.15 },
  chenil: { x: -67, z: -48, cap: -2.3, tangage: 0.15 }
};
const DEPART = VUES.sud;
// Deux façons de se déplacer. Vue stratégique, comme dans un jeu de bataille : on survole le domaine
// autour d'un point. À pied : on marche à hauteur d'homme. La vue stratégique est celle de départ.
const moi = { ...DEPART, ciel: true, distance: 190, inclinaison: 0.72, azimut: 0 };
Object.assign(moi, { x: -2, z: 8 });
const hauteurVue = () => moi.ciel ? moi.distance * Math.sin(moi.inclinaison) : 1.7;
let cible = null;
// Transition fluide entre deux points de vue (boutons de l'interface)
let transition = null;
const ecartAngle = (a, b) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
function allerVers(etat) {
  const depuis = { ...moi };
  const vers = { ...moi, ...etat };
  if (vers.ciel && !moi.ciel) {
    depuis.azimut = moi.cap;
    if (etat.azimut === undefined) vers.azimut = moi.cap;
  }
  if (!vers.ciel && moi.ciel) {
    depuis.cap = moi.azimut;
    if (etat.cap === undefined) vers.cap = moi.azimut;
  }
  vers.cap = depuis.cap + ecartAngle(depuis.cap, vers.cap);
  vers.azimut = depuis.azimut + ecartAngle(depuis.azimut, vers.azimut);
  moi.ciel = vers.ciel;
  transition = { depuis, vers, t: 0, duree: 1.4 };
  cible = null;
  majVue();
}
const touches = new Set(), baton = { x: 0, y: 0 };
const dedans = (x, z, c) => {
  let r = false;
  for (let i = 0, j = c.length - 1; i < c.length; j = i++)
    if ((c[i][1] > z) !== (c[j][1] > z) && x < (c[j][0] - c[i][0]) * (z - c[i][1]) / (c[j][1] - c[i][1]) + c[i][0]) r = !r;
  return r;
};
const bloque = (x, z) => D.batiments.some(b => dedans(x, z, b.contour)) || D.eaux.some(e => dedans(x, z, e.contour))
  || x < T.ouest + 3 || x > T.est - 3 || z < T.nord + 3 || z > T.sud - 3;
addEventListener('keydown', e => {
  touches.add(e.code); transition = null;
  if (e.code === 'Space') { basculer(); e.preventDefault(); }
});
addEventListener('keyup', e => touches.delete(e.code));
addEventListener('blur', () => touches.clear());

const surface = renderer.domElement;
let glisse = null;
surface.addEventListener('pointerdown', e => { transition = null; pointeurs.set(e.pointerId, [e.clientX, e.clientY]); pince = 0; glisse = { id: e.pointerId, x: e.clientX, y: e.clientY }; surface.setPointerCapture(e.pointerId); });
const pointeurs = new Map();
let pince = 0;
surface.addEventListener('pointermove', e => {
  if (pointeurs.has(e.pointerId)) pointeurs.set(e.pointerId, [e.clientX, e.clientY]);
  if (pointeurs.size === 2) {
    const [[ax, ay], [bx, by]] = pointeurs.values(), ecart = Math.hypot(ax - bx, ay - by);
    if (pince) {
      if (moi.ciel) {
        moi.distance = THREE.MathUtils.clamp(moi.distance * pince / ecart, 5, 900);
      } else {
        if (ecart < pince * 0.72) basculer();
      }
    }
    pince = ecart; return;
  }
  if (!glisse || glisse.id !== e.pointerId) return;
  const dx = e.clientX - glisse.x, dy = e.clientY - glisse.y;
  if (moi.ciel) {
    moi.azimut -= dx * 0.0045;
    moi.inclinaison = THREE.MathUtils.clamp(moi.inclinaison + dy * 0.0035, 0.14, 1.45);
  } else {
    moi.cap -= dx * 0.0042;
    moi.tangage = THREE.MathUtils.clamp(moi.tangage - dy * 0.0034, -1.3, 1.1);
  }
  glisse.x = e.clientX; glisse.y = e.clientY;
});
surface.addEventListener('wheel', e => {
  e.preventDefault(); transition = null;
  if (!moi.ciel) { if (e.deltaY > 0) basculer(); return; }
  const dy = e.deltaMode === 1 ? e.deltaY * 32 : e.deltaMode === 2 ? e.deltaY * 400 : e.deltaY;
  moi.distance = THREE.MathUtils.clamp(moi.distance * Math.exp(dy * 0.0032), 5, 900);
}, { passive: false });
// Double-clic : on file vers ce point, en vue stratégique comme à pied
surface.addEventListener('dblclick', e => {
  transition = null;
  const p = pointSol(e.clientX, e.clientY);
  if (p) cible = { x: p.x, z: p.z };
});
function pointSol(sx, sy) {
  const v = new THREE.Vector3(sx / innerWidth * 2 - 1, -sy / innerHeight * 2 + 1, 0.5).unproject(camera).sub(camera.position).normalize();
  const o = camera.position.clone();
  for (let d = 2; d < 2500; d += Math.max(1.5, d * 0.02)) {
    const x = o.x + v.x * d, z = o.z + v.z * d;
    if (x < T.ouest || x > T.est || z < T.nord || z > T.sud) continue;
    if (o.y + v.y * d <= altitude(x, z)) return { x, z };
  }
  return null;
}
function basculer() {
  moi.ciel = !moi.ciel;
  cible = null;
  if (moi.ciel) { moi.azimut = moi.cap; moi.distance = Math.max(moi.distance, 90); moi.inclinaison = 0.72; }
  else {
    // On descend là où l'on regarde, sur un endroit libre
    moi.cap = moi.azimut; moi.tangage = 0.05;
    for (let i = 0; i < 40 && bloque(moi.x, moi.z); i++) { moi.x += Math.sin(moi.azimut) * 2; moi.z += Math.cos(moi.azimut) * 2; }
  }
  majVue();
}
surface.addEventListener('pointerup', e => { pointeurs.delete(e.pointerId); pince = 0; glisse = null; });
surface.addEventListener('pointercancel', e => { pointeurs.delete(e.pointerId); pince = 0; glisse = null; });

const rond = document.getElementById('baton'), bouton = document.getElementById('bouton-baton');
const bouge = e => {
  const r = rond.getBoundingClientRect(), t = e.targetTouches[0];
  let dx = t.clientX - (r.left + r.width / 2), dy = t.clientY - (r.top + r.height / 2);
  const d = Math.hypot(dx, dy), m = r.width / 2;
  if (d > m) { dx *= m / d; dy *= m / d; }
  baton.x = dx / m; baton.y = dy / m;
  bouton.style.transform = `translate(${dx}px,${dy}px)`;
  e.preventDefault();
};
rond.addEventListener('touchstart', bouge, { passive: false });
rond.addEventListener('touchmove', bouge, { passive: false });
rond.addEventListener('touchend', () => { baton.x = baton.y = 0; bouton.style.transform = ''; });

// Le bouton « Marcher ici / Vue stratégique » n'est plus dans l'interface (Espace ou pincement à la place)
const bVue = document.getElementById('b-vue');
function majVue() { if (bVue) bVue.textContent = moi.ciel ? 'Marcher ici' : 'Vue stratégique'; }
majVue();

// --- Interface : aide repliable, points de vue, ambiances, visite guidée ---------------------------
// Aide : le bouton ? affiche/masque les raccourcis
document.getElementById('b-aide').onclick = () => {
  const a = document.getElementById('aide');
  a.hidden = !a.hidden;
};
// Centres réels issus de donnees.js (D.eaux) pour les vues « Étangs » et « Douve & Parc »
const centreEau = nom => {
  const e = D.eaux.find(e => e.nom === nom) || D.eaux.find(e => e.nom.startsWith(nom));
  const c = e.contour;
  return [c.reduce((a, p) => a + p[0], 0) / c.length, c.reduce((a, p) => a + p[1], 0) / c.length];
};
const centreEtangs = (() => {
  const etangs = D.eaux.filter(e => e.nom.startsWith('Étang'));
  const c = etangs.flatMap(e => e.contour);
  return [c.reduce((a, p) => a + p[0], 0) / c.length, c.reduce((a, p) => a + p[1], 0) / c.length];
})();
const vueEtangs = () => { const [x, z] = centreEtangs; allerVers({ x, z, ciel: true, distance: 175, inclinaison: 0.9, azimut: 0 }); };
const vueDouve = () => { const [x, z] = centreEau('Douve'); allerVers({ x, z, ciel: true, distance: 120, inclinaison: 0.85, azimut: 0 }); };
// Barre de raccourcis caméra, repliable dans un tiroir discret
const POINTS_DE_VUE = [
  ['Vue stratégique', () => allerVers({ x: -2, z: 8, ciel: true, distance: 190, inclinaison: 0.72, azimut: 0 })],
  ['Cour nord · Porte d\'entrée', () => allerVers({ ...VUES.porte, ciel: false })],
  ['Terrasse sud & ifs', () => allerVers({ ...VUES.sud, ciel: false })],
  ['Chapelle', () => allerVers({ ...VUES.chapelle, ciel: false })],
  ['Écuries & potager', () => allerVers({ ...VUES.ecuries, ciel: false })],
  ['Basse Cour', () => allerVers({ ...VUES['basse-cour'], ciel: false })],
  ['Maison de la Grille', () => allerVers({ ...VUES.grille, ciel: false })],
  ['Étangs', vueEtangs]
];
// Les boutons de points de vue sont toujours visibles, en bas à droite
const listeVues = document.getElementById('liste-vues');
POINTS_DE_VUE.forEach(([nom, action]) => {
  const b = document.createElement('button');
  b.textContent = nom;
  b.onclick = () => { ouvrirVisite(false); action(); };
  listeVues.appendChild(b);
});
// Sélecteur d'ambiance lumineuse
const listeAmbiances = document.getElementById('liste-ambiances');
Object.keys(AMBIANCES).forEach(nom => {
  const b = document.createElement('button');
  b.textContent = nom;
  if (nom === 'Plein soleil') b.classList.add('actif');
  b.onclick = () => { appliquerAmbiance(nom); listeAmbiances.hidden = true; };
  listeAmbiances.appendChild(b);
});
document.getElementById('b-lumiere').onclick = () => {
  const a = document.getElementById('liste-ambiances');
  a.hidden = !a.hidden;
};
// Visite guidée : textes issus de sources/textes/visite-guidee.md uniquement
const ETAPES_VISITE = [
  { titre: 'Le château', texte: '14e-15e siècle : la famille Turpin, dont Guy Turpin trésorier du Duc d\'Anjou, y bâtit un premier manoir. Acquisition en 1460 par René du Hallay, puis reconstruction du manoir vers 1540 : corps de logis, pavillon est et tour d\'escalier au sud. 1830-1842 : Yorick Rivault confie à l\'architecte Delarue la rénovation (chapelle néo-romane, deux tours rondes à l\'ouest, tour octogonale). 1991 : inscription ISMH des façades, de la toiture et de la chapelle.', vue: () => allerVers({ ...VUES['sud-face'], ciel: false }) },
  { titre: 'La chapelle', texte: '1840 : construction d\'une chapelle néo-romane par la famille Rivault, dédiée à Saint Louis et Saint René (en l\'honneur de la famille d\'Orvault). Cloche des fonderies Bollée (Le Mans), baptisée Adrienne en 1842. Vitraux remarquables de l\'école des Vitraux du Mans, qui racontent l\'histoire de Saint Louis.', vue: () => allerVers({ ...VUES.chapelle, ciel: false }) },
  { titre: 'Les communs (écuries)', texte: 'Construits en 1840, avec les rénovations de Delarue. Enduit coloré par le sable rouge local (pierre de roussard). Écurie, sellerie, garage à voitures.', vue: () => allerVers({ ...VUES.ecuries, ciel: false }) },
  { titre: 'La basse cour', texte: 'Longère du 15e siècle, avec four à pain.', vue: () => allerVers({ ...VUES['basse-cour'], ciel: false }) },
  { titre: 'La douve et le parc', texte: 'Vue sur le parc arboré et les étangs, alimentés par plusieurs sources. Un texte de 1616 décrit un « grand bâtiment d\'habitation avec haute et basse cour, parc clos de murs, étangs et viviers ».', vue: vueDouve }
];
let etapeVisite = 0;
const ficheVisite = document.getElementById('fiche-visite');
const boutonVisite = document.getElementById('b-visite');
function ouvrirVisite(ouvert) {
  ficheVisite.hidden = !ouvert;
  document.body.classList.toggle('visite-active', ouvert);
  boutonVisite.classList.toggle('actif', ouvert);
}
function montrerEtape(i) {
  etapeVisite = (i + ETAPES_VISITE.length) % ETAPES_VISITE.length;
  const e = ETAPES_VISITE[etapeVisite];
  document.getElementById('titre-etape').textContent = e.titre;
  document.getElementById('texte-etape').textContent = e.texte;
  document.getElementById('numero-etape').textContent = (etapeVisite + 1) + ' / ' + ETAPES_VISITE.length;
  document.getElementById('etape-suivante').textContent =
    etapeVisite === ETAPES_VISITE.length - 1 ? 'Fin · Cour nord →' : 'Suivant →';
  e.vue();
}
boutonVisite.onclick = () => {
  const ouvrir = ficheVisite.hidden;
  ouvrirVisite(ouvrir);
  if (ouvrir) montrerEtape(0);
};
document.getElementById('fermer-visite').onclick = () => ouvrirVisite(false);
document.getElementById('etape-precedente').onclick = () => montrerEtape(etapeVisite - 1);
// À la fin de la visite, « Fin · Cour nord → » ramène au château, côté façade nord (cour nord)
document.getElementById('etape-suivante').onclick = () => {
  if (etapeVisite === ETAPES_VISITE.length - 1) {
    ouvrirVisite(false);
    allerVers({ ...VUES.nord, ciel: false });
  } else montrerEtape(etapeVisite + 1);
};
addEventListener('keydown', e => {
  if (e.code === 'Escape') {
    ouvrirVisite(false);
    document.getElementById('aide').hidden = true;
    listeAmbiances.hidden = true;
  }
});

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

// Export de la scène au format glTF (.glb), lisible par Blender, Unity, Godot, Unreal, Babylon.js
async function exporterGlb() {
  const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
  const cachees = [ciel, herbes, ...ETANGS.map(e => e.r)].filter(Boolean);
  majArbres(moi.x, moi.z, true, 1e9);
  // Un groupe d'arbres vide écrirait un bloc vide dans le fichier : on l'écarte pendant l'export
  scene.traverse(o => { if (o.isInstancedMesh && o.count === 0) cachees.push(o); });
  cachees.forEach(o => { o.userData.etaitVisible = o.visible; o.parent.remove(o); });
  try { return await new GLTFExporter().parseAsync(scene, { binary: true }); }
  finally { cachees.forEach(o => scene.add(o)); majArbres(...centreDetail(NIVEAUX[niveau].portee), true, NIVEAUX[niveau].portee); }
}
const lieu = document.getElementById('lieu');
function nomProche() {
  let best = null, d = 30;
  D.batiments.filter(b => b.domaine).forEach(b => {
    const c = b.contour, cx = c.reduce((a, p) => a + p[0], 0) / c.length, cz = c.reduce((a, p) => a + p[1], 0) / c.length;
    const v = Math.hypot(cx - moi.x, cz - moi.z);
    if (v < d) { d = v; best = b.nom; }
  });
  return best || '';
}

// --- Herbe : des brins autour du promeneur, seulement là où la photo montre de l'herbe -----------
let herbes = null, herbeX = 1e9, herbeZ = 1e9, lecture = null;
const couleurHerbe = new THREE.Color();
function creerHerbe(img) {
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0);
  lecture = g.getImageData(0, 0, c.width, c.height);
  // Une touffe de 4 brins fins et courbés ; sa couleur vient de la photo à cet endroit
  const pos = [], cou = [], ind = [];
  [[0, 0, 0, 1], [0.05, 0.03, 1.3, 0.8], [-0.04, 0.05, 2.5, 0.9], [0.02, -0.05, 4.1, 0.7]].forEach(([x, z, r, h]) => {
    const k = pos.length / 3, c = Math.cos(r), s = Math.sin(r), P = (l, y, f) => {
      const a = l * 0.012 + f * 0.05; pos.push(x + a * c - f * 0 , y * h, z + a * s + f * 0.05 * (c));
    };
    P(-1, 0, 0); P(1, 0, 0); P(-0.7, 0.13, 0.25); P(0.7, 0.13, 0.25); P(0, 0.3, 1);
    cou.push(0.72, 0.72, 0.72, 0.72, 0.72, 0.72, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95, 1.2, 1.2, 1.15);
    ind.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4);
  });
  const b = new THREE.BufferGeometry();
  b.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  b.setAttribute('normal', new THREE.Float32BufferAttribute(pos.flatMap((_, i) => i % 3 === 1 ? 1 : 0), 3));
  b.setAttribute('color', new THREE.Float32BufferAttribute(cou, 3));
  b.setIndex(ind);
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.95, side: THREE.DoubleSide, envMapIntensity: 0.25 });
  herbes = new THREE.InstancedMesh(b, m, HERBES); herbes.frustumCulled = false; herbes.receiveShadow = ombres;
  herbes.setColorAt(0, new THREE.Color(0xffffff));
  scene.add(herbes);
}
const estHerbe = (x, z) => {
  const u = (x - T.ouest) / (T.est - T.ouest), v = (z - T.nord) / (T.sud - T.nord);
  if (u < 0 || u >= 1 || v < 0 || v >= 1) return false;
  const i = (Math.floor(v * lecture.height) * lecture.width + Math.floor(u * lecture.width)) * 4, d = lecture.data;
  const l = (d[i] * 0.3 + d[i + 1] * 0.6 + d[i + 2] * 0.1) / 255;
  return l < 0.62 && l > 0.14;
};
// Centre de la zone détaillée (herbe, arbres complets). À pied, on ne voit que devant soi : le disque de rayon r est
// poussé vers l'avant, dans l'axe du regard, pour couvrir le champ de vision au lieu de détailler aussi ce qui est
// derrière. Le promeneur reste dans le disque, à un quart de rayon du bord. En vue stratégique, on regarde le point
// survolé : le disque reste centré dessus.
function centreDetail(r) {
  if (moi.ciel) return [moi.x, moi.z];
  return [moi.x - Math.sin(moi.cap) * r * 0.75, moi.z - Math.cos(moi.cap) * r * 0.75];
}
// Hugues, 10 nov. 2026 : l'herbe en brins apporte peu ; elle est coupée pour laisser la place aux arbres
const HERBE_ACTIVE = false;
function placerHerbe() {
  if (!HERBE_ACTIVE) { herbes.count = 0; herbes.visible = false; return; }
  const rayon = tactile ? 30 : 57, m = new THREE.Matrix4(), q = new THREE.Quaternion(), ax = new THREE.Vector3(0, 1, 0), s = new THREE.Vector3(), p = new THREE.Vector3();
  let k = 0, i = 0;
  // Grille serrée : l'herbe est aussi dense qu'avant dans le tiers central, puis de plus en plus clairsemée vers le bord
  const pas = rayon * 2 / Math.sqrt(HERBES * 2.2);
  const [cxH, czH] = centreDetail(rayon);
  const X0 = Math.floor(cxH / pas) * pas, Z0 = Math.floor(czH / pas) * pas;
  for (let ax1 = -rayon; ax1 < rayon && k < HERBES; ax1 += pas) for (let az1 = -rayon; az1 < rayon && k < HERBES; az1 += pas) {
    const gx = X0 + ax1, gz = Z0 + az1, a = Math.sin(gx * 12.9898 + gz * 78.233) * 43758.5453, r1 = a - Math.floor(a);
    const b = Math.sin(gx * 39.346 + gz * 11.135) * 12543.123, r2 = b - Math.floor(b);
    const x = gx + r1 * pas, z = gz + r2 * pas, d = Math.hypot(ax1, az1);
    if (d > rayon) continue;
    // Éclaircissage : selon la qualité (partout pareil, sans couper un côté du disque) et selon la distance au centre
    const h3 = Math.sin(gx * 91.7 + gz * 37.3) * 15731.743, garde = d < rayon / 3 ? 1 : 1 - 0.8 * (d - rayon / 3) / (rayon * 2 / 3);
    if (h3 - Math.floor(h3) > NIVEAUX[niveau].herbe * garde) continue;
    if (!estHerbe(x, z) || zonesGravier.some(f => f(x, z))) continue;
    if (D.batiments.some(c => c.domaine && Math.hypot(c.contour[0][0] - x, c.contour[0][1] - z) < 60 && dedans(x, z, c.contour))) continue;
    q.setFromAxisAngle(ax, r1 * 6.28);
    const h = (0.75 + r2 * 0.75) * (1 - Math.min(1, d / rayon) * 0.4);
    p.set(x, altitude(x, z) - 0.02, z); s.set(1 + r2, h, 1 + r1);
    m.compose(p, q, s); herbes.setMatrixAt(k, m);
    const iu = Math.floor((z - T.nord) / (T.sud - T.nord) * lecture.height) * lecture.width + Math.floor((x - T.ouest) / (T.est - T.ouest) * lecture.width);
    const lp = (lecture.data[iu * 4] * 0.3 + lecture.data[iu * 4 + 1] * 0.6 + lecture.data[iu * 4 + 2] * 0.1) / 255;
    const g0 = Math.pow(lp, 0.8);
    couleurHerbe.setRGB(g0 * 0.72 * (0.9 + r1 * 0.2), g0 * 1.12 * (0.9 + r2 * 0.25), g0 * 0.42);
    herbes.setColorAt(k++, couleurHerbe);
    i++;
  }
  herbes.count = k; herbes.instanceMatrix.needsUpdate = true; herbes.instanceColor.needsUpdate = true;
  herbeX = cxH; herbeZ = czH;
}

// Qualité automatique : si l'image devient saccadée, on allège, sans jamais bloquer la promenade
const NIVEAUX = [
  { nom: 'haute', pixels: Math.min(devicePixelRatio, 2), herbe: 1, reflet: true, reflets: 5, ombres: true, portee: 285, arbres: 200 },
  { nom: 'moyenne', pixels: Math.min(devicePixelRatio, 1.25), herbe: 0.6, reflet: true, reflets: 3, ombres: true, portee: 180, arbres: 120 },
  { nom: 'basse', pixels: 1, herbe: 0.3, reflet: true, reflets: 1, ombres: false, portee: 90, arbres: 60 }
];
let niveau = tactile ? 1 : 0, comptePeriode = 0, debutPeriode = performance.now();
const reglerQualite = () => {
  const q = NIVEAUX[niveau];
  renderer.setPixelRatio(q.pixels);
  soleil.castShadow = ombres && q.ombres;
  herbeX = 1e9;
  majArbres(...centreDetail(q.portee), true, q.portee);
};
function surveillerFluidite() {
  comptePeriode++;
  const t = performance.now() - debutPeriode;
  if (t < 2500) return;
  const ips = comptePeriode * 1000 / t;
  comptePeriode = 0; debutPeriode = performance.now();
  if (ips < 28 && niveau < NIVEAUX.length - 1) { niveau++; reglerQualite(); }
}

const horloge = new THREE.Clock();
let compte = 0, cumul = 0;
const matEau = ETANGS.map(e => e.r.material);
function avancer(dt) {
  let av = baton.y ? -baton.y : 0, co = baton.x;
  // Les codes de touches sont physiques : ZQSD en AZERTY et WASD en QWERTY tombent au même endroit
  if (touches.has('KeyW') || touches.has('ArrowUp')) av += 1;
  if (touches.has('KeyS') || touches.has('ArrowDown')) av -= 1;
  if (touches.has('KeyA') || touches.has('ArrowLeft')) co -= 1;
  if (touches.has('KeyD') || touches.has('ArrowRight')) co += 1;
  const vite = touches.has('ShiftLeft') || touches.has('ShiftRight');
  if (av || co) { cible = null; transition = null; }
  if (moi.ciel) {
    if (touches.has('KeyQ')) moi.azimut += 1.3 * dt;
    if (touches.has('KeyE')) moi.azimut -= 1.3 * dt;
    // La vitesse suit l'altitude : on traverse le domaine en quelques secondes
    const v = moi.distance * 0.75 * (vite ? 2.4 : 1) * dt;
    const fx = -Math.sin(moi.azimut), fz = -Math.cos(moi.azimut);
    moi.x = THREE.MathUtils.clamp(moi.x + (fx * av - fz * co) * v, T.ouest, T.est);
    moi.z = THREE.MathUtils.clamp(moi.z + (fz * av + fx * co) * v, T.nord, T.sud);
  } else {
    if (touches.has('KeyQ')) moi.cap += 1.5 * dt;
    if (touches.has('KeyE')) moi.cap -= 1.5 * dt;
    const v = (vite ? 11 : 3.6) * dt;
    const fx = -Math.sin(moi.cap), fz = -Math.cos(moi.cap);
    const nx = moi.x + (fx * av - fz * co) * v, nz = moi.z + (fz * av + fx * co) * v;
    if (!bloque(nx, moi.z)) moi.x = nx;
    if (!bloque(moi.x, nz)) moi.z = nz;
  }
  if (cible) {
    const dx = cible.x - moi.x, dz = cible.z - moi.z, d = Math.hypot(dx, dz);
    if (d < 0.6) cible = null;
    else {
      const pas = Math.min(d, Math.max(moi.ciel ? 40 : 11, d * 2.2) * dt), nx = moi.x + dx / d * pas, nz = moi.z + dz / d * pas;
      if (moi.ciel || !bloque(nx, nz)) { moi.x = nx; moi.z = nz; } else cible = null;
    }
  }
}
function image() {
  const dt = Math.min(horloge.getDelta(), 0.1);
  if (transition) {
    transition.t += dt / transition.duree;
    const k = transition.t >= 1 ? 1 : (1 - Math.cos(Math.PI * transition.t)) / 2;
    ['x', 'z', 'distance', 'inclinaison', 'azimut', 'cap', 'tangage'].forEach(p => {
      moi[p] = transition.depuis[p] + (transition.vers[p] - transition.depuis[p]) * k;
    });
    if (transition.t >= 1) transition = null;
  }
  avancer(dt);
  if (moi.ciel) {
    const h = moi.distance * Math.sin(moi.inclinaison), l = moi.distance * Math.cos(moi.inclinaison);
    const sol0 = altitude(moi.x, moi.z);
    camera.position.set(moi.x + Math.sin(moi.azimut) * l, sol0 + h, moi.z + Math.cos(moi.azimut) * l);
    const dessous = altitude(camera.position.x, camera.position.z) + 1.5;
    if (camera.position.y < dessous) camera.position.y = dessous;
    camera.lookAt(moi.x, sol0 + 4, moi.z);
  } else {
    camera.position.set(moi.x, altitude(moi.x, moi.z) + 1.7, moi.z);
    camera.rotation.set(moi.tangage, moi.cap, 0, 'YXZ');
  }
  ciel.position.copy(camera.position);
  const haut = hauteurVue(); scene.fog.near = (moi.ciel ? 300 + haut * 3 : 260) * facteurBrouillard; scene.fog.far = (moi.ciel ? 1400 + haut * 8 : 1250) * facteurBrouillard;
  soleil.position.set(moi.x + dirSoleil.x * 500, 120 + dirSoleil.y * 500, moi.z + dirSoleil.z * 500);
  const portee = moi.ciel ? Math.max(110, Math.min(420, moi.distance * 0.9)) : 110, ca = soleil.shadow.camera;
  if (ca.right !== portee) { ca.left = -portee; ca.right = portee; ca.top = portee; ca.bottom = -portee; ca.updateProjectionMatrix(); }
  soleil.target.position.set(moi.x, 120, moi.z);
  if (herbes) {
    herbes.visible = HERBE_ACTIVE && hauteurVue() < 45;
    const [cxH, czH] = centreDetail(tactile ? 30 : 57);
    if (herbes.visible && Math.hypot(cxH - herbeX, czH - herbeZ) > 10) placerHerbe();
  }
  const t = horloge.elapsedTime;
  // Vrais reflets sur tous les étangs (512x512, alternés 1 image sur 2)
  const vifs = NIVEAUX[niveau].reflet && hauteurVue() < 500 ? ETANGS.map(e => [Math.hypot(e.cx - moi.x, e.cz - moi.z), e]).filter(([d]) => d < 650).sort((a, b) => a[0] - b[0]).slice(0, NIVEAUX[niveau].reflets).map(x => x[1]) : [];
  ETANGS.forEach(e => {
    const vif = vifs.includes(e);
    e.r.visible = vif; e.simple.visible = !vif;
    if (vif) e.r.material.uniforms.temps.value = t;
  });
  majArbres(...centreDetail(NIVEAUX[niveau].portee), false, hauteurVue() > 200 ? 0 : NIVEAUX[niveau].portee);
  surveillerFluidite();
  lieu.textContent = nomProche();
  renderer.render(scene, camera);
  cumul += dt; compte++;
  window.__maquette = { moi, images: compte, ips: Math.round(compte / Math.max(cumul, 0.001)), triangles: renderer.info.render.triangles, arbres: liste.length, herbes: herbes && herbes.count, bloque, pointSol, basculer, exporterGlb, vues: VUES, avancer, qualite: NIVEAUX[niveau].nom };
  requestAnimationFrame(image);
}

// Mesure de fluidité : index.html?mesure=1 écrit le résultat dans la page au bout de 10 secondes
if (new URLSearchParams(location.search).has('mesure')) {
  let images = 0, debut = null;
  const compter = () => { debut ??= performance.now(); images++; requestAnimationFrame(compter); };
  requestAnimationFrame(compter);
  setTimeout(() => {
    const s = (performance.now() - debut) / 1000, info = renderer.info;
    document.title = 'MESURE=' + JSON.stringify({ ips: Math.round(images / s), appels: info.render.calls, triangles: info.render.triangles, qualite: window.__maquette && window.__maquette.qualite });
    const sortie = document.createElement('pre');
    sortie.textContent = 'MESURE=' + JSON.stringify({ ips: Math.round(images / s), appels: info.render.calls, triangles: info.render.triangles, herbes: herbes && herbes.count, qualite: window.__maquette && window.__maquette.qualite, carte: renderer.getContext().getParameter(renderer.getContext().getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL).slice(0, 48) });
    document.body.append(sortie);
  }, 12000);
}

const photo = new Image();
photo.onload = () => {
  const t = new THREE.Texture(photo);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  t.needsUpdate = true;
  solM.map = t; solM.needsUpdate = true;
  creerHerbe(photo);
  const v = new URLSearchParams(location.search).get('vue');
  if (v === 'ciel') moi.ciel = true; else if (VUES[v]) { Object.assign(moi, VUES[v], { ciel: false }); majVue(); }
  reglerQualite();
  placerHerbe();
  document.getElementById('chargement').style.display = 'none';
  image();
};
photo.src = window.RENAUDIERE_PHOTO;
