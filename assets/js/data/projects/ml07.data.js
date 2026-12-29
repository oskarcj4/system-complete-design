/* Decisiones guiadas de ML07 (Explorar con bandits). Formato en core/exercise.js. */

SD.defineExercise('ml07-bandits', {
  title: 'repartir impresiones sin conocer la respuesta',
  scenario: '<p>Un video tiene tres miniaturas y 10 000 impresiones para repartir. Vas a construir un simulador, poner a competir varias políticas y dejar un log que sirva después. Son ocho decisiones.</p>',
  steps: [
    {
      id: 'mundo', type: 'single',
      prompt: 'ML00 a ML04 medían con MovieLens. ¿Por qué aquí se inventa un simulador con un CTR oculto?',
      options: [
        'Porque MovieLens es demasiado chico: con sus 9 742 películas no alcanza para repartir 10 000 impresiones entre políticas.',
        'Porque en un histórico solo está la respuesta a lo que se mostró, y la política quiere mostrar otra cosa.',
        'Porque las políticas de bandit solo aceptan recompensas de 0 o 1, y ahí hay estrellas.',
        'Porque con datos reales el arrepentimiento saldría más alto y costaría comparar.'
      ],
      answer: 1,
      explain: 'El tamaño no es el problema y las estrellas se pueden convertir en 0 y 1. Lo que falta en un histórico es qué habría pasado con la otra opción. El simulador lo sabe. Está en <a href="#ae-simulador">el mundo simulado</a>.'
    },
    {
      id: 'base', type: 'single',
      prompt: '¿Qué líneas base acompañan a epsilon-greedy, UCB1 y Thompson, y por qué dos?',
      options: [
        'Azar marca lo que se pierde sin aprender, y codicioso lo que logra aprender sin explorar.',
        'Azar y round-robin, porque las dos reparten parejo y al compararlas entre sí se comprueba que el simulador es justo.',
        'Codicioso dos veces, con 20 y con 200 pruebas, porque es la única política realista.',
        'Una que conoce el CTR real y azar, porque entre ambas quedan todas las demás.'
      ],
      answer: 0,
      explain: 'Round-robin y azar miden casi lo mismo. La política que conoce el CTR tiene arrepentimiento 0 por definición: ya es la vara. Azar y codicioso responden dos preguntas distintas: si aprender sirve y si explorar sirve. Está en <a href="#ae-explorar">explorar o explotar</a>.'
    },
    {
      id: 'suerte', type: 'single',
      prompt: '¿Por qué el entorno sortea toda la suerte al construirse, un número por impresión y brazo?',
      options: [
        'Para que la corrida sea más rápida, porque sortear de a uno en Python cuesta caro.',
        'Para que el CTR observado de cada brazo al final de la corrida coincida con el CTR real del simulador.',
        'Para que todas las políticas reciban la misma respuesta ante la misma impresión y brazo.',
        'Para que las políticas puedan consultar las impresiones futuras al calcular el bono.'
      ],
      answer: 2,
      explain: 'La velocidad es un efecto menor, y una muestra nunca coincide exacto con el CTR. Las políticas no ven la tabla. La razón es comparar: si dos eligen lo mismo, reciben lo mismo, y la resta pareada tiene menos ruido.'
    },
    {
      id: 'ucb', type: 'single',
      prompt: 'Epsilon-greedy y UCB1 exploran. ¿En qué se diferencia a quién le toca la exploración?',
      options: [
        'Epsilon la da solo a los brazos nuevos, y UCB1 la reparte en partes iguales.',
        'Epsilon la reparte al azar, y UCB1 la dirige a los brazos de los que sabe poco.',
        'Epsilon la concentra al principio, y UCB1 explora siempre la misma proporción.',
        'Epsilon la da al segundo mejor, y UCB1 al brazo con menor CTR estimado.'
      ],
      answer: 1,
      explain: 'Epsilon explora siempre la misma proporción y entre todos por igual, incluso los ya descartados. El bono de UCB1 es grande cuando n es chico y baja al juntar datos. Está en <a href="#ae-ucb">UCB1</a>.'
    },
    {
      id: 'thompson', type: 'single',
      prompt: 'La propensión de Thompson se estima sorteando 1 000 veces. ¿Por qué se guarda (victorias + 1) / (1 000 + K)?',
      options: [
        'Para corregir el sesgo de posición de los brazos que aparecen primero en la lista.',
        'Para que la propensión del brazo ganador sea exactamente la que usa epsilon-greedy.',
        'Para que las propensiones sumen más de 1 y IPS quede del lado conservador.',
        'Para que ningún brazo quede en 0, porque después IPS divide por ese número.'
      ],
      answer: 3,
      explain: 'Las propensiones siguen sumando 1 y no hay posiciones aquí. Un brazo puede no ganar ninguno de 1 000 sorteos y aun así salir; con 0 el peso sería infinito. Está en <a href="#paso-politicas">el paso 3</a>.'
    },
    {
      id: 'retraso', type: 'single',
      prompt: 'El clic tarda. ¿Qué contabilidad no mete sesgo en el CTR estimado?',
      options: [
        'Contar la impresión al mostrar y sumar el clic cuando llegue, aunque sea después.',
        'Contar impresión y clic apenas llega el clic, y las demás al cerrar la ventana.',
        'Contar impresión y clic juntos al cerrar la ventana, igual para todas.',
        'Contar solo las impresiones con clic y descartar las que nunca lo reciben.'
      ],
      answer: 2,
      explain: 'La primera hunde el estimado durante la ventana. La segunda lo infla, porque los sí entran antes que los no. La última da CTR 100 %. Esperar es insesgado y paga en atraso. Está en <a href="#ae-retraso">la recompensa tarde</a>.'
    },
    {
      id: 'cambio', type: 'single',
      prompt: 'El CTR puede cambiar. ¿Qué hace el descuento de 0.999?',
      options: [
        'Multiplica los conteos antes de cada vista, y la memoria queda en unas 1 000 impresiones.',
        'Multiplica el CTR estimado, y los brazos viejos bajan hasta que se vuelven a probar.',
        'Borra todos los conteos cada 1 000 impresiones y la política empieza de cero.',
        'Reduce epsilon en cada paso, para explorar cada vez menos a medida que pasa el tiempo.'
      ],
      answer: 0,
      explain: 'Descontar n y c por igual casi no toca el cociente: lo que cambia es la confianza. No hay borrado brusco ni se toca epsilon. Con un mundo estable, este olvido cuesta clics. Está en <a href="#ae-cambio">un CTR que cambia</a>.'
    },
    {
      id: 'piso', type: 'single',
      prompt: '<code>registrar</code> corre LinUCB con un piso de exploración de 0.1. ¿Para qué?',
      options: [
        'Para que LinUCB aprenda más rápido que Thompson sin contexto en cualquier mundo.',
        'Para que cada brazo tenga probabilidad positiva en todo contexto y se pueda evaluar otra política.',
        'Para que el log tenga menos filas y el archivo ocupe la décima parte.',
        'Para que la inversa de la matriz A no se vuelva singular cuando un brazo pasa miles de impresiones sin mostrarse.'
      ],
      answer: 1,
      explain: 'La regularización ya evita la matriz singular y el número de filas no cambia. El piso cuesta algunos clics hoy. A cambio, IPS puede responder por una política que habría elegido distinto. Está en <a href="#paso-registro">el paso 8</a>.'
    }
  ],
  solution: '<ul><li>Un simulador con CTR oculto y suerte sorteada por adelantado.</li><li>Azar y codicioso como líneas base.</li><li>Treinta semillas y diferencia pareada.</li><li>Recompensa contada al cerrar la ventana, o con su sesgo declarado.</li><li>Descuento solo si el mundo cambia.</li><li>Cada decisión registrada con contexto y propensión, con un piso de exploración.</li></ul>'
});

