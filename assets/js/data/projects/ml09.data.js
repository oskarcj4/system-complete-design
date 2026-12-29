/* Decisiones guiadas de ML09 (Un feed de punta a punta en 200 ms). Formato en core/exercise.js. */

SD.defineExercise('ml09-feed', {
  title: 'un feed de punta a punta en 200 ms',
  scenario: '<p>Tienes MovieLens small, una API que tiene que responder en 200&#8239;ms y piezas que van a fallar: Redis, el ranker, una película que se vuelve viral y un modelo nuevo que sale mal. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'presupuesto', type: 'single',
      prompt: 'La request ya gastó 140&#8239;ms y le toca al ranker, que tiene un límite propio de 80&#8239;ms. ¿Cuánto tiempo recibe?',
      options: [
        'Sus 80&#8239;ms completos, porque el límite de cada etapa es fijo y no depende de las demás.',
        'Los 30&#8239;ms que quedan del total: 60 menos el margen reservado no alcanza para más.',
        'Nada: con más de la mitad del presupuesto gastado, la etapa se salta siempre.',
        'Los 60&#8239;ms que quedan, porque el margen solo se usa cuando una etapa falla.'
      ],
      answer: 1,
      explain: 'El límite es el menor entre el de la etapa y el total menos el margen menos lo gastado: 200 − 30 − 140 = 30&#8239;ms. El margen queda para armar la respuesta. Está en <a href="#paso-etapas">el paso 8</a>.'
    },
    {
      id: 'features', type: 'single',
      prompt: '¿Por qué el repaso del entrenamiento y el consumidor llaman a la misma función <code>aplicar</code>?',
      options: [
        'Para que el entrenamiento corra más rápido, porque la función ya está optimizada para Redis.',
        'Para que el modelo reciba al servir las mismas features, calculadas igual, que al entrenar.',
        'Para que el consumidor pueda reentrenar el ranker cada vez que llega un evento nuevo.',
        'Para que Redis y los archivos de datos guarden exactamente las mismas claves y tipos.'
      ],
      answer: 1,
      explain: 'Dos implementaciones de la misma feature terminan distintas, y el modelo ve en producción algo que no aprendió. La función no toca Redis ni reentrena. Está en <a href="#paso-features">el paso 3</a>.'
    },
    {
      id: 'fuga', type: 'single',
      prompt: 'En el repaso, ¿por qué el evento se aplica al estado <em>después</em> de armar sus filas?',
      options: [
        'Porque así la fila refleja lo que se sabía antes del evento, que es lo que habrá al servir.',
        'Porque así el estado se escribe en lotes y el entrenamiento hace menos operaciones.',
        'Porque así las negativas se sortean entre películas que la persona ya había visto antes.',
        'Porque así el primer evento de cada persona queda fuera y no entra el arranque en frío.'
      ],
      answer: 0,
      explain: 'Si el evento se aplica antes, sus propias huellas entran en la fila y el modelo aprende a adivinar lo que ya se le dijo: fuga del futuro. Está en <a href="#paso-ranker">el paso 5</a>.'
    },
    {
      id: 'idem', type: 'single',
      prompt: 'El consumidor aplica un evento en Redis y muere antes de confirmar el offset. ¿Qué pasa al reiniciar?',
      options: [
        'El evento se pierde, porque el broker ya lo había entregado una vez a ese grupo.',
        'El evento se cuenta dos veces, porque Redis no puede saber que ya lo había aplicado.',
        'El evento vuelve a llegar y la marca con su id hace que no se aplique otra vez.',
        'El broker descarta el evento al notar que el consumidor anterior dejó de responder.'
      ],
      answer: 2,
      explain: 'Se confirma después de aplicar, así que la entrega es al menos una vez. La marca <code>evt:…</code> se escribe en la misma transacción que los efectos. Está en <a href="#paso-eventos">el paso 7</a>.'
    },
    {
      id: 'cupo', type: 'single',
      prompt: 'La request abandona al ranker por timeout. ¿Cuándo vuelve el lugar del cupo?',
      options: [
        'En cuanto vence el límite, para que la siguiente request pueda puntuar sin esperar.',
        'Cuando el hilo termina de verdad, porque el cálculo sigue usando un núcleo.',
        'Al reiniciar el proceso, porque un hilo abandonado ya no se puede recuperar.',
        'Cinco segundos después, que es lo que tarda en cerrarse el corte de circuito.'
      ],
      answer: 1,
      explain: 'Un timeout deja de esperar, pero no detiene el hilo. Liberar el lugar antes permitiría acumular hilos sin límite. Está en <a href="#paso-etapas">el paso 8</a>.'
    },
    {
      id: 'caliente', type: 'single',
      prompt: 'Todas las requests leen la clave <code>popular</code>. ¿Qué hace el servicio para que no sea una clave caliente?',
      options: [
        'La copia en varias claves y cada request elige una al azar para repartir la carga.',
        'La guarda un segundo en la memoria del proceso y lee de Redis solo cuando vence.',
        'La recalcula en cada request a partir de las claves de cada película candidata.',
        'La deja sin caché, porque Redis atiende un millón de lecturas por segundo de cualquier clave.'
      ],
      answer: 1,
      explain: 'Un caché local de un segundo deja una lectura por segundo y por proceso. Replicar la clave también sirve, pero no es lo que hace este código. Está en <a href="#falla-viral">la falla 3</a>.'
    },
    {
      id: 'canary', type: 'single',
      prompt: 'Con el canary al 10&#8239;%, v2 ordena mal pero no tarda más ni lanza errores. ¿Qué lo detecta aquí?',
      options: [
        'El contador de degradaciones, porque un modelo malo hace que más etapas fallen.',
        'El p99 de la etapa del ranker, porque un orden peor obliga a puntuar más candidatos.',
        'La evaluación offline contra la línea base, que corre antes de encender el canary.',
        'El corte de circuito, que se abre cuando el modelo devuelve puntajes demasiado bajos.'
      ],
      answer: 2,
      explain: 'Las métricas de servicio miden si el sistema responde, no si responde bien. Esta guía no registra clics, así que la puerta de calidad es <code>feed evaluar</code>. Está en <a href="#falla-canary">la falla 4</a>.'
    },
    {
      id: 'base', type: 'single',
      prompt: 'El intervalo de la diferencia entre v1 y lo popular incluye el 0. ¿Qué concluyes?',
      options: [
        'Con estos datos no se puede decir que el ranker le gane a contar lo popular.',
        'El ranker es peor que lo popular y hay que volver a la línea base de inmediato.',
        'El ranker gana por poco, así que conviene subirlo porque cuesta casi lo mismo.',
        'La medición está mal, porque una diferencia pareada no puede incluir el cero.'
      ],
      answer: 0,
      explain: 'Un intervalo que cruza el 0 es compatible con ganar y con perder. No prueba que sea peor. Para decidir hace falta más tráfico o un cambio mayor. Está en <a href="#paso-ranker">el paso 5</a>.'
    }
  ]
});

