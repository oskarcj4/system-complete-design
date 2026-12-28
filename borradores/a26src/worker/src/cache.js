import { claveDe, segundos, sePuedeGuardar } from './clave.js';

/**
 * La Cache API no entiende stale-while-revalidate: se hace a mano.
 * La copia se guarda por frescura + margen, y lleva anotado hasta cuándo es fresca.
 */
async function guardar(clave, respuesta) {
  const politica = respuesta.headers.get('Cache-Control');
  const fresca = segundos(politica, 'max-age');
  const margen = segundos(politica, 'stale-while-revalidate');
  const copia = new Response(respuesta.body, respuesta);
  copia.headers.set('X-Politica', politica);
  copia.headers.set('X-Fresca-Hasta', String(Date.now() + fresca * 1000));
  copia.headers.set('Cache-Control', `public, max-age=${fresca + margen}`);
  copia.headers.delete('X-Cache-Status');
  await caches.default.put(clave, copia);
}

/** Devuelve al navegador la política del origen, no la que se usó para guardar. */
function entregar(guardada, estado) {
  const respuesta = new Response(guardada.body, guardada);
  const politica = respuesta.headers.get('X-Politica');
  if (politica) respuesta.headers.set('Cache-Control', politica);
  respuesta.headers.delete('X-Politica');
  respuesta.headers.delete('X-Fresca-Hasta');
  respuesta.headers.set('X-Worker-Cache', estado);
  return respuesta;
}

async function llenar(clave, ctx) {
  // Sin las cabeceras del navegador: al origen se le pide siempre la respuesta entera.
  const respuesta = await fetch(clave);
  if (sePuedeGuardar(respuesta)) {
    ctx.waitUntil(guardar(clave, respuesta.clone()));
  }
  return respuesta;
}

export async function servir(request, url, env, ctx) {
  const clave = claveDe(url, env.ORIGEN);
  // match responde 304 solo si las cabeceras condicionales de la petición coinciden.
  const guardada = await caches.default.match(new Request(clave, { headers: request.headers }));
  if (guardada) {
    const hasta = Number(guardada.headers.get('X-Fresca-Hasta'));
    if (Date.now() < hasta) return entregar(guardada, 'HIT');
    // Vencida dentro del margen: se entrega ya y se renueva por detrás.
    ctx.waitUntil(llenar(clave, ctx).then((r) => r.body?.cancel()).catch(() => {}));
    return entregar(guardada, 'STALE');
  }
  return entregar(await llenar(clave, ctx), 'MISS');
}
