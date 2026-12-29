/* Decisiones guiadas de A25: un editor de texto para dos personas a la vez. */
SD.defineExercise('a25-docs', {
  title: 'el documento que dos personas escriben a la vez',
  scenario: '<p>Ana y Beto editan el mismo texto desde dos pestañas. Hay dos réplicas de la app, Redis para repartir el trabajo, PostgreSQL para el log y un bucket para los snapshots. Cualquier réplica puede morir, congelarse o perder un mensaje. Decide cómo se comporta cada pieza.</p>',
  steps: [
    {
      id: 'empate',
      type: 'single',
      prompt: 'El documento es <code>abcd</code>. El log ya tiene un <code>Y</code> insertado en la posición 2 y llega un <code>X</code> de otra pestaña para la misma posición, escrito sin ver la <code>Y</code>. Con la regla de esta guía, ¿cómo queda el texto?',
      options: ['<code>abXYcd</code>', '<code>abYXcd</code>', '<code>abYcd</code>, porque el segundo cambio se descarta', 'Depende de cuál de las dos copias lo calcule'],
      fixed: true,
      answer: 1,
      explain: 'En un empate queda antes lo que ya está en el log. El servidor y el cliente llaman a <code>transform</code> con esa misma regla, por eso las dos copias dan lo mismo. Vuelve al paso 2.'
    },
    {
      id: 'epoca',
      type: 'single',
      prompt: 'app1 se congela 12 segundos justo antes de guardar. Mientras tanto app2 toma el documento. Cuando app1 despierta, ¿qué impide que escriba?',
      options: [
        'El lease de Redis, porque app1 ve que ya venció antes de abrir la transacción',
        'El canal de Redis, porque los mensajes de un nodo congelado se descartan',
        'La época en PostgreSQL: su <code>UPDATE</code> condicional toca cero filas',
        'El reloj de app1, porque compara la hora con el vencimiento que guardó'
      ],
      answer: 2,
      explain: 'Un proceso congelado no puede saber que perdió el lease: entre mirar y escribir puede pasar cualquier cosa. La condición viaja dentro de la escritura. Vuelve al paso 3.'
    },
    {
      id: 'origen-epoca',
      type: 'single',
      prompt: '¿Por qué el número de época sale de una columna de PostgreSQL y no de un <code>INCR</code> en Redis?',
      options: [
        'Porque <code>INCR</code> no es atómico cuando dos réplicas lo llaman a la vez',
        'Porque Redis puede volver sin sus datos, y la época nueva sería menor que la que ya escribió',
        'Porque PostgreSQL responde más rápido que Redis a una escritura de una sola fila',
        'Porque Pub/Sub impide usar la misma conexión de Redis para contadores'
      ],
      answer: 1,
      explain: 'La época tiene que vivir junto a la escritura que protege. Si Redis se reinicia sin persistencia, un contador suyo volvería a empezar. Vuelve al paso 3.'
    },
    {
      id: 'snapshot',
      type: 'single',
      prompt: 'El último snapshot, el de la revisión 10, está corrupto. El log va por la 12. ¿Qué devuelve el servicio al abrir el documento?',
      options: [
        'Un error, hasta que alguien regenere a mano el snapshot de la revisión 10',
        'El texto del snapshot corrupto seguido de las revisiones 11 y 12',
        'El snapshot de la revisión 5 más las revisiones 6 a 12 del log',
        'Un documento vacío, y la siguiente edición lo sobrescribe'
      ],
      answer: 2,
      explain: 'El hash no coincide, así que se salta y se usa el anterior con más log. Un snapshot es un atajo y el log es el documento. Vuelve al paso 4.'
    },
    {
      id: 'ack',
      type: 'single',
      prompt: '¿En qué momento puede salir el ack de un cambio hacia quien lo escribió?',
      options: [
        'En cuanto el dueño lo transforma en memoria, para que la pestaña no espere',
        'Después del <code>COMMIT</code> que lo guarda en el log de revisiones',
        'Cuando el snapshot que lo contiene ya está subido al bucket',
        'Cuando todas las demás pestañas confirman que lo aplicaron'
      ],
      answer: 1,
      explain: 'Un ack dice que el cambio está a salvo. Antes del <code>COMMIT</code> todavía se puede perder. Vuelve al paso 6.'
    },
    {
      id: 'reenvio',
      type: 'single',
      prompt: 'La pestaña mandó su envío número 7, se le cortó la red y no sabe si llegó. Al reconectar, ¿qué hace?',
      options: [
        'Lo manda con el número 8, para que el servidor no lo confunda con el anterior',
        'Lo descarta y vuelve a cargar el documento entero, por si ya estaba guardado',
        'Se pone al día y, si no llegó su ack, lo reenvía con el número 7',
        'Lo reenvía tal como salió, sobre la revisión vieja y con un número nuevo'
      ],
      answer: 2,
      explain: 'Primero recibe lo que se perdió: si su cambio está, vuelve como ack. Si no, lo reenvía con el mismo número y el índice único de <code>(doc, pestaña, seq)</code> evita el doble. Vuelve al paso 8.'
    },
    {
      id: 'pubsub',
      type: 'multi',
      prompt: 'Redis Pub/Sub no guarda mensajes. ¿Qué cosas del diseño hacen que perder uno no pierda texto? Marca todas.',
      options: [
        'La pestaña reenvía su cambio si no recibe el ack en 5 segundos',
        'Redis vuelve a entregar el mensaje cuando el suscriptor reconecta',
        'La pestaña que ve un salto de revisión pide lo que le falta del log',
        'El dueño guarda en el log antes de publicar la revisión'
      ],
      answer: [0, 2, 3],
      explain: 'Pub/Sub entrega como mucho una vez y no reintenta. La seguridad está en los extremos: el reenvío, el número de revisión y el log. Vuelve al paso 5.'
    },
    {
      id: 'actor',
      type: 'single',
      prompt: 'En la versión con hilos, el buzón de un documento está lleno. ¿Qué hace <code>offer</code>?',
      options: [
        'Espera a que haya lugar, con el hilo que lee los mensajes de Redis detenido',
        'Crea un segundo actor para el mismo documento y reparte los cambios',
        'Rechaza sin bloquear, y la pestaña reenvía el cambio más tarde',
        'Borra el cambio más viejo de la cola para que entre el nuevo'
      ],
      answer: 2,
      explain: 'Bloquear al hilo que reparte frenaría a todos los documentos, y borrar uno viejo ya aceptado rompería su orden. Vuelve a La versión con hilos.'
    }
  ],
  solution: '<ul><li>Un solo orden: el log, con una revisión por operación y <code>transform</code> para lo que llega atrasado.</li><li>Un dueño por documento con lease en Redis, y la época en PostgreSQL para rechazar al viejo.</li><li>El ack sale después del <code>COMMIT</code>, y reenviar con el mismo número no duplica.</li><li>Snapshots prescindibles, verificados por hash.</li><li>Pub/Sub puede perder mensajes: los cubren el reenvío, el número de revisión y el log.</li><li>Con un actor por documento, el buzón es acotado y no bloquea a quien reparte.</li></ul>'
});
