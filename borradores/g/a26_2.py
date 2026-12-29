# A26, parte 2: el paso a paso.

h2('paso-a-paso', 'Paso a paso')

# ---------- 1
h3('paso-origen', 'Paso 1. Un origen que se deja medir')
p('El origen tiene tres piezas: un <b>catálogo</b> de ocho fotos con su versión, un <b>dibujante</b> que genera el JPEG y unos <b>contadores</b> que anotan lo que de verdad le llegó. Los contadores son el instrumento de todo el proyecto: una caché funciona si el número del origen deja de subir.')
add(figure(flow('a26f2', 'El camino de una imagen dentro del origen',
                'El controlador busca la foto en el catálogo, pide la imagen al servicio, el servicio llama al dibujante y el dibujante suma un render a los contadores.',
                [('Controlador', 'valida id y ancho'), ('Catalogo', 'id y versión'), ('ImagenService', 'obtener(foto, ancho)'), ('Dibujante', 'dibuja y suma 1')]),
           '<b>Figura A26.2.</b> <code>ImagenService</code> es hoy una línea. Es la costura donde entra la versión con hilos.'))
add(f('java', J + 'Foto.java'))
p('La pareja id y versión identifica el contenido. Con la semilla del dibujante sacada de las dos, la misma foto en el mismo ancho produce los mismos bytes, y por eso el ETag puede armarse <b>sin generar la imagen</b>.')
add(f('java', J + 'Dibujante.java'))
add(f('java', J + 'ImagenService.java'))
add(fold('Ver CdnApplication, CdnProps, Catalogo, Contadores y Renderizador',
         f('java', J + 'CdnApplication.java'), f('java', J + 'CdnProps.java'), f('java', J + 'Catalogo.java'),
         f('java', J + 'Contadores.java'), f('java', J + 'Renderizador.java')))
add(f('yaml', 'src/main/resources/application.yaml'))
add(why('Imágenes generadas a partir de una semilla, sin archivos ni base de datos.',
        'Guardar fotos reales en disco o en un almacén. Es lo que haría una galería de verdad (<a href="a11-album.html">A11</a>), y no cambia nada de lo que aquí se estudia.',
        'El catálogo vive en memoria: al reiniciar el origen las versiones vuelven a 1, y un navegador que guardó la <code>v=2</code> como inmutable tendrá bytes que ya no corresponden. Con versiones persistidas no pasa.'))

# ---------- 2
h3('paso-cabeceras', 'Paso 2. Cabeceras: el contrato con cualquier caché')
p(f'Nginx, el Worker y el navegador no saben nada de tus fotos. Solo leen cabeceras. <code>Cache-Control</code> dice cuánto dura <a href="{M04}#invalidacion">fresca</a> una copia y qué hacer cuando vence, y el <a href="{M02}#etag">ETag</a> permite preguntar "¿sigue siendo esta?" sin volver a bajarla.')
tl = [
    '<path class="sim-axis" d="M40 96 H730"/>',
    '<rect class="dg-ok" x="40" y="54" width="120" height="34" rx="6"/>',
    '<rect class="dg-warnbox" x="160" y="54" width="300" height="34" rx="6"/>',
    '<rect class="dg-box" x="460" y="54" width="270" height="34" rx="6"/>',
    text(100, 76, 'fresca', 'dg-label', 'middle'),
    text(310, 76, 'vencida: se entrega y se renueva', 'dg-label', 'middle'),
    text(595, 76, 'solo si el origen falla', 'dg-label', 'middle'),
    text(40, 114, '0 s', 'dg-tiny', 'middle'), text(160, 114, '60 s', 'dg-tiny', 'middle'),
    text(460, 114, '360 s', 'dg-tiny', 'middle'), text(730, 114, '86 460 s', 'dg-tiny', 'middle'),
    text(100, 36, 'max-age=60', 'dg-tiny dg-mono', 'middle'),
    text(310, 36, 'stale-while-revalidate=300', 'dg-tiny dg-mono', 'middle'),
    text(595, 36, 'stale-if-error=86400', 'dg-tiny dg-mono', 'middle'),
    text(40, 140, 'La escala no es proporcional. Las dos ventanas de gracia empiezan cuando vence max-age.', 'dg-small'),
]
add(figure(svg('a26f3', 770, 152, 'La vida de una copia de una imagen sin versión',
                'De 0 a 60 segundos la copia es fresca. De 60 a 360 puede entregarse vencida mientras se renueva. Hasta 86 460 segundos puede entregarse si el origen falla.', '\n'.join(tl)),
           '<b>Figura A26.3.</b> Lo que pide la URL sin <code>v</code>. Los 360 y 86 460 salen de sumar cada ventana a los 60 de <code>max-age</code>.'))
