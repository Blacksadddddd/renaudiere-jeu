// Le décor du jeu : terrain LiDAR, eau, bâtiments (modèles Blender), arbres, murs et haies.
// Tout vient de la maquette (maquette-3d/donnees.js et maquette-3d/blender/*.glb), sans copie.
// Ce module fournit aussi ce qu'il faut à la physique : altitude(x, z) et la liste des obstacles.
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const D = window.RENAUDIERE, T = D.terrain;

// --- Altitude : même découpage en triangles que le maillage affiché ----------------------
const brut = Uint8Array.from(atob(T.donnees), c => c.charCodeAt(0));
const alt = new Uint16Array(brut.buffer);
const hauteurGrille = (i, j) => alt[j * T.l + i] / 100 + T.base;
const pasX = (T.est - T.ouest) / (T.l - 1), pasZ = (T.sud - T.nord) / (T.h - 1);

export function altitude(x, z) {
  const u = (x - T.ouest) / pasX, v = (z - T.nord) / pasZ;
  const i = Math.max(0, Math.min(T.l - 2, Math.floor(u))), j = Math.max(0, Math.min(T.h - 2, Math.floor(v)));
  const s = Math.min(1, Math.max(0, u - i)), t = Math.min(1, Math.max(0, v - j));
  const a = hauteurGrille(i, j), b = hauteurGrille(i + 1, j), c = hauteurGrille(i, j + 1), d = hauteurGrille(i + 1, j + 1);
  return s + t <= 1 ? a + s * (b - a) + t * (c - a) : d + (1 - s) * (c - d) + (1 - t) * (b - d);
}
export const limites = { ouest: T.ouest + 2, est: T.est - 2, nord: T.nord + 2, sud: T.sud - 2 };

// --- Géométrie 2D (plan x, z) pour les collisions -----------------------------------------
export function dansPolygone(x, z, poly) {
  let dedans = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, zi] = poly[i], [xj, zj] = poly[j];
    if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) dedans = !dedans;
  }
  return dedans;
}
function boite(points, marge) {
  let o = Infinity, e = -Infinity, n = Infinity, s = -Infinity;
  for (const [x, z] of points) { o = Math.min(o, x); e = Math.max(e, x); n = Math.min(n, z); s = Math.max(s, z); }
  return { o: o - marge, e: e + marge, n: n - marge, s: s + marge };
}

// Performance (v2.15.0) : un bâtiment Blender arrive en centaines de petits objets (1 102 pour les écuries, 435 pour
// la Basse Cour), et la carte graphique les dessine un par un, 3 à 4 fois par image (vue, ombres, reflets de l'eau).
// On regroupe les morceaux voisins qui ont la même matière en un seul objet, déjà placé : même géométrie, même
// matière, donc même image, mais quelques centaines d'objets au lieu de 2 000. À faire APRÈS mursDuModele (qui lit
// les noms des pièces) ; le jeu ne cherche jamais une pièce par son nom ensuite.
function fusionnerParMatiere(racine) {
  racine.updateMatrixWorld(true);
  const inverse = new THREE.Matrix4().copy(racine.matrixWorld).invert(), m = new THREE.Matrix4();
  const lots = new Map(), boite = new THREE.Box3(), centre = new THREE.Vector3();
  racine.traverse(o => {
    if (!o.isMesh || o.isSkinnedMesh || o.isInstancedMesh || Array.isArray(o.material) || o.geometry.morphAttributes.position) return;
    const g = o.geometry;
    // Par case de 30 m : un modèle peut contenir plusieurs bâtiments éloignés (écuries + maison du jardinier) ;
    // des lots compacts gardent le tri « hors du champ de vision » de la carte graphique
    boite.setFromObject(o).getCenter(centre);
    const cle = [o.material.uuid, o.castShadow, o.receiveShadow, !!g.index, Object.keys(g.attributes).sort().join(),
      Math.floor(centre.x / 30), Math.floor(centre.z / 30)].join('|');
    if (!lots.has(cle)) lots.set(cle, []);
    lots.get(cle).push(o);
  });
  for (const liste of lots.values()) {
    if (liste.length < 2) continue;
    const geos = liste.map(o => {
      const g = o.geometry.clone();
      g.applyMatrix4(m.multiplyMatrices(inverse, o.matrixWorld));
      // Miroir dans Blender (échelle négative) : on remet les faces dans le bon sens
      if (m.determinant() < 0 && g.index) { const ix = g.index.array; for (let k = 0; k < ix.length; k += 3) [ix[k + 1], ix[k + 2]] = [ix[k + 2], ix[k + 1]]; }
      return g;
    });
    const fusion = mergeGeometries(geos);
    geos.forEach(g => g.dispose());
    if (!fusion) continue;   // attributs incompatibles : on garde les morceaux tels quels
    const ref = liste[0], un = new THREE.Mesh(fusion, ref.material);
    un.name = ref.name; un.castShadow = ref.castShadow; un.receiveShadow = ref.receiveShadow; un.renderOrder = ref.renderOrder;
    for (const o of liste) { o.removeFromParent(); o.geometry.dispose(); }
    racine.add(un);
  }
  // Les groupes restés vides ne servent plus à rien
  const vides = [];
  racine.traverse(o => { if (o !== racine && !o.isMesh && !o.children.length) vides.push(o); });
  vides.forEach(o => o.removeFromParent());
}

