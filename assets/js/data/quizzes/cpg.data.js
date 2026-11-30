/* Checkpoint G: examen integrador de la Parte VII (M54 a M61). Cuatro preguntas por cada par de módulos y cuatro
   que cruzan la parte. Cada explicación dice qué módulo repasar. Todo defensivo. */
SD.defineQuiz('cpg', {
  title: 'Examen del Checkpoint G',
  pass: 0.7,
  questions: [
    {
      id: 'repudio', type: 'single',
      prompt: 'En el modelo de Tienda Norte, "soporte borra pedidos y no queda rastro de quién fue" es una amenaza de la letra:',
      options: [
        'T, manipulación: alguien cambia datos de la base que no le corresponden a su rol',
        'R, repudio: alguien niega una acción y no hay registro que lo contradiga',
        'E, elevación: soporte hace algo que su rol en el panel no le permite'
      ],
      answer: 1,
      explain: 'Lo que falta no es un permiso sino la prueba: soporte puede borrar pedidos, pero nada registra quién lo hizo. Por eso la mitigación es un log de auditoría fuera del alcance del panel, y la detección 3 de M59 vigila los borrados en masa. Repasa M54 (#stride).'
    },
    {
      id: 'transferir', type: 'single',
      prompt: 'Tienda Norte no guarda números de tarjeta: el proveedor de pagos los tokeniza. Frente a ese riesgo, ¿qué respuesta es?',
      options: [
        'Evitar, porque la tienda quita el dato y con él desaparece el riesgo entero',
        'Aceptar, porque la tienda deja el riesgo por escrito y con fecha de revisión',
        'Transferir, porque el riesgo pasa a otro que lo maneja mejor que la tienda'
      ],
      answer: 2,
      explain: 'El riesgo de las tarjetas sigue existiendo, pero lo carga el PSP, que está preparado para eso (M27). Evitar sería quitar la funcionalidad o el dato sin que nadie más lo tenga, como no pedir la fecha de nacimiento. Repasa M54 (#priorizar).'
    },
    {
      id: 'bloquear', type: 'single',
      prompt: '¿Qué hallazgos conviene que <b>bloqueen</b> el pipeline, en lugar de solo avisar?',
      options: [
        'Los que casi nunca dan falso positivo: una llave con formato real o una crítica explotable',
        'Todos los de severidad media o más del SAST, para que la deuda no se acumule',
        'Ninguno: el pipeline avisa y la revisión manual del PR decide qué se arregla'
      ],
      answer: 0,
      explain: 'Un bloqueo que falla seguido por ruido enseña al equipo a saltarlo. Se bloquea solo con lo de alta precisión (secretos reales, dependencias críticas explotables, reglas de SAST muy precisas sobre código nuevo) y el resto avisa. Repasa M55 (#pipeline).'
    },
    {
      id: 'bola', type: 'single',
      prompt: 'Un BOLA (la API devuelve el pedido de otro cliente si cambias el id) llega hasta el PR. ¿Qué lo atrapa?',
      options: [
        'El SAST, que sigue el id desde la URL hasta la consulta y ve que no filtra por dueño',
        'La revisión de código y una prueba que pide el pedido de otra cuenta y espera un 404',
        'El DAST baseline, que prueba ids consecutivos en cada endpoint que va descubriendo'
      ],
      answer: 1,
      explain: 'El código de un BOLA es correcto para un escáner: la consulta es válida y el id es un número. Lo que falta es una regla de negocio (quién es el dueño), y eso lo ven una persona que revisa y una prueba de abuso. Repasa M55 (#pipeline) y M80.'
    },
    {
      id: 'sbomvex', type: 'single',
      prompt: 'Sale una CVE nueva en una librería de Java. ¿Qué pregunta responde el SBOM y cuál el VEX?',
      options: [
        'El SBOM dice qué tan grave es la CVE; el VEX dice en qué imágenes está la librería',
        'El SBOM dice si la imagen está firmada; el VEX dice si la firma es del workflow de main',
        'El SBOM dice si tienes la librería; el VEX dice si la vulnerabilidad te afecta de verdad'
      ],
      answer: 2,
      explain: 'El SBOM es la lista de ingredientes de cada artefacto: buscas el componente en todos los desplegados. El VEX es la declaración del dueño del producto: affected, not_affected con su justificación, fixed o under_investigation. Repasa M56 (#sbom).'
    },
    {
      id: 'slsa', type: 'single',
      prompt: 'Con SLSA build L3, ¿quién firma la <b>provenance</b> de una imagen?',
      options: [
        'La plataforma de build, aislada del paso que compila, y no el propio build',
        'La persona que hizo el último commit, con su llave GPG personal del repositorio',
        'El registro de imágenes, en el momento en que recibe el push de la imagen'
      ],
      answer: 0,
      explain: 'Si el build pudiera firmar su propia provenance, quien lo comprometa también podría mentir en ella. En L3 el build corre aislado y la plataforma firma lo que observó. En GitHub Actions se llega con un workflow reutilizable aislado. Repasa M56 (#slsa).'
    },
    {
      id: 'base64', type: 'single',
      prompt: 'Un Secret de Kubernetes recién creado, sin configurar nada más, queda guardado en etcd:',
      options: [
        'Cifrado con AES por el API server, con una clave que genera al instalar el clúster',
        'En base64, que cualquiera decodifica; el cifrado en reposo hay que activarlo',
        'Cifrado con la clave del service account dueño del namespace donde se creó'
      ],
      answer: 1,
      explain: 'Base64 es una forma de escribir bytes, no de esconderlos. Por defecto los Secrets se guardan sin cifrar en etcd; hace falta el cifrado en reposo (KMS v2, con envelope encryption), RBAC sin get ni list de secrets, y cuidado con create pods. Repasa M57 (#secretos-k8s).'
    },
    {
      id: 'pss', type: 'single',
      prompt: 'Quieres llevar el namespace <code>tienda</code> a <b>restricted</b> sin romper despliegues. ¿Cuál es la secuencia segura?',
      options: [
        'enforce: restricted desde el primer día, y arreglar cada pod que el API server rechace',
        'audit: privileged durante un mes para tener la línea base, y después enforce: restricted',
        'enforce: baseline y audit: restricted; subir enforce cuando el audit log quede limpio'
      ],
      answer: 2,
      explain: 'Se exige un nivel y se mide el siguiente. El modo audit anota las violaciones de restricted sin rechazar nada, y warn se las muestra a quien aplica el manifiesto; cuando el audit log queda limpio, se sube enforce. Repasa M57 (#pss).'
    },
    {
      id: 'kevepss', type: 'single',
      prompt: '¿Qué diferencia al catálogo <b>KEV</b> de CISA del <b>EPSS</b>?',
      options: [
        'El KEV es explotación confirmada; el EPSS, la probabilidad de explotación en 30 días',
        'El KEV mide el impacto técnico de cada CVE; el EPSS mide qué tan fácil es explotarla',
        'El KEV solo cubre software de gobierno; el EPSS cubre todo el software comercial'
      ],
      answer: 0,
      explain: 'Son dos medidas de probabilidad: el KEV es explotación ya observada y el EPSS es un modelo que publica cada día la probabilidad de actividad en los próximos 30 días. El impacto técnico es lo que sí mide bien CVSS. Repasa M58 (#kev) y (#epss).'
    },
    {
      id: 'cvss', type: 'single',
      prompt: 'Con cinco arreglos por semana, ordenar los hallazgos <b>solo por CVSS</b> sale mal porque:',
      options: [
        'CVSS 4.0 ya trae la probabilidad de explotación en su vector, así que duplica lo que suma el EPSS',
        'Arregla "críticos" que nadie explota o no se alcanzan, y deja abiertos los del KEV expuestos',
        'Da puntajes casi iguales a todo, así que el orden entre ellos termina siendo al azar'
      ],
      answer: 1,
      explain: 'CVSS mide la gravedad técnica, no la probabilidad ni la exposición ni el valor del activo. En el widget de M58, "solo CVSS" cierra menos de la mitad del riesgo y deja abiertos cinco de los siete del KEV; el riesgo combinado cierra más del 80 % con los mismos cinco arreglos. Repasa M58 (#priorizar).'
    },
    {
      id: 'fatiga', type: 'single',
      prompt: 'Una regla genera 200 alertas por día y cada una lleva 10 minutos de triaje. ¿Qué dice esa cuenta?',
      options: [
        'Son unas 3.3 horas por día, medio turno de una persona: un costo aceptable',
        'Son unas 33 horas de analista por día: más de cuatro personas solo cerrando alertas',
        'Son 2 000 minutos por semana, unas 5 horas por día repartidas en todo el equipo'
      ],
      answer: 1,
      explain: '200 × 10 = 2 000 minutos por día, unas 33 horas. Una regla de precisión baja no es "un poco ruidosa": se come al equipo y le enseña a ignorar las alertas, y la real pasa de largo. Repasa M59 (#calidad).'
    },
    {
      id: 'ioc', type: 'single',
      prompt: 'Ninguna de las diez primeras detecciones de Tienda Norte depende de un IOC. ¿Por qué?',
      options: [
        'Los IOC solo sirven en Windows, y la tienda corre todo sobre Linux y Kubernetes',
        'Los feeds de IOC son caros, y el presupuesto de seguridad de la tienda no alcanza para pagar uno',
        'Una IP o un hash los cambia el atacante en minutos; un comportamiento le cuesta más cambiarlo'
      ],
      answer: 2,
      explain: 'Las reglas buscan comportamientos (leer 500 pedidos ajenos en una hora, una shell en el contenedor de la API), que son lo que al atacante le cuesta cambiar. Los IOC se usan en el enriquecimiento, no como base de la detección. Repasa M59 (#sigma) y (#tienda).'
    },
    {
      id: 'contener', type: 'single',
      prompt: 'Falco avisa de una shell dentro de un pod de la API. ¿Cuál es la primera contención correcta?',
      options: [
        'Aislar el pod con una NetworkPolicy de cuarentena y cambiarle la etiqueta app, sin borrarlo',
        'Borrar el pod con kubectl delete, para que el ReplicaSet cree uno limpio en segundos',
        'Hacer un rollout restart del deployment entero, por si hay más pods comprometidos en otros nodos'
      ],
      answer: 0,
      explain: 'Se elige la acción más chica que corte el daño. La cuarentena corta la red, el cambio de etiqueta lo saca del ReplicaSet y del Service, y el pod sigue vivo con su memoria y su disco para investigarlo. Borrar o reiniciar borra la evidencia. Repasa M60 (#contener).'
    },
    {
      id: 'volatilidad', type: 'order',
      prompt: 'Ordena qué se recolecta primero en un servidor comprometido, según el orden de volatilidad de RFC 3227:',
      items: [
        'La lista de procesos con sus argumentos y las conexiones de red abiertas',
        'Una copia de la memoria, con una herramienta preparada de antemano',
        'Un snapshot del volumen del disco',
        'Los logs que ya están en el SIEM y los backups'
      ],
      explain: 'Primero lo que se pierde en segundos o al apagar, al final lo que dura años. Todo se escribe fuera del sistema investigado, y las herramientas del propio servidor pueden estar alteradas si el atacante tuvo root. Repasa M60 (#evidencia).'
    },
    {
      id: 'dmarc', type: 'single',
      prompt: 'Un mensaje con <code>From: pedidos@tiendanorte.example</code> pasa <b>DMARC</b> cuando:',
      options: [
        'Pasan SPF y DKIM a la vez, con cualquier dominio en el sobre y en la firma',
        'Pasa SPF o DKIM con un dominio alineado con el del From, y basta con uno',
        'El servidor que lo manda tiene un registro PTR que apunta a tiendanorte.example'
      ],
      answer: 1,
      explain: 'DMARC agrega la alineación: SPF autentica el sobre y DKIM la firma, pero ninguno de los dos mira el From que ve la persona. Basta uno de los dos alineado; si ninguno lo está, decide la política (p=none, quarantine o reject). Repasa M61 (#dmarc).'
    },
    {
      id: 'parecido', type: 'single',
      prompt: 'Alguien registra <code>tiendan0rte.example</code>, con SPF, DKIM y DMARC en regla, y escribe a tus clientes. ¿Qué puede hacer la tienda?',
      options: [
        'Publicar p=reject en su DMARC, que los receptores también aplican a los dominios que se le parecen',
        'Poner el dominio parecido en el np= de su DMARC, para que sus mensajes se rechacen',
        'Vigilar Certificate Transparency para enterarse cuando aparece y pedir la baja al registrador'
      ],
      answer: 2,
      explain: 'DMARC protege tu dominio, no los parecidos: tiendan0rte.example es de otra persona y sus registros dicen la verdad sobre ese dominio. Lo que queda es enterarse temprano (el certificado nuevo en CT), pedir la baja y avisar a los clientes. Repasa M61 (#tienda).'
    },
    {
      id: 'hilo', type: 'single',
      prompt: 'La amenaza 2 de Tienda Norte (webhooks falsos que marcan pedidos como pagados) recorre toda la parte. ¿Cuál es su cadena?',
      options: [
        'Un WAF que bloquea los webhooks de IPs desconocidas, y una regla de Suricata en el borde',
        'Firma y consulta al PSP en el código, y una detección de más de 10 firmas inválidas en 5 minutos',
        'Un DAST semanal contra el endpoint del webhook y un plazo de parcheo de 72 horas'
      ],
      answer: 1,
      explain: 'Del threat model (M54) sale la mitigación en el diseño: verificar la firma y preguntarle al PSP antes de marcar el pedido (M39). Y de la misma amenaza sale la detección 4 de M59, que avisa cuando alguien prueba webhooks falsos. Repasa M54 (#tienda) y M59 (#tienda).'
    },
    {
      id: 'accion', type: 'single',
      prompt: 'En el postmortem de la llave filtrada por el CI, ¿cuál de estas es una <b>acción</b> que cuenta?',
      options: [
        'Pasar a OIDC hacia AWS y borrar las llaves de larga vida que tenía el CI',
        'Recordarle al equipo, en la próxima reunión, que cuide más los secretos',
        'Anotar en el informe que la causa raíz fue un error humano del desarrollador que subió el cambio'
      ],
      answer: 0,
      explain: 'Si una acción no cambia un control, una detección o el playbook, no es una acción. OIDC cambia el control (no hay llave que filtrar); un recordatorio no cambia nada y buscar un culpable rompe el postmortem sin culpas. Repasa M60 (#postmortem).'
    },
    {
      id: 'firma', type: 'multi',
      prompt: '¿Qué piezas hacen falta para que una imagen sin firmar <b>no corra</b> en el clúster y alguien <b>se entere</b>? Marca todas.',
      options: [
        'Firma keyless con cosign en el workflow de main',
        'Una política de admisión que exige la firma y la identidad del workflow',
        'Una detección que avisa cuando la admisión rechaza una imagen',
        'Un escaneo semanal de las imágenes con Trivy en el registro'
      ],
      answer: [0, 1, 2],
      explain: 'La firma la pone la cadena (M56), la admisión la exige en el clúster (M57) y la detección 8 de M59 avisa del intento. El escaneo de vulnerabilidades es útil, pero no dice nada sobre quién construyó la imagen ni la frena en la puerta. Repasa M56 (#verificar).'
    },
    {
      id: 'empezar', type: 'single',
      prompt: 'Una startup con una sola persona de seguridad arranca su programa. ¿Por dónde conviene empezar?',
      options: [
        'Por un SIEM con todas las fuentes conectadas, porque sin datos no se puede priorizar',
        'Por un pentest externo, que encuentra las fallas reales mejor que un modelo en papel',
        'Por un threat model de una tarde, que decide qué controles y detecciones van primero'
      ],
      answer: 2,
      explain: 'Toda la parte encadena desde el modelo: las amenazas ordenadas deciden qué bloquea el pipeline, qué se prioriza, qué se registra y qué detecciones se escriben primero. Un SIEM sin preguntas junta costo, y un pentest sin modelo prueba lo que el pentester elige. Repasa M54 (#proceso).'
    }
  ]
});
