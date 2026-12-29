/* Decisiones guiadas de A20: un banco de inferencia en una CPU con Ollama y Spring AI. */
SD.defineExercise('a20-banco', {
  title: 'cuánto aguanta la máquina de la oficina',
  scenario: '<p>Te piden poner un asistente en un servidor sin GPU, con 16&#8239;GB de RAM. Tienes el banco de la guía: Ollama, una API que mide cada generación y los modelos Qwen2.5 de 0.5B y 1.5B en q4_K_M y q8_0. Decide cómo se mide y qué se protege.</p>',
  steps: [
    {
      id: 'relojes',
      type: 'single',
      prompt: 'Una petición muestra <code>ttftMs</code> muy por encima de <code>cargaMs</code> más <code>prefillMs</code>. ¿Qué explica mejor esa diferencia?',
      options: [
        'El tiempo de decode de toda la respuesta, que se suma antes de entregar el primer trozo',
        'La espera antes de que el motor la atendiera: había otra petición ocupando el hueco',
        'La serialización del JSON de la respuesta, que en prompts largos tarda varios segundos',
        'El caché de prefijo, que obliga a releer el prompt una segunda vez antes de escribir'
      ],
      answer: 1,
      explain: 'El reloj de la API incluye la fila; las duraciones de Ollama, no. Vuelve al paso 2.'
    },
    {
      id: 'cache',
      type: 'single',
      prompt: 'Quieres medir cómo crece el prefill con el largo del prompt. ¿Dónde pones el identificador único que evita el caché?',
      options: [
        'Al principio del mensaje de sistema, antes de cualquier otro texto del prompt',
        'Al final del mensaje del usuario, para no alterar el comienzo del texto medido',
        'En una cabecera HTTP propia de la petición, que el motor incluye en su clave',
        'En el nombre del modelo, creando una etiqueta distinta para cada medición'
      ],
      answer: 0,
      explain: 'El caché reusa lo que coincide desde el primer token. Solo un cambio al principio lo invalida entero. Vuelve al paso 7.'
    },
    {
      id: 'plazo',
      type: 'single',
      prompt: 'El motor escribe lento: un token cada dos segundos. ¿Qué plazo corta de forma confiable una respuesta de 512 tokens?',
      options: [
        'Un timeout de lectura de 30 segundos entre un trozo del stream y el siguiente',
        'El <code>keep_alive</code> del modelo, que lo descarga cuando pasa el tiempo fijado',
        'Un deadline sobre la generación entera que, al vencer, cancela la suscripción',
        'Un timeout de conexión de 5 segundos al abrir la petición contra el motor'
      ],
      answer: 2,
      explain: 'Entre trozos nunca pasan 30 segundos, así que ese timeout no dispara. Vuelve al paso 3.'
    },
    {
      id: 'memoria',
      type: 'single',
      prompt: 'El modelo de 1.5B reserva unos 117&#8239;MB de KV cache por hueco con 4&#8239;096 tokens. Pasas <code>OLLAMA_NUM_PARALLEL</code> de 1 a 4. ¿Qué memoria cambia?',
      options: [
        'Los pesos se copian cuatro veces y el KV cache se sigue compartiendo entre todos',
        'No cambia nada: los huecos se turnan el mismo KV cache y el mismo contexto',
        'El KV cache se reparte en cuatro, así que cada petición tiene menos contexto y nada crece',
        'Los pesos se cargan una vez; el KV cache pasa a unos 470&#8239;MB, uno por hueco'
      ],
      answer: 3,
      explain: 'La memoria del contexto crece con paralelismo por contexto. Vuelve al paso 8.'
    },
    {
      id: 'cola',
      type: 'single',
      prompt: 'Cien personas piden a la vez el modelo que ya está cargado. ¿Qué limita cuántas esperan?',
      options: [
        '<code>OLLAMA_MAX_QUEUE</code>: a partir de 512 peticiones en espera, todas las demás reciben 503',
        'Tu aplicación: esa espera no pasa por la cola de Ollama, así que necesitas un límite propio',
        'El <code>keep_alive</code>: las que no entran antes de que venza se descartan solas',
        'El <code>mem_limit</code> del contenedor, que rechaza conexiones cuando se acerca al tope'
      ],
      answer: 1,
      explain: 'La cola con tope es la de peticiones que esperan que se les asigne un modelo. Con el modelo cargado, esperan un hueco sin ese límite. Vuelve a las fallas provocadas.'
    },
    {
      id: 'media',
      type: 'single',
      prompt: 'En una corrida de 20, una generación incluyó la carga en frío y las demás no. ¿Qué número resume mejor el caso normal?',
      options: [
        'La media de <code>totalMs</code>, porque usa las veinte mediciones y no descarta ninguna',
        'El máximo de <code>totalMs</code>, porque cubre el peor caso que verá una persona',
        'El p50, y aparte la carga en frío medida como un experimento propio',
        'La suma de todas las duraciones dividida por los tokens pedidos como tope'
      ],
      answer: 2,
      explain: 'Un valor extremo arrastra la media y apenas mueve la mediana. El arranque en frío es real, pero se mide aparte. Vuelve al paso 6.'
    },
    {
      id: 'cuantizacion',
      type: 'single',
      prompt: 'El q4_K_M de 1.5B pesa unos 990&#8239;MB y el q8_0 unos 1&#8239;650&#8239;MB. ¿Qué decides antes de elegir uno para el servidor?',
      options: [
        'Medir velocidad en tu máquina y evaluar la calidad con tus propias preguntas',
        'Quedarte con q8_0, porque más bits garantizan respuestas correctas en español',
        'Quedarte con q4_K_M, porque ocupar menos siempre duplica los tokens por segundo',
        'Elegir por el nombre: K_M indica que el modelo conserva la precisión completa'
      ],
      answer: 0,
      explain: 'El tamaño se calcula, la velocidad se mide y la calidad se evalúa aparte (M14). El banco no mide calidad.'
    },
    {
      id: 'semaforo',
      type: 'single',
      prompt: 'En la versión con hilos, alguien mueve <code>release()</code> fuera del <code>finally</code>. ¿Qué pasa cuando el motor empieza a fallar?',
      options: [
        'Las tareas que fallan liberan el permiso solas cuando termina su hilo virtual',
        'El semáforo lanza una excepción en el siguiente <code>acquire()</code> y corta la corrida',
        'Cada fallo se queda con un permiso, y las tareas que esperan dejan de avanzar',
        'Las generaciones siguientes van todas a la vez, sin ningún límite de concurrencia'
      ],
      answer: 2,
      explain: 'Un permiso no tiene dueño y nadie lo devuelve por ti. Con el plazo global, la corrida termina con tareas canceladas. Vuelve a la versión con hilos.'
    }
  ],
  solution: '<ul><li>Mide con dos relojes y lee la diferencia como fila.</li><li>Evita el caché de prefijo al principio del prompt, y mídelo aparte.</li><li>Plazo sobre toda la generación, con cancelación.</li><li>Memoria: pesos una vez, KV cache por hueco.</li><li>El límite de concurrencia lo pone tu aplicación.</li><li>Reporta percentiles y el arranque en frío por separado.</li><li>Elige la cuantización midiendo y evaluando.</li></ul>'
});
