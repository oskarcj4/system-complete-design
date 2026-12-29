/* Decisiones guiadas de ML08 (Un A/B y una evaluación contrafactual). Formato en core/exercise.js. */

SD.defineExercise('ml08-ab', {
  title: 'un experimento que no engañe',
  scenario: '<p>Mercado Barrio tiene un ranker nuevo que gana offline. Vas a decidir cómo se prueba antes de lanzarlo y qué se puede saber sin probarlo. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'unidad', type: 'single',
      prompt: '¿Qué se sortea entre el ranker actual y el nuevo?',
      options: [
        'Cada request, porque así se juntan muchas más observaciones en el mismo tiempo.',
        'Cada usuario, con un hash estable, para que una persona vea siempre el mismo ranker.',
        'Cada ítem del catálogo, para que todos los usuarios vean una mezcla de los dos.',
        'Cada día, alternando rankers, porque así no hace falta guardar ninguna asignación.'
      ],
      answer: 1,
      explain: 'Por request, una persona vería los dos y los efectos se mezclarían. Por ítem o por día no hay dos poblaciones comparables. Está en <a href="#ae-unidad">La unidad que se sortea</a>.'
    },
    {
      id: 'delta', type: 'single',
      prompt: '¿Quién fija el δ de la cuenta de potencia, y con qué criterio?',
      options: [
        'La estadística: es la diferencia que aparece en los primeros días del experimento.',
        'El equipo de datos: la diferencia que dio la evaluación offline del modelo nuevo.',
        'El negocio: el cambio más chico que justificaría lanzar y mantener el modelo.',
        'La plataforma: el valor que permita terminar el experimento en menos de una semana.'
      ],
      answer: 2,
      explain: 'El δ es el cambio que importa. Tomarlo de los primeros días o de offline lo ata a un número ruidoso o de otra escala, y elegirlo para que sea corto deja pasar mejoras reales sin verlas. Está en <a href="#ae-potencia">Potencia</a>.'
    },
    {
      id: 'srm', type: 'single',
      prompt: 'El resumen dice que la diferencia es positiva y que el chequeo de SRM da p = 0.00001. ¿Qué haces?',
      options: [
        'Lanzar, porque la diferencia positiva es independiente del tamaño de cada grupo.',
        'Recortar el grupo más grande al azar hasta igualar los tamaños y volver a comparar.',
        'No leer el resultado: buscar qué sacó usuarios de un grupo y repetir el experimento.',
        'Seguir corriendo más días hasta que el reparto se equilibre por sí solo.'
      ],
      answer: 2,
      explain: 'Lo que falta no es una muestra al azar, así que recortar no devuelve la comparabilidad y esperar no lo arregla. Está en <a href="#ae-srm">SRM y novedad</a>.'
    },
    {
      id: 'duracion', type: 'single',
      prompt: 'El día 4 el tablero ya muestra p = 0.03. ¿Cuándo se frena?',
      options: [
        'En la fecha que se fijó antes de empezar, con al menos una semana completa.',
        'El día 4, porque el umbral de 0.05 ya se cruzó y cada día extra cuesta tráfico.',
        'Cuando el valor p se mantenga debajo de 0.05 durante dos días seguidos.',
        'Cuando la diferencia deje de moverse de un día al siguiente en el tablero.'
      ],
      answer: 0,
      explain: 'Toda regla que mira y decide sobre la marcha, incluida la de dos días seguidos, da más falsos ganadores que la mirada única. Existen métodos secuenciales, que ajustan el umbral desde el diseño. Está en <a href="#comprueba-fallas">la falla 1</a>.'
    },
    {
      id: 'covariable', type: 'single',
      prompt: '¿Qué variable sirve como X en CUPED?',
      options: [
        'Las visitas de cada usuario durante el experimento, que explican bien sus compras.',
        'Las compras de cada usuario en las semanas previas a que se lo asignara.',
        'Los clics en las recomendaciones de la primera semana del propio experimento.',
        'El grupo al que se asignó cada usuario, que es lo que se quiere medir.'
      ],
      answer: 1,
      explain: 'X se mide antes de asignar. Las visitas y los clics del experimento pueden cambiar por el tratamiento, y el ajuste se llevaría parte del efecto. Está en <a href="#ae-cuped">CUPED</a>.'
    },
    {
      id: 'novedad', type: 'single',
      prompt: 'El lift es grande los primeros tres días y después se achica y se estabiliza. ¿Con qué decides?',
      options: [
        'Con el promedio de todos los días, para no descartar ningún dato ya recogido.',
        'Con los primeros tres días, que muestran la reacción más clara al cambio.',
        'Con la parte estable de la curva, porque es la que se parece a lo que va a quedar.',
        'Con el último día solamente, que es el más reciente y el menos afectado.'
      ],
      answer: 2,
      explain: 'El promedio arrastra la novedad y un solo día es ruido. Está en <a href="#ae-srm">SRM y novedad</a>.'
    },
    {
      id: 'propension', type: 'single',
      prompt: '¿Cuándo y qué propensión se registra para poder usar IPS después?',
      options: [
        'Al analizar, se calcula corriendo de nuevo el modelo viejo sobre cada contexto.',
        'Al servir, la probabilidad de la decisión final que la persona llegó a ver.',
        'Al servir, la probabilidad que dio el ranker antes de los filtros y el re-ranking.',
        'Al analizar, se estima con la frecuencia de cada ítem en todo el registro.'
      ],
      answer: 1,
      explain: 'Recalcular o estimar después usa otro modelo u otro contexto, y la probabilidad anterior al re-ranking no es la de lo que se mostró. Un error aquí sesga sin avisar. Está en <a href="#ae-ips">IPS y SNIPS</a>.'
    },
    {
      id: 'pocos', type: 'single',
      prompt: 'IPS de una política nueva usa 20 filas útiles de 20 000, con peso máximo 1 000. ¿Qué haces?',
      options: [
        'Recortar los pesos a 100 y publicar el número, que ahora varía mucho menos.',
        'Usar SNIPS y publicarlo, porque al dividir por los pesos desaparece el problema.',
        'Juntar el mismo registro dos veces para duplicar las filas útiles.',
        'No decidir con eso: probar la política con más exploración o en un A/B chico.'
      ],
      answer: 3,
      explain: 'El recorte cambia varianza por sesgo, SNIPS sigue apoyado en 20 filas y duplicar no agrega información. Está en <a href="#comprueba-fallas">la falla 4</a>.'
    }
  ],
  solution: '<ul><li>Se sortea el usuario y se analiza por usuario.</li><li>δ lo fija el negocio y la duración se fija antes.</li><li>SRM primero; CUPED con una X anterior; la novedad se descuenta.</li><li>La propensión se guarda al servir, y con pocas filas útiles no se decide.</li></ul>'
});

