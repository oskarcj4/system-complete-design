# Paso a paso.
add('<h2 id="paso-a-paso">Paso a paso</h2>\n')

# ---------------------------------------------------------------- 1
add('<h3 id="paso-servicio">Paso 1. El servicio y su tabla</h3>\n')
add('<p>Crea la carpeta <code>a19-gitops</code> con el <code>pom.xml</code> de arriba y estos archivos. La tabla <code>encargos</code> es la única estructura de datos del proyecto, y ya trae las columnas que la versión con hilos va a necesitar.</p>\n')
add('''<figure class="schema">
<figcaption class="schema-head"><code class="schema-name">encargos</code><span class="schema-chip">PostgreSQL</span><span class="badge badge--ref">Diseño de referencia</span></figcaption>
<div class="table-wrap">
<table class="t t--schema">
<thead><tr><th>Campo</th><th>Tipo</th><th>Restricciones</th><th>Para qué</th></tr></thead>
<tbody>
<tr><td><code>id</code><span class="key">PK</span></td><td>bigint</td><td>identidad</td><td>Orden de llegada.</td></tr>
<tr><td><code>duracion_ms</code></td><td>integer</td><td>1 a 10&#8239;000</td><td>Cuánto dura el trabajo.</td></tr>
<tr><td><code>estado</code></td><td>text</td><td>pendiente, en_curso, hecho</td><td>Dónde va.</td></tr>
<tr><td><code>tomado_por</code></td><td>text</td><td></td><td>Qué pod lo está haciendo.</td></tr>
<tr><td><code>tomado_en</code></td><td>timestamptz</td><td></td><td>Para detectar los abandonados.</td></tr>
<tr><td><code>creado_en</code>, <code>terminado_en</code></td><td>timestamptz</td><td></td><td>Cuánto esperó y cuánto tardó.</td></tr>
</tbody>
</table>
</div>
</figure>
''')
fid = 'a19f3'
add(fig(flow(fid, 'Los estados de un encargo', 'Un encargo nace pendiente o en curso, pasa a en curso cuando alguien lo toma y a hecho cuando termina. Si el pod se apaga, vuelve a pendiente.',
             [('pendiente', 'nadie lo tiene (versión con hilos)'), ('en_curso', 'tomado_por y tomado_en'), ('hecho', 'terminado_en')], 'queue',
             note='Si el pod se apaga o muere, de en_curso vuelve a pendiente.'),
        'La versión tradicional entra directo en <code>en_curso</code>. La versión con hilos usa los tres estados y la flecha de regreso.'))
add(arch('sql', 'src/main/resources/db/migration/V1__encargos.sql'))
add(arch('yaml', 'src/main/resources/application.yaml'))
for f in ('EncargosApplication', 'Encargo', 'EncargoRepository', 'EncargoController', 'VersionController'):
    add(arch('java', f'src/main/java/lab/encargos/{f}.java'))
add('<p>Genera el wrapper de Maven, que fija la versión con la que compilan tu máquina y el pipeline:</p>\n')
add(code('bash', 'mvn -N wrapper:wrapper -Dmaven=3.9.16\n./mvnw -q -DskipTests package      # tiene que dejar target/encargos.jar'))
add(why('El trabajo se hace dentro del request: <code>POST</code> no responde hasta terminar. Es lo más simple, y el apagado ordenado de Tomcat ya sabe esperar un request en curso. <code>app.version.commit</code> sale de la variable <code>GIT_SHA</code>, para saber siempre qué versión contesta.',
        'Una cola externa. Para un trabajo de segundos y un solo servicio, una tabla alcanza; Kafka está en el módulo de mensajería.',
        'El cliente espera hasta 10&#8239;s con una conexión abierta, y si se corta no sabe si el encargo se hizo. La <a href="#hilos">versión con hilos</a> responde 202 y lo separa.'))