// Murets qui n'existent que dans les modèles Blender (cour de la Basse Cour, Maison de la Grille…) : sans cela
// on passait au travers (Hugues, 19 nov. 2026). Chaque pièce « Muret » ou « Mur_ » de 0,8 m de haut ou plus devient
// un mur épais. Un objet peut contenir plusieurs blocs (24 sommets chacun, export Blender) : un mur droit par bloc,
// dont l'axe est la direction la plus longue des sommets vus de dessus.
function mursDuModele(racine) {
  racine.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  racine.traverse(o => {
    if (!o.isMesh || !/muret|^BC_Mur_/i.test(o.name) || /chap/i.test(o.name)) return;
    const pos = o.geometry.attributes.position, n = pos.count;
    // Mur droit : un seul segment ; mur coudé (plus d'1 m d'épaisseur vu en entier) : un segment par bloc
    const entier = mur(0, n);
    const morceaux = entier && entier.r * 2 > 1 && n % 24 === 0 ? [...Array(n / 24)].map((_, k) => mur(k * 24, 24)) : [entier];
    for (const s of morceaux) if (s) obstacles.segments.push(s);

    function mur(debut, taille) {
      const pts = []; let ymax = -Infinity;
      for (let i = debut; i < debut + taille; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
        pts.push([v.x, v.z]); ymax = Math.max(ymax, v.y);
      }
      let cx = 0, cz = 0; for (const [x, z] of pts) { cx += x; cz += z; } cx /= pts.length; cz /= pts.length;
      if (ymax - altitude(cx, cz) < 0.8) return null;   // muret bas : franchissable, comme ailleurs
      let a = 0, b = 0, c = 0;
      for (const [x, z] of pts) { a += (x - cx) ** 2; b += (x - cx) * (z - cz); c += (z - cz) ** 2; }
      const th = 0.5 * Math.atan2(2 * b, a - c), ux = Math.cos(th), uz = Math.sin(th);
      let l0 = Infinity, l1 = -Infinity, t0 = Infinity, t1 = -Infinity;
      for (const [x, z] of pts) {
        const l = (x - cx) * ux + (z - cz) * uz, t = -(x - cx) * uz + (z - cz) * ux;
        l0 = Math.min(l0, l); l1 = Math.max(l1, l); t0 = Math.min(t0, t); t1 = Math.max(t1, t);
      }
      const r = (t1 - t0) / 2, mt = (t0 + t1) / 2, ox = cx - uz * mt, oz = cz + ux * mt;
      // Mur = segment épais (bouts arrondis de rayon r) : l'axe s'arrête à r de chaque extrémité
      const m = (l0 + l1) / 2, demi = Math.max(0, (l1 - l0) / 2 - r), la = m - demi, lb = m + demi;
      const A = [ox + ux * la, oz + uz * la], B = [ox + ux * lb, oz + uz * lb];
      return { a: A, b: B, r, boite: boite([A, B], r + 2), nom: o.name };
    }
  });
}

// Obstacles : polygones (bâtiments), segments épais (murs, haies), cercles (troncs, ifs).
export const obstacles = { polygones: [], segments: [], cercles: [], karts: [] }; // karts : ceux des autres joueurs
export const eaux = [];

// Nature du sol sous un point, par ordre de priorité : « asphalte » (routes, D.routes), « gravier » (cour et
// allées), « herbeHaute » (bois, D.bois), sinon « herbe ». D.routes et D.bois ne sont pas encore dans la
// maquette : tant qu'ils manquent, seuls le gravier et l'herbe existent.
const zonesAsphalte = [], zonesGravier = [], zonesHerbeHaute = [];
function dansUne(zones, x, z) {
  for (const g of zones) {
    const b = g.boite;
    if (x < b.o || x > b.e || z < b.n || z > b.s) continue;
    if (g.dedans(x, z)) return true;
  }
  return false;
}
export function natureDuSol(x, z) {
  if (dansUne(zonesAsphalte, x, z)) return 'asphalte';
  if (dansUne(zonesGravier, x, z)) return 'gravier';
  if (dansUne(zonesHerbeHaute, x, z)) return 'herbeHaute';
  return 'herbe';
}
// Un ruban (allée, route) découpé en un polygone fin par tronçon. largeur : un nombre, ou une largeur par point.
// Les tronçons se chevauchent un peu (0,3 m) pour ne pas laisser de fente d'herbe dans les virages.
function ruban(pts, largeur) {
  const morceaux = [], L = i => (Array.isArray(largeur) ? largeur[i] : largeur) / 2;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax0, az0] = pts[i], [bx0, bz0] = pts[i + 1], lg = Math.hypot(bx0 - ax0, bz0 - az0);
    if (lg < 0.05) continue;
    const ux = (bx0 - ax0) / lg, uz = (bz0 - az0) / lg, e = i > 0 ? 0.3 : 0;
    const ax = ax0 - ux * e, az = az0 - uz * e, bx = bx0, bz = bz0;
    const la = L(i), lb = L(i + 1);
    morceaux.push([[ax - uz * la, az + ux * la], [bx - uz * lb, bz + ux * lb], [bx + uz * lb, bz - ux * lb], [ax + uz * la, az - ux * la]]);
  }
  return morceaux;
}

