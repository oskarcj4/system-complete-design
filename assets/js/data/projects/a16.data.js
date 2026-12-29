/* Decisiones guiadas de A16: un buscador de recetas con PostgreSQL y Elasticsearch. */
SD.defineExercise('a16-busqueda', {
  title: 'el buscador de recetas',
  scenario: '<p>Un sitio de recetas con 20 000 entradas. Las personas buscan con erratas, sin acentos y mientras escriben. PostgreSQL guarda las recetas; Elasticsearch puede tener una copia para buscar, alimentada por una outbox. Decide cómo se comporta cada pieza.</p>',
  steps: [
    {
      id: 'primero',
      type: 'single',
      prompt: 'El sitio empieza hoy, con pocas recetas y un solo PostgreSQL. ¿Qué montas para buscar?',
      options: [
        'Elasticsearch desde el primer día, porque migrar más adelante obliga a reescribir todo el buscador',
        'PostgreSQL con <code>tsvector</code>, GIN y <code>pg_trgm</code>, y medir antes de sumar otro sistema',
        'Un <code>LIKE \'%término%\'</code> sobre el título, que alcanza mientras la tabla sea chica',
        'Cargar todos los títulos en la memoria de la api y filtrarlos allí en cada búsqueda'
      ],
      answer: 1,
      explain: 'La búsqueda de PostgreSQL ya da stemming, ranking, índice y erratas, sin una copia que mantener. <code>LIKE</code> con comodín delante no usa un B-tree y no entiende plurales. Elasticsearch suma memoria, una segunda fuente de datos y una sincronización: se justifica cuando lo que mides no alcanza. Vuelve al paso 3.'
    },
    {
      id: 'escribir',
      type: 'single',
      prompt: 'Al guardar una receta hay que actualizar PostgreSQL y Elasticsearch. ¿Cómo lo haces?',
      options: [
        'Escribes en Elasticsearch y después en la base, así la búsqueda nunca va atrasada',
        'Abres la transacción, indexas dentro y haces commit solo si Elasticsearch respondió',
        'Guardas la receta y el evento en una misma transacción, y otro proceso indexa',
        'Guardas en la base y, después del commit, la api indexa y reintenta tres veces si falla'
      ],
      answer: 2,
      explain: 'Entre dos sistemas no hay una transacción común. Si indexas primero y la base falla, aparece una receta que no existe. Dentro de la transacción, un rollback no deshace el documento. Los reintentos en la api se pierden si el proceso muere. La outbox deja la intención escrita junto al dato. Vuelve al paso 4 y a M07.'
    },
    {
      id: 'orden',
      type: 'single',
      prompt: 'Dos relays procesan cambios de la misma receta y el más viejo llega último a Elasticsearch. ¿Qué lo resuelve?',
      options: [
        'Un solo relay en todo el sistema, de modo que los eventos salgan siempre en orden',
        'La versión externa: cada escritura lleva la <code>version</code> de la fila y la menor se rechaza',
        'El parámetro <code>refresh=true</code> en cada bulk, para que el último en escribir se vea al instante',
        'Ordenar los eventos por <code>creado</code> antes de enviarlos en el mismo lote'
      ],
      answer: 1,
      explain: 'Con <code>version_type=external</code>, Elasticsearch guarda la versión que tú le das y responde 409 a una menor o igual <span class="badge badge--doc">Documentado</span>. Un único relay es un punto de falla y no cubre el relleno de un reindexado. <code>refresh</code> cambia cuándo se ve, no qué gana. Vuelve al paso 6.'
    },
    {
      id: 'borrar',
      type: 'single',
      prompt: 'Se borra una receta. ¿Qué le mandas al índice?',
      options: [
        'Un <code>DELETE</code> del documento con su versión, y Elasticsearch la recuerda para siempre',
        'Nada: un reindexado nocturno la quita al rehacer el índice desde la base',
        'El documento con <code>borrada: true</code> y su versión nueva, y las búsquedas lo filtran',
        'Un <code>DELETE</code> sin versión, porque borrar no puede llegar tarde'
      ],
      answer: 2,
      explain: 'Elasticsearch recuerda la versión de un documento borrado solo un tiempo (<code>index.gc_deletes</code>, 60 s por defecto <span class="badge badge--doc">Documentado</span>). Pasado ese plazo, un evento viejo y atrasado puede resucitar la receta. Una lápida conserva la versión. El precio es que ocupa sitio. Vuelve al paso 6.'
    },
    {
      id: 'caido',
      type: 'single',
      prompt: 'Elasticsearch lleva diez minutos caído. ¿Qué debería pasar?',
      options: [
        'Las altas fallan con 503 hasta que vuelva, para que las dos copias no se separen',
        'Las altas siguen, la outbox crece y las búsquedas responden desde PostgreSQL',
        'El relay gasta sus ocho intentos por evento y los marca como muertos',
        'La api deja de arrancar hasta que el índice exista, así nadie ve resultados parciales'
      ],
      answer: 1,
      explain: 'La base es la verdad y la outbox es el buffer. Un servidor inalcanzable produce un rollback del lote y no gasta intentos: los intentos son para documentos que Elasticsearch rechaza. La búsqueda se degrada y lo dice con <code>degradado: true</code>. Vuelve a "Falla: Elasticsearch caído".'
    },
    {
      id: 'mapping',
      type: 'single',
      prompt: 'Quieres que "papa" encuentre "patata". Eso cambia el analizador. ¿Cómo lo aplicas sin cortar el servicio?',
      options: [
        'Editas el mapping del índice con <code>PUT _mapping</code> y los documentos viejos se releen solos',
        'Cierras el índice, cambias el analizador, lo abres y las búsquedas esperan mientras tanto',
        'Creas un índice nuevo, escribes en los dos, lo rellenas y recién entonces mueves el alias',
        'Creas el índice nuevo, mueves el alias en el acto y lo rellenas con las escrituras que lleguen'
      ],
      answer: 2,
      explain: 'Los documentos ya indexados no se vuelven a analizar, así que hace falta un índice nuevo. Moviendo el alias antes del relleno, las búsquedas verían casi nada. Cerrar el índice corta lecturas y escrituras. Escribir en los dos durante el relleno evita perder lo que cambia en el medio. Vuelve al paso 9.'
    },
    {
      id: 'lock',
      type: 'single',
      prompt: 'Un lote del relay leyó la lista de índices justo antes de que agregaras el nuevo. ¿Cómo evitas que esa escritura falte en él?',
      options: [
        'Haciendo que agregar el destino espere a los lotes en curso con un advisory lock exclusivo',
        'Esperando cinco segundos después de agregarlo, que es más de lo que tarda un lote',
        'Con <code>SKIP LOCKED</code> sobre la tabla de destinos, para que el relay salte el nuevo',
        'Subiendo el nivel de aislamiento de la base a <code>serializable</code> en la api'
      ],
      answer: 0,
      explain: 'El relay toma un lock compartido mientras dura su lote; agregar pide el exclusivo y por eso espera. Todo lote posterior ya ve los dos índices, y lo anterior quedó confirmado antes de que empiece el relleno. Una espera fija es una apuesta. Vuelve al paso 9.'
    },
    {
      id: 'comparar',
      type: 'single',
      prompt: 'PostgreSQL da 0.82 puntos a una receta y Elasticsearch 7.4 a la misma. ¿Qué concluyes?',
      options: [
        'Que Elasticsearch la considera unas nueve veces más relevante que PostgreSQL',
        'Que hay que dividir el puntaje de Elasticsearch por diez y sumar los dos',
        'Nada: cada puntaje solo ordena dentro de su motor, y se compara el orden',
        'Que PostgreSQL está mal configurado, porque los puntajes deberían coincidir'
      ],
      answer: 2,
      explain: 'Los puntajes vienen de fórmulas distintas y de datos distintos: BM25 usa la frecuencia de cada término en todo el índice y <code>ts_rank_cd</code> no <span class="badge badge--doc">Documentado</span>. Para comparar motores, mira qué aparece en las primeras posiciones para una lista fija de consultas. Vuelve al paso 7.'
    }
  ]
});
