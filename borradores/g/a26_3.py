# A26, parte 3: decisiones, comprobación, hilos, repositorio y conexiones.

h2('decisiones', 'Decisiones guiadas')
add('<div data-exercise="a26-cdn"></div>\n')

h2('comprueba', 'Cómo comprobar que funciona')
h3('comprueba-pruebas', 'Las pruebas')
p('<code>./mvnw test</code> corre las pruebas del origen, sin Docker: las cabeceras por HTTP en un puerto real y la comparación de <code>If-None-Match</code>. Con la versión tradicional son 9 pruebas: 7 en <code>CabecerasTest</code> y 2 en <code>CondicionalTest</code>.')
add(f('java', T + 'CabecerasTest.java'))
add(f('java', T + 'CondicionalTest.java'))

h3('comprueba-gatling', 'La carga')
p('La simulación pide las 24 combinaciones de foto y ancho al azar: 20 usuarios de golpe y 100 por segundo durante 30 s, o sea 3&#8239;020 peticiones. Córrela contra Nginx y contra el origen, con la caché vacía y los contadores en cero antes de cada una.')
add(f('java', T + 'GaleriaSimulation.java'))
add(code('bash', 'docker compose up -d --wait --force-recreate\nsource .env\ncurl -s -X DELETE -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores\n./mvnw gatling:test\ncurl -s -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores; echo\n# lo mismo, sin CDN:\ncurl -s -X DELETE -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores\n./mvnw gatling:test -Dobjetivo=http://localhost:8081\ncurl -s -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores; echo'))
p('Contra Nginx, <code>renders</code> tiene que quedarse cerca de 24, una por combinación, porque la corrida dura menos que los 60&#8239;s de frescura. Contra el origen, tiene que ser 3&#8239;020. Anota los percentiles de las dos corridas: en una sola máquina la diferencia de latencia depende de cuánto cuesta dibujar. Con <code>LATENCIA=200ms docker compose up -d --wait</code> se ve mucho mejor.')
add(table(['Objetivo', 'renders', 'p50', 'p99'], [['Nginx, <code>:8080</code>', '', '', ''], ['Origen, <code>:8081</code>', '', '', '']]))

h3('comprueba-fallas', 'Las cuatro fallas')
p('Cada script levanta el modo roto, muestra el daño, levanta el correcto y repite. Al final deja todo como estaba. Córrelos desde la raíz del proyecto.')


def falla_fig(fid, title, desc, left, right, lt, rt, n):
    add(figure(compare(fid, title, desc, left, right, lt, rt), f'<b>Figura A26.{n}.</b> {title}.'))


add(fail(1, 'una respuesta privada en la caché', '<code>./scripts/falla1-privada.sh</code>: origen con las cabeceras mal y Nginx sin la regla de <code>/privado/</code>.',
         'En la primera tanda, Beto recibe un JSON con <code>"usuario":"ana"</code> y <code>X-Cache-Status: HIT</code>. Con cualquiera de las dos defensas puesta, cada quien recibe lo suyo.',
         'Una caché compartida que guarda una respuesta personal la reparte a todos. Si el atacante puede elegir qué URL se guarda, es <dfn data-term="cache-deception">cache deception</dfn>.',
         'El script restaura el modo correcto al terminar.'))
falla_fig('a26f11', 'Lo que evita la fuga', 'Sin defensas la respuesta de Ana queda guardada. Con las cabeceras del origen o la regla de Nginx no se guarda.',
          ['public, max-age=60 en la cuenta', 'sin regla para /privado/', 'Beto lee la copia de Ana'],
          ['origen: private, no-store', 'Nginx: proxy_no_cache $es_privado', 'basta una para que no se guarde'], 'Las dos fallan', 'Dos capas', 11)
add(f('bash', 'scripts/falla1-privada.sh'))

add(fail(2, 'una clave que olvida la variante', '<code>./scripts/falla2-variante.sh</code>: la clave deja fuera los parámetros y pides <code>w=1200</code> y luego <code>w=320</code>.',
         'La segunda petición dice <code>HIT</code> y trae <code>ETag: "f1-v1-w1200"</code> con el <code>Content-Length</code> grande. Con la clave completa, dice <code>MISS</code> y trae <code>w320</code>.',
         'El teléfono baja la imagen de escritorio, o peor: alguien recibe el idioma, el formato o los datos de otra variante. Todo lo que cambia la respuesta tiene que estar en la clave o en <code>Vary</code>.',
         'El script restaura al terminar.'))
falla_fig('a26f12', 'La clave con y sin parámetros', 'Sin parámetros, los dos anchos comparten entrada. Con ellos, cada ancho tiene la suya.',
          ['/img/1?w=1200  →  httporigen/img/1', '/img/1?w=320   →  httporigen/img/1', 'una sola entrada: gana la primera'],
          ['…/img/1?w=1200', '…/img/1?w=320', 'dos entradas'], '$uri', '$uri$is_args$args', 12)
