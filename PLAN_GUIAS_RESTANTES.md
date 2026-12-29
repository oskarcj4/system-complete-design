# PLAN_GUIAS_RESTANTES.md: las 18 guías que faltan

> Aprobado el 2026-12-28. Un agente por guía, todos a la vez (pedido del usuario), y un PR por guía. El líder define el encargo, revisa, toca los
> archivos compartidos y fusiona. Los agentes `implementer` (Sonnet) escriben; `Explore` (Haiku) busca.
> Fuera de alcance: WEB11 y WEB12 (no aprobadas), M40 y M41 (son módulos).

## 1. Oleadas y estado

El orden de la fila es el orden de merge. Las oleadas solo ordenan los merges.

| Oleada | Guía | Rama | Plantilla | Estado |
|---|---|---|---|---|
| 1 | ML05 | `feat/guia-ml05-ranker` | ML04 | Publicada el 2026-12-28 |
| 1 | A16 | `feat/guia-a16-busqueda` | A15, A28 | Publicada el 2026-12-28 |
| 1 | A17 | `feat/guia-a17-cercania` | A09 | Publicada el 2026-12-28 |
| 2 | A18 | `feat/guia-a18-kafka` | A09 | Publicada el 2026-12-28 |
| 2 | A19 | `feat/guia-a19-gitops` | A07 | Publicada el 2026-12-28 |
| 2 | A20 | `feat/guia-a20-inferencia-cpu` | A14 | Publicada el 2026-12-28 |
| 3 | A21 | `feat/guia-a21-chat` | A14 | Publicada el 2026-12-28 |
| 3 | ML06 | `feat/guia-ml06-neo4j` | ML04 | Publicada el 2026-12-28 |
| 3 | ML07 | `feat/guia-ml07-bandits` | ML04 | Publicada el 2026-12-28 |
| 4 | A22 | `feat/guia-a22-cuotas` | A14 | Publicada el 2026-12-28 |
| 4 | A23 | `feat/guia-a23-whatsapp` | A09 | Publicada el 2026-12-28 |
| 4 | ML08 | `feat/guia-ml08-ab` | ML04 | Publicada el 2026-12-28 |
| 5 | A24 | `feat/guia-a24-twitter` | A09 | Publicada el 2026-12-28 |
| 5 | A25 | `feat/guia-a25-docs` | A11 | Publicada el 2026-12-28 |
| 5 | A26 | `feat/guia-a26-cdn` | A11 | Publicada el 2026-12-28 |
| 6 | C1 | `feat/guia-c1-pagos` | A15, A28 | Publicada el 2026-12-29 |
| 6 | C2 | `feat/guia-c2-pedidos` | A15, A28 | Publicada el 2026-12-29 |
| 6 | ML09 | `feat/guia-ml09-feed` | ML04 | Publicada el 2026-12-29 |

## 2. Encargo común de cada agente

**Alcance.** Lo que promete la entrada de la guía en `assets/js/data/projects.data.js` (`excuse`, `learn`, `stack`,
`mods`). Las ML suman su sección de `PLAN_ML_GUIAS.md`. Se leen los módulos de `mods` para enlazar secciones exactas.

**Archivos permitidos,** y ningún otro:

- `proyectos/<id>-<slug>.html`
- `assets/js/data/projects/<id>.data.js`
- `borradores/<id>src/` (el código fuente de la guía) y `borradores/g/<id>*.py` (los generadores)

`projects.data.js`, `glossary.data.js`, `proyectos.html`, `CLAUDE.md`, `PROGRESO.md` y las páginas ya publicadas son
del líder. Lo que haga falta ahí se pide en el informe final.

**Reglas de contenido.** Las de `CLAUDE.md`: "De las guías de proyectos" para las A y las C (con `#hilos`), y "De los
tutoriales de AI Engineering" más la sección 1 de `PLAN_ML_GUIAS.md` para las ML. Además:

- Cada guía funciona sola: trae completos todos sus archivos, también los que otra guía ya tenga.
- "Cómo conectar" nombra solo guías anteriores y ya publicadas.
- Cada decisión, cada falla provocada y cada estructura de datos lleva su figura SVG.
- Ninguna cifra ni salida inventada. Lo calculable va con su cuenta; lo documentado, con `badge--doc`.
- Las versiones se verifican en la fuente oficial el día en que se escriben, y se anota la fecha.
- Los compose llevan `name`, imágenes fijadas, puertos en `127.0.0.1` y un healthcheck por servicio.

