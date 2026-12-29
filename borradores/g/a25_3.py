# A25, tercera parte: comprobar, hilos, límites, repositorio y conexión.
h2('comprobar', 'Cómo comprobar que funciona')
h3('pruebas', 'Las pruebas')
p('<code>./mvnw test</code> corre las pruebas. Las de <code>ot</code> no necesitan nada: 50&#8239;000 semillas, cada una con los dos órdenes de empate. Las de <code>session</code> levantan PostgreSQL y Redis con Testcontainers y corren dos veces, contra el candado y contra los actores. Si TP1 falla, el mensaje trae la semilla, el texto y las dos operaciones para repetirlo.')
fig(flow('a25pru', 'Tres niveles de pruebas', 'OT sin nada, el dueño con base y Redis, y el buzón del actor sin nada.',
         [('TP1 y casos', 'solo Java'), ('Dueños: candado', 'PostgreSQL y Redis'), ('Dueños: actor', 'las mismas pruebas'), ('Buzón', 'solo Java')]),
    '<b>Figura A25.15.</b> La misma clase base obliga a las dos versiones a comportarse igual.')
add(f(T + 'ot/TransformPropertyTest.java', 'java'))
add(f(T + 'ot/TransformCasesTest.java', 'java'))
add(f(T + 'TestcontainersConfig.java', 'java'))
add(f(T + 'session/OwnersTestBase.java', 'java'))
add(f(T + 'session/LockOwnersTest.java', 'java'))
add(f(T + 'session/ActorOwnersTest.java', 'java'))

h3('falla-duenos', 'Falla 1: dos dueños')
p('El script levanta <code>app1</code> con una pausa de 3 segundos entre decidir y escribir, le manda un cambio y la congela con <code>docker compose pause</code> durante esa pausa. A los 12 segundos el lease ya venció y <code>app2</code> toma el documento. Es la figura 31.13 de <a href="' + M31 + '#sesion">M31</a>, hecha a mano.')
fig(seq('a25f1', 'Dos procesos que creen ser dueños', 'app1 decide y se congela. app2 toma el documento y escribe. app1 despierta, su escritura toca cero filas, descarta su copia y reenvía el cambio, que app2 transforma y guarda.',
        [('a1', 'app1'), ('r', 'Redis'), ('a2', 'app2'), ('pg', 'PostgreSQL')],
        [('note', 'a1', 'decide rev 2 y se congela'), ('cut', 'vence el lease (10 s)'), ('a2', 'r', 'SET NX: ahora es mío', 'req'), ('a2', 'pg', 'época 2, rev 2 DE-APP2', 'req'),
         ('note', 'a1', 'despierta'), ('a1', 'pg', 'escribe con época 1', 'fail'), ('a1', 'r', 'reenvía DE-APP1', 'async'), ('a2', 'pg', 'época 2, rev 3 DE-APP1', 'req')]),
    '<b>Figura A25.16.</b> El cambio de Ana no se pierde ni se duplica: entra después, transformado.')
add(f('scripts/dos-duenos.sh', 'bash'))
add(fail(1, 'un dueño congelado',
         '<code>bash scripts/dos-duenos.sh</code>.',
         'La última consulta muestra la revisión de Beto y después la de Ana, con la misma época nueva y sin ninguna fila de Ana con la época vieja para ese envío. En los registros de <code>app1</code> aparece <code>época vieja</code> o <code>lease perdido</code>, según qué hilo llegue primero.',
         'El lease solo no alcanza: entre comprobarlo y escribir puede pasar cualquier cosa.',
         'El script vuelve a levantar <code>app1</code> sin la pausa.'))

h3('falla-atrasado', 'Falla 2: un cliente atrasado')
p('Beto manda un cambio escrito sobre la revisión 0 cuando el documento va por la 5. La dueña lo transforma contra las cinco revisiones, en orden.')
atr = []
atr.append(box(20, 30, 150, 58, 'Beto, base 0', '["de-beto "]', 'client'))
for i in range(5):
    atr.append(box(195 + i * 83, 30, 70, 58, f'rev {i + 1}', f'"a{i + 1} "', 'queue'))
