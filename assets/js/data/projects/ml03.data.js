/* Decisiones guiadas de ML03 («Para ti» con factorización implícita). Formato en core/exercise.js. */

SD.defineExercise('ml03-para-ti', {
  title: '«para ti» con factorización implícita',
  scenario: '<p>Tienes el laboratorio de ML00, el conteo de ML01 y la matriz de positivos de MovieLens small. Vas a aprender un vector por persona y otro por película con ALS y BPR, elegir sus perillas, medirlos contra el conteo y servir una lista por HTTP, también para alguien que no estaba en el entrenamiento. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'huecos', type: 'single',
      prompt: 'La matriz tiene un 1 por cada positivo y huecos en el resto. ¿Cómo trata ALS los huecos?',
      options: [
        'Los ignora: entrena solo con los positivos, que son los únicos datos que tienes.',
        'Los cuenta como preferencia 0 con una confianza baja, y a cada positivo le da una confianza de 1 + α.',
        'Los cuenta como un «no me gusta» firme, con el mismo peso que tiene cada positivo.',
        'Llena cada hueco con el promedio de la persona antes de entrenar, como en las estrellas.'
      ],
      answer: 1,
      explain: 'Si ignora los huecos, el modelo aprende a decir 1 a todo. Si los toma como ceros firmes, cree que nadie quiere lo que no vio. ALS les cree poco: preferencia 0 con confianza 1, y a los positivos 1 + α. Llenar con el promedio es un truco de calificaciones explícitas, y aquí no hay escala. Está en <a href="#ae-confianza">la confianza</a>.'
    },
    {
      id: 'alpha', type: 'single',
      prompt: '<code>implicit</code> trae un parámetro <code>alpha</code>. ¿Por qué esta guía arma la confianza a mano y le pasa <code>alpha=1.0</code>?',
      options: [
        'Para que la confianza que entrena sea la misma que usan el fold-in y los aportes.',
        'Porque el parámetro <code>alpha</code> de la librería está roto en la versión 0.7.3 y no hace nada.',
        'Porque con <code>alpha=1.0</code> el entrenamiento es más rápido y usa la mitad de memoria.',
        'Para que BPR y ALS reciban exactamente la misma matriz y el informe sea justo.'
      ],
      answer: 0,
      explain: 'La librería multiplica <code>alpha</code> por cada valor, sin sumar 1. Armar la confianza a mano deja un solo número, 1 + α, que <code>explicar.py</code> y la API usan igual, y una prueba compara las dos cuentas. El parámetro funciona y no cambia la velocidad. BPR recibe los positivos, no la confianza. Está en <a href="#ae-confianza">la confianza</a>.'
    },
    {
      id: 'validacion', type: 'single',
      prompt: 'La rejilla de ALS tiene 36 combinaciones. ¿Dónde mides cada una para elegir?',
      options: [
        'En la prueba, porque es lo más parecido a producción y el ganador será el mejor modelo.',
        'En el último 10&#8239;% del entrenamiento de cada persona, sin tocar nunca la prueba.',
        'En una muestra al azar del entrenamiento, para que las personas queden bien mezcladas entre sí.',
        'En el mismo entrenamiento, que es donde el modelo tiene más datos para medir bien.'
      ],
      answer: 1,
      explain: 'Elegir en la prueba se queda con el máximo de 36 intentos: el número sale optimista (falla 2). Una muestra al azar deja que el modelo vea el futuro de cada persona. Medir en el mismo entrenamiento premia aprenderse los datos de memoria. La validación por tiempo, adentro del entrenamiento, repite la partición de ML00. Está en <a href="#ae-validacion">las perillas</a>.'
    },
    {
      id: 'servir', type: 'single',
      prompt: 'El informe dice que BPR y ALS empatan: el intervalo de su diferencia cruza el cero. ¿Cuál sirves?',
      options: [
        'BPR, porque aprende el orden directamente y una lista es justamente un orden.',
        'El de NDCG medio más alto, aunque sea por el cuarto decimal: es el que ganó.',
        'ALS, porque tiene fold-in para la gente nueva y aportes para explicar.',
        'Los dos a la vez, cada uno a la mitad de los usuarios elegidos por su id.'
      ],
      answer: 2,
      explain: 'Si empatan en la lista, decide lo que puede hacer el servicio: ALS tiene una fórmula cerrada para alguien nuevo y para partir un puntaje, y BPR no (falla 4). Elegir por el cuarto decimal es leer ruido. Servir los dos a mitades es una prueba A/B, que se diseña aparte. Está en <a href="#ae-bpr">BPR</a>.'
    },
    {
      id: 'sinvector', type: 'single',
      prompt: 'Llega un <code>GET</code> de un usuario que no tiene vector. ¿Qué responde la API?',
      options: [
        'Un 404, porque el usuario no existe para el modelo y el cliente tiene que saberlo para reaccionar.',
        'Una lista vacía con un 200, para no inventar nada que el modelo no calculó.',
        'Un vector al azar con semilla fija, para que la lista sea estable.',
        'Lo popular, con <code>"fuente": "popular"</code> y sin puntaje en cada película, para que se note.'
      ],
      answer: 3,
      explain: 'Una persona sin historia sigue necesitando una página de inicio: el conteo es la mejor lista que tienes sin saber nada de ella, y la respuesta dice de dónde salió. El 404 rompe la página por un caso normal. La lista vacía con 200 miente. Un vector al azar es peor que lo popular. Está en <a href="#paso-api">la API</a>.'
    },
    {
      id: 'mmr', type: 'single',
      prompt: '¿Sobre cuántas películas corre MMR en cada lista?',
      options: [
        'Sobre las 100 de puntaje más alto que la persona todavía no vio.',
        'Sobre todo el catálogo, para no perder ninguna película distinta.',
        'Sobre las 10 de la lista final, que es lo único que ve la persona.',
        'Sobre las vistas, para medir cuánto se parecen a las candidatas.'
      ],
      answer: 0,
      explain: 'MMR compara cada candidata con las elegidas, y eso crece con el cuadrado: 100 × 100 es poco, el catálogo entero es demasiado. Reordenar solo las 10 finales no tiene adónde saltar. Las vistas no son candidatas. Está en <a href="#paso-entrenar">factores.py</a>.'
    },
    {
      id: 'cache', type: 'single',
      prompt: 'En ML01 y ML02 las listas iban a Redis. ¿Por qué aquí no?',
      options: [
        'Porque Redis no sabe guardar arreglos de numpy, y convertirlos a JSON es lento.',
        'Porque las listas personales cambian cada vez que la persona mira una película.',
        'Porque el puntaje es una matriz por vector de milisegundos, y la caché solo suma piezas.',
        'Porque la licencia de MovieLens no permite guardar los datos fuera de la máquina.'
      ],
      answer: 2,
      explain: 'Una multiplicación de unos 9 000 × 64 por un vector, más un ordenamiento, se calcula en cada request; una caché agregaría una pieza que se cae y listas viejas. Redis guarda bytes y JSON sin problema. Las listas no cambian hasta reentrenar. Redis correría en tu máquina, como en ML02. Está en <a href="#paso-api">la API</a>.'
    },
    {
      id: 'recalculado', type: 'single',
      prompt: '<code>reco explicar</code> imprime un puntaje del modelo y uno recalculado que difieren en el segundo decimal. ¿Qué indica?',
      options: [
        'Que hay un error en <code>explicar.py</code> y los aportes no se pueden usar para nada.',
        'Que el entrenamiento no llegó del todo a su punto fijo; es normal con 15 vueltas.',
        'Que la persona tiene películas sin fila en V y los aportes las dejan afuera.',
        'Que BPR y ALS se mezclaron en el mismo archivo de factores al guardarlos.'
      ],
      answer: 1,
      explain: 'El recalculado resuelve la ecuación de la persona con V fija; el del modelo usa la U de la última vuelta, que se calculó con la V anterior. Si quedan vueltas por dar, difieren un poco. Un error en la cuenta da diferencias grandes, y la prueba contra <code>implicit</code> lo descarta. Las películas sin fila no están en el entrenamiento. Cada modelo tiene su archivo. Está en <a href="#paso-explicar">por qué esta película</a>.'
    }
  ]
});

