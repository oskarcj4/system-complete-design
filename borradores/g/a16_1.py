"""Objetivos, excusa, endpoints, dependencias e infraestructura."""
from a16_base import *


def parte():
    o = []
    a = o.append
    a('''<section class="objectives" data-toc="skip" aria-labelledby="obj">
<h2 class="plain" id="obj">Al terminar podrás</h2>
<ul>
<li>Hacer búsqueda de texto en español dentro de PostgreSQL, con <code>tsvector</code>, un índice GIN y <code>pg_trgm</code> para las erratas, y decir dónde deja de alcanzar.</li>
<li>Mantener una copia en Elasticsearch desde una outbox sin perder cambios, aunque lleguen repetidos, en desorden o con el servidor caído.</li>
<li>Armar un analizador para español, un autocompletado y una relevancia que puedas explicar pieza por pieza.</li>
<li>Cambiar el mapping sin cortar el servicio y sin perder las escrituras que llegan mientras tanto, y volver atrás con una sola petición.</li>
<li>Rellenar un índice con varios hilos, con un límite de trabajo en vuelo, un plazo y pruebas que provocan las fallas.</li>
</ul>
</section>
''')

    a('<h2 id="excusa">La excusa</h2>\n')
    a('<p>Un sitio de recetas. Las personas escriben "zanahorria", buscan "limon" y esperan encontrar "limones", y ven sugerencias mientras todavía teclean. La primera versión es un <code>LIKE</code>, y no hace nada de eso. La segunda es la búsqueda de PostgreSQL, que hace casi todo. La tercera es Elasticsearch, y ahí aparece el problema de verdad: ahora hay <b>dos copias</b> de cada receta, en dos sistemas que no comparten una transacción.</p>\n')
    a('<ul>\n<li><b>La escritura a medias.</b> La base guardó la receta y el proceso murió antes de indexarla.</li>\n<li><b>El orden.</b> Dos cambios de la misma receta llegan al índice al revés.</li>\n<li><b>El índice que hay que rehacer.</b> Cambias el analizador y los documentos viejos no se vuelven a analizar solos.</li>\n<li><b>El servidor caído.</b> Elasticsearch no responde y alguien está publicando una receta.</li>\n</ul>\n')
    a('<p>La regla del proyecto es corta: <b>PostgreSQL es la verdad y el índice es una copia que se puede borrar y rehacer</b>. Lo que es un <dfn data-term="indice-invertido">índice invertido</dfn> y por qué un buscador lo necesita está en <a href="../modules/m30-twitter.html#busqueda">M30</a>.</p>\n')

    def arq(f):
        return [
            caja(20, 70, 120, 62, 'tú', ['curl, scripts'], 'client'),
            caja(200, 70, 150, 62, 'api :8080', ['escribir y buscar'], 'service'),
            caja(200, 196, 150, 62, 'relay', ['dentro de la api'], 'service'),
            caja(420, 16, 130, 52, 'PgBouncer', ['transaction'], 'queue'),
            caja(610, 16, 140, 62, 'PostgreSQL 18', ['recetas, outbox'], 'db'),
            caja(610, 188, 140, 78, 'Elasticsearch', ['alias recetas', 'recetas-v1, v2'], 'db'),
            flecha(f, 'M142 101 H196', 'HTTP', 169, 93),
            flecha(f, 'M352 84 L416 50', 'JDBC', 372, 58),
            flecha(f, 'M552 42 H606'),
            flecha(f, 'M352 112 L606 204', 'buscar', 480, 148),
            flecha(f, 'M275 134 V192', 'mismo proceso', 322, 168),
            flecha(f, 'M352 232 H606', 'bulk con versión externa', 480, 224),
            flecha(f, 'M350 208 L470 72', 'lee la outbox', 438, 184, True),
        ]
    a(fig(dibujo(282, 'Las piezas del buscador',
                 'Tú llamas a la api. La api escribe y busca en PostgreSQL por PgBouncer, y busca en Elasticsearch a través del alias recetas. El relay, que corre dentro de la api, lee la outbox de PostgreSQL y envía las recetas a Elasticsearch con un bulk y la versión externa.', arq),
          'Las escrituras solo tocan PostgreSQL. El relay lleva la copia a Elasticsearch, y las búsquedas pasan por el alias <code>recetas</code>.'))

    a(aviso('prod', 'En producción real', f'El ejemplo usa un Elasticsearch de un solo nodo, sin TLS y con el usuario <code>elastic</code>, que puede todo. Sirve para aprender en tu máquina y nada más. En producción van varios nodos, TLS, un usuario por proceso con solo sus índices y copias (snapshots) {REF}.'))

    a('<h2 id="endpoints">Los endpoints</h2>\n')
    filas = [
        ('POST', '/recetas', 'Crea una receta. El trigger encola su indexado en la misma transacción.', '201, 400'),
        ('GET', '/recetas/{id}', 'Lee de PostgreSQL.', '200, 404'),
        ('PUT', '/recetas/{id}', 'Reemplaza la receta. Sube su <code>version</code>.', '200, 400, 404'),
        ('POST', '/recetas/{id}/valoraciones', 'Suma una valoración. Es la escritura concurrente de las pruebas.', '204, 404'),
        ('DELETE', '/recetas/{id}', 'Marca la receta como borrada.', '204, 404'),
        ('GET', '/buscar', 'Busca. <code>motor=auto|pg|es</code>.', '200, 400, 503'),
        ('GET', '/sugerir', 'Completa lo que se lleva escrito.', '200, 400'),
        ('GET', '/admin/estado', 'Índices, cola pendiente y eventos muertos.', '200, 401'),
        ('POST', '/admin/indices', 'Crea un índice nuevo y lo rellena.', '200, 401, 409, 503'),
        ('POST', '/admin/indices/{n}/activar', 'Mueve el alias.', '204, 409'),
        ('DELETE', '/admin/indices/{n}', 'Deja de escribir en un índice y lo borra. El activo no se puede retirar.', '204, 409'),
        ('POST', '/admin/reintentar', 'Reencola lo que agotó sus intentos.', '200'),
    ]
    a(tabla(['Método y ruta', 'Qué hace', 'Respuestas'],
            [(f'<span class="ep-method" data-m="{m}">{m}</span><code>{r}</code>', d, s) for m, r, d, s in filas], 't pj-ep'))

    a('''<div class="endpoint">
<div class="ep-head"><span class="ep-method" data-m="GET">GET</span><code class="ep-path">/buscar</code></div>
<p class="ep-desc">Parámetros: <code>q</code> (1 a 100 caracteres), <code>dieta</code>, <code>max_min</code>, <code>size</code> (1 a 50) y <code>motor</code>. Con <code>auto</code>, si Elasticsearch no responde, contesta PostgreSQL y lo dice.</p>
<div class="ep-body">
<p class="ep-sec">Request</p>
<pre data-lang="http"><code>GET /buscar?q=zanahorria&amp;dieta=vegetariana&amp;size=3 HTTP/1.1
Host: localhost:8080</code></pre>
<p class="ep-sec">Respuesta 200 (la forma; los valores dependen de tus datos)</p>
<pre data-lang="json"><code>{"motor": "es", "degradado": false, "resultados": [
  {"id": 7, "titulo": "…", "dieta": "vegetariana", "minutos": 40, "puntos": 0.0, "fragmento": "… [zanahoria] …"}
]}</code></pre>
<p class="ep-sec">Códigos de respuesta</p>
<ul class="ep-responses">
<li><span class="st st--2xx">200</span><span>Con <code>degradado: true</code> si respondió PostgreSQL porque Elasticsearch no pudo.</span></li>
<li><span class="st st--4xx">400</span><span>Falta <code>q</code>, <code>size</code> pasa de 50 o un parámetro no es de la lista.</span></li>
<li><span class="st st--5xx">503</span><span>Se pidió <code>motor=es</code> y Elasticsearch no responde.</span></li>
</ul>
</div>
</div>
''')

    a('<h2 id="dependencias">Dependencias</h2>\n')
    a('<p>Spring Boot 4.1.1 con Java 25, como en A28. Las versiones de esta tabla se comprobaron en Maven Central y Docker Hub el 28 de diciembre de 2026. Spring Boot 4.2 ya está publicado; la guía se queda en 4.1.1 para usar la misma base que las anteriores.</p>\n')
    a(tabla(['Dependencia', 'Versión', 'Para qué'], [
        ('<code>spring-boot-starter-webmvc</code>, <code>-validation</code>', 'la de Boot', 'La API y la validación de parámetros.'),
        ('<code>spring-boot-starter-jdbc</code>, <code>-flyway</code>, <code>flyway-database-postgresql</code>, <code>postgresql</code>', 'la de Boot', '<code>JdbcClient</code>, transacciones y migraciones.'),
        ('<code>spring-boot-starter-elasticsearch</code>', 'trae <code>elasticsearch-java</code> 9.4.5', 'El cliente oficial. No se usa Spring Data: las consultas y la versión externa quedan a la vista.'),
        ('<code>testcontainers-postgresql</code>, <code>testcontainers-elasticsearch</code>', '2.0.5', 'Un PostgreSQL y un Elasticsearch de verdad en las pruebas.'),
        ('<code>gatling-charts-highcharts</code>, <code>gatling-maven-plugin</code>', '3.17.0 y 4.23.0', 'La prueba de carga.'),
        ('Imagen de Elasticsearch', '9.4.10', 'La misma serie menor que el cliente.'),
        ('Imágenes de PostgreSQL y PgBouncer', '18.7 y v1.26.2-p0', 'La base y el pooler.'),
    ]))
    a(archivo('pom.xml', 'xml', 'Ver el pom.xml completo'))

    a('<h2 id="infraestructura">La infraestructura</h2>\n')
    a('<p>Crea una carpeta <code>a16-busqueda</code> con este árbol. Los scripts son de shell: en Windows, córrelos en Git Bash. Los puertos son 5436, 6435 y 9201, para no chocar con los de otras guías; la api usa el 8080.</p>\n')
    a(codigo('shell', '''
a16-busqueda/
├── pom.xml, compose.yaml, Dockerfile, .env.example, .gitignore, .gitattributes
├── db/init/                    10-roles.sh
├── src/main/java/lab/recetas/  RecetasApplication
│   ├── receta/                 Receta, RecetaNueva, Recetas, RecetaController
│   ├── busqueda/               Filtros, Acierto, Respuesta, BuscadorPostgres, BuscadorElastic, BusquedaController
│   ├── indice/                 Documento, Indice, IndiceElastic, Administrador, Destinos, Relay
│   ├── admin/                  Relleno, RellenoSecuencial, RellenoParalelo, Reindexador, AdminController
│   └── web/                    FiltroAdmin, Errores
├── src/main/resources/         application.yaml, db/migration/ (V1, V2), es/ (recetas-v1.json, recetas-v2.json)
├── src/test/                   java/lab/recetas/ (pruebas y carga/), resources/roles.sql
└── scripts/                    semilla.sql, lib.sh, buscar.sh, admin.sh'''))
    a(archivo('compose.yaml', 'yaml'))
    a(porque(
        'Cuatro servicios, cada uno con su healthcheck. La api no espera a Elasticsearch para arrancar, porque tiene que funcionar sin él. <code>action.auto_create_index=false</code> para que un nombre mal escrito falle en lugar de crear un índice con un mapping inventado.',
        'Kibana, que ayuda a mirar pero suma un proceso pesado: aquí alcanza con <code>curl</code>. Un clúster de tres nodos, que no cambia nada de lo que se estudia y pide varios gigas más.',
        'Elasticsearch es el que más memoria pide. Si el contenedor muere con código 137, dale más memoria a Docker. Si en Linux o WSL el log dice que <code>vm.max_map_count</code> es muy bajo, súbelo a 262144. Y con el disco casi lleno, Elasticsearch puede pasar los índices a solo lectura.'))
    a(archivo('.env.example', 'shell'))
    a(codigo('shell', '''
cp .env.example .env
for v in DB_OWNER_PASSWORD DB_APP_PASSWORD ELASTIC_PASSWORD ADMIN_TOKEN; do echo "$v=$(openssl rand -hex 16)"; done'''))
    a('<p>Pega las cuatro líneas en <code>.env</code> en lugar de las de ejemplo. Si falta <code>.env</code>, el compose usa <code>solo-local</code> como contraseña: sirve para que arranque en tu máquina y en ningún otro sitio. Los scripts sí necesitan el archivo.</p>\n')
    a(archivo('db/init/10-roles.sh', 'shell'))
    a(archivo('.gitignore', 'shell'))
    a(archivo('.gitattributes', 'shell'))
    a(archivo('Dockerfile', 'dockerfile'))
    a(archivo('src/main/resources/application.yaml', 'yaml'))
    return ''.join(o)
