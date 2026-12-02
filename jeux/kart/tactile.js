// Commandes tactiles (téléphone, tablette). Deux formules, au choix dans Paramètres (gardé sur l'appareil) :
//  - « boutons » (par défaut, Hugues 21 nov.) : ◀ ▶ sous le pouce gauche ; accélérer et frein sous le pouce droit.
//    Le frein freine ; arrêté, il fait reculer ; maintenu en virage rapide, il fait déraper.
//    On peut glisser le pouce d'un bouton à l'autre (◀ ↔ ▶, frein ↔ accélérer) sans le lever.
//  - « joystick » : le joystick apparaît là où le pouce se pose (haut = accélérer, bas = freiner puis reculer,
//    gauche/droite = tourner) et un bouton « Déraper » à droite.
export const tactile = { actif: false, mode: 'boutons', x: 0, y: 0, derapage: false, gauche: false, droite: false, accel: false, frein: false };

const RAYON = 55; // px : course du joystick
const DERAPAGE_DES = 4; // m/s (~15 km/h) : au-dessus, frein + virage = dérapage

export function installerTactile() {
  const zone = document.getElementById('zone-joystick'), base = document.getElementById('joystick');
  const manche = document.getElementById('manche'), bouton = document.getElementById('b-deraper');
  const activer = () => { if (!tactile.actif) { tactile.actif = true; document.body.classList.add('tactile'); } };
  if (matchMedia('(pointer: coarse)').matches) activer();
  addEventListener('touchstart', activer, { passive: true });

  // Formule choisie
  try { if (localStorage.getItem('kart-commandes') === 'joystick') tactile.mode = 'joystick'; } catch {}
  const elMode = document.getElementById('b-commandes');
  const majMode = () => {
    document.body.classList.toggle('cmd-joystick', tactile.mode === 'joystick');
    if (elMode) elMode.textContent = tactile.mode === 'joystick' ? '🕹 Commandes : joystick' : '🕹 Commandes : boutons';
  };
  elMode?.addEventListener('click', e => {
    tactile.mode = tactile.mode === 'joystick' ? 'boutons' : 'joystick';
    try { localStorage.setItem('kart-commandes', tactile.mode); } catch {}
    majMode(); e.currentTarget.blur();
  });
  majMode();

  // --- Joystick ---
  let doigt = null, cx = 0, cy = 0;
  const placer = (dx, dy) => {
    const d = Math.hypot(dx, dy), k = d > RAYON ? RAYON / d : 1;
    dx *= k; dy *= k;
    manche.style.transform = `translate(${dx}px, ${dy}px)`;
    tactile.x = dx / RAYON; tactile.y = -dy / RAYON;
  };
  zone.addEventListener('pointerdown', e => {
    if (doigt !== null) return;
    doigt = e.pointerId; try { zone.setPointerCapture(e.pointerId); } catch {}
    document.getElementById('indice')?.remove(); // l'indice disparaît après le premier essai
    cx = e.clientX; cy = e.clientY;
    base.style.left = cx + 'px'; base.style.top = cy + 'px'; base.classList.add('tenu');
    placer(0, 0);
  });
  zone.addEventListener('pointermove', e => { if (e.pointerId === doigt) placer(e.clientX - cx, e.clientY - cy); });
  const lacher = e => {
    if (e.pointerId !== doigt) return;
    doigt = null; base.classList.remove('tenu'); placer(0, 0);
  };
  zone.addEventListener('pointerup', lacher);
  zone.addEventListener('pointercancel', lacher);

  bouton.addEventListener('pointerdown', e => { tactile.derapage = true; try { bouton.setPointerCapture(e.pointerId); } catch {} bouton.classList.add('appuye'); });
  const relacher = () => { tactile.derapage = false; bouton.classList.remove('appuye'); };
  bouton.addEventListener('pointerup', relacher);
  bouton.addEventListener('pointercancel', relacher);

  // --- Boutons : deux paires ; chaque doigt appuie sur le bouton de la paire le plus proche de lui ---
  const paire = (idZone, [cleA, idA], [cleB, idB]) => {
    const z = document.getElementById(idZone), a = document.getElementById(idA), b = document.getElementById(idB);
    const doigts = new Map(); // pointerId -> 'a' | 'b'
    const maj = () => {
      const va = [...doigts.values()];
      tactile[cleA] = va.includes('a'); tactile[cleB] = va.includes('b');
      a.classList.toggle('appuye', tactile[cleA]); b.classList.toggle('appuye', tactile[cleB]);
    };
    const choisir = e => {
      const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      const da = Math.hypot(e.clientX - (ra.left + ra.width / 2), e.clientY - (ra.top + ra.height / 2));
      const db = Math.hypot(e.clientX - (rb.left + rb.width / 2), e.clientY - (rb.top + rb.height / 2));
      return da <= db ? 'a' : 'b';
    };
    z.addEventListener('pointerdown', e => { e.preventDefault(); try { z.setPointerCapture(e.pointerId); } catch {} doigts.set(e.pointerId, choisir(e)); maj(); });
    z.addEventListener('pointermove', e => { if (doigts.has(e.pointerId)) { doigts.set(e.pointerId, choisir(e)); maj(); } });
    const fin = e => { doigts.delete(e.pointerId); maj(); };
    z.addEventListener('pointerup', fin);
    z.addEventListener('pointercancel', fin);
    addEventListener('blur', () => { doigts.clear(); maj(); });
  };
  paire('zone-direction', ['gauche', 'b-gauche'], ['droite', 'b-droite']);
  paire('zone-pedales', ['frein', 'b-frein'], ['accel', 'b-accel']);

  addEventListener('contextmenu', e => { if (tactile.actif) e.preventDefault(); }); // pas de menu sur appui long
  // iOS Safari : bloquer le zoom par pincement ou double-tap (empêche la page de rester zoomée sur un coin)
  for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) addEventListener(ev, e => e.preventDefault(), { passive: false });
  let dernierTap = 0;
  addEventListener('touchend', e => {
    if (e.target.closest('input, select')) return;
    const t = Date.now();
    if (t - dernierTap < 300) e.preventDefault();
    dernierTap = t;
  }, { passive: false });
}

// Traduit les commandes tactiles pour le kart (null si personne ne touche l'écran).
// vitesse : vitesse du kart vers l'avant (m/s), pour savoir si le frein doit déraper ou freiner.
export function commandesTactiles(vitesse = 0) {
  if (!tactile.actif) return null;
  if (tactile.mode === 'boutons') {
    const { gauche, droite, accel, frein } = tactile;
    if (!gauche && !droite && !accel && !frein) return null;
    const tourne = gauche !== droite, derapage = frein && tourne && vitesse > DERAPAGE_DES;
    return { avant: accel, arriere: frein && !derapage, gauche, droite, derapage };
  }
  const { x, y, derapage } = tactile;
  if (Math.abs(x) < 0.08 && Math.abs(y) < 0.08 && !derapage) return null;
  const morte = (v, s) => Math.abs(v) < s ? 0 : Math.sign(v) * (Math.abs(v) - s) / (1 - s);
  const dir = morte(x, 0.1);
  return {
    avant: y > 0.2,
    gaz: Math.min(1, Math.max(0.3, (y - 0.1) / 0.7)),
    arriere: y < -0.35,
    direction: -Math.sign(dir) * Math.abs(dir) ** 1.3, // gauche = +1 dans la physique
    derapage,
  };
}
