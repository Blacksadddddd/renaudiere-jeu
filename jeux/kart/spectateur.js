// Mode spectateur « abeille » (idée de Hugues, 20 nov. 2026) : on survole le domaine en abeille, avec une
// petite abeille à l'écran qui penche dans les virages ; musique : le Printemps de Vivaldi (son.js).
// Commandes : avancer / reculer / tourner comme le kart ; Déraper (Espace) pour monter, sinon on redescend
// doucement jusqu'à 2,5 m du sol. Le kart reste garé là où on l'a quitté.
// Les éliminés de la bataille de cœurs passent en abeille d'office.
import { altitude } from './monde.js';
import { abeille } from './animaux.js';

const D = window.RENAUDIERE;

export class Spectateur {
  constructor(scene, ombres) {
    const f = abeille(ombres);
    this.modele = f.g; this.ailes = f.ailes;
    this.modele.scale.setScalar(0.7); this.modele.visible = false;
    scene.add(this.modele);
    this.actif = false; this.x = 0; this.y = 0; this.z = 0; this.cap = 0; this.v = 0; this.penche = 0;
  }
  entrer(k) {
    this.actif = true; this.x = k.x; this.z = k.z; this.y = altitude(k.x, k.z) + 4; this.cap = k.cap; this.v = 0;
    this.modele.visible = true;
  }
  sortir() { this.actif = false; this.modele.visible = false; }

  pas(dt, ent, temps) {
    const tourne = ent.direction ?? (ent.gauche ? 1 : ent.droite ? -1 : 0);
    this.cap += tourne * 1.8 * dt;
    const voulu = ent.avant ? 13 * (ent.gaz ?? 1) : ent.arriere ? -5 : 0;
    this.v += (voulu - this.v) * Math.min(1, dt * 2.5);
    this.x += Math.sin(this.cap) * this.v * dt; this.z += Math.cos(this.cap) * this.v * dt;
    // Rester sur la carte
    const T = D.terrain;
    this.x = Math.max(T.ouest + 5, Math.min(T.est - 5, this.x)); this.z = Math.max(T.nord + 5, Math.min(T.sud - 5, this.z));
    const sol = altitude(this.x, this.z);
    this.y += (ent.derapage ? 5 : -1.5) * dt;
    this.y = Math.max(sol + 2.5, Math.min(sol + 80, this.y));
    this.penche += (-tourne * 0.5 - this.penche) * Math.min(1, dt * 5);
    const m = this.modele;
    m.position.set(this.x, this.y + Math.sin(temps * 2.2) * 0.12, this.z);
    m.rotation.set(-this.v * 0.015, this.cap, this.penche, 'YXZ');
    for (const p of this.ailes) p.rotation.z = p.userData.cote * Math.sin(temps * 60) * 0.7;
  }
}
