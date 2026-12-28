# ML08, parte 2: paso a paso, viaje, decisiones, comprobar, limitaciones, repositorio y conectar.

N = [8]


def nf(svg_, cap):
    N[0] += 1
    fig(N[0], svg_, cap)


def paso(sid, title, where, entra, sale, cambia, concepto, mins, texto, archivos, pred, cmd, espera):
    add(step(sid, title, step_map(where, entra, sale, cambia, concepto, mins),
             f'<p>{texto}</p>\n' + ''.join(archivos) + predict(pred) + try_(cmd, espera)))


add('<h2 id="paso-a-paso">Paso a paso</h2>\n')
add(hito(1, 3, 75, 'Cuántos usuarios y quién va a cada grupo', 'El proyecto, la calculadora de potencia y el reparto con su revisión.',
         [('paso-proyecto', '1. El proyecto'), ('paso-potencia', '2. Potencia'), ('paso-reparto', '3. Reparto y análisis')]))

paso('paso-proyecto', '1. El proyecto', 'terminal', 'Una carpeta vacía.', 'Un paquete instalable.', 'Existe el comando <code>uv run</code> para todo lo que sigue.',
     '<a href="#ae-instalar">uv</a>', '10 min',
     'Crea la carpeta, con <code>exp/</code> y <code>tests/</code> adentro, y estos tres archivos.',
     [code('bash', 'mkdir -p ml08-ab/exp ml08-ab/tests\ncd ml08-ab'),
      W('pyproject.toml', 'Declara las dependencias y el comando <code>exp</code>.', 'uv.', 'Nada.', 'Un entorno con las versiones fijadas.', 'terminal',
        ['Nombrar el proyecto y fijar cada versión.', 'Declarar el comando y dónde están el paquete y las pruebas.'],
        [('dependencies = [', 'Cuatro dependencias para correr.'), ('dev = [', 'Dos más, solo para las pruebas.'),
         ('exp = "exp.cli:main"', 'El comando <code>exp</code> llama a <code>main</code> de <code>cli.py</code>, que llega en el paso 9.')], lang='toml'),
      whole_('python', 'exp/__init__.py', 'Marca la carpeta como paquete.', 'Todos los imports.', 'Nada.', 'El paquete <code>exp</code>.', 'terminal'),
      code('text', '# .gitignore\n.venv/\n__pycache__/\n*.db\nzr-obp/')],
     'ml08-p-proyecto', 'uv sync\nuv run python -c "import exp; print(exp.__doc__)"',
     'Imprime <code>Experimentos: potencia, A/B, CUPED y evaluación contrafactual.</code>')

paso('paso-potencia', '2. Cuántos usuarios hacen falta', 'potencia', 'La tasa base y δ.', 'Usuarios por grupo y potencia.', 'El tamaño se decide antes de empezar.',
     '<a href="#ae-potencia">Potencia</a>', '20 min',
     'La regla del módulo es un atajo. El archivo trae también la cuenta sin redondear y la de dos proporciones, que usa la varianza de cada grupo.',
     [W('exp/potencia.py', 'Calcula tamaños de muestra y potencia.', '<code>cli.py</code> y las pruebas.', 'p, δ, α y potencia.', 'Enteros y una probabilidad.', 'potencia',
        ['La regla rápida: 16 varianza / δ².', 'Con los z de α y de la potencia, sin redondear.', 'Para dos tasas: un error estándar si no hay efecto y otro si lo hay.', 'La potencia es la probabilidad de pasar el corte cuando el efecto es δ.'],
        [('def regla_16', 'La regla del módulo.'), ('z = norm.ppf', 'z de 1 − α/2 más z de la potencia: 1.96 + 0.84 = 2.8.'),
         ('bajo_h0 =', 'Si no hubiera efecto, los dos grupos tendrían la misma tasa media.'),
         ('corte = norm.ppf', 'La diferencia mínima que se va a llamar significativa.'),
         ('return float(norm.cdf', 'Se cuentan las dos colas.')])],
     'ml08-p-potencia', 'uv run python -c "from exp import potencia as p; print(round(p.regla_16(0.0475, 0.001)), p.n_medias(1.0, 1.0))"',
     '<code>760000 16</code>: el número del módulo, y 15.7 redondeado hacia arriba.')

