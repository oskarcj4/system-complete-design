/* Copia del progreso en Google Drive, sin backend.

   Cómo funciona (la explicación completa, con sus debilidades, está en drive.html):
   - OAuth con el flujo implícito de Google en una ventana emergente. El canje de un code con PKCE no
     sirve aquí: para un cliente "Aplicación web", el endpoint de tokens responde
     {"error": "invalid_request", "error_description": "client_secret is missing."}, y una página
     estática no puede guardar un secreto.
   - La ventana vuelve a oauth-drive.html, que pasa el resultado por un BroadcastChannel del mismo
     origen (no por window.opener, que se corta si la página de Google usa COOP) y se cierra.
   - El access token vive solo en la memoria de esta pestaña: no toca localStorage ni sessionStorage.
     Se pierde al recargar o al navegar; dura una hora y no hay refresh token.
   - El alcance es drive.appdata: un archivo, progreso.json, en la carpeta oculta de la aplicación.
     La aplicación no ve el resto del Drive.
   - Sincronizar es unir, no sobrescribir: se baja la copia, se une con la local (lo terminado en
     cualquiera de los dos lados queda terminado) y se sube el resultado. Lo que llega de Drive se
     trata como entrada no confiable y se limpia antes de guardarlo.
   - Una pestaña con token guarda también lo que cambia en las demás pestañas (evento storage), y
     avisa por el BroadcastChannel que está guardando, para que las otras no pidan conectar.

   En localStorage solo queda sd-drive-v1: si conectaste alguna vez, el correo de la cuenta (para el
   login_hint) y la huella de lo último que se subió. Ningún token. */
