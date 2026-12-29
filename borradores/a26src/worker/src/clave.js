// Solo estos parámetros cambian la respuesta. Cualquier otro se descarta.
const PARAMETROS = ['v', 'w'];

/** URL normalizada: es la clave de caché y también lo que se le pide al origen. */
export function claveDe(url, origen) {
  const clave = new URL(url.pathname, origen);
  for (const nombre of PARAMETROS) {
    const valor = url.searchParams.get(nombre);
    if (valor !== null) clave.searchParams.set(nombre, valor);
  }
  return clave.toString();
}

/** Segundos que dice una directiva de Cache-Control, o 0 si no está. */
export function segundos(cacheControl, directiva) {
  for (const parte of cacheControl.split(',')) {
    const [nombre, valor] = parte.trim().split('=');
    if (nombre.toLowerCase() === directiva) return Number(valor) || 0;
  }
  return 0;
}

export function sePuedeGuardar(respuesta) {
  const politica = (respuesta.headers.get('Cache-Control') || '').toLowerCase();
  return respuesta.status === 200
    && politica.includes('public')
    && !politica.includes('no-store')
    && !respuesta.headers.has('Set-Cookie');
}