paso('paso-reparto', '3. Repartir, revisar y analizar', 'asignacion estadistica', 'Ids de usuario y compras.', 'Una variante, el SRM y una diferencia con intervalo.',
     'El análisis usa la misma unidad que el sorteo.', '<a href="#ae-unidad">La unidad</a>', '30 min',
     'El hash hace que la misma persona vea siempre lo mismo, sin guardar nada. El nombre del experimento entra en el hash para que dos experimentos repartan de forma independiente.',
     [W('exp/asignacion.py', 'Decide la variante.', '<code>api.py</code>.', 'Usuario, experimento y tráfico.', '<code>control</code>, <code>tratamiento</code> o nada.', 'asignacion',
        ['Calcular un bucket de 0 a 999.', 'Si está dentro del tráfico, la mitad baja es control.'],
        [('crudo = sha256', 'SHA-256 y no <code>hash()</code> de Python, que cambia en cada proceso.'), ('if b >= trafico', 'Fuera del experimento: no se registra nada.')]),
      W('exp/estadistica.py', 'SRM, comparación y error por unidad.', '<code>cli.py</code>, <code>api.py</code> y <code>fallas.py</code>.', 'Arreglos por usuario.', 'Una <code>Diferencia</code>.', 'estadistica',
        ['Comparar el reparto observado con el esperado.', 'Restar las medias y armar el intervalo con los dos errores.', 'Para razones como compras por visita, usar el método delta.', 'Dejar a mano la forma equivocada, para poder verla fallar.'],
        [('UMBRAL_SRM =', 'El umbral del módulo.'), ('def srm', 'χ² de Pearson sobre los dos tamaños.'), ('se = float(np.hypot', 'Los errores de dos grupos independientes se suman en cuadratura.'),
         ('resto = suma - r * veces', 'Cuánto se aparta cada usuario de lo que sus visitas harían esperar.'), ('def ingenua_y_se', 'Trata cada visita como una persona: es la falla 3.')])],
     'ml08-p-reparto', 'uv run python -c "from exp.estadistica import srm; print(srm(1_000_000, 995_000))"',
     'Dos números: χ² cerca de 12.53 y un valor p menor que 0.001.')
add(done(['La potencia y el tamaño de muestra.', 'El reparto estable y el chequeo de SRM.'],
         'uv run python -c "from exp.asignacion import variante; print(variante(\'ana\', \'x\', 1000) == variante(\'ana\', \'x\', 1000))"', '<code>True</code>.'))

add(hito(2, 3, 100, 'Un A/B de punta a punta', 'Una tienda simulada donde conoces la verdad, CUPED y el servicio.',
         [('paso-simulador', '4. La tienda'), ('paso-cuped', '5. CUPED'), ('paso-api', '6. El servicio')]))


def novedad_fig():
    f = 'fml08n'
    b = ['<path class="sim-axis" d="M60 20 V190 H740"/>', text(30, 24, 'lift'), text(690, 210, 'día')]
    pts = ' '.join(f'{60 + d * 48},{190 - (0.002 + 0.01 * 2.718281828 ** (-d / 3)) * 13000:.0f}' for d in range(14))
    b.append(f'<polyline fill="none" style="stroke: var(--l-service); stroke-width: 2" points="{pts}"/>')
    b.append('<path class="dg-feedback" d="M60 164 H740"/>')
    b.append(text(600, 156, 'efecto que queda: 0.002'))
    b.append(text(72, 34, 'día 1: 0.002 + 0.010 = 0.012'))
    return svg(f, 770, 220, 'El efecto novedad que simula la guía', 'Una curva que empieza en 0.012 y baja hacia 0.002 en dos semanas.', '\n'.join(b))


