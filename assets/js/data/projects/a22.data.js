/* Decisiones guiadas de A22: cuotas, cola y router. */
SD.defineExercise('a22-cuotas', {
  title: 'una CPU para diez personas',
  scenario: '<p>Diez personas comparten un Ollama en CPU. Cada una tiene un balde de 4000 unidades que se recarga a 10 por segundo. Redis guarda los saldos y la cola, una api de Spring Boot admite y un worker genera de a una respuesta. Decide cómo se comporta.</p>',
  steps: [
    {
      id: 'reserva',
      type: 'single',
      prompt: 'Todavía no sabes cuántos tokens tendrá la respuesta. ¿Cuándo se descuenta el saldo?',
      options: [
        'Al terminar, con los tokens reales: así nunca se cobra de más ni hay que devolver nada después',
        'Al admitir, el peor caso estimado; al terminar se devuelve o se cobra la diferencia',
        'Al empezar a generar, porque hasta entonces el trabajo no ha consumido nada de CPU',
        'En un proceso aparte que suma cada minuto lo generado y lo resta del saldo de cada persona'
      ],
      answer: 1,
      explain: 'Cobrar al final deja encolar mucho más de lo que se puede pagar. Cobrar al empezar tiene el mismo hueco mientras se espera. La reserva aparta el peor caso desde que entras a la cola.'
    },
    {
      id: 'atomico',
      type: 'single',
      prompt: '¿Por qué la admisión es un script Lua y no <code>HGET</code>, una comparación en Java y <code>HSET</code>?',
      options: [
        'Porque entre la lectura y la escritura otra request puede leer el mismo saldo y cobrarlo dos veces',
        'Porque tres comandos separados tardan más en red, y la admisión debe contestar en pocos milisegundos',
        'Porque Redis no garantiza que un <code>HSET</code> quede guardado si no va dentro de un script',
        'Porque los hilos virtuales de Java no pueden mantener abierta una conexión entre dos comandos de Redis'
      ],
      answer: 0,
      explain: 'Es la actualización perdida de la versión con hilos. Redis ejecuta un script sin intercalar otros comandos, así que mirar y escribir son un solo paso.'
    },
    {
      id: 'muerte',
      type: 'single',
      prompt: 'La api muere mientras genera. Al volver, el barrido encuentra la reserva vencida. ¿Qué hace en esta guía?',
      options: [
        'La vuelve a poner al principio de la cola para que se genere sin cobrar una segunda vez',
        'Devuelve toda la reserva, porque la persona no recibió ninguna respuesta del modelo',
        'La marca como fallida y no devuelve: la CPU ya se gastó, y devolver invitaría a tumbar la api',
        'La deja abierta hasta que la persona pregunte por su trabajo y elija si quiere reintentarlo'
      ],
      answer: 2,
      explain: 'Es una decisión de producto, y está en una línea de <code>sweep.lua</code>. Lo que nunca llegó a generarse (cola, abandono, espera vencida) sí se devuelve entero.'
    },
    {
      id: 'una-vez',
      type: 'single',
      prompt: 'El worker sale de una pausa larga y quiere liquidar una reserva que el barrido ya cerró. ¿Qué lo impide?',
      options: [
        'El lock: <code>settle.lua</code> exige que el owner siga teniendo <code>lock:gen</code> y si no, falla',
        'El <code>ZREM</code> sobre las reservas: devuelve 1 solo al primero que saca el id',
        'El estado del trabajo en Java: el worker lo consulta antes y, si dice <code>failed</code>, no llama',
        'El vencimiento de una hora del hash del trabajo, que ya no existe cuando el worker vuelve'
      ],
      answer: 1,
      explain: 'La compuerta está dentro del mismo script que mueve el saldo. Consultar antes desde Java deja una ventana entre la consulta y la escritura.'
    },
    {
      id: 'turno',
      type: 'single',
      prompt: '<code>take</code> se ejecutó en Redis pero la respuesta se perdió. ¿Qué pasa en el siguiente intento del mismo worker?',
      options: [
        'Recibe una lista vacía hasta que vence el lease, y el barrido cierra el trabajo sin devolver',
        'Toma el siguiente de la cola, y el anterior queda marcado como <code>running</code> para siempre',
        'Redis deshace el primer <code>take</code> al notar que el cliente cerró la conexión antes de leer',
        'El script ve que el lock es suyo y le devuelve el mismo trabajo, con el plazo renovado'
      ],
      answer: 3,
      explain: 'Por eso el owner identifica a un solo hilo. Redis no deshace un script ya ejecutado.'
    },
    {
      id: 'retry',
      type: 'single',
      prompt: 'A una persona le quedan 100 unidades y su petición cuesta 281. La recarga es de 10 por segundo. ¿Qué contesta la api?',
      options: [
        '429 con <code>Retry-After: 19</code>, que es lo que tarda en juntar las 181 que le faltan',
        '429 con <code>Retry-After: 29</code>, que es lo que tarda en juntar el costo completo de la petición',
        '413, porque la petición es más cara que el saldo que la persona tiene disponible ahora',
        '503 con <code>Retry-After: 5</code>, porque el sistema no puede atenderla en este momento'
      ],
      answer: 0,
      explain: 'El techo de 181 entre 10 es 19. El 413 es para lo que no cabe ni con el balde lleno: esperar no lo arreglaría.'
    },
    {
      id: 'redis-caido',
      type: 'single',
      prompt: 'Recibes un 503 porque Redis no contestó a tiempo. ¿Qué puedes afirmar sobre tu petición?',
      options: [
        'Que no se ejecutó: un 503 significa que el servidor rechazó la petición antes de tocar datos',
        'Que se ejecutó a medias: puede haber descontado el saldo sin haber puesto el trabajo en la cola',
        'Que no se sabe: el comando pudo quedar en el socket y ejecutarse entero al volver Redis',
        'Que Redis la descarta al reanudar, porque el plazo del cliente viaja junto con el comando'
      ],
      answer: 2,
      explain: 'Un timeout no informa el resultado. A medias no puede quedar, porque el script es atómico; pero sí puede ejecutarse tarde.'
    },
    {
      id: 'router',
      type: 'single',
      prompt: 'El router decide por el largo estimado del prompt. ¿Cuál es su punto débil?',
      options: [
        'Tiene que llamar al modelo chico para estimar, y eso ocupa la CPU antes de cada respuesta',
        'Un prompt corto pero difícil va al modelo chico, que puede contestar mal',
        'Cambiar de modelo obliga a vaciar la cola, porque Ollama solo puede tener uno cargado',
        'Los dos modelos cobran lo mismo por token, así que no hay motivo para preferir el chico'
      ],
      answer: 1,
      explain: 'El largo no mide la dificultad. A cambio, la decisión es gratis y predecible. El mediano pesa 3 y el chico 1.'
    }
  ]
});