atr.append(box(620, 30, 130, 58, 'rev 6', '[15,"de-beto "]', 'db'))
atr.append(edge('a25f2', 'M95 90 V120 H685 V94', label='transform contra la 1, la 2, la 3, la 4 y la 5', lx=390, ly=114))
fig(svg('a25f2', 770, 134, 'Un cambio atrasado cinco revisiones', 'El cambio de Beto, escrito sobre el texto vacío, se transforma contra las cinco revisiones y queda después de los quince caracteres que insertaron.', '\n'.join(atr)),
    '<b>Figura A25.17.</b> Cada <code>a1 </code> a <code>a5 </code> son 3 caracteres: 5 por 3 son los 15 que ahora se conservan.')
add(f('scripts/cliente-atrasado.sh', 'bash'))
add(fail(2, 'una base vieja',
         '<code>bash scripts/cliente-atrasado.sh</code>.',
         'El texto termina en <code>a5 a4 a3 a2 a1 de-beto </code>: la inserción de Beto quedó después de todo lo que ya estaba en el log en esa posición, y la revisión 6 guarda <code>[15, "de-beto "]</code>.',
         'Una pestaña que estuvo sin red escribe sobre una versión vieja. Con más de 1000 revisiones de atraso, el servidor responde <code>resync</code> en lugar de transformar.',
         'No hay nada que deshacer.'))

h3('falla-snapshot', 'Falla 3: el snapshot perdido')
p('Doce cambios dejan snapshots en las revisiones 5 y 10. El script pisa el 10 con basura y después borra todos. Actúa sobre el volumen, así que córrelo sin las variables de R2.')
fig(compare('a25f3', 'Con el snapshot y sin él', 'Con snapshot se aplican pocas revisiones; sin ninguno se aplican todas. El texto es el mismo.',
            ['lee el snapshot 5', 'aplica las revisiones 6 a 12', '7 operaciones'], ['no lee ningún objeto', 'aplica las revisiones 1 a 12', '12 operaciones'], 'Con el 10 corrupto', 'Sin snapshots', False),
    '<b>Figura A25.18.</b> Perder snapshots cuesta tiempo, no texto.')
add(f('scripts/snapshot-perdido.sh', 'bash'))
add(fail(3, 'el snapshot roto',
         '<code>bash scripts/snapshot-perdido.sh</code>.',
         'El texto y la revisión son iguales las tres veces. En los registros aparece <code>inservible: hash distinto</code> y después <code>inservible: no está</code>.',
         'Un objeto puede faltar o llegar cortado. El hash en la base evita mostrar basura como si fuera el documento.',
         'El siguiente múltiplo de 5 vuelve a crear un snapshot.'))

h3('falla-reconexion', 'Falla 4: reconexión con un cambio pendiente')
p('Una pestaña manda su envío 2 y la red se corta antes del ack. No sabe si llegó. Al volver, lo reenvía con el mismo número, aquí por la otra réplica.')
fig(seq('a25f4', 'El mismo envío dos veces', 'La pestaña manda seq 2, se corta, reconecta por app2 y reenvía seq 2. La dueña encuentra la pestaña y el número en el log y responde con la revisión que ya existe.',
        [('t', 'Pestaña'), ('a2', 'app2'), ('a1', 'app1 (dueña)'), ('pg', 'PostgreSQL')],
        [('t', 'a1', 'op seq 2', 'req'), ('a1', 'pg', 'INSERT rev 2', 'req'), ('cut', 'la red se corta: no llega el ack'),
         ('t', 'a2', 'op seq 2 (otra vez)', 'req'), ('a2', 'a1', 'node:app1', 'async'), ('a1', 'pg', 'find (pestaña, 2)', 'req'), ('pg', 'a1', 'rev 2', 'res'), ('a1', 't', 'ack rev 2', 'res')]),
    '<b>Figura A25.19.</b> El reenvío recibe el ack de la revisión original.')
add(f('scripts/reconexion.sh', 'bash'))
add(fail(4, 'el ack perdido',
         '<code>bash scripts/reconexion.sh</code>. Después repítelo en el navegador: "Cortar la red", escribe, "Volver la red".',
         'La tabla de revisiones tiene dos filas, no tres, y <code>PENDIENTE </code> aparece una sola vez en el texto.',
         'Sin una clave de idempotencia, cada corte de wifi duplicaría texto.',
         'No hay nada que deshacer.'))

