// Boucle du jeu : scène, lumière, clavier, caméra de poursuite.
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { construireMonde, altitude, majEau } from './monde.js';
import { Kart } from './kart.js';
import { Reseau } from './reseau.js';
import { creerVehicule, VEHICULES, profilDe } from './vehicules.js';
import { installerTactile, commandesTactiles } from './tactile.js';
import { Circuit, CIRCUIT, formatTemps } from './circuit.js';
import { installerSon, majSon, son, bip, fanfare, cloche, arrivee, bruit, klaxon } from './son.js';
import { construirePortails, majPortails, portails } from './portails.js';
import { ChassePortails, BUT_PORTAILS } from './minijeu.js';
import { construireAnimaux, majAnimaux } from './animaux.js';
import { Cadeaux, OBJETS } from './cadeaux.js';
import { installerMessagerie } from './messagerie.js';
import { construireDecor } from './decor.js';
import { Vie } from './vie.js';
import { Fruits } from './fruits.js';
import { Traces } from './traces.js';
import { Particules } from './particules.js';
import { MiniCarte } from './minicarte.js';
import { installerEcran } from './ecran.js';
import { Bataille, Loup, clignotantRouge, Police, ROLE_POLICIER, ROLE_VOLEUR, gyrophares, couronne, minutes } from './jeuxfamille.js';
import { Fantome } from './fantome.js';
import { Spectateur } from './spectateur.js';
import { Tonte } from './tonte.js';

const ombres = !matchMedia('(pointer: coarse)').matches;
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.7;
renderer.shadowMap.enabled = ombres;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xcfe0ea, 180, 900);
const camera = new THREE.PerspectiveCamera(65, innerWidth / innerHeight, 0.2, 6000);

const ciel = new Sky(); ciel.scale.setScalar(4000); scene.add(ciel);
const dirSoleil = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(50), THREE.MathUtils.degToRad(200));
ciel.material.uniforms.sunPosition.value.copy(dirSoleil);
ciel.material.uniforms.turbidity.value = 4; ciel.material.uniforms.rayleigh.value = 1.2;
scene.add(new THREE.HemisphereLight(0xdfeeff, 0x5d6b3a, 1.1));
const soleil = new THREE.DirectionalLight(0xfff0d8, 2.6);
soleil.castShadow = ombres;
soleil.shadow.mapSize.set(2048, 2048);
soleil.shadow.bias = -0.0004; soleil.shadow.normalBias = 0.4;
Object.assign(soleil.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 400 });
scene.add(soleil, soleil.target);

const elChargement = document.getElementById('chargement');
let modelesRecus = 0;
// 12 modèles Blender depuis les mises à jour de la maquette (pavillon de la piscine, granges, église, ferme nord)
const NB_MODELES = 12;
elChargement.textContent = `Chargement des bâtiments… 0 / ${NB_MODELES}`;
await construireMonde(scene, ombres, () => { elChargement.textContent = `Chargement des bâtiments… ${++modelesRecus} / ${NB_MODELES}`; });
construireDecor(scene, ombres);
construirePortails(scene);
construireAnimaux(scene, ombres);

// Départ : sur l'allée nord, face au château (le sud est vers +z)
const kart = new Kart(0, -45, 0);
scene.add(kart.modele);
// Véhicule au choix (kart, tondeuses, tracteurs) : on remplace le modèle 3D, la conduite ne change pas
function mettreVehicule(v) {
  const neuf = creerVehicule(v, reseau?.couleur ?? 0xd23a2a);
  neuf.scale.copy(kart.modele.scale); neuf.position.copy(kart.modele.position); neuf.quaternion.copy(kart.modele.quaternion);
  scene.remove(kart.modele); scene.add(neuf); kart.modele = neuf;
  kart.profil = profilDe(v);   // conduite propre au véhicule
  // Hauteur du véhicule avec son pilote (pour placer la flèche au-dessus de la tête)
  const b = new THREE.Box3().setFromObject(neuf); kart.hauteur = b.max.y - b.min.y;
}

// Multijoueur : liste des pilotes et choix du nom
const elJoueurs = document.getElementById('joueurs'), elNom = document.getElementById('nom');
const hex = c => '#' + c.toString(16).padStart(6, '0');
let vie = null;   // points de vie (créés plus bas, une fois le réseau prêt)
const reseau = new Reseau(scene, kart, () => {
  const lignes = [];
  if (!reseau.connecte) lignes.push('<i>Hors ligne (on réessaie…)</i>');
  else {
    lignes.push(`<span style="color:${hex(reseau.couleur ?? 0xffffff)}">●</span> ${echapper(reseau.nom || 'Vous')} (vous)`);
    lignes[0] += ` <span class="pv">${'❤'.repeat(vie?.pv ?? 5)}</span>`;
    for (const a of reseau.autres.values()) lignes.push(`<span style="color:${hex(a.couleur)}">●</span> ${echapper(a.nom)} <span class="pv">${'❤'.repeat(a.pv ?? 5)}</span>`);
  }
  elJoueurs.innerHTML = lignes.join('<br>');
});
const echapper = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
elNom.value = reseau.nom;
const elVehicule = document.getElementById('vehicule');
elVehicule.innerHTML = Object.entries(VEHICULES).map(([k, d]) => `<option value="${k}">${d.nom}</option>`).join('');
elVehicule.value = reseau.vehicule; mettreVehicule(reseau.vehicule);
reseau.surVehicule = v => { elVehicule.value = v; mettreVehicule(v); };
elVehicule.addEventListener('change', () => { reseau.changerVehicule(elVehicule.value); mettreVehicule(reseau.vehicule); elVehicule.blur(); });
elNom.addEventListener('change', () => { reseau.changerNom(elNom.value); elNom.blur(); reseau.surChangement(); });
elNom.addEventListener('keydown', e => { if (e.key === 'Enter') elNom.blur(); });

// Points de vie et fruits (Hugues, 19 nov.)
vie = new Vie(kart, reseau);
const fruits = new Fruits(scene, kart, vie, ombres, reseau);
const traces = new Traces(scene);   // traces de dérapage, 5 minutes
const particules = new Particules(scene);   // poussière gravier, herbe, fumée, turbo, plouf
const minicarte = new MiniCarte();          // radar / carte du parc (clic : bascule, N : masquer)