paso('paso-simulador', '4. La tienda simulada', 'simulador', 'El efecto real que tú eliges.', 'Visitas y compras por usuario y día, y la historia previa.',
     'Ahora puedes saber si el análisis acertó.', '<a href="#ae-srm">SRM y novedad</a>', '30 min',
     f'Cada usuario tiene su propia probabilidad de comprar y su propio ritmo de visitas. Los números de esta tienda son supuestos de la guía. {REF}',
     [W('exp/simulador.py', 'Genera los dos grupos.', '<code>cli.py</code> y <code>fallas.py</code>.', 'Un <code>Mundo</code> y una semilla.', 'Dos <code>Grupo</code>.', 'simulador',
        ['Sortear el gusto y el ritmo de cada usuario.', 'Generar 28 días de historia y los días del experimento.', 'Sumar el efecto y la novedad solo al tratamiento.', 'Si se pide, perder usuarios activos del tratamiento.'],
        [('class Grupo', 'Tres arreglos: la estructura que come todo lo demás.'), ('class Mundo', 'Las perillas, con sus valores por defecto.'),
         ('def efecto_del_dia', 'El efecto fijo más la novedad, que decae.'), ('gusto = rng.beta', 'Probabilidades con media <code>tasa</code> y muy desparejas.'),
         ('antes = rng.binomial', 'La historia sale del mismo gusto: por eso CUPED va a servir.'), ('peso = ritmo / ritmo.sum()', 'Los que más visitan tienen más chance de perderse: la pérdida no es al azar.')])],
     'ml08-p-simulador', 'uv run python -c "from exp.simulador import Mundo, efecto_del_dia; print(round(efecto_del_dia(Mundo(efecto=0.002, novedad=0.01), 0), 3))"',
     '<code>0.012</code>.')
nf(novedad_fig(), 'La curva que produce <code>efecto_del_dia</code> con efecto 0.002, novedad 0.010 y 3 días. Es la cuenta de la fórmula, sin ruido: lo medido va a saltar alrededor.')

paso('paso-cuped', '5. CUPED', 'cuped', 'Compras durante y antes.', 'Compras ajustadas y θ.', 'Menos varianza para la misma pregunta.', '<a href="#ae-cuped">CUPED</a>', '15 min',
     'θ y la media de X salen de los dos grupos juntos: si cada grupo usara los suyos, el ajuste podría mover la diferencia.',
     [W('exp/cuped.py', 'Ajusta la métrica con la historia.', '<code>cli.py</code> y las pruebas.', 'Y y X por usuario.', 'Y ajustada.', 'cuped',
        ['Calcular θ con todos.', 'Restar θ (X − media) a cada usuario.', 'Devolver los dos grupos ajustados.'],
        [('var = np.var', 'Si la historia no varía, no hay nada que restar y θ es 0.'), ('return float(np.cov', 'La pendiente de Y sobre X.'),
         ('return y - t * (x - media_x)', 'El ajuste. El promedio de todos no cambia.'), ('y = np.concatenate', 'Los dos grupos juntos.')])],
     'ml08-p-cuped', 'uv run python -c "import numpy as np; from exp import cuped as c; x=np.array([1.,2,3,4]); print(c.ajustar(2*x, x, c.theta(2*x, x), x.mean()))"',
     '<code>[5. 5. 5. 5.]</code>: la historia explicaba toda la variación.')

paso('paso-api', '6. El servicio', 'api sqlite curl', 'Pedidos de asignación y compras.', 'Un resumen con el SRM primero.', 'El experimento existe fuera del simulador.',
     '<a href="#endpoints">Los endpoints</a>', '35 min',
     'La exposición se registra cuando se asigna, y la clave primaria hace que repetir no cuente. Las compras traen su <code>evento_id</code>: un reintento del cliente no infla la métrica.',
     [W('exp/almacen.py', 'Las dos tablas y sus consultas.', '<code>api.py</code>.', 'Exposiciones y compras.', 'Compras por usuario.', 'api sqlite',
        ['Crear las tablas si no existen.', 'Insertar ignorando lo repetido.', 'Contar por usuario expuesto, incluidos los de cero.'],
        [('ESQUEMA =', 'Las claves primarias son las reglas.'), ('def exponer', '<code>INSERT OR IGNORE</code>: la segunda vez no hace nada.'),
         ('return cur.rowcount == 1', '0 filas significa que el evento ya estaba.'), ('LEFT JOIN compras', '<code>LEFT JOIN</code>: quien no compró vale 0 y no desaparece del promedio.')]),
      W('exp/api.py', 'Expone asignación, compras y resumen.', 'curl y las pruebas.', 'HTTP.', 'JSON.', 'api curl',
        ['Asignar con el hash y registrar la exposición.', 'Guardar la compra una vez.', 'En el resumen, revisar el SRM y callar el resultado si falla.'],
        [('def asignacion', 'Fuera del tráfico, la variante es <code>null</code>.'), ('def compra', 'Responde 201 aunque el evento ya estuviera; el cuerpo lo dice.'),
         ('if len(c) < 2', 'Con menos de dos usuarios no hay varianza que calcular.'), ('if p < UMBRAL_SRM', 'El SRM bloquea: no hay número que alguien pueda copiar a una presentación.'),
         ('def app()', 'La fábrica que usa uvicorn.')])],
     'ml08-p-api', 'uv run uvicorn exp.api:app --factory --host 127.0.0.1 --port 8000\n# en otra terminal\nfor i in $(seq 1 100); do curl -s http://127.0.0.1:8000/experimentos/x/asignacion/u$i; echo; done\ncurl -s http://127.0.0.1:8000/experimentos/x/resumen',
     'Cien líneas con <code>control</code> o <code>tratamiento</code>, y después un resumen con los dos tamaños, el SRM y el resultado. Sin compras, la diferencia es 0 y el valor p es 1.')