SD.defineExercise('ml03-p-laboratorio', {
  kind: 'predict', title: 'los comandos de ml03',
  scenario: '<p>Copiaste el laboratorio y los archivos <code>config.py</code> y <code>cli.py</code> de este paso. Corres <code>uv run reco --help</code>.</p>',
  steps: [{
    id: 'comandos', type: 'single',
    prompt: '¿Cuántos comandos aparecen en la lista entre llaves?',
    options: ['7', '9', '11', '13'],
    fixed: true,
    answer: 2,
    explain: 'El analizador tiene once subcomandos: <code>descargar</code>, <code>convertir</code>, <code>partir</code>, <code>matriz</code> y <code>azar</code> del laboratorio, y <code>entrenar</code>, <code>buscar</code>, <code>para-ti</code>, <code>explicar</code>, <code>informe</code> y <code>servir</code>. Las fallas no son comandos: van con <code>uv run python fallas.py</code>.'
  }]
});

SD.defineExercise('ml03-p-topk', {
  kind: 'predict', title: 'el top-k con un excluido y un empate',
  scenario: '<p>Llamas a <code>factores.top_k(np.array([0.5, 0.9, 0.9, 0.1]), [1], 3)</code>. La posición 1 está excluida; las posiciones 1 y 2 empatan en 0.9.</p>',
  steps: [{
    id: 'lista', type: 'single',
    prompt: '¿Qué posiciones devuelve, en orden?',
    options: ['[1, 2, 0]', '[2, 0, 3]', '[2, 1, 0]', '[0, 2, 3]'],
    fixed: true,
    answer: 1,
    explain: 'La 1 vale menos infinito por estar excluida, así que queda la 2 (0.9), después la 0 (0.5) y la 3 (0.1). El empate no llega a decidir nada porque una de las dos empatadas salió. <code>[1, 2, 0]</code> olvida la exclusión.'
  }]
});