h3('r2', 'Con Cloudflare R2')
p('Crea un bucket y un token de API limitado a ese bucket, copia <code>.env.example</code> a <code>.env</code>, llena las cuatro variables y vuelve a levantar. Los snapshots aparecen en el bucket bajo <code>docs/</code>. Al terminar, borra el token. R2 habla la API de S3 con la región <code>auto</code> ' + DOC + '; la misma idea, con URLs firmadas, está en <a href="a11-album.html">A11</a>.')
fig(flow('a25r2', 'La misma interfaz, otro almacén', 'SnapshotConfig elige R2 si las cuatro variables están llenas, y la carpeta si no.',
         [('¿Cuatro variables?', 'R2_*'), ('Sí: R2', 'S3Client'), ('No: carpeta', '/data/snapshots')]),
    '<b>Figura A25.20.</b> El resto del código no sabe cuál está usando.')

h3('k3s', 'En k3s, opcional')
p(f'Si tienes un k3s de un solo nodo como el de <a href="a08-lider.html">A08</a>, importa la imagen y aplica los dos manifiestos. El volumen de snapshots se comparte entre las dos réplicas solo porque hay un nodo; con más de uno, usa R2.')
fig(flow('a25k3s', 'El despliegue', 'La imagen se importa en containerd y el Deployment crea dos réplicas cuyo NODE_ID es el nombre del pod.',
         [('docker save', 'docs:0.1.0'), ('k3s ctr import', 'sin registro'), ('kubectl apply', 'infra y docs'), ('2 pods', 'NODE_ID = nombre')]),
    '<b>Figura A25.21.</b> Cada pod se llama distinto, así que cada uno es un dueño distinto.')
add(f('k8s/infra.yaml', 'yaml'))
add(f('k8s/docs.yaml', 'yaml'))
add(code('bash', 'docker save docs:0.1.0 | sudo k3s ctr images import -\nkubectl apply -f k8s/infra.yaml -f k8s/docs.yaml\nkubectl -n docs get pods'))

# ---------------------------------------------------------------- hilos
h2('hilos', 'La versión con hilos')
p(f'Con el candado, muchos hilos traen cambios y hacen fila para tocar el documento, y cada cambio paga su propio <code>COMMIT</code>. La otra forma es que <b>un solo hilo</b> sea dueño de cada documento, con un buzón: los demás solo dejan mensajes. Nadie más toca el texto, así que no hace falta candado, y lo que se juntó mientras se escribía el lote anterior entra en una sola transacción (<i>group commit</i>, <a href="{M31}#persistencia">M31</a>). La teoría de hilos queda para la guía AH "Hilos en Java".')
act = []
for i, n in enumerate(['hilo de Ana', 'hilo de Beto', 'hilo de Redis']):
    act.append(box(20, 20 + i * 62, 140, 46, n, None, 'client'))
    act.append(edge('a25act', f'M162 {43 + i * 62} L236 105'))
act.append(box(240, 76, 170, 58, 'buzón', 'cola de 1000', 'queue'))
act.append(box(480, 76, 120, 58, 'actor', '1 hilo virtual', 'service'))
act.append(box(660, 76, 90, 58, 'log', '1 COMMIT', 'db'))
act.append(edge('a25act', 'M412 105 H476', label='hasta 100', lx=444, ly=96))
act.append(edge('a25act', 'M602 105 H656', label='lote', lx=629, ly=96))
fig(svg('a25act', 770, 206, 'Un actor por documento', 'Varios hilos dejan cambios en un buzón acotado. Un solo hilo los toma de a lotes de hasta cien y los guarda en una transacción.', '\n'.join(act)),
    '<b>Figura A25.22.</b> El buzón es lo único compartido.')
p('Con un <code>COMMIT</code> que tarde 5&#8239;ms (un supuesto, para hacer la cuenta), el candado guarda como mucho 1000&#8239;/&#8239;5 = 200 cambios por segundo de un documento; el actor, con lotes de 100, hasta 20&#8239;000. Con dos personas escribiendo no se nota: la diferencia aparece en un documento muy concurrido.')
add(f(J + 'session/DocActor.java', 'java'))
add(f(J + 'session/ActorOwners.java', 'java'))
p('Se activa con una variable, sin reconstruir:')
add(code('bash', 'DOCS_OWNER=actor docker compose up -d --wait app1 app2\nbash scripts/cliente-atrasado.sh'))

