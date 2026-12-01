/* Vuelta de Google (oauth-drive.html). Lee el fragmento, lo borra de la URL y del historial,
   y se lo pasa a la pestaña que abrió la ventana por un BroadcastChannel del mismo origen.
   No usa window.opener: si la página de Google aplica Cross-Origin-Opener-Policy, el navegador
   corta la relación entre las dos ventanas y opener queda en null.
   El token no se guarda aquí. La pestaña que lo pidió comprueba que el state sea el suyo. */
(function () {
  'use strict';

  var msg = document.querySelector('[data-oauth-msg]');
  var closeBtn = document.querySelector('[data-oauth-close]');
  var raw = window.location.hash.slice(1) || window.location.search.slice(1);

  // Primero, sacar el token de la barra de direcciones y del historial.
  try { window.history.replaceState(null, '', window.location.pathname); } catch (e) { /* sin history */ }

  var p = new URLSearchParams(raw);
  var payload = {
    state: p.get('state') || '',
    access_token: p.get('access_token') || '',
    expires_in: p.get('expires_in') || '',
    scope: p.get('scope') || '',
    error: p.get('error') || ''
  };
  raw = '';

  function done(text) {
    msg.textContent = text;
    closeBtn.hidden = false;
    closeBtn.addEventListener('click', function () { window.close(); });
    // Una ventana abierta con window.open se puede cerrar desde su script.
    setTimeout(function () { window.close(); }, 400);
  }

  if (!payload.state || (!payload.access_token && !payload.error)) {
    done('Esta página solo sirve como vuelta de Google al conectar Drive. Puedes cerrarla.');
    return;
  }
  if (!('BroadcastChannel' in window)) {
    done('Tu navegador no tiene BroadcastChannel y no se puede terminar la conexión. Actualízalo e inténtalo de nuevo.');
    return;
  }

  var chan = new BroadcastChannel('sd-drive');
  chan.postMessage({ t: 'auth', from: 'oauth', payload: payload });
  payload.access_token = '';
  chan.close();

  done(payload.error === 'access_denied'
    ? 'No diste el permiso. Puedes cerrar esta ventana.'
    : 'Listo. Vuelve a la pestaña del curso; esta ventana se cierra sola.');
})();
