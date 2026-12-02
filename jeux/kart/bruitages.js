// Bruitages fabriqués par le navigateur (Web Audio), sans aucun fichier.
// Partagés par le jeu (son.js) et la page d'écoute (ecoute.html).
let ctx = null, bruitBlanc = null, bruitGravier = null, bruitBrun = null;

export function preparer(contexte) {
  ctx = contexte;
  bruitBlanc = creerBruit(2);
  bruitGravier = creerGravier(2);
  bruitBrun = creerBrun(3);
}

// --- Matières premières : bruit blanc, « crissements » de gravier --------------------------
function creerBruit(s) {
  const b = ctx.createBuffer(1, ctx.sampleRate * s, ctx.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  return b;
}
// Le gravier : des milliers de petits chocs secs, irréguliers
function creerGravier(s) {
  const r = ctx.sampleRate, b = ctx.createBuffer(1, r * s, r), d = b.getChannelData(0);
  for (let g = 0; g < s * 420; g++) {
    const debut = Math.floor(Math.random() * (d.length - 400)), long = 40 + Math.random() * 300, fort = 0.2 + Math.random() * 0.8;
    for (let i = 0; i < long; i++) d[debut + i] += (Math.random() * 2 - 1) * fort * Math.exp(-i / (long / 4));
  }
  for (let i = 0; i < d.length; i++) d[i] = Math.tanh(d[i] * 0.8);
  return b;
}
// Bruit « brun » : grave et doux (souffle, roulement sourd), bien moins agressif que le bruit blanc
function creerBrun(s) {
  const b = ctx.createBuffer(1, ctx.sampleRate * s, ctx.sampleRate), d = b.getChannelData(0);
  let v = 0;
  for (let i = 0; i < d.length; i++) { v = (v + 0.02 * (Math.random() * 2 - 1)) / 1.02; d[i] = v * 3.5; }
  return b;
}
function boucle(tampon) { const s = ctx.createBufferSource(); s.buffer = tampon; s.loop = true; s.start(); return s; }

// --- Le moteur : un petit deux-temps qui « pétarade » plus vite quand on accélère ---------
// regler(regime 0..1, gaz 0..1)
export function creerMoteur(sortie) {
  const o1 = ctx.createOscillator(), o2 = ctx.createOscillator(), lfo = ctx.createOscillator();
  // Timbre adouci (Hugues trouvait le son saturé) : ondes rondes, filtre plus bas, pétarade moins hachée
  o1.type = 'triangle'; o2.type = 'sawtooth'; lfo.type = 'sine';
  const filtre = ctx.createBiquadFilter(); filtre.type = 'lowpass'; filtre.Q.value = 0.7;
  const pulse = ctx.createGain(), profondeur = ctx.createGain(), volume = ctx.createGain(), m2 = ctx.createGain();
  pulse.gain.value = 0.7; profondeur.gain.value = 0.3; volume.gain.value = 0; m2.gain.value = 0.25;
  lfo.connect(profondeur).connect(pulse.gain);
  o1.connect(filtre); o2.connect(m2).connect(filtre);
  filtre.connect(pulse).connect(volume).connect(sortie);
  o1.start(); o2.start(); lfo.start();
  return {
    o1, volume,
    // hauteur : 1 = moteur moyen ; plus haut pour les petits véhicules, plus bas pour les gros (vehicules.js)
    regler(regime, gaz, hauteur = 1) {
      const t = ctx.currentTime, f = (55 + regime * 165) * hauteur;   // un peu moins grave : s'entend sur les haut-parleurs de téléphone (Hugues, 19 nov. soir)
      o1.frequency.setTargetAtTime(f, t, 0.03); o2.frequency.setTargetAtTime(f * 0.5, t, 0.03);
      lfo.frequency.setTargetAtTime(f / 4, t, 0.03);
      filtre.frequency.setTargetAtTime(320 + regime * 700 + gaz * 150, t, 0.05);
      volume.gain.setTargetAtTime(0.096 + gaz * 0.06 + regime * 0.048, t, 0.05); // remonté : on ne l'entendait plus, puis +20 % (Hugues, 19 nov. soir)
    },
    couper() { volume.gain.setTargetAtTime(0, ctx.currentTime, 0.05); },
    // Arrêt définitif (moteur d'un autre kart qui s'éloigne) : sans ça les oscillateurs tournaient encore
    // en silence et s'accumulaient, jusqu'à faire sauter le son sur téléphone (Hugues, 20 nov.)
    arreter() {
      const t = ctx.currentTime;
      volume.gain.setTargetAtTime(0, t, 0.05);
      for (const o of [o1, o2, lfo]) o.stop(t + 0.3);
      setTimeout(() => volume.disconnect(), 400);
    },
  };
}

// --- Sirène de police deux-tons (pin-pon 435 / 580 Hz, Policiers / Voleurs, Hugues, 20 nov.) --
export function creerSirene(sortie) {
  const o = ctx.createOscillator(), filtre = ctx.createBiquadFilter(), volume = ctx.createGain();
  o.type = 'triangle'; o.frequency.value = 435;
  filtre.type = 'lowpass'; filtre.frequency.value = 1400;
  volume.gain.value = 0;
  o.connect(filtre).connect(volume).connect(sortie);
  o.start();
  return {
    regler(temps, vol = 0.08) {
      const t = ctx.currentTime;
      const ton = Math.floor(temps / 0.45) % 2 === 0 ? 435 : 580;
      o.frequency.setTargetAtTime(ton, t, 0.02);
      volume.gain.setTargetAtTime(vol, t, 0.06);
    },
    arreter() {
      const t = ctx.currentTime;
      volume.gain.setTargetAtTime(0, t, 0.05);
      o.stop(t + 0.3);
      setTimeout(() => volume.disconnect(), 400);
    },
  };
}

// --- Roulement et dérapage : du bruit filtré différemment selon le sol --------------------
// regler({ vitesse (m/s), sol: 'gravier' | 'herbe' | 'herbeHaute' | 'asphalte', glisse (m/s de travers), auSol })
// Roulement refait le 19 nov. au soir (Hugues : « le son dans les graviers et l'herbe haute est horrible ») :
// plus de bruit blanc aigu. Un roulement sourd (bruit brun) pour tous les sols ; sur le gravier, des petits
// craquements filtrés bas par-dessus ; dans l'herbe haute, un froissement doux qui ondule (les tiges qui frottent).
export function creerRoulement(sortie) {
  const sourd = boucle(bruitBrun), gravier = boucle(bruitGravier), froisse = boucle(bruitBrun), glisse = boucle(bruitBlanc);
  const fSourd = ctx.createBiquadFilter(); fSourd.type = 'lowpass'; fSourd.frequency.value = 300;
  const fGravier = ctx.createBiquadFilter(); fGravier.type = 'lowpass'; fGravier.frequency.value = 650; fGravier.Q.value = 0.5;
  const fFroisse = ctx.createBiquadFilter(); fFroisse.type = 'bandpass'; fFroisse.frequency.value = 700; fFroisse.Q.value = 0.8;
  const fGlisse = ctx.createBiquadFilter(); fGlisse.type = 'bandpass'; fGlisse.Q.value = 1.2;
  const gSourd = ctx.createGain(), gGravier = ctx.createGain(), gFroisse = ctx.createGain(), gGlisse = ctx.createGain();
  for (const g of [gSourd, gGravier, gFroisse, gGlisse]) g.gain.value = 0;
  // Ondulation du froissement : un oscillateur lent qui fait varier son volume
  const onde = ctx.createOscillator(), gOnde = ctx.createGain(), mod = ctx.createGain();
  onde.frequency.value = 2; gOnde.gain.value = 0.5; mod.gain.value = 0.5;
  onde.connect(gOnde).connect(mod.gain); onde.start();
  sourd.connect(fSourd).connect(gSourd).connect(sortie);
  gravier.connect(fGravier).connect(gGravier).connect(sortie);
  froisse.connect(fFroisse).connect(mod).connect(gFroisse).connect(sortie);
  glisse.connect(fGlisse).connect(gGlisse).connect(sortie);
  return {
    gHerbe: gSourd, gGravier, gGlisse,
    regler({ vitesse, sol, glisse: lat = 0, auSol = true }) {
      const t = ctx.currentTime, v = Math.abs(vitesse), k = Math.min(1, v / 18) * (auSol ? 1 : 0);
      const surGravier = sol === 'gravier', hautes = sol === 'herbeHaute';
      gSourd.gain.setTargetAtTime(k * ({ gravier: 0.18, herbe: 0.14, herbeHaute: 0.12, asphalte: 0.1 }[sol] ?? 0.12), t, 0.08);
      fSourd.frequency.setTargetAtTime(sol === 'asphalte' ? 220 : 320 + v * 8, t, 0.1);
      gGravier.gain.setTargetAtTime(surGravier ? k * 0.06 : 0, t, 0.08);
      gravier.playbackRate.setTargetAtTime(0.4 + v / 40, t, 0.1);
      gFroisse.gain.setTargetAtTime(hautes ? k * 0.16 : 0, t, 0.1);
      onde.frequency.setTargetAtTime(1 + v * 0.25, t, 0.2);
      fGlisse.frequency.setTargetAtTime(surGravier ? 1100 : 800, t, 0.1);
      gGlisse.gain.setTargetAtTime(Math.max(0, Math.min(1, (lat - 1.5) / 6)) * (auSol ? 1 : 0) * 0.15, t, 0.05);
    },
  };
}

// --- Bruitages ponctuels ----------------------------------------------------------------
export function choc(sortie, force) {
  const t = ctx.currentTime, v = Math.min(1, force);
  const o = ctx.createOscillator(), g = ctx.createGain();       // un « bonk » sourd…
  o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(45, t + 0.18);
  g.gain.setValueAtTime(0.5 * v, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
  o.connect(g).connect(sortie); o.start(t); o.stop(t + 0.3);
  const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), gn = ctx.createGain(); // …et un craquement
  n.buffer = bruitBlanc; f.type = 'bandpass'; f.frequency.value = 1400; f.Q.value = 0.8;
  gn.gain.setValueAtTime(0.35 * v, t); gn.gain.exponentialRampToValueAtTime(0.001, t + 0.12);
  n.connect(f).connect(gn).connect(sortie); n.start(t, Math.random()); n.stop(t + 0.15);
}
// Boing de dessin animé : une note qui ondule en montant
export function boing(sortie) {
  const t = ctx.currentTime, o = ctx.createOscillator(), vib = ctx.createOscillator(), pv = ctx.createGain(), g = ctx.createGain();
  o.type = 'triangle'; o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(420, t + 0.45);
  vib.frequency.setValueAtTime(18, t); vib.frequency.linearRampToValueAtTime(6, t + 0.5); pv.gain.value = 40;
  vib.connect(pv).connect(o.frequency);
  g.gain.setValueAtTime(0.35, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.55);
  o.connect(g).connect(sortie); o.start(t); vib.start(t); o.stop(t + 0.6); vib.stop(t + 0.6);
}

// Mélodie façon console de jeux : notes [nom, durée en temps] (« - » = silence), ex. ['C5', 1]
const NOTES = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 };
const hauteur = n => { const m = /^([A-G])(#|b)?(\d)$/.exec(n); return 440 * 2 ** ((NOTES[m[1]] + (m[2] === '#') - (m[2] === 'b') + (m[3] - 4) * 12) / 12); };
export function melodie(sortie, notes, tempo = 150, fort = 1) {
  const temps = 60 / tempo; let t = ctx.currentTime + 0.05;
  for (const [n, d] of notes) {
    const duree = d * temps;
    if (n !== '-') {
      for (const [type, mult, v0] of [['square', 1, 0.07], ['triangle', 0.5, 0.1]]) { // mélodie + basse une octave dessous
        const vol = v0 * fort;
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = type; o.frequency.value = hauteur(n) * mult;
        g.gain.setValueAtTime(vol, t); g.gain.setValueAtTime(vol, t + duree * 0.8); g.gain.linearRampToValueAtTime(0, t + duree * 0.95);
        o.connect(g).connect(sortie); o.start(t); o.stop(t + duree);
      }
    }
    t += duree;
  }
  return t - ctx.currentTime;
}

// Le P'tit Quinquin (Desrousseaux, 1853, domaine public) à l'arrivée d'une course, façon jeu vidéo (~5 s).
// D'après la partition « Thème n° 1 » donnée par Hugues le 19 nov. 2026 (image) : 2/4, croches,
// do-sol-sol-sol | do-sol-sol-sol | do-sol-sol-fa | mi (blanche). Les deux partitions en texte données avant
// ne correspondaient pas à l'air : abandonnées. Le thème (4 mesures) est joué une seule fois, ~5 s (Hugues :
// « just 5 seconds »), avec basse et batterie.
// Durées en croches ; '-' = silence. Accords (choisis pour aller avec le thème) : Do, Do, Sol7, Do.
const THEME = [
  ['C5', 1], ['G4', 1], ['G4', 1], ['G4', 1],
  ['C5', 1], ['G4', 1], ['G4', 1], ['G4', 1],
  ['C5', 1], ['G4', 1], ['G4', 1], ['F4', 1],
  ['E4', 4],
];
export const QUINQUIN = THEME;
const ARPEGES = { C: ['C3', 'G3', 'E3', 'G3'], G: ['G2', 'D3', 'F3', 'D3'] };
const BASSE_THEME = ['C', 'C', 'G', 'C'].flatMap(a => ARPEGES[a].map(n => [n, 1]));
export const BASSE_QUINQUIN = BASSE_THEME;

// Air joué fort, basse séparée et batterie (grosse caisse sur les temps, charleston sur chaque croche)
export function air(sortie, notes, basse, tempo, fort = 1, pulsation = 3, batterieDes = 0) {
  const temps = 60 / tempo, t0 = ctx.currentTime + 0.05;
  const jouer = (liste, type, vol, couper = 0.9) => {
    let t = t0;
    for (const [n, d] of liste) {
      const duree = d * temps;
      if (n !== '-') {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = type; o.frequency.value = hauteur(n);
        g.gain.setValueAtTime(vol * fort, t); g.gain.setValueAtTime(vol * fort, t + duree * couper * 0.85);
        g.gain.linearRampToValueAtTime(0, t + duree * couper);
        o.connect(g).connect(sortie); o.start(t); o.stop(t + duree);
      }
      t += duree;
    }
    return t;
  };
  const fin = jouer(notes, 'square', 0.08);
  jouer(basse, 'triangle', 0.16, 0.75);
  for (let t = t0 + batterieDes * temps, i = 0; t < fin - 0.01; t += temps, i++) {
    if (i % pulsation === 0) {                                   // grosse caisse sur chaque noire pointée
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(45, t + 0.12);
      g.gain.setValueAtTime(0.25 * fort, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.15);
      o.connect(g).connect(sortie); o.start(t); o.stop(t + 0.16);
    }
    const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();   // charleston
    n.buffer = bruitBlanc; f.type = 'highpass'; f.frequency.value = 7000;
    g.gain.setValueAtTime((i % pulsation === 0 ? 0.05 : 0.025) * fort, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.05);
    n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 0.06);
  }
  return fin - ctx.currentTime;
}
export function victoire(sortie) { return air(sortie, QUINQUIN, BASSE_QUINQUIN, 200, 1.6, 2); }

// Plouf : un souffle d'eau qui s'assourdit, puis des bulles
export function plouf(sortie) {
  const t = ctx.currentTime;
  const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = bruitBlanc; f.type = 'lowpass';
  f.frequency.setValueAtTime(3500, t); f.frequency.exponentialRampToValueAtTime(250, t + 0.7);
  g.gain.setValueAtTime(0.7, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.9);
  n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 1);
  for (let i = 0; i < 7; i++) {
    const tb = t + 0.15 + Math.random() * 0.7, o = ctx.createOscillator(), gb = ctx.createGain();
    o.frequency.setValueAtTime(300 + Math.random() * 500, tb); o.frequency.exponentialRampToValueAtTime(900 + Math.random() * 600, tb + 0.06);
    gb.gain.setValueAtTime(0.12, tb); gb.gain.exponentialRampToValueAtTime(0.001, tb + 0.07);
    o.connect(gb).connect(sortie); o.start(tb); o.stop(tb + 0.08);
  }
}
// Bips du départ : 3, 2, 1 (grave) puis Partez ! (aigu, plus long)
export function bip(sortie, aigu = false, duree = aigu ? 0.6 : 0.18) {
  const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'square'; o.frequency.value = aigu ? 880 : 440;
  g.gain.setValueAtTime(0.12, t); g.gain.setValueAtTime(0.12, t + duree - 0.05); g.gain.linearRampToValueAtTime(0, t + duree);
  o.connect(g).connect(sortie); o.start(t); o.stop(t + duree);
}
// Petite fanfare à l'arrivée ou pour un record
export function fanfare(sortie) {
  [523, 659, 784, 1047].forEach((f, i) => {
    const t = ctx.currentTime + i * 0.12, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'triangle'; o.frequency.value = f;
    g.gain.setValueAtTime(0.15, t); g.gain.exponentialRampToValueAtTime(0.001, t + (i === 3 ? 0.8 : 0.2));
    o.connect(g).connect(sortie); o.start(t); o.stop(t + 0.9);
  });
}

