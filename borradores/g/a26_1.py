# A26, parte 1: excusa, endpoints, dependencias e infraestructura.

add(objectives([
    'Escribir cabeceras que una caché entienda: <code>Cache-Control</code> con <code>max-age</code>, <code>stale-while-revalidate</code> y <code>stale-if-error</code>, un ETag fuerte que se calcula sin generar la respuesta, y el 304.',
    'Configurar <code>proxy_cache</code> de Nginx sabiendo qué hace cada línea: la clave, el candado de llenado, cuándo sirve una copia vencida y qué respuestas no guarda.',
    'Purgar sin NGINX Plus de tres maneras, y saber cuál usar: URLs con versión, renovar la copia o borrar su archivo.',
    'Poner un Worker con la Cache API delante de tu origen, hacer a mano el stale-while-revalidate que esa API no trae y servir objetos de R2.',
    'Provocar una fuga de datos privados, una clave sin variante, un origen caído y una estampida, y ver en cada una la línea que la evita.',
    'Juntar en el origen las peticiones simultáneas por lo mismo con <code>CompletableFuture</code> y un <code>Semaphore</code>, y probarlo con JUnit.',
]))

h2('excusa', 'La excusa')
p('Una galería tiene ocho fotos y cada una se pide en tres anchos. El origen dibuja y comprime la imagen en cada petición, que es el trabajo caro que en una aplicación real sería redimensionar un original. Con diez personas funciona. Con mil, el origen repite miles de veces exactamente el mismo cálculo y manda exactamente los mismos bytes, desde un solo lugar del mundo.',
  f'Una <a href="{M01}#cdn">CDN</a> resuelve las dos cosas: guarda la respuesta la primera vez y la entrega desde un punto cercano a quien pregunta (<a href="{M28}#cache">M28</a> cuenta cómo lo hace Cloudflare). La parte difícil no es guardar. Es decidir <b>qué</b> se puede compartir, <b>con qué clave</b>, <b>por cuánto tiempo</b> y <b>cómo se retira</b> cuando cambia. Este proyecto construye las dos cajas que toman esas decisiones: un Nginx que tú configuras y un Worker que tú escribes.')

W, H = 770, 250
arch = [
    box(20, 40, 120, 60, 'Navegador', 'tu máquina', 'client', 'navegador'),
    box(200, 40, 140, 60, 'Worker', ':8787', 'edge', 'worker'),
    box(410, 40, 140, 60, 'Nginx', ':8080', 'edge', 'cdn'),
    box(620, 40, 130, 60, 'Origen', ':8081', 'service', 'origen'),
    box(200, 160, 140, 52, 'R2', 'bucket local', 'db', 'r2'),
    box(410, 160, 140, 52, 'Caché', 'archivos en disco', 'cache', 'cache'),
    edge('a26f1', 'M140 70 H198'), edge('a26f1', 'M340 70 H408'), edge('a26f1', 'M550 70 H618'),
    edge('a26f1', 'M270 100 V158'), edge('a26f1', 'M480 100 V158'),
    text(270, 26, 'Cache API: la copia del borde', 'dg-tiny', 'middle'),
    text(480, 26, 'proxy_cache: la copia central', 'dg-tiny', 'middle'),
    text(685, 122, 'lo caro', 'dg-tiny', 'middle'),
    text(20, 238, 'Cada caja que acierta corta el camino: lo que está a su derecha no se entera.', 'dg-small'),
]
add(figure(svg('a26f1', W, H, 'Arquitectura de la CDN casera',
                'El navegador pide al Worker, que guarda copias con la Cache API y puede leer objetos de R2. Si no tiene la copia, pide a Nginx, que guarda archivos en disco. Solo cuando Nginx tampoco la tiene, la petición llega al origen en Spring Boot.',
                '\n'.join(arch)),
           '<b>Figura A26.1.</b> Dos cachés en fila antes del origen. Puedes usar el proyecto sin el Worker: el navegador también habla con Nginx en <code>:8080</code>.', arch=True))
p(f'La forma se parece a la de una CDN grande, con un borde cerca del usuario y una caché intermedia que protege al origen (<a href="{M28}#cache">caché por niveles</a>). Se parece {REF}: aquí todo vive en tu máquina, así que no hay distancia que ganar. Lo que sí es real es cada decisión sobre claves, cabeceras y vencimientos.')