add(done(['Una tienda que puedes romper.', 'CUPED.', 'El servicio con su resumen.'], 'curl -s http://127.0.0.1:8000/salud', '<code>{"ok":true}</code>.'))

add(hito(3, 3, 100, 'Evaluar sin lanzar', 'El estimador, los datos reales y la comparación con lo medido.',
         [('paso-ips', '7. IPS y SNIPS'), ('paso-obd', '8. Los datos y las políticas'), ('paso-evaluar', '9. La evaluación')]))

paso('paso-ips', '7. IPS y SNIPS', 'ips', 'Recompensas, probabilidades nuevas y propensiones.', 'La estimación, su intervalo y tres diagnósticos.',
     'Puedes preguntar por una política que no se lanzó.', '<a href="#ae-ips">IPS</a>', '30 min',
     'Un estimador sin diagnósticos es peligroso. Junto al número salen el peso máximo, la muestra efectiva y cuántas filas pesan algo.',
     [W('exp/ips.py', 'Estima políticas.', '<code>evaluar.py</code>, <code>fallas.py</code> y las pruebas.', 'Tres arreglos.', 'Una <code>Estimacion</code>.', 'ips',
        ['Calcular los pesos, con tope opcional.', 'IPS: el promedio de peso por recompensa.', 'SNIPS: lo mismo dividido por la suma de pesos.', 'Repetir SNIPS con remuestras para el intervalo.'],
        [('class Estimacion', 'El número y lo que dice cuánto creerle.'), ('if np.any(propension <= 0)', 'Una propensión en cero es un error de registro: se corta.'),
         ('def snips', 'Si ninguna fila pesa, devuelve 0; <code>filas_utiles</code> lo delata.'), ('def muestra_efectiva', '(Σw)² / Σw².'),
         ('for _ in range(remuestras)', 'Bootstrap de filas, como en ML01.')])],
     'ml08-p-ips', 'uv run python -c "import numpy as np; from exp import ips; w=ips.pesos(np.array([1.,0,1,0]), np.array([.5,.5,.25,.25])); c=np.array([1.,0,0,1]); print(w, ips.ips(c,w), round(ips.snips(c,w),3))"',
     '<code>[2. 0. 4. 0.] 0.5 0.333</code>.')

