# Decisiones, comprobación, hilos, repositorio y conexiones.
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<div data-exercise="a19-gitops"></div>\n')

add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<p>Estos resultados los llenas tú: la guía dice qué tiene que pasar, y tus tiempos dependen de tu máquina y de tu red.</p>\n')

add('<h3 id="comprueba-pruebas">Las pruebas</h3>\n')
add('<p><code>./mvnw verify</code> corre cuatro pruebas contra un PostgreSQL 18: el encargo que se crea y queda hecho, los dos 400, el 404, y la versión junto a la readiness. En Actions corren las mismas, sin cambiar nada.</p>\n')

add('<h3 id="comprueba-rollout">Desplegar con carga</h3>\n')
add(arch('bash', 'scripts/vigilar.sh'))
add(arch('java', 'src/test/java/lab/encargos/EncargosSimulation.java'))
add('<p>En una terminal deja <code>bash scripts/vigilar.sh</code>. En otra, lanza la carga y, mientras corre, cambia algo del código (un texto en un log alcanza) y haz <code>push</code>. La carga dura lo suficiente para que el pipeline termine y Argo CD lo note:</p>\n')
add(code('bash', './mvnw -q gatling:test -Drps=10 -Dseconds=600'))
add('<p>Qué tiene que pasar: <code>vigilar.sh</code> muestra el commit viejo, un rato con los dos, y al final solo el nuevo; el informe de Gatling (<code>target/gatling/</code>) no tiene ningún KO. Si en esos 600&#8239;s el despliegue no llegó, pulsa <b>Refresh</b> en Argo CD.</p>\n')
add(table(['Tramo', 'Cómo medirlo', 'Tu tiempo'], [
    ['<code>push</code> a imagen publicada', 'La duración de los jobs en Actions', ''],
    ['Commit del digest a Argo CD', 'La hora del commit contra la de <i>Last sync</i>', ''],
    ['Primer pod nuevo a último pod viejo fuera', '<code>vigilar.sh</code>', ''],
]))


def falla(n, sid_, titulo, fig_, cuerpo):
    add(f'<h3 id="{sid_}">Falla: {titulo}</h3>\n')
    add(fig_)
    add(cuerpo)


f1 = 'a19f13'
falla(1, 'comprueba-roja', 'una prueba en rojo',
      fig(flow(f1, 'Una prueba roja detiene la cadena', 'El job de pruebas falla, así que el de imagen y el de desplegar quedan sin correr y el clúster sigue igual.',
               [('pruebas', 'falla'), ('imagen', 'no corre'), ('desplegar', 'no corre'), ('clúster', 'sigue la versión anterior')], 'service'),
          '<code>needs:</code> es la compuerta: un job no arranca si el anterior no terminó bien.'),
      '<p><b>Provócala.</b> En <code>EncargoController</code> cambia <code>ResponseEntity.created(…)</code> por <code>ResponseEntity.ok()</code>, con su <code>Location</code> fuera, y haz <code>push</code> sin correr las pruebas.</p>\n'
      '<p><b>Qué tiene que pasar.</b> <code>pruebas</code> en rojo, con la aserción que esperaba 201 y recibió 200; <code>imagen</code> y <code>desplegar</code> en gris; ningún commit del bot y ningún cambio en Argo CD. Deshazlo con <code>git revert HEAD</code> y <code>push</code>.</p>\n')

