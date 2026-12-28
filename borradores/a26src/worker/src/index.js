import { servir } from './cache.js';
import { claveDe } from './clave.js';
import { servirDeR2 } from './r2.js';

/** Borra una copia. Solo la del centro de datos que atiende esta petición. */
async function purgar(request, url, env) {
  if (request.method !== 'POST') {
    return new Response('Usa POST', { status: 405, headers: { Allow: 'POST' } });
  }
  if (!env.PURGE_TOKEN || request.headers.get('X-Token') !== env.PURGE_TOKEN) {
    return new Response('No autorizado', { status: 401 });
  }
  const destino = new URL(url.searchParams.get('url') || '/', url.origin);
  const borrada = await caches.default.delete(claveDe(destino, env.ORIGEN));
  return Response.json({ borrada });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === '/_purgar') return purgar(request, url, env);
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return new Response('Método no permitido', { status: 405, headers: { Allow: 'GET, HEAD' } });
    }
    if (url.pathname.startsWith('/admin/')) return new Response('No existe', { status: 404 });
    if (url.pathname.startsWith('/privado/')) {
      // Lo de una persona no pasa por la caché: va y vuelve con sus cabeceras.
      const respuesta = new Response(...await reenviar(request, url, env));
      respuesta.headers.set('X-Worker-Cache', 'BYPASS');
      return respuesta;
    }
    if (url.pathname.startsWith('/r2/')) return servirDeR2(request, url, env, ctx);
    return servir(request, url, env, ctx);
  }
};

async function reenviar(request, url, env) {
  const r = await fetch(new Request(new URL(url.pathname + url.search, env.ORIGEN), request));
  return [r.body, r];
}
