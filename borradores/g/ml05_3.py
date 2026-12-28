# ML05, parte 3: viaje, decisiones, cómo comprobar, limitaciones, repositorio, conectar y anexo.

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
add('<p>Una calificación de MovieLens, desde el zip hasta el orden que ve alguien por HTTP.</p>\n')
add(figure(seq('fml05x', 'El viaje de una calificación hasta un ranking servido',
               'Tu terminal corre reco features: lote.py lee la partición, DuckDB calcula las features point-in-time y se guardan en Parquet. '
               'Después reco entrenar: ranker.py lee las filas, entrena dos modelos y guarda la curva isotónica. '
               'Con la API arriba, curl pide el ranking del usuario 1; la API carga los datos la primera vez, llama a features.armar con una sola consulta, puntúa con el booster y responde.',
               [('t', 'terminal'), ('l', 'lote.py'), ('f', 'features.py'), ('r', 'ranker.py'), ('d', 'datos/'), ('a', 'api.py'), ('c', 'curl')],
               [('t', 'l', 'reco features', 'req'), ('l', 'd', 'lee train y test', 'req'), ('l', 'f', 'consultas y eventos', 'req'),
                ('f', 'l', '200 filas por consulta', 'res'), ('l', 'd', 'features/*.parquet', 'res'),
                ('t', 'r', 'reco entrenar', 'req'), ('r', 'd', 'lee entrenar.parquet', 'req'), ('r', 'd', 'modelos .txt y isotonica.json', 'res'),
                ('cut', 'la API arranca'),
                ('c', 'a', 'GET /v1/usuarios/1/ranking', 'req'), ('a', 'd', 'eventos y booster, la primera vez', 'req'),
                ('a', 'f', 'una consulta, en t', 'req'), ('f', 'a', '200 filas', 'res'), ('a', 'c', '200, los k primeros', 'res')]),
              '<b>Figura ML05.17.</b> El viaje completo. Las dos llamadas a <code>features.py</code> son la misma función.'))
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', '<code>datos/</code> → <code>lote.py</code>', 'las calificaciones de la partición y las películas', 'en memoria, como DataFrames'],
    ['2', '<code>lote.py</code> → <code>features.py</code>', 'eventos, películas y consultas', 'en tablas temporales de DuckDB'],
    ['3', '<code>features.py</code> → <code>datos/</code>', 'una fila por consulta y candidato: diez features e <code>y</code>', '<code>features/por-usuario/*.parquet</code>'],
    ['4', '<code>ranker.py</code> → <code>datos/</code>', 'los árboles en texto y los puntos de la curva', '<code>modelos/por-usuario/</code>'],
    ['5', 'curl → <code>api.py</code>', 'el usuario, <code>k</code> y, si quieres, <code>en</code>', 'la request; nada se guarda'],
    ['6', '<code>datos/</code> → <code>api.py</code>', 'el entrenamiento, las películas, el booster y la curva, una vez', 'la memoria de la API, hasta que se reinicia'],
    ['7', '<code>api.py</code> → <code>features.py</code> → <code>api.py</code>', 'una consulta de ida, sus candidatos de vuelta', 'en memoria, lo que dura la request'],
    ['8', '<code>api.py</code> → curl', 'la zona, la historia, los milisegundos y las películas', 'en la pantalla de quien pidió'],
]))