SD.defineExercise('ml03-p-rejilla', {
  kind: 'predict', title: 'las combinaciones de la rejilla de ALS',
  scenario: '<p>La rejilla de ALS en <code>config.py</code> prueba factores 16, 32, 64 y 128; regularización 0.01, 0.1 y 1.0; y alpha 1, 10 y 40. Corres <code>uv run reco buscar --modelo als</code>.</p>',
  steps: [{
    id: 'combos', type: 'single',
    prompt: '¿Cuántas combinaciones entrena?',
    options: ['10', '12', '36', '48'],
    fixed: true,
    answer: 2,
    explain: '<code>itertools.product</code> arma todas las combinaciones: 4 × 3 × 3 = 36. El 10 es sumar 4 + 3 + 3, que sería probar cada perilla sola. El 12 es la rejilla de BPR: 3 × 2 × 2.'
  }]
});

SD.defineExercise('ml03-p-mmr', {
  kind: 'predict', title: 'MMR con peso 0.5',
  scenario: '<p>Tres candidatas con relevancia 1.0, 0.9 y 0.1. La 0 y la 1 tienen el mismo vector; la 2 es perpendicular. Llamas a <code>diversidad.mmr([0, 1, 2], [1.0, 0.9, 0.1], V, 2, 0.5)</code>.</p>',
  steps: [{
    id: 'lista', type: 'single',
    prompt: '¿Qué lista de dos devuelve?',
    options: ['[0, 1]', '[0, 2]', '[1, 2]', '[2, 0]'],
    fixed: true,
    answer: 1,
    explain: 'Primero elige la 0, la más relevante. En el segundo paso, la 1 vale 0.5 · 0.89 − 0.5 · 1 = −0.06 por parecerse a la 0, y la 2 vale 0.5 · 0 − 0.5 · 0 = 0. Gana la 2. Con peso 0 saldría <code>[0, 1]</code>.'
  }]
});

SD.defineExercise('ml03-p-explicar', {
  kind: 'predict', title: 'el puntaje partido del juguete',
  scenario: '<p>V tiene tres películas: [1, 0], [0, 1] y [1, 1]. La persona eligió la 0 y la 1, con confianza 2, y λ = 1. Pides los aportes al puntaje de la película 2.</p>',
  steps: [{
    id: 'total', type: 'single',
    prompt: '¿Cuánto suman los aportes?',
    options: ['0.4', '0.8', '1.0', '2.0'],
    fixed: true,
    answer: 1,
    explain: 'A = [[4, 1], [1, 4]] y b = [2, 2], así que x = [0.4, 0.4] y el puntaje de la 2 es 1 · 0.4 + 1 · 0.4 = 0.8. Cada película elegida aporta 0.4: ese es el otro número de la lista.'
  }]
});

SD.defineExercise('ml03-p-foldin', {
  kind: 'predict', title: 'el fold-in del juguete',
  scenario: '<p>La API tiene los datos de juguete de <code>tests/test_api.py</code>: V con las películas 10, 20, 30 y 40, α = 1 y λ = 0.1. Mandas <code>{"vistos": [10, 999], "k": 2}</code> a <code>POST /v1/para-ti</code>.</p>',
  steps: [{
    id: 'lista', type: 'single',
    prompt: '¿Qué películas trae la respuesta, en orden?',
    options: ['[10, 20]', '[20, 40]', '[40, 10]', '[40, 20]'],
    fixed: true,
    answer: 1,
    explain: 'La 999 se ignora. Con la 10 sola, x = [0.6504, −0.1626], y los puntajes son 0.65, 0.57, −0.16 y 0.24. Sin la 10, quedan la 20 y la 40. <code>[40, 10]</code> es lo popular, que saldría si ninguna película fuera conocida.'
  }]
});