paso('paso-obd', '8. Los datos y las políticas', 'obd politicas', 'El repositorio zr-obp.', 'Un <code>Registro</code> con cuatro arreglos y dos políticas.',
     'Los registros son reales, con la propensión guardada al servir.', f'<a href="{M49}#contrafactual">Open Bandit Dataset</a>', '25 min',
     f'Open Bandit Dataset son registros de recomendaciones de ZOZOTOWN con dos políticas, al azar (<code>random</code>) y Bernoulli Thompson sampling (<code>bts</code>), y la probabilidad con que se eligió cada ítem en la columna <code>propensity_score</code>. El <a href="https://github.com/st-tech/zr-obp/blob/master/obd/README.md">README de obd</a> describe las columnas. {DOC} El cargador del paquete obp usa por defecto una versión chica; el conjunto completo se descarga aparte, desde la página que enlaza el README. Si en tu clon no aparecen los CSV en <code>obd/</code>, ese README dice de dónde bajarlos. Lee su licencia antes de usarlo, y no subas los datos a tu repositorio.',
     [code('bash', 'git clone --depth 1 https://github.com/st-tech/zr-obp\nls zr-obp/obd/random/all zr-obp/obd/bts/all'),
      W('exp/obd.py', 'Lee un CSV.', '<code>evaluar.py</code>.', 'Un archivo de <code>obd/</code>.', 'Un <code>Registro</code> ordenado por tiempo.', 'obd politicas',
        ['Leer todas las filas y ordenarlas por fecha.', 'Comprobar que están las columnas.', 'Guardar cada columna en un arreglo.'],
        [('class Registro', 'Cuatro columnas paralelas: la fila i de cada una es la misma impresión.'), ('filas = sorted', 'El orden importa: la política popular se aprende con la primera mitad.'),
         ('faltan =', 'Sin propensión no hay IPS, y el error lo dice.'), ('def ruta_de', 'La forma de las carpetas del repositorio.')]),
      W('exp/politicas.py', 'Define las políticas a evaluar.', '<code>evaluar.py</code>.', 'Un registro.', 'Probabilidad nueva por fila.', 'politicas',
        ['Elegir el ítem con mejor CTR suavizado.', 'Para cada fila, decir con qué probabilidad la política nueva habría mostrado lo mismo.'],
        [('def mas_popular', 'La línea base de la serie.'), ('nota = (clics', 'El suavizado evita que un ítem con una vista y un clic gane.'),
         ('def prob_uniforme', 'Al azar: 1 / número de ítems en todas las filas.'), ('def prob_fija', 'Siempre el mismo ítem: 1 si coincide, 0 si no.')])],
     'ml08-p-obd', 'uv run python -c "from pathlib import Path; from exp import obd; r=obd.leer(obd.ruta_de(Path(\'zr-obp/obd\'), \'bts\')); print(len(r), r.propension.min(), r.propension.max())"',
     'Tres números: las filas y el rango de las propensiones. Todas tienen que ser mayores que 0. Anótalos.')

paso('paso-evaluar', '9. La evaluación y los comandos', 'evaluar', 'Los dos registros.', 'Estimado contra medido, para dos políticas.', 'Sabes cuánto acierta IPS con estos datos.',
     '<a href="#ae-ips">Muestra efectiva</a>', '45 min',
     'La trampa de la evaluación contrafactual es que casi nunca hay con qué comparar. Aquí sí: se estima desde el registro <code>bts</code> y se mide en el registro al azar, donde cada ítem tuvo la misma probabilidad.',
     [W('exp/evaluar.py', 'Arma las dos preguntas.', '<code>cli.py</code>.', 'La carpeta <code>obd/</code>.', 'Dos filas estimado/medido.', 'evaluar',
        ['Leer los dos registros.', 'Elegir lo popular con la primera mitad del registro al azar.', 'Estimar las dos políticas desde bts.', 'Medirlas en el registro al azar.'],
        [('azar = obd.leer', 'La verdad y la fuente.'), ('antes, despues =', 'El pasado elige y el futuro mide, como en la serie.'),
         ('uniforme = ips.estimar', 'Primera pregunta: ¿cuánto habría dado mostrar al azar?'), ('del_popular =', 'Segunda: solo las filas de la segunda mitad que mostraron ese ítem.')]),
      W('exp/cli.py', 'Los tres comandos.', 'Tu terminal.', 'Argumentos.', 'Texto.', 'evaluar terminal',
        ['potencia: imprimir las dos cuentas.', 'ab: simular, revisar SRM, comparar con y sin CUPED y la curva por día.', 'obd: imprimir estimado y medido.'],
        [('def _potencia', 'El paso 2 en un comando.'), ('def _ab', 'El orden de lectura: SRM, diferencia, CUPED, días.'), ('def _obd', 'Cada política con sus diagnósticos.'),
         ('def main', 'Un subcomando por tarea.')])],
     'ml08-p-evaluar', 'uv run exp potencia\nuv run exp ab --novedad 0.01\nuv run exp obd zr-obp/obd',
     'Tres salidas. En la última, compara cada SNIPS y su intervalo con la línea <code>medido</code>, y mira la muestra efectiva. No hay un resultado correcto escrito aquí: con pocos clics el intervalo puede ser ancho.')