p('Con <code>?v=</code> el problema desaparece: cambiar la foto cambia la URL, así que la copia vieja no hay que retirarla, simplemente nadie la pide. Esa URL puede llevar <code>max-age=31536000, immutable</code>.')
add(f('java', J + 'ImagenController.java'))
ul(['<b>Lista cerrada de anchos.</b> Con un <code>w</code> libre, cualquiera crea entradas nuevas a voluntad y obliga al origen a generar cada una.',
    '<b>El 304 sale antes de <code>imagenes.obtener</code>.</b> Revalidar cuesta una comparación de texto.',
    '<b>El ETag es fuerte y no depende de la máquina que responde</b>, mientras todas las instancias usen la misma versión de Java. Si la compresión JPEG cambiara entre versiones, dos instancias darían bytes distintos con el mismo ETag.'])
add(f('java', J + 'Condicional.java'))
add(f('java', J + 'GaleriaController.java'))
p('La lista dura poco porque es lo que anuncia las versiones nuevas: cinco segundos frescos, treinta vencidos mientras se renueva. La página la lee y arma cada <code>&lt;img&gt;</code> con URLs inmutables.')
add(fold('Ver static/index.html', f('html', 'src/main/resources/static/index.html')))
add(why('Poco tiempo para lo que puede cambiar en la misma URL y un año para lo que lleva la versión en la URL.',
        'Un <code>max-age</code> largo para todo y purgar al cambiar. La purga llega a tu CDN, pero no a las cachés de los navegadores, que ya tienen su copia.',
        '<code>immutable</code> en una URL cuyo contenido sí cambia: no hay forma de retirar esa copia de los navegadores antes de que venza.'))

# ---------- 3
h3('paso-privado', 'Paso 3. Lo que nunca se comparte, y la administración')
p('<code>/privado/cuenta</code> responde distinto según la cookie. Una caché identifica una respuesta por su URL, no por quién pregunta: si la guarda, la siguiente persona recibe los datos de la anterior. El origen lo prohíbe con <code>private, no-store</code> y declara <code>Vary: Cookie</code>.')
add(figure(compare('a26f4', 'La misma URL con dos personas',
                   'Sin las cabeceras, la caché guarda la respuesta de Ana y se la entrega a Beto. Con private, no-store no guarda nada y cada petición llega al origen.',
                   ['Ana pide /privado/cuenta', 'La caché guarda la respuesta', 'Beto pide la misma URL', 'Beto recibe las favoritas de Ana'],
                   ['Ana pide /privado/cuenta', 'private, no-store: no se guarda', 'Beto pide la misma URL', 'El origen responde con lo de Beto'],
                   'Cabeceras copiadas de las imágenes', 'private, no-store'),
           '<b>Figura A26.4.</b> Es la falla 1. Con datos reales es una filtración, no un fallo de rendimiento.'))