# ---------------------------------------------------------------- 2
add('<h3 id="paso-imagen">Paso 2. Una imagen por capas</h3>\n')
add(arch('dockerfile', 'Dockerfile'))
add(arch('text', '.dockerignore'))
iid = 'a19f4'
add(fig(compare(iid, 'Qué se vuelve a subir cuando cambia una línea de código',
                'Con el jar entero en una capa, cambiar una clase obliga a subir y bajar todo, dependencias incluidas. Extraído por capas, las dependencias quedan en una capa que no cambia y solo viaja la capa de la aplicación.',
                ['COPY encargos.jar  (una sola capa)', 'Cambias una clase', 'Se sube el jar entero', 'Cada nodo baja el jar entero'],
                ['dependencies/  (no cambió: ya está)', 'spring-boot-loader/  (no cambió)', 'snapshot-dependencies/  (no cambió)', 'application/  (solo esto viaja)'],
                'Una capa', 'Cuatro capas'),
        'El orden de los <code>COPY</code> va de lo que menos cambia a lo que más. El registro y los nodos reutilizan las capas que ya tienen.'))
add(why('<code>jarmode=tools extract --layers</code>, el modo que trae Spring Boot ' + DOC + ', en una construcción de dos etapas. El usuario 10001 no es root, y el <code>ENTRYPOINT</code> en forma de lista deja a la JVM como proceso 1, para que reciba el SIGTERM.',
        'Compilar dentro del Dockerfile: el pipeline ya compila con caché de Maven. Buildpacks, que también hace capas, pero esconde lo que quieres ver.',
        'Olvidar el <code>.dockerignore</code> y mandar al constructor tus secretos y la carpeta <code>.git</code>. Aquí se ignora todo menos el jar.'))

# ---------------------------------------------------------------- 3
add('<h3 id="paso-repo">Paso 3. El repositorio</h3>\n')
add('<p>Crea en GitHub un repositorio <b>público</b> y vacío llamado <code>a19-gitops</code>. Antes del primer commit, deja en su lugar <code>.gitignore</code> y <code>.gitattributes</code>.</p>\n')
add(arch('text', '.gitignore'))
add(arch('text', '.gitattributes'))
add(code('bash', '''git init -b main
git add .
git update-index --chmod=+x mvnw    # en Windows, Git no guarda el permiso de ejecución
git commit -m "servicio de encargos"
git remote add origin https://github.com/TU_USUARIO/a19-gitops.git'''))
add('<p>No hagas <code>push</code> todavía: primero va el workflow. En <b>Settings → Actions → General</b>, deja <i>Workflow permissions</i> en lectura: cada job va a pedir lo que necesite.</p>\n')
rid = 'a19f5'
add(fig(compare(rid, 'Qué entra a Git y qué no', 'En Git van el código, el workflow y los manifiestos. Fuera quedan la contraseña de la base, el token de descarga y el kubeconfig, que se entregan al clúster con kubectl.',
                ['Contraseña de PostgreSQL', 'Token para descargar de GHCR', 'cluster/kube/kubeconfig.yaml', 'Cualquier .env'],
                ['Código y pruebas', 'ci.yml y Dockerfile', 'Manifiestos: nombran el Secret', 'El digest de la imagen'],
                'Fuera de Git', 'En Git'),
        'Los manifiestos dicen "usa el Secret <code>base</code>", no qué contiene. Un secreto que llegó una vez a un repositorio público hay que darlo por robado y cambiarlo.'))
add(why('Un solo repositorio para el código y para <code>deploy/</code>, público para que Argo CD lo lea sin credenciales.',
        'Dos repositorios, uno de código y otro de configuración: es lo habitual en equipos, porque separa quién puede desplegar de quién puede programar. Un repositorio privado, que exige una deploy key de solo lectura en Argo CD.',
        'El ejecutable <code>mvnw</code> sin permiso: el job falla con <code>Permission denied</code>. Y los saltos de línea de Windows en <code>mvnw</code>, que <code>.gitattributes</code> evita.'))