SD.defineExercise('ml07-p-proyecto', {
  kind: 'predict', title: 'cuántas decisiones', scenario: '<p><code>comparar</code> corre las cinco políticas con los valores de <code>config.py</code>.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Cuántas impresiones simula en total?',
    options: ['10 000', '50 000', '300 000', '1 500 000'], answer: 3,
    explain: '5 políticas × <code>SEMILLAS</code> 30 × <code>IMPRESIONES</code> 10 000.' }]
});

SD.defineExercise('ml07-p-entorno', {
  kind: 'predict', title: 'la misma suerte', scenario: '<p>Con la misma semilla, dos políticas eligen la miniatura 2 en la impresión 17.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Qué reciben?',
    options: ['La misma respuesta', 'Cada una la suya', 'Depende del orden'], answer: 0,
    explain: 'Las dos leen <code>suerte[17, 1]</code> y la comparan con el mismo CTR.' }]
});

SD.defineExercise('ml07-p-politicas', {
  kind: 'predict', title: 'el calentamiento', scenario: '<p>Un <code>Codicioso</code> de 3 brazos solo recibió <code>ver(0)</code> una vez.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Qué devuelve <code>elegir</code>?',
    options: ['0', '1', '2', 'Un brazo al azar'], answer: 0,
    explain: 'Elige el primer brazo con menos de 20 pruebas, y el 0 lleva una.' }]
});