add(f('java', J + 'CuentaController.java'))
p('La rama <code>bug</code> existe para provocar la falla desde fuera con <code>BUG_PRIVADO=true</code>. Ese código no tendría lugar en una aplicación real. Lo que sí es real es la forma del error: alguien reutiliza las cabeceras de un endpoint público.')
add(f('java', J + 'AdminController.java'))
p('El token se compara con <code>MessageDigest.isEqual</code>, que no termina antes cuando difiere el primer byte. Además, Nginx responde 404 a todo <code>/admin/</code>: la administración solo se alcanza por <code>:8081</code>.')
add(why('El origen declara qué es privado, y la CDN tiene además su propia regla para <code>/privado/</code> (paso 4).',
        'Confiar en una sola de las dos. Cada una es una línea que alguien puede borrar sin que ninguna prueba de la otra falle.',
        'Una ruta nueva con datos personales fuera de <code>/privado/</code> solo tiene la defensa del origen.'))

# ---------- 4
h3('paso-nginx', 'Paso 4. Nginx como caché')
p(f'<code>proxy_cache</code> convierte un proxy inverso en una caché en disco. <code>proxy_cache_path</code> reserva el directorio y una zona de memoria compartida con las claves. El nombre de cada archivo es el MD5 de la clave, y <code>levels=1:2</code> reparte los archivos en subdirectorios. {doc(NGX + "#proxy_cache_path", "proxy_cache_path")}')
cf = [
    box(20, 40, 250, 56, 'Clave', 'httporigen/img/1?w=640', 'edge'),
    box(320, 40, 140, 56, 'MD5', '32 caracteres hex', 'service'),
    box(510, 40, 240, 56, 'Archivo', 'fotos/c/29/…29c', 'cache'),
    edge('a26f5', 'M270 68 H318'), edge('a26f5', 'M460 68 H508'),
    '<rect class="dg-box" x="510" y="128" width="240" height="96" rx="8"/>',
    text(522, 150, 'cabecera de Nginx: hasta cuándo vale', 'dg-tiny'),
    text(522, 170, 'la clave, en texto', 'dg-tiny'),
    text(522, 190, 'cabeceras de la respuesta', 'dg-tiny'),
    text(522, 210, 'el cuerpo: el JPEG', 'dg-tiny'),
    edge('a26f5', 'M630 96 V126'),
    text(20, 150, 'El último carácter del MD5 nombra el primer directorio,', 'dg-small'),
    text(20, 170, 'y los dos anteriores, el segundo.', 'dg-small'),
]
add(figure(svg('a26f5', 770, 240, 'De la clave al archivo en disco',
                'La clave se pasa por MD5. El resultado da la ruta del archivo, con un directorio de un carácter y otro de dos. El archivo contiene la información de vigencia, la clave, las cabeceras y el cuerpo.', '\n'.join(cf)),
           '<b>Figura A26.5.</b> Una entrada de la caché es un archivo. Saberlo es lo que permite borrarla en el paso 6.'))
add(f('nginx', 'nginx/default.conf.template'))
ul(['La imagen oficial pasa los archivos de <code>/etc/nginx/templates</code> por <code>envsubst</code> al arrancar. Solo reemplaza variables de entorno que existen, así que <code>$uri</code> o <code>$host</code> quedan como están.',
    '<code>map $uri $es_privado</code> marca las rutas que no se comparten, y <code>map $http_x_purgar $refrescar</code> reconoce el token de purga.',
    '<code>include /etc/nginx/lab/modo.conf</code> trae las líneas que deciden el comportamiento. Las fallas cambian ese archivo y nada más.'])