SD.defineExercise('ml09-p-datos', {
  kind: 'predict', title: 'los tres tramos',
  scenario: '<p><code>tramos</code> corta los eventos ordenados en 0.70 y 0.85.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: 'Con 1 000 eventos, ¿cuántos quedan en cada tramo?',
    options: ['700, 150 y 150', '700, 85 y 215', '850, 150 y 0'], answer: 0,
    explain: 'El segundo corte está en la posición 850, así que el tramo del medio va de 700 a 850.'
  }]
});

SD.defineExercise('ml09-p-offline', {
  kind: 'predict', title: 'un coseno a mano',
  scenario: '<p>La película A es positiva para las personas 1 y 2. La película B, solo para la 1.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Qué coseno calcula <code>vecinos</code> entre A y B?',
    options: ['0.50', 'cerca de 0.71', '1.00'], answer: 1, fixed: true,
    explain: 'Una persona en común dividida por la raíz de 2 × 1.'
  }]
});

SD.defineExercise('ml09-p-features', {
  kind: 'predict', title: 'un voto bajo',
  scenario: '<p>Una persona nueva califica con 2.0 una película de Drama. El umbral de positivo es 4.0.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Qué cambia en su estado?',
    options: [
      'Entra en vistos y suma a n y a suma, pero no a recientes ni géneros.',
      'Entra en vistos y en recientes, y suma Drama a sus géneros favoritos.',
      'No cambia nada, porque los votos por debajo del umbral se descartan.'
    ],
    answer: 0,
    explain: 'Todo lo calificado cuenta como visto y como voto. Solo lo positivo mueve recientes y géneros.'
  }]
});