f2 = 'a19f14'
falla(2, 'comprueba-cve', 'una dependencia vulnerable',
      fig(seq(f2, 'Trivy corta antes del push', 'Las pruebas pasan, la imagen se construye, Trivy encuentra un CVE crítico con arreglo y termina con código 1: el push no ocurre.',
              [('p', 'pruebas'), ('i', 'imagen'), ('t', 'Trivy'), ('g', 'GHCR')],
              [('p', 'i', 'verde', 'req'), ('i', 't', 'imagen.tar', 'req'), ('t', 'i', 'CRITICAL: salida 1', 'fail'), ('cut', 'no hay push: GHCR no cambia')]),
          'Las pruebas no ven una dependencia vulnerable: la aplicación funciona igual. Por eso el escaneo es otra compuerta.'),
      '<p><b>Provócala.</b> Agrega al <code>pom.xml</code>, dentro de <code>&lt;dependencies&gt;</code>, una versión de Log4j afectada por Log4Shell, CVE-2021-44228 ' + DOC + '. No la uses en ningún otro lado ni la dejes:</p>\n'
      + code('xml', '<dependency>\n  <groupId>org.apache.logging.log4j</groupId>\n  <artifactId>log4j-core</artifactId>\n  <version>2.14.1</version>\n</dependency>')
      + '<p><b>Qué tiene que pasar.</b> <code>pruebas</code> en verde; <code>imagen</code> en rojo en "Escanear antes de publicar", con <code>log4j-core</code> en la tabla, su versión instalada y la que lo arregla; GHCR sin una etiqueta nueva. Deshazlo con <code>git revert HEAD</code>.</p>\n')

f3 = 'a19f15'
falla(3, 'comprueba-mano', 'un cambio hecho a mano',
      fig(compare(f3, 'Quién gana: el clúster o Git', 'Un kubectl scale cambia el clúster, Argo CD detecta que difiere de Git y lo vuelve a dejar como estaba.',
                  ['kubectl scale --replicas=5', 'El clúster tiene 5 pods', 'Git sigue diciendo 2', 'Argo CD: OutOfSync'],
                  ['selfHeal aplica lo de Git', 'Vuelven a ser 2', 'El cambio no queda en ningún lado', 'Para que quede: un commit'],
                  'Cambias a mano', 'Argo CD corrige'),
          'Con <code>selfHeal</code>, lo que no está en Git no dura. En una emergencia esto sorprende: primero se desactiva la sincronización automática.'),
      '<p><b>Provócala.</b></p>\n' + code('bash', 'kubectl -n encargos scale deploy/encargos --replicas=5\nkubectl -n encargos get deploy encargos -w      # Ctrl+C cuando vuelva a 2\n\nkubectl -n encargos delete service encargos\nkubectl -n encargos get service -w')
      + '<p><b>Qué tiene que pasar.</b> Los pods extra empiezan a crearse y se van; el Service borrado vuelve a aparecer. Anota cuánto tardó cada cosa. Los Secrets que creaste a mano no se tocan: Argo CD solo borra lo que él aplicó.</p>\n')

f4 = 'a19f16'
falla(4, 'comprueba-readiness', 'una versión que nunca está lista',
      fig(seq(f4, 'Un rollout trabado no corta el servicio', 'El pod nuevo nunca pasa la readiness, los dos viejos siguen atendiendo, a los 120 segundos el Deployment queda como fallido y Argo CD como Degraded; un git revert vuelve al manifiesto anterior.',
              [('argo', 'Argo CD'), ('nuevo', 'Pod nuevo'), ('viejos', '2 pods viejos'), ('cli', 'Clientes')],
              [('argo', 'nuevo', 'aplica el cambio', 'req'), ('nuevo', 'argo', 'readiness 404', 'fail'),
               ('cli', 'viejos', 'siguen atendiendo', 'req'), ('note', 'argo', '120 s: Degraded'),
               ('argo', 'nuevo', 'git revert: se retira', 'req')]),
          '<code>maxUnavailable: 0</code> convierte una versión rota en un despliegue detenido, no en una caída.'),
      '<p><b>Provócala.</b> En <code>deploy/app/app.yaml</code> escribe mal la ruta de la readiness (<code>/actuator/health/readyness</code>), haz commit y <code>push</code>. Como solo cambia <code>deploy/</code>, el workflow no corre: Argo CD lo aplica directo.</p>\n'
      '<p><b>Qué tiene que pasar.</b> Tres pods, uno sin estar listo; <code>vigilar.sh</code> sigue contestando con el commit anterior; pasados 120&#8239;s, la aplicación queda <i>Progressing</i> primero y <i>Degraded</i> después.</p>\n'
      + code('bash', 'kubectl -n encargos get pods\nkubectl -n encargos describe pod -l app=encargos | grep "Readiness probe failed" | tail -1\ngit revert --no-edit HEAD && git push')
      + '<p>Con el <i>rollback</i> de la interfaz de Argo CD no alcanza: con sincronización automática no se permite ' + DOC + ', y aunque se permitiera, Git seguiría diciendo lo roto. <code>git revert</code> deja el arreglo escrito. Para volver a una imagen anterior es lo mismo: revierte el commit del bot.</p>\n'
      + '<p>El otro caso, una versión <b>sin</b> readiness, es peor porque no se nota en el despliegue: Kubernetes da por listo un pod que todavía está arrancando. Está medido en <a href="a07-kubernetes.html#comprueba-sin-cuidados">A07</a>.</p>\n')