// --- Circuit : contre la montre, courses en direct, classement ---------------------------
const circuit = new Circuit(scene, kart);
// Cadeaux (peaux de banane) : touche E ou bouton 🍌
// ordre : du premier au dernier pendant une course en direct (pour le tirage et la châtaigne), sinon null
const cadeaux = new Cadeaux(scene, kart, reseau, ombres, () => circuit.course ? classement().filter(([, p]) => p.fini == null).map(([id]) => id) : null);
const elObjet = document.getElementById('b-objet');
elObjet.addEventListener('pointerdown', e => { e.preventDefault(); cadeaux.utiliser(); });
// L'objet en réserve : son icône dans un cadre de sa couleur (vert noix, rouge marron, bleu châtaigne)
let objetAffiche = null;
function majObjet() {
  if (cadeaux.objet === objetAffiche) return;
  objetAffiche = cadeaux.objet;
  elObjet.classList.toggle('plein', !!objetAffiche);
  if (!objetAffiche) return;
  const o = OBJETS[objetAffiche];
  elObjet.innerHTML = `${o.icone}<small>${o.nom} · E</small>`;
  elObjet.style.borderColor = o.couleur; elObjet.title = o.nom + ' (E)';
}
installerMessagerie(reseau);
// Klaxon (touche K, bouton 📯 sur téléphone) : chaque véhicule a le sien ; les autres l'entendent à notre place
let dernierKlaxon = 0;
function klaxonner() {
  const t = performance.now();
  if (t - dernierKlaxon < 400) return;
  dernierKlaxon = t;
  klaxon(reseau.vehicule);
  reseau.envoyer({ t: 'klaxon' });
}
const elKlaxon = document.createElement('button');
elKlaxon.id = 'b-klaxon'; elKlaxon.textContent = '📯'; elKlaxon.title = 'Klaxon (K)';
document.body.append(elKlaxon);
elKlaxon.addEventListener('pointerdown', e => { e.preventDefault(); klaxonner(); });
reseau.surKlaxon = m => {
  const a = reseau.autres.get(m.id);
  if (a?.obstacle.actif) klaxon(a.vehicule, a.obstacle);
};
const elCourse = document.getElementById('course'), elChrono = document.getElementById('chrono');
let progres = null;      // course en cours : id -> { tour, porte, temps, fini }
let resultats = null, finResultats = 0; // derniers résultats, affichés 20 s
let enCourseAilleurs = false; // une course a lieu sans nous (arrivés pendant la course, ou sortis)
const chasse = new ChassePortails(kart); // mini-jeu : le premier à 6 portails différents
let resultatsChasse = null;  // { gagnant, scores: [{ id, nom, n }] }, affichés 20 s
let dernierPodium = null;    // podium de la dernière course (circuit ou portails), gardé par le serveur
const moi = () => reseau.id ?? 0;
// Fantôme du record (fantome.js) : un tour qui bat le fantôme est envoyé avec sa trajectoire
const fantome = new Fantome(scene, kart.modele.scale.x);
reseau.surFantome = f => fantome.recevoir(f);
circuit.surTour = t => {
  const temps = Math.round(t * 1000) / 1000;
  reseau.envoyer({ t: 'tour', temps });
  const points = fantome.tourFini(t);
console.log('ENVOI FANTOME :', {
  points: points?.length ?? 0,
  connecte: reseau.connecte,
  temps
});

if (points && reseau.connecte) {
  console.log('ENVOI AU SERVEUR');
  reseau.envoyer({ t: 'fantome', temps, points, test: true });
} else if (points) {
  console.log('FANTOME NON ENVOYÉ : connexion absente');
  fantome.recevoir({ nom: reseau.nom || 'Vous', vehicule: reseau.vehicule, temps, points });
}
};
// Bataille de cœurs, mistigri, policiers/voleurs (jeuxfamille.js) et abeille spectatrice (spectateur.js)
const bataille = new Bataille(kart), loupJeu = new Loup(kart, reseau), rougeMistigri = clignotantRouge();
const policeJeu = new Police(kart, reseau), lesGyrophares = gyrophares(scene), couronneChampion = couronne(scene);
const spectateur = new Spectateur(scene, ombres);
let resultatsJeu = null;   // { titre, lignes: [texte] }, affichés 20 s
const jeuEnCours = () => !!(circuit.course || enCourseAilleurs || chasse.etat || bataille.etat || loupJeu.etat || policeJeu.etat);
const miniJeu = () => !!(chasse.etat || bataille.etat || loupJeu.etat || policeJeu.etat);
function basculerAbeille(force) {
  const entrer = force ?? !spectateur.actif;
  if (entrer && !spectateur.actif) {
    // Pas pendant une course ou un jeu où l'on joue encore (les éliminés de la bataille, eux, y vont)
    if ((circuit.course || chasse.etat || loupJeu.etat || policeJeu.etat || (bataille.etat && !bataille.etat.elimine)) && !force) return annoncer('Pas pendant une partie');
    spectateur.entrer(kart); circuit.abandonnerCourse(); annoncer('En abeille ! Espace (Déraper) pour monter');
  } else if (!entrer && spectateur.actif) { spectateur.sortir(); annoncer('Retour au kart'); }
  document.body.classList.toggle('abeille', spectateur.actif);
}
// Mode tondeuse (tonte.js), bouton « Tondeuse » ou touche J, comme l'abeille : tondeuse John Deere chez soi
// (sauf si l'on roule déjà en tondeuse), vue plus haute et plongeante, gazon éclairci là où l'on passe.
// Les autres joueurs voient notre véhicule habituel. Pas pendant une partie (la tondeuse ne conduit pas pareil).
const tonte = new Tonte(scene);
const partieEnCours = () => !!(circuit.course || chasse.etat || bataille.etat || loupJeu.etat || policeJeu.etat);
function basculerTonte(force) {
  const entrer = force ?? !tonte.actif;
  if (entrer && !tonte.actif) {
    if (partieEnCours()) return annoncer('Pas pendant une partie');
    tonte.entrer();
    if (!reseau.vehicule.startsWith('tondeuse')) mettreVehicule('tondeuse-deere');
    annoncer('Mode tondeuse ! Tondez le gazon');
  } else if (!entrer && tonte.actif) {
    tonte.sortir(); mettreVehicule(reseau.vehicule); annoncer('Fin de la tonte');
  }
  document.body.classList.toggle('tonte', tonte.actif);
}
document.getElementById('b-tonte').addEventListener('click', e => { e.currentTarget.blur(); document.body.classList.remove('parametres'); basculerTonte(); });
document.getElementById('b-tonte-sortir').addEventListener('click', e => { e.currentTarget.blur(); basculerTonte(false); });
document.getElementById('b-abeille').addEventListener('click', e => { e.currentTarget.blur(); document.body.classList.remove('parametres'); basculerAbeille(); });
document.getElementById('b-abeille-sortir').addEventListener('click', e => { e.currentTarget.blur(); basculerAbeille(false); });
function lancerBataille() {
  if (jeuEnCours()) return;
  if (reseau.connecte) reseau.envoyer({ t: 'lancer-bataille' });
  else demarrerBataille({ dans: 5000, participants: [moi()], duree: 240000 });
}
function demarrerBataille(m) {
  resultats = resultatsChasse = resultatsJeu = null;
  if (!m.participants.includes(moi())) { enCourseAilleurs = true; annoncer('Une bataille de cœurs commence'); return; }
  basculerAbeille(false); circuit.abandonnerCourse();
  bataille.preparer(performance.now() + m.dans, m.participants.indexOf(moi()), m.participants, m.duree);
  vie.reinitialiser(); cadeaux.objetsBlessent = true;
  annoncer('Bataille de cœurs dans 5 s : le dernier en vie gagne !');
}
// Plus de cœurs pendant la bataille : éliminé, on regarde la suite en abeille
vie.surZero = () => {
  const E = bataille.etat;
  if (!E?.lance || E.elimine) return false;
  E.elimine = true; E.vivants.delete(moi());
  annoncer('Éliminé ! Regardez la suite en abeille'); bruit('aie');
  if (reseau.connecte) reseau.envoyer({ t: 'elimine' });
  else setTimeout(() => finirBataille({ gagnant: null, classement: [{ id: moi(), nom: reseau.nom || 'Vous', vehicule: reseau.vehicule, pv: 0 }] }), 1500);
  basculerAbeille(true);
  return true;
};
function finirBataille(m) {
  const etaitLa = !!bataille.etat;
  bataille.finir(); cadeaux.objetsBlessent = false; enCourseAilleurs = false;
  if (m.dernier) dernierPodium = m.dernier;
  if (etaitLa) { basculerAbeille(false); vie.reinitialiser(); }
  resultatsJeu = { titre: 'Bataille de cœurs', lignes: m.classement.map((r, i) => `${i + 1}. ${echapper(r.nom)}${r.id === m.gagnant ? ' 🏆' : ''} <span class="t">${r.pv ? '❤'.repeat(r.pv) : 'éliminé'}</span>`) };
  finResultats = performance.now() + 20000;
  if (m.gagnant === moi()) { annoncer('Dernier en vie : gagné !'); fanfare(); }
  else if (m.gagnant != null) { annoncer(`${reseau.nomDe(m.gagnant)} gagne la bataille !`); if (etaitLa) arrivee(); }
  else annoncer('Bataille terminée');
}
function lancerLoup() {
  if (jeuEnCours()) return;
  if (!reseau.connecte) return annoncer('Mistigri : il faut être au moins deux, en ligne');
  reseau.envoyer({ t: 'lancer-loup' });
}
function finirLoup(m) {
  loupJeu.finir(); rougeMistigri.eteindre(); enCourseAilleurs = false;
  resultatsJeu = { titre: 'Mistigri · le moins longtemps mistigri', lignes: m.classement.map((r, i) => `${i + 1}. ${echapper(r.nom)}${r.id === m.gagnant ? ' 🏆' : ''} <span class="t">${minutes(r.temps)}</span>`) };
  finResultats = performance.now() + 20000;
  if (m.gagnant === moi()) { annoncer('Gagné ! Le moins longtemps mistigri'); fanfare(); }
  else if (m.gagnant != null) annoncer(`${reseau.nomDe(m.gagnant)} gagne le mistigri !`);
}
function lancerPolice() {
  if (jeuEnCours()) return;
  if (!reseau.connecte) return annoncer('Policiers / Voleurs : il faut être au moins deux, en ligne');
  reseau.envoyer({ t: 'lancer-police' });
}
function finirPolice(m) {
  const etaitVoleur = policeJeu.etat?.voleurs.has(moi()), etaitPol = policeJeu.etat?.policiers.has(moi());
  policeJeu.finir(); kart.modRole = null; lesGyrophares.eteindre(); enCourseAilleurs = false;
  const gagne = (m.camp === 'voleurs' && etaitVoleur) || (m.camp === 'policiers' && etaitPol);
  resultatsJeu = {
    titre: m.camp === 'voleurs' ? 'Policiers / Voleurs · Voleurs gagnants !' : 'Policiers / Voleurs · Policiers gagnants !',
    lignes: m.classement.map((r, i) => `${i + 1}. ${echapper(r.nom)} <span class="t">${r.role === 'voleur' ? '🏃 survivant' : `🚔 ${r.captures} capt.`}</span>`),
  };
  finResultats = performance.now() + 20000;
  annoncer(m.camp === 'voleurs' ? 'Temps écoulé : les voleurs gagnent !' : 'Tous attrapés : les policiers gagnent !');
  if (gagne) fanfare(); else if (etaitVoleur || etaitPol) arrivee();
}
circuit.surAvance = (tour, porte, temps) => {
  if (progres?.has(moi())) Object.assign(progres.get(moi()), { tour, porte, temps });
  reseau.envoyer({ t: 'avance', tour, porte, temps: Math.round(temps * 1000) / 1000 });
};
circuit.surArrivee = temps => {
  const p = progres?.get(moi()); if (p) p.fini = temps;
  if (reseau.connecte) reseau.envoyer({ t: 'arrivee', temps: Math.round(temps * 1000) / 1000 });
  else { dernierPodium = { genre: 'course', podium: [{ id: moi(), nom: reseau.nom || 'Vous', vehicule: reseau.vehicule, temps }] }; terminerCourse(dernierPodium.podium); }
};
// Une minute sans porte : on sort de la course (les autres continuent)
circuit.surAbandon = () => {
  if (!reseau.connecte) return terminerCourse([]);
  reseau.envoyer({ t: 'abandon' });
  circuit.abandonnerCourse(); progres = null; enCourseAilleurs = true;
};
function lancerCourse() {
  if (jeuEnCours()) return;
  if (reseau.connecte) reseau.envoyer({ t: 'lancer' });
  else demarrerCourse({ dans: 5000, tours: CIRCUIT.tours, participants: [moi()] }); // seul, hors ligne
}
function demarrerCourse(m) {
  resultats = null;
  if (!m.participants.includes(moi())) { enCourseAilleurs = true; annoncer('Une course commence'); return; }
  basculerAbeille(false);
  circuit.preparerCourse(performance.now() + m.dans, m.participants.indexOf(moi()), m.participants, m.tours);
  progres = new Map(m.participants.map(id => [id, { tour: 1, porte: 0, temps: 0, fini: null }]));
  vie.reinitialiser();
  annoncer('Course dans ' + Math.round(m.dans / 1000) + ' s !');
}
// --- Course aux portails --------------------------------------------------------------------
function lancerChasse() {
  if (jeuEnCours()) return;
  if (reseau.connecte) reseau.envoyer({ t: 'lancer-chasse' });
  else demarrerChasse({ dans: 5000, but: BUT_PORTAILS, participants: [moi()] }); // seul, hors ligne
}
function demarrerChasse(m) {
  resultats = null; resultatsChasse = null;
  if (!m.participants.includes(moi())) { enCourseAilleurs = true; annoncer('Une course aux portails commence'); return; }
  circuit.abandonnerCourse(); basculerAbeille(false);
  chasse.preparer(performance.now() + m.dans, m.participants.indexOf(moi()), m.participants, m.but);
  vie.reinitialiser();
  annoncer(`Course aux portails dans ${Math.round(m.dans / 1000)} s : le premier à ${m.but} portails différents !`);
}
chasse.surPortail = n => {
  chasse.etat.scores.set(moi(), n);
  if (reseau.connecte) reseau.envoyer({ t: 'portail', n });
  else if (n >= chasse.etat.but) {
    const scores = [{ id: moi(), nom: reseau.nom || 'Vous', vehicule: reseau.vehicule, n }];
    dernierPodium = { genre: 'portails', podium: scores }; finirChasse({ gagnant: moi(), scores });
  }
};
function finirChasse(m) {
  const participait = !!chasse.etat;
  chasse.finir(); chasse.message = null; enCourseAilleurs = false;   // « Gagné ! » ne doit pas être recouvert
  resultatsChasse = m; finResultats = performance.now() + 20000;
  if (m.gagnant === moi()) { annoncer('Gagné !'); fanfare(); }
  else if (m.gagnant != null) { annoncer(`${reseau.nomDe(m.gagnant)} gagne la course aux portails !`); if (participait) arrivee(); }
  else annoncer('Course aux portails terminée');
}
function terminerCourse(liste) {
  resultats = liste; finResultats = performance.now() + 20000;
  if (circuit.course && circuit.course.fini == null) annoncer('Course terminée');
  circuit.abandonnerCourse(); progres = null; enCourseAilleurs = false;
}
const place = n => n === 1 ? '1er' : n + 'e';
reseau.surCourse = m => {
  if (m.t === 'bienvenue') enCourseAilleurs = !!m.enCourse;
  else if (m.t === 'course') demarrerCourse(m);
  else if (m.t === 'avance') { const p = progres?.get(m.id); if (p) Object.assign(p, { tour: m.tour, porte: m.porte, temps: m.temps }); }
  else if (m.t === 'arrive') {
    const p = progres?.get(m.id); if (p) p.fini = m.temps;
    if (m.id === moi()) annoncer(`Arrivée ${place(m.place)} ! ` + formatTemps(m.temps));
    else if (progres) annoncer(`${reseau.nomDe(m.id)} : ${place(m.place)} !`);
  }
  else if (m.t === 'fin') terminerCourse(m.resultats);
  else if (m.t === 'abandon') { if (progres?.delete(m.id) && m.id !== moi()) annoncer(`${reseau.nomDe(m.id)} sort de la course`); }
  else if (m.t === 'chasse') demarrerChasse(m);
  else if (m.t === 'chasse-avance') chasse.etat?.scores.set(m.id, m.n);
  else if (m.t === 'chasse-fin') finirChasse(m);
  else if (m.t === 'bataille') demarrerBataille(m);
  else if (m.t === 'bataille-elimine') {
    bataille.etat?.vivants.delete(m.id);
    if (m.id !== moi()) annoncer(`${reseau.nomDe(m.id)} est éliminé ! (${m.restants} en vie)`);
  }
  else if (m.t === 'bataille-fin') finirBataille(m);
  else if (m.t === 'loup') {
    resultats = resultatsChasse = resultatsJeu = null;
    if (!m.participants.includes(moi())) { enCourseAilleurs = true; annoncer('Un mistigri commence'); }
    else {
      basculerAbeille(false); circuit.abandonnerCourse(); loupJeu.preparer(m, performance.now());
      annoncer(m.chat === moi() ? "Tu as le mistigri ! Attends 5 s, puis touche quelqu'un" : `${reseau.nomDe(m.chat)} a le mistigri : sauve-toi !`);
    }
  }
  else if (m.t === 'loup-passe') {
    loupJeu.passe(m, performance.now());
    if (m.chat === moi()) { annoncer("Touché ! Tu as le mistigri"); bruit('aie'); }
    else if (m.de === moi()) annoncer("Ouf ! Tu n'as plus le mistigri");
    else annoncer(`${reseau.nomDe(m.chat)} a le mistigri`);
  }
  else if (m.t === 'loup-fin') finirLoup(m);
  else if (m.t === 'police') {
    resultats = resultatsChasse = resultatsJeu = null;
    if (!m.participants.includes(moi())) { enCourseAilleurs = true; annoncer('Un Policiers / Voleurs commence'); }
    else {
      basculerAbeille(false); circuit.abandonnerCourse(); policeJeu.preparer(m, performance.now());
      const pol = policeJeu.estPolicier(moi());
      kart.modRole = pol ? ROLE_POLICIER : ROLE_VOLEUR;
      annoncer(pol ? '🚔 Tu es policier ! Départ dans 8 s' : '🏃 Tu es voleur ! 8 s d’avance, sauve-toi !');
    }
  }
  else if (m.t === 'police-capture') {
    policeJeu.capture(m);
    if (m.voleur === moi()) {
      kart.modRole = ROLE_POLICIER;
      annoncer('🚔 Attrapé ! Tu deviens policier !'); bruit('aie');
    } else if (m.par === moi()) {
      annoncer(`🚔 ${reseau.nomDe(m.voleur)} attrapé !`); cloche();
    } else {
      annoncer(`🚔 ${reseau.nomDe(m.voleur)} devient policier (${m.voleurs.length} voleur${m.voleurs.length > 1 ? 's' : ''})`);
    }
  }
  else if (m.t === 'police-fin') finirPolice(m);
  else if (m.t === 'info') annoncer(m.texte);
  if ('dernier' in m) dernierPodium = m.dernier;   // bienvenue, fin, chasse-fin : podium de la dernière course
  majPanneau();
};
// Ordre en course : arrivés d'abord (au temps), puis le plus avancé (tour, porte), puis le premier passé
function classement() {
  return [...progres.entries()].sort(([, a], [, b]) =>
    (a.fini != null) !== (b.fini != null) ? (a.fini != null ? -1 : 1)
    : a.fini != null ? a.fini - b.fini
    : b.tour - a.tour || b.porte - a.porte || a.temps - b.temps);
}
const pastille = id => `<span style="color:${hex(reseau.couleurDe(id))}">●</span>`;
const estTactileInitial = matchMedia('(pointer: coarse)').matches || ('ontouchstart' in window) || /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent);
let dernierPanneau = '', menuJeuxOuvert = false;
let recordsOuverts = (() => {
  try {
    const s = localStorage.getItem('kart_records_ouverts');
    if (s !== null) return s === '1';
  } catch {}
  return !estTactileInitial; // replié par défaut sur mobile pour ne pas cacher les commandes, déplié sur PC
})();
function majPanneau() {
  const l = [];
  const coeurs = id => { const n = id === moi() ? vie.pv : (reseau.autres.get(id)?.pv ?? 5); return '❤'.repeat(n); };
  if (bataille.etat) {
    const E = bataille.etat, reste = (E.fin - performance.now()) / 1000;
    l.push(`<b>Bataille de cœurs</b> <span class="t">${E.lance ? minutes(reste) : ''}</span>`);
    for (const id of E.participants) l.push(E.vivants.has(id) ? `${pastille(id)} ${echapper(reseau.nomDe(id))} <span class="t pv">${coeurs(id)}</span>`
      : `<s>${pastille(id)} ${echapper(reseau.nomDe(id))}</s> <span class="t">éliminé</span>`);
  } else if (loupJeu.etat) {
    const E = loupJeu.etat, t = performance.now();
    l.push(`<b>Mistigri</b> <span class="t">${E.lance ? minutes((E.fin - t) / 1000) : ''}</span>`);
    [...E.participants].sort((a, b) => loupJeu.tempsDe(a, t) - loupJeu.tempsDe(b, t))
      .forEach(id => l.push(`${pastille(id)} ${echapper(reseau.nomDe(id))}${id === E.chat ? ' 🔴 mistigri' : ''} <span class="t">${minutes(loupJeu.tempsDe(id, t))}</span>`));
  } else if (policeJeu.etat) {
    const E = policeJeu.etat, t = performance.now();
    l.push(`<b>Policiers / Voleurs</b> <span class="t">${E.lance ? minutes((E.fin - t) / 1000) : ''}</span>`);
    for (const id of E.voleurs) l.push(`${pastille(id)} ${echapper(reseau.nomDe(id))} <span class="t">🏃 voleur</span>`);
    for (const id of E.policiers) l.push(`${pastille(id)} ${echapper(reseau.nomDe(id))} <span class="t">🚔 policier</span>`);
  } else if (chasse.etat) {
    const E = chasse.etat;
    l.push(`<b>Course aux portails</b> · ${E.but} différents`);
    chasse.classement().forEach(([id, n], i) => l.push(`${i + 1}. ${pastille(id)} ${echapper(reseau.nomDe(id))} <span class="t">${n} / ${E.but}</span>`));
  } else if (progres) {
    l.push(`<b>Course</b> · ${CIRCUIT.tours} tours`);
    classement().forEach(([id, p], i) => l.push(`${i + 1}. ${pastille(id)} ${echapper(reseau.nomDe(id))}` +
      (p.fini != null ? ` <span class="t">${formatTemps(p.fini)}</span>` : ` <span class="t">tour ${Math.min(p.tour, CIRCUIT.tours)}</span>`)));
  } else {
    if (resultatsJeu) { l.push(`<b>${resultatsJeu.titre}</b>`); l.push(...resultatsJeu.lignes); l.push(''); }
    if (resultatsChasse) {
      l.push('<b>Course aux portails</b>');
      resultatsChasse.scores.forEach((r, i) => l.push(`${i + 1}. ${echapper(r.nom)}${r.id === resultatsChasse.gagnant ? ' 🏆' : ''} <span class="t">${r.n} portails</span>`));
      l.push('');
    }
    if (resultats) {
      l.push('<b>Résultats</b>');
      if (!resultats.length) l.push("<i>Personne n'a fini</i>");
      resultats.forEach((r, i) => l.push(`${i + 1}. ${echapper(r.nom)} <span class="t">${formatTemps(r.temps)}</span>`));
      l.push('');
    }
    // L'engin en petit sous le nom (« Tracteur Deutz », sans parenthèses pour tenir sur téléphone)
    const engin = v => VEHICULES[v] ? `<small class="engin">${VEHICULES[v].nom.replace(/ \(.*\)/, '')}</small>` : '';
    // Podium de la dernière course, quand ses résultats complets ne sont plus affichés
    if (dernierPodium && !resultats && !resultatsChasse && !resultatsJeu) {
      const P = dernierPodium;
      const titres = { portails: 'dernière course aux portails', bataille: 'dernière bataille de cœurs', loup: 'dernier mistigri', police: 'dernier policiers / voleurs' };
      const valeur = r => P.genre === 'portails' ? r.n + ' portails' : P.genre === 'bataille' ? (r.pv ? '❤'.repeat(r.pv) : 'éliminé')
        : P.genre === 'loup' ? minutes(r.temps) + ' mistigri'
        : P.genre === 'police' ? (r.role === 'voleur' ? '🏃 survivant' : `🚔 ${r.captures} capt.`) : formatTemps(r.temps);
      l.push(`<b>Podium</b> · ${titres[P.genre] || 'dernière course'}`);
      P.podium.forEach((r, i) => l.push(`${['🥇', '🥈', '🥉'][i]} ${echapper(r.nom)} <span class="t">${valeur(r)}</span>${engin(r.vehicule)}`));
      l.push('');
    }
    l.push(`<div id="entete-records" class="titre-records" title="${recordsOuverts ? 'Masquer les meilleurs temps' : 'Afficher les meilleurs temps'}"><b>${CIRCUIT.nom}</b> · meilleurs tours <button id="b-pli-records" class="b-repli" type="button">${recordsOuverts ? 'Masquer ▴' : 'Afficher ▾'}</button></div>`);
    if (recordsOuverts) {
      const rec = reseau.records.slice(0, 5);
      if (!rec.length) l.push("<i>Aucun temps pour l'instant</i>");
      rec.forEach((r, i) => l.push(`${i + 1}. ${echapper(r.nom)} <span class="t">${formatTemps(r.temps)}</span>${engin(r.vehicule)}`));
      if (fantome.description) l.push(`<small>👻 ${echapper(fantome.description)}</small>`);
    }
    if (enCourseAilleurs) l.push('<i>Course en cours… attendez la suivante</i>');
    else {
      l.push(`<button id="b-menu-jeux" class="b-pli">${menuJeuxOuvert ? '🎮 Mini-jeux ▴' : '🎮 Mini-jeux ▾'}</button>`);
      if (menuJeuxOuvert) l.push('<div class="jeux"><button id="b-course">Course</button><button id="b-chasse">Portails</button><button id="b-bataille">Bataille de cœurs</button><button id="b-loup">Mistigri</button><button id="b-police">Policiers / Voleurs</button></div>');
    }
  }
  const html = l.join('<br>');
  if (html === dernierPanneau) return;
  elCourse.innerHTML = dernierPanneau = html;
  const basculerRecords = e => {
    if (e) { e.preventDefault(); e.stopPropagation(); }
    recordsOuverts = !recordsOuverts;
    try { localStorage.setItem('kart_records_ouverts', recordsOuverts ? '1' : '0'); } catch {}
    dernierPanneau = '';
    majPanneau();
  };
  document.getElementById('b-pli-records')?.addEventListener('click', basculerRecords);
  document.getElementById('entete-records')?.addEventListener('click', e => {
    if (e.target.id !== 'b-pli-records') basculerRecords(e);
  });
  document.getElementById('b-menu-jeux')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = !menuJeuxOuvert; majPanneau(); });
  document.getElementById('b-course')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = false; lancerCourse(); });
  document.getElementById('b-chasse')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = false; lancerChasse(); });
  document.getElementById('b-bataille')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = false; lancerBataille(); });
  document.getElementById('b-loup')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = false; lancerLoup(); });
  document.getElementById('b-police')?.addEventListener('click', e => { e.currentTarget.blur(); menuJeuxOuvert = false; lancerPolice(); });
}
majPanneau();

