// Todo lo que viene del modelo o de la base entra con textContent: nunca se interpreta como HTML.
const $ = (id) => document.getElementById(id);
const NOTES = { cancelled: 'Detenida', truncated: 'Cortada por el límite de tokens', error: 'No se pudo generar' };
let current = null;      // id de la conversación abierta
let running = null;      // AbortController de la respuesta en curso
let pending = null;      // { text, key }: se reusa la clave si el mismo envío se repite

function bubble(role, text, status) {
  const node = document.createElement('div');
  node.className = `msg ${role}`;
  const body = document.createElement('span');
  body.textContent = text;
  node.append(body);
  if (NOTES[status]) {
    const note = document.createElement('small');
    note.textContent = NOTES[status];
    node.append(note);
  }
  $('messages').append(node);
  return body;
}

async function loadList() {
  const conversations = await (await fetch('/api/conversations')).json();
  $('list').replaceChildren(...conversations.map((c) => {
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = c.title ?? 'Sin título todavía';
    button.addEventListener('click', () => open(c.id));
    item.append(button);
    return item;
  }));
}

async function open(id) {
  running?.abort();
  current = id;
  const detail = await (await fetch(`/api/conversations/${id}`)).json();
  $('messages').replaceChildren();
  for (const m of detail.messages) bubble(m.role, m.content, m.status);
}

// EventSource solo hace GET, así que el SSE de un POST se lee a mano.
async function* events(body) {
  const reader = body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    let end;
    while ((end = buffer.indexOf('\n\n')) >= 0) {
      const lines = buffer.slice(0, end).split('\n');
      buffer = buffer.slice(end + 2);
      const name = lines.find((l) => l.startsWith('event:'))?.slice(6).trim();
      const data = lines.filter((l) => l.startsWith('data:')).map((l) => l.slice(5)).join('\n');
      if (name) yield { name, data: JSON.parse(data) };    // los comentarios (latido) no tienen nombre
    }
  }
}

async function send(text) {
  if (!current) {
    current = (await (await fetch('/api/conversations', { method: 'POST' })).json()).id;
    $('messages').replaceChildren();
  }
  if (pending?.text !== text) pending = { text, key: crypto.randomUUID() };
  running = new AbortController();
  $('send').disabled = true;
  $('stop').hidden = false;
  $('status').textContent = 'Pensando…';
  try {
    const response = await fetch(`/api/conversations/${current}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': pending.key },
      body: JSON.stringify({ content: text }),
      signal: running.signal,
    });
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      $('status').textContent = problem.detail ?? `Error ${response.status}`;
      return;
    }
    bubble('user', text);
    $('input').value = '';
    const answer = bubble('assistant', '');
    for await (const event of events(response.body)) {
      if (event.name === 'token') {
        answer.textContent += event.data.t;
        $('status').textContent = '';
        $('messages').scrollTop = $('messages').scrollHeight;
      } else if (event.name === 'done') {
        pending = null;
        $('status').textContent = NOTES[event.data.status] ?? '';
      } else if (event.name === 'error') {
        pending = null;
        $('status').textContent = 'El modelo no está disponible. Vuelve a intentarlo.';
      }
    }
  } catch (e) {
    $('status').textContent = e.name === 'AbortError' ? 'Detenida' : 'Se cortó la conexión.';
  } finally {
    running = null;
    $('send').disabled = false;
    $('stop').hidden = true;
    // El título se genera después de la respuesta: se vuelve a pedir la lista un poco más tarde.
    setTimeout(loadList, 3000);
  }
}

$('form').addEventListener('submit', (e) => {
  e.preventDefault();
  const text = $('input').value.trim();
  if (text && !running) send(text);
});
$('stop').addEventListener('click', () => running?.abort());
$('new').addEventListener('click', () => {
  running?.abort();
  current = null;
  $('messages').replaceChildren();
  $('input').focus();
});
loadList();