# ---------------------------------------------------------------- 4
add('<h3 id="paso-pruebas">Paso 4. El pipeline: las pruebas</h3>\n')
add('<p>Primero las pruebas de tu máquina. Testcontainers arranca un PostgreSQL 18 en Docker, Spring Boot toma de ahí la URL y la contraseña con <code>@ServiceConnection</code>, y al terminar se borra.</p>\n')
add(arch('java', 'src/test/java/lab/encargos/TestcontainersConfig.java'))
add(arch('java', 'src/test/java/lab/encargos/EncargoApiTest.java'))
add(code('bash', './mvnw verify      # tiene que terminar en BUILD SUCCESS con cuatro pruebas'))
add('<p>Ahora el workflow. Crea <code>.github/workflows/ci.yml</code> con la cabecera y el primer job:</p>\n')
add(code('yaml', tramo('.github/workflows/ci.yml', 'name: ci', '  imagen:')))
pid = 'a19f6'
add(fig(compare(pid, 'Una acción por etiqueta contra una por SHA', 'Una etiqueta como v7 la puede mover su dueño, o quien robe su cuenta, a otro código, y tu pipeline lo ejecuta con tus permisos. El SHA de un commit identifica un contenido exacto que no cambia.',
                ['uses: actions/checkout@v7', 'La etiqueta se puede mover', 'Mañana corre otro código', 'Con tu GITHUB_TOKEN a mano'],
                ['uses: …@3d3c42e5…  # v7.0.1', 'El SHA nombra un solo contenido', 'Actualizar es un cambio visible', 'El comentario dice qué versión es'],
                'Por etiqueta', 'Por SHA'),
        f'En 2026, etiquetas de la acción de Trivy se movieron a código que robaba secretos (<a href="{M56}#ci">M56</a>) {DOC}. Con el SHA, esa jugada no te alcanza.'))
add(why('<code>permissions: {}</code> arriba deja el token sin nada, y cada job pide lo suyo: aquí, solo <code>contents: read</code>. <code>persist-credentials: false</code> evita que el token quede escrito en <code>.git/config</code>. Las dos únicas acciones son de GitHub y van fijadas por SHA; todo lo demás son comandos.',
        'Un <code>services:</code> con PostgreSQL en el workflow: duplicaría en YAML lo que la prueba ya declara, y tu máquina y el runner correrían cosas distintas. El runner de Ubuntu ya trae Docker ' + DOC + '.',
        'Un pull request de un fork corre tus pruebas con su código. Por eso el job de pruebas no tiene permisos de escritura ni secretos, y los jobs que publican solo corren en un <code>push</code>.'))

# ---------------------------------------------------------------- 5
add('<h3 id="paso-publicar">Paso 5. Escanear y publicar por digest</h3>\n')
add('<p>Añade al final de <code>ci.yml</code> el job <code>imagen</code>:</p>\n')
add(code('yaml', tramo('.github/workflows/ci.yml', '  imagen:', '  desplegar:')))
did = 'a19f7'
add(fig(seq(did, 'El escaneo va antes del push', 'El job construye la imagen, la guarda en un archivo tar, Trivy la analiza y solo si no encuentra fallas graves con arreglo, el job la publica en GHCR, que responde con su digest.',
            [('job', 'Job imagen'), ('trivy', 'Trivy'), ('ghcr', 'GHCR')],
            [('job', 'job', 'docker build, docker save', 'req'), ('job', 'trivy', 'imagen.tar', 'req'),
             ('trivy', 'job', 'salida 0 (o 1: se detiene aquí)', 'res'), ('job', 'ghcr', 'docker push :commit', 'req'),
             ('ghcr', 'job', 'digest sha256:…', 'res')]),
        'Lo que no pasa el escaneo no llega al registro, así que nadie puede desplegarlo por error. Trivy lee el archivo: no necesita el socket de Docker.'))
did2 = 'a19f8'
add(fig(compare(did2, 'Etiqueta contra digest', 'Una etiqueta como la del commit es un nombre que apunta a una imagen y se puede volver a apuntar. El digest es el hash del manifiesto: si cambia un byte, cambia el digest.',
                ['ghcr.io/u/a19-gitops:1f4b9e7', 'Un nombre que apunta a algo', 'Se puede volver a subir encima', 'Dos nodos pueden correr cosas distintas'],
                ['ghcr.io/u/a19-gitops@sha256:…', 'El hash del manifiesto', 'No se puede reemplazar', 'Todos los nodos corren lo mismo'],
                'Etiqueta', 'Digest'),
        f'El pipeline pone la etiqueta para que tú la encuentres, y despliega el digest. La historia completa, con firma y SBOM, está en <a href="sec02-sbom-firma.html">SEC02</a> y en <a href="{M56}#firmas">M56</a>.'))
