// Décor ajouté à la maquette en v2.4.0 (buissons, bordures de boules du potager, pergola à arceaux, tunnel
// végétal), dessiné plus simplement que dans maquette-3d/maquette.js pour rester fluide sur téléphone.
// Les données viennent de donnees.js (D.buissons, D.bordures_boules, D.pergolas, D.tunnels) : quand la maquette
// les change, le jeu suit. Buissons, boules et pieds d'arceaux sont des obstacles ; le tunnel passe au-dessus.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { altitude, obstacles } from './monde.js';

const D = window.RENAUDIERE;

// Boule un peu irrégulière, base posée au sol (y de 0 à 1)
function geoBoule() {
  const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position;
  for (let k = 0; k < p.count; k++) {
    const x = p.getX(k), y = p.getY(k), z = p.getZ(k), n = 1 + 0.06 * Math.sin(x * 6.3 + z * 4.1);
    p.setXYZ(k, x * n, Math.max(0, (y + 0.82) / 1.82) * n, z * n);
  }
  g.computeVertexNormals(); return g;
}
// Plusieurs lobes fusionnés (buisson, rosier)
function geoLobes(lobes, detail = 1) {
  return mergeGeometries(lobes.map(([cx, cy, cz, rx, ry, rz]) => {
    const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position;
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k), f = 1 + 0.11 * Math.sin(x * 5.2 + z * 4.7);
      p.setXYZ(k, cx + x * rx * f, Math.max(-0.04, cy + y * ry * f), cz + z * rz * f);
    }
    g.computeVertexNormals(); return g;
  }));
}
function instances(geo, liste, ombres, poser) {
  if (!liste.length) return null;
  const mesh = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, flatShading: true }), liste.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), haut = new THREE.Vector3(0, 1, 0), c = new THREE.Color(), pos = new THREE.Vector3(), ech = new THREE.Vector3();
  liste.forEach((el, i) => {
    poser(el, i, pos, ech, c);
    q.setFromAxisAngle(haut, i * 2.1);
    mesh.setMatrixAt(i, m.compose(pos, q, ech)); mesh.setColorAt(i, c);
  });
  mesh.castShadow = ombres; return mesh;
}