h3('hilos-fallas', 'Las fallas de concurrencia')
p('Tres, todas en las pruebas. <b>Dos actores para un documento:</b> cincuenta pestañas parten a la vez con un <code>CyclicBarrier</code> y la prueba exige revisiones de 1 a 50 sin huecos y una sola época. <b>Buzón lleno:</b> <code>offer</code> responde <code>FULL</code> sin bloquear al hilo que reparte. <b>Cambio que llega a un actor cerrado:</b> responde <code>CLOSED</code> y el cambio vuelve a entrar por el ruteo. El <code>@Timeout</code> convierte un deadlock en una prueba que falla.')
fig(compare('a25car', 'get y put contra computeIfAbsent', 'Con get y put dos hilos pueden crear dos actores del mismo documento. computeIfAbsent crea uno solo.',
            ['A: get da null', 'B: get da null', 'A: crea actor 1', 'B: crea actor 2', 'dos épocas, lotes rechazados'],
            ['A: computeIfAbsent crea actor 1', 'B: espera y recibe el actor 1', '', 'un solo actor', 'una sola época'], 'get + put', 'computeIfAbsent'),
    '<b>Figura A25.23.</b> Para verlo, cambia <code>computeIfAbsent</code> por un <code>get</code> seguido de un <code>put</code> y corre <code>ActorOwnersTest</code> varias veces.')
add(f(T + 'session/DocActorMailboxTest.java', 'java'))
p('Aun con dos actores el texto no se corrompe: la época rechaza al viejo y el cambio se reenvía. Se pierde tiempo, y por eso la prueba mira la época.')

h3('hilos-comparar', 'Las dos versiones, lado a lado')
add(table(['', 'Candado por documento', 'Actor por documento'], [
    ['Quién toca el texto', 'El hilo que trae el cambio, con el candado', 'Un solo hilo'],
    ['Transacciones', 'Una por cambio', 'Una por lote de hasta 100'],
    ['Quien entrega', 'Espera a que se guarde', 'Deja el cambio y sigue'],
    ['Si no da abasto', 'Los hilos se acumulan en el candado', 'El buzón se llena y se descarta'],
    ['Snapshot', 'Con el candado tomado', 'En otro hilo, con una copia inmutable'],
    ['Lo difícil', 'No olvidar el <code>unlock</code> ni la copia vieja', 'Cerrar el actor sin perder lo encolado'],
]))

# ---------------------------------------------------------------- límites
h2('limitaciones', 'Lo que no hace')
ul(['Sin autenticación ni permisos.',
    'Solo texto plano: sin negritas, comentarios ni deshacer colaborativo.',
    'Lo pendiente de una pestaña se pierde si recargas la página.',
    'Sin Redis no hay dueño y no salen acks. Lo confirmado sigue en PostgreSQL.',
    'El log nunca se compacta.',
    'Los cursores son aproximados mientras alguien escribe.',
    'En Compose la app corre como root. En producción, usa un usuario sin privilegios con el volumen preparado para él.',
    'Si muere la dueña, un cambio puede tardar hasta unos 15 segundos en confirmarse: hasta 10 de lease más hasta 5 del reenvío.'])

add(repo_box('a25', 'Sube el proyecto a un repositorio propio, por ejemplo <code>a25-docs</code>, y pega aquí el enlace. Antes de subirlo, comprueba que <code>git status</code> no muestre <code>.env</code>.', [
    ('pruebas', 'Las pruebas pasan con <code>./mvnw test</code>, incluidas las de TP1.'),
    ('dos', 'Dos ventanas en réplicas distintas escriben a la vez y terminan con el mismo texto.'),
    ('duenos', 'El dueño congelado no escribió con su época vieja y el cambio de Ana entró después.'),
    ('atrasado', 'El cambio sobre la revisión 0 quedó como la revisión 6, transformado.'),
    ('snapshot', 'Con el snapshot roto y sin ninguno, el texto fue el mismo.'),
    ('reconexion', 'El reenvío no duplicó texto.'),
    ('actor', 'Las pruebas del actor pasan, y viste fallar la de la época al cambiar <code>computeIfAbsent</code>.'),
]))

add(connect([
    ('Con A11, el álbum', 'Los snapshots usan el mismo almacén de objetos. <a href="a11-album.html">A11</a> suma las URLs firmadas, útiles para exportar un documento sin que los bytes pasen por la app.'),
    ('Con A12 y A13, las sesiones', 'El usuario deja de venir en la URL: <a href="a12-sesiones.html">A12</a> o <a href="a13-oauth.html">A13</a> autentican antes de subir a WebSocket.'),
    ('Con A08, un solo líder', '<a href="a08-lider.html">A08</a> usa la misma idea de lease con un número que protege la escritura, para un solo líder en lugar de uno por documento.'),
    ('Con M31', f'El diseño completo, con presencia, permisos, historial y la flota, está en <a href="{M31}">M31</a>.'),
]))
