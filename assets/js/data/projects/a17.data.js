/* Decisiones guiadas de A17 (Lo que está cerca). Formato en core/exercise.js. */

SD.defineExercise('a17-cercania', {
  title: 'quién está cerca, ahora y sin mentir',
  scenario: '<p>El servicio corre como en esta guía en Bogotá: los lugares y las zonas en PostGIS con <code>geography</code>, las posiciones de 200 repartidores en Redis GEO, con una segunda clave que guarda la hora del último reporte, y el recorrido en PostgreSQL, escrito en lotes de hasta 500 posiciones o cada segundo desde una cola de 10&#8239;000.</p>',
  steps: [
    {
      id: 'invertidas', type: 'single',
      prompt: 'Un cliente nuevo manda las coordenadas al revés: <code>lat = -74.06</code>, <code>lon = 4.65</code>. ¿Qué defensa lo detecta?',
      options: [
        'La validación de rangos: una latitud de -74 grados no existe en el planeta.',
        'El tipo <code>geography</code>, que rechaza los puntos que caen sobre el océano.',
        'La zona de servicio, porque el punto es válido pero está fuera de la ciudad.',
        'Redis, que solo admite latitudes entre los dos trópicos en <code>GEOADD</code>.'
      ],
      answer: 2,
      explain: 'Las latitudes van de -90 a 90, así que -74.06 pasa la validación; <code>geography</code> no sabe de océanos, y Redis admite hasta unos 85 grados. Solo una regla del negocio, la caja de la ciudad, sabe que ese punto no tiene sentido. Está en el paso 3 y en la falla 1.'
    },
    {
      id: 'knn', type: 'single',
      prompt: '¿Cuál de estas consultas puede traer los 5 lugares más cercanos usando el índice GiST de <code>places.pos</code>?',
      options: [
        '<code>ORDER BY ST_Distance(pos, punto) LIMIT 5</code>, porque la función conoce el índice de la columna.',
        '<code>ORDER BY pos &lt;-&gt; punto LIMIT 5</code>, con el punto escrito como constante en la consulta.',
        '<code>WHERE ST_Distance(pos, punto) &lt; 1000 LIMIT 5</code>, porque el filtro descarta cajas enteras.',
        '<code>ORDER BY pos &lt;-&gt; (SELECT p FROM origen) LIMIT 5</code>, que arma el punto una sola vez.'
      ],
      answer: 1,
      explain: 'El índice entra cuando <code>&lt;-&gt;</code> está en el <code>ORDER BY</code> y el otro lado es una constante. <code>ST_Distance</code> se calcula fila por fila, y una subconsulta deja de ser constante. Para filtrar por radio existe <code>ST_DWithin</code>. Paso 3.'
    },
    {
      id: 'geocerca', type: 'single',
      prompt: 'La columna <code>zones.area</code> es <code>geography</code>. ¿Por qué la consulta usa <code>ST_Covers</code> y no <code>ST_Contains</code>?',
      options: [
        '<code>ST_Contains</code> está solo para <code>geometry</code>, y además no cuenta los puntos del borde.',
        '<code>ST_Contains</code> calcula el área del polígono en cada llamada y por eso no puede usar un índice.',
        '<code>ST_Covers</code> mide en metros y <code>ST_Contains</code> devuelve grados, que no se pueden comparar.',
        '<code>ST_Contains</code> exige que el punto y el polígono estén guardados en la misma tabla.'
      ],
      answer: 0,
      explain: 'Las dos son preguntas de sí o no y las dos usan índices. La documentación da <code>ST_Contains</code> para <code>geometry</code>; convertir la columna para usarla dejaría sin usar su índice. Paso 4.'
    },
    {
      id: 'fantasma', type: 'single',
      prompt: '¿Cómo deja de aparecer un repartidor que se quedó sin batería?',
      options: [
        'Con <code>EXPIRE</code> sobre su miembro en <code>drivers:geo</code>, que Redis borra al vencer.',
        'El barrido lo borra cada 5 segundos, y hasta entonces la búsqueda lo sigue devolviendo siempre.',
        'La búsqueda filtra por la hora de su último reporte, guardada en un segundo conjunto ordenado.',
        'PostgreSQL avisa a Redis cuando pasa un lote completo sin ninguna posición de ese repartidor.'
      ],
      answer: 2,
      explain: 'El vencimiento de Redis es de la clave, no de cada miembro de un conjunto ordenado. <code>nearby.lua</code> compara la hora de <code>drivers:seen</code> con el corte antes de devolver a nadie; el barrido solo limpia. Paso 6.'
    },
    {
      id: 'count', type: 'single',
      prompt: 'Alguien cambia <code>nearby.lua</code> para pedir <code>GEOSEARCH … COUNT 10</code> y filtrar los fantasmas después. ¿Qué se rompe?',
      options: [
        'La respuesta puede traer menos de 10 aunque haya de sobra repartidores activos en el radio.',
        'Redis deja de devolver las distancias, porque <code>COUNT</code> y <code>WITHDIST</code> no se combinan.',
        'El script deja de ser atómico, porque <code>COUNT</code> reparte la búsqueda en varias pasadas.',
        'Los resultados salen sin ordenar, y habría que ordenarlos otra vez dentro de la aplicación.'
      ],
      answer: 0,
      explain: 'Los 10 más cercanos pueden incluir fantasmas: al quitarlos quedan menos, y los activos que venían después nunca se miraron. Hay que filtrar primero y contar después. Paso 6 y la prueba <code>ghostsDoNotUseUpTheLimit</code>.'
    },
    {
      id: 'redis-caido', type: 'single',
      prompt: 'Redis deja de contestar. ¿Qué devuelve <code>GET /api/drivers/nearby</code>?',
      options: [
        'Un 503 hasta que Redis vuelva, porque las posiciones de ahora solo existen en su memoria.',
        'La última respuesta que la aplicación guardó en memoria para esas mismas coordenadas.',
        'Una lista vacía con 200, para que el cliente entienda que no hay nadie disponible.',
        'Los repartidores de <code>driver_last</code>, con <code>source: postgres</code> y algo de atraso.'
      ],
      answer: 3,
      explain: 'El historial en lotes también mantiene la última posición de cada uno. La respuesta puede ir un lote atrasada y lo dice. Una lista vacía sería peor que un error: parece verdad. Paso 8 y falla 3.'
    },
    {
      id: 'lote', type: 'single',
      prompt: 'El proceso muere con <code>kill -9</code> con 80 posiciones en la cola. ¿Qué pasa con ellas?',
      options: [
        'Se recuperan al arrancar, porque Spring guarda la cola en disco entre un reinicio y otro.',
        'No llegan al historial, aunque sus requests ya habían recibido un 202.',
        'PostgreSQL las escribe igual, porque la transacción del lote ya estaba abierta en el servidor.',
        'Los repartidores las reenvían solos, porque un 202 significa que todavía están pendientes.'
      ],
      answer: 1,
      explain: 'La cola es memoria del proceso. El apagado ordenado la vacía; un <code>kill -9</code> no corre nada. Si eso no es aceptable, hace falta un buffer durable, como un stream. Paso 7 y falla 4.'
    },
    {
      id: 'deadlock', type: 'single',
      prompt: 'Con dos instancias escribiendo a la vez en <code>driver_last</code>, ¿por qué <code>latestPerDriver</code> ordena las filas por id?',
      options: [
        'Para que el índice GiST se actualice en orden y cada lote ocupe menos páginas en disco.',
        'Para que la posición más nueva de cada repartidor quede al final y sea la que gane.',
        'Para que dos transacciones pidan los bloqueos en el mismo orden y no formen un ciclo.',
        'Para que <code>ON CONFLICT</code> detecte los repetidos, que solo busca entre filas vecinas.'
      ],
      answer: 2,
      explain: 'Que gane la más nueva lo asegura el <code>WHERE</code> del upsert, no el orden. El orden por id evita que cada transacción tenga una fila que la otra espera. Está en la versión con hilos.'
    }
  ]
});