// Clavier (AZERTY et QWERTY, flèches)
const touches = new Set();
addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT') return; // on tape son nom : le kart ne bouge pas
  touches.add(e.code);
  if (e.code === 'KeyR') {
    // Toujours une demi-seconde d'arrêt avant de repartir (Hugues, 19 nov.)
    if (circuit.enTour || circuit.course) circuit.revenirEnPiste(); // sur le circuit : à la dernière porte
    else kart.revenir(kart.depart.x, kart.depart.z, kart.depart.cap, CIRCUIT.pauseRetour);
    annoncer('Retour… attendez');
  }
  if (e.code === 'KeyL') lancerCourse();
  if (e.code === 'KeyP') lancerChasse();
  if (e.code === 'KeyB') lancerBataille();
  if (e.code === 'KeyT') lancerLoup();
  if (e.code === 'KeyG') lancerPolice();
  if (e.code === 'KeyV') basculerAbeille();
  if (e.code === 'KeyJ') basculerTonte();
  if (e.code === 'KeyE') cadeaux.utiliser();
  if (e.code === 'KeyK' && !e.repeat) klaxonner();
  if (e.code === 'KeyM') { son.basculerSon(); majBoutonsSon(); }
  if (e.code === 'KeyN') minicarte.basculer();
  if (e.code === 'KeyC') { modeCamera = (modeCamera + 1) % 4; majBoutonCamera(); }
  if (e.code === 'KeyH') { const a = document.getElementById('aide'); a.style.display = a.style.display === 'none' ? '' : 'none'; }
  if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
});
addEventListener('keyup', e => touches.delete(e.code));
addEventListener('blur', () => touches.clear());
// Aide PC : la touche appuyée s'allume dans le pavé (flèches ou ZQSD, Espace, E)
const elTouches = [...document.querySelectorAll('#pave .touche')].map(el => [el, el.dataset.c.split(' ')]);
const allumerTouches = () => { for (const [el, codes] of elTouches) el.classList.toggle('on', codes.some(c => touches.has(c))); };
addEventListener('keydown', allumerTouches);
addEventListener('keyup', allumerTouches);
addEventListener('blur', allumerTouches);
installerTactile();
installerEcran();
installerSon();
// Boutons son et musique (réglage gardé sur l'appareil)
const elSon = document.getElementById('b-son'), elMusique = document.getElementById('b-musique');
const majBoutonsSon = () => {
  elSon.textContent = son.actif ? '🔊 Son' : '🔇 Son'; elSon.classList.toggle('coupe', !son.actif);
  elMusique.textContent = '🎵 Musique'; elMusique.classList.toggle('coupe', !son.musique);
};
elSon.addEventListener('click', e => { son.basculerSon(); majBoutonsSon(); e.currentTarget.blur(); });
elMusique.addEventListener('click', e => { son.basculerMusique(); majBoutonsSon(); e.currentTarget.blur(); });
majBoutonsSon();
// Version de la maquette affichée : le jeu lit la carte telle quelle, il suit donc ses versions
fetch('../../maquette-3d/VERSION').then(r => r.ok ? r.text() : '').then(v => {
  if (v.trim()) document.getElementById('version').textContent = 'Carte de la maquette v' + v.trim();
}).catch(() => {});
const entrees = () => commandesTactiles(kart.vitesse) || ({
  avant: touches.has('KeyW') || touches.has('ArrowUp'),       // KeyW = touche Z en AZERTY
  arriere: touches.has('KeyS') || touches.has('ArrowDown'),
  gauche: touches.has('KeyA') || touches.has('ArrowLeft'),    // KeyA = touche Q en AZERTY
  droite: touches.has('KeyD') || touches.has('ArrowRight'),
  derapage: touches.has('Space'),
});