SD.defineExercise('ml08-p-proyecto', {
  kind: 'predict', title: 'las dependencias',
  scenario: '<p>Miras el <code>pyproject.toml</code> de este paso.</p>',
  steps: [{
    id: 'n', type: 'single',
    prompt: '¿Cuántas dependencias de ejecución declara, sin contar las de desarrollo?',
    options: ['3', '4', '5', '6'],
    fixed: true, answer: 1,
    explain: 'numpy, scipy, fastapi y uvicorn. pytest y httpx están en el grupo <code>dev</code>.'
  }]
});

SD.defineExercise('ml08-p-potencia', {
  kind: 'predict', title: 'sin redondear',
  scenario: '<p>Llamas a <code>potencia.n_medias(1.0, 1.0)</code>. La cuenta por dentro da 2 × (1.96 + 0.84)².</p>',
  steps: [{
    id: 'n', type: 'single',
    prompt: '¿Qué devuelve?',
    options: ['8', '15', '16', '17'],
    fixed: true, answer: 2,
    explain: 'La cuenta da 15.7 y <code>ceil</code> la redondea hacia arriba: 16. No se puede juntar una fracción de usuario.'
  }]
});

SD.defineExercise('ml08-p-reparto', {
  kind: 'predict', title: 'un bucket en el borde',
  scenario: '<p>Con <code>trafico=100</code>, el hash de un usuario cae en el bucket 50.</p>',
  steps: [{
    id: 'v', type: 'single',
    prompt: '¿Qué devuelve <code>variante</code>?',
    options: ['control', 'tratamiento', 'None', 'un error'],
    fixed: true, answer: 1,
    explain: 'Entra porque 50 es menor que 100, y no es control porque 50 no es menor que 100 // 2.'
  }]
});

