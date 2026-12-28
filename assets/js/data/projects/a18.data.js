/* Decisiones guiadas de A18 (Kafka con reintentos y DLQ). Formato en core/exercise.js. */

SD.defineExercise('a18-kafka', {
  title: 'los cobros de fin de mes sobre un log',
  scenario: '<p>Un servicio de suscripción cobra a 30 clientes. La API publica cada hecho en el topic <code>cobros</code>, con 6 particiones: el pedido de cobro del mes y los cambios de precio. Un grupo de consumo los procesa contra PostgreSQL, y el cobro usa el precio que la base tenga en ese momento. Lo que falla pasa a topics de reintento y, al final, a una DLQ. Tienes que tomar ocho decisiones.</p>',
  steps: [
    {
      id: 'clave', type: 'single',
      prompt: 'El cambio de precio de un cliente tiene que aplicarse antes que el cobro que se pidió después. ¿Qué pones como clave del mensaje?',
      options: [
        'El id del evento, para que las particiones se repartan parejo.',
        'El id del cliente, así sus eventos caen en la misma partición.',
        'El período del cobro, para que cada mes quede junto en el log.',
        'Ninguna clave: Kafka ya entrega en el orden en que se publicó.'
      ],
      answer: 1,
      explain: 'Kafka solo promete orden dentro de una partición, y la clave decide la partición. Con el id del evento, dos hechos del mismo cliente pueden caer en particiones distintas y los lee quien llegue primero. Con el período, los 30 cobros de un mes van a una sola partición: un solo consumidor trabaja y los demás miran.'
    },
    {
      id: 'commit', type: 'single',
      prompt: '¿Cuándo confirma el consumidor el offset de un cobro?',
      options: [
        'Cuando lo recibe del poll, para que ningún otro lo tome.',
        'Cada cinco segundos, solo, con el auto commit del cliente.',
        'Después de que la base confirme la transacción del cobro.',
        'Antes del commit de la base, por si este termina fallando.'
      ],
      answer: 2,
      explain: 'Confirmar antes del efecto convierte una caída en un cobro perdido: el grupo cree que ya se hizo. El auto commit confirma por tiempo, sin saber si el efecto ocurrió. Confirmar después deja una ventana en la que el mensaje vuelve a llegar, y eso se resuelve con la tabla de procesados.'
    },
    {
      id: 'productor', type: 'single',
      prompt: 'Alguien ejecuta dos veces la tanda de cobros de enero. El productor tiene <code>enable.idempotence=true</code>. ¿Qué queda en el topic?',
      options: [
        '60 mensajes: el broker solo descarta los reintentos internos del productor.',
        '30 mensajes: el broker compara las claves y descarta las repetidas.',
        '30 mensajes: el broker compara los valores y se queda con el primero.',
        'Un error en la segunda tanda, por publicar dos veces lo mismo.'
      ],
      answer: 0,
      explain: 'La idempotencia del productor usa su identificador y un número de secuencia por partición: evita que un reintento por la red duplique un envío. Una segunda llamada a <code>send</code> es, para Kafka, un mensaje nuevo. Por eso el consumidor necesita reconocer el <code>eventId</code>.'
    },
    {
      id: 'procesados', type: 'single',
      prompt: '¿Dónde guardas la marca de que un evento ya se procesó?',
      options: [
        'En un conjunto en memoria del consumidor, que es lo más rápido.',
        'En Redis con un TTL largo, antes de empezar a cobrar.',
        'En una tabla, con un commit propio después del commit del cobro.',
        'En una tabla de la misma base, en la transacción del cobro.'
      ],
      answer: 3,
      explain: 'La memoria se pierde al reiniciar y no la comparte la otra réplica. Una marca en Redis antes del cobro deja el evento marcado aunque el cobro falle. Dos commits separados reabren la ventana que querías cerrar. En una sola transacción, la marca existe si y solo si el cobro existe.'
    },
    {
      id: 'orden-reintento', type: 'single',
      prompt: 'El cambio de precio falla una vez y pasa al topic de reintento, sin ninguna otra defensa. El cobro del mismo cliente viene detrás. ¿Qué pasa?',
      options: [
        'El cobro espera detrás: misma clave, misma partición, mismo orden.',
        'El cobro se aplica primero, con el precio anterior.',
        'Kafka mueve los dos al topic de reintento para no desordenarlos.',
        'El grupo se detiene hasta que el cambio de precio salga bien.'
      ],
      answer: 1,
      explain: 'Al copiar el mensaje a otro topic y confirmar el offset, la partición original sigue avanzando. El orden por clave vale dentro de un topic y una partición, no entre dos. La guía lo resuelve numerando los eventos de cada cliente: el que se adelanta también se reintenta.'
    },
    {
      id: 'veneno', type: 'multi',
      prompt: 'Llega un mensaje que no es JSON. ¿Qué dos cosas haces?',
      options: [
        'Copiarlo a la DLQ con el error y su origen, y seguir.',
        'Reintentarlo en el mismo lugar hasta que se pueda leer.',
        'Avisar a alguien cuando la DLQ deja de estar vacía.',
        'Confirmar su offset sin guardarlo en ninguna parte.'
      ],
      answer: [0, 2],
      explain: 'Reintentar en el lugar algo que nunca va a poder leerse deja su partición detenida. Saltarlo sin copia pierde un hecho que alguien pidió. La DLQ lo aparta sin perderlo, pero solo sirve si alguien se entera de que tiene algo.'
    },
    {
      id: 'rebalanceo', type: 'single',
      prompt: 'Un cobro tarda 15 segundos y <code>max.poll.interval.ms</code> está en 10 000. ¿Qué pasa con ese mensaje?',
      options: [
        'El broker corta el cobro a los 10 segundos y deshace la transacción.',
        'Nada: los heartbeats siguen saliendo y el consumidor conserva la partición.',
        'La partición pasa a otro consumidor, que vuelve a recibir ese mensaje.',
        'El mensaje va solo a la DLQ, porque superó el plazo de proceso.'
      ],
      answer: 2,
      explain: 'Los heartbeats salen de otro hilo y solo dicen que el proceso vive. <code>max.poll.interval.ms</code> mide cuánto pasa entre dos llamadas a <code>poll()</code>. Al pasarse, el consumidor deja el grupo, pero su código sigue corriendo: el nuevo dueño recibe el mismo mensaje. La tabla de procesados evita el segundo cobro.'
    },
    {
      id: 'paralelo', type: 'single',
      prompt: 'Para ir más rápido repartes los mensajes de una partición entre varios hilos. ¿Cómo lo haces sin perder orden ni offsets?',
      options: [
        'Un hilo por mensaje, y cada hilo confirma su offset al terminar.',
        'Un carril por cliente, y confirmas cuando el lote terminó.',
        'Un hilo por mensaje, y confirmas el mayor offset que haya terminado.',
        'Un pool fijo y una cola, confirmando el lote apenas lo encolas.'
      ],
      answer: 1,
      explain: 'Un hilo por mensaje deja que dos hechos del mismo cliente se adelanten. Confirmar un offset da por hechos todos los anteriores: si uno todavía corre y el proceso muere, se pierde. Encolar no es procesar. Con un carril por clave el orden se conserva, y al confirmar al final del lote no queda nada a medias detrás del offset.'
    }
  ],
  solution: '<ul><li>Clave = id del cliente; 6 particiones ponen el techo de consumidores útiles del grupo.</li><li>Offset confirmado a mano, después del commit de la base.</li><li>Productor idempotente con <code>acks=all</code>, y aun así un consumidor que reconoce el <code>eventId</code> en la transacción del efecto.</li><li>Reintentos en topics aparte para lo transitorio, con un número de versión por cliente para que nada se adelante; lo ilegible y lo agotado, a la DLQ, con alerta.</li><li>En paralelo, un carril por cliente y el offset después del lote.</li></ul>'
});
