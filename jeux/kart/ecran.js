// Téléphone : le jeu se joue en paysage (Hugues, 19 nov. 2026).
//  - Bouton « Plein écran » (dans les paramètres ⚙) : plein écran, et sur Android l'écran se bloque en paysage (un site ne peut verrouiller
//    l'orientation qu'en plein écran ; l'iPhone ne le permet pas du tout).
//  - Tenu en portrait sur écran tactile : un message propose de tourner le téléphone (ou de jouer quand même).
const pleinEcranPossible = () => !!(document.documentElement.requestFullscreen && document.fullscreenEnabled);

async function pleinEcranPaysage() {
  try {
    if (!document.fullscreenElement) await document.documentElement.requestFullscreen({ navigationUI: 'hide' });
    await screen.orientation?.lock?.('landscape');
  } catch {}   // refusé (iPhone, réglage du navigateur) : on reste comme on est
}

export function installerEcran() {
  const bouton = document.getElementById('b-plein-ecran'), voile = document.getElementById('tourner');
  const boutonVoile = document.getElementById('b-tourner-plein'), passer = document.getElementById('b-tourner-passer');
  const sugg = document.getElementById('sugg-plein-ecran'), bSuggPlein = document.getElementById('b-sugg-plein'), bSuggPasser = document.getElementById('b-sugg-passer');
  const possible = pleinEcranPossible();
  if (!possible) { bouton?.remove(); boutonVoile?.remove(); sugg?.remove(); }
  bouton?.addEventListener('click', e => {
    e.currentTarget.blur();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); else pleinEcranPaysage();
  });
  boutonVoile?.addEventListener('click', () => pleinEcranPaysage());
  bSuggPlein?.addEventListener('click', () => pleinEcranPaysage());

  let ignore = false, ignorePlein = false;
  try {
    ignore = sessionStorage.getItem('kart-portrait') === 'oui';
    ignorePlein = sessionStorage.getItem('kart-plein-ignore') === 'oui';
  } catch {}
  passer.addEventListener('click', () => { ignore = true; try { sessionStorage.setItem('kart-portrait', 'oui'); } catch {} maj(); });
  bSuggPasser?.addEventListener('click', () => { ignorePlein = true; try { sessionStorage.setItem('kart-plein-ignore', 'oui'); } catch {} maj(); });
  const portrait = matchMedia('(orientation: portrait)');
  const maj = () => {
    const tactile = document.body.classList.contains('tactile');
    const voirVoile = !ignore && portrait.matches && tactile;
    voile.classList.toggle('visible', voirVoile);
    if (sugg) sugg.classList.toggle('visible', possible && tactile && !document.fullscreenElement && !voirVoile && !ignorePlein);
  };
  portrait.addEventListener('change', maj);
  addEventListener('touchstart', maj, { passive: true });   // l'écran devient « tactile » au premier toucher
  maj();
  document.addEventListener('fullscreenchange', () => {
    if (bouton) {
      const actif = !!document.fullscreenElement;
      bouton.textContent = actif ? '⛶ Quitter' : '⛶ Plein écran';
      bouton.classList.toggle('actif', actif);
    }
    maj();
  });
  // Panneau des paramètres (téléphone) : bouton ⚙ pour ouvrir, ✕ ou un toucher à côté pour fermer
  const ouvrir = v => document.body.classList.toggle('parametres', v);
  document.getElementById('b-parametres').addEventListener('click', e => { e.currentTarget.blur(); ouvrir(true); });
  document.getElementById('b-fermer-parametres').addEventListener('click', () => ouvrir(false));
  addEventListener('pointerdown', e => {
    if (document.body.classList.contains('parametres') && !e.target.closest('#parametres, #b-parametres')) ouvrir(false);
  });
}