// Caméra : 0 poursuite, 1 poursuite lointaine, 2 vue pilote, 3 caméra arrière (ou maintenir X / bouton 👀)
// Vue lointaine par défaut sur téléphone (Hugues, 20 nov.) ; bouton « Vue » dans les paramètres
let modeCamera = document.body.classList.contains('tactile') ? 1 : 0;
const NOMS_VUES = ['Vue : proche', 'Vue : lointaine', 'Vue : pilote', 'Vue : arrière'];
const elCamera = document.getElementById('b-camera');
const majBoutonCamera = () => { elCamera.textContent = '🎥 ' + NOMS_VUES[modeCamera]; };
elCamera.addEventListener('click', e => { modeCamera = (modeCamera + 1) % 4; majBoutonCamera(); e.currentTarget.blur(); });
majBoutonCamera();
// Rétroviseur instantané (maintenir X sur PC ou le bouton 👀 sur téléphone)
let regardeArriere = false, etaitVueArriere = false;
const elRetro = document.getElementById('b-retro');
if (elRetro) {
  const finRetro = () => { regardeArriere = false; elRetro.classList.remove('appuye'); };
  elRetro.addEventListener('pointerdown', e => { e.preventDefault(); regardeArriere = true; elRetro.classList.add('appuye'); try { elRetro.setPointerCapture(e.pointerId); } catch {} });
  elRetro.addEventListener('pointerup', finRetro);
  elRetro.addEventListener('pointercancel', finRetro);
  addEventListener('blur', finRetro);
}
const camPos = new THREE.Vector3(), camVise = new THREE.Vector3();
function majCamera(dt, immediat = false) {
  const c = spectateur.actif ? spectateur : kart;   // en abeille, la caméra suit l'abeille
  const fx = Math.sin(c.cap), fz = Math.cos(c.cap);
  // En tondeuse : vue haute et plongeante, pour bien voir les bandes de gazon tondu
  const enTonte = tonte.actif && !spectateur.actif;
  const vueArriere = regardeArriere || touches.has('KeyX') || modeCamera === 3;
  if (vueArriere !== etaitVueArriere) { etaitVueArriere = vueArriere; immediat = true; }
  const [recul, haut] = spectateur.actif ? [2.6, 0.7] : enTonte ? [4.5, 5.5] : modeCamera === 1 ? [8, 3.6] : [3.6, 1.4];
  const voulu = new THREE.Vector3(c.x - fx * recul, c.y + haut, c.z - fz * recul);
  const vise = enTonte ? new THREE.Vector3(c.x + fx * 2, c.y, c.z + fz * 2) : new THREE.Vector3(c.x + fx * 2.5, c.y + 0.6, c.z + fz * 2.5);
  if (vueArriere) {
    const [av, hautAr] = spectateur.actif ? [2.6, 0.7] : modeCamera === 1 ? [7.2, 3.0] : [4.2, 1.7];
    voulu.set(c.x + fx * av, c.y + hautAr, c.z + fz * av);
    vise.set(c.x - fx * 6, c.y + 0.6, c.z - fz * 6);
  }
  if (modeCamera === 2 && !enTonte && !vueArriere) {
    voulu.set(c.x - fx * 0.1, c.y + 0.68, c.z - fz * 0.1);
    vise.set(c.x + fx * 10, c.y + 0.5, c.z + fz * 10);
    camPos.copy(voulu); camVise.copy(vise);
  } else {
    const k = immediat ? 1 : 1 - Math.exp(-dt * 5);
    camPos.lerp(voulu, k); camVise.lerp(vise, immediat ? 1 : 1 - Math.exp(-dt * 10));
    camPos.y = Math.max(camPos.y, altitude(camPos.x, camPos.z) + 0.5);
  }
  camera.position.copy(camPos); camera.lookAt(camVise);
  // L'ombre suit le kart
  soleil.position.set(c.x + dirSoleil.x * 150, c.y + dirSoleil.y * 150, c.z + dirSoleil.z * 150);
  soleil.target.position.set(c.x, c.y, c.z);
}
majCamera(0, true);