SD.defineExercise('ml08-p-simulador', {
  kind: 'predict', title: 'el primer día',
  scenario: '<p><code>Mundo(efecto=0.002, novedad=0.01)</code>, y pides <code>efecto_del_dia(m, 0)</code>.</p>',
  steps: [{
    id: 'd', type: 'single',
    prompt: '¿Cuánto suma a la probabilidad de compra?',
    options: ['0.002', '0.010', '0.012', '0.022'],
    fixed: true, answer: 2,
    explain: 'El día 0 la exponencial vale 1: 0.002 + 0.010 × 1.'
  }]
});

SD.defineExercise('ml08-p-cuped', {
  kind: 'predict', title: 'una historia que no varía',
  scenario: '<p>Todos los usuarios tienen la misma historia: <code>x = [3, 3, 3]</code>.</p>',
  steps: [{
    id: 't', type: 'single',
    prompt: '¿Qué devuelve <code>cuped.theta(y, x)</code>?',
    options: ['0', '1', '3', 'una división por cero'],
    fixed: true, answer: 0,
    explain: 'La función revisa la varianza antes de dividir y devuelve 0: no hay nada que restar.'
  }]
});

SD.defineExercise('ml08-p-api', {
  kind: 'predict', title: 'el mismo evento dos veces',
  scenario: '<p>Envías dos veces la compra <code>c-1</code>.</p>',
  steps: [{
    id: 'r', type: 'single',
    prompt: '¿Qué responde la segunda?',
    options: [
      '201 con registrada en false',
      '409 porque el evento ya existe',
      '201 con registrada en true',
      '500 por la clave primaria repetida'
    ],
    answer: 0,
    explain: '<code>INSERT OR IGNORE</code> no inserta ni falla, <code>rowcount</code> es 0 y la ruta declara el estado 201.'
  }]
});

SD.defineExercise('ml08-p-ips', {
  kind: 'predict', title: 'los pesos con tope',
  scenario: '<p>Probabilidades nuevas [1, 0, 1, 0], propensiones [0.5, 0.5, 0.25, 0.25] y <code>tope=3</code>.</p>',
  steps: [{
    id: 'w', type: 'single',
    prompt: '¿Qué pesos salen?',
    options: ['[2, 0, 4, 0]', '[2, 0, 3, 0]', '[3, 0, 3, 0]', '[2, 2, 3, 3]'],
    fixed: true, answer: 1,
    explain: 'Sin tope son 2 y 4; el tope recorta solo lo que lo supera.'
  }]
});

SD.defineExercise('ml08-p-obd', {
  kind: 'predict', title: 'sin suavizado',
  scenario: '<p>El ítem 0 tiene 80 clics en 100 vistas y el ítem 1, 1 clic en 1 vista.</p>',
  steps: [{
    id: 'p', type: 'single',
    prompt: '¿Cuál elige <code>mas_popular(r, suavizado=0)</code>?',
    options: ['el ítem 0', 'el ítem 1', 'ninguno, falla', 'los dos'],
    fixed: true, answer: 1,
    explain: 'Sin suavizado, 1 de 1 es un CTR de 1.0 y le gana a 0.8. Una sola vista dice muy poco, y por eso la guía usa un suavizado de 100 por defecto.'
  }]
});

SD.defineExercise('ml08-p-evaluar', {
  kind: 'predict', title: 'contra qué se mide',
  scenario: '<p>En <code>evaluar.py</code>, lo popular se elige con la primera mitad del registro al azar.</p>',
  steps: [{
    id: 'm', type: 'single',
    prompt: '¿Con qué filas se mide su CTR de verdad?',
    options: [
      'Con las de la segunda mitad al azar que mostraron ese ítem.',
      'Con todas las del registro bts que mostraron ese ítem.',
      'Con la primera mitad al azar, la misma que lo eligió.',
      'Con todas las filas del registro al azar, de cualquier ítem.'
    ],
    answer: 0,
    explain: '<code>del_popular</code> sale de <code>despues</code>, filtrado por el ítem. El registro bts es la fuente de la estimación, no la vara.'
  }]
});