// Un polygone plaqué sur le relief (triangles redécoupés pour épouser le terrain)
function polygonePose(c, materiau, surelevation) {
  const tris = THREE.ShapeUtils.triangulateShape(c.map(p => new THREE.Vector2(p[0], p[1])), []);
  const pos = [], uvs = [];
  const sub = (ax, az, bx, bz, cx, cz, prof) => {
    const m2 = Math.max((bx - ax) ** 2 + (bz - az) ** 2, (cx - bx) ** 2 + (cz - bz) ** 2, (ax - cx) ** 2 + (az - cz) ** 2);
    if (prof < 6 && m2 > 4) {
      const abx = (ax + bx) / 2, abz = (az + bz) / 2, bcx = (bx + cx) / 2, bcz = (bz + cz) / 2, cax = (cx + ax) / 2, caz = (cz + az) / 2;
      sub(ax, az, abx, abz, cax, caz, prof + 1); sub(abx, abz, bx, bz, bcx, bcz, prof + 1);
      sub(cax, caz, bcx, bcz, cx, cz, prof + 1); sub(abx, abz, bcx, bcz, cax, caz, prof + 1);
      return;
    }
    for (const [x, z] of [[ax, az], [cx, cz], [bx, bz]]) { pos.push(x, altitude(x, z) + surelevation, z); uvs.push(x / 1.8, z / 1.8); }
  };
  tris.forEach(([i, j, k]) => sub(c[i][0], c[i][1], c[j][0], c[j][1], c[k][0], c[k][1], 0));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.computeVertexNormals();
  return new THREE.Mesh(g, materiau);
}

