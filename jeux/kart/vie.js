// Points de vie (Hugues, 19 nov. 2026) : 5 au départ.
//  - On en perd un quand un ragondin nous mord (animaux.js) ou quand un autre kart nous percute fort (kart.js).
//  - On en regagne un en mangeant un fruit (fruits.js) : pommes, poires, framboises.
//  - À zéro : K.O., le kart reste arrêté 3 s, puis on repart avec 5 points de vie.
// Chacun compte les siens ; les autres joueurs les voient dans la liste des pilotes (message « pv »).

export const PV_MAX = 5;
const INVULNERABLE = 1.5;   // s sans perdre de nouveau point de vie après en avoir perdu un
const DUREE_KO = 3;         // s d'arrêt quand on tombe à zéro

export class Vie {
  constructor(kart, reseau) {
    this.kart = kart;
    this.reseau = reseau;
    this.pv = PV_MAX;
    this.invulnerable = 0;
    this.ko = 0;
    this.sons = [];       // bruitages à jouer (jeu.js) : 'aie', 'croque'
    this.annonces = [];   // messages pour l'interface
    this.el = document.getElementById('vie');
    this.affiche = '';
    this.flash = 0;
  }

  // Remis à 5 (départ d'une course, d'une course aux portails)
  reinitialiser() { this.pv = PV_MAX; this.ko = 0; this.invulnerable = 0; this.horsJeu = false; this.envoyer(); }

  maj(dt) {
    this.invulnerable = Math.max(0, this.invulnerable - dt);
    this.flash = Math.max(0, this.flash - dt);
    if (this.ko > 0 && (this.ko -= dt) <= 0) { this.ko = 0; this.pv = PV_MAX; this.annonces.push('Repartez !'); this.envoyer(); }
    const b = this.kart.blessure; this.kart.blessure = null;
    if (b && !this.ko && !this.invulnerable) this.perdre(b);
    this.afficher();
  }

  perdre(cause) {
    if (this.horsJeu) return;   // éliminé de la bataille : on ne compte plus
    this.pv = Math.max(0, this.pv - 1);
    this.invulnerable = INVULNERABLE; this.flash = 0.6;
    this.sons.push('aie');
    if (cause === 'choc' || cause === 'objet') this.annonces.push('Aïe ! −1 ❤');
    // Bataille de cœurs : à zéro on est éliminé (jeu.js) au lieu du K.O.
    if (!this.pv && this.surZero?.()) { this.horsJeu = true; this.envoyer(); return; }
    if (!this.pv) {
      this.ko = DUREE_KO;
      const k = this.kart; k.revenir(k.x, k.z, k.cap, DUREE_KO);   // arrêté sur place
      this.annonces.push('K.O. ! Repos 3 s');
    }
    this.envoyer();
  }

  peutManger() { return this.pv < PV_MAX && !this.ko && !this.horsJeu; }
  // Manger : +1, sauf si on est déjà au maximum (le fruit reste alors pour un autre)
  soigner() {
    if (this.pv >= PV_MAX || this.ko) return false;
    this.pv++;
    this.sons.push('croque'); this.annonces.push('Miam ! +1 ❤');
    this.envoyer();
    return true;
  }

  envoyer() { this.reseau.envoyer({ t: 'pv', pv: this.pv }); }

  afficher() {
    if (!this.el) return;
    // Petits cœurs en SVG en ligne : pleins rouges, vides au contour clair (lisibles sur téléphone)
    const coeur = plein => `<svg viewBox="0 0 24 24" width="1em" height="1em" style="vertical-align:-0.15em" aria-hidden="true"><path d="M12 21 C 5 15, 2 11, 2 7.5 C 2 4.5, 4.5 2.5, 7.2 2.5 C 9.2 2.5, 11 3.8, 12 5.6 C 13 3.8, 14.8 2.5, 16.8 2.5 C 19.5 2.5, 22 4.5, 22 7.5 C 22 11, 19 15, 12 21 Z" fill="${plein ? '#e8263a' : 'none'}" stroke="${plein ? '#e8263a' : '#ffffff59'}" stroke-width="2" stroke-linejoin="round"/></svg>`;
    const h = Array.from({ length: PV_MAX }, (_, i) => coeur(i < this.pv)).join('');
    const cle = h + (this.flash > 0) + (this.ko > 0);
    if (cle === this.affiche) return;
    this.affiche = cle;
    this.el.innerHTML = h;
    this.el.classList.toggle('touche', this.flash > 0);
    this.el.classList.toggle('ko', this.ko > 0);
  }
}