add(why('Trivy desde su imagen en una versión exacta, con <code>--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1</code>: corta solo ante fallas graves que ya tienen arreglo. <code>--pull</code> pide la base más nueva. El nombre se pasa a minúsculas porque GHCR no admite mayúsculas.',
        'La acción de Trivy y las acciones de login y build de Docker: son cuatro dependencias más con acceso al token. Fallar por cualquier hallazgo: un pipeline que siempre está en rojo se termina ignorando. Para excepciones con fecha de vencimiento, mira <a href="sec01-pipeline.html">SEC01</a>.',
        'Un día el pipeline se pone rojo sin que cambies nada: apareció un CVE nuevo en una dependencia o en la base. Es lo que tiene que pasar. Actualiza la versión; si todavía no hay arreglo, <code>--ignore-unfixed</code> ya lo deja pasar.'))

# ---------------------------------------------------------------- 6
add('<h3 id="paso-cluster">Paso 6. El clúster y sus secretos</h3>\n')
add('<p>Primero haz <code>push</code> de lo que llevas: con esto, el pipeline prueba y publica tu primera imagen.</p>\n')
add(code('bash', 'git add .github src/test && git commit -m "pipeline: pruebas e imagen" && git push -u origin main'))
add('<p>En la pestaña <b>Actions</b> tienen que verse <code>pruebas</code> e <code>imagen</code> en verde, y en la portada del repositorio, a la derecha, el paquete <code>a19-gitops</code>. Los paquetes nuevos de GHCR nacen privados ' + DOC + '. Para que el clúster lo descargue, crea en GitHub un <i>personal access token (classic)</i> con un solo permiso, <code>read:packages</code>, y con vencimiento. Después levanta el clúster:</p>\n')
add(code('bash', '''docker compose -f cluster/compose.yaml up -d --wait
export KUBECONFIG="$(pwd -W 2>/dev/null || pwd)/cluster/kube/kubeconfig.yaml"   # pwd -W: Git Bash en Windows
kubectl get nodes                      # un nodo en Ready

kubectl apply -f deploy/app/namespace.yaml
read -rsp "Contraseña para la base: " CLAVE; echo
kubectl -n encargos create secret generic base --from-literal=password="$CLAVE"
read -rsp "Token read:packages: " TOKEN; echo
kubectl -n encargos create secret docker-registry ghcr \\
  --docker-server=ghcr.io --docker-username=TU_USUARIO --docker-password="$TOKEN"
unset CLAVE TOKEN'''))
add('<p>El namespace se crea a mano solo esta vez, porque los Secrets necesitan dónde vivir. Es el primer archivo de <code>deploy/app/</code>: exige el nivel <i>restricted</i> de los Pod Security Standards (<a href="' + M57 + '#pss">M57</a>), así que ningún pod puede correr como root.</p>\n')
add(arch('yaml', 'deploy/app/namespace.yaml'))
sid = 'a19f9'
add(fig(flow(sid, 'Cómo llega cada secreto al pod', 'Escribes el secreto en la terminal, kubectl lo guarda como Secret en el clúster, y el manifiesto que está en Git solo lo nombra. El pod lo recibe al arrancar.',
             [('Tú', 'lo escribes con read -s'), ('Secret', 'kubectl create secret'), ('Git', 'app.yaml lo nombra'), ('Pod', 'variable o pull secret')], 'service'),
        'El valor nunca pasa por Git ni por el pipeline. <code>read -rs</code> además lo deja fuera del historial de la terminal.'))