// Toit simple des bâtiments sans modèle Blender (grange, abris, maisons voisines) : chaque coin du contour remonte
// vers une ligne de faîtage centrale, de la gouttière au faîtage mesurés. Même calcul que maquette.js (« Toit
// simple ») ; sans lui, ces bâtiments avaient le dessus plat dans le jeu (Hugues, 19 nov. : « il manque un toit à
// la grange »).
const matTuile = new THREE.MeshStandardMaterial({ color: 0x9c5a3f, roughness: 0.9, side: THREE.DoubleSide });
const matArdoise = new THREE.MeshStandardMaterial({ color: 0x4b525c, roughness: 0.8, side: THREE.DoubleSide });
function toitSimple(b, ombres) {
  const c = b.contour.slice(0, -1);
  let mx = 0, mz = 0; c.forEach(p => { mx += p[0]; mz += p[1]; }); mx /= c.length; mz /= c.length;
  let xx = 0, zz = 0, xz = 0; c.forEach(p => { const a = p[0] - mx, d = p[1] - mz; xx += a * a; zz += d * d; xz += a * d; });
  const t = 0.5 * Math.atan2(2 * xz, xx - zz), ux = Math.cos(t), uz = Math.sin(t);
  const proj = c.map(p => (p[0] - mx) * ux + (p[1] - mz) * uz);
  const demi = c.reduce((a, p) => a + Math.abs(-(p[0] - mx) * uz + (p[1] - mz) * ux), 0) / c.length;
  const mini = Math.min(...proj) + demi, maxi = Math.max(...proj) - demi;
  const lo = Math.min(mini, maxi), hi = Math.max(mini, maxi), gout = b.sol + b.gouttiere, haut = b.sol + b.faitage;
  const v = [];
  c.forEach((p, i) => {
    const j = (i + 1) % c.length, q = c[j];
    const tp = THREE.MathUtils.clamp(proj[i], lo, hi), tq = THREE.MathUtils.clamp(proj[j], lo, hi);
    const rp = [mx + ux * tp, haut, mz + uz * tp], rq = [mx + ux * tq, haut, mz + uz * tq];
    v.push(p[0], gout, p[1], q[0], gout, q[1], ...rq, p[0], gout, p[1], ...rq, ...rp);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  g.computeVertexNormals();
  // Même règle que la maquette (maquette.js, v2.12.6 « toits village ») : les bâtiments voisins ont pour les
  // deux tiers un toit d'ardoise, le reste en tuile, choisi d'après la position (le même pour tout le monde)
  const ardoise = ['Écuries', 'Maison du jardinier', 'Chapelle', 'Maison de la Grille', 'Basse Cour'].includes(b.nom)
    || (!b.domaine && Math.abs(Math.round(b.contour[0][0] * 3 + b.contour[0][1] * 7)) % 3 !== 0);
  const m = new THREE.Mesh(g, ardoise ? matArdoise : matTuile);
  m.castShadow = ombres;
  return m;
}

// Reflets des étangs (ordinateur) : shader repris de la maquette
const SHADER_EAU = {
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
const miroirs = [];
let compteImages = 0;
// À chaque image : seuls les 2 étangs les plus proches (à moins de 250 m) reflètent vraiment ; les autres
// gardent l'eau simple. En abeille très haut, plus de reflets (l'eau est trop petite pour qu'on les voie).
export function majEau(camera, temps) {
  compteImages++;
  const proches = miroirs.map(m => [Math.hypot(m.cx - camera.position.x, m.cz - camera.position.z), m])
    .filter(([d]) => d < 250).sort((a, b) => a[0] - b[0]).slice(0, 2).map(x => x[1]);
  for (const m of miroirs) {
    const vif = proches.includes(m);
    m.r.visible = vif; m.simple.visible = !vif;
    if (vif) m.r.material.uniforms.temps.value = temps;
  }
}

export async function construireMonde(scene, ombres, progression) {
  // Terrain
  const pos = new Float32Array(T.l * T.h * 3), uv = new Float32Array(T.l * T.h * 2), col = new Float32Array(T.l * T.h * 3);
  for (let j = 0; j < T.h; j++) for (let i = 0; i < T.l; i++) {
    const k = j * T.l + i, x = T.ouest + i * pasX, z = T.nord + j * pasZ;
    pos.set([x, hauteurGrille(i, j), z], k * 3);
    uv.set([x / 6, z / 6], k * 2);
    // Teinte : un peu plus sombre dans les pentes, légère variation pour casser la monotonie
    const pente = Math.hypot(altitude(x + 1, z) - altitude(x - 1, z), altitude(x, z + 1) - altitude(x, z - 1)) / 2;
    const v = 0.92 + 0.08 * Math.sin(x * 0.07) * Math.cos(z * 0.05) - Math.min(0.25, pente * 0.6);
    col.set([v, v, v * 0.95], k * 3);
  }
  const idx = new Uint32Array((T.l - 1) * (T.h - 1) * 6);
  let n = 0;
  for (let j = 0; j < T.h - 1; j++) for (let i = 0; i < T.l - 1; i++) {
    const a = j * T.l + i, b = a + 1, c = a + T.l, d = c + 1;
    idx.set([a, c, b, b, c, d], n); n += 6;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeVertexNormals();
  const sol = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: textureHerbe(), vertexColors: true, roughness: 1 }));
  sol.receiveShadow = ombres;
  scene.add(sol);

  // Gravier : la cour et les allées, telles que dessinées dans l'éditeur de zones (D.sols, D.allees)
  const matGravier = new THREE.MeshStandardMaterial({ map: textureGravier(), roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  for (const c of D.sols || []) {
    if (c.length < 3) continue;
    const m = polygonePose(c, matGravier, 0.05); m.receiveShadow = ombres; scene.add(m);
    zonesGravier.push({ boite: boite(c, 0), dedans: (x, z) => dansPolygone(x, z, c) });
  }
  for (const al of D.allees || []) {
    for (const c of ruban(al.points, al.largeur)) {
      const m = polygonePose(c, matGravier, 0.05); m.receiveShadow = ombres; scene.add(m);
      zonesGravier.push({ boite: boite(c, 0), dedans: (x, z) => dansPolygone(x, z, c) });
    }
  }
  // Asphalte : les routes autour du domaine (D.routes = [{ points, largeurs }], réseau IGN recalé sur la photo
  // par plan-masse/outils/routes_v1.py)
  const matAsphalte = new THREE.MeshStandardMaterial({ color: 0x3b3d40, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  const morceauxAsphalte = [];   // fusionnés en un seul objet : des centaines de tronçons pèseraient sur un téléphone
  for (const r of D.routes || []) {
    // Largeur réduite et plafonnée à 4,2 m, sauf là où Hugues a redessiné les bords (r.exactes, v2.16.1 :
    // évasement d'un carrefour) : sa largeur est gardée telle quelle
    const lgs = Array.isArray(r.largeurs)
      ? r.largeurs.map((w, i) => r.exactes?.[i] ? w : THREE.MathUtils.clamp(w * 0.78, 2.6, 4.2))
      : THREE.MathUtils.clamp((r.largeur || 4.5) * 0.78, 2.6, 4.2);
    for (const c of ruban(r.points, lgs)) {
      morceauxAsphalte.push(polygonePose(c, matAsphalte, 0.06).geometry);
      zonesAsphalte.push({ boite: boite(c, 0), dedans: (x, z) => dansPolygone(x, z, c) });
    }
  }
  if (morceauxAsphalte.length) {
    const m = new THREE.Mesh(mergeGeometries(morceauxAsphalte), matAsphalte); m.receiveShadow = ombres; scene.add(m);
  }
  // Herbe haute : les bois (D.bois = contours des bois de l'éditeur de zones et des forêts IGN). Pas de dessin à part.
  for (const c of D.bois || []) {
    if (c.length >= 3) zonesHerbeHaute.push({ boite: boite(c, 0), dedans: (x, z) => dansPolygone(x, z, c) });
  }

  // Haies taillées dessinées en surface dans l'éditeur de zones : suivent la pente du terrain
  const matHaieTaillee = new THREE.MeshStandardMaterial({ color: 0x35512a, roughness: 1 });
  for (const h of D.haies || []) {
    const brut = h.contour.slice();
    if (brut.length >= 2 && Math.hypot(brut[0][0] - brut[brut.length - 1][0], brut[0][1] - brut[brut.length - 1][1]) < 0.02) brut.pop();
    if (brut.length >= 3) {
      const ring = [];
      for (let i = 0; i < brut.length; i++) {
        const a = brut[i], b = brut[(i + 1) % brut.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const pas = Math.max(1, Math.ceil(len / 2));
        for (let k = 0; k < pas; k++) ring.push([a[0] + (b[0] - a[0]) * k / pas, a[1] + (b[1] - a[1]) * k / pas]);
      }
      let aire = 0;
      for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length]; aire += a[0] * b[1] - b[0] * a[1]; }
      if (aire > 0) ring.reverse();
      const pos = [];
      for (const [i, j, k] of THREE.ShapeUtils.triangulateShape(ring.map(p => new THREE.Vector2(p[0], p[1])), [])) {
        for (const idx of [i, k, j]) { const [x, z] = ring[idx]; pos.push(x, altitude(x, z) + h.hauteur, z); }
      }
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i], b = ring[(i + 1) % ring.length];
        const ya = altitude(a[0], a[1]), yb = altitude(b[0], b[1]);
        const a0 = [a[0], ya - 1, a[1]], b0 = [b[0], yb - 1, b[1]];
        const b1 = [b[0], yb + h.hauteur, b[1]], a1 = [a[0], ya + h.hauteur, a[1]];
        pos.push(...a0, ...b0, ...b1, ...a0, ...b1, ...a1);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, matHaieTaillee);
      m.castShadow = m.receiveShadow = ombres;
      scene.add(m);
    }
    obstacles.polygones.push({ nom: h.nom, contour: h.contour, boite: boite(h.contour, 2) });
  }

  // Eau (le polygone « Eau (douve, étangs, piscine) » doublonne les autres : on l'ignore)
  const matEau = new THREE.MeshStandardMaterial({ color: 0x3d6470, roughness: 0.15, metalness: 0.2, transparent: true, opacity: 0.88 });
  const matPiscine = new THREE.MeshStandardMaterial({ color: 0x3fbcd8, roughness: 0.06 });   // bleu piscine (maquette)
  const reflets = !matchMedia('(pointer: coarse)').matches;   // vrais reflets sur ordinateur seulement (trop lourd sur téléphone)
  for (const e of D.eaux) {
    if (e.nom.startsWith('Eau (')) continue;
    const forme = new THREE.Shape(e.contour.map(([x, z]) => new THREE.Vector2(x, -z)));
    const g = new THREE.ShapeGeometry(forme); g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, e.nom === 'Piscine' ? matPiscine : matEau); m.position.y = e.niveau + 0.02; m.receiveShadow = ombres;
    scene.add(m);
    if (reflets && e.nom !== 'Piscine') {
      // Miroir d'eau de la maquette (maquette.js, « shaderEau ») : reflet ondulé, plus fort en vue rasante
      const r = new Reflector(new THREE.ShapeGeometry(forme), { clipBias: 0.002, textureWidth: 512, textureHeight: 512, color: 0x24363a, shader: SHADER_EAU, multisample: 0 });
      r.rotation.x = -Math.PI / 2; r.position.y = e.niveau + 0.04; r.visible = false;
      const cx = e.contour.reduce((a, p) => a + p[0], 0) / e.contour.length, cz = e.contour.reduce((a, p) => a + p[1], 0) / e.contour.length;
      const avant = r.onBeforeRender, idx = miroirs.length;
      // Un reflet recalculé une image sur deux par étang, en alternance (comme la maquette)
      r.onBeforeRender = (...a) => { if (r.userData.pret && (compteImages + idx) % 2) return; avant.apply(r, a); r.userData.pret = true; };
      scene.add(r); miroirs.push({ r, simple: m, cx, cz });
    }
    eaux.push({ nom: e.nom, niveau: e.niveau, contour: e.contour, boite: boite(e.contour, 0) });
  }

  // Bâtiments : modèles Blender quand ils existent, sinon volume simple extrudé du contour
  const MODELES = {
    'Château': 'chateau', 'Basse Cour': 'basse-cour', 'Écuries': 'ecuries', 'Maison du jardinier': 'ecuries',
    'Chapelle': 'chapelle', 'Maison de la Grille': 'maison-grille', 'Dépendance-caves': 'dependance-caves', 'Chenil': 'chenil',
    'Annexe de jardin (grange ou cabane du jardinier)': 'pavillon-piscine',
  };
  const matMur = new THREE.MeshStandardMaterial({ color: 0xcbb89a, roughness: 0.9 });
  const matVoisin = new THREE.MeshStandardMaterial({ color: 0xb9ada0, roughness: 0.95 });
  for (const b of D.batiments) {
    if (!b.contour || b.contour.length < 3) continue;
    obstacles.polygones.push({ nom: b.nom, contour: b.contour, boite: boite(b.contour, 2) });
    const cxB = b.contour.reduce((s, p) => s + p[0], 0) / b.contour.length, czB = b.contour.reduce((s, p) => s + p[1], 0) / b.contour.length;
    const estGrangeNord = Math.hypot(cxB + 92.4, czB + 200.0) < 10;
    const estGrangeBois = Math.hypot(cxB + 107.2, czB + 153.8) < 10;
    const estEglise = Math.hypot(cxB + 195.2, czB - 389.2) < 12;
    const estFermeNord = b.nom === 'Petit abri près de la Maison de la Grille' ||
      [[9.1, -140.6], [36.6, -129.8], [5.9, -175.5], [-16.0, -187.0], [-6.6, -188.7], [-41.2, -198.5], [243.7, -190.1]]
        .some(([fx, fz]) => Math.hypot(cxB - fx, czB - fz) < 12);
    if (MODELES[b.nom] || estGrangeNord || estGrangeBois || estEglise || estFermeNord) continue;
    const forme = new THREE.Shape(b.contour.map(([x, z]) => new THREE.Vector2(x, -z)));
    const g = new THREE.ExtrudeGeometry(forme, { depth: b.gouttiere + 1, bevelEnabled: false });
    g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, b.domaine ? matMur : matVoisin);
    m.position.y = b.sol - 1; m.castShadow = m.receiveShadow = ombres;
    scene.add(m);    if (b.faitage > b.gouttiere + 0.2) scene.add(toitSimple(b, ombres));
  }
  const chargeur = new GLTFLoader();
  await Promise.all([...new Set([...Object.values(MODELES), 'grange-nord', 'grange-bois', 'eglise', 'ferme-nord'])].map(async nom => {
    // Jusqu'à 4 essais : à travers un tunnel, une requête échoue de temps en temps
    for (let essai = 1; essai <= 4; essai++) {
      try {
        const gltf = await chargeur.loadAsync(`../../maquette-3d/blender/${nom}.glb` + (essai > 1 ? `?essai=${essai}` : ''));
        gltf.scene.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = ombres; } });
        mursDuModele(gltf.scene);
        if (!/sansfusion/.test(location.search)) fusionnerParMatiere(gltf.scene);
        scene.add(gltf.scene);
        break;
      } catch (err) {
        console.warn(`Modèle ${nom} non chargé (essai ${essai})`, err);
        if (essai < 4) await new Promise(r => setTimeout(r, 1000 * essai));
      }
    }
    progression?.(nom);
  }));

  // Murs, haies et allées de buis : suivent l'élévation du terrain sans effet escalier, infranchissables dès 0,8 m
  const matHaie = new THREE.MeshStandardMaterial({ color: 0x3f5a2c, roughness: 1 });
  const matMuret = new THREE.MeshStandardMaterial({ color: 0xa88f6c, roughness: 0.95 });
  const lotsMurs = [], lotsHaies = [];
  // sommet (facultatif, m NGF) : haut du mur de niveau au lieu de suivre le terrain (murets de la place Saint-Pierre)
  const rubanTerrain = (points, ep, hauteur, profondeur = 1.0, sommet = null) => {
    const pts = [];
    for (let i = 0; i < points.length; i++) {
      if (i === 0) { pts.push(points[0]); continue; }
      const [ax, az] = points[i - 1], [bx, bz] = points[i], len = Math.hypot(bx - ax, bz - az);
      if (len < 0.05) continue;
      const pas = Math.max(1, Math.ceil(len / 2));
      for (let k = 1; k <= pas; k++) pts.push([ax + (bx - ax) * k / pas, az + (bz - az) * k / pas]);
    }
    const n = pts.length;
    if (n < 2) return null;
    const segN = [];
    for (let i = 0; i < n - 1; i++) {
      const dx = pts[i + 1][0] - pts[i][0], dz = pts[i + 1][1] - pts[i][1], d = Math.hypot(dx, dz) || 1;
      segN.push([dz / d, -dx / d]);
    }
    const w = ep / 2, L = [], R = [], yTop = [], yBot = [];
    for (let k = 0; k < n; k++) {
      let nx, nz;
      if (k === 0) { nx = segN[0][0] * w; nz = segN[0][1] * w; }
      else if (k === n - 1) { nx = segN[n - 2][0] * w; nz = segN[n - 2][1] * w; }
      else {
        const n0 = segN[k - 1], n1 = segN[k], mx = n0[0] + n1[0], mz = n0[1] + n1[1], ml = Math.hypot(mx, mz);
        if (ml < 1e-4) { nx = n1[0] * w; nz = n1[1] * w; }
        else { const ux = mx / ml, uz = mz / ml, ech = w / Math.max(0.5, ux * n1[0] + uz * n1[1]); nx = ux * ech; nz = uz * ech; }
      }
      const lx = pts[k][0] + nx, lz = pts[k][1] + nz, rx = pts[k][0] - nx, rz = pts[k][1] - nz;
      const yg = altitude(pts[k][0], pts[k][1]);
      L.push([lx, lz]); R.push([rx, rz]);
      yTop.push(sommet ?? yg + hauteur);
      yBot.push(Math.min(yg, altitude(lx, lz), altitude(rx, rz)) - profondeur);
    }
    const pos = [];
    const quad = (a, b, c, d) => { pos.push(...a, ...b, ...c, ...a, ...c, ...d); };
    for (let k = 0; k < n - 1; k++) {
      const lb0 = [L[k][0], yBot[k], L[k][1]], lb1 = [L[k + 1][0], yBot[k + 1], L[k + 1][1]];
      const lt0 = [L[k][0], yTop[k], L[k][1]], lt1 = [L[k + 1][0], yTop[k + 1], L[k + 1][1]];
      const rb0 = [R[k][0], yBot[k], R[k][1]], rb1 = [R[k + 1][0], yBot[k + 1], R[k + 1][1]];
      const rt0 = [R[k][0], yTop[k], R[k][1]], rt1 = [R[k + 1][0], yTop[k + 1], R[k + 1][1]];
      quad(lb0, lt0, lt1, lb1);
      quad(rb0, rb1, rt1, rt0);
      quad(rt0, rt1, lt1, lt0);
    }
    quad([R[0][0], yBot[0], R[0][1]], [R[0][0], yTop[0], R[0][1]], [L[0][0], yTop[0], L[0][1]], [L[0][0], yBot[0], L[0][1]]);
    const e = n - 1;
    quad([R[e][0], yBot[e], R[e][1]], [L[e][0], yBot[e], L[e][1]], [L[e][0], yTop[e], L[e][1]], [R[e][0], yTop[e], R[e][1]]);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.computeVertexNormals();
    return g;
  };
  // Bordures du jardin (été 2017, v2.14.0) : buis vert sombre, lavande gris-mauve, oreilles de lapin argentées
  const matPlantes = {
    buis: new THREE.MeshStandardMaterial({ color: 0x2f5a28, roughness: 1 }),
    lavande: new THREE.MeshStandardMaterial({ color: 0x8a80b2, roughness: 1 }),
    'oreilles de lapin': new THREE.MeshStandardMaterial({ color: 0xb6bcb0, roughness: 1 }),
  };
  const lotsPlantes = { buis: [], lavande: [], 'oreilles de lapin': [] };
  for (const l of D.lignes) {
    const ep = l.largeur || (l.type === 'haie' ? 0.8 : 0.45);
    const g = rubanTerrain(l.points, ep, l.hauteur, l.plante ? 0.3 : 1.2, l.sommet);
    if (g) (l.plante && lotsPlantes[l.plante] ? lotsPlantes[l.plante] : l.type === 'haie' ? lotsHaies : lotsMurs).push(g);
    for (let i = 0; i + 1 < l.points.length; i++) {
      const [x1, z1] = l.points[i], [x2, z2] = l.points[i + 1];
      if (Math.hypot(x2 - x1, z2 - z1) < 0.05) continue;
      if (l.hauteur >= 0.8) obstacles.segments.push({ a: [x1, z1], b: [x2, z2], r: ep / 2, boite: boite([[x1, z1], [x2, z2]], ep + 2) });
    }
  }
  for (const [liste, matUse] of [[lotsMurs, matMuret], [lotsHaies, matHaie], ...Object.entries(lotsPlantes).map(([k, v]) => [v, matPlantes[k]])]) {
    if (!liste.length) continue;
    const m = new THREE.Mesh(mergeGeometries(liste), matUse);
    m.castShadow = m.receiveShadow = ombres;
    scene.add(m);
  }

  // Arbres (troncs + couronne simple, par essence) et ifs
  const arbres = D.arbres.filter(a => a[0] > limites.ouest && a[0] < limites.est && a[1] > limites.nord && a[1] < limites.sud);
  const tronc = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.22, 0.34, 1, 7), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1 }), arbres.length);
  const formes = [
    new THREE.IcosahedronGeometry(1, 1),            // 0 : feuillu
    new THREE.ConeGeometry(1, 1, 8),                // 1 : conifère
    new THREE.SphereGeometry(1, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2), // 2 : pin parasol
  ];
  const couleurs = [0x4c6b34, 0x2c4a2e, 0x3e5a30];
  const parSorte = [0, 1, 2].map(s => arbres.filter(a => (a[4] || 0) === s));
  const couronnes = parSorte.map((lot, s) => new THREE.InstancedMesh(formes[s], new THREE.MeshStandardMaterial({ color: couleurs[s], roughness: 1, flatShading: true }), lot.length));
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), un = new THREE.Vector3();
  const compteur = [0, 0, 0];
  arbres.forEach(([x, z, h, r, sorte = 0, essence], i) => {
    const y = altitude(x, z), rt = 0.65 + Math.min(r, 12) * 0.06, ombrelle = essence === 'ombrelle';
    // Couronnes aux proportions de la maquette, avec tronc dégagé dessous pour ne pas couvrir les allées (Hugues, 20 nov.)
    let cy, rx, ry;
    if (ombrelle) { rx = Math.max(r * 1.05, 2.5); ry = Math.max(0.55, h * 0.16); cy = y + h - ry * 0.85; }
    else if (sorte === 1) { rx = Math.max(r, h * 0.17); ry = h * 0.78; cy = y + h * 0.61; }
    else if (sorte === 2) { rx = Math.max(r * 1.25, h * 0.32); ry = h * 0.3; cy = y + h - ry; }
    else {
      rx = Math.max(r * 1.12, h * 0.28);
      const basMin = Math.min(h * 0.45, Math.max(2.8, h * 0.30));
      ry = Math.min(Math.max(rx * 0.65, h * 0.34), Math.max(0.8, (h - basMin) * 0.52));
      cy = y + h - ry;
    }
    const hautTronc = Math.max(1.5, cy - y);
    q.setFromAxisAngle(un.set(0, 1, 0), i * 2.4);
    tronc.setMatrixAt(i, m4.compose(new THREE.Vector3(x, y + hautTronc / 2, z), q, new THREE.Vector3(rt, hautTronc, rt)));
    tronc.setColorAt(i, new THREE.Color(sorte === 2 ? 0x241c14 : sorte === 1 ? 0x3d3024 : 0x4d3f33));
    const k = compteur[sorte]++;
    couronnes[sorte].setMatrixAt(k, m4.compose(new THREE.Vector3(x, cy, z), q, new THREE.Vector3(rx, ry, rx)));
    obstacles.cercles.push({ x, z, r: 0.35 * rt + 0.15 });
  });
  tronc.castShadow = ombres;
  scene.add(tronc);
  for (const c of couronnes) { c.castShadow = ombres; scene.add(c); }

  // Ifs : mêmes formes et tailles fixes que la maquette (maquette.js, « ifsCones » et « ifsBoules ») : boules
  // taillées toutes pareilles, cônes plus grands au sud du château. La hauteur LiDAR des ifs n'est pas utilisée :
  // sous les grands arbres, elle mesure l'arbre au-dessus (jusqu'à 18,7 m), d'où des ifs géants avant le 19 nov.
  const matIf = new THREE.MeshStandardMaterial({ color: 0x2f5530, roughness: 1 });
  const profils = {
    cone: [[0, 0], [0.85, 0], [1, 0.07], [0.78, 0.28], [0.42, 0.62], [0.12, 0.93], [0, 1]],
    boule: [[0, 0], [0.72, 0.04], [0.95, 0.22], [1, 0.45], [0.92, 0.68], [0.7, 0.88], [0.36, 0.98], [0, 1]],
  };
  for (const [forme, liste] of [['cone', D.ifs.filter(p => !p[4])], ['boule', D.ifs.filter(p => p[4])]]) {
    if (!liste.length) continue;
    const mesh = new THREE.InstancedMesh(new THREE.LatheGeometry(profils[forme].map(p => new THREE.Vector2(p[0], p[1])), 12), matIf, liste.length);
    liste.forEach(([x, z, hb, rb], i) => {
      // Boules : leurs vraies dimensions depuis la maquette v2.4.0 (bornées comme dans maquette.js)
      const borne = (v, a, b, d) => Math.min(b, Math.max(a, v || d));
      const [h, r] = forme === 'boule' ? [borne(hb, 0.5, 2, 0.95), borne(rb, 0.4, 1.35, 0.75)] : z > 0 ? [2.35, 0.85] : [1.0, 0.45];
      mesh.setMatrixAt(i, m4.compose(new THREE.Vector3(x, altitude(x, z), z), q.identity(), new THREE.Vector3(r, h, r)));
      obstacles.cercles.push({ x, z, r: r * 0.85 });
    });
    mesh.castShadow = ombres;
    scene.add(mesh);
  }
}

function textureGravier() {
  const c = document.createElement('canvas'); c.width = c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#c4beb2'; g.fillRect(0, 0, 512, 512);
  let graine = 3;
  const hasard = () => { graine = (graine * 16807) % 2147483647; return graine / 2147483647; };
  const teintes = ['#d6d1c6', '#aaa498', '#bdb7ab', '#e0dcd2', '#9a9488'];
  for (let i = 0; i < 9000; i++) {
    g.fillStyle = teintes[Math.floor(hasard() * teintes.length)];
    g.beginPath(); g.arc(hasard() * 512, hasard() * 512, 1 + hasard() * 2.2, 0, 7); g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

function textureHerbe() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#6f8a45'; g.fillRect(0, 0, 256, 256);
  let graine = 7;
  const hasard = () => { graine = (graine * 16807) % 2147483647; return graine / 2147483647; };
  for (let i = 0; i < 2600; i++) {
    g.fillStyle = ['#5f7b3a55', '#7f9a5244', '#86a05866', '#56703344', '#94a76244'][Math.floor(hasard() * 5)];
    g.beginPath(); g.arc(hasard() * 256, hasard() * 256, 1 + hasard() * 6, 0, 7); g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}
