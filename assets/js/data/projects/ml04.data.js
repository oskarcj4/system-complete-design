/* Decisiones guiadas de ML04 (Recuperación con dos torres y búsqueda vectorial). Formato en core/exercise.js. */

SD.defineExercise('ml04-dos-torres', {
  title: 'candidatos con dos torres y búsqueda vectorial',
  scenario: '<p>Tienes el laboratorio de ML00, el conteo de ML01 y MovieLens small. Vas a entrenar un modelo de dos torres, guardar los vectores de las películas en un índice de vecinos, medir cuánto pierde cada índice contra la búsqueda exacta y servir candidatos por HTTP, con filtro de stock y películas nuevas. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'k', type: 'single',
      prompt: 'ML00 a ML03 medían NDCG@10. ¿Por qué esta guía mide recall@100?',
      options: [
        'Porque NDCG no se puede calcular cuando la lista sale de un índice aproximado.',
        'Porque la etapa entrega candidatos que otra ordena: importa que lo bueno esté entre los 100, no su orden.',
        'Porque con k = 10 el informe tarda demasiado en correr sobre las 610 personas.',
        'Porque recall@100 siempre da más alto, y así las torres se comparan mejor con el conteo.'
      ],
      answer: 1,
      explain: 'NDCG se calcula sobre cualquier lista, venga de donde venga, y el costo del informe casi no depende de k. Que recall@100 dé más alto vale para todas las filas, así que no favorece a nadie. Lo que cambia es el trabajo de la etapa: generar candidatos para un ranking. Lo bueno que no entra en los 100 ya no lo salva nadie. Está en <a href="#excusa">la excusa</a>.'
    },
    {
      id: 'negativos', type: 'single',
      prompt: 'Para entrenar, cada persona necesita películas que no eligió. ¿De dónde salen en esta guía?',
      options: [
        'De un softmax sobre todo el catálogo: cada paso compara cada persona con las 9 742 películas.',
        'De sortear películas al azar del catálogo con la misma probabilidad para cada una.',
        'De los positivos de las demás filas del lote: 511 negativas por fila sin calcular nada extra.',
        'De las películas que la persona calificó con menos de 4 estrellas, que son negativos explícitos.'
      ],
      answer: 2,
      explain: 'El softmax completo calcula todo el catálogo en cada paso y no escala. Sortear parejo da negativas fáciles que casi no enseñan. Las calificaciones bajas son pocas y existen solo con estrellas. Los positivos de las otras filas ya tienen su vector calculado: la matriz de productos del lote los compara todos a la vez. Está en <a href="#ae-lote">aprender con el lote</a>.'
    },
    {
      id: 'logq', type: 'single',
      prompt: 'Una película popular aparece en muchos lotes como negativa de los demás. ¿Qué hace la función <code>perdida</code> con eso?',
      options: [
        'Le resta a cada columna el logaritmo de la frecuencia de su película, para no hundir a las populares.',
        'Saca a las 100 películas más populares de los lotes, para que no hagan de negativas.',
        'Divide los logits por la frecuencia, para que todas las películas pesen igual en el gradiente.',
        'Nada: que la popular baje es justo lo que se busca, porque el conteo ya la recomienda.'
      ],
      answer: 0,
      explain: 'Sacarlas del lote las borra también como positivas. Dividir los logits cambia su escala, no la probabilidad de aparecer. Dejarla bajar hace que el modelo confunda «aparece mucho» con «no gusta». La corrección resta ln q a cada columna, y la falla 3 muestra qué cambia sin ella. Está en <a href="#ae-lote">la figura ML04.7</a>.'
    },
    {
      id: 'colision', type: 'single',
      prompt: 'Dos personas del mismo lote eligieron la misma película. ¿Qué hace <code>perdida</code> con esa celda fuera de la diagonal?',
      options: [
        'La deja como está: con lotes de 512, una colisión cada tanto no cambia el resultado.',
        'Saca una de las dos filas del lote antes de calcular los productos.',
        'Le pone menos infinito: la positiva de una fila no puede contar como negativa de la otra.',
        'Le pone un 1 como objetivo, porque ahora esa fila tiene dos respuestas correctas.'
      ],
      answer: 2,
      explain: 'Dejarla empuja a la película hacia abajo justo para alguien que la eligió, y las populares chocan seguido. Sacar una fila pierde un ejemplo bueno. Dos objetivos por fila ya no es un softmax con una respuesta. Con menos infinito, el softmax le da 0 y la fila compite solo con lo que de verdad no eligió. <code>test_la_misma_pelicula…</code> lo fija.'
    },
    {
      id: 'norma', type: 'single',
      prompt: 'Las dos torres terminan con <code>F.normalize</code>. ¿Qué gana eso?',
      options: [
        'El producto interno pasa a ser el coseno, y la temperatura fija la escala de los logits.',
        'El entrenamiento usa la mitad de memoria, porque los vectores de largo 1 se guardan en float16.',
        'FAISS solo acepta vectores de largo 1 en sus índices HNSW e IVF-PQ.',
        'Las películas populares quedan más lejos del origen, y así salen primero en la búsqueda.'
      ],
      answer: 0,
      explain: 'El tipo de dato no cambia con la norma, y FAISS acepta cualquier vector con producto interno. Que las populares crezcan es justo lo que la norma evita: sin ella, el largo del vector se vuelve un puntaje de popularidad. Con largo 1, el producto interno es el coseno, va de −1 a 1, y la temperatura decide cuán picudo es el softmax. Está en <a href="#ae-ann">tres índices</a>.'
    },
    {
      id: 'indice', type: 'single',
      prompt: 'Con unas 9 000 películas, ¿qué índice conviene servir?',
      options: [
        'IVF-PQ, porque ocupa dieciséis veces menos y la memoria siempre es el cuello de botella.',
        'HNSW, porque es el que usan los sistemas grandes y conviene empezar como se va a terminar.',
        'El que diga la tabla de <code>reco indexar</code>: con un catálogo chico, la exacta puede bastar.',
        'pgvector, porque guardar los vectores en la base resuelve el filtro, el respaldo y la latencia.'
      ],
      answer: 2,
      explain: 'Con 2.5 MB de vectores, la memoria no aprieta. Copiar a los sistemas grandes trae complejidad que este catálogo no paga. pgvector resuelve el filtro y el respaldo, pero suma el viaje a la base. La respuesta sale de la tabla: recall contra la exacta, MB y milisegundos. Si la exacta entra en el presupuesto, es la que no pierde nada. Está en <a href="#limitaciones-costo">la cuenta de costo</a>.'
    },
    {
      id: 'filtro', type: 'single',
      prompt: 'La API puede devolver solo películas con stock. ¿Dónde se aplica el filtro?',
      options: [
        'Después: se piden k al índice y se descartan las que no tienen stock, que es lo más simple.',
        'Antes: se construye un índice aparte por cada combinación de filtros que pueda llegar.',
        'En el ranking, que viene después: la recuperación no debería saber nada del negocio.',
        'Durante: un selector de posiciones permitidas va en los parámetros de cada búsqueda.'
      ],
      answer: 3,
      explain: 'Filtrar después devuelve listas casi vacías cuando el filtro deja pasar poco: la falla 2 lo mide. Un índice por filtro se multiplica con cada combinación. El ranking no puede ordenar lo que no le llegó. Con el selector dentro de la búsqueda, el índice solo acepta vecinos permitidos y dos requests pueden filtrar distinto a la vez. Está en <a href="#ae-filtros">filtrar sin perder candidatos</a>.'
    },
    {
      id: 'nueva', type: 'single',
      prompt: 'Llega una película que no estaba en el entrenamiento. ¿Cómo la hace candidata la API?',
      options: [
        'Reentrena el modelo con la película nueva y reconstruye el índice antes de responder 201.',
        'Le copia el vector a la película más parecida por título y la agrega al índice con ese vector.',
        'La agrega a la lista de lo popular hasta el próximo entrenamiento, sin tocar el índice.',
        'La pasa por la torre de ítem con el id 0 y sus géneros, y la agrega al índice con <code>add</code>.'
      ],
      answer: 3,
      explain: 'Reentrenar tarda lo que anotaste en el paso 3, por cada película. Copiar el vector de otra la vuelve un duplicado. Lo popular no la conoce: no tiene positivos. La torre de ítem sabe calcular un vector con lo que la película trae, y HNSW la conecta a sus vecinos sin reconstruir nada. Está en <a href="#ae-frescura">un índice que cambia</a>.'
    }
  ],
  solution: '<ul><li>recall@100: la etapa entrega candidatos.</li><li>Negativos del lote, con la corrección por frecuencia y las colisiones tapadas.</li><li>Vectores de largo 1 y temperatura.</li><li>El índice que diga la tabla, medido contra la exacta.</li><li>El filtro durante la búsqueda.</li><li>Películas nuevas por la torre de ítem y <code>add</code>.</li></ul>'
});