const elVitesse = document.getElementById('vitesse'), elSol = document.getElementById('sol'), elMessage = document.getElementById('message');
const elFeu = document.getElementById('feu-depart');
function majFeuDepart(maintenant, gaz) {
  const C = circuit.course;
  const visible = !!(C && (!C.lance || maintenant < C.vertJusqua));
  elFeu.classList.toggle('visible', visible);
  if (!visible) return;
  const reste = Math.ceil((C.depart - maintenant) / 1000);
  const enVert = C.lance;
  elFeu.classList.toggle('rouge', !enVert && (reste === 3 || reste === 2));
  elFeu.classList.toggle('orange', !enVert && (reste === 2 || reste === 1));
  elFeu.classList.toggle('vert', enVert);
  elFeu.classList.toggle('gaz', !enVert && gaz && maintenant >= C.depart - 3000);
}
let minuteurMessage = 0;
function annoncer(t) { elMessage.textContent = t; elMessage.style.opacity = 1; minuteurMessage = 1.4; }
const PAS = 1 / 120;
let reste = 0, avant = performance.now(), arriveesVues = 0, pvAffiche = 5;
document.getElementById('chargement').remove();

renderer.setAnimationLoop(() => {
  const maintenant = performance.now();
  const dt = Math.min(0.1, (maintenant - avant) / 1000); avant = maintenant;
  reste += dt;
  const bloque = circuit.bloque(maintenant) || chasse.bloque() || bataille.bloque() || loupJeu.bloque(moi()) || policeJeu.bloque(moi());
  // Décompte, ou arrêt après un retour à la porte ; en abeille, les commandes pilotent l'abeille et le kart reste garé
  const entBrut = entrees();
  const entJoueur = bloque ? {} : entBrut, ent = spectateur.actif ? {} : entJoueur;
  if (spectateur.actif) spectateur.pas(dt, entJoueur, maintenant / 1000);
  kart.portailsActifs = !circuit.course;   // portails des bâtiments éteints pendant une course en direct
  majAnimaux(dt, kart);
  vie.maj(dt); fruits.maj(maintenant / 1000);
  for (const s of vie.sons.splice(0)) bruit(s);
  for (const a of vie.annonces.splice(0)) annoncer(a);
  if (vie.pv !== pvAffiche) { pvAffiche = vie.pv; reseau.surChangement(); }
  cadeaux.maj(dt, maintenant / 1000);
  for (const s of cadeaux.sons.splice(0)) bruit(s);
  for (const a of cadeaux.annonces.splice(0)) annoncer(a);
  majObjet();
  while (reste >= PAS) { const px = kart.x, pz = kart.z; kart.pas(PAS, ent); if (!miniJeu()) circuit.pas(PAS, px, pz, maintenant, !!entBrut.avant); reste -= PAS; }
  majFeuDepart(maintenant, !!entBrut.avant);
  circuit.majVisuel(maintenant / 1000);
  chasse.maj(maintenant);
  bataille.maj(maintenant); loupJeu.maj(maintenant, moi()); policeJeu.maj(maintenant, moi());
  for (const J of [bataille.etat, loupJeu.etat, policeJeu.etat]) if (J?.message) {
    if (/^[123]$/.test(J.message)) bip(); else if (J.message === 'Partez !') cloche();
    annoncer(J.message); J.message = null;
  }
  // Fantôme du record : enregistre notre tour et rejoue le meilleur
  fantome.enregistrer(circuit, kart); fantome.afficher(circuit);
  // Mistigri : le véhicule du mistigri clignote en rouge ; la flèche montre le mistigri (pour le fuir), ou au mistigri le pilote le plus proche
  if (loupJeu.etat) {
    const E = loupJeu.etat, m = E.chat === moi() ? kart.modele : reseau.autres.get(E.chat)?.modele;
    rougeMistigri.maj(m, maintenant);
    let cible = null, dmin = Infinity;
    if (E.chat === moi()) for (const [id, a] of reseau.autres) { if (!E.participants.has(id) || !a.obstacle.actif) continue; const d = Math.hypot(a.obstacle.x - kart.x, a.obstacle.z - kart.z); if (d < dmin) { dmin = d; cible = a.obstacle; } }
    else cible = m?.position;
    if (cible) circuit.fleche.rotation.y = Math.atan2(cible.x - kart.x, cible.z - kart.z);
  } else rougeMistigri.eteindre();
  // Policiers / Voleurs : gyrophares 3D + sirènes spatialisées + flèche vers le voleur ou le policier le plus proche
  const policiersAudio = [];
  if (policeJeu.etat) {
    const E = policeJeu.etat, gyros = [];
    for (const id of E.policiers) {
      if (id === moi()) {
        gyros.push({ id, x: kart.x, y: kart.y, z: kart.z, cap: kart.cap, hauteur: kart.hauteur });
        policiersAudio.push({ id, x: kart.x, y: kart.y, z: kart.z, moi: true });
      } else {
        const a = reseau.autres.get(id);
        if (a?.obstacle.actif) {
          gyros.push({ id, x: a.obstacle.x, y: a.y, z: a.obstacle.z, cap: a.cap, hauteur: a.hauteur ?? 1.15 });
          policiersAudio.push({ id, x: a.obstacle.x, y: a.y, z: a.obstacle.z, moi: false });
        }
      }
    }
    lesGyrophares.maj(gyros, maintenant);
    let cible = null, dmin = Infinity;
    const cibles = E.policiers.has(moi()) ? E.voleurs : E.policiers;
    for (const id of cibles) {
      const a = reseau.autres.get(id);
      if (!a?.obstacle.actif) continue;
      const d = Math.hypot(a.obstacle.x - kart.x, a.obstacle.z - kart.z);
      if (d < dmin) { dmin = d; cible = a.obstacle; }
    }
    if (cible) circuit.fleche.rotation.y = Math.atan2(cible.x - kart.x, cible.z - kart.z);
  } else lesGyrophares.eteindre();
  // Petite couronne dorée sur le vainqueur de la dernière course (masquée s'il porte déjà un gyrophare ou vole en abeille)
  const idChampion = dernierPodium?.podium?.[0]?.id;
  if (idChampion != null && !policeJeu.estPolicier(idChampion)) {
    const estMoi = idChampion === moi();
    const autre = estMoi ? null : reseau.autres.get(idChampion);
    const visible = estMoi ? !spectateur.actif : !!autre?.modele?.visible;
    couronneChampion.visible = visible;
    if (visible) {
      const cx = estMoi ? kart.x : autre.modele.position.x;
      const cy = estMoi ? kart.y : autre.modele.position.y;
      const cz = estMoi ? kart.z : autre.modele.position.z;
      const h = estMoi ? (kart.hauteur ?? 0.6) : (autre.hauteur ?? 0.85);
      couronneChampion.position.set(cx, cy + h + 0.08 + Math.sin(maintenant / 400) * 0.02, cz);
      couronneChampion.rotation.y = maintenant / 700;
    }
  } else couronneChampion.visible = false;
  circuit.fleche.visible &&= !spectateur.actif && !bataille.etat;
  if (chasse.etat) {
    // Course aux portails : la flèche montre le portail pas encore pris le plus proche (sauf celui d'où l'on sort)
    let proche = null, dmin = Infinity;
    for (const p of portails) { const d = Math.hypot(p.x - kart.x, p.z - kart.z); if (p !== kart.sortiDe && !kart.portailsVus?.has(p) && d < dmin) { dmin = d; proche = p; } }
    if (proche) circuit.fleche.rotation.y = Math.atan2(proche.x - kart.x, proche.z - kart.z);
  }
  if (circuit.message) {
    const m = circuit.message;
    if (/^[123]$/.test(m)) bip(); else if (m.startsWith('Partez !')) cloche();
    else if (/^Arrivée/.test(m)) arrivee(); else if (/^Record/.test(m)) fanfare();
    annoncer(m); circuit.message = null;
  }
  if ((resultats || resultatsChasse || resultatsJeu) && maintenant > finResultats) resultats = resultatsChasse = resultatsJeu = null;
  majChrono(); majPanneau();
  kart.majModele(dt);
  cadeaux.majChampignon(dt, maintenant / 1000);   // après le kart : le champignon reste collé au kart
  if (tonte.actif && partieEnCours()) basculerTonte(false);   // une partie commence : on reprend son véhicule
  tonte.maj(kart, maintenant / 1000);
  reseau.maj(maintenant, dt);
  majPortails(maintenant / 1000, kart.portailsActifs);
  // Traces de dérapage et particules de conduite : notre kart et ceux des autres
  const kartsActifs = [{ cle: 'moi', x: kart.x, z: kart.z, cap: kart.cap, vx: kart.vx, vz: kart.vz, auSol: kart.auSol,
    sol: kart.sol, turbo: kart.turboT > 0, plouf: kart.plouf, atterrissage: kart.atterrissage },
    ...[...reseau.autres.entries()].filter(([, a]) => a.obstacle.actif).map(([id, a]) => ({ cle: id, x: a.obstacle.x, z: a.obstacle.z,
      cap: a.cap, vx: a.obstacle.vx, vz: a.obstacle.vz, auSol: a.y - altitude(a.obstacle.x, a.obstacle.z) < 0.3 }))];
  traces.maj(kartsActifs, maintenant / 1000);
  particules.maj(dt, kartsActifs);
  minicarte.maj({ temps: maintenant / 1000, kart, spectateur, reseau, circuit, chasse, bataille, loupJeu, policeJeu, fruits, vie, moi: moi() });
  // Après un portail ou un plouf, la caméra saute avec le kart au lieu de traverser la carte
  const saut = kart.arrivees !== arriveesVues; arriveesVues = kart.arrivees;
  majCamera(dt, saut);
  const entSon = (circuit.course && !circuit.course.lance && entBrut.avant && maintenant >= circuit.course.depart - 3000) ? { avant: true } : ent;
  majSon(dt, kart, camera, entSon, !!circuit.course, maintenant / 1000,
    [...reseau.autres.entries()].filter(([, a]) => a.obstacle.actif).map(([id, a]) => ({ id, x: a.obstacle.x, y: a.obstacle.y, z: a.obstacle.z, vitesse: a.vitesse, vehicule: a.vehicule })),
    spectateur.actif ? 'printemps' : policeJeu.etat ? 'barbier' : null, policiersAudio);
  elVitesse.firstChild.nodeValue = Math.round(Math.abs(kart.vitesse) * 3.6);
  elSol.textContent = { gravier: 'Gravier', herbe: 'Herbe', herbeHaute: 'Herbe haute', asphalte: 'Asphalte' }[kart.sol] || kart.sol;
  if (kart.evenement) { annoncer(kart.evenement); kart.evenement = null; }
  if (chasse.message) {   // après le « Pouf ! » du portail, pour qu'on voie le compte
    const m = chasse.message;
    if (/^[123]$/.test(m)) bip(); else if (m.startsWith('Partez !')) cloche();
    annoncer(m); chasse.message = null;
  }
  if ((minuteurMessage -= dt) <= 0) elMessage.style.opacity = 0;
  ajusterTaille();
  majEau(camera, maintenant / 1000);
  renderer.render(scene, camera);
});