add(f('nginx', 'nginx/modos/bueno.conf'))
add(table(['Directiva', 'Qué hace'], [
    ['<code>proxy_cache_key</code>', 'La identidad de una copia. Lleva la ruta y los parámetros. Es el valor por defecto, escrito para que se vea.'],
    ['<code>proxy_cache_valid 404 10s</code>', 'Cuánto guardar un 404, que llega sin cabeceras de caché. Para el resto manda <code>Cache-Control</code>, que tiene prioridad sobre esta directiva.'],
    ['<code>proxy_cache_revalidate</code>', 'Al vencer una copia, pregunta al origen con <code>If-None-Match</code>. Un 304 la renueva sin transferir el cuerpo.'],
    ['<code>proxy_cache_bypass</code>', 'Cuándo no responder desde la copia.'],
    ['<code>proxy_no_cache</code>', 'Cuándo no guardar la respuesta.'],
    ['<code>proxy_cache_lock</code>', 'Ante varios misses de la misma clave, deja pasar uno al origen y los demás esperan.'],
    ['<code>lock_timeout</code> y <code>lock_age</code>', 'Cuánto espera cada petición antes de ir al origen por su cuenta (sin guardar), y a los cuántos segundos se deja pasar otra porque la primera no termina. Los dos valen 5&#8239;s por defecto.'],
    ['<code>proxy_cache_use_stale</code>', 'En qué casos entregar una copia vencida: errores, demoras, 5xx del origen y mientras otra petición la está renovando.'],
    ['<code>proxy_cache_background_update</code>', 'Entrega la copia vencida y la renueva con una subpetición aparte.'],
]))
p(f'Lo que Nginx respeta sin configurar nada {doc(NGX + "#proxy_cache_valid", "documentación de Nginx")}: no guarda respuestas con <code>Set-Cookie</code> ni con <code>Vary: *</code>, obedece <code>Cache-Control</code> y <code>Expires</code>, y con otro valor de <code>Vary</code> guarda una copia distinta por cada valor de esa cabecera. También entiende <code>stale-while-revalidate</code> y <code>stale-if-error</code>, con menos prioridad que <code>proxy_cache_use_stale</code> {doc(NGX + "#proxy_cache_use_stale", "proxy_cache_use_stale")}.')
add(fold('Ver los cuatro modos rotos (se usan en las fallas)',
         f('nginx', 'nginx/modos/privada.conf'), f('nginx', 'nginx/modos/sin-variante.conf'),
         f('nginx', 'nginx/modos/sin-stale.conf'), f('nginx', 'nginx/modos/sin-lock.conf')))
add(why('Que mande el origen con sus cabeceras, y que Nginx añada solo lo que el origen no puede decir: el candado, la regla de privados y la purga.',
        '<code>proxy_ignore_headers Cache-Control</code> con tiempos puestos en Nginx. Funciona para un origen que no puedes cambiar, y deja de respetar <code>private</code>.',
        'Una respuesta sin <code>Cache-Control</code> y sin <code>proxy_cache_valid</code> para su código no se guarda, y el síntoma es un <code>MISS</code> eterno.'))

# ---------- 5
h3('paso-estados', 'Paso 5. Leer X-Cache-Status')
p('Levanta todo y pide dos veces la misma imagen. La cabecera <code>X-Cache-Status</code> dice de dónde salió cada respuesta.')
add(code('bash', "curl -s -o /dev/null -D - 'http://localhost:8080/img/1?w=320' | grep -i -E 'x-cache|etag|cache-control'\ncurl -s -o /dev/null -D - 'http://localhost:8080/img/1?w=320' | grep -i -E 'x-cache|etag|cache-control'"))
p('La primera tiene que decir <code>MISS</code> y la segunda <code>HIT</code>, con el mismo ETag. Pide con <code>-H \'If-None-Match: "f1-v1-w320"\'</code> y tiene que responder 304 sin cuerpo.')
add(table(['Estado', 'Qué pasó', '¿Tocó el origen?'], [
    ['<code>MISS</code>', 'No había copia.', 'Sí'],
    ['<code>HIT</code>', 'Copia fresca.', 'No'],
    ['<code>STALE</code>', 'Copia vencida, entregada porque el origen falló o porque la respuesta lo permite.', 'Se intentó o se está intentando'],
    ['<code>UPDATING</code>', 'Copia vencida, entregada mientras otra petición la renueva.', 'Esta petición no'],
    ['<code>REVALIDATED</code>', 'Estaba vencida y el origen dijo que no cambió.', 'Sí, con un 304'],
    ['<code>EXPIRED</code>', 'Estaba vencida y el origen mandó una nueva.', 'Sí'],
    ['<code>BYPASS</code>', 'Una regla mandó ignorar la copia.', 'Sí'],
]))
add(figure(seq('a26f6', 'Miss, hit y copia vencida con renovación por detrás',
                'La primera petición llega al origen. La segunda sale de la copia. Pasados 60 segundos, Nginx entrega la copia vencida y revalida por detrás con If-None-Match; el origen responde 304.',
                [('nav', 'Navegador'), ('ng', 'Nginx'), ('or', 'Origen')],
                [('nav', 'ng', 'GET /img/1?w=320', 'req'), ('ng', 'or', 'GET /img/1?w=320', 'req'),
                 ('or', 'ng', '200 + ETag', 'res'), ('ng', 'nav', '200 MISS', 'res'),
                 ('nav', 'ng', 'GET otra vez', 'req'), ('ng', 'nav', '200 HIT', 'res'),
                 ('cut', 'pasan más de 60 s'),
                 ('nav', 'ng', 'GET otra vez', 'req'), ('ng', 'nav', '200 STALE', 'res'),
                 ('ng', 'or', 'If-None-Match', 'async'), ('or', 'ng', '304', 'res')]),
           '<b>Figura A26.6.</b> Con <code>background_update</code>, quien pide justo después del vencimiento no paga la espera.'))