SD.defineExercise('ml04-p-laboratorio', {
  kind: 'predict', title: 'los comandos de ml04',
  scenario: '<p>Copiaste el laboratorio y los archivos <code>config.py</code> y <code>cli.py</code> de este paso. Corres <code>uv run reco --help</code>.</p>',
  steps: [{
    id: 'comandos', type: 'single',
    prompt: '¿Cuántos comandos aparecen en la lista entre llaves?',
    options: ['7', '9', '11', '13'],
    fixed: true,
    answer: 2,
    explain: 'El analizador tiene once subcomandos: <code>descargar</code>, <code>convertir</code>, <code>partir</code> y <code>azar</code> del laboratorio, y <code>texto</code>, <code>entrenar</code>, <code>indexar</code>, <code>pgvector</code>, <code>informe</code>, <code>candidatos</code> y <code>servir</code>. Las fallas no son comandos: van con <code>uv run python fallas.py</code>.'
  }]
});

SD.defineExercise('ml04-p-pares', {
  kind: 'predict', title: 'los pares de una persona',
  scenario: '<p>Una persona tiene cuatro positivos, en orden de tiempo, con los números 1, 2, 3 y 4. Llamas a <code>ejemplos.pares</code> con <code>largo=2</code>.</p>',
  steps: [{
    id: 'ultimo', type: 'single',
    prompt: '¿Cuál es el último par, historia y película?',
    options: ['[0, 1] → 2', '[2, 3] → 4', '[1, 2, 3] → 4', '[3, 4] → 4'],
    fixed: true,
    answer: 1,
    explain: 'Cada positivo, salvo el primero, da un par con lo que vino antes, recortado a los últimos dos. El 4 tiene antes al 1, al 2 y al 3, y quedan el 2 y el 3. Son tres pares: [0, 1] → 2, [1, 2] → 3 y [2, 3] → 4. Su propio número nunca entra en la historia: sería darle la respuesta.'
  }]
});