SD.defineExercise('ml09-p-candidatos', {
  kind: 'predict', title: 'dos recientes con un vecino en común',
  scenario: '<p>Los vecinos de 1 son 3 (0.5) y 4 (0.4). El vecino de 2 es 4 (0.3).</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Cuál queda primera en <code>por_item([1, 2], …)</code>?',
    options: ['La 3, con 0.5', 'La 4, con 0.7', 'La 4, con 0.4'], answer: 1,
    explain: 'Los cosenos se suman: 0.4 + 0.3.'
  }]
});

SD.defineExercise('ml09-p-ranker', {
  kind: 'predict', title: 'un canary sin candidato',
  scenario: '<p>Arrancas con <code>FEED_CANARY=100</code>, pero en el disco solo está <code>ranker-v1.txt</code>.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Qué versión recibe cada persona?',
    options: [
      'Ninguna: la API no arranca porque falta el modelo que se le pide.',
      'v1: sin v2 cargado, el porcentaje del canary no tiene efecto.',
      'v2: la API entrena un modelo nuevo antes de atender la request.'
    ],
    answer: 1,
    explain: '<code>version_para</code> devuelve v2 solo si hay v2. Solo v1 es obligatorio para arrancar.'
  }]
});

SD.defineExercise('ml09-p-tienda', {
  kind: 'predict', title: 'el mismo evento dos veces',
  scenario: '<p>Llamas a <code>aplicar_evento</code> dos veces con el mismo <code>event_id</code> y un voto de 5.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Cuánto sube la película en <code>popular</code>?',
    options: ['Nada', '1', '2'], answer: 1, fixed: true,
    explain: 'La segunda llamada encuentra la marca y devuelve <code>False</code> sin tocar nada.'
  }]
});

SD.defineExercise('ml09-p-eventos', {
  kind: 'predict', title: 'un mensaje sin rating',
  scenario: '<p>Alguien publica en el tópico un JSON sin el campo <code>rating</code>.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Qué hace el consumidor?',
    options: [
      'Lo informa como descartado, confirma el offset y sigue con el siguiente.',
      'No lo confirma y lo vuelve a leer hasta que alguien lo corrija a mano.',
      'Lo aplica con un rating de 0 para que la persona lo tenga como visto.'
    ],
    answer: 0,
    explain: 'Reintentar un mensaje mal formado no lo arregla y trabaría la partición.'
  }]
});

SD.defineExercise('ml09-p-etapas', {
  kind: 'predict', title: 'el recorte del límite',
  scenario: '<p>Total 200&#8239;ms, margen 30&#8239;ms, gastados 160&#8239;ms. La etapa de filtros tiene 15&#8239;ms.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Cuánto tiempo recibe?',
    options: ['15 ms', '10 ms', '40 ms'], answer: 1, fixed: true,
    explain: 'El menor entre 15 y 200 − 30 − 160 = 10.'
  }]
});

SD.defineExercise('ml09-p-servicio', {
  kind: 'predict', title: 'una película retirada',
  scenario: '<p>Antes de pedir el feed, alguien agrega la 40 al conjunto <code>retiradas</code>. La 40 es la más popular.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Dónde aparece en la respuesta?',
    options: [
      'No aparece: el filtro duro la quita antes de que la vea el ranker.',
      'Al final de la página, porque el ranker le baja el puntaje a cero.',
      'En el primer lugar, porque la lista popular se guarda en el proceso.'
    ],
    answer: 0,
    explain: 'Los filtros van después de las fuentes y antes del ranker, así que ni se puntúa.'
  }]
});

SD.defineExercise('ml09-p-api', {
  kind: 'predict', title: 'un voto fuera de rango',
  scenario: '<p>Mandas <code>POST /v1/eventos</code> con <code>"rating": 6</code>.</p>',
  steps: [{
    id: 'a', type: 'single', prompt: '¿Qué responde la API?',
    options: ['202, y lo descarta el consumidor', '422, sin publicar nada', '503, porque el broker lo rechaza'], answer: 1,
    explain: 'El modelo de entrada limita el rating a 0.5 a 5 y FastAPI responde 422 antes de publicar.'
  }]
});