add(why('Publicar el estado de la caché en una cabecera.',
        'Deducirlo de los tiempos de respuesta, que en tu máquina casi no cambian.',
        'La cabecera delata cómo está armada tu infraestructura. En producción se suele dejar solo en los logs.'))

# ---------- 6
h3('paso-purga', 'Paso 6. Purgar sin pagar por la purga')
p(f'Nginx tiene <code>proxy_cache_purge</code>, pero solo en la versión comercial, NGINX Plus. {doc(NGX + "#proxy_cache_purge", "proxy_cache_purge")} En el Nginx libre no existe. Hay tres formas reales de retirar una copia, y sirven para cosas distintas.')
add(figure(flow('a26f7', 'Tres formas de retirar una copia',
                'Cambiar la URL con una versión deja la copia vieja sin pedidos. Renovar fuerza a Nginx a pedirla otra vez y reemplazarla. Borrar elimina el archivo.',
                [('URL con versión', 'nadie pide ya la vieja'), ('Renovar', 'bypass: pide y reemplaza'), ('Borrar', 'rm del archivo MD5')], layer='cache'),
           '<b>Figura A26.7.</b> Las tres actúan sobre tu Nginx. Ninguna toca lo que un navegador ya guardó.'))
add(f('bash', 'scripts/purgar.sh'))
add(f('bash', 'scripts/lib.sh'))
p('<b>Renovar</b> usa <code>proxy_cache_bypass</code>: cuando la petición trae el token, Nginx no responde desde la copia, va al origen y guarda lo que recibe. <b>Borrar</b> calcula el MD5 de la clave y elimina el archivo; sirve cuando el contenido ya no existe y no quieres ni la copia vencida. Pruébalo con la URL sin versión:')
add(code('bash', "source .env\ncurl -s -X POST -H \"X-Token: $LAB_TOKEN\" http://localhost:8081/admin/fotos/1/reemplazar; echo\ncurl -s -o /dev/null -D - 'http://localhost:8080/img/1?w=320' | grep -i -E 'x-cache|etag'\n./scripts/purgar.sh renovar '/img/1?w=320'\ncurl -s -o /dev/null -D - 'http://localhost:8080/img/1?w=320' | grep -i -E 'x-cache|etag'"))
p('Si todavía estaba fresca, la primera lectura sale con el ETag de <code>v1</code> aunque el origen ya va por <code>v2</code>. Después de renovar, sale <code>v2</code>. Cada ancho es una clave distinta: purgar una foto es purgar sus tres URLs.')
add(why('URLs con versión para las imágenes, y renovar o borrar solo para lo que no puede llevar versión.',
        'Un módulo de terceros que añada la purga: hay que compilar Nginx y mantenerlo al día.',
        'El script de borrado depende del formato de la clave y de <code>levels=1:2</code>. Si cambias uno sin cambiar el script, borra un archivo que no existe y no da error.'))

