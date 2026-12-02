// Mini-carte / radar du domaine (Hugues, 20 nov. 2026).
// Le fond du parc (herbe, bois, étangs, allées, routes, bâtiments, tracé du circuit) est dessiné UNE seule
// fois sur un canvas hors écran. À chaque image (bridé à ~20 Hz), on ne redessine que les joueurs, la
// prochaine porte, les portails et les fruits utiles — coût négligeable même sur téléphone.
// Clic sur la carte : bascule entre « vue entière » et « radar centré sur le kart ». Touche M : masquer/afficher.
import { CIRCUIT } from './circuit.js';
import { portails } from './portails.js';

const D = window.RENAUDIERE;
const TAILLE = 260;                  // résolution interne du canvas (px)
const RAYON_RADAR = 125;             // m visibles autour du kart en mode radar
// Cadre de la vue entière : couvre le parc, les étangs, la grange nord et le village proche
const CADRE = { cx: 0, cz: 15, demi: 255 };

export class MiniCarte {
  constructor() {
    this.el = document.createElement('canvas');
    this.el.id = 'minicarte';
    this.el.width = this.el.height = TAILLE;
    this.el.title = 'Clic : radar / carte entière · Touche N : masquer';
    document.body.append(this.el);
    this.ctx = this.el.getContext('2d');
    this.mode = 'radar';             // 'radar' (centré sur le kart, nord en haut) ou 'carte' (domaine entier)
    this.visible = true;
    this.dernier = 0;
    this.el.addEventListener('click', () => {
      this.mode = this.mode === 'radar' ? 'carte' : 'radar';
      this.dernier = 0;
    });
    this.fond = null;
  }

  basculer() {
    this.visible = !this.visible;
    this.el.classList.toggle('cache', !this.visible);
  }

  // Pré-rendu haute résolution (520×520) du domaine entier, réutilisé en mode carte et en mode radar
  preparerFond() {
    const N = 520;
    const c = document.createElement('canvas'); c.width = c.height = N;
    const g = c.getContext('2d');
    const px = x => ((x - (CADRE.cx - CADRE.demi)) / (CADRE.demi * 2)) * N;
    const pz = z => ((z - (CADRE.cz - CADRE.demi)) / (CADRE.demi * 2)) * N;
    const echelle = N / (CADRE.demi * 2);

    g.fillStyle = '#2b422d';
    g.fillRect(0, 0, N, N);

    const poly = (pts, style) => {
      if (!pts || pts.length < 3) return;
      g.fillStyle = style;
      g.beginPath();
      pts.forEach(([x, z], i) => i ? g.lineTo(px(x), pz(z)) : g.moveTo(px(x), pz(z)));
      g.closePath(); g.fill();
    };
    const ligne = (pts, largeur, style) => {
      if (!pts || pts.length < 2) return;
      g.strokeStyle = style;
      g.lineWidth = Math.max(1.5, largeur * echelle);
      g.lineCap = 'round'; g.lineJoin = 'round';
      g.beginPath();
      pts.forEach(([x, z], i) => i ? g.lineTo(px(x), pz(z)) : g.moveTo(px(x), pz(z)));
      g.stroke();
    };

    // Bois
    for (const b of D.bois || []) poly(b, '#1d3020');
    // Cours et allées en gravier
    for (const cr of D.cours || D.graviers || []) poly(cr.contour || cr, '#bfb49b');
    for (const al of D.allees || []) ligne(al.points, al.largeur || 3, '#bfb49b');
    // Routes goudronnées
    for (const r of D.routes || []) ligne(r.points, Array.isArray(r.largeurs) ? r.largeurs[0] : (r.largeur || 4), '#595e66');
    // Eau (étangs, douve, piscine)
    for (const e of D.eaux || []) {
      if (e.nom?.startsWith('Eau (')) continue;
      poly(e.contour, e.nom === 'Piscine' ? '#48c8e8' : '#357491');
    }
    // Bâtiments (le château ressort un peu plus clair)
    for (const b of D.batiments || []) {
      const chateau = /ch[aâ]teau/i.test(b.nom || '');
      poly(b.contour, chateau ? '#f3e5c8' : '#b8aa94');
    }
    // Tracé du circuit en pointillés discrets
    if (CIRCUIT.portes?.length) {
      g.save();
      g.strokeStyle = 'rgba(255, 255, 255, 0.28)';
      g.lineWidth = 1.6;
      g.setLineDash([4, 4]);
      g.beginPath();
      CIRCUIT.portes.forEach(([x, z], i) => i ? g.lineTo(px(x), pz(z)) : g.moveTo(px(x), pz(z)));
      g.closePath(); g.stroke();
      g.restore();
    }
    return c;
  }