export function construireDecor(scene, ombres) {
  // Bordures en boules basses du potager
  const bordures = D.bordures_boules || [];
  const mb = instances(geoBoule(), bordures, ombres, ([x, z, h, r], i, pos, ech, c) => {
    pos.set(x, altitude(x, z), z); ech.set(r || 0.45, h || 0.55, r || 0.45);
    c.setHSL(0.26 + (i * 0.29 % 1) * 0.04, 0.30, 0.27 + (i * 0.53 % 1) * 0.05);
    obstacles.cercles.push({ x, z, r: (r || 0.45) * 0.8 });
  });
  if (mb) scene.add(mb);

  // Buissons et massifs : couronne basse à plusieurs lobes
  const buissons = D.buissons || [];
  const lobes = [[0, 0.48, 0, 0.64, 0.52, 0.64], [0.42, 0.36, 0.2, 0.52, 0.42, 0.5], [-0.4, 0.38, 0.26, 0.5, 0.42, 0.48],
    [0.18, 0.34, -0.42, 0.48, 0.4, 0.48], [-0.28, 0.32, -0.34, 0.46, 0.38, 0.46]];
  const mbu = instances(geoLobes(lobes), buissons, ombres, ([x, z, h, r], i, pos, ech, c) => {
    const ry = Math.max(0.5, h || 1.6), rx = Math.max(0.45, r || 1.4);
    pos.set(x, altitude(x, z) - 0.05, z); ech.set(rx, ry, rx);
    c.setHSL(0.25 + (i * 0.41 % 1) * 0.07, 0.30 + (i * 0.23 % 1) * 0.12, 0.21 + (i * 0.618 % 1) * 0.09);
    obstacles.cercles.push({ x, z, r: rx * 0.75 });
  });
  if (mbu) scene.add(mbu);

  // Pergolas à arceaux métalliques, rosiers au pied de chaque arceau
  const tubes = [], pieds = [];
  const haut = new THREE.Vector3(0, 1, 0), qt = new THREE.Quaternion();
  const tube = (a, b, rayon) => {
    const dir = new THREE.Vector3().subVectors(b, a), l = dir.length();
    if (l < 0.02) return;
    const g = new THREE.CylinderGeometry(rayon, rayon, l, 5);
    g.applyQuaternion(qt.setFromUnitVectors(haut, dir.normalize()));
    const mil = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5); g.translate(mil.x, mil.y, mil.z);
    tubes.push(g);
  };
  for (const pg of D.pergolas || []) {
    const demi = (pg.largeur || 3.5) / 2, h = pg.hauteur || 2.5;
    for (let i = 0; i + 1 < pg.points.length; i++) {
      const [ax, az] = pg.points[i], [bx, bz] = pg.points[i + 1], l = Math.hypot(bx - ax, bz - az);
      if (l < 1) continue;
      const nx = -(bz - az) / l, nz = (bx - ax) / l, n = Math.max(2, Math.round(l / 3.4) + 1);
      for (let k = 0; k < n; k++) {
        const t = k / (n - 1), cx = ax + (bx - ax) * t, cz = az + (bz - az) * t;
        const g = [cx + nx * demi, cz + nz * demi], d = [cx - nx * demi, cz - nz * demi];
        const yg = altitude(...g), yd = altitude(...d), yc = altitude(cx, cz);
        const G1 = new THREE.Vector3(g[0], yg + h * 0.86, g[1]), D1 = new THREE.Vector3(d[0], yd + h * 0.86, d[1]), C = new THREE.Vector3(cx, yc + h, cz);
        tube(new THREE.Vector3(g[0], yg - 0.1, g[1]), G1, 0.035); tube(new THREE.Vector3(d[0], yd - 0.1, d[1]), D1, 0.035);
        tube(G1, C, 0.03); tube(D1, C, 0.03);
        for (const [px, pz] of [g, d]) { pieds.push([px, pz]); obstacles.cercles.push({ x: px, z: pz, r: 0.25 }); }
      }
    }
  }
  if (tubes.length) {
    const o = new THREE.Mesh(mergeGeometries(tubes), new THREE.MeshStandardMaterial({ color: 0x2f3b35, roughness: 0.7, metalness: 0.4 }));
    o.castShadow = ombres; scene.add(o);
  }
  const rosier = geoLobes([[0, 0.28, 0, 0.28, 0.3, 0.28], [0.08, 0.62, -0.05, 0.24, 0.32, 0.24], [-0.07, 0.98, 0.06, 0.22, 0.3, 0.22], [0.05, 1.32, 0.04, 0.19, 0.26, 0.19]], 0);
  const mr = instances(rosier, pieds, ombres, ([x, z], i, pos, ech, c) => {
    pos.set(x, altitude(x, z), z); ech.set(1, 0.65 + (i * 0.37 % 1) * 0.95, 1);
    // Feuillage piqué de rose : un rosier sur trois plus fleuri
    if (i % 3 === 0) c.setHex(0xd27a92); else c.setHSL(0.28 + (i * 0.23 % 1) * 0.04, 0.38, 0.24);
  });
  if (mr) scene.add(mr);

  // Potager de l'été 2017 (v2.14.0) : rangs de cultures légers (InstancedMesh, non bloquants pour le kart)
  if ((D.cultures || []).length) {
    const CULT = {
      courgettes: { pas: 1.0, r: 0.5, h: 0.5, teinte: [0.27, 0.42, 0.22], fruit: 0xe0b020, nFruit: 1, rf: 0.08 },
      persil: { pas: 0.45, r: 0.2, h: 0.3, teinte: [0.30, 0.55, 0.30] },
      potirons: { pas: 1.2, r: 0.7, h: 0.45, teinte: [0.26, 0.38, 0.24], fruit: 0xd9731c, nFruit: 1, rf: 0.2 },
      rhubarbe: { pas: 1.1, r: 0.6, h: 0.75, teinte: [0.25, 0.45, 0.26], fruit: 0xa8323c, nFruit: 1, rf: 0.05 },
      groseilliers: { pas: 1.3, r: 0.55, h: 1.2, teinte: [0.26, 0.36, 0.22], fruit: 0xc8202c, nFruit: 3, rf: 0.04 },
      framboisiers: { pas: 0.6, r: 0.34, h: 1.6, teinte: [0.25, 0.40, 0.26], fruit: 0xc2304a, nFruit: 2, rf: 0.04 },
    };
    const plants = [], fruits = [];
    for (const rg of D.cultures) {
      const C = CULT[rg.culture]; if (!C) continue;
      for (let i = 0; i + 1 < rg.points.length; i++) {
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
    }
    const mp = instances(geoBoule(), plants, ombres, ([x, z, hh, rr, C, j], i, pos, ech, c) => {
      pos.set(x, altitude(x, z) - 0.03, z); ech.set(rr, hh, rr);
      c.setHSL(C.teinte[0] + (j - 0.5) * 0.03, C.teinte[1], C.teinte[2] + (j - 0.5) * 0.05);
    });
    if (mp) scene.add(mp);
    if (fruits.length) {
      const mf = instances(new THREE.IcosahedronGeometry(1, 0), fruits, false, ([x, z, yf, rf, coul], i, pos, ech, c) => {
        pos.set(x, altitude(x, z) + yf, z); ech.set(rf, rf * (coul === 0xd9731c ? 0.75 : 1), rf);
        c.setHex(coul);
      });
      if (mf) scene.add(mf);
    }
  }

  // Portillons de bois (passage dans la haie de buis de la piscine, v2.14.0) : deux vantaux à claire-voie
  for (const pt of D.portillons || []) {
    const [[ax, az], [bx, bz]] = [pt.points[0], pt.points[pt.points.length - 1]];
    const len = Math.hypot(bx - ax, bz - az), ang = Math.atan2(bz - az, bx - ax), h = pt.hauteur || 1.2;
    const g = [], lv = len / 2 - 0.04;
    for (const s of [0, 1]) {
      const cx = s ? len - lv / 2 - 0.02 : lv / 2 + 0.02;
      for (const yy of [0.12, h - 0.1]) { const b = new THREE.BoxGeometry(lv, 0.08, 0.05); b.translate(cx, yy, 0); g.push(b); }
      for (let k = 0; k < 5; k++) { const b = new THREE.BoxGeometry(0.07, h - 0.05, 0.04); b.translate(cx - lv / 2 + 0.05 + k * (lv - 0.1) / 4, h / 2, 0); g.push(b); }
    }
    for (const xx of [0, len]) { const b = new THREE.BoxGeometry(0.12, h + 0.15, 0.12); b.translate(xx, (h + 0.15) / 2, 0); g.push(b); }
    const o = new THREE.Mesh(mergeGeometries(g), new THREE.MeshStandardMaterial({ color: 0x7a5a3a, roughness: 0.9 }));
    o.position.set(ax, Math.min(altitude(ax, az), altitude(bx, bz)), az); o.rotation.y = -ang;
    o.castShadow = ombres; scene.add(o);
  }

  // Tunnel végétal (maquette v2.7.1) : taillé plat dehors (côtés et toit), creusé en arche dedans ; même coupe
  // que maquette.js. On passe dessous ; ses deux côtés (0,85 m d'épaisseur) sont des murs.
  const matTunnel = new THREE.MeshStandardMaterial({ color: 0x3f6a30, roughness: 1, flatShading: true });
  for (const tn of D.tunnels || []) {
    const [a, b] = tn.points, l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1) continue;
    const demiInt = Math.max(1.2, (tn.largeur || 3.2) / 2), ep = 0.85, demiExt = demiInt + ep;
    const hExt = tn.hauteur || 3.8, hPied = 1.65, hClef = Math.min(hExt - 0.65, 3.0);
    const sh = new THREE.Shape();
    sh.moveTo(-demiExt, -0.5); sh.lineTo(-demiExt, hExt); sh.lineTo(demiExt, hExt); sh.lineTo(demiExt, -0.5);
    sh.lineTo(demiInt, -0.5); sh.lineTo(demiInt, hPied);
    for (let i = 1; i <= 18; i++) { const an = i / 18 * Math.PI; sh.lineTo(Math.cos(an) * demiInt, hPied + Math.sin(an) * (hClef - hPied)); }
    sh.lineTo(-demiInt, -0.5); sh.closePath();
    const steps = Math.max(2, Math.ceil(l / 2));
    const g = new THREE.ExtrudeGeometry(sh, { depth: l, bevelEnabled: false, steps });
    const posT = g.attributes.position;
    for (let k = 0; k < posT.count; k++) {
      const t = THREE.MathUtils.clamp(posT.getZ(k) / l, 0, 1);
      posT.setY(k, posT.getY(k) + altitude(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t));
    }
    g.rotateY(Math.atan2(b[0] - a[0], b[1] - a[1])); g.translate(a[0], 0, a[1]); g.computeVertexNormals();
    const o = new THREE.Mesh(g, matTunnel); o.castShadow = ombres; o.receiveShadow = true; scene.add(o);
    // Les deux côtés : murs épais le long de l'allée
    const nx = -(b[1] - a[1]) / l, nz = (b[0] - a[0]) / l, d = demiInt + ep / 2;
    for (const s of [-1, 1]) {
      const A = [a[0] + nx * d * s, a[1] + nz * d * s], B = [b[0] + nx * d * s, b[1] + nz * d * s];
      obstacles.segments.push({ a: A, b: B, r: ep / 2, nom: tn.nom, boite: { o: Math.min(A[0], B[0]) - 3, e: Math.max(A[0], B[0]) + 3, n: Math.min(A[1], B[1]) - 3, s: Math.max(A[1], B[1]) + 3 } });
    }
  }

  // Panneaux de limitation à 20 km/h (décoratifs) dans les deux sens de l'allée entre la Maison de la Grille et la Chapelle
  construirePanneaux20(scene, ombres);
  // Petit pluviomètre dans le coin sud-est de la pelouse nord (côté est de l'allée des vaches, face au château)
  construirePluviometre(scene, ombres);
}