add(why('Secrets creados a mano en el clúster, con un token de un solo permiso.',
        'Sealed Secrets, SOPS o External Secrets, que sí permiten versionar secretos cifrados o traerlos de un gestor: es lo que se usa en un equipo, y suma una pieza y una clave que cuidar. Hacer público el paquete en GHCR, que evita el token pero publica tu imagen.',
        'Un Secret de Kubernetes está en base64, no cifrado: quien puede leer Secrets del namespace lo ve. Y si recreas el clúster, hay que volver a crearlos.'))

# ---------------------------------------------------------------- 7
add('<h3 id="paso-manifiestos">Paso 7. Lo que corre en el clúster</h3>\n')
add('<p>Los otros tres archivos de <code>deploy/app/</code>. La base, la aplicación, y la lista que los junta.</p>\n')
add(arch('yaml', 'deploy/app/postgres.yaml'))
add(arch('yaml', 'deploy/app/app.yaml'))
add(arch('yaml', 'deploy/app/kustomization.yaml'))
kid = 'a19f10'
add(fig(seq(kid, 'Reemplazar un pod sin cortar', 'El Deployment crea un pod nuevo y espera a que pase la readiness. Recién entonces saca el viejo del Service y le corre el preStop de 5 segundos; después llega el SIGTERM y el apagado ordenado termina los requests en curso.',
            [('dep', 'Deployment'), ('nuevo', 'Pod nuevo'), ('viejo', 'Pod viejo')],
            [('dep', 'nuevo', 'crear (maxSurge 1)', 'req'), ('nuevo', 'dep', 'readiness 200', 'res'),
             ('dep', 'viejo', 'fuera del Service + preStop 5 s', 'req'), ('dep', 'viejo', 'SIGTERM', 'req'),
             ('note', 'viejo', 'termina lo que tiene, hasta 20 s'), ('viejo', 'dep', 'sale', 'res')]),
        'Con <code>maxUnavailable: 0</code> nunca hay menos de dos pods atendiendo. <a href="a07-kubernetes.html#comprueba-sin-cuidados">A07</a> mide qué pasa cuando se quitan estas piezas.'))
add(why('<code>strategy</code> con <code>maxUnavailable: 0</code>, readiness, <code>preStop</code> y <code>progressDeadlineSeconds: 120</code>, para que una versión que no arranca quede marcada como fallida. <code>readOnlyRootFilesystem</code> con un <code>emptyDir</code> en <code>/tmp</code>, que Tomcat necesita. En PostgreSQL 18 el volumen se monta en <code>/var/lib/postgresql</code> ' + DOC + '.',
        'Helm: para cuatro archivos, Kustomize, que viene dentro de <code>kubectl</code> y de Argo CD, alcanza y deja el YAML legible. Un operador de PostgreSQL como el de <a href="a07-kubernetes.html#paso-base">A07</a>: aquí la base no es el tema, y una sola instancia se cae con su pod.',
        'Editar <code>kustomization.yaml</code> a mano. El digest de ceros es un marcador: hasta que el pipeline lo reemplace, los pods quedan en <code>ImagePullBackOff</code>.'))

# ---------------------------------------------------------------- 8
add('<h3 id="paso-argo">Paso 8. Argo CD, adentro y sin puertas</h3>\n')
add(code('bash', '''kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \\
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server --timeout=300s

# La contraseña inicial del usuario admin:
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
# Deja esto abierto en otra terminal y entra a https://localhost:8443
kubectl -n argocd port-forward svc/argocd-server 8443:443'''))
add('<p>El navegador avisa que el certificado es propio: es el que Argo CD genera al instalarse. Cambia la contraseña en <b>User Info</b> y borra el Secret inicial.</p>\n')
add(arch('yaml', 'deploy/argocd/application.yaml'))
add('<p>Cambia <code>tu-usuario</code> por el tuyo. Todavía no apliques este archivo: primero el pipeline tiene que escribir el digest.</p>\n')
gid = 'a19f11'
add(fig(compare(gid, 'Empujar contra tirar', 'En el modelo de empujar, el pipeline guarda un kubeconfig y necesita llegar al API del clúster desde internet. En el de tirar, un controlador dentro del clúster consulta Git y aplica; no hay nada que abrir ni credencial del clúster fuera de él.',
                ['El pipeline hace kubectl apply', 'Guarda un kubeconfig como secreto', 'El API tiene que ser alcanzable', 'Un cambio a mano se queda'],
                ['Argo CD dentro lee Git', 'Ninguna credencial sale del clúster', 'Solo conexiones de salida', 'Un cambio a mano se revierte'],
                'Push (el pipeline entra)', 'Pull (el clúster consulta)'),
        'Es la razón por la que un clúster en tu máquina, detrás de tu router, puede recibir despliegues de GitHub.'))
