/* ML06: decisiones guiadas y "predice la salida" de Personas que quizás conozcas. */
SD.defineExercise('ml06-neo4j', {
  title: 'las decisiones de un recomendador de personas',
  scenario: '<p>Una red social quiere sugerir personas que quizás conozcas sobre su grafo de amistades. Ocho decisiones de esta guía.</p>',
  steps: [
    { id: 'medida', type: 'single',
      prompt: 'Dos candidatos tienen tres amigos en común con Ana. Los del primero conocen a miles de personas; los del segundo, a una decena. ¿Qué medida sube al segundo?',
      options: [
        'Adamic-Adar, porque cada amigo en común aporta menos cuanto mayor es su grado',
        'Vecinos comunes, porque contar tres amigos ya descuenta a los que son populares',
        'El grado del candidato, porque una cuenta muy conectada es más probable que sea conocida',
        'Ninguna de tres puntos puede separarlos, porque el grado de un intermediario no cuenta'
      ],
      answer: 0,
      explain: 'Vecinos comunes les da 3 a los dos. Adamic-Adar suma 1 / ln(grado) de cada intermediario, así que los amigos de pocas amistades pesan más. Ver <a href="#ae-medidas">Tres medidas</a>.' },
    { id: 'tope', type: 'single',
      prompt: 'Una persona tiene un amigo con un millón de seguidores. ¿Qué haces con el segundo salto?',
      options: [
        'Leer sus amistades completas y guardar el resultado en caché para la próxima petición',
        'Leer como mucho un número fijo de amistades de cada amigo y aceptar perder candidatos',
        'Excluir a la persona de las sugerencias mientras siga a una cuenta tan grande como esa',
        'Ordenar sus amistades por grado en cada petición y quedarte con las más conectadas'
      ],
      answer: 1,
      explain: 'El trabajo queda acotado por amigo, y lo que se pierde son candidatos cuya única relación es una cuenta masiva. Ordenar en la petición obligaría a leer todo. Ver <a href="#ae-tope">El segundo salto</a>.' },
    { id: 'ppr', type: 'single',
      prompt: '¿Qué aporta PageRank personalizado frente a las tres medidas de dos saltos?',
      options: [
        'Devuelve el mismo orden que Adamic-Adar, pero lo calcula sin proyectar el grafo',
        'Aplica solo los filtros de privacidad durante la caminata, sin una etapa aparte',
        'Puede puntuar a personas que están a tres o más saltos y no comparten ningún amigo',
        'Usa las aristas escondidas para corregir el orden, y así mejora la evaluación'
      ],
      answer: 2,
      explain: 'La caminata llega a cualquier nodo conectado. Las medidas locales dan cero a quien no comparte amigos. Ver <a href="#ae-ppr">La caminata aleatoria</a>.' },
    { id: 'ocultas', type: 'single',
      prompt: 'Para evaluar, escondes el 10&#8239;% de las aristas. ¿Dónde tienen que faltar?',
      options: [
        'Solo en la lista final, para que no se cuenten dos veces los aciertos del método',
        'En las consultas Cypher, aunque la proyección de GDS las conserve para los pesos',
        'En la proyección de GDS, aunque las consultas Cypher las sigan recorriendo igual',
        'En todo lo que el método puede leer: consultas Cypher, proyecciones de GDS y listas de Redis'
      ],
      answer: 3,
      explain: 'Si una sola fuente las ve, el método conoce la respuesta del examen. Es la falla 2. Ver <a href="#paso-carga">paso 2</a>.' },
    { id: 'redis', type: 'single',
      prompt: '¿Cuándo tiene sentido resolver amigos de amigos con listas en Redis en lugar de una base de grafos?',
      options: [
        'Cuando las consultas son siempre de dos saltos y caben en pocas idas y vueltas',
        'Cuando necesitas recorridos de largo variable, porque Redis sigue punteros entre claves',
        'Cuando el grafo cambia mucho, porque las listas se actualizan solas con la base',
        'Cuando quieres PageRank, porque los conjuntos de Redis ya vienen ordenados por peso'
      ],
      answer: 0,
      explain: 'Con un patrón de acceso fijo, las listas bastan y el código hace los saltos. Para recorridos abiertos o algoritmos de grafo necesitas otra cosa. Ver <a href="#paso-redis">paso 5</a>.' },
    { id: 'filtro', type: 'single',
      prompt: '¿Dónde van los bloqueos y los rechazos en este diseño?',
      options: [
        'Como una señal más del puntaje, con un peso negativo grande que los hunda al final',
        'En una etapa posterior al puntaje, que quita al candidato sin mirar cuánto vale',
        'En el entrenamiento del modelo, para que aprenda por sí solo a no sugerirlos',
        'En el cliente, que recibe la lista completa y oculta lo que no quiere mostrar'
      ],
      answer: 1,
      explain: 'Una regla de privacidad no es una preferencia: ningún puntaje puede comprarla, y el dato no debe salir del servidor. Ver <a href="#ae-privacidad">Lo que no se puede mostrar</a>.' },
    { id: 'direccion', type: 'single',
      prompt: 'Ana bloquea a Luis. ¿Qué escribes?',
      options: [
        'Solo que Ana bloqueó a Luis, porque Luis no pidió dejar de ver a nadie de la red',
        'La amistad entre los dos como inexistente, para que Neo4j no la vuelva a recorrer',
        'Las dos direcciones en una sola transacción, para que ninguno vea al otro',
        'Un aviso a Luis, para que su propia aplicación filtre a Ana de sus sugerencias'
      ],
      answer: 2,
      explain: 'Con una sola dirección, Luis recibe a Ana como sugerencia. Es la falla 3. Ver <a href="#paso-reglas">paso 6</a>.' },
    { id: 'linea-base', type: 'single',
      prompt: 'Un método nuevo tiene recall@10 mayor que "lo popular", pero el intervalo de la diferencia pareada cruza el cero. ¿Qué concluyes?',
      options: [
        'Que el método gana, porque la media es mayor y el intervalo solo describe el ruido',
        'Que lo popular es mejor, porque el intervalo incluye valores negativos posibles',
        'Que la evaluación está mal, porque una diferencia pareada no debería tocar el cero',
        'Que con esta muestra no puedes afirmar que sea mejor, y conviene medir a más gente'
      ],
      answer: 3,
      explain: 'Un intervalo que incluye el cero no distingue los dos métodos. Ver <a href="#comprueba-informe">el informe</a>.' }
  ]
});