// Portail : un « pouf » qui monte (souffle filtré qui s'ouvre + petite glissade aiguë)
export function pouf(sortie) {
  const t = ctx.currentTime;
  const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = bruitBlanc; f.type = 'bandpass'; f.Q.value = 3;
  f.frequency.setValueAtTime(300, t); f.frequency.exponentialRampToValueAtTime(3000, t + 0.45);
  g.gain.setValueAtTime(0.001, t); g.gain.exponentialRampToValueAtTime(0.5, t + 0.08); g.gain.exponentialRampToValueAtTime(0.001, t + 0.6);
  n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 0.65);
  const o = ctx.createOscillator(), go = ctx.createGain();
  o.type = 'sine'; o.frequency.setValueAtTime(400, t); o.frequency.exponentialRampToValueAtTime(1600, t + 0.35);
  go.gain.setValueAtTime(0.12, t); go.gain.exponentialRampToValueAtTime(0.001, t + 0.4);
  o.connect(go).connect(sortie); o.start(t); o.stop(t + 0.42);
}
// Meuh : une dent de scie grave qui glisse, filtrée, avec une « bouche » qui s'ouvre puis se ferme. Rend sa durée (s).
export function meuh(sortie) {
  const t = ctx.currentTime, d = 1.4;
  const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  o.type = 'sawtooth';
  o.frequency.setValueAtTime(95, t); o.frequency.linearRampToValueAtTime(125, t + 0.35); o.frequency.linearRampToValueAtTime(85, t + d);
  f.type = 'lowpass'; f.Q.value = 4;
  f.frequency.setValueAtTime(250, t); f.frequency.linearRampToValueAtTime(900, t + 0.4); f.frequency.linearRampToValueAtTime(300, t + d);
  g.gain.setValueAtTime(0.001, t); g.gain.exponentialRampToValueAtTime(0.5, t + 0.15);
  g.gain.setValueAtTime(0.5, t + d - 0.3); g.gain.exponentialRampToValueAtTime(0.001, t + d);
  o.connect(f).connect(g).connect(sortie); o.start(t); o.stop(t + d + 0.05);
  return d;
}
// Aboiement du chevreuil : un cri bref et rauque (« rau ! »), dent de scie filtrée + souffle court. Rend sa durée (s).
export function aboiementChevreuil(sortie) {
  const t = ctx.currentTime, d = 0.28;
  const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  o.type = 'sawtooth';
  o.frequency.setValueAtTime(340, t); o.frequency.exponentialRampToValueAtTime(210, t + d);
  f.type = 'bandpass'; f.frequency.setValueAtTime(750, t); f.frequency.exponentialRampToValueAtTime(420, t + d); f.Q.value = 2.2;
  g.gain.setValueAtTime(0.001, t); g.gain.exponentialRampToValueAtTime(0.45, t + 0.03); g.gain.exponentialRampToValueAtTime(0.001, t + d);
  o.connect(f).connect(g).connect(sortie); o.start(t); o.stop(t + d + 0.04);
  const n = ctx.createBufferSource(), fn = ctx.createBiquadFilter(), gn = ctx.createGain();
  n.buffer = bruitBlanc; fn.type = 'bandpass'; fn.frequency.value = 900; fn.Q.value = 1.5;
  gn.gain.setValueAtTime(0.001, t); gn.gain.exponentialRampToValueAtTime(0.22, t + 0.02); gn.gain.exponentialRampToValueAtTime(0.001, t + 0.18);
  n.connect(fn).connect(gn).connect(sortie); n.start(t); n.stop(t + 0.2);
  return d;
}
// Grognement du cochon (« groin-groin ») : deux petits grognements graves filtrés. Rend sa durée (s).
export function groin(sortie) {
  const t = ctx.currentTime;
  for (const dec of [0, 0.24]) {
    const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(115, t + dec); o.frequency.exponentialRampToValueAtTime(165, t + dec + 0.07); o.frequency.exponentialRampToValueAtTime(95, t + dec + 0.18);
    f.type = 'bandpass'; f.frequency.setValueAtTime(380, t + dec); f.frequency.linearRampToValueAtTime(620, t + dec + 0.08); f.frequency.linearRampToValueAtTime(300, t + dec + 0.18); f.Q.value = 3.5;
    g.gain.setValueAtTime(0.001, t + dec); g.gain.exponentialRampToValueAtTime(0.5, t + dec + 0.03); g.gain.exponentialRampToValueAtTime(0.001, t + dec + 0.19);
    o.connect(f).connect(g).connect(sortie); o.start(t + dec); o.stop(t + dec + 0.21);
  }
  return 0.45;
}

