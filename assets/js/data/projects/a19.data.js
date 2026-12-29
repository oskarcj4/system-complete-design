/* Decisiones guiadas de A19 (Del commit al clúster). Formato en core/exercise.js. */

SD.defineExercise('a19-gitops', {
  title: 'el despliegue de un equipo de cuatro personas',
  scenario: '<p>Un equipo de cuatro personas tiene un servicio como el de esta guía: pipeline en GitHub Actions, imagen en GHCR y un clúster que no está expuesto a internet. Te piden ocho decisiones.</p>',
  steps: [
    {
      id: 'camino', type: 'single',
      prompt: 'El clúster está detrás de un router, sin IP pública. ¿Cómo llega un cambio de <code>main</code> hasta él?',
      options: [
        'Se abre el puerto del API en el router y el pipeline aplica con un kubeconfig guardado.',
        'Un controlador que corre dentro del clúster lee Git y aplica lo que encuentra allí.',
        'El pipeline entra por SSH a una máquina de la red y corre <code>kubectl apply</code> desde ella.',
        'Cada persona aplica desde su portátil cuando el pipeline termina en verde.'
      ],
      answer: 1,
      explain: 'El controlador solo hace conexiones de salida y la credencial del clúster no sale de él. Abrir el API o entrar por SSH ponen una puerta hacia adentro y un secreto potente en el pipeline. Aplicar a mano es lo que se quería reemplazar.'
    },
    {
      id: 'referencia', type: 'single',
      prompt: '¿Qué escribes en el manifiesto para saber exactamente qué código corre?',
      options: [
        'La etiqueta <code>latest</code>, con <code>imagePullPolicy: Always</code> para que siempre baje lo último.',
        'La etiqueta con la fecha y la hora de la construcción.',
        'El digest de la imagen, que el pipeline obtiene al publicarla.',
        'La etiqueta con el número de versión del <code>pom.xml</code> del proyecto.'
      ],
      answer: 2,
      explain: 'El digest es el hash del manifiesto: no se puede apuntar a otra cosa. Cualquier etiqueta se puede volver a subir encima, y con <code>latest</code> además el manifiesto no cambia, así que Argo CD no tiene nada que aplicar.'
    },
    {
      id: 'permisos', type: 'single',
      prompt: 'El job que corre las pruebas, incluidas las de un pull request de un fork, ¿qué permisos lleva?',
      options: [
        'Solo <code>contents: read</code>, sin ningún secreto del repositorio ni permiso para escribir en él.',
        'Los que trae el repositorio por defecto, para no tener que mantenerlos.',
        '<code>contents: write</code>, por si las pruebas generan un informe que haya que guardar.',
        '<code>packages: write</code>, para publicar una imagen de prueba por cada pull request.'
      ],
      answer: 0,
      explain: 'Ese job ejecuta código que todavía nadie revisó. Con solo lectura, lo peor que puede hacer con el token es leer un repositorio que ya es público.'
    },
    {
      id: 'bucle', type: 'single',
      prompt: 'El pipeline escribe el digest en el mismo repositorio. ¿Qué evita que ese commit lance otra construcción?',
      options: [
        'Que Argo CD aplica el commit antes de que GitHub alcance a lanzar el workflow.',
        'Que el digest sería el mismo, así que la segunda corrida no tendría cambios que publicar.',
        'Que Actions detecta los ciclos solo y corta después de la tercera repetición.',
        'Que se hace con el <code>GITHUB_TOKEN</code> y solo toca <code>deploy/</code>, que el workflow ignora.'
      ],
      answer: 3,
      explain: 'Los eventos que provoca el <code>GITHUB_TOKEN</code> no lanzan workflows, y <code>paths-ignore</code> es el segundo cierre. El digest no sería necesariamente el mismo: el SHA del commit va dentro de la imagen.'
    },
    {
      id: 'mano', type: 'single',
      prompt: 'En un incidente alguien sube a 6 réplicas con <code>kubectl scale</code>, y al rato vuelven a ser 2. ¿Qué pasó?',
      options: [
        'El Deployment tiene un límite de réplicas y rechazó las que sobraban.',
        'Argo CD vio que el clúster no coincidía con Git y aplicó lo de Git.',
        'Los pods nuevos fallaron la readiness y Kubernetes los eliminó uno por uno.',
        'El nodo se quedó sin memoria y desalojó los pods más nuevos.'
      ],
      answer: 1,
      explain: 'Es <code>selfHeal</code>. El arreglo de emergencia también va por un commit, o se apaga antes la sincronización automática y se anota para volver a encenderla.'
    },
    {
      id: 'vuelta', type: 'single',
      prompt: 'La versión nueva responde mal y la anterior funcionaba. ¿Cómo vuelves?',
      options: [
        'Con <code>kubectl rollout undo</code> sobre el Deployment afectado.',
        'Borrando los pods para que Kubernetes vuelva a crear los de antes.',
        'Con <code>git revert</code> del commit que puso el digest nuevo.',
        'Con el botón de rollback de Argo CD, dejando la sincronización automática.'
      ],
      answer: 2,
      explain: 'El estado deseado está en Git: hasta que no cambie ahí, Argo CD repone lo roto. Borrar pods recrea la misma versión, y con sincronización automática Argo CD no permite su rollback.'
    },
    {
      id: 'secretos', type: 'single',
      prompt: 'La contraseña de la base, ¿dónde queda?',
      options: [
        'En un Secret creado fuera de Git, o cifrada con una herramienta pensada para eso.',
        'En <code>postgres.yaml</code> en base64, que no se lee a simple vista.',
        'En un secreto de GitHub Actions que el pipeline escribe en el manifiesto al desplegar.',
        'En <code>application.yaml</code>, dentro del jar, que no se publica como texto.'
      ],
      answer: 0,
      explain: 'Base64 no es cifrado. Que el pipeline la escriba en el manifiesto la deja en el historial de Git. Lo que va dentro del jar viaja con la imagen a cualquiera que la descargue.'
    },
    {
      id: 'apagado', type: 'single',
      prompt: 'Los encargos pasan a hacerse en hilos propios, fuera del request. ¿Qué cambia al desplegar?',
      options: [
        'Nada: el apagado ordenado de Tomcat espera a todos los hilos del proceso.',
        'Hay que subir <code>maxSurge</code> para que el pod viejo nunca llegue a apagarse.',
        'Alcanza con un <code>preStop</code> más largo que el encargo que más tarda.',
        'La aplicación tiene que esperar o devolver esos trabajos en su propio apagado.'
      ],
      answer: 3,
      explain: 'Tomcat solo conoce sus requests. Con un <code>SmartLifecycle</code>, la app deja de tomar, espera con un plazo y devuelve lo que no terminó. El <code>preStop</code> solo retrasa la señal, y un pod viejo se apaga igual en cada despliegue.'
    }
  ],
  solution: '<ul><li>El clúster tira de Git; nada entra desde afuera.</li><li>Se despliega por digest.</li><li>Cada job con lo mínimo, y el de pruebas sin escritura.</li><li>El commit del digest no vuelve a construir.</li><li>Git manda: los cambios a mano se revierten y la vuelta atrás es un <code>git revert</code>.</li><li>Los secretos no pasan por Git.</li><li>El trabajo fuera del request necesita su propio apagado.</li></ul>'
});
