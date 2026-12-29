/* Decisiones guiadas de A26: una CDN casera con Nginx y un Worker. */
SD.defineExercise('a26-cdn', {
  title: 'la galería servida desde cerca',
  scenario: '<p>Ocho fotos en tres anchos, un origen que tarda en generar cada una, un Nginx que guarda copias delante y un Worker en el borde. También hay una página con las favoritas de cada persona. Decide qué se guarda, con qué clave y qué pasa cuando algo falla.</p>',
  steps: [
    {
      id: 'version',
      type: 'single',
      prompt: 'Las fotos se pueden reemplazar. ¿Cómo consigues que se guarden mucho tiempo sin que nadie vea la vieja?',
      options: [
        'Un <code>max-age</code> de un año en la URL de siempre, y una purga de Nginx al reemplazar',
        'La versión en la URL, con <code>immutable</code>, y una lista que dura poco y anuncia la nueva',
        '<code>no-cache</code> en la imagen, para que cada visita revalide el ETag contra el origen',
        'Un <code>max-age</code> de un año con ETag, porque el navegador compara el ETag en cada visita'
      ],
      answer: 1,
      explain: 'Una purga llega a tu CDN, no a las copias que ya guardaron los navegadores, y mientras una copia está fresca nadie compara su ETag. Con la versión en la URL, cambiar la foto cambia la URL. Vuelve al paso 2.'
    },
    {
      id: 'etag',
      type: 'single',
      prompt: 'El origen recibe <code>If-None-Match</code> con el ETag vigente. ¿Por qué puede responder 304 sin generar la imagen?',
      options: [
        'Porque el ETag se arma con el id, la versión y el ancho, y esos tres datos ya fijan los bytes',
        'Porque Nginx ya comparó los cuerpos y reenvía al origen solo una confirmación',
        'Porque el ETag es un hash del JPEG que el origen guardó en memoria la primera vez que generó esa imagen',
        'Porque un 304 solo afirma que la URL existe, y los bytes los valida el navegador'
      ],
      answer: 0,
      explain: 'La identidad del contenido se conoce antes de producirlo: la semilla del dibujante sale de id y versión, y el ancho está en la petición. Vuelve al paso 1.'
    },
    {
      id: 'clave',
      type: 'single',
      prompt: 'Para subir los aciertos, alguien propone <code>proxy_cache_key "$scheme$proxy_host$uri"</code>. ¿Qué pasa?',
      options: [
        'Nginx detecta que el ETag cambia entre anchos y abre por sí solo una entrada para cada uno',
        'Los parámetros dejan de llegar al origen, que responde siempre con el ancho por defecto de 640',
        'Los tres anchos pasan a compartir una sola entrada, y todos reciben el primero que se haya guardado',
        'Suben los aciertos sin efectos, porque el navegador elige el ancho al pintar la imagen'
      ],
      answer: 2,
      explain: 'La clave es la identidad de la copia. Lo que cambia la respuesta y no está en la clave ni en <code>Vary</code> se confunde. Es la falla 2.'
    },
    {
      id: 'privado',
      type: 'single',
      prompt: 'Una ruta nueva devuelve el historial de cada persona y alguien le copia las cabeceras de las imágenes. ¿Cuál es la defensa que todavía puede salvarte?',
      options: [
        'El <code>proxy_cache_lock</code>, que entrega cada respuesta solo a quien la pidió primero',
        'El ETag distinto de cada persona, que hace que la caché separe las copias por usuario',
        'La cookie de la petición: Nginx nunca responde desde la caché si el navegador manda una',
        'Una regla en la CDN que no guarda esa ruta, si la ruta cae bajo lo que la regla cubre'
      ],
      answer: 3,
      explain: 'Nginx no guarda respuestas con <code>Set-Cookie</code>, pero la cookie de la petición no le impide nada. La regla <code>proxy_no_cache</code> de este proyecto solo cubre <code>/privado/</code>: una ruta fuera de ahí queda sin segunda capa. Vuelve al paso 3.'
    },
    {
      id: 'vencida',
      type: 'single',
      prompt: 'La copia de una foto venció hace un segundo y llegan 200 peticiones. Con <code>use_stale updating</code> y <code>background_update on</code>, ¿qué reciben?',
      options: [
        'Todas esperan a que el origen mande la nueva, en fila detrás del candado de llenado',
        'La copia vencida enseguida cada una, mientras una subpetición aparte va al origen y la renueva por detrás',
        'La primera recibe la nueva cuando llega del origen, y las otras 199 reciben un 503 con <code>Retry-After</code> mientras tanto',
        'Van las 200 al origen, porque una copia vencida cuenta lo mismo que no tener ninguna'
      ],
      answer: 1,
      explain: 'Servir lo vencido mientras se renueva quita la espera y la estampida en el vencimiento. El candado sirve para el otro caso: cuando no hay copia que entregar. Vuelve al paso 5.'
    },
    {
      id: 'purga',
      type: 'single',
      prompt: 'Hay que retirar ya una foto que no debía publicarse. Tienes Nginx libre. ¿Qué haces con la copia de Nginx?',
      options: [
        'Mandar un <code>PURGE</code> a la URL, que el Nginx libre atiende borrando esa entrada de la caché',
        'Esperar: al vencer <code>max-age</code> la copia desaparece sola y ya no se puede entregar',
        'Borrar en el origen y el archivo de cada variante en la caché, sabiendo que los navegadores no se enteran',
        'Reiniciar Nginx con <code>reload</code>, que vacía la zona de claves y los archivos guardados'
      ],
      answer: 2,
      explain: 'La purga nativa es de NGINX Plus. Una copia vencida todavía se puede servir con <code>stale-if-error</code>, así que esperar no basta. Vuelve al paso 6.'
    },
    {
      id: 'borde',
      type: 'single',
      prompt: 'El Worker llama a <code>cache.delete</code> para una foto, desplegado en la red de Cloudflare. ¿Qué borraste?',
      options: [
        'La copia del centro de datos donde corrió esa petición, y ninguna otra',
        'Las copias de todos los centros de datos, en cuanto el borrado se propaga por la red',
        'La copia del borde y la del navegador de quienes hayan visitado esa foto antes',
        'Nada: la Cache API permite escribir y leer copias, pero no quitarlas antes de tiempo'
      ],
      answer: 0,
      explain: 'La Cache API es local a cada centro de datos: guardar, buscar y borrar ocurren solo en el que atiende la petición. Vuelve al paso 7.'
    },
    {
      id: 'vuelo',
      type: 'single',
      prompt: 'En la versión con hilos, una petición que espera el render de otra agota su plazo. ¿Qué debe pasar?',
      options: [
        'Cancelar el futuro compartido, para que ninguna otra siga esperando un render lento',
        'Lanzar su propio render en paralelo sin pasar por el mapa, para no devolverle un error a quien ya esperó todo su plazo',
        'Quitar la clave del mapa, para que la siguiente petición empiece un render limpio',
        'Irse ella sola con un 503 y su Retry-After, dejando que el render siga su curso para todas las demás'
      ],
      answer: 3,
      explain: 'El futuro es de todas. <code>get</code> con plazo no lo cancela; <code>orTimeout</code> sí lo completaría con error para todas. Un segundo render o quitar la clave reabren la estampida. Vuelve a la versión con hilos.'
    }
  ]
});