// Cadeaux : boîte ramassée (petit arpège montant), banane posée (« plop »), glissade (sifflet qui descend)
export function ramasse(sortie) {
  const t = ctx.currentTime;
  [660, 880, 1320].forEach((f, i) => {
    const o = ctx.createOscillator(), g = ctx.createGain(), d = t + i * 0.07;
    o.type = 'triangle'; o.frequency.value = f;
    g.gain.setValueAtTime(0.15, d); g.gain.exponentialRampToValueAtTime(0.001, d + 0.12);
    o.connect(g).connect(sortie); o.start(d); o.stop(d + 0.13);
  });
}
export function pose(sortie) {
  const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(500, t); o.frequency.exponentialRampToValueAtTime(140, t + 0.12);
  g.gain.setValueAtTime(0.25, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.15);
  o.connect(g).connect(sortie); o.start(t); o.stop(t + 0.16);
}
export function glisse(sortie) {
  const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'sine'; o.frequency.setValueAtTime(1800, t); o.frequency.exponentialRampToValueAtTime(300, t + 0.9);
  g.gain.setValueAtTime(0.15, t); g.gain.setValueAtTime(0.15, t + 0.7); g.gain.exponentialRampToValueAtTime(0.001, t + 1);
  o.connect(g).connect(sortie); o.start(t); o.stop(t + 1.05);
}
// Lancer d'une noix, d'un marron ou d'une châtaigne : un « fiou » court
export function lance(sortie) {
  const t = ctx.currentTime, n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = bruitBlanc; f.type = 'bandpass'; f.Q.value = 2;
  f.frequency.setValueAtTime(2000, t); f.frequency.exponentialRampToValueAtTime(600, t + 0.25);
  g.gain.setValueAtTime(0.25, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.3);
  n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 0.32);
}
// La châtaigne qui tombe : un « boum » sourd
export function boum(sortie) {
  const t = ctx.currentTime, n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = bruitBrun; f.type = 'lowpass'; f.frequency.setValueAtTime(900, t); f.frequency.exponentialRampToValueAtTime(80, t + 0.8);
  g.gain.setValueAtTime(0.9, t); g.gain.exponentialRampToValueAtTime(0.001, t + 1);
  n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 1.05);
}

