/* Decisiones guiadas y predicciones de ML05 (Un ranker con LightGBM y features sin fugas). Formato en core/exercise.js. */

SD.defineExercise('ml05-ranker', {
  title: 'un ranker con features sin fugas',
  scenario: '<p>Tienes el laboratorio de ML00, el conteo de ML01 y MovieLens small. Vas a ordenar 200 candidatos por persona con diez features, comparar un ranker binario con LambdaMART, calibrar las probabilidades y servir el orden por HTTP sin que se cuele información del futuro. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'candidatos', type: 'single',
      prompt: 'Los candidatos son las 200 películas populares hasta t que la persona no vio. ¿Qué límite deja esa elección?',
      options: [
        'Ninguno: con diez features, el ranker puede traer películas que no estaban en la lista.',
        'Un positivo que no está entre los 200 no puede aparecer en la lista, ordene como ordene el ranker.',
        'El ranker no puede usar la popularidad como feature, porque ya se usó para elegir.',
        'El NDCG deja de estar definido para las personas con algún positivo fuera de la lista.'
      ],
      answer: 1,
      explain: 'El ranker solo reordena lo que recibe, así que <code>recall_de_candidatos</code> es el techo. La popularidad sigue sirviendo como feature, y el NDCG se calcula igual: los positivos que faltan quedan en el denominador. Está en <a href="#ae-consulta">una consulta y sus candidatos</a>.'
    },
    {
      id: 'instante', type: 'single',
      prompt: 'Para entrenar hacen falta etiquetas «del futuro» sin tocar la prueba. ¿Qué hace <code>de_entrenamiento</code>?',
      options: [
        'Usa como futuro el último 10&#8239;% del entrenamiento de cada persona, y t es su primer evento.',
        'Toma t como el primer evento de prueba, pero usa solo sus features y descarta sus etiquetas.',
        'Sortea un 10&#8239;% de los eventos de cada persona como etiquetas, sin mirar su fecha.',
        'Usa una fecha de corte común y deja fuera a quien no calificó nada después de ella.'
      ],
      answer: 0,
      explain: 'Se repite la partición por tiempo un nivel adentro. Mirar el instante de la prueba mete información de ella en el entrenamiento, y sortear eventos rompe el orden: las features verían cosas posteriores a las etiquetas. Está en el <a href="#paso-consultas">paso 2</a>.'
    },
    {
      id: 'join', type: 'single',
      prompt: '¿Por qué la condición del ASOF JOIN es <code>q.t &gt; a.ts</code> y no <code>q.t &gt;= a.ts</code>?',
      options: [
        'Porque DuckDB no admite la desigualdad con igual en un ASOF JOIN.',
        'Porque con igual la consulta tarda más: tiene que comparar cada fila de la derecha dos veces antes de elegir.',
        'Porque t es el instante del primer evento futuro: con igual, la etiqueta entraría en la feature.',
        'Porque los instantes se guardan sin zona y dos iguales pueden ser de días distintos.'
      ],
      answer: 2,
      explain: 't es justamente la hora de una de las calificaciones que se quieren predecir. Con mayor o igual, el acumulado de t la incluiría: una fuga de un solo evento, la más difícil de ver. Está en <a href="#ae-pit">point-in-time</a>.'
    },
    {
      id: 'objetivo', type: 'single',
      prompt: 'Vas a multiplicar la probabilidad de que guste por el margen de cada película. ¿Qué ranker sirve?',
      options: [
        'LambdaMART, porque optimiza el NDCG y por eso sus puntajes son probabilidades más exactas.',
        'Cualquiera: los dos devuelven un número entre 0 y 1 con el mismo significado.',
        'LambdaMART, aplicando una sigmoide a su puntaje para convertirlo en probabilidad.',
        'El binario calibrado: su salida significa una frecuencia; la de LambdaMART solo ordena.'
      ],
      answer: 3,
      explain: 'El puntaje de LambdaMART no está en ninguna escala: ni acotado ni ligado a una frecuencia, y una sigmoide no lo arregla por sí sola. Está en <a href="#ae-lambdamart">aprender a ordenar</a> y <a href="#ae-calibracion">calibración</a>.'
    },
    {
      id: 'apartar', type: 'single',
      prompt: 'Para calibrar se aparta el 20&#8239;% de los datos. ¿Qué se sortea?',
      options: [
        'Filas sueltas, para que la curva vea todas las personas.',
        'Consultas enteras: ninguna queda repartida entre los árboles y la curva.',
        'Las películas, para que la curva se ajuste con ítems que el modelo no conoce.',
        'Nada: la curva se ajusta mejor con las mismas filas con que se entrenó.'
      ],
      answer: 1,
      explain: 'Las filas de una consulta comparten las features de la persona: repartirlas hace que la curva se ajuste sobre casos que el modelo ya vio en parte. Con las mismas filas de entrenamiento, las probabilidades parecen mejores de lo que son. Está en el <a href="#paso-ranker">paso 5</a>.'
    },
    {
      id: 'curva', type: 'single',
      prompt: 'La curva isotónica se guarda en JSON y no como el objeto de scikit-learn con pickle. ¿Por qué?',
      options: [
        'Porque pickle no puede guardar los arreglos de NumPy que tiene el objeto.',
        'Porque JSON hace que np.interp sea más preciso que el método del objeto, que redondea los puntos.',
        'Porque cargar un pickle puede ejecutar código y ata el servicio a la versión de la librería.',
        'Porque el JSON se puede reentrenar en el servicio sin volver a leer las etiquetas.'
      ],
      answer: 2,
      explain: 'Son dos listas de números: no hace falta más. Un pickle es un programa para reconstruir objetos, y cargar uno ajeno ejecuta lo que traiga. Está en el <a href="#paso-calibrar">paso 6</a>.'
    },
    {
      id: 'vara', type: 'single',
      prompt: 'LambdaMART tiene un NDCG@10 algo mayor que el conteo y el intervalo de la diferencia incluye el cero. ¿Qué concluyes?',
      options: [
        'Que no está demostrado que le gane: con estas personas, la diferencia puede ser ruido.',
        'Que le gana: la media es mayor, y el intervalo solo describe la dispersión entre usuarios.',
        'Que pierde: un intervalo que incluye el cero significa que el modelo es peor.',
        'Que hay una fuga, porque un modelo sin fugas siempre gana por mucho al conteo.'
      ],
      answer: 0,
      explain: 'El intervalo pareado dice qué diferencias son compatibles con los datos. Si el cero está dentro, no hay evidencia suficiente en ninguna dirección. Está en el <a href="#paso-informe">paso 7</a>.'
    },
    {
      id: 'servir', type: 'single',
      prompt: 'La API llama a <code>features.armar</code> en cada request en lugar de leer features precalculadas. ¿Qué se gana y qué cuesta?',
      options: [
        'Se gana velocidad, porque DuckDB guarda en caché el resultado de la consulta anterior.',
        'Se gana una sola definición de las features, y cuesta latencia que crece con el catálogo.',
        'Se gana que no haya skew de ningún tipo, ni siquiera de zona, y no cuesta nada medible.',
        'Se gana que el modelo aprenda de cada request, a cambio de más memoria.'
      ],
      answer: 1,
      explain: 'Con una sola función no puede haber dos definiciones. El skew de configuración sigue siendo posible: la falla 2 cambia solo la zona. Y la grilla contra todo el catálogo no escala. Está en el <a href="#paso-api">paso 8</a>.'
    }
  ]
});