# ---------------------------------------------------------------- hilos
add('<h2 id="hilos">La versión con hilos</h2>\n')
add('<p>El paso a paso hace el trabajo dentro del request. Ahora el <code>POST</code> guarda el encargo, responde 202, y unos <b>trabajadores</b> en hilos virtuales lo toman de la tabla. El cliente ya no espera, pero aparece un problema nuevo: el apagado ordenado de Tomcat cuida los requests, y este trabajo ya no está dentro de ninguno. Si el pod se apaga, hay que terminarlo o devolverlo. La teoría de apagar conexiones en curso está en <a href="' + M03 + '#health">M03</a>.</p>\n')
h1 = 'a19f17'
add(fig(seq(h1, 'Apagar con trabajo en vuelo', 'Al llegar el SIGTERM, el despachador deja de tomar encargos; los que están en curso tienen un plazo para terminar; los que no alcanzan se interrumpen y vuelven a pendiente, donde otro pod los toma.',
            [('k8s', 'Kubernetes'), ('pod', 'Pod que se va'), ('db', 'PostgreSQL'), ('otro', 'Otro pod')],
            [('k8s', 'pod', 'preStop, SIGTERM', 'req'), ('note', 'pod', 'no toma más'),
             ('pod', 'db', 'los que terminan: hecho', 'req'), ('pod', 'db', 'fuera de plazo: pendiente', 'async'),
             ('otro', 'db', 'tomar()', 'req'), ('db', 'otro', 'el encargo devuelto', 'res')]),
        'El encargo vive en la base, no en la memoria del pod: por eso se puede soltar.'))
add('<p>Cambian dos archivos y llegan tres nuevos. El <code>application.yaml</code> no cambia: los ajustes de los trabajadores tienen sus valores por defecto en el código.</p>\n')
for nombre in ('EncargoRepository', 'EncargoController', 'Tarea', 'EsperaTarea', 'Trabajadores'):
    add(arch('java', f'src/main/java/lab/encargos/{nombre}.java', f'hilos/{nombre}.java'))
h2_ = 'a19f18'
add(fig(compare(h2_, 'Dos trabajadores piden a la vez', 'Con un SELECT y después un UPDATE, dos trabajadores pueden leer la misma fila y hacer el mismo encargo. Con FOR UPDATE SKIP LOCKED, el segundo se salta la fila bloqueada y toma la siguiente.',
                ['A y B hacen SELECT: fila 7', 'A hace UPDATE de la 7', 'B hace UPDATE de la 7', 'El encargo se hace dos veces'],
                ['A bloquea la 7 al elegirla', 'B la ve bloqueada: la salta', 'B toma la 8', 'Cada encargo, un trabajador'],
                'Leer y después escribir', 'SKIP LOCKED'),
        '<code>FOR UPDATE SKIP LOCKED</code> convierte una tabla en una cola sin que nadie espere a nadie ' + DOC + '.'))