// Petite explosion (noix ou marron qui éclate) : un claquement bref
export function eclat(sortie) {
  const t = ctx.currentTime, n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  n.buffer = bruitBlanc; f.type = 'lowpass'; f.frequency.setValueAtTime(2500, t); f.frequency.exponentialRampToValueAtTime(200, t + 0.25);
  g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.3);
  n.connect(f).connect(g).connect(sortie); n.start(t); n.stop(t + 0.32);
}

// Message reçu dans la messagerie : un petit « ding-dong » doux (deux notes de clochette)
export function ding(sortie) {
  const t = ctx.currentTime;
  [[880, 0], [1320, 0.11]].forEach(([f, d]) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sine'; o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t + d); g.gain.exponentialRampToValueAtTime(0.22, t + d + 0.01);
    g.gain.exponentialRampToValueAtTime(0.001, t + d + 0.45);
    o.connect(g).connect(sortie); o.start(t + d); o.stop(t + d + 0.5);
  });
}

// Klaxons (Hugues, 19 nov. soir) : un par véhicule. Chaque note : [fréquence de départ, d'arrivée, début, durée].
//  kart : « bip-bip » aigu ; tondeuses : petites trompes (Kubota plus aiguë) ; tracteurs : deux tons graves
//  (Kubota plus clair) ; vieux Deutz : le « aouga » des vieux klaxons à manivelle. Rend la durée (s).
const KLAXONS = {
  kart: { onde: 'square', volume: 0.1, notes: [[620, 620, 0, 0.12], [620, 620, 0.18, 0.14]] },
  'tondeuse-deere': { onde: 'sawtooth', volume: 0.12, notes: [[520, 430, 0, 0.28]] },
  'tondeuse-kubota': { onde: 'sawtooth', volume: 0.11, notes: [[760, 760, 0, 0.1], [760, 640, 0.14, 0.22]] },
  'tracteur-deere': { onde: 'sawtooth', volume: 0.13, notes: [[311, 311, 0, 0.55], [370, 370, 0, 0.55]] },
  'tracteur-kubota': { onde: 'sawtooth', volume: 0.12, notes: [[415, 415, 0, 0.42], [523, 523, 0, 0.42]] },
  'tracteur-ford': { onde: 'sawtooth', volume: 0.16, notes: [[140, 420, 0, 0.32], [420, 300, 0.32, 0.42]] },
};
export function klaxon(sortie, vehicule) {
  const K = KLAXONS[vehicule] || KLAXONS.kart, t = ctx.currentTime;
  const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 2600; f.Q.value = 2; f.connect(sortie);
  let fin = 0;
  for (const [f0, f1, d, l] of K.notes) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = K.onde; o.frequency.setValueAtTime(f0, t + d); o.frequency.linearRampToValueAtTime(f1, t + d + l);
    g.gain.setValueAtTime(0.0001, t + d); g.gain.exponentialRampToValueAtTime(K.volume, t + d + 0.02);
    g.gain.setValueAtTime(K.volume, t + d + l - 0.04); g.gain.exponentialRampToValueAtTime(0.0001, t + d + l);
    o.connect(g).connect(f); o.start(t + d); o.stop(t + d + l + 0.02);
    fin = Math.max(fin, d + l);
  }
  return fin;
}

