// La página pregunta cada segundo. Preguntar mantiene el trabajo en la cola:
// si cierras la pestaña, el servidor lo abandona y devuelve la reserva.
const $ = (id) => document.getElementById(id);
let jobId = null;
let timer = null;

function headers() {
  return {
    'Authorization': 'Bearer ' + $('key').value,
    'Content-Type': 'application/json'
  };
}

async function call(method, path, body) {
  const res = await fetch(path, {
    method,
    headers: headers(),
    body: body ? JSON.stringify(body) : undefined
  });
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  return { status: res.status, retryAfter: res.headers.get('Retry-After'), data };
}

async function showQuota() {
  const r = await call('GET', '/v1/me');
  if (r.status === 200) {
    $('quota').textContent = 'Te quedan ' + r.data.remaining + ' de ' + r.data.capacity + ' unidades.';
  }
}

function stop(message) {
  clearTimeout(timer);
  jobId = null;
  $('cancel').disabled = true;
  $('status').textContent = message;
  showQuota();
}

async function poll() {
  const r = await call('GET', '/v1/jobs/' + jobId);
  if (r.status === 503) {
    // Redis no responde: el trabajo puede seguir ahí, se vuelve a preguntar.
    $('status').textContent = 'El servidor no puede consultar. Reintentando.';
    timer = setTimeout(poll, (Number(r.retryAfter) || 5) * 1000);
    return;
  }
  if (r.status !== 200) {
    return stop('No se pudo consultar (' + r.status + ').');
  }
  const job = r.data;
  if (job.state === 'queued') {
    // position es null si el worker lo tomó mientras se armaba la respuesta.
    $('status').textContent = job.position
      ? 'En la cola, posición ' + job.position + ' (' + job.model + ').'
      : 'A punto de empezar (' + job.model + ').';
  } else if (job.state === 'running') {
    $('status').textContent = 'Generando con ' + job.model + '.';
  } else if (job.state === 'done') {
    // textContent, nunca innerHTML: la salida del modelo es texto que no controlas.
    $('answer').textContent = job.answer;
    return stop('Listo. Reservó ' + job.reserved + ' y cobró ' + job.charged + '.');
  } else {
    return stop('El trabajo terminó como: ' + job.state + '.');
  }
  timer = setTimeout(poll, 1000);
}

$('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (jobId) return;
  $('answer').textContent = '';
  const r = await call('POST', '/v1/jobs', { prompt: $('prompt').value });
  if (r.status === 202) {
    jobId = r.data.id;
    $('cancel').disabled = false;
    poll();
  } else {
    const wait = r.retryAfter ? ' Reintenta en ' + r.retryAfter + ' s.' : '';
    stop(((r.data && r.data.detail) || 'Error ' + r.status) + '.' + wait);
  }
});

$('cancel').addEventListener('click', async () => {
  const r = await call('DELETE', '/v1/jobs/' + jobId);
  if (r.status === 204) {
    stop('Cancelado. Se devolvió la reserva.');
  } else if (r.status === 409) {
    $('status').textContent = 'Ya está generando: no se puede cancelar.';
  }
});