SD.defineExercise('ml06-p-datos', { kind: 'predict', title: 'el corte de examen', scenario: '<p><code>OCULTAS = 0.10</code> y el grafo de Facebook tiene 88 234 amistades.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Cuántas aristas se apartan?', options: ['4 039', '8 823', '79 411', '88 234'], fixed: true, answer: 1,
    explain: '88 234 × 0.10 = 8 823.4, redondeado. Quedan 79 411 visibles.' }] });

SD.defineExercise('ml06-p-carga', { kind: 'predict', title: 'una consulta sin flecha', scenario: '<p>La base tiene 277 411 relaciones <code>AMIGO</code>. Corres <code>MATCH ()-[r:AMIGO]-() RETURN count(r)</code>.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Qué número sale?', options: ['138 705', '277 411', '554 822', '308 234'], fixed: true, answer: 2,
    explain: 'Sin flecha, cada relación se encuentra una vez desde cada extremo: 277 411 × 2.' }] });

SD.defineExercise('ml06-p-cypher', { kind: 'predict', title: 'el desempate', scenario: '<p>Ejecutas <code>medidas.ordenar({7: 1.0, 5: 1.0, 6: 2.0}, 2)</code>.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Qué lista sale?', options: ['[6, 7]', '[6, 5]', '[5, 7]', '[7, 5]'], fixed: true, answer: 1,
    explain: 'Primero el puntaje mayor (6). Entre 5 y 7, iguales, gana el id menor.' }] });

SD.defineExercise('ml06-p-evaluar', { kind: 'predict', title: 'un recall a mano', scenario: '<p>Las aristas escondidas de una persona van a {2, 4, 9} y su lista es [1, 2, 4].</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Cuánto vale <code>metricas.recall</code>?', options: ['0.3', '0.5', '0.67', '1.0'], fixed: true, answer: 2,
    explain: 'Acertó 2 de las 3 escondidas. 0.3 sería la precisión en 10 si la lista tuviera diez lugares y tres aciertos.' }] });

SD.defineExercise('ml06-p-redis', { kind: 'predict', title: 'el tope en Redis', scenario: '<p>Un amigo tiene 30 amistades y corres <code>SRANDMEMBER amigos:&lt;id&gt; 200</code>.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Cuántos elementos devuelve?', options: ['0', '30', '170', '200'], fixed: true, answer: 1,
    explain: 'Con un número positivo, devuelve elementos distintos y como mucho el conjunto entero.' }] });

SD.defineExercise('ml06-p-reglas', { kind: 'predict', title: 'el cupo', scenario: '<p>Con cupo 2: <code>reservar(1, [10, 11, 12], 2)</code> y después <code>reservar(1, [12, 13, 10], 2)</code>.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Qué devuelve la segunda llamada?', options: ['[]', '[10]', '[12, 13]', '[12, 13, 10]'], fixed: true, answer: 1,
    explain: '10 ya se mostró y no vuelve a contar. 12 y 13 son nuevos y el cupo está lleno.' }] });

SD.defineExercise('ml06-p-api', { kind: 'predict', title: 'un parámetro fuera de rango', scenario: '<p>Con la API arriba pides <code>GET /v1/usuarios/1/sugerencias?k=25</code>.</p>', steps: [
  { id: 'n', type: 'single', prompt: '¿Qué código responde?', options: ['200', '404', '422', '500'], fixed: true, answer: 2,
    explain: '<code>k</code> está declarado entre 1 y 20: FastAPI responde 422 antes de entrar a la función.' }] });