(function () {
  'use strict';

  var SD = window.SD;
  if (!SD || SD.drive) return;

  var CLIENT_ID = '210697658592-bs6299p5v2213o35ol6i4c7i1h7uh1cq.apps.googleusercontent.com';
  var SCOPE = 'https://www.googleapis.com/auth/drive.appdata';
  // A quién se pide entrar en la lista de usuarios de prueba mientras la app esté en modo Testing.
  var ACCESS_EMAIL = 'oskarcermeno1@gmail.com';
  var AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth';
  var REVOKE_URL = 'https://oauth2.googleapis.com/revoke';
  var DRIVE = 'https://www.googleapis.com/drive/v3';
  var UPLOAD = 'https://www.googleapis.com/upload/drive/v3/files';
  var FILE_NAME = 'progreso.json';
  var META_KEY = 'sd-drive-v1';
  var COURSE_KEY = 'sd-course-v1';
  var PROJECTS_KEY = 'sd-projects-v1';
  var CHANNEL = 'sd-drive';
  var AUTH_TIMEOUT = 5 * 60 * 1000;
  var MAX_REMOTE = 2 * 1024 * 1024;

  var loc = window.location;
  var secureOrigin = loc.protocol === 'https:' ||
    (loc.protocol === 'http:' && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(loc.hostname));
  var available = !!(secureOrigin && window.BroadcastChannel && window.fetch && window.crypto && window.crypto.getRandomValues);
  var REDIRECT_URI = available ? new URL(SD.url('oauth-drive.html'), loc.href).href : '';

  /* ---------- Estado en memoria ---------- */

  var token = null;           // solo aquí, nunca en almacenamiento
  var expiresAt = 0;
  var expiryTimer = null;
  var pendingAuth = null;     // { state, resolve, reject, timer }
  var phase = 'idle';         // idle | auth | syncing | error
  var message = '';
  var holders = {};           // otras pestañas con token: id -> vence
  var tabId = randomHex(8);
  var chan = available ? new BroadcastChannel(CHANNEL) : null;

  function randomHex(bytes) {
    var a = new Uint8Array(bytes);
    try { window.crypto.getRandomValues(a); } catch (e) { for (var i = 0; i < bytes; i++) a[i] = Math.floor(Math.random() * 256); }
    return Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  }

  function readJSON(key) {
    try { var raw = window.localStorage.getItem(key); return raw ? JSON.parse(raw) : null; } catch (e) { return null; }
  }

  function writeJSON(key, value) {
    try { window.localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
  }

  function readMeta() {
    var m = readJSON(META_KEY);
    return m && typeof m === 'object' ? m : {};
  }

  function writeMeta(patch) {
    var m = readMeta();
    Object.keys(patch).forEach(function (k) { if (patch[k] === undefined) delete m[k]; else m[k] = patch[k]; });
    writeJSON(META_KEY, m);
    return m;
  }

  /* ---------- Limpiar y unir el progreso ---------- */

  var ID_RE = /^[a-z0-9][a-z0-9-]{0,47}$/i;

  function num(x) { return typeof x === 'number' && isFinite(x) && x > 0 ? x : 0; }
  function frac(x) { return typeof x === 'number' && isFinite(x) ? Math.min(1, Math.max(0, x)) : 0; }
  function str(x, max) { return typeof x === 'string' ? x.slice(0, max) : ''; }
  function minPos(a, b) { return a && b ? Math.min(a, b) : (a || b); }
  function keys2(a, b) {
    var seen = {};
    Object.keys(a || {}).concat(Object.keys(b || {})).forEach(function (k) { seen[k] = true; });
    return Object.keys(seen);
  }

  function cleanModule(m, resetAt) {
    if (!m || typeof m !== 'object') return null;
    var o = {};
    if (num(m.firstVisit)) o.firstVisit = m.firstVisit;
    if (num(m.lastVisit)) o.lastVisit = m.lastVisit;
    if (num(m.completedAt)) o.completedAt = m.completedAt;
    if (m.quiz && typeof m.quiz === 'object') {
      o.quiz = { best: frac(m.quiz.best), attempts: Math.floor(num(m.quiz.attempts)), last: frac(m.quiz.last) };
    }
    // Un reinicio en cualquier equipo borra lo anterior a él, también en la copia de Drive.
    var newest = Math.max(o.firstVisit || 0, o.lastVisit || 0, o.completedAt || 0);
    if (resetAt && newest < resetAt) return null;
    return Object.keys(o).length ? o : null;
  }

  function mergeModule(x, y) {
    if (!x) return y;
    if (!y) return x;
    var o = {};
    var fv = minPos(x.firstVisit || 0, y.firstVisit || 0); if (fv) o.firstVisit = fv;
    var lv = Math.max(x.lastVisit || 0, y.lastVisit || 0); if (lv) o.lastVisit = lv;
    var ca = minPos(x.completedAt || 0, y.completedAt || 0); if (ca) o.completedAt = ca;
    if (x.quiz || y.quiz) {
      var qx = x.quiz || { best: 0, attempts: 0, last: 0 }, qy = y.quiz || { best: 0, attempts: 0, last: 0 };
      var newer = (y.lastVisit || 0) > (x.lastVisit || 0) ? qy : qx;
      o.quiz = { best: Math.max(qx.best, qy.best), attempts: Math.max(qx.attempts, qy.attempts), last: newer.last };
    }
    return o;
  }

  function cleanLast(l, resetAt) {
    if (!l || typeof l !== 'object' || !ID_RE.test(String(l.id)) || !num(l.at)) return null;
    if (resetAt && l.at < resetAt) return null;
    // El enlace se rehace con los datos del curso: nunca se usa un href que llegó de afuera.
    var it = SD.courseItem ? SD.courseItem(l.id) : null;
    if (!it) return null;
    var o = { id: it.id, href: it.href, title: it.title, num: it.num, at: l.at };
    var sec = str(l.section, 80);
    if (sec && /^[a-z][\w-]*$/i.test(sec)) { o.section = sec; o.sectionTitle = str(l.sectionTitle, 160); }
    return o;
  }

  function isCourse(d) { return d && typeof d === 'object' && d.v === 1 && d.modules && typeof d.modules === 'object'; }

  function mergeCourse(a, b) {
    a = isCourse(a) ? a : { v: 1, modules: {} };
    b = isCourse(b) ? b : { v: 1, modules: {} };
    var resetAt = Math.max(num(a.resetAt), num(b.resetAt));
    var out = { v: 1, modules: {}, last: null };
    if (resetAt) out.resetAt = resetAt;
    keys2(a.modules, b.modules).sort().forEach(function (id) {
      if (!ID_RE.test(id)) return;
      var m = mergeModule(cleanModule(a.modules[id], resetAt), cleanModule(b.modules[id], resetAt));
      if (m) out.modules[id] = m;
    });
    var la = cleanLast(a.last, resetAt), lb = cleanLast(b.last, resetAt);
    out.last = la && lb ? (lb.at > la.at ? lb : la) : (la || lb);
    return out;
  }

  function cleanProject(p) {
    if (!p || typeof p !== 'object') return null;
    var o = { repo: '', checks: {}, total: Math.floor(num(p.total)), done: p.done === true };
    var repo = str(p.repo, 300);
    if (repo && SD.validRepo && SD.validRepo(repo)) o.repo = repo;
    else if (repo && !SD.validRepo && /^https:\/\/[^\s]+$/.test(repo)) o.repo = repo;
    if (p.checks && typeof p.checks === 'object') {
      Object.keys(p.checks).slice(0, 200).forEach(function (k) { if (k.length <= 120 && p.checks[k] === true) o.checks[k] = true; });
    }
    return o;
  }

  function mergeProjects(a, b) {
    a = a && typeof a === 'object' ? a : {};
    b = b && typeof b === 'object' ? b : {};
    var out = {};
    keys2(a, b).sort().forEach(function (id) {
      if (!ID_RE.test(id)) return;
      var x = cleanProject(a[id]), y = cleanProject(b[id]);
      if (!x && !y) return;
      x = x || { repo: '', checks: {}, total: 0, done: false };
      y = y || { repo: '', checks: {}, total: 0, done: false };
      var checks = {};
      keys2(x.checks, y.checks).sort().forEach(function (k) { checks[k] = true; });
      out[id] = { repo: x.repo || y.repo, checks: checks, total: Math.max(x.total, y.total), done: x.done || y.done };
    });
    return out;
  }

  /* JSON con las claves ordenadas: dos estados iguales dan el mismo texto. */
  function canon(v) {
    if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']';
    if (v && typeof v === 'object') {
      return '{' + Object.keys(v).sort().filter(function (k) { return v[k] !== undefined; })
        .map(function (k) { return JSON.stringify(k) + ':' + canon(v[k]); }).join(',') + '}';
    }
    return JSON.stringify(v === undefined ? null : v);
  }

  /* Huella de lo que importa (quizzes, terminados, comprobaciones). Las visitas no cuentan:
     cambian en cada página y no merecen un aviso de "sin guardar". */
  function digest(course, projects) {
    var c = isCourse(course) ? course : { modules: {} };
    var core = {};
    Object.keys(c.modules).forEach(function (id) {
      var m = c.modules[id] || {};
      if (m.completedAt || (m.quiz && m.quiz.best)) core[id] = [m.completedAt ? 1 : 0, m.quiz ? frac(m.quiz.best) : 0];
    });
    var p = {};
    Object.keys(projects || {}).forEach(function (id) {
      var e = projects[id] || {};
      p[id] = [Object.keys(e.checks || {}).sort().join('|'), e.done ? 1 : 0, e.repo || ''];
    });
    var s = canon({ c: core, p: p, r: num(c.resetAt) });
    var h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return ('0000000' + h.toString(16)).slice(-8);
  }

  function localCourse() { return readJSON(COURSE_KEY) || (SD.progress ? SD.progress.all() : null); }
  function localProjects() { return readJSON(PROJECTS_KEY) || {}; }
  function doneCount(c) {
    return Object.keys((c && c.modules) || {}).filter(function (id) { return c.modules[id] && c.modules[id].completedAt; }).length;
  }

  /* ---------- Drive ---------- */

  function DriveAuthError(msg) { this.name = 'DriveAuthError'; this.message = msg; }
  DriveAuthError.prototype = Object.create(Error.prototype);

  function api(t, url, opts) {
    opts = opts || {};
    var headers = { Authorization: 'Bearer ' + t };
    Object.keys(opts.headers || {}).forEach(function (k) { headers[k] = opts.headers[k]; });
    return fetch(url, { method: opts.method || 'GET', headers: headers, body: opts.body, cache: 'no-store', referrerPolicy: 'no-referrer' })
      .then(function (res) {
        if (res.status === 401) throw new DriveAuthError('Google ya no acepta el token (venció o lo revocaste).');
        if (!res.ok) {
          return res.text().catch(function () { return ''; }).then(function (txt) {
            var why = '', reason = '';
            try {
              var err = JSON.parse(txt).error;
              why = err.message || '';
              reason = (err.errors && err.errors[0] && err.errors[0].reason) || err.status || '';
            } catch (e) { why = txt.slice(0, 160); }
            // Un 403 de Drive puede ser cuatro cosas muy distintas; el campo reason dice cuál.
            var known = {
              storageQuotaExceeded: 'Tu Google Drive está lleno: el almacenamiento de tu cuenta (compartido con Gmail y Fotos) no tiene espacio, y Drive rechaza cualquier subida, aunque el archivo del curso pese unos KB. Libera espacio y vuelve a sincronizar.',
              insufficientPermissions: 'Google no le dio a esta pestaña el permiso para escribir en la carpeta de la app. Desconecta y vuelve a conectar marcando el permiso de Drive.',
              ACCESS_TOKEN_SCOPE_INSUFFICIENT: 'Google no le dio a esta pestaña el permiso para escribir en la carpeta de la app. Desconecta y vuelve a conectar marcando el permiso de Drive.',
              accessNotConfigured: 'La API de Google Drive no está habilitada en el proyecto de Google Cloud de este curso.',
              SERVICE_DISABLED: 'La API de Google Drive no está habilitada en el proyecto de Google Cloud de este curso.',
              userRateLimitExceeded: 'Google limitó las peticiones por un momento. Espera un minuto y vuelve a sincronizar.',
              rateLimitExceeded: 'Google limitó las peticiones por un momento. Espera un minuto y vuelve a sincronizar.'
            };
            if (known[reason]) throw new Error(known[reason] + ' (Drive ' + res.status + ', ' + reason + ')');
            throw new Error('Drive respondió ' + res.status + (reason ? ' (' + reason + ')' : '') + (why ? ': ' + why : '') + '.');
          });
        }
        return res;
      });
  }

  function listFiles(t) {
    var q = new URLSearchParams({
      spaces: 'appDataFolder',
      q: "name = '" + FILE_NAME + "' and trashed = false",
      fields: 'files(id, modifiedTime, size)',
      orderBy: 'modifiedTime desc',
      pageSize: '10'
    });
    return api(t, DRIVE + '/files?' + q).then(function (r) { return r.json(); }).then(function (d) { return d.files || []; });
  }

  function download(t, f) {
    if (Number(f.size) > MAX_REMOTE) return Promise.resolve(null);
    return api(t, DRIVE + '/files/' + encodeURIComponent(f.id) + '?alt=media').then(function (r) { return r.text(); })
      .then(function (txt) {
        if (txt.length > MAX_REMOTE) return null;
        try { var d = JSON.parse(txt); return d && typeof d === 'object' ? d : null; } catch (e) { return null; }
      });
  }

  function createFile(t, json) {
    var boundary = 'sd' + randomHex(12);
    var meta = { name: FILE_NAME, parents: ['appDataFolder'], mimeType: 'application/json' };
    var body = '--' + boundary + '\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + JSON.stringify(meta) + '\r\n' +
      '--' + boundary + '\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + json + '\r\n--' + boundary + '--';
    return api(t, UPLOAD + '?uploadType=multipart&fields=id,modifiedTime', {
      method: 'POST', headers: { 'Content-Type': 'multipart/related; boundary=' + boundary }, body: body
    }).then(function (r) { return r.json(); });
  }

  function updateFile(t, id, json) {
    return api(t, UPLOAD + '/' + encodeURIComponent(id) + '?uploadType=media&fields=id,modifiedTime', {
      method: 'PATCH', headers: { 'Content-Type': 'application/json; charset=UTF-8' }, body: json
    }).then(function (r) { return r.json(); });
  }

  function deleteFile(t, id) {
    return api(t, DRIVE + '/files/' + encodeURIComponent(id), { method: 'DELETE' });
  }

  function whoAmI(t) {
    return api(t, DRIVE + '/about?fields=user(emailAddress)').then(function (r) { return r.json(); })
      .then(function (d) { return (d && d.user && d.user.emailAddress) || ''; })
      .catch(function () { return ''; });
  }

  /* ---------- Sincronizar ---------- */

  var syncing = null, again = false, lastResult = null;

  function doSync(t) {
    return listFiles(t).then(function (files) {
      // Normalmente hay uno. Si dos subidas a la vez crearon dos, se unen todos y sobran los demás.
      return Promise.all(files.map(function (f) { return download(t, f); })).then(function (remotes) {
        var lc = localCourse(), lp = localProjects();
        var mc = mergeCourse(lc, null), mp = mergeProjects(lp, null);
        remotes.forEach(function (r) {
          if (!r) return;
          mc = mergeCourse(mc, r.course);
          mp = mergeProjects(mp, r.projects);
        });

        var pulled = Math.max(0, doneCount(mc) - doneCount(lc));
        var localChanged = false;
        if (canon(mc) !== canon(mergeCourse(lc, null)) && SD.progress) {
          SD.progress.importJSON(JSON.stringify(mc));
          localChanged = true;
        }
        if (canon(mp) !== canon(mergeProjects(lp, null))) {
          writeJSON(PROJECTS_KEY, mp);
          if (SD.projectState && SD.projectState.reload) SD.projectState.reload();
          try { window.dispatchEvent(new CustomEvent('sd:projects')); } catch (e) { /* sin CustomEvent */ }
          localChanged = true;
        }

        var main = files[0];
        var first = remotes[0];
        var same = first && files.length === 1 && canon(mc) === canon(mergeCourse(first.course, null)) &&
          canon(mp) === canon(mergeProjects(first.projects, null));
        var json = JSON.stringify({ v: 1, app: 'diseno-de-sistemas', savedAt: new Date().toISOString(), course: mc, projects: mp });
        var write = same ? Promise.resolve(main) : (main ? updateFile(t, main.id, json) : createFile(t, json));
        return write.then(function (f) {
          var extra = files.slice(1).map(function (x) { return deleteFile(t, x.id).catch(function () { return null; }); });
          return Promise.all(extra).then(function () {
            writeMeta({ lastSync: Date.now(), syncedDigest: digest(mc, mp), remoteModified: f && f.modifiedTime });
            return { pulled: pulled, pushed: !same, localChanged: localChanged, created: !main };
          });
        });
      });
    });
  }

  function sync() {
    if (!token) return Promise.resolve(null);
    if (syncing) { again = true; return syncing; }
    setPhase('syncing', '');
    var t = token;
    syncing = doSync(t).then(function (r) {
      lastResult = r;
      setPhase('idle', '');
      broadcast({ t: 'synced' });
      return r;
    }, function (err) {
      if (err instanceof DriveAuthError) {
        dropToken();
        setPhase('error', 'La conexión con Google venció. Vuelve a conectar para guardar lo que falta.');
      } else if (!navigator.onLine) {
        setPhase('error', 'Sin conexión. Se guarda cuando vuelva la red.');
      } else {
        setPhase('error', 'No se pudo guardar en Drive. ' + (err && err.message ? err.message : ''));
      }
      if (window.console) console.warn('[drive]', err);
      return null;
    }).then(function (r) {
      syncing = null;
      if (again && token) { again = false; return sync(); }
      again = false;
      return r;
    });
    return syncing;
  }

  var debounce = null;
  function scheduleSync() {
    if (!token) { emit(); return; }
    clearTimeout(debounce);
    debounce = setTimeout(function () { if (isPending()) sync(); else emit(); }, 2000);
  }

  function isPending() {
    var m = readMeta();
    return !!m.linked && digest(localCourse(), localProjects()) !== m.syncedDigest;
  }

  /* ---------- Token ---------- */

  function setToken(t, expiresIn) {
    token = t;
    var secs = Number(expiresIn) || 3600;
    // Un minuto de margen para no usar un token a punto de vencer.
    expiresAt = Date.now() + Math.max(60, secs - 60) * 1000;
    clearTimeout(expiryTimer);
    expiryTimer = setTimeout(function () {
      dropToken();
      setPhase('idle', 'La conexión de una hora venció. Lo que cambies se guarda al reconectar.');
    }, expiresAt - Date.now());
    broadcast({ t: 'holder', id: tabId, until: expiresAt });
  }

  function dropToken() {
    token = null;
    expiresAt = 0;
    clearTimeout(expiryTimer);
    broadcast({ t: 'gone', id: tabId });
  }

  function hasToken() {
    if (token && Date.now() >= expiresAt) dropToken();
    return !!token;
  }

  /* ---------- Conectar: una ventana de Google ---------- */

  /* Hay que llamarla directo desde un clic: si no, el navegador bloquea la ventana. */
  function connect() {
    if (!available) return Promise.reject(new Error('Google Drive solo funciona en el sitio publicado o en http://localhost.'));
    if (pendingAuth) return pendingAuth.promise;
    var state = randomHex(16);
    var meta = readMeta();
    var params = new URLSearchParams({
      client_id: CLIENT_ID,
      redirect_uri: REDIRECT_URI,
      response_type: 'token',
      scope: SCOPE,
      state: state,
      include_granted_scopes: 'false'
    });
    if (meta.email) params.set('login_hint', meta.email);
    var w = window.open(AUTH_URL + '?' + params.toString(), 'sd-drive-auth', 'popup,width=500,height=650');
    if (!w) {
      setPhase('error', 'El navegador bloqueó la ventana de Google. Permite ventanas emergentes para este sitio y vuelve a intentarlo.');
      return Promise.reject(new Error('popup-blocked'));
    }
    var auth = { state: state };
    auth.promise = new Promise(function (resolve, reject) { auth.resolve = resolve; auth.reject = reject; });
    auth.timer = setTimeout(function () { finishAuth(new Error('Se acabó el tiempo para conectar.')); }, AUTH_TIMEOUT);
    pendingAuth = auth;
    setPhase('auth', 'Esperando a Google en la otra ventana…');
    return auth.promise;
  }

  function cancel() {
    if (pendingAuth) finishAuth(new Error('cancelado'), true);
  }

  function finishAuth(err, quiet) {
    var a = pendingAuth;
    if (!a) return;
    pendingAuth = null;
    clearTimeout(a.timer);
    if (err) {
      setPhase(quiet ? 'idle' : 'error', quiet ? '' : err.message);
      a.reject(err);
    } else {
      a.resolve(true);
    }
  }

  function onAuthResult(p) {
    if (!pendingAuth || !p || p.state !== pendingAuth.state) return;   // no es nuestra: se ignora
    if (p.error) {
      var why = p.error === 'access_denied' ? 'No diste el permiso en Google. No se guardó nada.' : 'Google respondió ' + p.error + '.';
      finishAuth(new Error(why));
      return;
    }
    var granted = String(p.scope || '').split(' ');
    if (!p.access_token || granted.indexOf(SCOPE) < 0) {
      finishAuth(new Error('Google no dio permiso para la carpeta de la aplicación. Vuelve a conectar y deja marcada esa casilla.'));
      return;
    }
    setToken(p.access_token, p.expires_in);
    writeMeta({ linked: true });
    finishAuth(null);
    whoAmI(token).then(function (email) {
      if (email) writeMeta({ email: email });
      return sync();
    });
  }

  /* ---------- Desconectar y borrar ---------- */

  function revoke(t) {
    // El endpoint de revocación no tiene CORS: no-cors envía igual el POST, sin poder leer la respuesta.
    var body = new URLSearchParams({ token: t });
    return fetch(REVOKE_URL, { method: 'POST', mode: 'no-cors', body: body, referrerPolicy: 'no-referrer' }).catch(function () { return null; });
  }

  function disconnect() {
    var t = token;
    dropToken();
    try { window.localStorage.removeItem(META_KEY); } catch (e) { /* sin almacenamiento */ }
    broadcast({ t: 'unlinked' });
    setPhase('idle', 'Desconectado. La copia en Drive sigue ahí hasta que la borres; tu progreso local no cambió.');
    return t ? revoke(t) : Promise.resolve(null);
  }

  function deleteRemote() {
    if (!token) return Promise.reject(new Error('Conecta primero.'));
    var t = token;
    setPhase('syncing', 'Borrando la copia de Drive…');
    return listFiles(t).then(function (files) {
      return Promise.all(files.map(function (f) { return deleteFile(t, f.id); }));
    }).then(function () {
      return disconnect().then(function () {
        setPhase('idle', 'Borraste la copia de Drive y desconectaste la cuenta. Tu progreso local no cambió.');
      });
    }, function (err) {
      setPhase('error', 'No se pudo borrar la copia: ' + err.message);
      throw err;
    });
  }

  /* ---------- Pestañas ---------- */

  function broadcast(msg) {
    if (!chan) return;
    msg.from = tabId;
    try { chan.postMessage(msg); } catch (e) { /* canal cerrado */ }
  }

  function otherHolder() {
    var now = Date.now(), any = false;
    Object.keys(holders).forEach(function (id) { if (holders[id] > now) any = true; else delete holders[id]; });
    return any;
  }

  if (chan) {
    chan.onmessage = function (e) {
      var m = e.data || {};
      if (m.t === 'auth') { onAuthResult(m.payload); return; }
      if (m.from === tabId) return;
      if (m.t === 'who' && hasToken()) broadcast({ t: 'holder', id: tabId, until: expiresAt });
      else if (m.t === 'holder') { holders[m.id] = Number(m.until) || 0; emit(); }
      else if (m.t === 'gone') { delete holders[m.id]; emit(); }
      else if (m.t === 'synced') emit();
      else if (m.t === 'unlinked') { dropToken(); holders = {}; setPhase('idle', ''); }
    };
    window.addEventListener('pagehide', function () { if (token) broadcast({ t: 'gone', id: tabId }); });
  }

  /* ---------- Estado para la interfaz ---------- */

  function state() {
    var m = readMeta();
    var here = hasToken();
    return {
      available: available,
      linked: !!m.linked,
      email: m.email || '',
      connected: here,
      elsewhere: !here && otherHolder(),
      expiresAt: here ? expiresAt : 0,
      lastSync: m.lastSync || 0,
      pending: isPending(),
      phase: phase,
      message: message,
      lastResult: lastResult
    };
  }

  function setPhase(p, msg) { phase = p; message = msg || ''; emit(); }

  function emit() {
    try { window.dispatchEvent(new CustomEvent('sd:drive', { detail: state() })); } catch (e) { /* sin CustomEvent */ }
  }

  function hhmm(ms) {
    return new Date(ms).toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' });
  }

  SD.drive = {
    available: available,
    redirectUri: REDIRECT_URI,
    state: state,
    connect: connect,
    cancel: cancel,
    sync: function () { return token ? sync() : connect(); },
    disconnect: disconnect,
    deleteRemote: deleteRemote,
    hhmm: hhmm,
    _merge: { course: mergeCourse, projects: mergeProjects, digest: digest, canon: canon }
  };

  /* Los cambios de esta pestaña y los de las otras (storage) se guardan si hay token aquí. */
  window.addEventListener('sd:progress', scheduleSync);
  window.addEventListener('sd:projects', scheduleSync);
  window.addEventListener('storage', function (e) {
    if (e.key === PROJECTS_KEY) scheduleSync();
    if (e.key === META_KEY) emit();
  });
  window.addEventListener('online', function () { if (token && isPending()) sync(); });
  if (chan) broadcast({ t: 'who' });

  /* ---------- Interfaz: el botón de la barra superior y el panel de la portada ---------- */

  var h = SD.h;
  var CLOUD = '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M5.2 14.5h7.6a3.3 3.3 0 0 0 .5-6.56A4.6 4.6 0 0 0 4.4 7.1a3.7 3.7 0 0 0 .8 7.4z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>';

  function chipView(s) {
    if (s.phase === 'auth') return { text: 'Conectando…', title: 'Esperando a Google en la otra ventana', mod: 'busy' };
    if (s.phase === 'syncing') return { text: 'Guardando…', title: 'Guardando tu progreso en Google Drive', mod: 'busy' };
    if (s.phase === 'error' && !s.connected) return { text: 'Reconectar', title: s.message || 'Vuelve a conectar Google Drive', mod: 'warn' };
    if (s.connected || s.elsewhere) {
      if (s.pending) return { text: 'Guardando…', title: 'Hay cambios por subir', mod: 'busy' };
      return { text: 'Guardado', title: 'Guardado en Google Drive' + (s.lastSync ? ' a las ' + hhmm(s.lastSync) : '') + (s.elsewhere ? ' (desde otra pestaña)' : ''), mod: 'ok' };
    }
    if (s.pending) return { text: 'Guardar', title: 'Tienes cambios que no están en Drive. Un clic para guardarlos.', mod: 'warn' };
    return { text: 'Drive', title: 'Tu progreso está al día en Drive' + (s.lastSync ? ' (' + hhmm(s.lastSync) + ')' : '') + '. Un clic para sincronizar.', mod: 'idle' };
  }

  function mountChip() {
    var nav = document.querySelector('.topnav');
    if (!nav || !available) return;
    var btn = h('button', { type: 'button', class: 'drive-chip', hidden: '' });
    btn.innerHTML = CLOUD + '<span class="drive-chip-text"></span>';
    var txt = btn.querySelector('.drive-chip-text');
    var anchor = nav.querySelector('[data-top-progress]');
    nav.insertBefore(btn, anchor || null);
    btn.addEventListener('click', function () {
      var s = state();
      if (s.phase === 'auth') { cancel(); return; }
      if (s.connected) sync(); else connect().catch(function () { /* el estado ya lo cuenta */ });
    });
    function render(s) {
      btn.hidden = !s.linked && s.phase !== 'auth';
      var v = chipView(s);
      txt.textContent = v.text;
      btn.className = 'drive-chip drive-chip--' + v.mod;
      btn.title = v.title;
      btn.setAttribute('aria-label', 'Google Drive: ' + v.title);
    }
    window.addEventListener('sd:drive', function (e) { render(e.detail); });
    render(state());
  }

  function mountPanel() {
    var host = document.querySelector('[data-drive-panel]');
    if (!host) return;
    var status = h('p', { class: 'drive-status', role: 'status' });
    var actions = h('div', { class: 'dm-actions' });
    var note = h('p', { class: 'drive-note' });
    host.appendChild(status);
    host.appendChild(actions);
    host.appendChild(note);

    var armed = null;
    function button(label, cls, fn) {
      var b = h('button', { type: 'button', class: 'btn' + (cls ? ' ' + cls : '') }, [label]);
      b.addEventListener('click', fn);
      return b;
    }

    function render(s) {
      actions.innerHTML = '';
      if (!s.available) {
        status.textContent = 'Desde un archivo abierto con doble clic (file://) no se puede conectar: Google exige una página https o http://localhost. Abre el sitio publicado para usar Drive; el respaldo en archivo de abajo funciona en cualquier caso.';
        note.textContent = '';
        return;
      }
      var line;
      if (s.phase === 'auth') line = 'Esperando a Google en la otra ventana. Si la cerraste, cancela y vuelve a intentarlo.';
      else if (s.phase === 'syncing') line = s.message || 'Guardando en Google Drive…';
      else if (s.connected) {
        line = 'Conectado' + (s.email ? ' como ' + s.email : '') + '. Cada cambio se guarda solo, también el de otras pestañas, hasta las ' + hhmm(s.expiresAt) + '.';
        if (s.lastSync) line += ' Último guardado: ' + hhmm(s.lastSync) + '.';
        var r = s.lastResult;
        if (r && r.pulled) line += ' Se trajeron ' + r.pulled + (r.pulled === 1 ? ' parada completada' : ' paradas completadas') + ' desde Drive.';
      } else if (s.elsewhere) line = 'Otra pestaña de este sitio está conectada y guarda tus cambios.';
      else if (s.linked) {
        line = (s.pending ? 'Tienes cambios que todavía no están en Drive. ' : 'Tu copia en Drive está al día. ') +
          'La conexión dura una hora y solo en la pestaña donde conectaste; reconectar es un clic' + (s.email ? ' (' + s.email + ')' : '') + '.';
      } else line = 'Guarda tu progreso en tu Google Drive y recupéralo en otro equipo. Usa una carpeta oculta de esta aplicación: no ve el resto de tu Drive.';
      if (s.phase === 'error' && s.message) line = s.message;
      else if (s.message && s.phase === 'idle') line = s.message + ' ' + line;
      status.textContent = line;

      if (s.phase === 'auth') {
        actions.appendChild(button('Cancelar', 'btn--ghost', cancel));
      } else if (s.connected) {
        actions.appendChild(button('Sincronizar ahora', '', function () { sync(); }));
        actions.appendChild(button('Desconectar', 'btn--ghost', function () { disconnect(); }));
        var del = button('Borrar la copia de Drive', 'btn--ghost', function () {
          if (!armed) {
            del.textContent = 'Confirmar: borrar la copia';
            del.classList.add('is-armed');
            armed = setTimeout(function () { armed = null; render(state()); }, 6000);
            return;
          }
          clearTimeout(armed); armed = null;
          deleteRemote().catch(function () { /* el estado ya lo cuenta */ });
        });
        actions.appendChild(del);
      } else {
        actions.appendChild(button(s.linked ? 'Reconectar Google Drive' : 'Conectar Google Drive', s.linked ? '' : 'btn--primary', function () {
          connect().catch(function () { /* el estado ya lo cuenta */ });
        }));
        if (s.linked) actions.appendChild(button('Olvidar esta cuenta', 'btn--ghost', function () { disconnect(); }));
      }
      note.innerHTML = '';
      if (!s.connected) {
        // Mientras la app de Google siga en modo Testing, solo entran las cuentas de la lista.
        note.appendChild(h('b', null, ['Está en modo de prueba. ']));
        note.appendChild(document.createTextNode('Solo pueden conectar las cuentas agregadas como usuarias de prueba; si Google te dice que no tienes acceso, pídelo a '));
        note.appendChild(h('a', { href: 'mailto:' + ACCESS_EMAIL + '?subject=' + encodeURIComponent('Acceso a Google Drive del curso') }, [ACCESS_EMAIL]));
        note.appendChild(document.createTextNode(' con el correo de tu cuenta de Google. '));
      }
      note.appendChild(document.createTextNode('El token vive solo en la memoria de la pestaña y no hay servidor de por medio. '));
      note.appendChild(h('a', { href: SD.url('drive.html') }, ['Cómo funciona y dónde es débil']));
      note.appendChild(document.createTextNode(' · '));
      note.appendChild(h('a', { href: SD.url('privacidad.html') }, ['Política de privacidad']));
      note.appendChild(document.createTextNode('.'));
    }
    window.addEventListener('sd:drive', function (e) { render(e.detail); });
    render(state());
  }

  SD.ready(function () { mountChip(); mountPanel(); });
})();