function construirePanneaux20(scene, ombres) {
  const matMetal = new THREE.MeshStandardMaterial({ color: 0x9ea6ae, roughness: 0.45, metalness: 0.55 });
  // Face avant B14 « 20 » dessinée sur canevas (partagée entre les deux panneaux)
  const cv = document.createElement('canvas'); cv.width = cv.height = 256;
  const ctx = cv.getContext('2d');
  ctx.fillStyle = '#f7f7f5'; ctx.beginPath(); ctx.arc(128, 128, 126, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#d61f26'; ctx.beginPath(); ctx.arc(128, 128, 120, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#f7f7f5'; ctx.beginPath(); ctx.arc(128, 128, 88, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#151515'; ctx.font = 'bold 116px system-ui, Arial, sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('20', 128, 134);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const matFace = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.4, metalness: 0.05 });

  const geoPoteau = new THREE.CylinderGeometry(0.035, 0.035, 2.35, 8);
  const geoDos = new THREE.CylinderGeometry(0.35, 0.35, 0.03, 28).rotateX(Math.PI / 2);
  const geoFace = new THREE.CircleGeometry(0.35, 28);

  const emplacements = [
    [-230, -33.6, Math.atan2(-168, -22.9)], // sens Maison de la Grille → Chapelle (bord droit / sud)
    [-102, -21.1, Math.atan2(168, 22.9)],   // sens Chapelle → Maison de la Grille (bord droit / nord)
  ];
  for (const [x, z, rotY] of emplacements) {
    const g = new THREE.Group();
    g.position.set(x, altitude(x, z), z);
    g.rotation.y = rotY;
    const poteau = new THREE.Mesh(geoPoteau, matMetal);
    poteau.position.y = 1.075; poteau.castShadow = ombres; g.add(poteau);
    const dos = new THREE.Mesh(geoDos, matMetal);
    dos.position.set(0, 2.05, 0.02); dos.castShadow = ombres; g.add(dos);
    const face = new THREE.Mesh(geoFace, matFace);
    face.position.set(0, 2.05, 0.037); g.add(face);
    scene.add(g);
    obstacles.cercles.push({ x, z, r: 0.2 });
  }
}

function construirePluviometre(scene, ombres) {
  const x = 9.5, z = -26.0;
  const g = new THREE.Group();
  g.position.set(x, altitude(x, z), z);

  // Piquet fin planté dans la pelouse
  const matPiquet = new THREE.MeshStandardMaterial({ color: 0x7d6b58, roughness: 0.9 });
  const piquet = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.025, 1.15, 6), matPiquet);
  piquet.position.y = 0.525; piquet.castShadow = ombres; g.add(piquet);

  // Support de maintien en haut du piquet
  const matCollier = new THREE.MeshStandardMaterial({ color: 0x4a5560, roughness: 0.5, metalness: 0.4 });
  const collier = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.04, 10), matCollier);
  collier.position.y = 1.06; g.add(collier);

  // Cône gradué transparent en plastique/verre + petit fond d'eau de pluie + collerette bleue
  const matTube = new THREE.MeshStandardMaterial({ color: 0xdcf2ff, transparent: true, opacity: 0.55, roughness: 0.15, metalness: 0.05 });
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.048, 0.34, 12), matTube);
  tube.position.y = 1.24; tube.castShadow = ombres; g.add(tube);

  const eau = new THREE.Mesh(new THREE.CylinderGeometry(0.064, 0.046, 0.11, 10),
    new THREE.MeshStandardMaterial({ color: 0x4ca3e8, transparent: true, opacity: 0.75, roughness: 0.1 }));
  eau.position.y = 1.13; g.add(eau);

  const bord = new THREE.Mesh(new THREE.TorusGeometry(0.095, 0.012, 6, 16).rotateX(Math.PI / 2),
    new THREE.MeshStandardMaterial({ color: 0x2a6fb8, roughness: 0.45 }));
  bord.position.y = 1.41; g.add(bord);

  scene.add(g);
}
