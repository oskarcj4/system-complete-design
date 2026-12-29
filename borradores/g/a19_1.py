# Objetivos, excusa, endpoints, dependencias e infraestructura.
add(objectives([
    'Correr las pruebas con un PostgreSQL de verdad en GitHub Actions, con Testcontainers y sin declarar servicios.',
    'Publicar en GHCR una imagen por capas, escaneada antes con Trivy, y referirla por su digest.',
    'Dar a cada job solo los permisos que usa y fijar cada acción por el SHA de su commit.',
    'Desplegar con Argo CD en un k3s local que solo hace conexiones de salida, y volver atrás con <code>git revert</code>.',
    'Apagar un pod con trabajo en vuelo sin perderlo, y probarlo con JUnit.',
]))

add('<h2 id="excusa">La excusa</h2>\n')
add('<p>Tienes un servicio chico que recibe <b>encargos</b>: trabajos que tardan entre unos milisegundos y diez segundos. Hoy lo despliegas a mano: compilas, construyes la imagen, la subes y cambias la versión en el clúster. Cada paso puede saltarse, y un viernes alguien despliega sin correr las pruebas.</p>\n')
add('<p>La meta: que un <code>git push</code> a <code>main</code> baste. El pipeline prueba, construye, escanea y publica; después anota en Git qué imagen quiere que corra. Un controlador dentro del clúster, <a href="https://argo-cd.readthedocs.io/">Argo CD</a>, lee Git y hace que el clúster se parezca a lo que dice. Eso es <b>GitOps</b>: Git describe el estado deseado, y un proceso lo compara con el real todo el tiempo.</p>\n')

aid = 'a19f1'
b = [
    box(20, 20, 130, 56, 'Tu máquina', 'git push', 'client', 'dev'),
    box(230, 20, 150, 56, 'GitHub', 'repositorio', 'external', 'git'),
    box(470, 20, 150, 56, 'Actions', 'probar, escanear', 'service', 'ci'),
    box(470, 130, 150, 56, 'GHCR', 'imagen @sha256', 'external', 'ghcr'),
    f'<rect class="dg-frame" x="20" y="220" width="730" height="120" rx="10"/>',
    text(738, 240, 'Tu clúster k3s (solo en 127.0.0.1)', 'dg-group', 'end'),
    box(60, 256, 150, 60, 'Argo CD', 'lee y aplica', 'service', 'argo'),
    box(310, 256, 150, 60, 'encargos', '2 pods', 'service', 'app'),
    box(560, 256, 150, 60, 'PostgreSQL', '1 pod', 'db', 'pg'),
    edge(aid, 'M150 48 H228'),
    edge(aid, 'M380 36 H468'),
    edge(aid, 'M468 62 H382', label='digest', lx=425, ly=78),
    edge(aid, 'M545 76 V128', label='push', lx=556, ly=108, anchor='start'),
    edge(aid, 'M135 256 V120 H290 V78', label='clona (cada 2 a 3 min)', lx=142, ly=112, anchor='start'),
    edge(aid, 'M210 286 H308', label='aplica', lx=259, ly=278),
    edge(aid, 'M460 286 H558'),
    edge(aid, 'M385 256 V210 H545 V188', label='descarga', lx=465, ly=204),
]
add(fig(svg(aid, 770, 356, 'Del commit al clúster',
            'Desde tu máquina haces git push a GitHub. Actions prueba, escanea y publica la imagen en GHCR, y vuelve a escribir en el repositorio el digest. Argo CD, dentro del clúster local, clona el repositorio y aplica los manifiestos; los pods descargan la imagen de GHCR y usan PostgreSQL. Todas las flechas que cruzan el borde del clúster salen de él.', '\n'.join(b)),
        'Todas las flechas que cruzan el borde del clúster nacen adentro: Argo CD clona y los nodos descargan. GitHub nunca llama a tu máquina, así que no hay que abrir ningún puerto ni darle credenciales del clúster al pipeline.', True))

