/* Fabrique les modèles d'arbres de la maquette avec la bibliothèque ez-tree (Daniel Greenheck, licence MIT).

Pourquoi : la maquette avait une seule forme de feuillu. ez-tree construit de vrais arbres (tronc, branches,
feuilles) à partir de réglages par espèce : chêne, frêne, tremble, pin, chacun en petit, moyen et grand, plus
trois buissons. On fabrique ici un petit nombre de modèles allégés, une fois pour toutes ; la page les copie
ensuite des centaines de fois. La bibliothèque n'est donc pas chargée par la page.

Préparation (une seule fois, dans prive/arbres/, hors Git) :
    télécharger https://registry.npmjs.org/@dgreenheck/ez-tree/-/ez-tree-1.1.0.tgz et le décompresser (dossier package/)
    npm install three@0.170.0
Usage (depuis prive/arbres/) :
    node ../../maquette-3d/outils/generer_arbres.mjs
    py ../../maquette-3d/outils/arbres_vers_js.py        (ajoute les images de feuilles et d'écorce, écrit maquette-3d/arbres.js)
Écrit prive/arbres/modeles.json. Chaque modèle est ramené à 1 m de haut, le pied en (0, 0, 0).
*/
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

// ez-tree prépare ses images dès le chargement et attend un navigateur : on lui en donne un semblant
globalThis.document = { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, style: {} }) };
const { Tree, TreePreset } = await import(pathToFileURL(path.join(process.cwd(), 'package/build/ez-tree.es.js')).href);