**No se ejecuta la guía.** Ni contenedores, ni Maven, ni `uv`, ni las pruebas de la guía, ni servidores.

**Herramientas.** `tools/mkguide.py`, `tools/seqdiag.py`, `borradores/lib.py` y los generadores `borradores/g/ml04*.py`.

**Pruebas,** con el puerto propio en `SD_CDP_PORT`:

```bash
node tools/test/test-page.mjs <salida> ../proyectos/<archivo>
node tools/test/links.mjs proyectos/<archivo>
node tools/test/quiz-bias.mjs assets/js/data/projects/<id>.data.js
python -m pytest tests/containers -q
```

Más `ast.parse`, `tomllib` y el análisis de XML, YAML y JSON sobre los fuentes, y capturas en claro, oscuro y 390 px.

**Hooks.** `guard.py` bloquea un comando de shell que nombre los tests bloqueados o un `conftest.py` y además escriba o
redirija. Esos archivos se crean con Write. Un bloqueo se reporta, no se rodea.

**Cierre.** Commits granulares en la rama propia, sin push ni PR. El informe dice qué se verificó, qué no, y qué hace
falta en los archivos compartidos (glosario, versiones, promesas que se cierran).

## 3. Ficha de cada guía

Todas llevan 8 decisiones guiadas. Las A y las C suman `#hilos` con sus fallas de concurrencia en JUnit. El stack más
reciente de Java está en A28. "Fallas" son las que se provocan en "Cómo comprobar".

- **ML05** (`ml05-ranker.html`; M43, M46). El código está hecho en `borradores/ml05src/`: se revisa, no se reescribe.
  Usa MovieLens, no RetailRocket. ASOF JOIN en DuckDB, LightGBM binario y LambdaMART, calibración isotónica, NDCG
  contra la línea base. Fallas: feature con fuga, skew de zona horaria, grupos desordenados.
- **A16** (`a16-busqueda.html`; M05, M30). PostgreSQL primero (tsvector, GIN, pg_trgm) y hasta dónde alcanza; después
  Elasticsearch desde un outbox (orden, duplicados, versión externa), analizador para español, autocompletado,
  relevancia, y reindexado con alias sin perder las escrituras que llegan mientras tanto. Fallas: Elasticsearch caído,
  evento repetido o en desorden, cambio de mapping. Hilos: indexar por lotes en paralelo.
- **A17** (`a17-cercania.html`; M04, M05). PostGIS con geography y GiST, `<->`, ST_DWithin y geocercas (ST_Contains es
  de geometry: conversión o ST_Covers), orden longitud-latitud, Redis GEO (no vence por miembro: resolver los
  desconectados) e historial en lotes. Fallas: coordenadas invertidas, repartidor fantasma, Redis caído, lote perdido.
  Hilos: el escritor por lotes.
- **A18** (`a18-kafka.html`; M07). KRaft, orden por clave, grupos y rebalanceo, lag, reprocesar desde un offset, qué
  garantiza el productor idempotente y qué no, topics de reintento (rompen el orden por clave), DLQ y reinyección,
  procesados en la misma transacción que el efecto. El cobro es simulado. Fallas: muerte entre el efecto y el commit
  del offset, mensaje venenoso, rebalanceo a mitad. Hilos: procesar una partición sin perder orden ni offsets.
- **A19** (`a19-gitops.html`; sin módulo; plantilla A07, sin contradecir SEC01, SEC02 y SEC04). Testcontainers en
  Actions, GHCR por digest, Trivy, permisos mínimos, acciones fijadas por SHA verificado, Argo CD en k3s sin abrirlo,
  digest nuevo sin bucle de CI, secretos fuera de Git, rollback con `git revert`. Fallas: prueba roja, imagen
  vulnerable, cambio a mano, versión sin readiness. Hilos: cierre ordenado con trabajo en vuelo.