# ---------- 7
h3('paso-worker', 'Paso 7. Un Worker con la Cache API delante')
p(f'Un Worker es código que corre en el borde, antes de tu origen (<a href="{M28}#workers">M28</a>). Su Cache API guarda respuestas en la caché del centro de datos donde se está ejecutando: <b>no se replica</b> a los demás, y <code>cache.delete</code> solo borra la copia local. Tampoco usa la caché por niveles. {doc(CFC, "Cache API")} {doc(CFH + "#cache-api", "cómo funciona la caché")}')
dc = [
    box(20, 30, 210, 60, 'Centro de datos A', 'tiene la copia', 'edge'),
    box(280, 30, 210, 60, 'Centro de datos B', 'no la tiene', 'edge'),
    box(540, 30, 210, 60, 'Centro de datos C', 'no la tiene', 'edge'),
    box(280, 160, 210, 56, 'Tu origen', 'o tu Nginx', 'service'),
    edge('a26f8', 'M385 90 V158', label='miss', lx=398, ly=128, anchor='start'),
    edge('a26f8', 'M645 90 V188 H492', label='miss', lx=658, ly=128, anchor='start'),
    text(125, 120, 'put y delete: solo aquí', 'dg-small', 'middle'),
]
add(figure(svg('a26f8', 770, 232, 'La Cache API es local a cada centro de datos',
                'El centro A tiene la copia guardada por el Worker. Los centros B y C no la tienen y van al origen. Guardar y borrar afectan solo al centro donde corre el Worker.', '\n'.join(dc)),
           '<b>Figura A26.8.</b> Por eso una caché intermedia central, como tu Nginx, sigue haciendo falta detrás.'))
p('Dos cosas más que la API no hace y el código resuelve. Primero, <code>cache.put</code> y <code>cache.match</code> <b>no soportan</b> <code>stale-while-revalidate</code> ni <code>stale-if-error</code>: el Worker guarda la copia por más tiempo y anota hasta cuándo es fresca. Segundo, la clave es la URL que le des: si pasa tal cual la del navegador, <code>?basura=1</code> crea una entrada nueva cada vez.')
add(f('js', 'worker/src/clave.js'))
add(f('js', 'worker/src/cache.js'))
p('<code>ctx.waitUntil</code> deja que la respuesta salga ya y que el guardado o la renovación terminen después. <code>cache.match</code> entiende <code>If-None-Match</code> y devuelve un 304 cuando el ETag coincide.')
add(figure(seq('a26f9', 'El Worker: miss, hit y copia vencida',
                'Sin copia, el Worker pide a Nginx, responde y guarda con waitUntil. Con copia fresca responde solo. Con copia vencida dentro del margen entrega la vieja y renueva por detrás.',
                [('nav', 'Navegador'), ('wk', 'Worker'), ('ca', 'Cache API'), ('ng', 'Nginx')],
                [('nav', 'wk', 'GET /img/1?w=320', 'req'), ('wk', 'ca', 'match: nada', 'req'), ('wk', 'ng', 'fetch', 'req'),
                 ('ng', 'wk', '200', 'res'), ('wk', 'nav', '200 MISS', 'res'), ('wk', 'ca', 'put (waitUntil)', 'async'),
                 ('cut', 'más tarde, ya vencida'),
                 ('nav', 'wk', 'GET', 'req'), ('wk', 'ca', 'match: copia vieja', 'req'), ('wk', 'nav', '200 STALE', 'res'),
                 ('wk', 'ng', 'fetch (waitUntil)', 'async')]),
           '<b>Figura A26.9.</b> El mismo patrón de la figura A26.6, escrito a mano.'))
add(f('js', 'worker/src/index.js'))
add(fold('Ver r2.js (paso 8), package.json, wrangler.jsonc y .dev.vars.example',
         f('js', 'worker/src/r2.js'), f('json', 'worker/package.json'), f('json', 'worker/wrangler.jsonc'),
         f('bash', 'worker/.dev.vars.example')))
