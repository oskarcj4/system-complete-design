/* Decisiones guiadas de A21: un chat propio con un modelo chico. */
SD.defineExercise('a21-chat', {
  title: 'el chat que corre en la computadora de la oficina',
  scenario: '<p>El chat de la guía: Nginx, Spring Cloud Gateway, un servicio de Spring MVC con Spring AI, PostgreSQL detrás de PgBouncer y Ollama con un modelo de 0.5 mil millones de parámetros en una CPU. Una respuesta larga tarda bastante más que una consulta normal, la gente cierra la pestaña a mitad y la ventana de contexto es de 2&#8239;048 tokens. Decide cómo se arma.</p>',
  steps: [
    {
      id: 'conexion',
      type: 'single',
      prompt: 'El pool de Hikari tiene 4 conexiones y quieres que 20 personas reciban respuesta a la vez. ¿Cómo se guardan los mensajes?',
      options: [
        'Con una transacción corta antes de generar, que deja la respuesta pendiente, y otra corta al terminar, sin ninguna conexión tomada entre las dos',
        'Con una sola transacción que abre antes de generar y confirma al final, para que nadie vea un turno a medias',
        'Con una transacción que se abre antes y un pool de 20 conexiones, una por cada persona que espera',
        'Sin guardar nada hasta el final: la pregunta y la respuesta se insertan juntas cuando el modelo termina'
      ],
      answer: 0,
      explain: 'La generación dura mucho más que las dos escrituras juntas. Si la conexión queda tomada mientras el modelo escribe, el pool limita cuántas respuestas simultáneas hay. Guardar la pregunta antes permite además reconocer un reenvío. Vuelve al paso 3.'
    },
    {
      id: 'deteccion',
      type: 'single',
      prompt: 'La persona cierra la pestaña mientras el modelo todavía procesa el prompt y no ha salido ningún token. ¿Cómo se entera el servicio de chat?',
      options: [
        'El navegador manda un último POST de despedida con el id de la respuesta antes de cerrar la pestaña, y el servicio de chat cancela la generación al recibirlo',
        'Tomcat llama a <code>onError</code> en el instante en que el socket se cierra, aunque nadie esté escribiendo',
        'Escribe un comentario SSE cada 2&#8239;s en el stream y, cuando esa escritura falla, sabe que ya no hay nadie escuchando',
        'El gateway le manda otra request HTTP con el id de la respuesta que hay que cancelar'
      ],
      answer: 2,
      explain: 'En la pila de servlets, una conexión cerrada se nota al escribir. Sin latido, durante el prefill no hay nada que escribir y el modelo seguiría trabajando para nadie. Vuelve al paso 5.'
    },
    {
      id: 'cortada',
      type: 'single',
      prompt: 'Una respuesta se corta a la mitad porque el cliente se fue. ¿Qué queda en la base?',
      options: [
        'Nada: una respuesta incompleta confunde, así que se borran la respuesta y la pregunta',
        'El texto parcial con estado <code>cancelled</code>, y entra al contexto marcado como interrumpido',
        'El texto parcial con estado <code>complete</code>, porque para el modelo ya fue dicho y no hay diferencia',
        'Solo la pregunta, y la próxima vez que se abra la conversación la respuesta se genera de nuevo sola'
      ],
      answer: 1,
      explain: 'La persona ya leyó ese texto y puede preguntar por él. Guardarlo como completo mentiría sobre lo que pasó; el estado deja mostrarlo con una nota y avisarle al modelo. Vuelve al paso 5.'
    },
    {
      id: 'ventana',
      type: 'single',
      prompt: 'La conversación ya no entra en 2&#8239;048 tokens. ¿Qué se le manda al modelo?',
      options: [
        'Todo el historial: cuando no entra, Ollama avisa con un error y la aplicación abre una conversación nueva',
        'Solo el último mensaje de la persona, porque el KV cache de Ollama ya recuerda todos los turnos anteriores de cada conversación y no hace falta repetirlos',
        'Los primeros turnos que entren, que son los que fijaron el tema, y se descartan los del medio y los nuevos',
        'El prompt de sistema, un resumen de lo viejo, los pares de pregunta y respuesta más nuevos que entren y la pregunta'
      ],
      answer: 3,
      explain: 'El modelo no recuerda nada entre requests: lo que no está en el prompt no existe. Lo reciente importa más y el resumen conserva lo antiguo en pocos tokens. Vuelve al paso 4.'
    },
    {
      id: 'titulo',
      type: 'single',
      prompt: '¿Cuándo se genera el título de una conversación nueva?',
      options: [
        'Después de enviar la respuesta, en segundo plano, con una escritura que solo vale si todavía no hay título',
        'Antes de responder, en la misma request, para que la lista muestre el título desde el primer momento',
        'En el navegador, pidiendo el título a Ollama mientras llega la respuesta',
        'Con un trigger de PostgreSQL que llama al modelo cuando se inserta el primer mensaje, para que ninguna conversación quede sin título aunque falle la aplicación'
      ],
      answer: 0,
      explain: 'El título no le sirve a quien espera la respuesta. Antes de responder le sumaría una generación entera al tiempo al primer token. El <code>WHERE title IS NULL</code> evita pisar un título ya puesto. Vuelve al paso 6.'
    },
    {
      id: 'doble',
      type: 'single',
      prompt: 'Llegan a la vez dos requests con la misma <code>Idempotency-Key</code> a dos réplicas de chat. ¿Qué impide que se genere dos veces?',
      options: [
        'Un <code>ConcurrentHashMap</code> de claves en curso en cada réplica, que se consulta antes de generar',
        'Un <code>SELECT</code> de la clave antes del <code>INSERT</code>, dentro de la misma transacción del turno',
        'Un índice único sobre la conversación y la clave en PostgreSQL: el segundo <code>INSERT</code> no inserta nada y se lee lo que dejó el primero',
        'Deshabilitar el botón de enviar en el navegador mientras dura la respuesta anterior'
      ],
      answer: 2,
      explain: 'El mapa en memoria es de una sola réplica y el SELECT previo deja una ventana entre leer y escribir. El índice único decide en la base, que comparten todas. Vuelve al paso 3.'
    },
    {
      id: 'buffering',
      type: 'single',
      prompt: 'Con todo levantado, la respuesta aparece de golpe al final, aunque el servicio de chat envía token por token. ¿Qué es lo primero que revisas?',
      options: [
        'Que el modelo tenga <code>stream</code> activado en Ollama, porque por defecto junta toda la respuesta',
        'Que Nginx tenga <code>proxy_buffering off</code> en <code>/api/</code>: por defecto junta la respuesta',
        'Que PgBouncer esté en modo <code>session</code>, porque en modo <code>transaction</code> retiene las filas',
        'Que el navegador use HTTP/2, porque con HTTP/1.1 no puede leer una respuesta antes de que termine'
      ],
      answer: 1,
      explain: 'El servicio envía bien; algo en el camino acumula. Nginx guarda la respuesta del upstream en buffers salvo que se le diga lo contrario. Compara contra el puerto del gateway para ubicar al culpable. Vuelve al paso 7.'
    },
    {
      id: 'muerte',
      type: 'single',
      prompt: 'El proceso de chat muere en plena generación y la fila queda en <code>generating</code>. ¿Qué pasa con esa conversación?',
      options: [
        'Nada: PostgreSQL deshace la fila al perder la conexión, porque la transacción seguía abierta',
        'Ollama guarda la respuesta a medias y la entrega cuando el proceso vuelve a conectarse con el mismo id',
        'Queda bloqueada hasta que alguien borre la fila a mano, que es el costo aceptado de tener un índice único',
        'Un barrido pasa a <code>error</code> las filas sin señal de vida y la conversación vuelve a aceptar mensajes'
      ],
      answer: 3,
      explain: 'La primera transacción ya se había confirmado, así que la fila sobrevive al proceso. El guardado parcial actualiza <code>updated_at</code>; si deja de hacerlo, el barrido cierra la fila. Vuelve a «Cómo comprobar que funciona».'
    }
  ]
});