- **A20** (`a20-inferencia-cpu.html`; M12 a M15). Ollama y Spring AI (verificar compatibilidad con Spring Boot 4), TTFT
  y tokens/s, prefill contra decode (el caché de prefijo falsea la medición), q4_K_M contra q8_0 con etiquetas reales,
  `OLLAMA_NUM_PARALLEL`, cold start con `keep_alive`, Gatling. Tablas de resultados vacías; memoria a mano. Fallas: sin
  memoria, cola llena, timeout. Hilos: N generaciones con hilos virtuales y Semaphore.
- **A21** (`a21-chat.html`; M16, M17, M20). Mensajes en PostgreSQL sin retener la conexión al generar, SSE por Gateway y
  Nginx sin buffering, cancelar hasta Ollama, qué se guarda de una respuesta cortada, ventana con resumen, títulos en
  segundo plano, salida del modelo con `textContent`. Fallas: buffering, cliente que se va, Ollama caído, doble envío.
- **A22** (`a22-cuotas.html`; M18, M19, M20). Reservar y reconciliar tokens en Redis con Lua, una generación a la vez con
  posición en la cola, 429 con Retry-After, router por largo del prompt, métricas en Prometheus. Fallas: proceso que
  muere con una reserva abierta, abandono en la cola, Redis caído, generación más larga que la reserva. Hilos: 10
  personas a la vez contra la misma cuota.
- **A23** (`a23-whatsapp.html`; M29). WebSocket en varios pods de k3s, registro de sesiones en Redis, buzón,
  enviado/entregado/leído, presencia con TTL, reconexión con jitter. Orden e idempotencia por id de mensaje. Fallas: pod
  que muere con sesiones, registro viejo, ack perdido, tormenta de reconexión. Hilos: escribir en una misma sesión.
- **A24** (`a24-twitter.html`; M30). Ids Snowflake (reloj que retrocede, id de worker), fan-out en escritura con Redis
  Streams, híbrido para la cuenta famosa, contadores con write-behind, borrar y dejar de seguir. Fallas: worker que
  muere a mitad del fan-out, reloj atrás, contador perdido, timeline vacío. Hilos: Snowflake y fan-out en paralelo.
- **A25** (`a25-docs.html`; M31). `transform` de OT en Java con TP1 probado por propiedades, dueño por documento con lease
  y época (fencing en la escritura), log de revisiones con escritura condicional, snapshots en R2, cursores por
  WebSocket. Fallas: dos dueños, cliente atrasado, snapshot perdido, reconexión con operaciones pendientes. Hilos: el
  dueño como actor de un solo hilo.
- **A26** (`a26-cdn.html`; M28). `proxy_cache` con clave, stale-while-revalidate, `proxy_cache_lock`, purga (en Nginx
  libre no es nativa: decirlo y dar una alternativa real), Cache-Control y ETag, Worker con la Cache API (local a cada
  centro de datos). Fallas: respuesta privada en caché, clave sin variante, origen caído, estampida. Hilos: el origen
  bajo misses simultáneos.
- **C1** (`c1-pagos.html`; M27, Checkpoint A). Retoma V1 de `BLUEPRINT_PAGOS.md`: máquina de estados, ledger de doble
  entrada que la base obliga a sumar cero, webhooks HMAC con reintentos, conciliación diaria, réplicas con leer lo que
  escribiste. Solo modo de prueba. Fallas: pago duplicado, timeout con resultado desconocido, réplica atrasada, asiento
  descuadrado. Hilos: conciliación por lotes.
- **C2** (`c2-pedidos.html`; M04, M07, M29). Catálogo con búsqueda y caché, fotos con URLs firmadas, pago idempotente
  simulado, repartidor más cercano sin asignarlo dos veces, seguimiento por WebSocket con Pub/Sub entre pods, avisos por
  cola. Fallas: dos pedidos y un repartidor, pago repetido, pod caído, cola detenida. Hilos: la asignación concurrente.
- **ML06** (`ml06-neo4j.html`; M48, consulta en 48.8). Neo4j con la versión de GDS que le corresponde, ego-Facebook y un
  grafo sintético con semilla, vecinos comunes, Adamic-Adar, PageRank personalizado, tope del segundo salto, 10&#8239;% de
  aristas ocultas fuera de la proyección, la misma consulta con listas en Redis y filtros de privacidad. Fallas: nodo de
  grado enorme, fuga de aristas, bloqueo que se cuela, Redis viejo.
