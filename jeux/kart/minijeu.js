// Mini-jeu : la course aux portails (Hugues, 19 nov. 2026).
// Tout le monde part de la grille du circuit ; le premier à franchir 6 portails différents (sur les 8) gagne.
// Chaque portail ne compte qu'une fois (kart.js), et pas celui dont on vient de ressortir : faire demi-tour
// pour y replonger aussitôt ne compte pas. Tomber à l'eau téléporte aussi, mais ne compte pas.
// (D'abord « le premier à dix portails » ; un même portail ne compte plus deux fois, Hugues, 19 nov.)
import { placeGrille } from './circuit.js';

export const BUT_PORTAILS = 6;

export class ChassePortails {
  constructor(kart) {
    this.kart = kart;
    this.etat = null;        // { depart, but, scores: Map id -> n, lance, decompte }
    this.compte = 0;         // nos portails depuis le départ
    this.message = null;     // message ponctuel pour l'interface
    this.surPortail = null;  // rappel : un portail de plus (nouveau compte)
  }

  preparer(depart, rang, participants, but = BUT_PORTAILS) {
    const p = placeGrille(rang), k = this.kart;
    k.reinitialiser(p.x, p.z, p.cap); k.gel = 0;
    k.dernierSur = { ...p };
    this.etat = { depart, but, scores: new Map(participants.map(id => [id, 0])), lance: false, decompte: null };
    this.compte = 0;
  }
  finir() { this.etat = null; }
  // Commandes bloquées pendant le décompte
  bloque() { return !!this.etat && !this.etat.lance; }

  maj(maintenant) {
    const E = this.etat, k = this.kart;
    if (!E) return;
    if (!E.lance) {
      const reste = Math.ceil((E.depart - maintenant) / 1000);
      if (reste !== E.decompte && reste > 0 && reste <= 3) { E.decompte = reste; this.message = String(reste); }
      if (maintenant >= E.depart) {
        E.lance = true; this.message = 'Partez !';
        k.portailsFranchis = 0; k.sortiDe = null; k.portailsVus = new Set();
      }
      return;
    }
    while (this.compte < (k.portailsFranchis || 0) && this.compte < E.but) {
      this.compte++;
      this.message = this.compte >= E.but ? `${E.but} portails !` : `Portail ${this.compte} / ${E.but}`;
      this.surPortail?.(this.compte);
    }
  }

  // Classement : le plus de portails d'abord
  classement() { return [...this.etat.scores.entries()].sort(([, a], [, b]) => b - a); }
}