h3_ = 'a19f19'
add(fig(flow(h3_, 'El presupuesto de apagado del pod', 'De los 45 segundos del pod, 5 son del preStop, hasta 12 de los trabajadores, hasta 3 para devolver lo interrumpido y hasta 20 de la fase web.',
             [('preStop', '5 s'), ('Trabajadores', 'hasta 12 s'), ('Devolver', 'hasta 3 s'), ('Tomcat', 'hasta 20 s')], 'queue',
             note='5 + 12 + 3 + 20 = 40 s, por debajo de terminationGracePeriodSeconds: 45.'),
        'Si la suma pasa de 45&#8239;s, llega el SIGKILL y no se suelta nada. Los trabajadores se detienen antes que el servidor web porque su fase de <code>SmartLifecycle</code> es la más alta.'))
add(why('Un despachador que toma un encargo solo si hay un permiso del <code>Semaphore</code>, y un hilo virtual por encargo. <code>stop()</code> no interrumpe al despachador, para que no quede un encargo tomado y sin dueño; interrumpe los trabajos solo al vencer el plazo. <code>terminar</code> y <code>soltar</code> llevan <code>AND tomado_por = ?</code>.',
        '<code>@Async</code> con su pool por defecto, que no sabe de la base: lo que está en su cola muere con el proceso. Guardar la cola en memoria, por lo mismo.',
        'Un SIGKILL o falta de memoria no ejecutan <code>stop()</code>: para eso está <code>recuperar()</code>, que devuelve lo que lleva 30&#8239;s sin terminar. Ese plazo tiene que ser mayor que el trabajo más largo, o se hará dos veces. Y un encargo que siempre falla vuelve para siempre: faltaría contar intentos y apartarlo.'))

add('<h3 id="hilos-fallas">Las fallas, en JUnit</h3>\n')
add('<p>Reemplaza <code>EncargoApiTest</code>, que ahora espera un 202 y pregunta hasta verlo hecho, y agrega <code>TrabajadoresTest</code>. Sin servidor ni clúster: cada prueba arma sus trabajadores con una <code>Tarea</code> que controla con un <code>CountDownLatch</code>.</p>\n')
h4_ = 'a19f20'
add(fig(flow(h4_, 'Cómo se controla el tiempo en la prueba', 'La tarea avisa que entró con un latch, la prueba llama a stop en otro hilo, comprueba que no volvió, suelta la tarea y comprueba que entonces sí termina.',
             [('entraron', 'la tarea avisa'), ('stop()', 'en otro hilo'), ('aún no vuelve', 'get con timeout'), ('seguir', 'y todo queda hecho')], 'service'),
        'Ningún <code>sleep</code> decide el resultado: los latches fijan el orden, y los timeouts solo evitan que un error deje la prueba colgada.'))
for nombre in ('TrabajadoresTest', 'EncargoApiTest'):
    add(arch('java', f'src/test/java/lab/encargos/{nombre}.java', f'hilos/{nombre}.java'))
add(table(['Prueba', 'La falla que provoca', 'Si quitas…'], [
    ['<code>nadieTomaElMismoEncargoDosVeces</code>', '8 hilos salen juntos con un <code>CyclicBarrier</code> por 100 encargos.', '<code>FOR UPDATE SKIP LOCKED</code> puede haber repetidos.'],
    ['<code>elApagadoEsperaLoQueEstaEnVuelo</code>', '<code>stop()</code> con tres trabajos dentro.', '<code>awaitTermination</code>, y <code>stop()</code> vuelve antes de tiempo.'],
    ['<code>siSeAcabaElPlazo…</code>', 'Trabajos que no terminan nunca.', 'el <code>soltar</code> del <code>catch</code>, y quedan <code>en_curso</code>.'],
    ['<code>unEncargoHuerfanoSeRecupera…</code>', 'Un pod que murió hace 5 minutos.', '<code>AND tomado_por = ?</code>, y el muerto pisa al nuevo.'],
]))
add('<p><code>./mvnw verify</code> tiene que correr ocho pruebas. Haz <code>push</code> y repite el despliegue con carga. Para ver cada final del apagado, lanza encargos largos y despliega mientras corren:</p>\n')
add(code('bash', '''for i in $(seq 1 16); do
  curl -s -o /dev/null -X POST localhost:8080/api/encargos -H 'Content-Type: application/json' -d '{"duracionMs": 10000}'
done
kubectl -n encargos rollout restart deploy/encargos
kubectl -n encargos logs -l app=encargos -f | grep -i "apagado\\|plazo"'''))
add('<p>Con el plazo de 12&#8239;s y trabajos de 10&#8239;s, todos tienen que terminar. Para ver las devoluciones, agrega a <code>app.yaml</code> la variable <code>APP_TRABAJADORES_PLAZOAPAGADO</code> con <code>1s</code>, por Git, y repite: ahora aparecen los "suelto el encargo" y otro pod los termina. El <code>rollout restart</code> lo admite Argo CD porque solo agrega una anotación que Git no declara ' + REF + '.</p>\n')
add(table(['', 'Tradicional', 'Con hilos'], [
    ['El cliente', 'Espera lo que dure el trabajo', 'Recibe 202 y pregunta después'],
    ['Quién cuida lo que está en vuelo', 'Tomcat, con <code>shutdown: graceful</code>', 'Tu <code>SmartLifecycle</code>'],
    ['Si el pod muere de golpe', 'La fila queda <code>en_curso</code> y el cliente ve un error', '<code>recuperar()</code> la devuelve a la cola'],
    ['Cuántos a la vez', 'Los hilos de Tomcat', '8 por pod, por el <code>Semaphore</code>'],
]))