# ---------------------------------------------------------------- decisiones
add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía, en el orden en que aparecen. Cada una tiene su explicación.</p>\n')
add(figure(cards('fml05d', 'Las ocho decisiones', 'Ocho tarjetas: candidatos, instante t, join point-in-time, objetivo del ranker, separar para calibrar, curva en JSON, línea base y features en el momento.', [
    ('Candidatos', 'Lo popular en t, sin lo visto.', 'Una consulta SQL; el techo se imprime.'),
    ('El instante t', 'El primer evento del futuro de cada persona.', 'Las etiquetas miran desde t; las features, antes.'),
    ('El join', 'ASOF con desigualdad estricta.', 'La misma función para el lote y la API.'),
    ('El objetivo', 'Binario y LambdaMART, lado a lado.', 'Uno da probabilidades; el otro solo orden.'),
    ('Calibrar', 'Con consultas apartadas enteras.', 'Las filas de una consulta no se reparten.'),
    ('La curva', 'Dos listas en JSON.', 'Sin pickle ni scikit-learn al servir.'),
    ('La vara', 'El conteo de ML01 y los candidatos sin reordenar.', 'Con intervalos pareados por persona.'),
    ('Servir', 'Features calculadas en cada request.', 'Más lento, y sin dos definiciones.'),
]), '<b>Figura ML05.D.</b> Las ocho decisiones, de un vistazo.'))
add(predict('ml05-ranker'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con ejemplos resueltos a mano</h3>\n')
add(step_map('tests', 'El código de los pasos 2 a 8.', 'Veinte pruebas nuevas en verde, más las dieciséis del laboratorio.',
             'Cada regla de fecha queda fijada en una prueba.', '<a href="#ae-pit">Point-in-time</a>', 'unos 30 min'))
add('<p>Las pruebas nuevas usan cuatro películas y seis eventos que se resuelven a mano. Ninguna lee <code>datos/</code> ni toca la red. Esta es la cuenta de la consulta 0, la persona 1 el 10 de enero:</p>\n')


def juguete_fig():
    f = 'fml05j'
    b = []
    b.append(text(20, 24, 'los seis eventos de conftest.py y el futuro de la persona 1', 'dg-group'))
    filas = [('persona 1', ['1: película 1, 5.0', '2: película 2, 3.0', '15: película 3, 4.0'], ['dg-box', 'dg-box', 'dg-bad']),
             ('persona 2', ['1: película 1, 4.0', '3: película 3, 4.5', '20: película 4, 4.0'], ['dg-box', 'dg-ok', 'dg-warnbox']),
             ('persona 3', ['2: película 3, 4.0'], ['dg-ok'])]
    for i, (quien, evs, cls) in enumerate(filas):
        y = 36 + i * 46
        b.append(text(20, y + 24, quien, 'dg-small'))
        for k, (e, c) in enumerate(zip(evs, cls)):
            x = 120 + k * 214
            b.append(f'<rect class="{c}" x="{x}" y="{y}" width="200" height="36" rx="6"/>')
            b.append(text(x + 100, y + 23, f'ene {e}', 'dg-tiny dg-mono', 'middle'))
    b.append(text(20, 196, 'película 3 el 10 de enero: positivos 2 (personas 2 y 3), media (4.5 + 4.0) / 2 = 4.25, primera nota el 2: 8 días', 'dg-small'))
    b.append(text(20, 218, 'la roja es la fuga (posterior a t); la película 4 todavía no existía: su primera nota es del 20', 'dg-small'))
    return svg(f, 770, 230, 'Los datos de juguete',
               'Tres personas y sus eventos de enero. La película 3 tiene dos positivos antes del 10 de enero, con media 4.25. El evento de la persona 1 del día 15 es el futuro. La película 4 aparece el día 20.', '\n'.join(b))


add(figure(juguete_fig(), '<b>Figura ML05.18.</b> De estos eventos sale cada <code>assert</code> de <code>test_features.py</code>.'))
add(whole('python', 'tests/conftest.py', rd('tests/conftest.py'), 'Los datos de juguete como fixtures.', 'pytest, solo.', 'Nada.', 'Eventos, películas, consultas y el futuro.', 'tests'))
add(W('python', 'tests/test_features.py', 'Fija cada regla de fecha.', '<code>uv run pytest</code>.', 'Los juguetes.', 'Cinco pruebas en verde.', 'tests features',
      ['Contar solo lo anterior a t.', 'Comprobar que la versión con fuga mete el futuro y exige pedirlo.', 'Comprobar que «hoy» depende de la zona.',
       'Comprobar a alguien sin historia, el desempate y el tope.', 'Comprobar el orden por consulta y las etiquetas.'],
      [('import pandas', [('def por_qid', 'Las filas de una consulta, indexadas por película.'),
                          ('assert q0.index.tolist() == [3]', 'La 1 y la 2 ya las vio; la 4 no existía.'),
                          ('7 + 14 / 24', 'Su último evento fue el 2 de enero a las 10:00: 7 días y 14 horas.'),
                          ('r.afinidad ==', 'Su único positivo es un drama, y la 3 es drama: 1.0.')]),
       ('def test_con_fuga', [('(r.pop_total, r.n_usuario) == (3, 3)', 'El 15 de enero se cuela en la película y en la persona.'),
                              ('approx(-5.0)', 'Días <b>negativos</b> desde su último evento: la firma de una fuga.'),
                              ('def test_el_dia', 'La figura ML05.9 en código.'),
                              ('(1, 0)', '1 en UTC, 0 en Ciudad de México.')]),
       ('def test_sin_historia', [('[1, 3]', 'Empatan en positivos: decide el <code>movieId</code>.'),
                                  ('c=1', 'Con tope 1, queda solo la primera.'),
                                  ('is_monotonic_increasing', 'Lo que LambdaMART necesita.'),
                                  ('(0, 3): 1', 'La única etiqueta positiva es el par que se le pasa.')])]))
add(W('python', 'tests/test_consultas.py', 'Fija cómo se elige t.', '<code>uv run pytest</code>.', 'Dos personas inventadas.', 'Dos pruebas en verde.', 'tests consultas',
      ['Con diez eventos y el 10&#8239;% final, t es el décimo; con tres eventos no hay consulta.', 'En prueba, solo quien tiene positivos, con t en su primer evento.'],
      [('import pandas', [('df["ts"] =', 'Los días del juguete se vuelven instantes desde el 1 de enero.')]),
       ('def test_entrenamiento', [('pd.Timestamp("2018-01-11")', 'El décimo evento es del día 10 contado desde el 1 de enero: el 11.'),
                          ('[(0, 10)]', 'Su único positivo desde t.'),
                          ('pd.Timestamp("2018-01-13")', 't es su primer evento de prueba, aunque sea un 3.0.')])]))
add(W('python', 'tests/test_ranker.py', 'Comprueba los grupos, la separación y que los dos rankers aprenden.', '<code>uv run pytest</code>.',
      'Sesenta consultas inventadas donde solo la afinidad delata al positivo.', 'Cinco pruebas en verde.', 'tests ranker',
      ['Fabricar filas con diez features al azar y una que delata la etiqueta.', 'Comprobar los grupos y el error.', 'Comprobar que se apartan consultas enteras.',
       'Entrenar cada tipo y exigir que la afinidad sea la feature más importante.'],
      [('import numpy', [('df["afinidad"] = 0.8', 'Los positivos tienen afinidad de 0.8 a 1.0; los negativos, de 0 a 0.2.'),
                         ('[2, 3, 1]', 'La figura ML05.13.'),
                         ('match="dos tramos"', '1, 2, 1 parte la consulta 1.')]),
       ('def test_separar', [('== 15', 'El 25&#8239;% de 60 consultas, enteras.'),
                             ('== [0, 2]', 'La consulta sin positivos queda afuera.'),
                             ('parametrize("tipo"', 'La misma prueba para el binario y LambdaMART.')])]))
add(W('python', 'tests/test_calibrar.py', 'Comprueba el ECE, el log loss y la curva guardada.', '<code>uv run pytest</code>.', 'Probabilidades de juguete.', 'Cuatro pruebas en verde.', 'tests calibrar',
      ['El ECE de la cuenta a mano.', 'El log loss de una moneda es ln 2.', 'La curva en JSON da lo mismo que scikit-learn y nunca baja.', 'La tabla de fiabilidad reparte todas las filas.'],
      [('import math', [('approx(0.1)', 'La cuenta de Antes de empezar.'),
                        ('math.log(2)', '0.6931: predecir 0.5 siempre.')]),
       ('def test_la_curva', [('(rng.random(500) < p**2)', 'Resultados con probabilidad p²: el puntaje ordena bien y miente en el número.'),
                              ('np.allclose', 'También fuera del rango visto.'),
                              ('approx(0.5)', 'En la cubeta de 0.1 a 0.2 hay dos filas, una positiva.')])]))
add(W('python', 'tests/test_api.py', 'Comprueba la API con un servicio de juguete.', '<code>uv run pytest</code>.', 'Los juguetes y un «modelo» que es la afinidad.', 'Cuatro pruebas en verde.', 'tests api',
      ['Armar un servicio sin modelo y reemplazar la carga de la app.', 'Comprobar el ranking en un instante, escrito en UTC y con otra zona.',
       'Comprobar que la API y el lote calculan lo mismo.', 'Comprobar el 404 y el 422.'],
      [('import pytest', [('lambda f: f["afinidad"]', 'El ranker es una función: en la prueba no hace falta LightGBM.'),
                          ('dependency_overrides[api.servicio]', 'La app usa el juguete en lugar de leer el disco.')]),
       ('def test_ranking', [('-06:00', 'Las 18:00 del 9 en Ciudad de México son las 00:00 del 10 en UTC.')]),
       ('def test_misma_definicion', [('en_api.equals(en_lote)', 'La prueba contra el skew de definición: las diez features, iguales.'),
                                      ('== 404', 'Antes del primer evento no hay candidatos.'),
                                      ('def test_k_fuera', 'k de 0 o 51: 422 sin llegar a la función.')])]))
add(try_('uv run pytest -q', '<code>36 passed</code>: cuatro de <code>test_api.py</code>, cuatro de <code>test_calibrar.py</code>, dos de <code>test_consultas.py</code>, cinco de <code>test_features.py</code>, cinco de <code>test_ranker.py</code> y las dieciséis del laboratorio, del <a href="#anexo-pruebas">anexo</a>.'))
add(errs([('assert -5.0 == 7.58… (dias_desde_ultima)', 'una feature está mirando el futuro: busca en el SQL un <code>ts</code> sin <code>&lt; q.t</code>.'),
          ('ModuleNotFoundError: No module named \'httpx\'', 'el <code>TestClient</code> lo necesita: <code>uv sync</code> instala el grupo <code>dev</code>.')]))

# ---------- fallas
add('<h3 id="comprueba-fallas">Las tres fallas, a propósito</h3>\n')
add(step_map('fallas features ranker', 'Los pasos 1 a 7 terminados.', 'Tres fallas vistas, cada una con su síntoma.',
             'Sabes cómo se ve un ranker que miente sin dar errores.', '<a href="#ae-skew">El mismo cálculo dos veces</a>', 'unos 45 min'))
add(W('python', 'fallas.py', 'Provoca la fuga, el skew de zona y los grupos desordenados.', '<code>uv run python fallas.py fuga</code>, <code>skew</code> o <code>grupos</code>.',
      'El nombre del escenario y, para skew, <code>--zona</code>.', 'Los números para comparar.', 'fallas',
      ['Medir NDCG de unas filas con un modelo.', 'Con fuga: rehacer features y modelos mirando todo, y medir tres combinaciones.',
       'Con skew: recalcular las features con otra zona, contar las filas que cambian y medir las dos.',
       'Con grupos: mezclar las filas, ver que ranker.grupos lo frena y entrenar igual saltándoselo.'],
      [('"""', [('MODO = "por-usuario"', 'Las tres usan la partición por usuario.'),
                ('def _ndcg', 'El mismo NDCG@10 del informe, en un número.')]),
       ('def fuga', [('lote.guardar(MODO, fuga=True)', 'Archivos con sufijo <code>-fuga</code>: los honestos no se tocan.'),
                     ('con fuga, features con fuga', 'Lo que verías si no supieras que hay fuga.'),
                     ('con fuga, features honestas', 'El mismo modelo recibiendo lo que de verdad habrá al servir.')]),
       ('def skew', [('lote.guardar(MODO, zona=zona)', 'Solo cambia la zona con la que se cuentan los días.'),
                     ('m = utc.merge', 'Las dos versiones de cada fila, lado a lado.'),
                     ('otras features distintas', 'La comprobación de que solo una feature cambió.')]),
       ('def grupos', [('mezcladas = ajuste.sample', 'Las mismas filas, en otro orden.'),
                       ('tamanos = mezcladas', 'Tamaños contados bien, pero para filas que ya no están juntas.'),
                       ]),
       ('    m = lgb.LGBMRanker', [('m.fit(mezcladas', 'LightGBM solo comprueba que la suma coincida.'),
                       ('p.add_argument("--zona"', 'La zona del servicio equivocado.')])]))


def fuga_fig():
    f = 'fml05f'
    b = []
    for i, (m, fe, res, cls) in enumerate([('modelo honesto', 'features honestas', 'la medida real', 'dg-ok'),
                                           ('modelo con fuga', 'features con fuga', 'lo que ves offline', 'dg-warnbox'),
                                           ('modelo con fuga', 'features honestas', 'lo que pasa al servir', 'dg-bad')]):
        y = 16 + i * 56
        b.append(box(20, y, 210, 46, m, 'entrenado', 'gpu'))
        b.append(box(280, y, 210, 46, fe, 'al puntuar', 'db'))
        b.append(f'<rect class="{cls}" x="540" y="{y}" width="210" height="46" rx="8"/>')
        b.append(text(645, y + 29, res, 'dg-small', 'middle'))
        b.append(edge(f, f'M230 {y + 23} H278'))
        b.append(edge(f, f'M490 {y + 23} H538'))
    return svg(f, 770, 188, 'Las tres mediciones de la fuga',
               'Tres filas. Modelo honesto con features honestas da la medida real. Modelo con fuga con features con fuga da lo que ves offline. Modelo con fuga con features honestas da lo que pasa al servir.', '\n'.join(b))


add(figure(fuga_fig(), '<b>Figura ML05.19.</b> Falla 1: se comparan estas tres.'))
add(fail(1, 'una feature que mira el futuro', '<code>uv run python fallas.py fuga</code>.',
         'Tres líneas de NDCG@10 y las cuatro features más importantes del modelo tramposo. Lo esperable, por cómo está armada, es que la segunda línea supere a la primera: los totales incluyen las calificaciones que se están prediciendo. Compara la tercera con la primera: es el precio real. Mira en la importancia qué features pasaron arriba.',
         f'Nada falla: ni el SQL ni el entrenamiento ni las métricas. Solo se descubre en producción, cuando el número prometido no aparece (<a href="{M43}#fugas">M43</a>). Las señales son una métrica que sube demasiado y una feature que de repente lo explica todo.',
         'Los archivos con <code>-fuga</code> no los usa nadie más; puedes borrarlos.', before='<code>reco features</code> y <code>reco entrenar</code> hechos.'))


def skew_fig():
    f = 'fml05w'
    b = []
    b.append(box(20, 70, 170, 52, 'eventos en UTC', 'los mismos', 'db'))
    b.append(box(260, 16, 230, 52, 'lote: días en UTC', 'vistas_dia = a', 'service'))
    b.append(box(260, 124, 230, 52, 'servicio: otra zona', 'vistas_dia = b', 'service'))
    b.append(box(560, 70, 190, 52, 'el mismo modelo', 'recibe a o b', 'gpu'))
    for p in ['M190 96 C225 96 225 42 258 42', 'M190 96 C225 96 225 150 258 150', 'M490 42 C525 42 525 96 558 96', 'M490 150 C525 150 525 96 558 96']:
        b.append(edge(f, p))
    return svg(f, 770, 188, 'El skew de zona horaria',
               'Los mismos eventos en UTC siguen dos caminos: el lote cuenta los días en UTC y el servicio en otra zona. El mismo modelo recibe dos valores distintos de vistas_dia.', '\n'.join(b))


add(figure(skew_fig(), '<b>Figura ML05.20.</b> Falla 2: una sola definición, dos calendarios.'))
add(fail(2, 'skew de zona horaria', '<code>uv run python fallas.py skew</code>. Prueba también <code>--zona Asia/Tokyo</code>.',
         '<code>filas con vistas_dia distinta: … de …</code>, después <code>otras features distintas: []</code>, y los dos NDCG@10. La lista vacía es segura: ninguna otra feature usa la zona. Cuánto cambia el NDCG depende de cuánto use el modelo <code>vistas_dia</code>: míralo en la importancia del paso 5.',
         f'El skew no necesita dos bases de código: basta una variable de entorno distinta en el servicio, <code>RECO_ZONA</code>. Se detecta registrando las features que se sirvieron y comparándolas con las del lote (<a href="{M43}#skew">M43</a>).',
         'No cambia nada: solo crea archivos con el nombre de la zona.', before='<code>reco entrenar</code> hecho.'))


def mezcla_fig():
    f = 'fml05y'
    b = []
    for i, (lab, qs) in enumerate([('bien: juntas', ['A', 'A', 'B', 'B', 'C', 'C']), ('mal: mezcladas', ['A', 'C', 'B', 'A', 'C', 'B'])]):
        y = 16 + i * 72
        b.append(text(20, y + 24, lab, 'dg-small'))
        for k, q in enumerate(qs):
            x = 160 + k * 96
            layer = {'A': 'client', 'B': 'service', 'C': 'db'}[q]
            b.append(f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="{y}" width="88" height="36" rx="6"/>')
            b.append(text(x + 44, y + 23, q, 'dg-small dg-mono', 'middle'))
        for k in range(3):
            x = 160 + k * 192
            b.append(f'<rect class="dg-frame" x="{x - 4}" y="{y - 4}" width="192" height="44" rx="8"/>')
            b.append(text(x + 92, y + 56, 'grupo de 2', 'dg-tiny', 'middle'))
    return svg(f, 770, 156, 'Grupos bien y mal armados',
               'Arriba, seis filas de las consultas A, B y C juntas: cada grupo de dos contiene una sola consulta. Abajo, mezcladas: los mismos tamaños cortan grupos con filas de consultas distintas.', '\n'.join(b))


add(figure(mezcla_fig(), '<b>Figura ML05.21.</b> Falla 3: la suma de los tamaños sigue siendo correcta.'))
add(fail(3, 'grupos desordenados', '<code>uv run python fallas.py grupos</code>.',
         '<code>filas: N, suma de los grupos: N</code>, con el mismo número; después <code>ranker.grupos lo frena: una consulta aparece en dos tramos…</code>; y aun así LightGBM entrena sin error. Compara los dos NDCG@10. Con filas mezcladas, muchos pares son de personas distintas, pero la diferencia en la métrica puede ser chica o grande según tus datos.',
         'LightGBM no recibe el <code>qid</code>: no tiene forma de saber que las filas no son de la misma consulta. La única defensa es la comprobación propia, antes de entrenar.',
         'El modelo mal armado no se guarda.', before='<code>reco features</code> y <code>reco entrenar</code> hechos.'))

# ---------- informe
add('<h3 id="comprueba-informe">El informe, leído con sus intervalos</h3>\n')
add(step_map('informe dinforme', 'Los dos CSV del paso 7.', 'Un ranker elegido para la API, con su razón.',
             'Sabes si ordenar con diez features le gana a contar.', f'<a href="{ML1}#ae-pareada">La diferencia pareada</a>', 'unos 20 min'))
add('<p>Llena las dos tablas con tus números, de <code>datos/informe/por-usuario/</code>. No hay valores de referencia: esta guía no se corrió para escribirla.</p>\n')
add(table(['Orden', 'NDCG@10 [intervalo]', 'recall@10', 'vs_conteo [intervalo]', 'Qué dice'], [
    ['conteo (ML01)', '', '', '+0.0000', 'La línea base.'],
    ['candidatos en su orden', '', '', '', 'Popular en t. La comparación limpia para los rankers.'],
    ['binario', '', '', '', 'Si su intervalo contra el conteo queda entero arriba de cero, le gana.'],
    ['lambdamart', '', '', '', 'Compáralo con el binario: ¿aprender pares compra algo aquí?'],
]))
add(table(['Probabilidades', 'log loss', 'ECE', 'media predicha'], [
    ['binario, tal cual', '', '', ''],
    ['binario, calibrado', '', '', ''],
]))
add('<p>Tres lecturas. Si <code>candidatos en su orden</code> ya empata con los rankers, las features no están agregando nada sobre la popularidad. Si la calibración empeora al aplicar la curva, recuerda que se ajustó con consultas del tramo final del entrenamiento y se mide en la prueba, donde la proporción de positivos es otra. Y compara la media predicha calibrada con la fracción de positivos de prueba: dividiendo <code>positivos</code> por <code>filas</code> del paso 4.</p>\n')
add(contra('Si ningún ranker le gana al conteo con su intervalo entero arriba de cero, la respuesta honesta es servir el conteo. Un modelo que no gana es código y entrenamiento que mantener a cambio de nada.'))

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li><b>Candidatos pobres.</b> Son las películas populares: a alguien de gustos raros lo positivo se le queda afuera, y ningún ranker lo recupera. En un sistema real entran los candidatos de ML02, ML03 y ML04.</li>\n'
    '<li><b>La línea base ve un poco de futuro.</b> El conteo de ML01 usa todo el entrenamiento por usuario, que incluye eventos de otras personas posteriores a t. La favorece.</li>\n'
    '<li><b>Calificar no es mirar.</b> MovieLens no dice qué se le mostró a nadie: los negativos son películas que quizá nunca vio. No hay impresiones ni sesgo de posición que corregir.</li>\n'
    '<li><b>Calibración con otra proporción.</b> La curva se ajusta en consultas del entrenamiento y se aplica en la prueba.</li>\n'
    '<li><b>Riesgos que quedan.</b> La API no tiene autenticación y escucha solo en <code>127.0.0.1</code>; cualquiera que llegue a ella puede pedir el historial resumido de cualquier usuario.</li>\n'
    '<li><b>Dónde se rompe.</b> La API arma la grilla contra todo el catálogo en cada request: con un catálogo grande no llega a tiempo.</li>\n</ul>\n')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add('<p>Supuestos: MovieLens small, con 610 personas, hasta 9 742 películas, 200 candidatos y diez features en 8 bytes cada una. Son cotas, no mediciones.</p>\n')
add(table(['Qué', 'Cuenta', 'Resultado'], [
    ['Filas de entrenamiento, como mucho', '610 × 200', '122 000'],
    ['Sus features en memoria', '122 000 × 10 × 8 B', '9 760 000 B, unos 9.8 MB'],
    ['La grilla del lote antes de filtrar', '610 × 9 742', '5 942 620 pares'],
    ['La grilla de una request', '1 × 9 742', '9 742 pares'],
    ['Puntuar una request', '200 candidatos × 200 árboles', '40 000 recorridos de árbol'],
    ['Con un millón de ítems', '1 × 1 000 000 por request', 'la grilla en línea deja de ser viable'],
], right=(2,)))
add('<p>El campo <code>ms</code> de la respuesta te da la latencia real en tu máquina; casi todo debería irse en el SQL, no en los árboles. No hay costo de servicios: todo corre local.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add(f'<ul>\n<li>Las features de película y persona se precalculan en un <dfn data-term="feature-store">feature store</dfn> y se leen por clave; en la request solo se calculan las de la pareja (<a href="{M43}#feature-store">M43</a>).</li>\n'
    '<li>Se registran las features que se sirvieron y se entrena con ese registro: el skew deja de ser posible por construcción.</li>\n'
    '<li>Las etiquetas salen de impresiones reales, con su posición, y el sesgo se corrige.</li>\n'
    '<li>El modelo y la curva salen juntos, con versión, y se prueban con una parte del tráfico antes de reemplazar al anterior.</li>\n'
    '<li>Los candidatos vienen de varias fuentes y después del ranking se diversifica la lista.</li>\n</ul>\n')

# ---------------------------------------------------------------- repositorio y conectar
add(repo_box('ml05', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml05-ranker</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>datos/</code> no aparezca: la licencia de MovieLens no permite redistribuir el conjunto.', [
    ('laboratorio', '<code>reco partir</code> imprimió entrenamiento, prueba y usuarios.'),
    ('features', '<code>reco features</code> guardó los dos conjuntos y anotaste <code>recall_de_candidatos</code>.'),
    ('entrenar', '<code>reco entrenar</code> guardó los dos modelos y la curva, y anotaste las features más importantes.'),
    ('informe', 'Llenaste las dos tablas del informe y sabes qué ranker sirves y por qué.'),
    ('api', 'La API ordenó para un usuario con LambdaMART y con el binario.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>36 passed</code>.'),
    ('fallas', 'Provocaste las tres fallas y viste su síntoma.'),
]))
add(connect([
    ('ML00, el laboratorio', f'La partición, las métricas y el evaluador, sin cambios. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'El conteo es la vara y el origen de los candidatos; el bootstrap da los intervalos. <a href="{ML1}">ML01</a>.'),
    ('ML02 y ML03, otras fuentes de candidatos', f'Comprados juntos y «para ti» pueden reemplazar o sumarse a los populares, y su puntaje puede ser una feature más. <a href="{ML2}">ML02</a> y <a href="{ML3}">ML03</a>.'),
    ('ML04, candidatos con dos torres', f'La etapa anterior a esta: ML04 encuentra, ML05 ordena. <a href="{ML4}">ML04</a>.'),
    ('M43, datos, eventos y features', f'El join point-in-time, las fugas y el skew. <a href="{M43}#feature-store">feature store</a>, <a href="{M43}#skew">skew</a> y <a href="{M43}#fugas">fugas</a>.'),
    ('M46, ranking', f'Los modelos, la calibración y las métricas, con las cuentas. <a href="{M46}#arboles">Árboles</a>, <a href="{M46}#ltr">learning to rank</a> y <a href="{M46}#calibracion">calibración</a>.'),
]))

# ---------------------------------------------------------------- anexo
add('<h2 id="anexo-laboratorio">Anexo: el laboratorio por dentro</h2>\n')
add('<p>Los módulos y las pruebas de ML00 y ML01 que usa esta guía, sin cambios, para copiarlos. El recorrido de cada uno está en la guía de donde viene, y cada archivo enlaza a él. Vuelve al <a href="#paso-laboratorio">paso 1</a> cuando los tengas.</p>\n')
LAB = [
    ('anexo-datos', 'Los datos: descargar y convertir', [
        ('reco/descargar.py', 'Baja MovieLens small de GroupLens y comprueba su MD5.', '<code>reco descargar</code>.', 'La URL de <code>config.py</code>.', 'El zip y los CSV en <code>datos/crudo/</code>.', 'laboratorio crudo grouplens', ML0, 'paso-descargar'),
        ('reco/convertir.py', 'Pasa los CSV a Parquet con tipos y nombres en español.', '<code>reco convertir</code>.', 'Los CSV de <code>datos/crudo/</code>.', '<code>ratings.parquet</code> y <code>peliculas.parquet</code>.', 'laboratorio parquet', ML0, 'paso-convertir')]),
    ('anexo-particion', 'La partición', [
        ('reco/partir.py', 'Separa entrenamiento y prueba por tiempo, global o por usuario.', '<code>reco partir</code> y los pasos, con <code>partir.cargar</code>.', 'Las calificaciones en Parquet.', 'Dos Parquet por modo en <code>datos/particion/</code>.', 'laboratorio particion', ML0, 'paso-partir')]),
    ('anexo-medir', 'Medir: métricas, evaluador, azar e intervalos', [
        ('reco/metricas.py', 'Recall@k, NDCG@k y cobertura.', '<code>evaluar.py</code> e <code>informe.py</code>.', 'Una lista y lo relevante.', 'Un número por usuario.', 'laboratorio', ML0, 'paso-metricas'),
        ('reco/evaluar.py', 'Mide un recomendador usuario por usuario.', '<code>informe.py</code>.', 'Un recomendador, el entrenamiento y la prueba.', 'Una fila por usuario.', 'laboratorio', ML0, 'paso-evaluar'),
        ('reco/azar.py', 'El recomendador al azar, con semilla.', '<code>reco azar</code>.', 'El catálogo.', 'Una lista al azar sin lo visto.', 'laboratorio', ML0, 'paso-azar'),
        ('reco/bootstrap.py', 'El intervalo de una media y el de una diferencia pareada.', '<code>informe.py</code>.', 'Un arreglo por usuario, o dos.', 'La media y su intervalo del 95&#8239;%.', 'laboratorio', ML1, 'paso-bootstrap')]),
    ('anexo-pruebas', 'Las pruebas del laboratorio', [
        ('tests/test_metricas.py', 'Las métricas con listas resueltas a mano.', '<code>uv run pytest</code>.', 'Listas de juguete.', 'Siete pruebas.', 'tests', ML0, 'archivo-tests-test-metricas-py'),
        ('tests/test_partir.py', 'Que la partición no mezcla el futuro.', '<code>uv run pytest</code>.', 'Calificaciones de juguete.', 'Tres pruebas.', 'tests', ML0, 'archivo-tests-test-partir-py'),
        ('tests/test_evaluar.py', 'Que un oráculo saca 1.', '<code>uv run pytest</code>.', 'Un recomendador de juguete.', 'Una prueba.', 'tests', ML0, 'archivo-tests-test-evaluar-py'),
        ('tests/test_bootstrap.py', 'Los intervalos del bootstrap.', '<code>uv run pytest</code>.', 'Arreglos de juguete.', 'Cinco pruebas.', 'tests', ML1, 'archivo-tests-test-bootstrap-py')]),
]
for hid, titulo, files in LAB:
    add(f'<h3 id="{hid}">{titulo}</h3>\n')
    for path, que, quien, entra, sale, where, guia, ancla in files:
        nombre = 'ML00' if guia == ML0 else 'ML01'
        add(whole('python', path, rd(path), que, quien, entra, sale, where))
        add(f'<p class="more-link">El recorrido: <a href="{guia}#{ancla}">{nombre}</a>.</p>\n')
