// Deux jeux de plus, pour rire en famille (Hugues, 20 nov. 2026) ; c'est le serveur qui arbitre.
//  - Bataille de cœurs : tout le monde part de la grille avec 5 cœurs ; objets, gros chocs et ragondins en
//    retirent ; plus de cœurs = éliminé (on regarde la suite en abeille). Le dernier en vie gagne.
//  - Mistigri : un pilote tiré au sort a le mistigri (son véhicule clignote en rouge) ; il touche quelqu'un et
//    c'est l'autre qui récupère le mistigri. Au bout de 3 minutes, celui qui l'a eu le moins longtemps gagne.
//  - Policiers / Voleurs (Contagion) : les policiers partent avec 8 s de retard, ont un gyrophare bleu/rouge,
//    une sirène, vont plus vite en pointe mais accélèrent moins vite ; chaque voleur touché devient policier.
import * as THREE from 'three';
import { placeGrille } from './circuit.js';

// Décompte 3, 2, 1, partez ! (message ponctuel dans E.message)
function decompte(E, maintenant) {
  if (E.lance) return;
  const reste = Math.ceil((E.depart - maintenant) / 1000);
  if (reste !== E.decompte && reste > 0 && reste <= 3) { E.decompte = reste; E.message = String(reste); }
  if (maintenant >= E.depart) { E.lance = true; E.message = 'Partez !'; }
}
export const minutes = s => { s = Math.max(0, Math.ceil(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };

export class Bataille {
  constructor(kart) { this.kart = kart; this.etat = null; }
  preparer(depart, rang, participants, duree) {
    const p = placeGrille(rang), k = this.kart;
    k.reinitialiser(p.x, p.z, p.cap); k.gel = 0; k.dernierSur = { ...p };
    this.etat = { depart, fin: depart + duree, lance: false, decompte: null, message: null, vivants: new Set(participants), participants, elimine: false };
  }
  bloque() { return !!this.etat && !this.etat.lance; }
  maj(maintenant) { if (this.etat) decompte(this.etat, maintenant); }
  finir() { this.etat = null; }
}

export class Loup {
  constructor(kart, reseau) { this.kart = kart; this.reseau = reseau; this.etat = null; }
  preparer(m, maintenant) {
    this.etat = { depart: maintenant + m.dans, fin: maintenant + m.dans + m.duree, lance: false, decompte: null, message: null,
      chat: m.chat, depuis: maintenant + m.dans, envoye: 0, participants: new Set(m.participants),
      temps: new Map(m.participants.map(i => [i, 0])) };
  }
  // Le chat attend le « Partez ! » ; les autres peuvent déjà fuir
  bloque(moi) { return !!this.etat && !this.etat.lance && this.etat.chat === moi; }
  passe(m, maintenant) {
    const E = this.etat; if (!E) return;
    E.chat = m.chat; E.depuis = maintenant;
    for (const [i, ms] of Object.entries(m.temps)) E.temps.set(+i, ms);
  }
  // Secondes passées en chat (celui qui l'est compte encore)
  tempsDe(id, maintenant) {
    const E = this.etat, base = (E.temps.get(id) || 0) / 1000;
    return id === E.chat && E.lance ? base + Math.max(0, maintenant - Math.max(E.depuis, E.depart)) / 1000 : base;
  }
  // Si nous sommes le chat : touche le kart d'un autre participant à moins de 1,9 m (2 s de répit après un passage)
  maj(maintenant, moi) {
    const E = this.etat; if (!E) return;
    decompte(E, maintenant);
    if (!E.lance || E.chat !== moi || maintenant - E.depuis < 2000 || maintenant - E.envoye < 500) return;
    const k = this.kart;
    for (const [id, a] of this.reseau.autres) {
      if (!E.participants.has(id) || !a.obstacle.actif) continue;
      if (Math.hypot(a.obstacle.x - k.x, a.obstacle.z - k.z) < 1.9) { E.envoye = maintenant; this.reseau.envoyer({ t: 'loup-touche', a: id }); return; }
    }
  }
  finir() { this.etat = null; }
}

// Clignotement rouge sur le véhicule du mistigri (remplace la couronne dorée, Hugues, 20 nov.)
export function clignotantRouge() {
  let cible = null;
  const teinter = (obj, hex, intensite) => obj?.traverse(o => {
    const m = o.material;
    if (m?.emissive) { m.emissive.setHex(hex); m.emissiveIntensity = intensite; }
  });
  return {
    maj(modele, maintenant) {
      if (cible && cible !== modele) teinter(cible, 0x000000, 1);
      cible = modele || null;
      if (!cible) return;
      const phase = 0.5 + 0.5 * Math.sin(maintenant * 0.014);
      teinter(cible, 0xff1515, 0.15 + phase * 0.85);
    },
    eteindre() { if (cible) { teinter(cible, 0x000000, 1); cible = null; } },
  };
}

// --- Policiers / Voleurs (Contagion, Hugues, 20 nov. 2026) -----------------------------------
// Policiers : plus rapides en pointe (×1,24), accélèrent moins vite (×0,62). Voleurs : plus vifs (×1,15).
export const ROLE_POLICIER = { vitesse: 1.24, acceleration: 0.62 };
export const ROLE_VOLEUR = { vitesse: 1.0, acceleration: 1.15 };

export class Police {
  constructor(kart, reseau) { this.kart = kart; this.reseau = reseau; this.etat = null; }
  preparer(m, maintenant) {
    this.etat = {
      depart: maintenant + m.dans, fin: maintenant + m.dans + m.duree, lance: false, decompte: null, message: null,
      participants: new Set(m.participants), policiers: new Set(m.policiers), voleurs: new Set(m.voleurs), envoye: 0,
    };
  }
  estPolicier(id) { return !!this.etat?.policiers.has(id); }
  // Les policiers attendent le « Partez ! » (8 s d'avance pour les voleurs)
  bloque(moi) { return !!this.etat && !this.etat.lance && this.etat.policiers.has(moi); }
  capture(m) {
    const E = this.etat; if (!E) return;
    E.policiers = new Set(m.policiers); E.voleurs = new Set(m.voleurs);
  }
  maj(maintenant, moi) {
    const E = this.etat; if (!E) return;
    decompte(E, maintenant);
    if (!E.lance || !E.policiers.has(moi) || maintenant - E.envoye < 400) return;
    const k = this.kart;
    for (const [id, a] of this.reseau.autres) {
      if (!E.voleurs.has(id) || !a.obstacle.actif) continue;
      if (Math.hypot(a.obstacle.x - k.x, a.obstacle.z - k.z) < 2.1) {
        E.envoye = maintenant;
        this.reseau.envoyer({ t: 'police-capture', a: id });
        return;
      }
    }
  }
  finir() { this.etat = null; }
}

// Rampe gyrophare bleu/rouge clignotante au-dessus de chaque policier
export function gyrophares(scene) {
  const barres = new Map(); // id -> { g, matB, matR, haloB, haloR }
  const geoSocle = new THREE.BoxGeometry(0.66, 0.08, 0.18);
  const matSocle = new THREE.MeshStandardMaterial({ color: 0x1a1d24, roughness: 0.5, metalness: 0.3 });
  const geoDome = new THREE.CylinderGeometry(0.09, 0.11, 0.14, 12);
  const geoHalo = new THREE.SphereGeometry(0.24, 10, 8);
  function creer() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(geoSocle, matSocle));
    const matB = new THREE.MeshStandardMaterial({ color: 0x1b6bff, emissive: 0x1b6bff, emissiveIntensity: 0.2, roughness: 0.2 });
    const matR = new THREE.MeshStandardMaterial({ color: 0xff1e2a, emissive: 0xff1e2a, emissiveIntensity: 0.2, roughness: 0.2 });
    const b = new THREE.Mesh(geoDome, matB); b.position.set(-0.2, 0.1, 0); g.add(b);
    const r = new THREE.Mesh(geoDome, matR); r.position.set(0.2, 0.1, 0); g.add(r);
    const haloB = new THREE.Mesh(geoHalo, new THREE.MeshBasicMaterial({ color: 0x3b8bff, transparent: true, opacity: 0.35, depthWrite: false }));
    haloB.position.set(-0.2, 0.12, 0); g.add(haloB);
    const haloR = new THREE.Mesh(geoHalo, new THREE.MeshBasicMaterial({ color: 0xff3b44, transparent: true, opacity: 0.35, depthWrite: false }));
    haloR.position.set(0.2, 0.12, 0); g.add(haloR);
    scene.add(g);
    return { g, matB, matR, haloB, haloR };
  }
  return {
    maj(liste, maintenant) {
      const actifs = new Set();
      for (const p of liste) {
        actifs.add(p.id);
        let b = barres.get(p.id);
        if (!b) { b = creer(); barres.set(p.id, b); }
        b.g.visible = true;
        b.g.position.set(p.x, p.y + (p.hauteur ?? 1.15) + 0.12, p.z);
        b.g.rotation.y = p.cap ?? 0;
        const bleu = Math.floor((maintenant + (Number(p.id) || 0) * 170) / 140) % 2 === 0;
        b.matB.emissiveIntensity = bleu ? 2.4 : 0.15;
        b.matR.emissiveIntensity = bleu ? 0.15 : 2.4;
        b.haloB.visible = bleu;
        b.haloR.visible = !bleu;
      }
      for (const [id, b] of barres) if (!actifs.has(id)) b.g.visible = false;
    },
    eteindre() { for (const b of barres.values()) b.g.visible = false; },
  };
}

// Petite couronne dorée au-dessus du vainqueur de la dernière course (Hugues, 20 nov.)
export function couronne(scene) {
  const g = new THREE.Group();
  const or = new THREE.MeshStandardMaterial({ color: 0xf2c230, metalness: 0.6, roughness: 0.3, emissive: 0x553300 });
  const bande = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.17, 0.11, 16, 1, true), or);
  bande.material.side = THREE.DoubleSide; g.add(bande);
  for (let i = 0; i < 6; i++) {
    const a = i / 6 * Math.PI * 2, pointe = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.12, 5), or);
    pointe.position.set(Math.cos(a) * 0.18, 0.11, Math.sin(a) * 0.18); g.add(pointe);
    const perle = new THREE.Mesh(new THREE.SphereGeometry(0.022, 6, 4), new THREE.MeshStandardMaterial({ color: i % 2 ? 0xd0204a : 0x2a6fd2 }));
    perle.position.set(Math.cos(a) * 0.19, 0.015, Math.sin(a) * 0.19); g.add(perle);
  }
  g.visible = false; scene.add(g);
  return g;
}