add(f('bash', 'scripts/falla2-variante.sh'))
p('El orden importa: <code>?w=320&amp;v=2</code> y <code>?v=2&amp;w=320</code> son dos claves distintas para Nginx. No es un error, pero baja los aciertos. El Worker del paso 7 ordena y filtra los parámetros antes de guardar.')

add(fail(3, 'el origen se cae', '<code>./scripts/falla3-origen-caido.sh</code>: pides una imagen, detienes el origen, esperas 8&#8239;s con una frescura de 5 y la vuelves a pedir.',
         'En modo <code>sin-stale</code>, un 502 o un 504. En modo <code>bueno</code>, 200 con <code>STALE</code>. La foto 2, que nadie había pedido, falla en los dos: una caché no inventa lo que nunca vio.',
         'Es la diferencia entre una caída del origen y una caída del sitio.',
         'El script vuelve a levantar el origen.'))
falla_fig('a26f13', 'Origen caído con copia vencida', 'Sin servir vencidas se responde error. Con use_stale se responde la copia vieja.',
          ['la copia venció', 'el origen no contesta', 'el usuario ve un 502 o un 504'],
          ['la copia venció', 'el origen no contesta', 'el usuario ve la foto (STALE)'], 'proxy_cache_use_stale off', 'error timeout http_5xx', 13)
add(f('bash', 'scripts/falla3-origen-caido.sh'))

add(fail(4, 'la estampida', '<code>./scripts/falla4-estampida.sh</code>: 50 peticiones a la vez por una imagen sin copia, con un origen que tarda 2&#8239;s.',
         'Las dos tandas responden 50 veces 200. Sin candado, <code>renders</code> sube hasta cerca de 50; con <code>proxy_cache_lock</code>, 1. Anota los tuyos: sin candado depende de cuántas peticiones alcanzan a salir antes de que termine la primera.',
         f'Justo cuando algo popular vence, todo el tráfico de esa clave cae junto sobre el origen (<a href="{M04}#stampede">cache stampede</a>).',
         'El script restaura al terminar.'))
falla_fig('a26f14', 'Cincuenta misses con y sin candado', 'Sin candado, cada miss va al origen. Con candado, uno va y los demás esperan la copia.',
          ['50 peticiones, 0 copias', '50 van al origen', '50 renders de 2 s'],
          ['50 peticiones, 0 copias', '1 va al origen, 49 esperan', '1 render'], 'proxy_cache_lock off', 'proxy_cache_lock on', 14)
add(f('bash', 'scripts/falla4-estampida.sh'))
p('El candado de Nginx es por servidor. Con dos Nginx delante del mismo origen, cada uno deja pasar la suya. La siguiente sección pone la misma defensa dentro del origen.')

# ---------- hilos
h2('hilos', 'La versión con hilos')
p(f'El origen no debería confiar en que siempre haya una CDN con candado delante: alguien pide <code>:8081</code> directo, hay varios Nginx, o el Worker de cada centro de datos hace su propio miss. La versión tradicional genera una imagen por cada petición. La nueva hace dos cosas: las peticiones iguales comparten un solo render (<dfn data-term="single-flight">single-flight</dfn>) y nunca hay más de <code>max-renders</code> dibujando a la vez.')
hl = [
    box(20, 20, 150, 40, 'petición 1', None, 'client'), box(20, 76, 150, 40, 'petición 2', None, 'client'),
    box(20, 132, 150, 40, 'petición 50', None, 'client'),
    box(250, 62, 200, 68, 'enVuelo', 'clave → futuro', 'cache'),
    box(510, 62, 110, 68, 'Semaphore', '4 permisos', 'queue'),
    box(660, 62, 90, 68, 'render', 'uno', 'service'),
    edge('a26f15', 'M170 40 H210 V80 H248'), edge('a26f15', 'M170 96 H248'), edge('a26f15', 'M170 152 H210 V112 H248'),
    edge('a26f15', 'M450 96 H508'), edge('a26f15', 'M620 96 H658'),
    text(350, 154, 'el primero pone el futuro; los demás lo esperan', 'dg-small', 'middle'),
]
add(figure(svg('a26f15', 770, 184, 'Single-flight y límite de renders',
                'Cincuenta peticiones por la misma imagen consultan un mapa de renders en curso. Solo la primera pide un permiso al semáforo y genera; las demás esperan su futuro.', '\n'.join(hl)),
           '<b>Figura A26.15.</b> La clave del mapa es foto, versión y ancho: la misma identidad que el ETag.'))
p('Cambia <code>ImagenService</code> y añade dos clases. El controlador no se toca, porque la firma de <code>obtener</code> es la misma.')
add(f('java', J + 'ImagenService.java', 'hilos/' + J + 'ImagenService.java'))
add(f('java', J + 'Sobrecarga.java', 'hilos/' + J + 'Sobrecarga.java'))
add(f('java', J + 'ManejadorSobrecarga.java', 'hilos/' + J + 'ManejadorSobrecarga.java'))
p('El 503 lleva <code>Retry-After</code> y <code>no-store</code>, y Nginx tiene <code>http_503</code> en <code>proxy_cache_use_stale</code>: si el origen está saturado y hay copia vencida, el usuario ve la copia.')
p('Un detalle que ahorra un error: <code>computeIfAbsent</code> con el render dentro parece más corto, pero ejecuta el cálculo mientras retiene el bloqueo de esa parte del mapa, y otras claves que caigan allí esperan. Aquí el mapa solo guarda el futuro, con <code>putIfAbsent</code>, y el trabajo ocurre fuera.')