// nom du réglage ez-tree, sorte dans la maquette (0 feuillu, 1 conifère, 3 buisson), graine
const MODELES = [
  ['Oak Small', 0, 11], ['Oak Medium', 0, 12], ['Oak Large', 0, 13], ['Oak Large', 0, 77],
  ['Ash Small', 0, 21], ['Ash Medium', 0, 22], ['Ash Large', 0, 23], ['Ash Large', 0, 91],
  ['Aspen Small', 0, 31], ['Aspen Medium', 0, 32], ['Aspen Large', 0, 33],
  ['Pine Small', 1, 41], ['Pine Medium', 1, 42], ['Pine Large', 1, 43],
  ['Bush 1', 3, 51], ['Bush 2', 3, 52], ['Bush 3', 3, 53],
  // Espèces du parc absentes de ez-tree : réglages maison, à partir du chêne (10 nov. 2026, demande de Hugues).
  // Formes réglées à l'œil : le pin parasol d'après la photo sources/photos/chateau/2026-hugues-travee-nord-ouest-detail.png
  // (tronc nu sur les deux tiers, couronne large et plate), le marronnier et le châtaignier d'après leur port habituel
  // (marronnier : dôme dense, branches basses ; châtaignier : gros tronc, couronne très large). Images de feuilles
  // dessinées par outils/feuilles_maison.py.
  ['Pin parasol Large', 2, 61, 'Oak Large', 'parasol'], ['Pin parasol Large', 2, 62, 'Oak Large', 'parasol'],
  ['Marronnier Medium', 0, 71, 'Oak Large', 'marronnier'], ['Marronnier Large', 0, 72, 'Oak Large', 'marronnier'],
  ['Chataignier Medium', 0, 81, 'Oak Large', 'chataignier'], ['Chataignier Large', 0, 82, 'Oak Large', 'chataignier'],
];
const MAISON = {
  parasol(o) {
    o.bark.type = 'pine'; o.bark.tint = 0x6b5a4c;      /* tronc sombre (Hugues, 10 nov. 2026) */ o.bark.textureScale = { x: 1, y: 1 };
    Object.assign(o.branch, { levels: 3, angle: { 1: 80, 2: 58, 3: 40 }, children: { 0: 8, 1: 4, 2: 3 },
      length: { 0: 60, 1: 24, 2: 11, 3: 5 }, radius: { 0: 2.4, 1: 0.6, 2: 0.7, 3: 0.9 }, start: { 1: 0.8, 2: 0.3, 3: 0.2 },
      gnarliness: { 0: 0.06, 1: 0.12, 2: 0.1, 3: 0.05 }, force: { direction: { x: 0, y: 1, z: 0 }, strength: 0.012 } });
    Object.assign(o.leaves, { type: 'pine', count: 16, size: 4.2, start: 0.25, angle: 50, tint: 0x56684a /* épines sombres */, alphaTest: 0.3 });
    o.ecrase = [48, 0.5];          // au-dessus de 48 unités (départ des branches), la couronne est aplatie de moitié
    return ['pine', 'pine'];
  },
  marronnier(o) {
    Object.assign(o.branch, { angle: { 1: 58, 2: 46, 3: 34 }, children: { 0: 11, 1: 5, 2: 3 }, length: { 0: 40, 1: 24, 2: 14, 3: 7 },
      radius: { 0: 3.2, 1: 0.6, 2: 0.69, 3: 1.19 }, start: { 1: 0.26, 2: 0.15, 3: 0.0 } });
    Object.assign(o.leaves, { count: 18, size: 4.2, tint: 0xffffff });
    return ['oak', 'marronnier'];
  },
  chataignier(o) {
    Object.assign(o.branch, { angle: { 1: 68, 2: 48, 3: 34 }, children: { 0: 9, 1: 5, 2: 3 }, length: { 0: 34, 1: 30, 2: 16, 3: 7 },
      radius: { 0: 4.4, 1: 0.6, 2: 0.69, 3: 1.19 }, start: { 1: 0.3, 2: 0.12, 3: 0.0 } });
    Object.assign(o.leaves, { count: 16, size: 3.4, tint: 0xffffff });
    return ['oak', 'chataignier'];
  },
};
const b64 = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
const sortie = [];
for (const [nom, sorte, graine, base, maison] of MODELES) {
  const o = structuredClone(TreePreset[base || nom]);
  o.seed = graine;
  const [ecorceM, feuilleM] = maison ? MAISON[maison](o) : [];
  // Allègement : moins de facettes sur les branches, un peu moins de feuilles mais plus grandes
  for (const k of Object.keys(o.branch.segments)) o.branch.segments[k] = Math.max(3, Math.round(o.branch.segments[k] * 0.5));
  for (const k of Object.keys(o.branch.sections)) o.branch.sections[k] = Math.max(2, Math.round(o.branch.sections[k] * 0.5));
  o.leaves.count = Math.max(3, Math.round(o.leaves.count * 0.5));
  o.leaves.size *= 1.45;
  const t = new Tree();
  t.loadFromJson(o);
  const lire = m => ({ pos: Array.from(m.geometry.attributes.position.array), uv: Array.from(m.geometry.attributes.uv.array), idx: Array.from(m.geometry.index.array) });
  const br = lire(t.branchesMesh), fe = lire(t.leavesMesh);
  if (o.ecrase) for (const g of [br, fe]) for (let i = 1; i < g.pos.length; i += 3) if (g.pos[i] > o.ecrase[0]) g.pos[i] = o.ecrase[0] + (g.pos[i] - o.ecrase[0]) * o.ecrase[1];
  let haut = 0, rayon = 0;
  for (const g of [br, fe]) for (let i = 0; i < g.pos.length; i += 3) {
    haut = Math.max(haut, g.pos[i + 1]);
    rayon = Math.max(rayon, Math.hypot(g.pos[i], g.pos[i + 2]));
  }
  // rayon utile de la couronne : 90e centile des feuilles, plus parlant que la feuille la plus éloignée
  const rs = []; let yMin = 1e9;
  for (let i = 0; i < fe.pos.length; i += 3) { rs.push(Math.hypot(fe.pos[i], fe.pos[i + 2])); yMin = Math.min(yMin, fe.pos[i + 1]); }
  rs.sort((a, b) => a - b);
  const r90 = rs[Math.floor(rs.length * 0.9)] / haut;
  const q = g => ({
    pos: b64(Int16Array.from(g.pos, v => Math.max(-32767, Math.min(32767, Math.round(v / haut * 16000))))),
    uv: b64(Int16Array.from(g.uv, v => Math.max(-32767, Math.min(32767, Math.round(v * 1024))))),
    idx: b64(Uint16Array.from(g.idx)),
  });
  sortie.push({ nom, sorte, graine, ecorce: ecorceM || o.bark.type, feuille: feuilleM || o.leaves.type, teinteEcorce: o.bark.tint, teinteFeuille: o.leaves.tint,
    alpha: o.leaves.alphaTest, repeteEcorce: [o.bark.textureScale.x, 1 / o.bark.textureScale.y], rayon: +r90.toFixed(3), basFeuilles: +(yMin / haut).toFixed(3),
    triangles: (br.idx.length + fe.idx.length) / 3, branches: q(br), feuilles: q(fe) });
  console.log(nom.padEnd(14), 'graine', graine, '| triangles', (br.idx.length + fe.idx.length) / 3, '| sommets', (br.pos.length + fe.pos.length) / 3, '| rayon/hauteur', r90.toFixed(2));
}
fs.writeFileSync('modeles.json', JSON.stringify(sortie));
console.log('modeles.json', Math.round(fs.statSync('modeles.json').size / 1024), 'ko');