SD.defineExercise('ml04-p-perdida', {
  kind: 'predict', title: 'una colisión en el lote',
  scenario: '<p>Dos filas: u = [[1, 0], [0, 1]] y v = [[0, 1], [1, 0]], las dos con la película 7, temperatura 1 y sin corrección. Llamas a <code>torres.perdida</code>.</p>',
  steps: [{
    id: 'valor', type: 'single',
    prompt: '¿Cuánto vale la pérdida?',
    options: ['0', '0.3133', '0.6931', '1.3133'],
    fixed: true,
    answer: 0,
    explain: 'Los logits son [[0, 1], [1, 0]]. Sin tapar nada, cada fila tendría 0 en su positiva y 1 en la otra, y perdería ln(1 + e) = 1.3133. Pero las dos columnas son la película 7: la celda de fuera de la diagonal es una colisión y vale menos infinito. Cada fila queda con una sola columna, la suya, y el softmax le da 1: la pérdida es 0.'
  }]
});

SD.defineExercise('ml04-p-texto', {
  kind: 'predict', title: 'el texto con relleno',
  scenario: '<p>Corriste <code>reco texto</code>, y los vectores tienen d números. La película 999999 no está en el archivo. Llamas a <code>de([10, 999999], relleno=True)</code>.</p>',
  steps: [{
    id: 'forma', type: 'single',
    prompt: '¿Qué forma tiene lo que devuelve?',
    options: ['(1, d)', '(2, d)', '(3, d)', 'KeyError: 999999'],
    fixed: true,
    answer: 2,
    explain: 'La función arranca con una fila de ceros por id pedido, y solo llena las que encuentra: la 999999 queda en ceros, sin error. Con <code>relleno=True</code> suma una fila de ceros adelante, la del número 0 de la tabla. Dos ids más una fila: (3, d).'
  }]
});