// Points de vie (vie.js) : croquer un fruit (deux « crocs » secs + petite note qui monte),
// perdre un point de vie (note qui descend), cri aigu du ragondin
export function croque(sortie) {
  const t = ctx.currentTime;
  for (const d of [0, 0.13]) {
    const n = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    n.buffer = bruitBlanc; f.type = 'bandpass'; f.frequency.value = 2200; f.Q.value = 1.2;
    g.gain.setValueAtTime(0.6, t + d); g.gain.exponentialRampToValueAtTime(0.001, t + d + 0.07);
    n.connect(f).connect(g).connect(sortie); n.start(t + d); n.stop(t + d + 0.08);
  }
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'triangle'; o.frequency.setValueAtTime(520, t + 0.28); o.frequency.exponentialRampToValueAtTime(1040, t + 0.45);
  g.gain.setValueAtTime(0.0001, t + 0.28); g.gain.exponentialRampToValueAtTime(0.25, t + 0.32); g.gain.exponentialRampToValueAtTime(0.001, t + 0.55);
  o.connect(g).connect(sortie); o.start(t + 0.28); o.stop(t + 0.56);
}
export function aie(sortie) {
  const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'square'; o.frequency.setValueAtTime(440, t); o.frequency.exponentialRampToValueAtTime(140, t + 0.35);
  g.gain.setValueAtTime(0.18, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.4);
  o.connect(g).connect(sortie); o.start(t); o.stop(t + 0.42);
}
export function couic(sortie) {
  const t = ctx.currentTime;
  for (const d of [0, 0.16]) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sawtooth'; o.frequency.setValueAtTime(1800, t + d); o.frequency.exponentialRampToValueAtTime(2600, t + d + 0.05); o.frequency.exponentialRampToValueAtTime(1200, t + d + 0.12);
    g.gain.setValueAtTime(0.0001, t + d); g.gain.exponentialRampToValueAtTime(0.18, t + d + 0.02); g.gain.exponentialRampToValueAtTime(0.001, t + d + 0.13);
    o.connect(g).connect(sortie); o.start(t + d); o.stop(t + d + 0.14);
  }
}