p('Arráncalo en otra terminal, con Compose arriba:')
add(code('bash', "cd worker\ncp .dev.vars.example .dev.vars   # y cambia PURGE_TOKEN\nnpm install\nnpm run dev\n# en otra terminal, dos veces:\ncurl -s -o /dev/null -D - 'http://localhost:8787/img/1?w=320&basura=1' | grep -i -E 'x-worker|cache-control'"))
p('La primera tiene que decir <code>X-Worker-Cache: MISS</code> y la segunda <code>HIT</code>, y lo mismo si cambias <code>basura</code>. El <code>Cache-Control</code> que ves es el del origen, no el que se usó para guardar.')
add(callout('def', 'Si lo despliegas', f'<p>No hace falta para terminar el proyecto. La documentación dice que la Cache API funciona en Workers con dominio propio, y que en el editor del panel y en las vistas previas del Playground sus operaciones no tienen efecto {DOC}. Tu <code>ORIGEN</code> tendría que ser una URL pública. Cloudflare tiene además <a href="https://developers.cloudflare.com/workers/cache/" rel="noopener">Workers Caching</a>, otro mecanismo que responde desde la caché sin ejecutar el Worker.</p><p>Los límites de la Cache API: objetos de hasta 512&#8239;MB, y 50 llamadas por petición en el plan gratis o 1&#8239;000 en el de pago, compartidas con las subpeticiones. <a href="https://developers.cloudflare.com/workers/platform/limits/#cache-api-limits" rel="noopener">Límites</a> {DOC}</p>'))
add(why('Cache API, con la clave <span class="no-autolink">normalizada</span> y el margen de vencimiento hecho a mano.',
        '<code>fetch</code> con la caché de Cloudflare, que sí usa la caché por niveles y es lo que la documentación recomienda cuando el Worker está delante de un origen. Con la Cache API ves y controlas cada paso, que es lo que se quiere aprender.',
        'Probar en local y creer que en producción hay una sola caché. Cada centro de datos tiene la suya, y la primera visita desde cada uno es un miss.'))

# ---------- 8
h3('paso-r2', 'Paso 8. R2 como origen de archivos')
p(f'R2 es el almacén de objetos de Cloudflare (<a href="{M09}#arquitectura">M09</a>). El Worker lo lee con un <i>binding</i>, sin credenciales en el código, y con <code>writeHttpMetadata</code> y <code>httpEtag</code> devuelve el tipo y el ETag del objeto. {doc("https://developers.cloudflare.com/r2/api/workers/workers-api-reference/", "API de R2 en Workers")}')
add(figure(flow('a26f10', 'Un objeto de R2 servido con caché delante',
                'El Worker busca en la Cache API. Si no está, lee el objeto del bucket, lo responde con su ETag y lo guarda.',
                [('GET /r2/foto.jpg', 'navegador'), ('cache.match', '¿hay copia?'), ('GALERIA.get', 'solo si no la hay'), ('put', 'guarda 300 s')], layer='db'),
           '<b>Figura A26.10.</b> La caché delante también ahorra lecturas del bucket.'))
p('El archivo <code>r2.js</code> está en el desplegable del paso 7. En local, Wrangler simula el bucket en disco. Sube una imagen tuya y pídela dos veces:')
add(code('bash', "cd worker\nnpx wrangler r2 object put a26-galeria/foto.jpg --file=../foto.jpg --content-type=image/jpeg --local\ncurl -s -o /dev/null -D - http://localhost:8787/r2/foto.jpg | grep -i -E 'x-worker|etag|content-type'"))
add(why('Un <code>max-age</code> fijo de 300&#8239;s para lo que sale de R2.',
        'Guardar el <code>Cache-Control</code> en los metadatos de cada objeto, que es lo mejor cuando unos cambian y otros no.',
        'Reemplazar un objeto con la misma clave deja la copia vieja hasta cinco minutos, y purgar solo alcanza al centro de datos que atiende la purga.'))
