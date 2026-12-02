// Le château, pièce par pièce. Positions en mètres autour du château (x vers l'est,
// z vers le sud) et altitudes en mètres. Sources : contour IGN pour l'emprise, LiDAR pour
// les hauteurs des toits, photos pour les formes et les matériaux.
//
// Fiabilité des fenêtres, relevées sur les photos de sources/photos/chateau/ :
//   nord (chateau-nord-face) : bonne, photo de face
//   sud (2026-hugues-sud-vue-ensemble-hiver, 2026-hugues-escalier-corps-octogonale-sud) : assez bonne
//   est du pavillon (2026-hugues-pavillon-est-biais) : moyenne, photo de biais
//   ouest (2026-hugues-ouest-depuis-allee-hiver, et une photo noir et blanc) : approximative, arbres devant
import * as THREE from 'three';

export const PIECES = {
  sommetFaitage: 136.4, gouttiere: 130.9, solNord: 122.4, solSud: 119.8,
  corps: [[-13.76, -3.56], [9, -6.79], [10.04, 3.12], [-11.83, 6.23]],
  faitageDepuisNord: 0.49,            // LiDAR, décalage corrigé : le faîtage est presque au milieu
  pavillon: { coins: [[8.56, -9.02], [17.56, -10.35], [18.9, -0.56], [9.95, 0.7]], gouttiere: 133.5, sommet: 141.4, epi: 142.1 },
  escalier: { coins: [[-2.53, 4.68], [2.98, 4.34], [3.27, 9.02], [-1.34, 9.46]], gouttiere: 132.8, sommet: 139.4 },
  // Sommets : LiDAR, tous points sauf sol (plan-masse/hauteurs-tours-lidar.csv) ; corniches estimées sur les photos
  tours: [
    { nom: 'tour ronde nord-ouest', x: -15.5, z: -2.11, r: 2.45, cotes: 18, gouttiere: 134, sommet: 139.6 },
    { nom: 'tour ronde sud-ouest', x: -14.32, z: 6.17, r: 2.45, cotes: 18, gouttiere: 134, sommet: 139.6 },
    { nom: 'tour octogonale', x: 12.9, z: 2.5, r: 2.9, cotes: 8, gouttiere: 133, sommet: 141.3, consoles: true }
  ],
  // [x, z, largeur, profondeur, sommet] : cheminées perpendiculaires au faîtage (fines vues N/S)
  // 13 nov. 2026 (Hugues) : des deux souches ouest, la nord est carrée, la sud rectangulaire (orientée nord-sud).
  // Mêmes positions et tailles que blender/chateau.py (centres LiDAR) ; ici le couronnement dépasse de 0,15 m le sommet.
  cheminees: [
    [-13.6, 2.2, 0.5, 0.85, 137.2],
    [-8.14, -0.38, 0.85, 0.85, 138.17],
    [-7.88, 1.95, 0.6, 1.3, 138.1],
    [-1.06, 0.44, 0.6, 1.3, 138.11],
    [3.31, -0.44, 0.6, 1.3, 138.14],
    [10.1, -3.81, 0.6, 1.3, 138.13],
    [17.94, -5.73, 1.0, 1.0, 139.4],
    [-12.3, 6.6, 0.9, 0.6, 136.1]
  ],
  nord: { travees: [0.183, 0.386, 0.668, 0.931], porte: 0.386, rdc: { y: 125.25, l: 1.7, h: 3.1 }, etage: { y: 129.2, l: 1.7, h: 2.6 }, lucarne: { y: 132.4, l: 1.45, h: 2 }, descentes: [0.29, 0.53, 0.995] },
  // Lucarnes de la façade sud, 0 = extrémité ouest de chaque section
  sudOuestT: [0.14, 0.79],
  sudEstT: 0.39
};

const V = (x, y, z) => new THREE.Vector3(x, y, z);

