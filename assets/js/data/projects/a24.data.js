/* Decisiones guiadas de A24 (Mini Twitter). Formato en core/exercise.js. */

SD.defineExercise('a24-twitter', {
  title: 'un timeline para cien cuentas y una famosa',
  scenario: '<p>El laboratorio corre como en esta guía: 101 cuentas, la 1 con 100 seguidores y la 2 con 40. El umbral de cuenta famosa es 50 y el fan-out reparte en páginas de 25. Tienes que tomar ocho decisiones.</p>',
  steps: [
    {
      id: 'reloj', type: 'single',
      prompt: 'El reloj de la máquina retrocede 60&#8239;s. ¿Qué hace el generador de ids?',
      options: [
        'Sigue emitiendo y suma uno a la secuencia hasta que el reloj lo alcance.',
        'Rechaza emitir mientras el reloj esté detrás del último milisegundo que usó.',
        'Pide otro id de worker a la base y continúa emitiendo con la hora nueva.',
        'Duerme los 60&#8239;s dentro de la request y responde cuando el reloj llega.'
      ],
      answer: 1,
      explain: 'La secuencia solo tiene 12 bits y se agota en 4&#8239;096 ids. Dormir un minuto deja hilos y conexiones esperando. Un retroceso de hasta 5&#8239;ms se espera; uno mayor responde 503.'
    },
    {
      id: 'worker-id', type: 'single',
      prompt: '¿Por qué el id de worker se alquila en una tabla en lugar de ir en una variable de entorno?',
      options: [
        'Porque una variable de entorno no admite números mayores que 255.',
        'Porque así PostgreSQL ordena los ids por el proceso que los creó.',
        'Porque dos procesos vivos con el mismo número repetirían ids al coincidir.',
        'Porque el lease evita que el reloj del proceso pueda retroceder.'
      ],
      answer: 2,
      explain: 'Copiar un archivo de configuración o escalar un servicio replica la variable. Con un lease, la base garantiza que un número tiene un solo dueño, y guarda hasta qué milisegundo llegó el anterior.'
    },
    {
      id: 'outbox', type: 'single',
      prompt: 'El tweet se guarda y el proceso muere antes de publicar el pedido de fan-out. ¿Qué diseño no lo pierde?',
      options: [
        'Insertar el tweet y una fila de outbox en la misma transacción.',
        'Publicar en el stream primero y guardar el tweet en PostgreSQL después.',
        'Reintentar el <code>XADD</code> tres veces antes de contestar el 201.',
        'Repartir dentro de la request, antes de contestarle al cliente.'
      ],
      answer: 0,
      explain: 'Publicar primero puede repartir un tweet que nunca se guardó. Los reintentos y el reparto en la request mueren con el proceso. La fila de outbox entra en el mismo commit que el tweet.'
    },
    {
      id: 'zset', type: 'single',
      prompt: 'El worker muere tras escribir una página y otro la repite. ¿Por qué no quedan ids duplicados?',
      options: [
        'Porque el <code>XACK</code> borra las escrituras hechas por el worker anterior.',
        'Porque el script de Lua recuerda qué tweets ya repartió a cada persona.',
        'Porque agregar a un sorted set un miembro que ya tiene no lo cambia.',
        'Porque <code>ZREMRANGEBYRANK</code> saca los repetidos al recortar la lista.'
      ],
      answer: 2,
      explain: 'La idempotencia sale de la estructura: el miembro es el id. Con una lista y <code>LPUSH</code> habría que descartar repetidos al leer, como explica M30.'
    },
    {
      id: 'score', type: 'single',
      prompt: '¿Por qué todos los miembros de la timeline tienen puntaje 0?',
      options: [
        'Porque el puntaje es un double y no guarda exactos los ids de 61 bits.',
        'Porque un puntaje distinto haría que <code>ZADD</code> dejara de ser idempotente.',
        'Porque con puntajes iguales el set ocupa la misma memoria que una lista.',
        'Porque Redis no admite puntajes mayores que el tiempo Unix en segundos.'
      ],
      answer: 0,
      explain: 'Un double representa enteros exactos hasta 2<sup>53</sup>. Con puntaje igual, Redis ordena por el texto del miembro, y el id rellenado a 19 cifras ordena igual que el número.'
    },
    {
      id: 'famosa', type: 'single',
      prompt: 'La cuenta famosa baja de 50 a 49 seguidores. ¿Por qué sigue marcada como famosa?',
      options: [
        'Porque recalcular la marca exigiría recorrer todas las timelines de Redis.',
        'Porque sus tweets sin repartir desaparecerían de las timelines.',
        'Porque PostgreSQL no permite pasar una columna booleana de true a false.',
        'Porque el worker ya guarda en memoria la lista de cuentas famosas.'
      ],
      answer: 1,
      explain: 'Lo que publicó siendo famosa nunca se repartió: solo aparece porque la lectura lo busca para las cuentas marcadas. Desmarcarla exigiría repartir antes todo eso.'
    },
    {
      id: 'borrado', type: 'single',
      prompt: 'Alguien borra un tweet que ya está en 40 timelines. ¿Qué hace este proyecto?',
      options: [
        'Recorre las 40 timelines y saca el id antes de contestar el borrado.',
        'Publica un segundo fan-out que quita el id de cada seguidor actual.',
        'Borra la fila, y Redis quita solo los ids que apuntan a filas ausentes.',
        'Lo marca como borrado y la consulta que hidrata deja de devolverlo.'
      ],
      answer: 3,
      explain: 'Perseguir copias cuesta tanto como repartirlas, y en una cuenta grande mucho más. La lectura ya consulta la base para traer el texto, así que filtrar ahí es gratis.'
    },
    {
      id: 'contador', type: 'single',
      prompt: '¿Qué hace que un volcado interrumpido después del commit no sume dos veces?',
      options: [
        'El id del lote se inserta en la misma transacción que las sumas.',
        'El <code>RENAME</code> borra el hash pendiente apenas lo lee el volcado.',
        'La conciliación corre antes de cada volcado y descuenta lo ya sumado.',
        'Cada like usa su propia transacción y Redis queda solo como caché.'
      ],
      answer: 0,
      explain: 'Si el proceso muere antes del <code>DEL</code>, el lote sigue en <code>likes:flushing</code> con el mismo id; al repetirlo, el <code>INSERT</code> choca con la clave primaria y no se suma.'
    }
  ],
  solution: '<ul><li>Ids: 41 bits de tiempo, 10 de worker alquilado y 12 de secuencia; con el reloj atrás, no emitir.</li><li>Publicar: tweet y outbox en un commit; el fan-out, después.</li><li>Timelines: sorted set con puntaje 0, repetible sin duplicar, solo para quien lee.</li><li>Famosas: se leen y se mezclan; la marca no se quita.</li><li>Borrar y dejar de seguir: se filtra al hidratar.</li><li>Contadores: la fila es la verdad, el lote se aplica una vez y la conciliación repara.</li></ul>'
});
