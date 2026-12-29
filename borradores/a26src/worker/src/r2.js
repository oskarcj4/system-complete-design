import { claveDe } from './clave.js';

/** Objetos de R2 con la Cache API delante: el segundo pedido no vuelve a leer el bucket. */
export async function servirDeR2(request, url, env, ctx) {
  const clave = claveDe(url, env.ORIGEN);
  const guardada = await caches.default.match(new Request(clave, { headers: request.headers }));
  if (guardada) {
    const respuesta = new Response(guardada.body, guardada);
    respuesta.headers.set('X-Worker-Cache', 'HIT');
    return respuesta;
  }

  const objeto = await env.GALERIA.get(decodeURIComponent(url.pathname.slice('/r2/'.length)));
  if (objeto === null) return new Response('No existe', { status: 404 });

  const cabeceras = new Headers();
  objeto.writeHttpMetadata(cabeceras);
  cabeceras.set('ETag', objeto.httpEtag);
  cabeceras.set('Cache-Control', 'public, max-age=300');
  const respuesta = new Response(objeto.body, { headers: cabeceras });
  ctx.waitUntil(caches.default.put(clave, respuesta.clone()));
  respuesta.headers.set('X-Worker-Cache', 'MISS');
  return respuesta;
}
