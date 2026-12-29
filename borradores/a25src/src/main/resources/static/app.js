// El cliente de Docs: aplica primero, manda un cambio por vez y junta lo demás.
const params = new URLSearchParams(location.search);
const user = params.get('user') || 'ana';
const doc = params.get('doc');
const clientId = crypto.randomUUID();

const editor = document.getElementById('editor');
const state = document.getElementById('estado');
const mirror = document.getElementById('espejo');
const lost = document.getElementById('perdido');
const cut = document.getElementById('red');

let ws = null;
let online = true;          // el botón "Cortar la red"
let loaded = false;         // ya llegó el documento
let ready = false;          // conectado y al día: se puede mandar
let rev = 0;                // última revisión del servidor que tengo
let sent = null;            // enviado y sin ack
let seq = 0;                // su número
let buffer = null;          // lo escrito mientras tanto
let shadow = '';            // el texto que ya está contado en sent o buffer
let retry = null;
let attempts = 0;
const peers = new Map();    // clientId -> {user, pos, seen}

function connect() {
  if (!online) return;
  const query = new URLSearchParams({ client: clientId, user });
  if (loaded) query.set('since', rev);
  ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/docs/${doc}?${query}`);
  ws.onmessage = (event) => receive(JSON.parse(event.data));
  ws.onclose = () => {
    ready = false;
    clearTimeout(retry);
    show();
    if (online) {
      // Espera creciente con azar, para no reconectar todos a la vez.
      setTimeout(connect, Math.random() * Math.min(10000, 500 * 2 ** attempts++));
    }
  };
}

function send(message) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(message));
}

// Manda (o reenvía) lo pendiente. Sin ack en 5 s, otra vez con el mismo número.
function flush() {
  clearTimeout(retry);
  if (!ready || !sent) return;
  send({ type: 'op', seq, base: rev, op: sent });
  retry = setTimeout(flush, 5000);
}

function next() {
  sent = buffer;
  buffer = null;
  if (sent) { seq++; flush(); } else sendCursor();
}

editor.addEventListener('input', () => {
  const op = OT.diff(shadow, editor.value);
  shadow = editor.value;
  if (!op.length) return;
  peers.forEach((p) => { p.pos = OT.cursor(p.pos, op); });
  if (!sent) { sent = op; seq++; flush(); }
  else buffer = buffer ? OT.compose(buffer, op) : op;
  show();
});

function receive(m) {
  if (m.type === 'init') {
    loaded = true;
    ready = true;
    attempts = 0;
    rev = m.rev;
    editor.value = shadow = m.doc;
    editor.disabled = false;
    send({ type: 'sync', rev });   // lo publicado entre la lectura y este mensaje
  } else if (!loaded) {
    return;
  } else if (m.type === 'ready') {
    ready = true;
    attempts = 0;
    flush();
  } else if (m.type === 'ack' || m.type === 'op') {
    if (m.rev <= rev) return;                              // ya lo tenía
    if (m.rev > rev + 1) { send({ type: 'sync', rev }); return; }   // me perdí algo
    rev = m.rev;
    if (m.type === 'ack') {
      if (sent && m.seq === seq) { clearTimeout(retry); next(); }
    } else {
      remote(m.op);
    }
  } else if (m.type === 'cursor') {
    if (m.rev !== rev) return;                             // posición de otra revisión
    let pos = m.pos;
    if (sent) pos = OT.cursor(pos, sent);
    if (buffer) pos = OT.cursor(pos, buffer);
    peers.set(m.client, { user: m.user, pos, seen: Date.now() });
  } else if (m.type === 'leave') {
    peers.delete(m.client);
  } else if (m.type === 'resync' || m.type === 'error') {
    // El servidor no puede aplicar lo mío: se muestra para copiarlo y se vuelve a cargar.
    lost.textContent = `No se pudo guardar (${m.reason}). Tu texto era:\n${editor.value}`;
    lost.hidden = false;
    sent = buffer = null;
    loaded = false;
    ws.close();
  }
  show();
}

// Un cambio ajeno: se transforma contra lo enviado y contra el buffer, y se aplica en pantalla.
function remote(op) {
  if (sent) [sent, op] = OT.transform(sent, op);
  if (buffer) [buffer, op] = OT.transform(buffer, op);
  const start = OT.cursor(editor.selectionStart, op);
  const end = OT.cursor(editor.selectionEnd, op);
  editor.value = shadow = OT.apply(editor.value, op);
  editor.setSelectionRange(start, end);
  peers.forEach((p) => { p.pos = OT.cursor(p.pos, op); });
}

function sendCursor() {
  if (ready && !sent && !buffer) send({ type: 'cursor', rev, pos: editor.selectionStart });
}

// El texto con una marca donde está cada uno. textContent: lo que escriben otros nunca es HTML.
function drawPeers() {
  mirror.textContent = '';
  let from = 0;
  for (const p of [...peers.values()].sort((a, b) => a.pos - b.pos)) {
    mirror.append(editor.value.slice(from, p.pos));
    const caret = document.createElement('span');
    caret.className = 'cursor';
    caret.textContent = p.user;
    mirror.append(caret);
    from = p.pos;
  }
  mirror.append(editor.value.slice(from));
}

function show() {
  const pending = sent ? (buffer ? 'un cambio enviado y más en el buffer' : 'un cambio enviado') : 'todo guardado';
  state.textContent = `${user} · revisión ${rev} · ${ready ? 'conectado' : 'sin conexión'} · ${pending}`;
  drawPeers();
}

editor.addEventListener('keyup', sendCursor);
editor.addEventListener('click', sendCursor);

setInterval(() => {
  sendCursor();
  peers.forEach((p, id) => { if (Date.now() - p.seen > 30000) peers.delete(id); });
  drawPeers();
}, 10000);

cut.addEventListener('click', () => {
  online = !online;
  cut.textContent = online ? 'Cortar la red' : 'Reconectar';
  if (online) connect(); else ws.close();
});

async function createDoc() {
  const response = await fetch('/api/docs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: 'Sin título' })
  });
  const { id } = await response.json();
  location.search = new URLSearchParams({ doc: id, user }).toString();
}

if (doc) connect();
else createDoc();
