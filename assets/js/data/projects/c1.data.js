/* Decisiones guiadas de C1 (Pagos distribuidos). Formato en core/exercise.js. */

SD.defineExercise('c1-pagos', {
  title: 'una pasarela que no pierde la cuenta',
  scenario: '<p>La pasarela corre como en esta guía: la api cobra en Stripe en modo de prueba, PostgreSQL tiene un primario y una réplica asíncrona, y el worker avisa a las tiendas, resuelve pagos abiertos y concilia. Tienes que tomar ocho decisiones.</p>',
  steps: [
    {
      id: 'timeout', type: 'single',
      prompt: 'La llamada a Stripe termina en timeout. ¿Qué queda en <code>payments</code>?',
      options: [
        '<code>failed</code>, porque sin una confirmación de Stripe no se puede asumir un cobro.',
        '<code>unknown</code>, porque el cobro pudo ocurrir y todavía hay que averiguarlo.',
        'Nada: se borra la fila para que el comercio pueda empezar de nuevo sin restos.',
        '<code>succeeded</code>, porque casi todos los timeouts ocurren después de cobrar.'
      ],
      answer: 1,
      explain: 'Un timeout no dice nada sobre el cobro. Marcarlo como fallido invita a cobrar otra vez y marcarlo como aprobado anota dinero que quizás no existe. <code>unknown</code> lo cierran el reintento, el webhook, el resolver o la conciliación.'
    },
    {
      id: 'clave-stripe', type: 'single',
      prompt: '¿Qué <code>Idempotency-Key</code> manda la pasarela a Stripe al crear el cobro?',
      options: [
        'Un UUID nuevo en cada intento, para que Stripe procese cada reintento desde cero.',
        'La clave que mandó el comercio, sin cambios, que ya identifica a esa compra.',
        'Una derivada del id del pago, que calculan igual la api y el resolver en cada intento.',
        'Ninguna: la base ya impide dos pagos iguales antes de llamar a Stripe.'
      ],
      answer: 2,
      explain: 'El resolver no tiene la clave del comercio a mano ni la necesita: <code>pay-{id}</code> la puede calcular cualquiera que tenga el pago. La del comercio además puede repetirse entre dos comercios, y todos comparten tu cuenta de Stripe.'
    },
    {
      id: 'saldo', type: 'single',
      prompt: '¿De dónde sale la respuesta de <code>GET /v1/balance</code>?',
      options: [
        'De sumar las líneas del ledger en la cuenta del comercio, con el signo cambiado.',
        'De una columna <code>balance</code> en <code>merchants</code> que cada cobro y cada reembolso actualiza.',
        'De sumar los montos de sus pagos en <code>succeeded</code>, sin mirar el ledger.',
        'De preguntar a Stripe el saldo de la cuenta y repartirlo entre los comercios.'
      ],
      answer: 0,
      explain: 'El ledger es la fuente: incluye la comisión y los reembolsos, y cada número se puede explicar línea por línea. La suma de pagos ignora la comisión, y Stripe no sabe cuánto es de cada comercio.'
    },
    {
      id: 'descuadre', type: 'single',
      prompt: '¿Cuándo debe comprobar la base que un asiento suma cero?',
      options: [
        'En un <code>CHECK</code> de cada línea, que se evalúa en el mismo momento del <code>INSERT</code>.',
        'En un trigger inmediato, después de insertar cada una de las líneas del asiento.',
        'En un proceso nocturno que sume el ledger y avise si el total no da cero.',
        'En un trigger diferido, al hacer <code>COMMIT</code>, con todas las líneas puestas.'
      ],
      answer: 3,
      explain: 'Un <code>CHECK</code> solo ve su fila. Un trigger inmediato rechazaría la primera línea, porque sola nunca suma cero. El proceso nocturno detecta tarde: el asiento malo ya habría quedado.'
    },
    {
      id: 'carrera', type: 'single',
      prompt: 'El webhook de Stripe y el resolver reciben a la vez el mismo resultado. ¿Qué evita dos asientos?',
      options: [
        'El <code>FOR UPDATE</code> del pago y mirar su estado, con un <code>UNIQUE</code> detrás.',
        'Un <code>synchronized</code> en <code>apply()</code>, que deja pasar de a un hilo por vez.',
        'Que la inbox deduplica por el id del evento y el evento de Stripe llega una vez.',
        'Que el resolver espera 60&#8239;s, así que el webhook siempre termina antes que él.'
      ],
      answer: 0,
      explain: 'La api y el worker son procesos distintos: <code>synchronized</code> no los une. La inbox deduplica eventos, pero el resolver no es un evento. Y una espera baja la probabilidad de la carrera sin eliminarla.'
    },
    {
      id: 'webhook-salida', type: 'single',
      prompt: 'La tienda procesa el aviso, pero su 200 se pierde. ¿Qué diseño lo aguanta?',
      options: [
        'No reintentar nunca, para que la tienda jamás reciba dos veces el mismo aviso.',
        'Reintentar con un id de evento nuevo, para que la tienda lo distinga del anterior.',
        'Reintentar con el mismo id de evento, y que la tienda deduplique los avisos por ese id.',
        'Reintentar solo si la tienda lo pide consultando el estado del aviso perdido.'
      ],
      answer: 2,
      explain: 'El emisor no puede saber si el aviso llegó. Reintenta, y el id estable permite al receptor reconocerlo: <code>shop_inbox</code> lo tiene como primary key. Sin reintentos se pierden avisos, y con id nuevo el efecto se repite.'
    },
    {
      id: 'replica', type: 'single',
      prompt: 'Un comercio crea un pago y lo consulta al instante. La réplica va atrasada. ¿Qué haces?',
      options: [
        'Devolver 404 y documentar que el pago puede tardar unos segundos en aparecer.',
        'Comparar el LSN que trae la consulta y leer del primario si la réplica no llegó.',
        'Dormir la request un segundo antes de leer, que alcanza para ponerse al día.',
        'Mandar todas las consultas al primario y dejar la réplica solo como respaldo ante caídas.'
      ],
      answer: 1,
      explain: 'El LSN dice exactamente hasta dónde tiene que haber llegado la réplica para esa consulta. Un segundo fijo no garantiza nada con un atraso mayor y lo pagan todas las lecturas. Todo al primario es correcto, pero la réplica deja de descargarlo.'
    },
    {
      id: 'conciliar', type: 'single',
      prompt: 'La conciliación ve un pago <code>failed</code> que Stripe reporta cobrado. ¿Qué hace?',
      options: [
        'Lo pasa a <code>succeeded</code> y anota el asiento, porque manda el proveedor.',
        'Reembolsa el cobro de inmediato para que las dos partes vuelvan a coincidir.',
        'Lo registra como hallazgo y no toca datos: lo tiene que revisar una persona.',
        'Borra el pago local y lo vuelve a crear a partir de lo que dice Stripe.'
      ],
      answer: 2,
      explain: 'Ese caso no debería existir: algo está mal en el código o en los datos, y el comercio ya recibió un aviso de rechazo. Corregirlo solo (o devolver el dinero) esconde la causa. Además el trigger no permite pasar de <code>failed</code> a <code>succeeded</code>.'
    }
  ],
  solution: '<ul><li>Sin respuesta, <code>unknown</code>; nunca éxito ni fracaso supuestos.</li><li>Claves deterministas hacia el proveedor y guardadas hacia el comercio.</li><li>El ledger es la fuente del saldo y la base comprueba la suma al <code>COMMIT</code>.</li><li>Un solo punto de escritura con lock de fila.</li><li>Avisos al menos una vez, con id estable.</li><li>El LSN para leer de réplicas.</li><li>La conciliación corrige lo seguro y reporta lo demás.</li></ul>'
});
