// Messagerie entre joueurs (Hugues, 19 nov. 2026) : Entrée ouvre la ligne de saisie, Entrée envoie, Échap annule.
// Sur téléphone, le bouton 💬 ouvre la saisie. Les messages s'affichent en bas à gauche et s'effacent au bout de 12 s.
// Le serveur relaie le texte à tout le monde (140 caractères au plus). Messages en gros caractères et petit
// « ding » à chaque message reçu (Hugues, 19 nov. soir).
import { bruit } from './son.js';

const DUREE = 12000, MAX = 6;

export function installerMessagerie(reseau) {
  const style = document.createElement('style');
  style.textContent = `
    #chat { position: fixed; left: 16px; bottom: 120px; width: min(560px, calc(100vw - 32px)); z-index: 4; pointer-events: none; font: 20px system-ui, sans-serif; }
    #chat-liste div { margin-top: 6px; padding: 6px 12px; border-radius: 8px; background: #000b; line-height: 1.3; color: #fff; width: fit-content; max-width: 100%;
      overflow-wrap: anywhere; transition: opacity .6s; }
    #chat-liste b { margin-right: 6px; }
    #chat-saisie { display: none; margin-top: 6px; width: 100%; box-sizing: border-box; font: inherit; padding: 6px 10px; border-radius: 6px; border: 0; pointer-events: auto; }
    #chat.ouvert #chat-saisie { display: block; }
    #b-chat { display: none; position: fixed; right: 140px; bottom: 44px; width: 56px; height: 56px; border-radius: 50%; border: 2px solid #ffffff88;
      background: #00000055; font-size: 24px; z-index: 2; }
    body.tactile #b-chat { display: block; }
    body.tactile #chat { bottom: 170px; left: 8px; font-size: 14px; }`;
  document.head.append(style);
  const boite = document.createElement('div'); boite.id = 'chat';
  boite.innerHTML = '<div id="chat-liste"></div><input id="chat-saisie" maxlength="140" placeholder="Message aux autres joueurs (Entrée pour envoyer)" autocomplete="off">';
  const bouton = document.createElement('button'); bouton.id = 'b-chat'; bouton.textContent = '💬'; bouton.title = 'Écrire aux autres joueurs';
  document.body.append(boite, bouton);
  const liste = boite.querySelector('#chat-liste'), saisie = boite.querySelector('#chat-saisie');

  const ouvrir = () => { boite.classList.add('ouvert'); saisie.focus(); };
  const fermer = () => { boite.classList.remove('ouvert'); saisie.value = ''; saisie.blur(); };
  addEventListener('keydown', e => {
    if (e.target === saisie) {
      if (e.key === 'Enter') {
        const texte = saisie.value.trim();
        if (texte) {
          if (reseau.connecte) reseau.envoyer({ t: 'chat', texte });
          else afficher('', 'Hors ligne : message non envoyé');
        }
        fermer();
      } else if (e.key === 'Escape') fermer();
      e.stopPropagation();   // on écrit : le kart ne bouge pas
      return;
    }
    if (e.key === 'Enter' && e.target.tagName !== 'INPUT') { e.preventDefault(); ouvrir(); }
  }, true);
  bouton.addEventListener('click', e => { e.currentTarget.blur(); ouvrir(); });

  function afficher(nom, texte, couleur) {
    // Juste au-dessus de la vitesse et du chrono, qui grandit pendant un tour (sur ordinateur)
    const hud = document.getElementById('hud');
    if (hud && !document.body.classList.contains('tactile')) boite.style.bottom = Math.max(120, innerHeight - hud.getBoundingClientRect().top + 12) + 'px';
    const l = document.createElement('div');
    if (nom) { const b = document.createElement('b'); b.textContent = nom; if (couleur != null) b.style.color = '#' + couleur.toString(16).padStart(6, '0'); l.append(b); }
    l.append(document.createTextNode(texte));
    liste.append(l);
    while (liste.children.length > MAX) liste.firstChild.remove();
    setTimeout(() => { l.style.opacity = 0; setTimeout(() => l.remove(), 700); }, DUREE);
  }
  reseau.surChat = m => { afficher(m.nom, m.texte, reseau.couleurDe(m.id)); bruit('ding'); };
}