h2('endpoints', 'Los endpoints')
p('El origen los atiende en <code>:8081</code>. Nginx, en <code>:8080</code>, deja pasar todos menos <code>/admin/</code>.')
add('<div class="table-wrap">\n<table class="t pj-ep">\n<thead><tr><th>Método y ruta</th><th>Qué hace y su Cache-Control</th><th>Respuestas</th></tr></thead>\n<tbody>\n')
for m, ruta, que, cc, st in [
    ('GET', '/fotos', 'La lista de la galería, con la URL con versión de cada foto.', '<code>public, max-age=5</code>,<br><code>stale-while-revalidate=30</code>', '200, 304'),
    ('GET', '/img/{id}?w=', 'La imagen en 320, 640 o 1200 píxeles de ancho.', '<code>public, max-age=60</code>,<br><code>stale-while-revalidate=300</code>,<br><code>stale-if-error=86400</code>', '200, 304, 400, 404'),
    ('GET', '/img/{id}?w=&v=', 'La misma, pidiendo una versión concreta.', '<code>public, max-age=31536000, immutable</code>', '200, 304, 400, 404'),
    ('GET', '/privado/cuenta', 'Las favoritas de quien dice la cookie <code>usuario</code>.', '<code>no-store, private</code>', '200, 401'),
    ('POST', '/admin/fotos/{id}/reemplazar', 'Sube la versión de la foto: cambia su contenido.', 'Sin caché', '200, 401, 404'),
    ('GET', '/admin/contadores', 'Cuántas peticiones y renders llegaron al origen.', 'Sin caché', '200, 401'),
    ('DELETE', '/admin/contadores', 'Los pone en cero.', 'Sin caché', '204, 401'),
]:
    add(f'<tr><td><span class="ep-method" data-m="{m}">{m}</span><code>{ruta}</code></td><td>{que}<br>{cc}</td><td>{st}</td></tr>\n')
add('</tbody>\n</table>\n</div>\n')
p('El Worker expone además <code>GET /r2/{clave}</code>, que sirve un objeto del bucket, y <code>POST /_purgar?url=</code>, que borra una copia con el token en <code>X-Token</code>.')
add(callout('tradeoff', 'La cookie no es autenticación', '<p>Cualquiera puede mandar <code>usuario=ana</code>. Está así para que la fuga de la falla 1 se vea con dos comandos de <code>curl</code>. En una aplicación real, la identidad sale de una sesión firmada o guardada en el servidor, como en <a href="a12-sesiones.html">A12</a>.</p>'))

h2('dependencias', 'Dependencias')
add(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code>', 'El origen: controladores, cabeceras HTTP y el archivo estático de la galería. Las imágenes se dibujan con <code>java.awt</code> y <code>javax.imageio</code>, que vienen con el JDK.'],
    ['<code>spring-boot-starter-webmvc-test</code> (test)', 'JUnit, AssertJ y el arranque del contexto en un puerto real.'],
    ['<code>gatling-charts-highcharts</code> (test)', 'La carga de "Cómo comprobar".'],
    ['<code>wrangler</code> (npm, en <code>worker/</code>)', 'Corre el Worker en tu máquina, con la Cache API y R2 simulados, y lo despliega si quieres.'],
]))
p(f'No hay base de datos ni Testcontainers: el catálogo vive en memoria porque lo que se estudia está delante. Las versiones se comprobaron el 28 de diciembre de 2026 en Maven Central, npm, nginx.org y Docker Hub: Spring Boot 4.1.1 (el de las demás guías; ya existe la 4.2), Java 25, Gatling 3.17.0 con su <span class="no-autolink">plugin</span> 4.23.0, Nginx 1.30.9 (la rama estable) y Wrangler 4.177.0, que pide Node 22.19 o superior. {DOC}')
add(fold('Ver el pom.xml completo', f('xml', 'pom.xml')))

h2('infraestructura', 'La infraestructura')
p('Docker Compose levanta el origen y Nginx. El Worker corre aparte, con Wrangler. Crea el proyecto Java con Spring Initializr, como en <a href="a00-laboratorio.html">A00</a>, y reemplaza el pom. Los scripts son de bash: en Windows, córrelos en Git Bash. Los puertos 8080, 8081 y 8787 tienen que estar libres.')
add(code('bash', '''a26-cdn/
├── pom.xml, compose.yaml, Dockerfile, .env.example, .gitignore, .gitattributes
├── nginx/
│   ├── default.conf.template
│   └── modos/              bueno, privada, sin-variante, sin-stale, sin-lock (.conf)
├── src/main/java/lab/cdn/  el origen
├── src/main/resources/     application.yaml y static/index.html
├── src/test/java/lab/cdn/  pruebas y GaleriaSimulation
├── worker/                 package.json, wrangler.jsonc, .dev.vars.example y src/
└── scripts/                lib.sh, falla1 a falla4 y purgar.sh'''))
add(f('yaml', 'compose.yaml'))
ul(['El <b>origen</b> publica <code>:8081</code> solo para que puedas compararlo con la CDN y administrarlo. En producción, el origen no debería aceptar tráfico que no venga de la CDN.',
    'El <b>healthcheck</b> del origen abre un socket con bash porque la imagen de Java no trae <code>curl</code> garantizado. El de Nginx pide <code>/salud</code> con el <code>wget</code> de Alpine.',
    'La caché de Nginx no tiene volumen a propósito: recrear el contenedor la vacía, y cada experimento empieza de cero.'])
add(f('dockerfile', 'Dockerfile'))
add(f('bash', '.env.example'))
add(fold('Ver .gitignore y .gitattributes', f('bash', '.gitignore'), f('bash', '.gitattributes')))
p('Para levantarlo todo la primera vez:')
add(code('bash', 'cp .env.example .env        # y cambia LAB_TOKEN\n./mvnw package              # compila, prueba y deja el jar en target/\ndocker compose up -d --build --wait'))
