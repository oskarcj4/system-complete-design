// Todo lo que viene del servidor se escribe con textContent: un nombre de plato no puede ser HTML (M77).
const cart = new Map();
const $ = (id) => document.getElementById(id);

async function api(path, method = 'GET', body, extra = {}) {
  const headers = { 'X-Requested-With': 'fetch', 'Content-Type': 'application/json', ...extra };
  const res = await fetch(path, { method, headers, body: body && JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.message || res.status);
  return data;
}

async function search() {
  const dishes = await api('/dishes?q=' + encodeURIComponent($('q').value));
  $('dishes').replaceChildren(...dishes.map((d) => {
    const li = document.createElement('li');
    if (d.photoUrl) {
      const img = new Image(96, 72);
      img.src = d.photoUrl;
      img.alt = d.name;
      li.append(img);
    }
    const add = document.createElement('button');
    add.textContent = `${d.name}, ${(d.priceCents / 100).toFixed(2)}: agregar`;
    add.onclick = () => {
      cart.set(d.id, (cart.get(d.id) || 0) + 1);
      note(`${d.name} x ${cart.get(d.id)}`);
    };
    li.append(add);
    return li;
  }));
}

function note(text) {
  const li = document.createElement('li');
  li.textContent = text;
  $('log').append(li);
}

async function order() {
  const items = [...cart].map(([dishId, quantity]) => ({ dishId, quantity }));
  const created = await api('/orders', 'POST', { items });
  // La clave nace una vez por pedido y se reutiliza en cada reintento.
  const key = crypto.randomUUID();
  const paid = await api(`/orders/${created.id}/pay`, 'POST', { token: 'tok_ok' }, { 'Idempotency-Key': key });
  note(`Pedido ${created.id}: pago ${paid.status}`);
  cart.clear();
  track(created.id, 0);
}

async function track(orderId, attempt) {
  let shown = 0;
  let replica = '';
  try {
    const { ticket } = await api(`/orders/${orderId}/ws-ticket`, 'POST');
    const ws = new WebSocket(`${location.origin.replace('http', 'ws')}/ws?ticket=${ticket}`);
    ws.onmessage = (event) => {
      const m = JSON.parse(event.data);
      attempt = 0;
      if (m.type === 'position') {
        $('position').textContent = `Repartidor en ${m.lat.toFixed(5)}, ${m.lon.toFixed(5)}`;
      } else if (m.version >= shown) {
        // Un aviso más viejo que lo que ya se ve se descarta.
        shown = m.version;
        replica = m.instance || replica;
        $('status').textContent = `Pedido ${orderId}: ${m.status} (por ${replica})`;
      }
    };
    ws.onclose = () => retry(orderId, attempt);
  } catch (e) {
    retry(orderId, attempt);
  }
}

// Espera creciente con azar: cien teléfonos que se caen juntos no vuelven juntos (M29).
function retry(orderId, attempt) {
  const wait = Math.random() * Math.min(10000, 500 * 2 ** attempt);
  $('position').textContent = 'Reconectando...';
  setTimeout(() => track(orderId, attempt + 1), wait);
}

$('search').onsubmit = (e) => {
  e.preventDefault();
  search().catch((err) => note(err.message));
};
$('order').onclick = () => order().catch((err) => note(err.message));
search().catch((err) => note(err.message));