// Chrono sous la vitesse : tour en cours, meilleur tour de la session
function majChrono() {
  const C = circuit.course;
  // Temps du tour en grand (Hugues, 19 nov.), et en dessous : tour, dernier et meilleur tour
  let grand = '', petit = [];
  if (bataille.etat || loupJeu.etat || policeJeu.etat) {
    const E = bataille.etat || loupJeu.etat || policeJeu.etat;
    if (!E.lance) petit.push(bataille.etat ? 'Sur la grille…' : policeJeu.etat ? (E.policiers.has(moi()) ? 'Départ police dans quelques secondes…' : 'Fuis ! Les policiers démarrent bientôt…') : 'Le mistigri compte jusqu’à 5…');
    else {
      grand = minutes((E.fin - performance.now()) / 1000);
      petit.push(bataille.etat ? (E.elimine ? 'Éliminé' : 'Le dernier en vie gagne')
        : policeJeu.etat ? (E.policiers.has(moi()) ? '🚔 Policier · attrape les voleurs !' : '🏃 Voleur · fuis les sirènes !')
        : (E.chat === moi() ? 'Tu as le mistigri !' : 'Fuis le mistigri !'));
    }
  } else if (chasse.etat) {
    if (!chasse.etat.lance) petit.push('Sur la grille…');
    else { grand = `${chasse.compte} / ${chasse.etat.but}`; petit.push('Portails franchis'); }
  } else if (C && !C.lance) petit.push('Sur la grille…');
  else if (C && C.fini == null) { grand = formatTemps(circuit.tempsTour); petit.push(`Tour ${C.tour}/${C.tours} · course ${formatTemps(C.temps)}`); }
  else if (circuit.enTour) { grand = formatTemps(circuit.tempsTour); petit.push('Tour en cours'); }
  else petit.push("Passez sous l'arche pour lancer le chrono");
  if (circuit.dernierTour != null) petit.push(`dernier ${formatTemps(circuit.dernierTour)}`);
  if (circuit.meilleurTour != null) petit.push(`meilleur ${formatTemps(circuit.meilleurTour)}`);
  const h = (grand ? `<div class="grand">${grand}</div>` : '') + `<div>${petit.join(' · ')}</div>`;
  if (elChrono.innerHTML !== h) elChrono.innerHTML = h;
}