SD.defineExercise('ml07-p-simular', {
  kind: 'predict', title: 'cuándo se entera', scenario: '<p>Modo <code>esperar</code>, <code>retraso=100</code>. La impresión 10 recibe un clic.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿En qué impresión queda anotado en la cola?',
    options: ['10', '11', '110', 'Cuando llega el clic'], answer: 2,
    explain: '<code>cierra = t + retraso</code>: 110, sin importar cuándo llegó.' }]
});

SD.defineExercise('ml07-p-cli', {
  kind: 'predict', title: 'un nombre inválido', scenario: '<p>Escribes <code>uv run bandits una softmax</code>.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Quién rechaza el nombre?',
    options: ['argparse', 'crear()', 'El entorno', 'Nadie'], answer: 0,
    explain: 'El argumento tiene <code>choices</code>: argparse sale antes de llamar a <code>_una</code>.' }]
});

SD.defineExercise('ml07-p-semillas', {
  kind: 'predict', title: 'una sola semilla', scenario: '<p>Corres <code>uv run bandits comparar --semillas 1</code>.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Qué pasa con las diferencias contra el codicioso?',
    options: ['No se imprimen', 'Salen en cero', 'Salen con intervalo', 'Da un error'], answer: 0,
    explain: 'Con menos de 2 semillas la función vuelve después de guardar el CSV.' }]
});

SD.defineExercise('ml07-p-contextual', {
  kind: 'predict', title: 'la mejor para este contexto', scenario: '<p><code>x = [1, 1, 0]</code>: mira acción, no está en el teléfono.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Qué miniatura tiene el CTR real más alto?',
    options: ['Miniatura 1', 'Miniatura 2', 'Miniatura 3'], answer: 1,
    explain: 'Los productos dan 0.040, 0.080 y 0.030.' }]
});

SD.defineExercise('ml07-p-registro', {
  kind: 'predict', title: 'la propensión del favorito', scenario: '<p><code>epsilon</code> 0.1 y tres brazos.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Qué propensión queda anotada cuando sale el favorito?',
    options: ['0.9', '0.9333', '0.0333', '1.0'], answer: 1,
    explain: '0.9 más su tercio del 0.1.' }]
});

SD.defineExercise('ml07-p-bucle', {
  kind: 'predict', title: 'las impresiones del bucle', scenario: '<p>30 días, 1 000 sesiones por día, lista de 5.</p>',
  steps: [{ id: 'a', type: 'single', fixed: true, prompt: '¿Cuántas impresiones reparte cada modo?',
    options: ['30 000', '90 000', '150 000', '600 000'], answer: 2,
    explain: '30 × 1 000 × 5. La exploración cambia qué ítem ocupa un lugar, no cuántos lugares hay.' }]
});