SD.defineExercise('ml05-p-laboratorio', {
  kind: 'predict', title: 'el umbral',
  scenario: '<p>Sin definir ninguna variable de entorno, una persona califica una película con 3.5.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Cuenta como positivo?', options: ['Sí', 'No', 'Solo para el conteo de ML01'], fixed: true, answer: 1,
    explain: '<code>UMBRAL_POSITIVO</code> vale 4.0 salvo que definas <code>RECO_UMBRAL</code>, y lo usan el conteo y las etiquetas.' }]
});

SD.defineExercise('ml05-p-consultas', {
  kind: 'predict', title: 'el último tramo',
  scenario: '<p>Una persona tiene 25 eventos en el entrenamiento.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Cuántos de sus eventos hacen de futuro en <code>de_entrenamiento</code>?', options: ['1', '2', '3', '5'], fixed: true, answer: 1,
    explain: '25 × 0.1 = 2.5, y <code>astype(int)</code> corta hacia abajo: 2. El mínimo de 1 lo pone <code>clip</code>.' }]
});

SD.defineExercise('ml05-p-features', {
  kind: 'predict', title: 'los candidatos de una consulta',
  scenario: '<p>La consulta es de la persona 3, el 2 de enero a las 08:00. Antes de ese instante: las personas 1 y 2 calificaron la película 1 con 5.0 y 4.0 el 1 de enero, y la persona 3 calificó la película 3 con 4.0 el 2 a las 03:00. La persona 1 calificó la película 2 con 3.0 el 2 a las 10:00.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Qué películas son candidatas?', options: ['Solo la 1', 'La 1 y la 2', 'La 1 y la 3', 'La 1, la 2 y la 3'], fixed: true, answer: 0,
    explain: 'La 2 tiene su primer evento después de t, así que no existe todavía; la 3 ya la vio la persona 3.' }]
});

