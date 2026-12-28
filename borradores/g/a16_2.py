"""El paso a paso."""
from a16_base import *


def h3(a, ident, titulo, intro):
    a(f'<h3 id="{ident}">{titulo}</h3>\n<p>{intro}</p>\n')


def parte():
    o = []
    a = o.append
    a('<h2 id="paso-a-paso">Paso a paso</h2>\n')

    # ---------------- 1. tablas
    h3(a, 'paso-tabla', 'Paso 1. La tabla, los acentos y dos índices',
       'La tabla <code>recetas</code> guarda, además de los datos, dos columnas que la base calcula sola: un <code>tsvector</code> con las palabras reducidas a su raíz y el título en minúsculas y sin acentos. Cada una tiene su índice.')

    def gin(f):
        p = [lib.text(20, 20, 'La fila', 'dg-group'),
             caja(20, 30, 204, 66, 'receta 7', ['"Sopa de limón"', 'ingredientes: limones, caldo'], 'db'),
             flecha(f, 'M226 63 H300', 'to_tsvector', 263, 55),
             caja(304, 30, 200, 66, 'busqueda (tsvector)', ["'caldo':5B 'limon':3A,4B", "'sop':1A"], 'service'),
             lib.text(554, 20, 'El índice GIN', 'dg-group')]
        for i, (t, ids) in enumerate([('caldo', '7, 31, 80'), ('limon', '7, 12'), ('sop', '7, 44, 51')]):
            y = 30 + i * 40
            p += [f'<rect class="dg-box" x="554" y="{y}" width="80" height="30" rx="6"/>',
                  lib.text(594, y + 20, t, 'dg-label', 'middle'),
                  f'<rect class="dg-layer" style="--c: var(--l-db)" x="650" y="{y}" width="100" height="30" rx="6"/>',
                  lib.text(700, y + 20, ids, 'dg-tiny', 'middle'),
                  flecha(f, f'M636 {y + 15} H647')]
        p.append(flecha(f, 'M506 63 H550', 'indexa', 528, 55))
        p.append(lib.text(20, 172, 'Los lexemas llevan posición y peso: A título, B ingredientes, C pasos. El diagrama es un ejemplo de la forma, no la salida de tu base.', 'dg-small'))
        return p
    a(fig(dibujo(184, 'Un tsvector y su índice GIN', 'Una receta se convierte en un tsvector de lexemas con posición y peso. El índice GIN guarda, para cada lexema, la lista de recetas que lo contienen.', gin),
          f'El GIN es un índice invertido: de palabra a filas. Los tipos de índice están en <a href="../modules/m05-bases-de-datos.html#indices-tipos">M05</a>.'))

    def trg(f):
        p = [lib.text(20, 20, 'Trigramas: trozos de 3 caracteres (· es el espacio de relleno)', 'dg-group')]
        for fila, (pal, trs, y) in enumerate([
                ('zanahoria', ['··z', '·za', 'zan', 'ana', 'nah', 'aho', 'hor', 'ori', 'ria', 'ia·'], 40),
                ('zanahorria', ['··z', '·za', 'zan', 'ana', 'nah', 'aho', 'hor', 'orr', 'rri', 'ria', 'ia·'], 90)]):
            p.append(lib.text(20, y + 20, pal, 'dg-label'))
            for i, t in enumerate(trs):
                x = 130 + i * 56
                comun = not (t in ('ori', 'orr', 'rri'))
                p.append(f'<rect class="{"dg-ok" if comun else "dg-warnbox"}" x="{x}" y="{y}" width="50" height="30" rx="6"/>')
                p.append(lib.text(x + 25, y + 20, t, 'dg-tiny', 'middle'))
        p.append(lib.text(20, 150, 'En común: 9. Distintos en total: 10 + 11 − 9 = 12. Similitud: 9 / 12 = 0.75, por encima del umbral 0.6.', 'dg-small'))
        return p
    a(fig(dibujo(164, 'Trigramas de una errata', 'La palabra zanahoria tiene 10 trigramas y zanahorria tiene 11. Comparten 9, así que la similitud es 9 dividido 12, o sea 0.75.', trg),
          f'Así encuentra <code>pg_trgm</code> una errata: no compara palabras, cuenta trozos en común. El umbral por defecto de <code>word_similarity</code> es 0.6 {DOC}.'))

    a(archivo('src/main/resources/db/migration/V1__recetas.sql', 'sql'))
    a(porque(
        f'Una configuración de texto propia, <code>es_recetas</code>, que pasa cada palabra por <code>unaccent</code> y después por el stemmer español {DOC}. Las columnas son generadas: nadie puede guardar una receta y olvidarse de actualizarlas. Los índices son parciales, sin las borradas.',
        'Calcular <code>to_tsvector</code> en cada consulta: sin índice, lee la tabla entera. Un trigger que rellene la columna: la columna generada hace lo mismo con menos código. <code>unaccent</code> directo en la columna generada: no es <code>IMMUTABLE</code> y PostgreSQL lo rechaza.',
        'El stemmer español usa los acentos para reconocer algunos sufijos, y al quitarlos antes, algunas palabras pueden quedar con otra raíz. Compruébalo con las palabras de tu dominio con <code>SELECT to_tsvector(\'es_recetas\', \'canciones canción\')</code>. Y si cambias la configuración de texto, las columnas ya guardadas no se recalculan solas.'))

    # ---------------- 2. API
    h3(a, 'paso-api', 'Paso 2. La API de recetas',
       'Escribir es SQL normal. No hay ni una línea de Elasticsearch en este paso, a propósito.')
    a(java('RecetasApplication'))
    a(java('receta/RecetaNueva'))
    a(java('receta/Receta'))
    a(java('receta/Recetas'))
    a(java('receta/RecetaController'))
    a(java('web/FiltroAdmin'))
    a(java('web/Errores'))

    def capas(f):
        return [caja(20, 30, 160, 66, 'controlador', ['valida la entrada'], 'edge'),
                flecha(f, 'M182 63 H226'),
                caja(230, 30, 160, 66, 'Recetas', ['SQL y nada más'], 'service'),
                flecha(f, 'M392 63 H436'),
                caja(440, 30, 150, 66, 'recetas', ['trigger: version+1'], 'db'),
                flecha(f, 'M592 63 H636', 'trigger', 614, 55),
                caja(640, 30, 110, 66, 'outbox', ['un evento'], 'queue'),
                lib.text(20, 124, 'Una sola transacción de PostgreSQL cubre la fila, su versión y su evento.', 'dg-small')]
    a(fig(dibujo(136, 'El camino de una escritura', 'El controlador valida y llama al repositorio, que hace un INSERT o UPDATE. Un trigger sube la versión y otro escribe un evento en la outbox, en la misma transacción.', capas),
          'Los triggers de la versión y del evento llegan en el paso 4, en su migración.'))
    a(porque(
        '<code>JdbcClient</code> con SQL a la vista y un rol sin <code>DELETE</code> sobre <code>recetas</code>. Borrar es marcar, porque el índice tiene que enterarse del borrado con una versión.',
        'JPA: con columnas generadas, versiones puestas por triggers y <code>tsvector</code>, habría que pelear contra el mapeo. Borrado físico: la fila desaparece y ya no hay versión que mandar.',
        'El <code>PUT</code> reemplaza sin preguntar qué versión leyó el cliente: dos ediciones a la vez se pisan y gana la última. Para rechazar la segunda hace falta un <dfn data-term="lock-optimista">bloqueo optimista</dfn> con la versión en la petición (queda como ejercicio).'))

    # ---------------- 3. búsqueda PG
    h3(a, 'paso-pg', 'Paso 3. Buscar con PostgreSQL, y saber hasta dónde alcanza',
       'Antes de sumar otro sistema, exprime el que ya tienes. Una consulta junta la búsqueda por palabras (índice GIN) y la tolerancia a erratas (trigramas).')
    a(java('busqueda/Filtros'))
    a(java('busqueda/Acierto'))
    a(java('busqueda/Respuesta'))
    a(java('busqueda/BuscadorPostgres'))

    def consulta(f):
        return [caja(20, 20, 150, 52, 'q = "limon asado"', [], 'client'),
                flecha(f, 'M172 46 H216'),
                caja(220, 14, 220, 66, 'websearch_to_tsquery', ["'limon' & 'asad'"], 'service'),
                caja(220, 100, 220, 66, 'lower(f_unaccent(q))', ['para los trigramas'], 'service'),
                flecha(f, 'M95 74 V133 H216'),
                flecha(f, 'M442 46 H486', 'GIN', 464, 38),
                flecha(f, 'M442 133 H486', 'trgm', 464, 125),
                caja(490, 20, 120, 52, 'por palabras', [], 'db'),
                caja(490, 108, 120, 52, 'por parecido', [], 'db'),
                flecha(f, 'M612 46 L646 80'), flecha(f, 'M612 133 L646 100'),
                caja(650, 56, 100, 66, 'OR', ['ranking', 'y límite'], 'service')]
    a(fig(dibujo(180, 'La consulta de PostgreSQL', 'El texto buscado se convierte en una tsquery para el índice GIN y en texto plano para los trigramas. Las filas que cumplen cualquiera de las dos se ordenan por la suma de ts_rank_cd y la similitud.', consulta),
          'Dos caminos hacia las mismas filas. El puntaje suma el orden por palabras y el parecido del título.'))
    a('<p>Qué da PostgreSQL y qué no:</p>\n')
    a(tabla(['Necesidad', 'PostgreSQL', 'Elasticsearch'], [
        ('Raíces y acentos', 'Sí, con la configuración propia.', 'Sí, con el analizador (paso 5).'),
        ('Erratas', 'Sí, con <code>pg_trgm</code> y en columnas que indexes aparte; aquí, el título.', 'Sí, con <code>fuzziness</code> sobre cualquier campo de texto.'),
        ('Ranking', f'<code>ts_rank_cd</code>, que no usa estadísticas de toda la colección {DOC}.', f'BM25, que pesa más las palabras raras {DOC}.'),
        ('Coste del ranking', f'Tiene que leer el <code>tsvector</code> de cada fila que coincide {DOC}.', 'Se reparte entre shards y nodos.'),
        ('Sinónimos y analizadores por idioma', 'Con diccionarios en el servidor de la base.', 'En la definición del índice.'),
        ('Copia que mantener', 'Ninguna.', 'Sí: outbox, relay y reindexado.'),
    ]))
    a(porque(
        '<code>websearch_to_tsquery</code> entiende comillas y <code>-palabra</code> como un buscador web y no falla con texto raro. La consulta de trigramas usa <code>&lt;%</code>, que sí aprovecha el índice; una llamada a <code>word_similarity()</code> en el <code>WHERE</code> no.',
        '<code>to_tsquery</code>, que lanza un error de sintaxis con la entrada de un usuario. <code>ILIKE \'%q%\'</code> como búsqueda principal: no entiende raíces y ordena al azar.',
        'Una búsqueda de una palabra muy común coincide con miles de filas y ordenarlas todas cuesta. Míralo con <code>EXPLAIN (ANALYZE, BUFFERS)</code> después de sembrar (<a href="../modules/m05-bases-de-datos.html#indices-explain">M05</a>). Y con un prefijo de una sola letra, los trigramas no filtran casi nada; por eso <code>/sugerir</code> pide dos.'))

    # ---------------- 4. outbox
    h3(a, 'paso-outbox', 'Paso 4. La receta y su evento, en un commit',
       'El problema de la <b>doble escritura</b>: guardar en la base e indexar son dos operaciones en dos sistemas. La <dfn data-term="outbox">outbox</dfn> anota la intención de indexar en la misma transacción que el dato (<a href="../modules/m07-mensajeria.html#outbox">M07</a>).')
    a(fig(secuencia('Doble escritura contra outbox', 'Sin outbox, la api guarda en la base y muere antes de indexar: la receta nunca aparece en la búsqueda. Con outbox, el evento queda guardado junto a la receta y el relay lo envía después.',
                    [('api', 'api'), ('pg', 'PostgreSQL'), ('rel', 'relay'), ('es', 'Elasticsearch')],
                    [('api', 'pg', 'INSERT receta + evento', 'req'),
                     ('pg', 'api', 'COMMIT', 'res'),
                     ('cut', 'la api puede morir aquí: el evento sigue'),
                     ('rel', 'pg', 'lee pendientes', 'req'),
                     ('rel', 'es', 'bulk (versión)', 'req'),
                     ('es', 'rel', 'ok', 'res'),
                     ('rel', 'pg', 'DELETE evento', 'req')]),
          'El evento solo se borra cuando Elasticsearch confirmó. Si algo falla antes, se envía otra vez.'))

    def esquema(f):
        return [caja(20, 20, 220, 134, 'outbox_busqueda', ['id', 'receta_id', 'intentos, proximo, error', '(sin el contenido)'], 'queue'),
                caja(275, 20, 220, 134, 'recetas', ['id', 'version (trigger)', 'borrada', 'el contenido actual'], 'db'),
                caja(530, 20, 220, 134, 'destinos_indice', ['nombre', 'listo', 'uno normalmente;', 'dos al reindexar'], 'db'),
                flecha(f, 'M242 87 H272')]
    a(fig(dibujo(170, 'Las tres tablas', 'La outbox guarda qué receta cambió, los intentos y el próximo reintento. La tabla de recetas guarda el contenido y la versión. destinos_indice dice a qué índices escribir.', esquema),
          'La outbox guarda <b>qué</b> cambió, no el contenido: el relay lee el estado actual al enviarlo.'))
    a(archivo('src/main/resources/db/migration/V2__outbox.sql', 'sql'))
    a(porque(
        'Los triggers ponen la versión y encolan el evento. Un script de carga, un <code>UPDATE</code> a mano en <code>psql</code> o un endpoint nuevo quedan indexados sin acordarse de nada. El evento lleva solo el id: diez cambios seguidos de una receta se envían como su estado final.',
        'Encolar desde Java: basta un camino de escritura que lo olvide. Leer el WAL con CDC (Debezium): sin triggers ni tabla, pero es otro sistema que operar. Guardar el documento en el evento: obliga a aplicar los eventos en orden.',
        'Los triggers son código que no se ve al leer el Java. La outbox crece mientras Elasticsearch esté caído: vigila cuántos pendientes hay y desde cuándo. Y una actualización masiva de 20 000 filas encola 20 000 eventos.'))

    # ---------------- 5. índice
    h3(a, 'paso-indice', 'Paso 5. El índice y el analizador para español',
       'Un <b>analizador</b> convierte texto en los términos que se guardan y se buscan. El <b>mapping</b> dice qué campos hay y cómo se analiza cada uno.')

    def analizador(f):
        pasos = [('standard', 'corta en palabras', '"Los Limones asados"'),
                 ('lowercase', 'minúsculas', 'los · limones · asados'),
                 ('es_stop', 'quita "los"', 'limones · asados'),
                 ('es_stem', 'raíz ligera', 'limon · asad'),
                 ('asciifolding', 'quita acentos', 'limon · asad')]
        p = []
        for i, (n, d, s) in enumerate(pasos):
            x = 20 + i * 148
            p.append(caja(x, 20, 136, 62, n, [d], 'service'))
            p.append(lib.text(x + 68, 106, s, 'dg-tiny', 'middle'))
            if i < 4:
                p.append(flecha(f, f'M{x + 138} 51 H{x + 146}'))
        p.append(lib.text(20, 132, 'La salida de cada etapa es un ejemplo; compruébala con la API _analyze.', 'dg-small'))
        return p
    a(fig(dibujo(146, 'El analizador es_receta', 'El texto pasa por el tokenizador standard, minúsculas, palabras vacías en español, stemmer ligero y asciifolding.', analizador),
          'El orden importa: las palabras vacías se quitan antes de tocar los acentos, porque la lista las trae acentuadas.'))
    a(archivo('src/main/resources/es/recetas-v1.json', 'json'))
    a(codigo('shell', '''
# Después del paso 8, pregúntale al índice cómo analiza un texto:
. scripts/lib.sh
curl -sS -u "elastic:$ELASTIC_PASSWORD" -H 'Content-Type: application/json' \\
  localhost:9201/recetas-v1/_analyze -d '{"analyzer":"es_receta","text":"Los Limones asados"}\''''))
    a(java('indice/Documento'))
    a(java('indice/Administrador'))
    a(porque(
        f'<code>light_spanish</code>, un stemmer poco agresivo, y <code>dynamic: strict</code>: un campo que nadie declaró es un error, no un campo nuevo adivinado {DOC}. El subcampo <code>titulo.auto</code> es de tipo <code>search_as_you_type</code>, sin stemmer, para completar lo que se escribe.',
        'El analizador <code>spanish</code> incluido: no quita acentos, y no puedes insertarle piezas. Un mapping dinámico: el primer documento decide los tipos para siempre.',
        'Un stemmer junta palabras que no querías juntar y separa otras que sí. Prueba tu vocabulario con <code>_analyze</code> antes de cargar millones de documentos, porque cambiarlo obliga a reindexar.'))

    # ---------------- 6. relay
    h3(a, 'paso-relay', 'Paso 6. El relay: repetir sin dañar',
       'El relay toma un lote de la outbox, lee el estado actual de esas recetas y las manda con un solo <code>bulk</code>. La entrega es <dfn data-term="at-least-once">al menos una vez</dfn>, así que repetir tiene que ser inofensivo.')

    def lote(f):
        return [caja(20, 20, 180, 80, '1. bloquear', ['lock compartido', 'FOR UPDATE', 'SKIP LOCKED'], 'db'),
                flecha(f, 'M202 60 H212'),
                caja(216, 20, 160, 80, '2. leer', ['estado actual', 'de cada receta'], 'service'),
                flecha(f, 'M378 60 H390'),
                caja(394, 20, 160, 80, '3. bulk', ['versión externa', 'a cada destino'], 'queue'),
                flecha(f, 'M556 60 H568'),
                caja(572, 20, 178, 80, '4. confirmar', ['DELETE de los ok', 'espera a los fallidos'], 'db'),
                f'<rect class="dg-frame" x="12" y="10" width="746" height="100" rx="12"/>',
                lib.text(20, 132, 'Todo en una transacción: si el proceso muere o el servidor no responde, hay rollback y nada se pierde.', 'dg-small')]
    a(fig(dibujo(144, 'Un lote del relay', 'En una transacción: bloquear eventos con SKIP LOCKED, leer las recetas, enviarlas con bulk y borrar los eventos confirmados.', lote),
          f'<dfn data-term="skip-locked">SKIP LOCKED</dfn> salta las filas que otro relay ya tiene {DOC}: dos réplicas se reparten el trabajo sin esperarse.'))
    a(fig(secuencia('Una versión vieja llega tarde', 'El relay B lee la versión 5 y la envía. El relay A, que había leído la versión 4 antes, la envía después. Elasticsearch responde 409 y conserva la 5.',
                    [('a', 'relay A'), ('pg', 'PostgreSQL'), ('b', 'relay B'), ('es', 'Elasticsearch')],
                    [('a', 'pg', 'lee: versión 4', 'req'),
                     ('b', 'pg', 'lee: versión 5', 'req'),
                     ('b', 'es', 'indexa v5', 'req'),
                     ('es', 'b', '200', 'res'),
                     ('a', 'es', 'indexa v4', 'req'),
                     ('es', 'a', '409 conflicto', 'fail'),
                     ('note', 'es', 'sigue la v5')]),
          f'Con <code>version_type=external</code> Elasticsearch solo acepta una versión mayor que la que tiene {DOC}. El 409 no es un error para el relay.'))

    def lapida(f):
        return [lib.text(20, 20, 'Borrar con DELETE', 'dg-group'),
                caja(20, 30, 130, 52, 'DELETE v6', [], 'service'), flecha(f, 'M152 56 H196'),
                caja(200, 30, 176, 52, 'recuerda v6', ['gc_deletes: 60 s'], 'cache'), flecha(f, 'M378 56 H436', 'después', 408, 48),
                caja(440, 30, 160, 52, 'llega la v5 vieja', [], 'service'), flecha(f, 'M602 56 H636'),
                caja(640, 30, 110, 52, 'resucita', [], cls='dg-bad'),
                lib.text(20, 114, 'Borrar con lápida', 'dg-group'),
                caja(20, 124, 130, 52, 'v6 borrada', ['borrada: true'], 'service'), flecha(f, 'M152 150 H196'),
                caja(200, 124, 190, 52, 'documento con v6', ['se queda'], 'db'), flecha(f, 'M392 150 H436'),
                caja(440, 124, 160, 52, 'llega la v5 vieja', [], 'service'), flecha(f, 'M602 150 H636'),
                caja(640, 124, 110, 52, '409', [], cls='dg-ok')]
    a(fig(dibujo(190, 'Borrado contra lápida', 'Un DELETE solo recuerda su versión unos 60 segundos; después una escritura vieja puede volver a crear el documento. Una lápida con borrada true conserva la versión y rechaza la escritura vieja.', lapida),
          f'El borrado real solo recuerda la versión durante <code>index.gc_deletes</code> {DOC}. La lápida no vence.'))
    a(java('indice/Indice'))
    a(java('indice/IndiceElastic'))
    a(java('indice/Destinos'))
    a(java('indice/Relay'))
    a(porque(
        'Dos clases de falla, tratadas distinto. Si el servidor no responde, rollback y sin gastar intentos: no es culpa del evento. Si rechaza un documento, ese evento espera 1, 2, 4… segundos y a los 8 intentos queda fuera, visible en <code>/admin/estado</code>, sin frenar al resto.',
        'Un consumidor de un broker: con un solo destino y un solo productor, la tabla alcanza. Marcar y liberar con una columna <code>tomado_hasta</code> para no tener la transacción abierta durante la llamada HTTP: es mejor con latencias altas, pero suma plazos y un estado más. <code>refresh=true</code> en cada bulk: hace visible al instante y castiga el indexado.',
        'La transacción está abierta mientras Elasticsearch responde y ocupa una conexión del pool; por eso el plazo de 3 s. No leas la outbox con un cursor "id mayor que el último visto": las transacciones no confirman en orden de id y podrías saltarte un evento para siempre.'))

    # ---------------- 7. búsqueda ES
    h3(a, 'paso-es', 'Paso 7. Buscar, completar y ajustar la relevancia',
       'Las consultas van escritas como JSON. El ranking combina el parecido con el texto (BM25, con más peso en el título) y las valoraciones.')

    def puntaje(f):
        return [caja(20, 20, 210, 80, 'texto (BM25)', ['titulo ^3', 'ingredientes ^2', 'pasos ^1'], 'service'),
                lib.text(250, 66, '×', 'dg-big', 'middle'),
                caja(270, 20, 230, 80, 'ln(2 + valoraciones)', ['0 valoraciones: ln 2 = 0.69', '48 valoraciones: ln 50 = 3.91'], 'db'),
                lib.text(520, 66, '=', 'dg-big', 'middle'),
                caja(540, 20, 210, 80, 'puntos', ['solo ordenan', 'dentro de esta consulta'], 'edge'),
                lib.text(20, 130, 'El logaritmo evita que una receta popular gane a una que habla exactamente de lo que buscas.', 'dg-small')]
    a(fig(dibujo(142, 'De qué está hecho el puntaje', 'El puntaje de texto BM25, con el título triplicado, se multiplica por el logaritmo natural de 2 más las valoraciones.', puntaje),
          f'<code>ln2p</code> suma 2 antes del logaritmo, así que una receta sin valoraciones no queda en cero {DOC}.'))

    def caida(f):
        return [caja(20, 50, 130, 52, 'motor=auto', [], 'client'), flecha(f, 'M152 76 H196'),
                caja(200, 50, 150, 52, 'Elasticsearch', [], 'db'),
                flecha(f, 'M352 66 L456 40', 'responde', 392, 40),
                flecha(f, 'M352 86 L456 118', 'red, plazo, 5xx, 429, 404', 420, 140),
                caja(460, 14, 130, 52, 'motor: es', [], cls='dg-ok'),
                caja(460, 96, 150, 52, 'PostgreSQL', [], 'db'), flecha(f, 'M612 122 H636'),
                caja(640, 96, 110, 52, 'degradado', ['true'], cls='dg-warnbox')]
    a(fig(dibujo(170, 'La caída a PostgreSQL', 'Si Elasticsearch responde, el resultado dice motor es. Si hay un error de red, plazo, 5xx, 429 o índice inexistente, responde PostgreSQL y dice degradado true.', caida),
          'Es <dfn data-term="graceful-degradation">degradación</dfn>: peor ranking es mejor que una página de error (<a href="../modules/m08-resiliencia.html">M08</a>).'))
    a(java('busqueda/BuscadorElastic'))
    a(java('busqueda/BusquedaController'))
    a(porque(
        f'<code>fuzziness: AUTO</code> no admite erratas en términos de 1 o 2 letras, admite una en los de 3 a 5 y dos en los de más de 5 {DOC}. Los filtros de dieta y tiempo van en <code>filter</code>: recortan sin cambiar el puntaje. El prefijo lo resuelve <code>bool_prefix</code> sobre <code>search_as_you_type</code>.',
        'Construir las consultas con los builders del cliente: el mismo resultado, más difícil de copiar a <code>curl</code>. Concatenar <code>q</code> dentro del JSON: inyección de consultas. Caer a PostgreSQL ante cualquier error: un 400 por una consulta mal armada quedaría escondido para siempre.',
        'La <code>fuzziness</code> actúa sobre el término ya reducido a raíz, así que a veces encuentra cosas sorprendentes. Cada petición degradada espera primero el plazo de Elasticsearch; si la caída es larga, un circuit breaker (A10) evita pagarlo cada vez.'))

    # ---------------- 8. levantar
    h3(a, 'paso-levantar', 'Paso 8. Levantar, sembrar y buscar',
       'La semilla inserta 20 000 recetas inventadas y siempre iguales. No hace falta ningún paso más para indexarlas: los triggers ya encolaron los eventos.')
    a(archivo('scripts/semilla.sql', 'sql'))
    a(archivo('scripts/lib.sh', 'shell'))
    a(archivo('scripts/buscar.sh', 'shell'))
    a(archivo('scripts/admin.sh', 'shell'))
    a('<p><code>./mvnw</code> es el Maven Wrapper. Créalo una vez en la carpeta del proyecto con <code>mvn wrapper:wrapper</code>, o usa tu <code>mvn</code> en su lugar en todos los comandos.</p>\n')
    a(codigo('shell', '''
chmod +x scripts/*.sh
./mvnw -q -DskipTests package
docker compose up -d --build
docker compose ps                        # los cuatro servicios, "healthy"
docker compose exec -T postgres psql -U app -d app < scripts/semilla.sql
scripts/admin.sh estado                  # repite: "pendientes" baja hasta 0
scripts/buscar.sh "zanahorria" es
scripts/buscar.sh "zanahorria" pg'''))
    a('<p>Las dos búsquedas tienen que devolver recetas de zanahoria. Anota cuáles salen primero en cada motor: no van a coincidir, y en las decisiones guiadas vas a ver por qué.</p>\n')
    a(porque(
        'Sembrar por SQL y no por la API: es rápido y prueba, de paso, que ningún camino de escritura se salta el indexado.',
        'Un script que llame 20 000 veces a <code>POST /recetas</code>. Cargar Elasticsearch directo: dejaría dos copias que nunca se compararon.',
        'Si <code>pendientes</code> no baja, mira <code>docker compose logs api</code>: casi siempre es la contraseña de <code>elastic</code> en <code>.env</code> cambiada después de crear el volumen. <code>docker compose down -v</code> borra los datos y empieza de cero.'))

    # ---------------- 9. reindexar
    h3(a, 'paso-reindexar', 'Paso 9. Cambiar el mapping sin cortar',
       'Quieres que "papa" encuentre "patata". Eso cambia el analizador, y los documentos ya indexados no se vuelven a analizar. Hace falta otro índice. El <b>alias</b> <code>recetas</code> es el nombre que usan las búsquedas, y moverlo es instantáneo.')

    def fases(f):
        fila = [('1. crear v2', 'vacío', 'alias: v1', 'escribe: v1'),
                ('2. agregar', 'lock exclusivo', 'alias: v1', 'escribe: v1, v2'),
                ('3. rellenar', 'desde PostgreSQL', 'alias: v1', 'escribe: v1, v2'),
                ('4. activar', 'un solo _aliases', 'alias: v2', 'escribe: v1, v2'),
                ('5. retirar', 'cuando confíes', 'alias: v2', 'escribe: v2')]
        p = []
        for i, (t, s, al, es) in enumerate(fila):
            x = 20 + i * 148
            p.append(caja(x, 20, 136, 62, t, [s], 'service'))
            p.append(f'<rect class="dg-box" x="{x}" y="94" width="136" height="50" rx="6"/>')
            p.append(lib.text(x + 68, 114, al, 'dg-tiny', 'middle'))
            p.append(lib.text(x + 68, 132, es, 'dg-tiny', 'middle'))
            if i < 4:
                p.append(flecha(f, f'M{x + 138} 51 H{x + 146}'))
        return p
    a(fig(dibujo(158, 'Las cinco fases del reindexado', 'Crear el índice nuevo, agregarlo como destino, rellenarlo, mover el alias y, más tarde, retirar el viejo. Las búsquedas leen el viejo hasta que se mueve el alias y las escrituras van a los dos desde la fase dos.', fases),
          'Volver atrás después de activar es activar el anterior: sigue recibiendo escrituras hasta que lo retiras.'))
    a(fig(secuencia('Por qué agregar el destino espera', 'Un lote del relay leyó la lista con solo v1. Agregar v2 pide el lock exclusivo y espera a que el lote termine. Después, todo lote ve los dos índices y el relleno lee datos ya confirmados.',
                    [('r', 'relay'), ('pg', 'PostgreSQL'), ('ad', 'admin'), ('es', 'Elasticsearch')],
                    [('r', 'pg', 'lock compartido; lista: v1', 'req'),
                     ('ad', 'pg', 'lock exclusivo (espera)', 'req'),
                     ('r', 'es', 'bulk a v1', 'req'),
                     ('r', 'pg', 'commit: suelta el lock', 'req'),
                     ('pg', 'ad', 'agrega v2', 'res'),
                     ('r', 'es', 'siguiente lote: v1 y v2', 'req'),
                     ('ad', 'es', 'relleno de v2', 'async')]),
          f'Los locks son de transacción (<code>pg_advisory_xact_lock</code>): se sueltan solos en el commit y funcionan detrás de PgBouncer en modo transaction {DOC}.'))

    def choque(f):
        return [caja(20, 20, 170, 66, 'relleno', ['lee la v3 de la 7'], 'service'),
                caja(20, 110, 170, 66, 'relay', ['envía la v4 de la 7'], 'service'),
                flecha(f, 'M192 53 L386 92', 'v3, llega después', 300, 56), flecha(f, 'M192 143 L386 108', 'v4, llega antes', 300, 148),
                caja(390, 66, 160, 66, 'recetas-v2', ['se queda la v4'], 'db'),
                flecha(f, 'M552 99 H596'),
                caja(600, 66, 150, 66, 'la v3: 409', ['ignorado'], cls='dg-ok')]
    a(fig(dibujo(190, 'El relleno y el relay a la vez', 'El relleno lee la versión 3 de una receta y el relay envía antes la versión 4. Elasticsearch rechaza la 3 con 409.', choque),
          'La misma versión externa del paso 6 resuelve la carrera del relleno. No hace falta frenar las escrituras.'))
    a(archivo('src/main/resources/es/recetas-v2.json', 'json', 'Ver recetas-v2.json completo'))
    a(java('admin/Relleno'))
    a(java('admin/RellenoSecuencial'))
    a(java('admin/Reindexador'))
    a(java('admin/AdminController'))
    a(codigo('shell', '''
scripts/buscar.sh "papa" es              # con v1: no aparecen las de "patata"
scripts/admin.sh construir recetas-v2 recetas-v2
scripts/admin.sh estado                  # dos destinos, los dos "listo": true
scripts/buscar.sh "papa" es              # todavía v1: el alias no se movió
scripts/admin.sh activar recetas-v2
scripts/buscar.sh "papa" es              # ahora sí
scripts/admin.sh activar recetas-v1      # volver atrás, y adelante otra vez
scripts/admin.sh activar recetas-v2
scripts/admin.sh retirar recetas-v1'''))
    a(porque(
        'El relleno lee de PostgreSQL, no del índice viejo, así que también corrige lo que el viejo tuviera mal. Si algo falla, se quita el destino y se borra el índice a medias. Los sinónimos se aplican al buscar (<code>search_analyzer</code>), no al indexar.',
        '<code>_reindex</code> de Elasticsearch: copia del índice viejo, sin pasar por la base, pero sigue necesitando algo que recoja lo que cambia mientras tanto. Mover el alias primero y rellenar después: las búsquedas verían un índice casi vacío.',
        'Mientras hay dos destinos, cada escritura cuesta doble, y el disco necesita sitio para los dos. Si el proceso muere a mitad del relleno, el destino queda con <code>listo: false</code>: retíralo y vuelve a construir. Si un índice rechaza un documento, el evento reintenta contra los dos.'))
    return ''.join(o)