add(done(['IPS y SNIPS con diagnósticos.', 'Una comparación contra lo medido.', 'Los tres comandos.'], 'uv run exp --help', 'La lista con <code>potencia</code>, <code>ab</code> y <code>obd</code>.'))

# ---------------------------------------------------------------- viaje
add('<h2 id="viaje">El viaje de un dato</h2>\n')
nf(seq('fml08q', 'Una compra, de la asignación al resumen', 'El cliente pide la variante, la API registra la exposición, el cliente compra y reintenta, y el resumen revisa el SRM antes de comparar.',
       [('c', 'cliente'), ('a', 'api.py'), ('h', 'asignacion'), ('d', 'SQLite'), ('e', 'estadistica')],
       [('c', 'a', 'GET asignacion/ana', 'req'), ('a', 'h', 'hash(experimento:ana)', 'req'), ('h', 'a', 'tratamiento o control', 'res'),
        ('a', 'd', 'INSERT OR IGNORE exposición', 'req'), ('a', 'c', '200, variante', 'res'),
        ('c', 'a', 'POST compras, c-1', 'req'), ('a', 'd', 'INSERT OR IGNORE compra', 'req'), ('a', 'c', '201, registrada: true', 'res'),
        ('c', 'a', 'reintento de c-1', 'req'), ('a', 'c', '201, registrada: false', 'res'),
        ('cut', 'el día fijado'),
        ('c', 'a', 'GET resumen', 'req'), ('a', 'd', 'compras por usuario', 'req'), ('a', 'e', 'srm y comparar', 'req'), ('a', 'c', '200, válido y resultado', 'res')]),
   'El recorrido de una compra.')
add(table(['Paso', 'De → a', 'Qué viaja', 'Dónde queda'], [
    ['1', 'cliente → <code>api.py</code>', 'experimento y usuario', 'la request'],
    ['2', '<code>api.py</code> → SQLite', 'la exposición', 'tabla <code>exposiciones</code>'],
    ['3', 'cliente → <code>api.py</code> → SQLite', 'evento y usuario', 'tabla <code>compras</code>'],
    ['4', 'SQLite → <code>estadistica.py</code>', 'un número por usuario', 'en memoria, durante el resumen'],
]))

add('<h2 id="decisiones">Decisiones guiadas</h2>\n')
add('<p>Ocho decisiones de diseño de esta guía.</p>\n')
add(predict('ml08-ab'))

# ---------------------------------------------------------------- comprueba
add('<h2 id="comprueba">Cómo comprobar que funciona</h2>\n')
add('<h3 id="comprueba-pruebas">Las pruebas, con cuentas hechas a mano</h3>\n')
add(step_map('tests mirar', 'El código de los nueve pasos.', 'Diecisiete pruebas en verde.', 'Cada cuenta queda fijada.', '<a href="#ae-unidad">La unidad</a>', '30 min'))
add('<p>Ninguna prueba necesita los datos descargados. Antes de correrlas falta un módulo, que usan una prueba y la falla 1:</p>\n')
add(W('exp/mirar.py', 'Simula experimentos sin efecto.', '<code>fallas.py</code> y las pruebas.', 'Miradas, repeticiones y tasa.', 'Dos fracciones de falsos ganadores.', 'mirar',
      ['Simular conversiones acumuladas día por día.', 'Calcular z en cada mirada.', 'Contar quién cruzó alguna vez y quién cruza al final.'],
      [('def _z', 'La diferencia de dos tasas dividida por su error.'), ('a = rng.binomial', 'Una fila por experimento y una columna por día, acumuladas.'),
       ('return float(cruza.any', '"Alguna vez" incluye el último día: nunca puede ser menor.')]))
for path, que, sale in [('tests/test_potencia.py', 'La regla, el costo de δ y la potencia.', 'Cuatro pruebas.'),
                        ('tests/test_estadistica.py', 'SRM, CUPED, método delta y asignación.', 'Cuatro pruebas.'),
                        ('tests/test_ips.py', 'IPS, SNIPS, tope, lectura del CSV y miradas.', 'Seis pruebas.'),
                        ('tests/test_api.py', 'La compra repetida y el resumen.', 'Tres pruebas.')]:
    add(whole_('python', path, que, '<code>uv run pytest</code>.', 'Datos de juguete.', sale, 'tests'))
