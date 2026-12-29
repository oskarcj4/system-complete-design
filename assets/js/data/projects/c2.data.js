/* Decisiones guiadas de C2: pedidos a domicilio. */
SD.defineExercise('c2-pedidos', {
  title: 'pedidos a domicilio para un barrio',
  scenario: '<p>Un local de comida recibe pedidos desde el navegador, cobra, elige al repartidor libre más cercano y deja ver su recorrido. Hay dos réplicas de la api, un worker, PostgreSQL y Redis. Decide cómo se comporta cada pieza.</p>',
  steps: [
    {
      id: 'repartidor',
      type: 'single',
      prompt: 'Dos pedidos ven libre al mismo repartidor en el mismo instante. ¿Qué impide que los dos se lo lleven?',
      options: [
        'Un lock de Java con <code>synchronized</code> alrededor del reparto',
        'Un <code>UPDATE</code> que solo cambia la fila si todavía no tiene pedido',
        'Quitar al repartidor del índice GEO de Redis en cuanto aparece como candidato de un pedido',
        'Volver a leer si está libre justo antes de escribir, dentro de la transacción'
      ],
      answer: 1,
      explain: 'El segundo <code>UPDATE</code> espera al primero, vuelve a evaluar el <code>WHERE</code> y cambia cero filas. <code>synchronized</code> vale dentro de un solo proceso, sacar de Redis no es atómico con la escritura en PostgreSQL, y leer otra vez deja la misma ventana entre leer y escribir.'
    },
    {
      id: 'timeout',
      type: 'single',
      prompt: 'El proveedor de pagos no contesta a tiempo. ¿Qué haces con el pago?',
      options: [
        'Lo marcas rechazado y dejas que el cliente pague otra vez con una clave nueva',
        'Lo dejas pendiente y preguntas o reintentas con la misma clave',
        'Reintentas enseguida con una clave nueva, para que el proveedor no confunda los dos cobros entre sí',
        'Lo marcas cobrado, porque casi siempre el cobro sí llega'
      ],
      answer: 1,
      explain: 'Un timeout no dice si cobró. Con la misma clave, el proveedor devuelve el resultado del primer intento; una clave nueva es un cobro nuevo, y decidir a ciegas cobra dos veces o regala el pedido.'
    },
    {
      id: 'cache',
      type: 'single',
      prompt: 'El restaurante cambia un precio mientras otra petición está leyendo el menú viejo para guardarlo en la caché. ¿Qué diseño evita que el precio viejo quede guardado?',
      options: [
        'Borrar la clave de la caché justo después de confirmar el cambio en la base',
        'Poner en la clave una versión del menú, leída antes de consultar',
        'Bajar el TTL a un segundo para que cualquier dato viejo dure muy poco tiempo en la caché',
        'Escribir primero en la caché y después en la base de datos'
      ],
      answer: 1,
      explain: 'Con borrado, la lectura lenta puede escribir el dato viejo después del borrado. Con la versión, lo guarda bajo un número que ya nadie pide. El TTL acota el daño sin evitarlo.'
    },
    {
      id: 'foto',
      type: 'single',
      prompt: 'El almacén de fotos es un proceso aparte que no conoce a los usuarios. ¿Cómo decide si acepta una subida?',
      options: [
        'Le pregunta a la api por cada byte que recibe si la persona tiene permiso para subir',
        'Acepta cualquier subida cuyo nombre de archivo no exista todavía',
        'Verifica una firma sobre el método, la clave y el vencimiento',
        'Confía en la cabecera Origin que manda el navegador de la persona'
      ],
      answer: 2,
      explain: 'La firma HMAC lleva todo lo que se autoriza, y solo quien tiene la clave puede fabricarla. Preguntar a la api devuelve los bytes al camino que se quería liberar, y Origin lo escribe cualquiera con curl.'
    },
    {
      id: 'evento',
      type: 'single',
      prompt: 'El pago quedó guardado y hay que avisar por la cola. ¿Cómo garantizas que el aviso no se pierde?',
      options: [
        'Publicar en la cola antes de confirmar la transacción del pago',
        'Publicar justo después del commit y reintentar en memoria si Redis no responde en ese momento',
        'Usar Pub/Sub, que entrega el mensaje a quien esté escuchando',
        'Guardar el evento en una tabla dentro de la misma transacción'
      ],
      answer: 3,
      explain: 'Es el outbox: o quedan el pago y el evento, o ninguno. Publicar antes anuncia algo que puede deshacerse, los reintentos en memoria mueren con el proceso y Pub/Sub no guarda nada.'
    },
    {
      id: 'repetido',
      type: 'single',
      prompt: 'El relay murió después de publicar y el mismo evento llega dos veces. ¿Qué evita el aviso doble?',
      options: [
        'Una clave primaria sobre el id del evento en la tabla de avisos',
        'Confirmar el mensaje con XACK antes de guardar el aviso',
        'Un conjunto en la memoria del worker con los ids que ya procesó desde que arrancó',
        'Configurar el stream para que entregue exactamente una vez'
      ],
      answer: 0,
      explain: 'El efecto y la marca de "ya procesado" son la misma fila. Confirmar antes cambia duplicados por pérdidas, la memoria se vacía al reiniciar y el stream entrega al menos una vez.'
    },
    {
      id: 'seguimiento',
      type: 'single',
      prompt: 'El WebSocket del cliente está en la réplica 2 y la posición del repartidor entra por la réplica 1. ¿Cómo llega?',
      options: [
        'La réplica 1 publica en un canal de Redis que las dos escuchan',
        'Nginx copia cada petición del repartidor a las dos réplicas',
        'La réplica 2 consulta PostgreSQL cada 100 ms por cada conexión abierta',
        'Se obliga al repartidor y a su cliente a conectarse siempre a la misma réplica'
      ],
      answer: 0,
      explain: 'Pub/Sub reparte a todos los que escuchan en ese momento y la réplica que tiene la sesión la entrega. Atar usuarios a una réplica complica el balanceo, y consultar por conexión multiplica las lecturas.'
    },
    {
      id: 'reconexion',
      type: 'single',
      prompt: 'Muere la réplica y el navegador se reconecta a la otra. Pub/Sub no guardó nada. ¿Cómo se pone al día?',
      options: [
        'Redis le reenvía los mensajes que se publicaron mientras estuvo desconectado',
        'El navegador guarda el último estado en localStorage y lo muestra hasta que llegue otro cambio',
        'La réplica nueva le manda una foto leída de la base al conectar',
        'La réplica que murió entrega sus mensajes pendientes al volver a arrancar'
      ],
      answer: 2,
      explain: 'El aviso en vivo es una ayuda; la verdad está en PostgreSQL. La foto trae el estado y su versión, y los avisos más viejos que ella se descartan.'
    }
  ]
});