add(repo_box('a19', 'Este proyecto ya vive en tu repositorio: pega aquí el enlace.', [
    ('verify', '<code>./mvnw verify</code> pasa en tu máquina y en Actions.'),
    ('imagen', 'La imagen está en GHCR y <code>kustomization.yaml</code> tiene su digest, escrito por el bot.'),
    ('argo', 'Un <code>push</code> llegó solo al clúster, y el commit del bot no volvió a lanzar el workflow.'),
    ('carga', 'Desplegaste con carga sin ningún KO y anotaste los tiempos.'),
    ('fallas', 'Provocaste las cuatro fallas y deshiciste cada una con <code>git revert</code> o viste a Argo CD corregirla.'),
    ('hilos', 'La versión con hilos pasa sus ocho pruebas y viste un encargo devuelto y terminado por otro pod.'),
]))

add(connect([
    ('Con A07, Kubernetes para sistemas distribuidos', '<a href="a07-kubernetes.html">A07</a> construye la imagen a mano y la aplica con <code>kubectl</code>. Sus manifiestos pueden ir a <code>deploy/</code> y su versión en la etiqueta convertirse en un digest. El HPA necesita que quites <code>replicas</code> del Deployment, o Argo CD y el HPA se pelearán por ese número.'),
    ('Con SEC01, el pipeline de seguridad', '<a href="sec01-pipeline.html">SEC01</a> agrega al mismo tipo de workflow la búsqueda de secretos, el análisis de código y excepciones que vencen.'),
    ('Con SEC02, firma y SBOM', '<a href="sec02-sbom-firma.html">SEC02</a> firma el digest y hace que solo se despliegue lo verificado. El job <code>imagen</code> de aquí es el lugar para firmar.'),
    ('Con SEC04, el clúster endurecido', '<a href="sec04-cluster.html">SEC04</a> exige la firma y la lista de imágenes al admitir cada pod, y niega la red por defecto. Este namespace ya cumple <i>restricted</i>; con NetworkPolicy habría que permitir el paso de la app a PostgreSQL.'),
]))
add('<p>La teoría está en el curso: <a href="' + M55 + '#pipeline">las compuertas de un pipeline</a>, <a href="' + M56 + '#ci">el CI como blanco</a> y <a href="' + M57 + '#admision">qué se admite en el clúster</a>. En el glosario: <a href="../glosario.html#t-kubernetes">Kubernetes</a>, <a href="../glosario.html#t-draining">connection draining</a>, <a href="../glosario.html#t-health-check">health check</a>, <a href="../glosario.html#t-supply-chain">cadena de suministro</a> y <a href="../glosario.html#t-cve">CVE</a>.</p>\n')