add(try_('uv run pytest -q', '<code>17 passed</code>.'))
add(errs([('ModuleNotFoundError: No module named \'exp\'', 'corre <code>uv sync</code> en la carpeta del proyecto y usa <code>uv run</code>.'),
          ('a zr-obp/obd/bts/all/all.csv le faltan las columnas [\'propensity_score\']', 'abre la primera línea del CSV y mira cómo se llama la columna de probabilidad en tu copia; renómbrala en el encabezado.')]))

add('<h3 id="comprueba-fallas">Las cuatro fallas</h3>\n')
add(step_map('fallas', 'El paquete completo.', 'Cuatro maneras de equivocarte, vistas.', 'Reconoces cada síntoma.', '<a href="#ae-srm">SRM</a>', '40 min'))
add(W('fallas.py', 'Provoca las cuatro fallas.', '<code>uv run python fallas.py</code> más el nombre.', 'El nombre.', 'Líneas para comparar.', 'fallas',
      ['mirar: comparar mirar cada día contra mirar al final.', 'srm: perder usuarios activos del tratamiento.', 'unidad: analizar por visita lo que se sorteó por usuario.', 'pesos: una propensión de 0.001.'],
      [('def mirar', '14 miradas, 4 000 experimentos sin efecto.'), ('def roto', 'La misma semilla, sin pérdida y con 5&#8239;%.'), ('def unidad', '200 experimentos sin efecto, analizados de dos formas.'),
       ('def registro_sesgado', 'El ítem 1 aparece una vez de cada mil.'), ('def pesos', 'Cinco semillas, con y sin tope.'), ('FALLAS =', 'Un nombre por falla.')]))


def falla(n, titulo, cmd, pasa, importa, left, right, desc):
    add(fail(n, titulo, f'<code>uv run python fallas.py {cmd}</code>.', pasa, importa, 'No guarda nada.'))
    nf(compare(f'fml08x{n}', titulo, desc, left, right, 'El error', 'Lo correcto'), desc)


falla(1, 'mirar antes de tiempo', 'mirar', 'Dos porcentajes. El de mirar cada día es mayor; el de mirar al final queda cerca del 5&#8239;%.',
      f'Cada mirada es otra oportunidad de que el azar cruce el umbral (<a href="{M49}#trampas">M49</a>).',
      ['mirar cada día', 'frenar al primer p < 0.05', '14 oportunidades'], ['fijar la fecha antes', 'mirar el resultado una vez', 'o usar un método secuencial'],
      'Frenar cuando conviene multiplica los falsos ganadores.')
falla(2, 'un reparto roto', 'srm', 'Sin pérdida: 20000 contra 20000, χ² 0. Con 5&#8239;%: 20000 contra 19000, χ² = 2 × 500² / 19 500 = 25.6. La diferencia de compras de la segunda línea ya no es el efecto, aunque el efecto real es 0 en las dos.',
      'Lo que se perdió no era una muestra al azar: eran los más activos, y la diferencia sale de ahí.',
      ['20 000 contra 19 000', 'faltan los más activos', 'se compara gente distinta'], ['revisar SRM primero', 'no leer el resultado', 'buscar qué filtró usuarios'],
      'Un reparto roto fabrica diferencias sin que haya efecto.')
falla(3, 'la unidad equivocada', 'unidad', 'Dos porcentajes de falsos ganadores sobre 200 experimentos sin efecto. El de contar visitas como personas tiende a quedar arriba del 5&#8239;%; el del método delta, cerca. Con 200 repeticiones hay ruido de unos 3 puntos.',
      'El error estándar chico de más convierte ruido en hallazgos.',
      ['sorteo por usuario', 'análisis por visita', 'intervalo demasiado angosto'], ['sorteo por usuario', 'análisis por usuario', 'método delta'],
      'La unidad del análisis tiene que ser la del sorteo.')
falla(4, 'pesos de IPS enormes', 'pesos', 'El peso máximo es 1000 sin tope y las filas útiles rondan las 20 de 20 000. El IPS salta entre semillas. Con tope 100, el IPS queda en exactamente la décima parte del sin tope, porque cada peso pasa de 1000 a 100, y el SNIPS no cambia, porque todos los pesos que no son cero son iguales entre sí.',
      'El recorte no arregla la falta de datos: cambia varianza por sesgo, y en IPS el sesgo puede ser enorme.',
      ['propensión 0.001', 'peso 1000 por fila', 'veinte filas deciden'], ['explorar lo suficiente', 'mirar la muestra efectiva', 'no confiar si es chica'],
      'Con poca exploración no hay estimador que alcance.')