add(why('Argo CD 3.6.7 instalado desde el manifiesto de su etiqueta, con <code>--server-side</code> porque algunos de sus CRD no caben en un <code>apply</code> normal ' + DOC + '. <code>selfHeal</code> y <code>prune</code> encendidos: Git manda.',
        'Un webhook de GitHub hacia Argo CD, que avisa al instante, pero exige exponerlo. Sin él, Argo CD consulta Git cada 120&#8239;s más hasta 60&#8239;s de variación por defecto ' + DOC + '. Flux, el otro controlador de GitOps, sirve igual y no trae interfaz.',
        'Dejar el <code>port-forward</code> con <code>--address 0.0.0.0</code>. Sin esa opción solo escucha en tu máquina.'))

# ---------------------------------------------------------------- 9
add('<h3 id="paso-digest">Paso 9. Cerrar el ciclo sin bucle</h3>\n')
add('<p>Falta que el pipeline escriba el digest. Añade al final de <code>ci.yml</code> el último job:</p>\n')
add(code('yaml', tramo('.github/workflows/ci.yml', '  desplegar:')))
add(plegado('Ver ci.yml completo, para copiar', arch('yaml', '.github/workflows/ci.yml')))
add(code('bash', '''git add .github deploy cluster && git commit -m "despliegue por GitOps" && git push
# Cuando los tres jobs estén en verde:
git pull --rebase                      # baja el commit que hizo el bot
grep -A2 "newName" deploy/app/kustomization.yaml
kubectl apply -f deploy/argocd/application.yaml
kubectl -n encargos rollout status deploy/encargos --timeout=300s
curl -s localhost:8080/api/version; echo'''))
add('<p><code>/api/version</code> tiene que devolver el SHA del commit que empujaste (no el del bot) y el nombre de un pod.</p>\n')
lid = 'a19f12'
add(fig(seq(lid, 'Un push recorre el ciclo una sola vez', 'Tu push dispara el workflow; el workflow escribe el digest con un commit que no dispara otro workflow; Argo CD ve el commit y aplica.',
            [('tu', 'Tú'), ('git', 'GitHub'), ('ci', 'Actions'), ('argo', 'Argo CD')],
            [('tu', 'git', 'push del código', 'req'), ('git', 'ci', 'evento push', 'async'),
             ('ci', 'git', 'commit en deploy/', 'req'), ('note', 'ci', 'ese commit no dispara nada'),
             ('argo', 'git', '¿algo nuevo?', 'req'), ('git', 'argo', 'digest nuevo', 'res'), ('argo', 'argo', 'aplica', 'req')]),
        'Sin las dos protecciones, el commit del digest volvería a construir, que daría un digest nuevo, que haría otro commit, sin fin.'))
add(why('Dos cierres contra el bucle. Los eventos que provoca el <code>GITHUB_TOKEN</code> no lanzan workflows nuevos ' + DOC + ', y <code>paths-ignore</code> deja fuera a <code>deploy/**</code> aunque un día el commit lo haga otro token. El grupo de <code>concurrency</code> hace que dos pushes seguidos no escriban a la vez.',
        'Argo CD Image Updater, que mira el registro y escribe él: una pieza más con permiso de escritura en Git. Etiquetar <code>latest</code>: el manifiesto no cambiaría y Argo CD no tendría nada que aplicar.',
        'Con la rama <code>main</code> protegida, el <code>git push</code> del bot se rechaza: en un equipo, el job abre un pull request en lugar de empujar. Y tu siguiente <code>push</code> falla si no hiciste <code>git pull --rebase</code> para traer el commit del bot.'))