add(table(['#', 'De → a', 'Qué viaja', 'Con qué permiso'], [
    ['1', 'Tu máquina → GitHub', 'commits, por HTTPS', 'tu cuenta'],
    ['2', 'Actions → GHCR', 'capas de la imagen', '<code>GITHUB_TOKEN</code> con <code>packages: write</code>'],
    ['3', 'Actions → repositorio', 'un commit que cambia el digest', '<code>GITHUB_TOKEN</code> con <code>contents: write</code>'],
    ['4', 'Argo CD → GitHub', 'clonar', 'ninguno: el repositorio es público'],
    ['5', 'Nodo → GHCR', 'descargar la imagen', 'un token tuyo de solo lectura'],
]))

add('<h2 id="endpoints">Los endpoints</h2>\n')
add('<p>La aplicación es a propósito pequeña: lo que se estudia es cómo llega al clúster. Tiene un detalle que importa después, un trabajo que dura.</p>\n')
add('<div class="table-wrap">\n<table class="t pj-ep">\n<thead><tr><th>Método y ruta</th><th>Qué hace</th><th>Respuestas</th></tr></thead>\n<tbody>\n'
    '<tr><td><span class="ep-method" data-m="POST">POST</span><code>/api/encargos</code></td><td>Crea un encargo y hace el trabajo dentro del request.</td><td>201, 400</td></tr>\n'
    '<tr><td><span class="ep-method" data-m="GET">GET</span><code>/api/encargos/{id}</code></td><td>En qué estado está.</td><td>200, 404</td></tr>\n'
    '<tr><td><span class="ep-method" data-m="GET">GET</span><code>/api/version</code></td><td>Qué commit y qué pod contestan.</td><td>200</td></tr>\n'
    '<tr><td><span class="ep-method" data-m="GET">GET</span><code>/actuator/health/readiness</code></td><td>Para Kubernetes: puede recibir tráfico.</td><td>200, 503</td></tr>\n'
    '</tbody>\n</table>\n</div>\n')
add('''<div class="endpoint">
<div class="ep-head"><span class="ep-method" data-m="POST">POST</span><code class="ep-path">/api/encargos</code></div>
<p class="ep-desc">El "trabajo" es esperar <code>duracionMs</code>, entre 1 y 10&#8239;000. Sirve para tener requests en vuelo cuando se apaga un pod.</p>
<div class="ep-body">
<p class="ep-sec">Request</p>
<pre data-lang="http"><code>POST /api/encargos HTTP/1.1
Host: localhost:8080
Content-Type: application/json

{"duracionMs": 500}</code></pre>
<p class="ep-sec">Respuesta 201</p>
<pre data-lang="json"><code>{"id": 1, "duracionMs": 500, "estado": "hecho", "tomadoPor": "encargos-…"}</code></pre>
<p class="ep-sec">Códigos de respuesta</p>
<ul class="ep-responses">
<li><span class="st st--2xx">201</span><span>Hecho, con <code>Location</code>.</span></li>
<li><span class="st st--4xx">400</span><span><code>duracionMs</code> fuera de rango.</span></li>
</ul>
</div>
</div>
''')

add('<h2 id="dependencias">Dependencias</h2>\n')
add(table(['Dependencia', 'Para qué'], [
    ['<code>spring-boot-starter-webmvc</code>', 'La API REST sobre Tomcat.'],
    ['<code>spring-boot-starter-validation</code>', 'Rechazar un <code>duracionMs</code> fuera de rango con 400.'],
    ['<code>spring-boot-starter-actuator</code>', 'Las pruebas de vida y de preparación que usa Kubernetes.'],
    ['<code>spring-boot-starter-jdbc</code>, <code>postgresql</code>', 'Hikari y <code>JdbcClient</code>: SQL a la vista.'],
    ['<code>spring-boot-starter-flyway</code>, <code>flyway-database-postgresql</code>', 'Crear la tabla al arrancar.'],
    ['<code>spring-boot-starter-webmvc-test</code>, <code>spring-boot-testcontainers</code>, <code>testcontainers-postgresql</code> (test)', 'JUnit y un PostgreSQL 18 que se crea para las pruebas.'],
    ['<code>gatling-charts-highcharts</code> (test)', 'Carga mientras despliegas.'],
]))
add(plegado('Ver el pom.xml completo', arch('xml', 'pom.xml')))

