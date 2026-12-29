/* Decisiones guiadas de A23 (Mini WhatsApp). Formato en core/exercise.js. */

SD.defineExercise('a23-chat', {
  title: 'un chat en tres pods que no pierde lo confirmado',
  scenario: '<p>El chat corre como en esta guía: tres pods, un registro en Redis con TTL de 30&#8239;s, un buzón en PostgreSQL con un número por destinatario y un ack acumulativo. Ana está conectada a <code>chat-1</code> y Beto a <code>chat-2</code>. Tienes que tomar ocho decisiones.</p>',
  steps: [
    {
      id: 'primer-tilde', type: 'single',
      prompt: '¿En qué momento responde <code>chat-1</code> con <code>sent</code>?',
      options: [
        'Al recibir el frame, para que Ana vea el tilde sin esperar a la base.',
        'Cuando el commit del mensaje en PostgreSQL terminó.',
        'Cuando Redis confirma que el aviso tiene un suscriptor.',
        'Cuando Beto responde <code>delivered</code> desde su pod.'
      ],
      answer: 1,
      explain: 'El tilde es una promesa de que el mensaje no se pierde, y solo la base puede cumplirla. Un aviso publicado no guarda nada, y esperar a Beto confundiría enviado con entregado.'
    },
    {
      id: 'numeros', type: 'single',
      prompt: '¿Cómo se numeran los mensajes del buzón de Beto?',
      options: [
        'Con una secuencia global de PostgreSQL, que nunca repite un número.',
        'Con la hora del teléfono de Ana, que refleja cuándo lo escribió.',
        'Con una fila contador por destinatario, bloqueada hasta el commit.',
        'Con un <code>INCR</code> en Redis antes de abrir la transacción.'
      ],
      answer: 2,
      explain: 'La secuencia y el <code>INCR</code> reparten números antes del commit, así que el 42 puede verse antes que el 41 y el ack acumulativo lo daría por entregado. El reloj de un teléfono no es confiable.'
    },
    {
      id: 'aviso', type: 'single',
      prompt: '¿Qué le manda <code>chat-1</code> a <code>chat-2</code> por Pub/Sub?',
      options: [
        'El mensaje completo, para que <code>chat-2</code> no tenga que consultar la base.',
        'Solo el aviso de que Beto tiene correo; el texto se lee del buzón.',
        'El mensaje con su número, y <code>chat-2</code> lo reordena en memoria.',
        'Nada: <code>chat-2</code> consulta la base de cada conectado sin parar.'
      ],
      answer: 1,
      explain: 'Con un solo camino de salida (leer desde el cursor, en orden), un mensaje nuevo no puede adelantarse a los pendientes. Consultar sin parar funciona, pero la latencia sería la del intervalo.'
    },
    {
      id: 'epoch', type: 'single',
      prompt: 'Beto reconecta en <code>chat-3</code> y, un segundo después, <code>chat-2</code> nota que la conexión vieja se cerró. ¿Qué evita que borre la entrada nueva?',
      options: [
        'El TTL de 30&#8239;s, que impide borrar una clave recién escrita.',
        'Un lock de Redis que <code>chat-3</code> mantiene mientras dure la conexión.',
        'Que borra solo si el valor sigue siendo su epoch y su pod.',
        'Que Redis ejecuta los comandos en el orden en que se conectó cada pod.'
      ],
      answer: 2,
      explain: 'Compare-and-delete en un script de Lua: la comparación y el borrado son un solo paso. El TTL no protege de un <code>DEL</code>, y no hace falta un lock de larga duración.'
    },
    {
      id: 'registro-caido', type: 'single',
      prompt: 'Redis se cae un minuto. ¿Qué pasa con un mensaje de Ana a Beto, los dos ya conectados en pods distintos?',
      options: [
        'Se guarda, Ana ve el tilde y el reenvío de <code>chat-2</code> lo entrega en unos segundos.',
        'Se rechaza, porque sin registro no se sabe a dónde hay que mandarlo.',
        'Se pierde, porque el aviso no llegó y nadie lo vuelve a generar.',
        'Se entrega al instante, porque <code>chat-1</code> recuerda dónde está Beto.'
      ],
      answer: 0,
      explain: 'El envío necesita solo PostgreSQL, y el trabajo de reenvío no usa Redis: busca pendientes de las conexiones propias. Se pierde velocidad, no mensajes.'
    },
    {
      id: 'recibos', type: 'single',
      prompt: 'El recibo de entrega sale cuando Ana está sin conexión. ¿Cómo se entera después?',
      options: [
        'El recibo queda encolado en el canal de su pod hasta que vuelva.',
        'Beto lo manda otra vez cada vez que se conecta, hasta que llegue.',
        'No se entera: un recibo perdido no se puede reconstruir.',
        'Al volver pregunta con <code>status</code> por los que no tiene leídos.'
      ],
      answer: 3,
      explain: 'El estado vive en las columnas <code>delivered_at</code> y <code>read_at</code>. El recibo es solo la forma rápida de contarlo; Pub/Sub no encola nada.'
    },
    {
      id: 'apagado', type: 'single',
      prompt: 'Vas a desplegar una versión nueva con miles de conexiones abiertas. ¿Qué hace el pod viejo con SIGTERM?',
      options: [
        'Cierra todas de inmediato, para que migren antes al pod nuevo.',
        'Pide a cada cliente que se vaya en un momento al azar y espera.',
        'Se niega a terminar hasta que cada persona cierre la aplicación.',
        'Pasa sus sockets abiertos al pod nuevo a través de Redis.'
      ],
      answer: 1,
      explain: 'El reparto convierte un pico en una rampa. Un socket TCP no se puede mudar por Redis, y esperar sin límite choca con el plazo de Kubernetes.'
    },
    {
      id: 'escritura', type: 'single',
      prompt: 'Tres hilos quieren escribir en la conexión de un cliente que lee muy lento. ¿Qué diseño evita que eso frene al resto del pod?',
      options: [
        'Un lock por conexión, que ordena las escrituras de los tres hilos.',
        'Un solo lock para todo el pod, así nunca hay dos escrituras a la vez.',
        'Sin lock, porque los hilos virtuales hacen segura la escritura.',
        'Una cola acotada por conexión y un solo hilo que escribe.'
      ],
      answer: 3,
      explain: 'El lock evita la corrupción pero hace esperar a quien escribe. Con la cola, los demás dejan su tarea y siguen; al llenarse, se corta al cliente lento. Los hilos virtuales no vuelven segura una API que no lo es.'
    }
  ],
  solution: '<ul><li><b>Confirmar</b> solo después del commit; el cliente reintenta con el mismo <code>id</code>.</li><li><b>Numerar</b> con una fila contador por destinatario, para que los números aparezcan en orden.</li><li><b>Avisar</b> por Pub/Sub sin el texto y entregar siempre desde el buzón, desde un cursor.</li><li><b>Registro</b> con TTL y epoch; se borra solo lo propio.</li><li><b>Sin Redis</b> el chat se vuelve lento, no pierde: el reenvío lee la base.</li><li><b>Recibos</b> como estado en la fila; quien estuvo ausente pregunta.</li><li><b>Apagado</b> con reparto al azar y backoff con jitter en el cliente.</li><li><b>Escritura</b> con una cola acotada y un hilo por conexión cuando hay clientes lentos.</li></ul>'
});