h3('hilos-pruebas', 'Las fallas de concurrencia, con JUnit')
add(table(['Prueba', 'El error que atrapa'], [
    ['<code>cincuentaPeticionesIgualesGeneranUnaVez</code>', 'La estampida. Con la versión tradicional genera 50.'],
    ['<code>unRenderQueFallaNoQuedaEnElMapa</code>', 'Un futuro fallido que no se retira, o un permiso que no se libera: la clave queda rota hasta reiniciar.'],
    ['<code>quienSeCansaDeEsperarNoCancelaAlQueGenera</code>', 'Usar <code>orTimeout</code> sobre el futuro compartido, que lo completa con error para todos.'],
    ['<code>nuncaGeneraMasDeDosALaVez</code>', 'Claves distintas sin límite: el single-flight no las junta.'],
]))
add(f('java', T + 'ImagenServiceConcurrenciaTest.java', 'hilos/' + T + 'ImagenServiceConcurrenciaTest.java'))
p('Ninguna espera "un rato" y confía: <code>alAsalto</code> avanza solo cuando todos los hilos están detenidos en una espera con plazo, y <code>@Timeout</code> corta la prueba si algo se interbloquea. Con los tres archivos nuevos, <code>./mvnw test</code> corre 13 pruebas. Para verlo en marcha:')
add(code('bash', './mvnw package && docker compose build\nCDN_MODO=sin-lock LATENCIA=2s docker compose up -d --wait --force-recreate\nsource .env\ncurl -s -X DELETE -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores\nseq 50 | xargs -P 50 -I{} curl -s -o /dev/null -w \'%{http_code}\\n\' \'http://localhost:8080/img/5?w=1200\' | sort | uniq -c\ncurl -s -H "X-Token: $LAB_TOKEN" http://localhost:8081/admin/contadores; echo'))
p('Ahora, aun sin candado en Nginx, <code>renders</code> tiene que ser 1, y <code>peticiones</code> cerca de 50.')
add(table(['', 'Tradicional', 'Con hilos'], [
    ['50 peticiones iguales', '50 renders', '1 render'],
    ['50 peticiones distintas', '50 a la vez', '4 a la vez, el resto espera'],
    ['Si no hay sitio en 5&#8239;s', 'Todas se frenan entre sí', '503 con <code>Retry-After</code>'],
    ['Entre varias instancias', 'Nada se comparte', 'Tampoco: cada una tiene su mapa'],
    ['Código', '1 línea', 'Un mapa, un semáforo y sus errores'],
]))

# ---------- repositorio y conexiones
add(repo_box('a26', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a26-cdn</code>, y pega aquí el enlace. Antes, comprueba que <code>git status</code> no muestre <code>.env</code> ni <code>worker/.dev.vars</code>.', [
    ('pruebas', 'Las pruebas pasan con <code>./mvnw test</code>.'),
    ('estados', 'Viste <code>MISS</code>, <code>HIT</code> y un 304 con <code>curl</code>.'),
    ('purga', 'Reemplazaste una foto y retiraste la copia vieja renovando y borrando.'),
    ('worker', 'El Worker dio <code>MISS</code> y luego <code>HIT</code>, también cambiando un parámetro inventado.'),
    ('privada', 'Viste a Beto recibir los datos de Ana, y lo evitaste con cada una de las dos defensas por separado.'),
    ('variante', 'Viste una imagen de 1200 entregada a quien pidió 320.'),
    ('caido', 'Con el origen detenido, comparaste el error con la copia <code>STALE</code>.'),
    ('estampida', 'Comparaste los renders con y sin <code>proxy_cache_lock</code>, y con la versión con hilos.'),
]))
add(connect([
    ('Con A01, el Nginx que ya conoces', '<a href="a01-nginx.html">A01</a> usa Nginx como proxy y balanceador. Las líneas de caché de aquí caben en ese <code>server</code>.'),
    ('Con A03, la caché del otro lado', '<a href="a03-cache.html">A03</a> guarda datos entre la api y la base. Aquí se guardan respuestas HTTP entre el usuario y la api. La invalidación y la estampida son los mismos problemas en dos lugares.'),
    ('Con A11, imágenes privadas', '<a href="a11-album.html">A11</a> sirve fotos privadas con URLs firmadas. Ponerles una CDN delante exige decidir qué parte de la firma entra en la clave; <a href="' + M09 + '#cdn-protegida">M09</a> explica el problema.'),
    ('Con A14, para mirar', 'Con los logs de Nginx y las métricas de <a href="a14-observabilidad.html">A14</a> puedes graficar el <dfn data-term="hit-ratio">hit ratio</dfn> y las peticiones que llegan al origen.'),
]))