// Taille de l'image : recalée si la fenêtre change (ou si la page s'est chargée cachée)
function ajusterTaille() {
  const t = renderer.getSize(new THREE.Vector2());
  if (t.x === innerWidth && t.y === innerHeight || !innerWidth || !innerHeight) return;
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', ajusterTaille);

// Pour les essais depuis la console (fonctionne aussi onglet caché) :
// jeu.simuler(3, { avant: true }) fait rouler 3 s puis dessine une image.
window.jeu = {
  kart, reseau, scene, camera, renderer, circuit, CIRCUIT, lancerCourse, lancerChasse, chasse, son, cadeaux, vie, fruits, traces, particules, minicarte, bataille, loupJeu, policeJeu, fantome, spectateur, basculerAbeille, tonte, basculerTonte, lancerBataille, lancerLoup, lancerPolice,
  // ent peut être une fonction (pilote automatique) appelée à chaque pas
  simuler(secondes, ent = {}) {
    const f = typeof ent === 'function' ? ent : () => ent;
    for (let t = 0; t < secondes; t += PAS) {
      const px = kart.x, pz = kart.z;
      kart.pas(PAS, f()); circuit.pas(PAS, px, pz, performance.now() + t * 1000); kart.majModele(PAS); majCamera(PAS);
      particules.maj(PAS, [{ x: kart.x, z: kart.z, cap: kart.cap, vx: kart.vx, vz: kart.vz, auSol: kart.auSol, sol: kart.sol, turbo: kart.turboT > 0, plouf: kart.plouf, atterrissage: kart.atterrissage }]);
    }
    majAnimaux(secondes, kart); majPortails(performance.now() / 1000, kart.portailsActifs !== false);
    circuit.majVisuel(0);
    minicarte.dernier = 0;
    minicarte.maj({ temps: performance.now() / 1000, kart, spectateur, reseau, circuit, chasse, bataille, loupJeu, fruits, vie, moi: moi() });
    ajusterTaille(); renderer.render(scene, camera);
    return { sol: kart.sol, x: +kart.x.toFixed(2), y: +kart.y.toFixed(2), z: +kart.z.toFixed(2), kmh: Math.round(kart.vitesse * 3.6), auSol: kart.auSol };
  },
};