  // etat : { temps, kart, spectateur, reseau, circuit, chasse, bataille, loupJeu, fruits, vie, moi }
  maj(etat) {
    if (!this.visible || document.body.classList.contains('tactile')) return;
    if (etat.temps - this.dernier < 0.05) return;   // ~20 Hz max
    this.dernier = etat.temps;
    if (!this.fond) this.fond = this.preparerFond();

    const g = this.ctx, S = TAILLE, demiS = S / 2;
    const { kart, spectateur, reseau, circuit, chasse, bataille, loupJeu, policeJeu, fruits, vie, moi } = etat;
    const posMoi = spectateur.actif ? { x: spectateur.x, z: spectateur.z, cap: spectateur.cap } : { x: kart.x, z: kart.z, cap: kart.cap };
    const cx = this.mode === 'radar' ? posMoi.x : CADRE.cx;
    const cz = this.mode === 'radar' ? posMoi.z : CADRE.cz;
    const demi = this.mode === 'radar' ? RAYON_RADAR : CADRE.demi;
    const toX = x => demiS + ((x - cx) / demi) * demiS;
    const toZ = z => demiS + ((z - cz) / demi) * demiS;

    g.clearRect(0, 0, S, S);
    g.save();
    // Découpe ronde en mode radar, carrée arrondie en mode carte
    g.beginPath();
    if (this.mode === 'radar') g.arc(demiS, demiS, demiS - 1, 0, Math.PI * 2);
    else g.roundRect(1, 1, S - 2, S - 2, 12);
    g.clip();

    // Fond pré-rendu recadré
    g.fillStyle = '#1b2b1e';
    g.fillRect(0, 0, S, S);
    const F = this.fond.width;
    const sx = ((cx - demi) - (CADRE.cx - CADRE.demi)) / (CADRE.demi * 2) * F;
    const sy = ((cz - demi) - (CADRE.cz - CADRE.demi)) / (CADRE.demi * 2) * F;
    const sw = (demi / CADRE.demi) * F;
    g.drawImage(this.fond, sx, sy, sw, sw, 0, 0, S, S);

    // Fruits visibles (utiles quand on est blessé ou en bataille de cœurs)
    if (bataille.etat || vie.pv < 5) {
      for (const f of fruits.liste) {
        if (!f.g.visible) continue;
        const x = toX(f.x), y = toZ(f.z);
        if (x < 0 || x > S || y < 0 || y > S) continue;
        g.fillStyle = f.sorte === 'poire' ? '#d4e157' : '#ff4d6d';
        g.beginPath(); g.arc(x, y, 2.3, 0, Math.PI * 2); g.fill();
      }
    }

    // Portails (violets quand actifs ; plus vifs en course aux portails)
    if (kart.portailsActifs || chasse.etat) {
      for (const p of portails) {
        if (!kart.portailsActifs && p.batiment) continue;
        const vu = chasse.etat && kart.portailsVus?.has(p);
        const x = toX(p.x), y = toZ(p.z);
        if (x < -4 || x > S + 4 || y < -4 || y > S + 4) continue;
        g.fillStyle = vu ? 'rgba(180,180,200,0.45)' : '#c084fc';
        g.beginPath(); g.arc(x, y, chasse.etat && !vu ? 4.2 : 3, 0, Math.PI * 2); g.fill();
        if (chasse.etat && !vu) { g.strokeStyle = '#fff'; g.lineWidth = 1.2; g.stroke(); }
      }
    }

    // Prochaine porte du circuit (point jaune pulsant)
    if (circuit.enTour && !bataille.etat && !loupJeu.etat && !chasse.etat && !policeJeu?.etat) {
      const pt = CIRCUIT.portes[circuit.porte];
      if (pt) {
        const pulse = 5 + Math.sin(etat.temps * 8) * 1.5;
        this.marqueurBord(g, toX(pt[0]), toZ(pt[1]), S, '#ffd21f', pulse);
      }
    }

    // Autres joueurs (clignotement rouge sur le mistigri, bleu/rouge sur les policiers, et flèche au bord si hors champ)
    const idChat = loupJeu.etat?.chat;
    const polE = policeJeu?.etat;
    const rougeCligno = Math.sin(etat.temps * 12) > 0 ? '#ff2020' : '#8a0000';
    const gyroCligno = Math.floor(etat.temps * 7) % 2 === 0 ? '#2277ff' : '#ff2233';
    for (const [id, a] of reseau.autres) {
      if (!a.obstacle.actif) continue;
      const col = '#' + (a.couleur ?? 0xffffff).toString(16).padStart(6, '0');
      const estChat = idChat != null && id === idChat;
      const estPol = polE?.policiers.has(id), estVol = polE?.voleurs.has(id);
      const x = toX(a.obstacle.x), y = toZ(a.obstacle.z);
      if (estChat) this.marqueurBord(g, x, y, S, rougeCligno, 6, '#ff9999');
      else if (estPol) this.marqueurBord(g, x, y, S, gyroCligno, 5.5, '#fff');
      else if (estVol) this.marqueurBord(g, x, y, S, '#ffb703', 5, '#111');
      else this.marqueurBord(g, x, y, S, col, 4.5, '#fff');
    }

    // Notre kart (flèche triangulaire orientée selon le cap)
    const mx = toX(posMoi.x), my = toZ(posMoi.z);
    const maCouleur = '#' + (reseau.couleur ?? 0xd23a2a).toString(16).padStart(6, '0');
    const moiChat = idChat != null && idChat === moi;
    const moiPol = polE?.policiers.has(moi);
    g.save();
    g.translate(mx, my);
    // cap = 0 vers +z (sud = bas sur la carte) ; cap = +PI/2 vers +x (est = droite)
    g.rotate(-posMoi.cap + Math.PI);
    g.fillStyle = moiChat ? rougeCligno : moiPol ? gyroCligno : maCouleur;
    g.strokeStyle = '#fff'; g.lineWidth = 2;
    g.beginPath();
    g.moveTo(0, -8); g.lineTo(6, 6); g.lineTo(0, 3); g.lineTo(-6, 6);
    g.closePath(); g.fill(); g.stroke();
    g.restore();

    // Repère Nord discret en haut + libellé du mode en bas
    g.fillStyle = 'rgba(255,255,255,0.75)';
    g.font = 'bold 11px system-ui, sans-serif';
    g.textAlign = 'center';
    g.fillText('N', demiS, 13);
    g.font = '10px system-ui, sans-serif';
    g.fillStyle = 'rgba(255,255,255,0.65)';
    g.fillText(this.mode === 'radar' ? 'Radar' : 'Parc', demiS, S - 6);

    g.restore();
    // Bordure nette
    g.strokeStyle = 'rgba(255,255,255,0.45)';
    g.lineWidth = 2;
    g.beginPath();
    if (this.mode === 'radar') g.arc(demiS, demiS, demiS - 1, 0, Math.PI * 2);
    else g.roundRect(1, 1, S - 2, S - 2, 12);
    g.stroke();
  }