function murs(coins, bas, haut) {
  const pos = [], uv = [], ind = [];
  let u = 0;
  coins.forEach((p, i) => {
    const q = coins[(i + 1) % coins.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]), n = pos.length / 3;
    pos.push(p[0], bas, p[1], q[0], bas, q[1], q[0], haut, q[1], p[0], haut, p[1]);
    uv.push(u, bas, u + l, bas, u + l, haut, u, haut);
    ind.push(n, n + 2, n + 1, n, n + 3, n + 2);
    u += l;
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(ind); g.computeVertexNormals();
  return g;
}
function surfaces(triangles) {
  const pos = [], uv = [];
  triangles.forEach(([a, b, c]) => {
    const e1 = b.clone().sub(a).normalize(), n = c.clone().sub(a).cross(e1).normalize(), e2 = n.clone().cross(e1);
    [a, b, c].forEach(p => {
      pos.push(p.x, p.y, p.z);
      const d = p.clone().sub(a); uv.push(d.dot(e1), d.dot(e2));
    });
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.computeVertexNormals();
  return g;
}
const milieu = (a, b, t = 0.5) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

function toitQuatrePans([a, b, c, d], bas, haut, retrait) {
  const m1 = milieu(a, d), m2 = milieu(b, c);
  const r1 = milieu(m1, m2, retrait), r2 = milieu(m1, m2, 1 - retrait);
  const A = V(a[0], bas, a[1]), B = V(b[0], bas, b[1]), C = V(c[0], bas, c[1]), D = V(d[0], bas, d[1]);
  const R1 = V(r1[0], haut, r1[1]), R2 = V(r2[0], haut, r2[1]);
  return surfaces([[A, B, R2], [A, R2, R1], [B, C, R2], [C, D, R1], [C, R1, R2], [D, A, R1]]);
}

// Le contour IGN est décalé d'environ 1,1 m vers l'ouest et 1,0 m vers le sud par rapport au LiDAR :
// tout le château est déplacé d'un bloc (comme dans blender/chateau.py)
export const DECALAGE = [1.1, -1.0];

export function construireChateau(scene0, mat, ombres, altitude0) {
  const scene = new THREE.Group();
  scene.position.set(DECALAGE[0], 0, DECALAGE[1]); scene0.add(scene);
  const altitude = (x, z) => altitude0(x + DECALAGE[0], z + DECALAGE[1]);
  const P = PIECES, ajoute = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = ombres; scene.add(o); return o; };
  const bas = P.solSud - 1.2;

  // Corps de logis
  ajoute(murs(P.corps, bas, P.gouttiere), mat.pierre);
  const [a, b, c, d] = P.corps, f = P.faitageDepuisNord;
  const r1 = milieu(a, d, f), r2 = milieu(b, c, f);
  const A = V(a[0], P.gouttiere, a[1]), B = V(b[0], P.gouttiere, b[1]), C = V(c[0], P.gouttiere, c[1]), D = V(d[0], P.gouttiere, d[1]);
  const R1 = V(r1[0], P.sommetFaitage, r1[1]), R2 = V(r2[0], P.sommetFaitage, r2[1]);
  ajoute(surfaces([[A, B, R2], [A, R2, R1], [C, D, R1], [C, R1, R2], [B, C, R2], [D, A, R1]]), mat.ardoise);

  // Pavillon est et tour d'escalier : toits très pentus, avec un petit faîtage et ses épis
  const pv = P.pavillon, es = P.escalier;
  // La tour d'escalier est à angles droits : le contour IGN, un peu en trapèze, est redressé
  {
    const k = es.coins, lg = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
    const large = (lg(k[0], k[1]) + lg(k[3], k[2])) / 2, prof = (lg(k[1], k[2]) + lg(k[0], k[3])) / 2;
    const cx = k.reduce((s, p) => s + p[0], 0) / 4, cz = k.reduce((s, p) => s + p[1], 0) / 4;
    const ux = (k[1][0] - k[0][0]) / lg(k[0], k[1]), uz = (k[1][1] - k[0][1]) / lg(k[0], k[1]);
    es.coins = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => [cx + ux * u * large / 2 - uz * v * prof / 2, cz + uz * u * large / 2 + ux * v * prof / 2]);
    es.droit = [ux, uz];
  }
  ajoute(murs(pv.coins, bas, pv.gouttiere), mat.pierre);
  ajoute(toitQuatrePans(pv.coins, pv.gouttiere, pv.sommet, 0.3), mat.ardoise);
  ajoute(murs(es.coins, bas, es.gouttiere), mat.pierre);
  ajoute(toitQuatrePans(es.coins, es.gouttiere, es.sommet, 0.38), mat.ardoise);
  const epis = (coins, retrait, sommet) => {
    const m1 = milieu(coins[0], coins[3]), m2 = milieu(coins[1], coins[2]);
    [retrait, 1 - retrait].forEach(u => {
      const q = milieu(m1, m2, u), e = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.14, 1.1, 8), mat.zinc);
      e.position.set(q[0], sommet + 0.45, q[1]); scene.add(e);
    });
  };
  epis(pv.coins, 0.3, pv.sommet); epis(es.coins, 0.38, es.sommet);

  // Tours, corniches, bandeau mouluré, consoles de la tour octogonale
  P.tours.forEach(t => {
    const fut = new THREE.CylinderGeometry(t.r, t.r * 1.03, t.gouttiere - bas, t.cotes, 1, true);
    const uv = fut.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 6.28 * t.r, uv.getY(i) * (t.gouttiere - bas));
    const o = ajoute(fut, mat.pierre); o.position.set(t.x, (t.gouttiere + bas) / 2, t.z);
    [[t.gouttiere, 0.35, 0.3], [t.gouttiere - 3.1, 0.2, 0.12]].forEach(([y, h, s]) => {
      const bd = new THREE.Mesh(new THREE.CylinderGeometry(t.r + s, t.r + s, h, t.cotes), mat.encadrement);
      bd.position.set(t.x, y, t.z); scene.add(bd);
    });
    const hc = t.sommet - t.gouttiere, cone = new THREE.ConeGeometry(t.r + 0.45, hc, t.cotes, 1, true);
    const uc = cone.attributes.uv; for (let i = 0; i < uc.count; i++) uc.setXY(i, uc.getX(i) * 6.28 * t.r, uc.getY(i) * hc);
    const co = ajoute(cone, mat.ardoise); co.position.set(t.x, t.gouttiere + hc / 2 + 0.15, t.z);
    const e = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.1, 1.5, 6), mat.zinc);
    e.position.set(t.x, t.sommet + 0.8, t.z); scene.add(e);
    if (t.consoles) {
      const nb = 24, cons = new THREE.InstancedMesh(new THREE.BoxGeometry(0.32, 0.55, 0.42), mat.encadrement, nb), m0 = new THREE.Matrix4(), r0 = new THREE.Quaternion();
      for (let i = 0; i < nb; i++) {
        const an = i / nb * 6.2832;
        r0.setFromAxisAngle(V(0, 1, 0), -an);
        m0.compose(V(t.x + Math.cos(an) * (t.r + 0.05), t.gouttiere - 0.5, t.z + Math.sin(an) * (t.r + 0.05)), r0, V(1, 1, 1));
        cons.setMatrixAt(i, m0);
      }
      scene.add(cons);
    }
  });

  // Petite tourelle de brique, dans l'angle de la tour d'escalier et de la façade sud : elle part
  // d'un cul-de-lampe en haut du mur et monte au-dessus du toit (photos aériennes et drone)
  {
    const [ux, uz] = es.droit, k = es.coins[1], x = k[0] + ux * 1.05 - uz * 1.0, z = k[1] + uz * 1.05 + ux * 1.0;
    const r = 1.05, y0 = 127, y1 = 134.2, sommet = 138.8;
    const g = new THREE.CylinderGeometry(r, r, y1 - y0, 14, 1, true), u = g.attributes.uv;
    for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 6.6, u.getY(i) * (y1 - y0));
    const fut = ajoute(g, mat.brique); fut.position.set(x, (y0 + y1) / 2, z);
    const pied = new THREE.Mesh(new THREE.ConeGeometry(r, 1.7, 14), mat.encadrement); pied.rotation.x = Math.PI; pied.position.set(x, y0 - 0.85, z); pied.castShadow = ombres; scene.add(pied);
    const cone = new THREE.ConeGeometry(r + 0.3, sommet - y1, 14, 1, true), uc = cone.attributes.uv;
    for (let i = 0; i < uc.count; i++) uc.setXY(i, uc.getX(i) * 6.6, uc.getY(i) * (sommet - y1));
    const co = ajoute(cone, mat.ardoise); co.position.set(x, (sommet + y1) / 2, z);
    const bd = new THREE.Mesh(new THREE.CylinderGeometry(r + 0.14, r + 0.14, 0.26, 14), mat.encadrement); bd.position.set(x, y1, z); scene.add(bd);
    const e = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.08, 1, 6), mat.zinc); e.position.set(x, sommet + 0.5, z); scene.add(e);
    es.tourelle = { x, z, r };
  }

  // Cheminées de brique
  P.cheminees.forEach(([x, z, l, pr, sommet]) => {
    const h = sommet - 130, g = new THREE.BoxGeometry(l, h, pr);
    const u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * Math.max(l, pr), u.getY(i) * h);
    const o = ajoute(g, mat.brique); o.position.set(x, 130 + h / 2, z); o.rotation.y = 0.14;
    const k = new THREE.Mesh(new THREE.BoxGeometry(l + 0.25, 0.3, pr + 0.25), mat.encadrement);
    k.position.set(x, sommet, z); k.rotation.y = 0.14; scene.add(k);
  });

  // Corniches
  const corniche = (p, q, y) => {
    const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const o = new THREE.Mesh(new THREE.BoxGeometry(l + 0.2, 0.3, 0.6), mat.encadrement);
    o.position.set((p[0] + q[0]) / 2, y, (p[1] + q[1]) / 2);
    o.rotation.y = -Math.atan2(q[1] - p[1], q[0] - p[0]);
    scene.add(o);
  };
  P.corps.forEach((p, i) => { if (i % 2 === 0) corniche(p, P.corps[(i + 1) % 4], P.gouttiere - 0.1); });
  pv.coins.forEach((p, i) => corniche(p, pv.coins[(i + 1) % 4], pv.gouttiere - 0.1));
  es.coins.forEach((p, i) => corniche(p, es.coins[(i + 1) % 4], es.gouttiere - 0.1));

  // Chaînes d'angle en harpe : tour d'escalier seulement, de la couleur de l'enduit (photos)
  const chaine = [];
  es.coins.forEach(p => { for (let y = 120.2, i = 0; y < es.gouttiere - 0.5; y += 0.68, i++) chaine.push([p[0], y, p[1], i % 2 ? 0.48 : 0.72]); });
  const chaines = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 0.62, 1), mat.chaine, chaine.length);
  { const m0 = new THREE.Matrix4(), r0 = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), 0.08);
    chaine.forEach(([x, y, z, l], i) => { m0.compose(V(x, y, z), r0, V(l, 1, l)); chaines.setMatrixAt(i, m0); }); }
  chaines.castShadow = ombres; scene.add(chaines);

  // --- Fenêtres ---------------------------------------------------------------------------
  // l >= 1,2 m : double, avec meneau et traverse de pierre. Plus étroite : un seul vantail.
  const fen = [];
  const pose = (x, z, ang, y, l, h) => fen.push({ x, y, z, ang, l, h });
  const sur = (p, q, t, y, l, h) => { const m = milieu(p, q, t); pose(m[0], m[1], Math.atan2(q[1] - p[1], q[0] - p[0]), y, l, h); };
  const surTour = (t, cap, y, l, h) => pose(t.x + Math.cos(cap) * t.r, t.z + Math.sin(cap) * t.r, cap + Math.PI / 2, y, l, h);
  const angN = Math.atan2(b[1] - a[1], b[0] - a[0]);
  const surCorpsNord = t => milieu(b, a, t);
  const N = P.nord;
  // Nord : 4 travées irrégulières
  N.travees.forEach(t => {
    if (t !== N.porte) sur(b, a, t, N.rdc.y, N.rdc.l, N.rdc.h);
    sur(b, a, t, N.etage.y, N.etage.l, N.etage.h);
  });
  const [p0, p1, p2, p3] = pv.coins;
  // Pavillon nord : une seule colonne, décalée
  [[121.7, 0.5, 0.9], [125.2, 3.1, 1.45], [129.4, 2.7, 1.45], [132.55, 0.95, 1.45]].forEach(([y, h, l]) => sur(p1, p0, 0.384, y, l, h));
  // Pavillon est : deux colonnes, quatre niveaux à gauche et trois à droite (vu de l'est)
  [[121.8, 1.3, 1.2], [125.2, 2.4, 1.3], [129.6, 2.1, 1.3], [132.7, 1.1, 1.3]].forEach(([y, h, l]) => sur(p2, p1, 0.27, y, l, h));
  [[125.2, 2.4, 1.3], [129.6, 2.1, 1.3], [132.7, 1.1, 1.3]].forEach(([y, h, l]) => sur(p2, p1, 0.78, y, l, h));
  // Pavillon sud : une colonne double (photo de la gargouille)
  [[124.5, 2.6, 1.7], [128.5, 2.6, 1.7]].forEach(([y, h, l]) => sur(p3, p2, 0.42, y, l, h));
  // Pavillon ouest : fenêtres au-dessus de la toiture nord du corps de logis
  [[128.5, 2.1, 1.25], [132.25, 1.0, 1.25]].forEach(([y, h, l]) => sur(p3, p0, 0.75, y, l, h));
  // Sud, section ouest : deux colonnes, deux niveaux
  const es0 = es.coins[0], es1 = es.coins[1];
  P.sudOuestT.forEach((t, i) => [[124, 2.7, i ? 1.55 : 1.8], [127.8, 2.7, i ? 1.55 : 1.8]].forEach(([y, h, l]) => sur(d, es0, t, y, l, h)));
  // Sud, section est : grande colonne, fenêtre étroite
  [[123.4, 2.7, 1.5], [127, 2.5, 1.5]].forEach(([y, h, l]) => sur(es1, c, P.sudEstT, y, l, h));
  sur(es1, c, 0.93, 127.4, 0.5, 2.2);
  // Tour d'escalier, face sud : colonne centrale
  [[126.1, 2.1, 1.15], [130.1, 2.1, 1.15]].forEach(([y, h, l]) => sur(es.coins[2], es.coins[3], 0.5, y, l, h));
  // Tour sud-ouest, côté sud
  const [tNO, tSO, tOc] = P.tours;
  [[124.7, 2.9, 1.25], [128.3, 1.9, 1.3], [131.6, 1.6, 1.3]].forEach(([y, h, l]) => surTour(tSO, 1.45, y, l, h));
  // Tour octogonale, côté sud : quatre niveaux étroits
  [[123.5, 2.4, 0.85], [127.3, 2.4, 0.85], [130.5, 2, 0.85]].forEach(([y, h, l]) => surTour(tOc, 1.57, y, l, h));
  // Tour nord-ouest, côté nord
  surTour(tNO, -1.72, 132.2, 1.1, 1.7); surTour(tNO, -1.72, 129.2, 1.2, 2.6);
  // Ouest : porte entre les tours, fenêtre au-dessus ; une fenêtre par tour côté ouest
  surTour(tNO, 3.3, 124.8, 1.35, 2.5); surTour(tNO, 3.3, 128.5, 1.3, 2.2);
  surTour(tSO, 3.1, 124.8, 1.35, 2.5); surTour(tSO, 3.1, 128.5, 1.3, 2.2);
  sur(d, a, 0.47, 127.8, 1.5, 2.3);

  // Lucarnes : montants, fronton triangulaire, fleuron et pinacles (photos de détail)
  const luc = [];
  const lucarne = (p, q, t, y, opts = {}) => { const m = milieu(p, q, t); luc.push({ x: m[0], z: m[1], ang: Math.atan2(q[1] - p[1], q[0] - p[0]), y, l: 1.45, h: 2, large: 2.05, haut: 2.9, recul: 0, ...opts }); };
  N.travees.forEach((t, i) => lucarne(b, a, t, P.gouttiere - 0.25, i === 3 ? { l: 0.8, large: 1.45, haut: 2.6 } : {}));
  lucarne(p1, p0, 0.384, pv.gouttiere + 0.05, { recul: 0.1, l: 1.2, large: 1.8, haut: 2.7 });
  P.sudOuestT.forEach((t, i) => lucarne(d, es0, t, P.gouttiere - 0.25, i ? { l: 0.8, large: 1.4, haut: 2.6 } : {}));
  lucarne(es1, c, P.sudEstT, P.gouttiere - 0.25, {});
  lucarne(es.coins[2], es.coins[3], 0.5, es.gouttiere + 0.1, { recul: 0.7, l: 0.85, large: 1.45, haut: 2.1, h: 1.5 });
  lucarne(p3, p2, 0.42, pv.gouttiere + 0.05, { recul: 1.15, l: 1.15, large: 1.75, haut: 2.5 });
  // Lucarnes posées sur les cônes des tours sud-ouest et octogonale
  [[tSO, 1.45], [tOc, 1.57]].forEach(([t, cap]) => {
    const x = t.x + Math.cos(cap) * (t.r - 0.4), z = t.z + Math.sin(cap) * (t.r - 0.4), an = cap + Math.PI / 2;
    luc.push({ x, z, ang: an, y: t.gouttiere + 0.1, l: 0.75, h: 1.4, large: 1.3, haut: 2, recul: 0 });
  });
  const centre = V((a[0] + c[0]) / 2, 0, (a[1] + c[1]) / 2);
  const fronton = larg => {
    const s = new THREE.Shape(); s.moveTo(-larg / 2, 0); s.lineTo(larg / 2, 0); s.lineTo(0, larg * 0.72); s.closePath();
    return new THREE.ExtrudeGeometry(s, { depth: 0.3, bevelEnabled: false });
  };
  luc.forEach(l => {
    const bloc = new THREE.Group();
    const dehors = V(l.x - centre.x, 0, l.z - centre.z);
    const n = V(Math.sin(l.ang), 0, -Math.cos(l.ang)); if (n.dot(dehors) < 0) n.negate();
    const face = 0.7;
    const corps = new THREE.Mesh(new THREE.BoxGeometry(l.large, l.haut, 1.3), mat.encadrement); corps.position.set(0, l.haut / 2, 0);
    const pan = new THREE.Mesh(new THREE.BoxGeometry(l.l, l.h, 1.36), l.l >= 1.2 ? mat.fenetre : mat.fenetreEtroite); pan.position.set(0, l.h / 2 + 0.3, 0);
    const fr = new THREE.Mesh(fronton(l.large + 0.1), mat.encadrement); fr.position.set(0, l.haut, face - 0.3);
    const fl = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.7, 6), mat.encadrement); fl.position.set(0, l.haut + (l.large + 0.1) * 0.72 + 0.25, face - 0.15);
    const toit = new THREE.Mesh(new THREE.BoxGeometry(l.large * 0.92, 0.2, 2.2), mat.ardoise); toit.position.set(0, l.haut + 0.25, -0.75); toit.rotation.x = 0.32;
    bloc.add(corps, pan, fr, fl, toit);
    [-1, 1].forEach(s => {
      const pi = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.55, 6), mat.encadrement); pi.position.set(s * (l.large / 2 + 0.02), l.haut + 0.25, face - 0.15); bloc.add(pi);
    });
    bloc.position.set(l.x - n.x * l.recul, l.y, l.z - n.z * l.recul);
    bloc.rotation.y = Math.atan2(n.x, n.z);
    bloc.traverse(o => { if (o.isMesh) o.castShadow = ombres; });
    scene.add(bloc);
  });

  // Fenêtres doubles et étroites, chacune dans son encadrement de pierre
  const m = new THREE.Matrix4(), rot = new THREE.Quaternion(), axe = V(0, 1, 0);
  const doubles = fen.filter(w => w.l >= 1.2), etroites = fen.filter(w => w.l < 1.2);
  const cadres = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 0.36), mat.encadrement, fen.length);
  const vit = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 0.42), mat.fenetre, doubles.length);
  const vit2 = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 0.42), mat.fenetreEtroite, etroites.length);
  fen.forEach((w, i) => { rot.setFromAxisAngle(axe, -w.ang); m.compose(V(w.x, w.y, w.z), rot, V(w.l + 0.34, w.h + 0.34, 1)); cadres.setMatrixAt(i, m); });
  doubles.forEach((w, i) => { rot.setFromAxisAngle(axe, -w.ang); m.compose(V(w.x, w.y, w.z), rot, V(w.l, w.h, 1)); vit.setMatrixAt(i, m); });
  etroites.forEach((w, i) => { rot.setFromAxisAngle(axe, -w.ang); m.compose(V(w.x, w.y, w.z), rot, V(w.l, w.h, 1)); vit2.setMatrixAt(i, m); });
  scene.add(cadres, vit, vit2);

  // --- Porte nord en plein cintre, décor sculpté, perron (photo de détail) ------------------------
  const nord = V(a[1] - b[1], 0, b[0] - a[0]).normalize(); if (nord.z > 0) nord.negate();
  const [px, pz] = surCorpsNord(N.porte), solPorte = altitude(px + nord.x * 1.5, pz + nord.z * 1.5);
  const place = (o, x, y, z, ombre = true) => { o.position.set(x, y, z); o.rotation.y = -angN + Math.PI; o.castShadow = ombre && ombres; scene.add(o); };
  const arche = (larg, hDroite, ep) => {
    const s = new THREE.Shape(), r = larg / 2;
    s.moveTo(-r, 0); s.lineTo(r, 0); s.lineTo(r, hDroite); s.absarc(0, hDroite, r, 0, Math.PI, false); s.lineTo(-r, 0);
    return new THREE.ExtrudeGeometry(s, { depth: ep, bevelEnabled: false, curveSegments: 20 });
  };
  place(new THREE.Mesh(arche(2.6, 2.75, 0.3), mat.encadrement), px, solPorte + 0.2, pz);
  // La porte elle-même : même forme, image plaquée sur la hauteur totale
  const gp = arche(1.85, 2.75, 0.34), up = gp.attributes.uv, pp = gp.attributes.position;
  for (let i = 0; i < up.count; i++) up.setXY(i, (pp.getX(i) + 0.925) / 1.85, pp.getY(i) / 3.675);
  place(new THREE.Mesh(gp, mat.porte), px, solPorte + 0.2, pz);
  // Allège sculptée entre la porte et la fenêtre : arcades et blason
  place(new THREE.Mesh(new THREE.BoxGeometry(2.7, 1.25, 0.32), mat.decorPorte), px, solPorte + 4.35, pz);
  [[3.6, 1.3, 0.1], [3.2, 0.9, 0.25], [2.9, 0.5, 0.4]].forEach(([l, pr, y]) => {
    place(new THREE.Mesh(new THREE.BoxGeometry(l, 0.2, pr), mat.marche), px + nord.x * pr * 0.5, solPorte + y, pz + nord.z * pr * 0.5);
  });
  // Porte ouest entre les tours, avec son perron
  const [wx, wz] = milieu(d, a, 0.47), angO = Math.atan2(a[1] - d[1], a[0] - d[0]), solO = altitude(wx - 1.5, wz);
  { const o = new THREE.Mesh(new THREE.BoxGeometry(2.3, 3.5, 0.36), mat.encadrement); o.position.set(wx, solO + 2.1, wz); o.rotation.y = -angO; scene.add(o);
    const v = new THREE.Mesh(new THREE.BoxGeometry(1.8, 3.1, 0.42), mat.fenetre); v.position.copy(o.position); v.rotation.y = -angO; scene.add(v);
    [[3, 1.1, 0.1], [2.6, 0.7, 0.25]].forEach(([l, pr, y]) => { const s = new THREE.Mesh(new THREE.BoxGeometry(pr, 0.2, l), mat.marche); s.position.set(wx - pr / 2, solO + y, wz); s.rotation.y = -angO + Math.PI / 2; scene.add(s); }); }

  // --- Descentes d'eau en zinc ----------------------------------------------------------------
  N.descentes.forEach(t => {
    const [x, z] = surCorpsNord(t);
    const o = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, P.gouttiere - 122, 6), mat.zinc);
    o.position.set(x + nord.x * 0.12, (P.gouttiere + 122) / 2, z + nord.z * 0.12); scene.add(o);
  });

  // --- Hortensias rose foncé, de part et d'autre de la porte ---------------------------------------
  // 11 nov. 2026 (Hugues) : les hortensias ne vont pas aussi loin sur le perron (départ à t=0.47)
  const massifs = [[0.11, 0.29, 4], [0.47, 0.955, 14]];
  const pieds = [];
  massifs.forEach(([t0, t1, nb]) => {
    for (let i = 0; i < nb; i++) {
      const t = t0 + (t1 - t0) * (i + 0.5) / nb, [x, z] = surCorpsNord(t);
      const dec = 0.95 + ((i * 0.618) % 1) * 0.2, x1 = x + nord.x * dec, z1 = z + nord.z * dec;
      if (Math.abs(t - N.porte) < 0.05) continue;
      pieds.push([x1, altitude(x1, z1), z1, 0.62 + ((i * 0.37) % 1) * 0.26]);
    }
  });
  const feuilles = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ color: 0x2c4a2a, roughness: 1, map: mat.detailsSol }), pieds.length);
  const FLEURS = 16, fleurs = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.1, 1), new THREE.MeshStandardMaterial({ roughness: 0.9 }), pieds.length * FLEURS);
  const coul = new THREE.Color(), r0 = new THREE.Quaternion();
  pieds.forEach(([x, y, z, r], i) => {
    m.compose(V(x, y + r * 0.75, z), r0, V(r * 1.1, r * 0.95, r * 1.1)); feuilles.setMatrixAt(i, m);
    for (let k = 0; k < FLEURS; k++) {
      const a0 = (i * 2.4 + k * 2.39996), hy = 0.12 + (k / FLEURS) * 0.8, rr = Math.sqrt(1 - hy * hy);
      m.compose(V(x + Math.cos(a0) * rr * r * 1.06, y + r * 0.75 + hy * r * 0.92, z + Math.sin(a0) * rr * r * 1.06), r0, V(1, 1, 1));
      fleurs.setMatrixAt(i * FLEURS + k, m);
      coul.setHSL(0.92 + ((i + k) * 0.13 % 1) * 0.04, 0.68, 0.34 + ((i * 3 + k) * 0.17 % 1) * 0.16); fleurs.setColorAt(i * FLEURS + k, coul);
    }
  });
  feuilles.castShadow = ombres; scene.add(feuilles, fleurs);
}