SD.defineExercise('ml04-p-filtro', {
  kind: 'predict', title: 'la exacta con un filtro',
  scenario: '<p>Los cuatro vectores de <code>test_indices.py</code>: [1, 0], [0.9, 0.1], [0, 1] y [0.5, 0.5]. Buscas [1, 0] en la exacta con k = 3 y <code>permitidas=[2, 3]</code>.</p>',
  steps: [{
    id: 'pos', type: 'single',
    prompt: '¿Qué posiciones devuelve?',
    options: ['[[0, 1, 3]]', '[[3, 2]]', '[[3, 2, -1]]', '[[3, -1, -1]]'],
    fixed: true,
    answer: 2,
    explain: 'Solo la 2 y la 3 pueden salir. La 3 vale 0.5 y la 2 vale 0, así que van en ese orden. Se pidieron tres y solo hay dos permitidas: FAISS rellena el hueco con −1 y la forma sigue siendo de k columnas.'
  }]
});

SD.defineExercise('ml04-p-pgvector', {
  kind: 'predict', title: 'ef_search en pgvector',
  scenario: '<p>La consulta usa el índice HNSW de pgvector, con <code>hnsw.ef_search = 40</code>, y pide <code>LIMIT 100</code>.</p>',
  steps: [{
    id: 'filas', type: 'single',
    prompt: '¿Cuántas filas puede devolver como mucho?',
    options: ['0', '40', '100', '128'],
    fixed: true,
    answer: 1,
    explain: 'El recorrido del HNSW junta como mucho <code>ef_search</code> candidatos, y eso es lo que llega al <code>LIMIT</code>: 40, sin ningún error. Por eso <code>reco pgvector</code> mide con 40, 128 y 400, y la guía sube <code>ef_search</code> a 128 antes de pedir 100. Lo dice la documentación de pgvector.'
  }]
});

SD.defineExercise('ml04-p-informe', {
  kind: 'predict', title: 'las filas del informe',
  scenario: '<p>Entrenaste <code>torres</code> y <code>torres-sin-logq</code>, sin texto, y corriste <code>reco indexar</code>. Corres <code>uv run reco informe</code>.</p>',
  steps: [{
    id: 'filas', type: 'single',
    prompt: '¿Cuántas filas tiene la tabla?',
    options: ['4', '5', '6', '8'],
    fixed: true,
    answer: 2,
    explain: '<code>variantes</code> arma el azar y el conteo, una fila exacta por cada modelo que existe en disco (dos), y el modelo de <code>--modelo</code> con HNSW y con IVF-PQ: 2 + 2 + 2 = 6. Los modelos con texto no están, así que no suman filas.'
  }]
});

SD.defineExercise('ml04-p-api', {
  kind: 'predict', title: 'una película nueva en la API',
  scenario: '<p>El servicio de juguete de <code>test_api.py</code>: la persona 1 es [1, 0] y vio la 10; la 20 vale [0.9, 0.1]. Agregas la película 50, a la que la torre falsa le da [0.95, 0]. Pides los candidatos de la persona 1 con k = 1.</p>',
  steps: [{
    id: 'lista', type: 'single',
    prompt: '¿Qué película sale?',
    options: ['10', '20', '40', '50'],
    fixed: true,
    answer: 3,
    explain: 'Los productos con [1, 0] son 1 para la 10, 0.9 para la 20, 0.5 para la 40 y 0.95 para la 50. La 10 ya la vio y se saca. Queda primera la 50, que entró al índice con <code>add</code> sin reconstruir nada.'
  }]
});