- **ML07** (`ml07-bandits.html`; M47, bucle en 47.7). Simulador con CTR oculto, azar y codicioso como línea base,
  epsilon-greedy, UCB1, Thompson, un contextual lineal, regret con varias semillas, propensión registrada (en Thompson se
  estima por simulación). Fallas: recompensa tardía, CTR que cambia, una sola semilla, propensión sin registrar.
- **ML08** (`ml08-ab.html`; M49). Potencia exacta y con 16 σ²/δ², A/B simulado con novedad y SRM, CUPED, IPS y SNIPS con
  Open Bandit Dataset y su propensión. Fallas: mirar antes de tiempo, SRM, unidad equivocada, pesos IPS enormes.
- **ML09** (`ml09-feed.html`; M50, M52). Redpanda, features en Redis, tres fuentes de candidatos, filtros, ranker LightGBM
  y re-ranking con un timeout por etapa que suma 200 ms, degradación a lo popular, OpenTelemetry y k6. Fallas: Redis
  caído, ranker lento, clave caliente, modelo nuevo en canary.

**Guías que se escriben a la vez.** Las 18 se escriben en paralelo y se fusionan en el orden de la tabla. Si una guía
nombra otra de esta lista que va antes, lo hace en texto plano y lo avisa: el líder pone el enlace al fusionar.

## 4. Revisión y merge, una guía a la vez

1. El líder revisa el diff. Las fallas vuelven al mismo agente; tras dos vueltas las arregla el líder.
2. `git merge origin/main` dentro de la rama, sin rebase.
3. Commit de publicación: `status: 'ready'`, `href`, `repoName`, glosario, `proyectos.html`, promesas, `CLAUDE.md`,
   `PROGRESO.md` y la tabla de arriba.
4. Pruebas otra vez sobre la rama integrada.
5. Push, PR a `main`, merge con el SHA revisado, y se comprueba el deploy antes de seguir con la siguiente.

## 5. Traspaso del 2026-12-28

> **Lote cerrado el 2026-12-29:** las 18 guías están publicadas, una por PR, del #22 (ML05) al de ML09. Lo que sigue es el registro de cómo estaba el lote antes de publicar. Los pasos 1 a 8 de ML05 y el final de A20 se leyeron después, sin fallas.

Las 18 guías están escritas y revisadas por el líder, cada una con commit local en su rama. No hay agentes en marcha.

- **Publicación:** `gh` ya tiene sesión; los PR se abren y se fusionan en el orden siguiente.
- **Orden de los PR:** primero `chore/preparar-lote-guias`; después ML05, A16, A17, A18, A19, A20, A21, ML06, ML07, A22, A23, ML08, A24, A25, A26, C1, C2 y ML09.
- **Pruebas:** la comprobación estática de los compose pasa sin fallas en las 18 ramas. Las de la página se repiten sobre cada rama integrada (sección 4).
- **Sin verificar:** el código de las guías no se compiló ni se ejecutó (regla del proyecto). No se leyeron línea por línea los pasos 1 a 8 de ML05 ni el final de A20. El modo oscuro no se miró en ML05, ML07 y A22.
- **Respaldo:** transcripts y temporales de los agentes, en `~/.claude/projects/C--Users-oskar-Desktop-ia-system-desing/respaldo-guias-2026-12-28/`.

Al publicar, además de lo habitual:

- `repoName`: `c1-pasarela` para C1 y `a17-cerca` para A17, por confirmar en `projects.data.js`; las demás usan el nombre del archivo.
- C2 nombra A17 y A18 en texto plano: convertirlas en enlaces.
- ML07 nombra ML08 como "(planeada)": ajustarlo al publicar ML08. Su `learn` empieza con "Próximamente": cambiarlo.
- ML06: enlazarla desde M48, sección 48.8.
- A18 pide términos de glosario: partición, rebalanceo, KRaft, productor idempotente y retención.
- Varias guías A y C mencionan la guía AH "Hilos en Java", que no está publicada: va en texto plano, sin enlace.
- La página de `proyectos/` es la fuente de verdad: algunos generadores de `borradores/g/` conservan texto anterior.