SD.defineExercise('ml05-p-lote', {
  kind: 'predict', title: 'cuántas filas',
  scenario: '<p>El lote de entrenamiento tiene 610 consultas y deja <code>CANDIDATOS</code> en su valor.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Cuántas filas puede tener como máximo?', options: ['6 100', '12 200', '122 000', '5 942 620'], fixed: true, answer: 2,
    explain: '610 × 200 = 122 000. 5 942 620 es la grilla contra todas las películas, antes de filtrar.' }]
});

SD.defineExercise('ml05-p-ranker', {
  kind: 'predict', title: 'los grupos',
  scenario: '<p>La columna <code>qid</code> de las filas es [3, 3, 4, 4, 4, 3].</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Qué devuelve <code>ranker.grupos</code>?', options: ['[2, 3, 1]', '[3, 3]', 'Un ValueError'], fixed: true, answer: 2,
    explain: 'La consulta 3 aparece en dos tramos: la función lo frena. LightGBM, en cambio, aceptaría [2, 3, 1] sin decir nada.' }]
});

SD.defineExercise('ml05-p-calibrar', {
  kind: 'predict', title: 'tres filas al revés',
  scenario: '<p>Tres filas con puntajes 0.2, 0.5 y 0.8 y resultados 1, 0 y 0.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Qué probabilidad les pone la isotónica a las tres?', options: ['1, 0 y 0', '0.2, 0.5 y 0.8', '1/3 a las tres', '0.5 a las tres'], fixed: true, answer: 2,
    explain: 'La curva no puede bajar, así que junta las tres y les pone su promedio: (1 + 0 + 0) / 3.' }]
});

SD.defineExercise('ml05-p-informe', {
  kind: 'predict', title: 'un empate',
  scenario: '<p>Dos candidatos de la misma consulta reciben el mismo puntaje. Uno tiene <code>pos_cand</code> 7 y el otro 3.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Cuál queda primero?', options: ['El de pos_cand 3', 'El de pos_cand 7', 'Cambia en cada corrida'], fixed: true, answer: 0,
    explain: '<code>listas</code> ordena por puntaje descendente y después por <code>pos_cand</code> ascendente.' }]
});

SD.defineExercise('ml05-p-api', {
  kind: 'predict', title: 'un instante con zona',
  scenario: '<p>Pides el ranking con <code>en=2018-01-09T18:00:00-06:00</code>.</p>',
  steps: [{ id: 'valor', type: 'single', prompt: '¿Qué instante muestra el campo <code>en</code> de la respuesta?', options: ['2018-01-09 18:00:00', '2018-01-10 00:00:00', '2018-01-09 12:00:00'], fixed: true, answer: 1,
    explain: '<code>a_utc</code> convierte a UTC: seis horas más que las 18:00 es la medianoche del día siguiente.' }]
});