  // Dessine un point dans le radar, ou le colle sur le bord dans la bonne direction s'il est hors champ
  marqueurBord(g, x, y, S, couleur, rayon, bord = '#fff') {
    const demi = S / 2, marge = 9;
    let dx = x - demi, dy = y - demi;
    const lim = this.mode === 'radar' ? demi - marge : demi - marge;
    const hors = this.mode === 'radar'
      ? Math.hypot(dx, dy) > lim
      : Math.abs(dx) > lim || Math.abs(dy) > lim;
    if (hors) {
      if (this.mode === 'radar') {
        const d = Math.hypot(dx, dy) || 1;
        x = demi + (dx / d) * lim; y = demi + (dy / d) * lim;
      } else {
        const s = Math.min(lim / (Math.abs(dx) || 1), lim / (Math.abs(dy) || 1));
        x = demi + dx * s; y = demi + dy * s;
      }
      g.fillStyle = couleur; g.strokeStyle = bord; g.lineWidth = 1.5;
      g.beginPath(); g.arc(x, y, rayon * 0.85, 0, Math.PI * 2); g.fill(); g.stroke();
      return;
    }
    g.fillStyle = couleur; g.strokeStyle = bord; g.lineWidth = 1.5;
    g.beginPath(); g.arc(x, y, rayon, 0, Math.PI * 2); g.fill(); g.stroke();
  }
}