# ---------------------------------------------------------------- limitaciones
add('<h2 id="limitaciones">Limitaciones</h2>\n')
add('<ul>\n<li><b>Lo que no hace.</b> No implementa pruebas secuenciales, interleaving, holdouts ni aleatorización por grupos.</li>\n'
    '<li><b>Dónde se rompe.</b> IPS trata cada posición de la lista por separado e ignora cómo un ítem cambia a los de al lado. La versión chica de Open Bandit Dataset tiene pocos clics: los intervalos pueden no distinguir las políticas. El bootstrap de 1 000 remuestras sobre el conjunto completo tarda mucho y usa mucha memoria.</li>\n'
    '<li><b>Riesgos que quedan.</b> La API no autentica: cualquiera que llegue al puerto registra compras. Por eso escucha en <code>127.0.0.1</code>. Comparte una conexión de SQLite entre hilos, que alcanza para probar y no para carga.</li>\n'
    '<li><b>La asignación no es la exposición.</b> Aquí pedir la variante cuenta como exposición. Si tu aplicación la pide y después no muestra nada, se diluye el efecto.</li>\n</ul>\n')
add('<h3 id="limitaciones-costo">Costo y latencia, con la cuenta a mano</h3>\n')
add('<p>No hay APIs de pago ni GPU. Lo que cuesta un experimento es tiempo de tráfico. Con los supuestos del módulo (20 000 000 de personas por día y 10&#8239;% en el experimento, 2 000 000 por día, contando personas nuevas cada día, lo que es optimista):</p>\n')
add(table(['δ', 'Por grupo', 'Total', 'Días de tráfico'], [
    ['0.001', '760 000', '1 520 000', 'menos de 1'], ['0.0005', '3 040 000', '6 080 000', 'unos 3'], ['0.0001', '76 000 000', '152 000 000', '76'],
], right=(1, 2)))
add('<p>Aunque los usuarios alcancen en un día, el experimento dura al menos una semana completa. Para la memoria: el simulador guarda dos matrices de 20 000 × 14 enteros de 8 bytes por grupo, unos 4.5 MB por grupo.</p>\n')
add('<h3 id="limitaciones-produccion">Qué cambia en producción</h3>\n')
add('<ul>\n<li>La exposición se registra cuando la pantalla se mostró, junto a la variante y la propensión final.</li>\n<li>Muchos experimentos conviven en capas.</li>\n<li>El SRM y las métricas de protección se calculan solos y frenan el análisis.</li>\n<li>Los registros van a un almacén analítico, no a SQLite.</li>\n</ul>\n')

add(repo_box('ml08', 'Sube el proyecto a un repositorio propio, por ejemplo <code>ml08-ab</code>, y pega aquí el enlace. Revisa con <code>git status</code> que <code>zr-obp/</code> y las bases <code>.db</code> no aparezcan.', [
    ('potencia', 'Calculaste el tamaño de muestra para dos valores de δ.'), ('api', 'El resumen respondió con el SRM.'),
    ('ab', 'Corriste <code>exp ab</code> y comparaste la diferencia simple con CUPED.'), ('obd', 'Anotaste estimado, intervalo, medido y muestra efectiva de las dos políticas.'),
    ('pruebas', '<code>uv run pytest</code> dice <code>17 passed</code>.'), ('fallas', 'Provocaste las cuatro fallas.'),
]))
add(connect([
    ('ML00, el laboratorio', f'La disciplina de partir por tiempo y medir con pruebas a mano. <a href="{ML0}">ML00</a>.'),
    ('ML01, la línea base', f'Lo popular como política a evaluar y el bootstrap para los intervalos. <a href="{ML1}">ML01</a>.'),
    ('M49, evaluar y experimentar', f'La teoría de cada pieza: <a href="{M49}#potencia">potencia</a>, <a href="{M49}#cuped">CUPED</a>, <a href="{M49}#contrafactual">IPS</a> y <a href="{M49}#trampas">las trampas</a>.'),
]))