add('<h2 id="infraestructura">La infraestructura</h2>\n')
add('<p>Necesitas JDK 25, Docker, Git, <code>kubectl</code> (1.36, 1.37 o 1.38: no más de una versión menor de distancia del servidor ' + DOC + '), Maven una sola vez para crear el wrapper, y una cuenta de GitHub. Las versiones se revisaron el 28 de diciembre de 2026 en las páginas de releases de cada proyecto, en Maven Central y en Docker Hub ' + DOC + '.</p>\n')
add(table(['Pieza', 'Versión', 'Cómo se fija'], [
    ['Spring Boot', '4.2.1', 'El <code>parent</code> del pom'],
    ['Gatling y su <span class="no-autolink">plugin</span>', '3.17.0 y 4.23.0', 'Propiedades del pom'],
    ['actions/checkout', '7.0.1', 'SHA <code>3d3c42e5…</code>'],
    ['actions/setup-java', '6.3.0', 'SHA <code>d1374f8a…</code>'],
    ['Trivy', '0.77.0', 'Etiqueta de la imagen <code>aquasec/trivy</code>'],
    ['k3s', 'v1.37.4+k3s1 (canal estable)', 'Etiqueta de la imagen <code>rancher/k3s</code>'],
    ['Argo CD', '3.6.7, probado con Kubernetes 1.34 a 1.37', 'La URL del manifiesto de instalación'],
    ['PostgreSQL y Java', '<code>postgres:18</code>, <code>eclipse-temurin:25-jre</code>', 'Versión mayor'],
]))
add('<p>Así queda el repositorio:</p>\n')
add(code('text', '''a19-gitops/
├── pom.xml, Dockerfile, .dockerignore, .gitignore, .gitattributes
├── mvnw, mvnw.cmd, .mvn/          # el wrapper, lo genera Maven (paso 1)
├── .github/workflows/ci.yml       # el pipeline
├── cluster/compose.yaml           # k3s en tu máquina
├── deploy/
│   ├── app/                       # lo que Argo CD aplica
│   │   ├── kustomization.yaml
│   │   ├── namespace.yaml
│   │   ├── postgres.yaml
│   │   └── app.yaml
│   └── argocd/application.yaml    # qué carpeta mirar (se aplica una vez)
├── scripts/vigilar.sh
└── src/
    ├── main/java/lab/encargos/    # 6 clases
    ├── main/resources/            # application.yaml y db/migration/
    └── test/java/lab/encargos/    # pruebas y la simulación de Gatling'''))
add(arch('yaml', 'cluster/compose.yaml'))
cid = 'a19f2'
add(fig(compare(cid, 'Qué se publica fuera del contenedor de k3s',
                'A la izquierda, publicar los puertos en 0.0.0.0 los deja al alcance de toda la red local. A la derecha, con 127.0.0.1 solo responde tu máquina, y Argo CD no publica ningún puerto: se entra con port-forward.',
                ['"6443:6443"  (equivale a 0.0.0.0)', 'Cualquiera en tu Wi-Fi llega al API', 'Argo CD con un Ingress público', 'El pipeline necesita un kubeconfig'],
                ['"127.0.0.1:6443:6443"', 'Solo tu máquina llega al API', 'Argo CD sin puerto: port-forward', 'El pipeline no conoce el clúster'],
                'Abierto', 'Cerrado'),
        'Un clúster local no necesita ser visible. Publicar en <code>127.0.0.1</code> es la diferencia entre un laboratorio y un servidor de Kubernetes ofrecido a tu red.'))
add(why('Un k3s de un solo nodo en Docker Compose, con volumen propio y healthcheck: <code>docker compose up -d --wait</code> vuelve cuando el API responde. ServiceLB, que trae k3s, publica el Service de la app en el 8080 del nodo, y por eso se apaga Traefik: aquí no hay rutas que repartir.',
        'Un clúster en la nube, que cuesta dinero y habría que proteger, y los tres nodos de <a href="a07-kubernetes.html#paso-cluster">A07</a>: aquí no se drena ningún nodo. También un registro local como el de A07, porque el pipeline corre en GitHub y no puede empujar a tu máquina.',
        'k3s necesita <code>privileged</code>: el contenedor tiene tanto poder como Docker. No corras en él imágenes que no conoces.'))
