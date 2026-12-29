# CLAUDE.md

Guía para trabajar en este repositorio. Aquí va lo estable: reglas, componentes, herramientas y estructura. Lo que cambia (qué está hecho, qué está en pausa, dónde quedó el trabajo) vive en `PROGRESO.md`, y el currículo completo en `PLAN.md`.

## El proyecto

Curso web en español de diseño de sistemas reales:

- **Parte I:** fundamentos de sistemas distribuidos (M00–M11 y el Checkpoint A).
- **Parte II:** de un LLM a ChatGPT (M12–M26, el mapa gigante y el Checkpoint B).
- **Parte III:** casos de estudio: Stripe (M27), Cloudflare (M28) y WhatsApp (M29). La Fase 2 suma Twitter (M30), Google Docs (M31) y el Checkpoint D (diseña un Slack), que la cierra.
- **Parte IV:** ciberseguridad (M32–M38 y el Checkpoint E): firewalls, hardening de Linux, operación de SysAdmin, seguridad en bases de datos, criptografía, nube segura y Active Directory. Publicados M32 (firewalls), M33 (hardening de Linux), M34 (operación de SysAdmin), M35 (seguridad en bases de datos), M36 (criptografía desde cero), M37 (arquitecturas seguras en la nube) y M38 (Active Directory, cómo se ataca y cómo se defiende), más el Checkpoint E, que cierra la parte. La Parte IV está completa. Cuenta para el progreso. Plan detallado en `PLAN_SEGURIDAD.md`. Currículo en `PLAN.md`.
- **Parte V:** manejo de pagos (M39 en adelante), del lado del comercio que cobra: las intuiciones de diseño (tablas, idempotencia, locks, webhooks, implementación propia y seguridad), no el código, que está en las guías A15, A27 y A28. Publicado M39 (manejo de pagos); M40 y M41 están propuestos en `PLAN.md`. Cuenta para el progreso.
- **Parte VI:** ML System Design, sistemas de recomendación (M42–M53 y el Checkpoint F): método y métricas, datos, modelos clásicos, recuperación, ranking, exploración, grafos y amigos, experimentos, serving, engagement responsable y dos casos con mapa. Va al final de la ruta, después de la Fase 2, y cuenta para el progreso. Publicados M42 (el método de ML System Design), M43 (datos, eventos y features), M44 (modelos clásicos: popularidad, contenido y filtrado colaborativo), M45 (recuperación a escala: dos torres y búsqueda vectorial) M46 (ranking: del modelo lineal al multi-tarea), M47 (re-ranking y exploración), M48 (grafos y amigos), M49 (experimentos), M50 (serving), M51 (engagement responsable), M52 (un feed de video corto) y M53 (recomendar productos), más el Checkpoint F, que cierra la parte. La Parte VI está completa. Plan en `PLAN_ML_SYSTEM_DESIGN.md`, guías prácticas ML00–ML09 en `PLAN_ML_GUIAS.md` (como `mlTracks`): publicadas ML00 (el laboratorio de recomendación), ML01 (la línea base: lo popular, bien medido) y ML02 («comprados juntos» con filtrado colaborativo ítem a ítem) y ML03 («para ti» con factorización implícita) y ML04 (candidatos con dos torres, FAISS y pgvector) y ML05 (un ranker con LightGBM y features sin fugas) y ML06 (personas que quizás conozcas, con Neo4j) y ML07 (explorar con bandits) y ML08 (un A/B y una evaluación contrafactual) y ML09 (un feed de punta a punta en 200 ms): la serie está completa. Siguen las reglas de los tutoriales de AI Engineering, sin los dos modelos a la par: cada guía se mide con el laboratorio de ML00 contra la línea base de ML01.
- **Parte VII:** Blue Team y DevSecOps (M54–M61 y el Checkpoint G): threat modeling, AppSec en el ciclo de vida, cadena de suministro, contenedores y Kubernetes, gestión de vulnerabilidades, detection engineering y el SOC, respuesta a incidentes y forense, y seguridad de red y del correo, todo defensivo y sobre un mismo sistema de ejemplo, "Tienda Norte". Publicados M54 a M61 y el Checkpoint G (`checkpoint-g.html`, el programa de seguridad del primer año de una startup), que cierra la parte. La Parte VII está completa. Va después de la Parte VI y cuenta para el progreso. Plan en `PLAN_DEVSECOPS.md`. Guías SEC00–SEC08 (serie `secTracks` en `projects.data.js` con `series: 'sec'`, dibujada en `[data-sec-tracks]` de `proyectos.html#devsecops`): publicada SEC00 (el laboratorio: Tienda Norte mínima en FastAPI, PostgreSQL y Nginx, y Wazuh 4.14.10 en un solo nodo que lee sus logs JSON por volúmenes de solo lectura) y SEC01 (un pipeline de GitHub Actions con cinco jobs: pytest del formato del log, gitleaks, Semgrep con reglas propias, Trivy y ZAP baseline, con excepciones que vencen) y SEC02 (SBOM con Syft, Grype antes de subir, firma sin llaves con cosign, provenance de GitHub y un despliegue que solo levanta la imagen verificada por digest; pide el repositorio público), SEC03 (Terraform con un plan sin cuenta en cada pull request, Checkov con una lista corta y reglas propias en Rego v1 con Conftest) y SEC04 (k3s con Pod Security restricted, una ValidatingAdmissionPolicy con las imágenes permitidas por digest, la firma exigida con un ImageValidatingPolicy de Kyverno, NetworkPolicy que niegan todo y Falco con una regla propia) y SEC05 (reglas Sigma con correlaciones probadas con pySigma y SQLite en un job del pipeline, la prueba de pares con el XML de Wazuh, Falco en Wazuh, alertas de silencio por fuente y emulaciones solo contra el laboratorio) y SEC06 (auditd y osquery 5.24.1 en Wazuh, un incidente jugado con guion, contención con `pause`, evidencia con hash y custodia, línea de tiempo en UTC y postmortem) y SEC07 (cuatro señuelos, una cuenta, un token en el repositorio, una vista de PostgreSQL con `RAISE LOG` en un log JSON y un archivo vigilado por auditd, cada uno con su regla de nivel 12, su par en Sigma y su emulación) y SEC08 (un agente de triaje en LangGraph que lee el indexer y la API del manager, propone una de tres acciones con Claude o Ollama, pone la alerta entre etiquetas escapada y pausa la API solo después de un `interrupt`, con clave de idempotencia en SQLite, pytest sin modelo y pass^k): la serie está completa. Siguen la estructura de los tutoriales de AI Engineering sin los dos modelos; cada técnica se provoca solo contra el laboratorio propio y termina en la alerta o el control que la ve. Las demás guías reutilizan la carpeta `sec-lab/` con `tienda-norte/` y `wazuh-docker/` lado a lado.
- **Parte VIII:** AI Engineering, modelos, harnesses y agentes (M62–M72 y el Checkpoint H): la pila de un agente, tool calling por dentro, anatomía y elección de un harness, permisos y sandbox, extensiones, context engineering, orquestadores (DeepSec), open weights, jailbreak y red teaming (solo conceptual y defensivo) y evals de agentes. Publicados M62 (la pila de un agente), M63 (tool calling por dentro), M64 (anatomía de un harness), M65 (elegir un harness), M66 (permisos, sandbox y autonomía), M67 (extender un harness), M68 (context engineering y memoria) M69 (orquestadores: agentes que lanzan agentes), M70 (modelos open weights y serving propio), M71 (jailbreak, injection y red teaming) y M72 (evals de agentes), más el Checkpoint H, que cierra la parte. La Parte VIII está completa. Plan en `PLAN_AI_ENGINEERING.md`, con las guías IA07 e IA08 propuestas. Cuenta para el progreso.
- **Parte IX:** seguridad web, del navegador al servidor (M73–M85 y el Checkpoint I): el navegador por dentro, origen y cookies, CORS, CSRF, XSS, CSP y cabeceras, inyecciones, control de acceso, sesiones, archivos y SSRF, otros ataques, renderizado y Next.js, y WebAssembly, con ejemplos en PHP sobre el proyecto del usuario (`C:\xampp\htdocs\SistemaControlPracticas`). Publicados M73 (el navegador por dentro), M74 (origen, sitio y cookies), M75 (CORS a fondo), M76 (CSRF), M77 (XSS y el DOM), M78 (CSP y cabeceras), M79 (inyecciones), M80 (control de acceso roto), M81 (autenticación y sesiones), M82 (archivos, SSRF y redirecciones), M83 (otros ataques), M84 (modelos de renderizado: PHP, SPA y Next.js) y M85 (WebAssembly), más el Checkpoint I, que cierra la parte. La Parte IX está completa. Guías WEB00–WEB10 (PHP 8.3 sobre el repositorio del usuario, serie `webTracks` en `projects.data.js` con `series: 'web'`, dibujada en `[data-web-tracks]` de `proyectos.html#seguridad-web`): publicadas WEB00 (el laboratorio), WEB01 (lo que no debe verse), WEB02 (sesión y login), WEB03 (CSRF), WEB04 (CORS), WEB05 (XSS en el feed), WEB06 (control de acceso), WEB07 (inyecciones), WEB08 (subir el CV y SSRF) y WEB09 (cabeceras) y WEB10 (carreras y lógica de negocio): la serie está completa. Siguen las reglas de las guías de proyectos sin la sección `#hilos`, y cada una trae su página atacante en `C:\xampp\htdocs\atacante` y un script `lab/webNN.ps1` con lo que tiene que salir. Plan, auditoría del proyecto y guías en `PLAN_SEGURIDAD_WEB.md` (WEB11 y WEB12 no están aprobadas). Regla: todo se prueba solo contra el laboratorio propio en localhost, con payloads mínimos, sin evasión de WAF, y cada ataque termina en su mitigación. Cuenta para el progreso.
- **Aplicación de conocimiento** (`proyectos.html` y `proyectos/`): tutoriales en Java y Spring Boot para construir lo de cada módulo, y al final de la página los tutoriales de AI Engineering, en Python (publicados IA00, IA01, IA02, IA03, soporte que reembolsa, IA04, revisor de pull requests por MCP, e IA05, preguntas a la documentación con evals). Cada guía es una página en `proyectos/`, generada con `tools/mkguide.py`. Las reglas están en "De las guías de proyectos" y "De los tutoriales de AI Engineering".

Es un sitio estático de HTML, CSS y JS vanilla, sin build ni dependencias. Funciona con doble clic (`file://`) y se publica en GitHub Pages con cada push a `main` (`.github/workflows/static.yml`).

Quien lo usa habla español y tiene nivel backend intermedio (REST, SQL, Docker). Pidió profundidad con números reales, mapas explorables con escenarios animados, quizzes con progreso, estilo Apple y cada término técnico de nivel medio enlazado a donde se explica.

## Antes de empezar

1. Lee `PROGRESO.md`: estado, pendientes y el pedido vigente.
2. Abre el módulo publicado más parecido al que vas a hacer y copia su estructura: `modules/m15-motores-inferencia.html` para la Parte II, `modules/m29-whatsapp.html` para un caso de estudio con mapa. Lee también el módulo anterior y el siguiente en la ruta, para encadenar los ejemplos.
3. Si vas a tocar un módulo de la Parte II, revisa `REFACTOR_JR.md`: las secciones que figuran como hechas a nivel Jr no se vuelven a tocar, y cada sección nueva que se simplifique se anota ahí.
4. Actualiza `PROGRESO.md` al terminar cada módulo. Si el uso del plan se acerca al 95 %, deja `PROGRESO.md` al día y detente.
5. No hagas commits ni push salvo que el usuario lo pida.

## Cómo trabaja Claude en este proyecto

- **Caveman, siempre en el chat.** Usa la skill `caveman:caveman` en nivel `full` en todas las respuestas del chat; si no está activa, actívala con `/caveman full`. Frases cortas, sin relleno, con los términos técnicos, rutas, comandos y errores exactos. Vale solo para el chat: las páginas del curso, `PROGRESO.md`, `CLAUDE.md`, los commits y los comentarios del código van en prosa normal. Las advertencias de seguridad y las acciones irreversibles se escriben en prosa clara.
- **RTK para los comandos.** Sigue `~/.claude/RTK.md`: la salida de los comandos llega condensada y se trata como completa. Corre los comandos normalmente y agrupa los relacionados en una sola llamada. Repite un comando como `rtk proxy <cmd>` solo si su resultado no sirve: vacío cuando se esperaba salida, contradictorio con su código de salida o ilegible.

## Reglas que no se rompen

### Técnicas
- **Todo funciona con `file://`:** solo `<script src>` clásicos. Nada de `type="module"`, `import`, `fetch`, CDN ni fuentes descargadas.
  - **Única excepción: la copia en Google Drive** (`core/drive.js`, que `nav.js` carga en todas las páginas). Usa `fetch` a las APIs de Google solo en `https` o `http://localhost`; con `file://` carga igual y el panel explica que no está disponible. Flujo implícito en una ventana emergente (Google no canjea un code sin `client_secret` para un cliente Web), vuelta en `oauth-drive.html` (CSP en `<meta>`, sin scripts inline) por `BroadcastChannel('sd-drive')`, token solo en memoria, alcance `drive.appdata` y unión idempotente al sincronizar. Lo explica `drive.html`, con sus debilidades. Si cambia el formato de `sd-course-v1` o `sd-projects-v1`, actualiza `mergeCourse`/`mergeProjects` y su limpieza.
- **Los datos son archivos `.js`** que se registran con `SD.defineQuiz`, `SD.defineGlossary` y `SD.defineMap`, o con `SD.data.x = …`.
- **`localStorage` siempre dentro de `try/catch`** (ver `core/progress.js`): en modo privado el curso sigue funcionando con estado en memoria.
- **Colores solo con tokens** (`var(--label)`, `var(--l-gpu)`…). Nada de hex en JS, SVG ni HTML. La paleta de capas `--l-*` está validada contra daltonismo en claro y en oscuro: no agregues tonos sin revalidarla.
- **Estados reservados:** `--ok`, `--warn` y `--fail`, siempre acompañados de texto o de un icono.
- **Anclas e ids:** no pueden empezar con un dígito (`#3ds` rompe `querySelector`; se usó `#sca`).

### De las guías de proyectos (`proyectos/`)
- **Son tutoriales precisos y funcionales, guiados de principio a fin.** Cada guía trae todos los archivos completos (`pom.xml`, `compose.yaml`, `application.yaml`, SQL, clases, pruebas y scripts), todas las configuraciones y todos los comandos, en el orden en que el lector los necesita. Lo único que no se guía es preparar el entorno de Java (JDK, IDE, Docker instalado).
- **Claude escribe las guías, no las ejecuta.** No crea proyectos ni código para compilar en la máquina del usuario, no levanta servidores y no corre contenedores, Maven, Gatling ni Kubernetes. Lo construye y lo mide el usuario siguiendo la guía; así también revisa lo que escribió Claude.
- **Sin ejecutar no hay mediciones nuevas.** La guía dice qué comando correr y qué tiene que aparecer en la salida (qué pasa, qué error sale, qué número comparar) y deja que el lector anote los suyos. Nunca se inventan cifras ni salidas. Lo que se puede calcular a mano se muestra con la cuenta, y lo que viene de documentación lleva `badge--doc`. Las cifras que ya están publicadas en A00–A07 se midieron antes de esta regla y se conservan.
- **Lo que sí se usa** son las herramientas de la página: `tools/mkguide.py` para generarla, y `test-page.mjs`, `links.mjs` y `shots.mjs` para revisarla (abren la página en Chrome con `file://`, sin servidor).
- El orden de las secciones es fijo: la excusa con una figura, los endpoints, las dependencias de Maven con su propósito, la infraestructura comentada, el paso a paso (cada paso con La decisión, Lo que descartas y Qué puede salir mal), las decisiones guiadas, cómo comprobarlo (pruebas, Gatling y fallas provocadas), la versión con hilos, tu repositorio y, al final, cómo conectar.
- **La versión con hilos (`#hilos`).** Toda guía A trae, después de "Cómo comprobar que funciona", una sección "La versión con hilos": el mismo caso resuelto con concurrencia explícita donde aporta (llamadas en paralelo, workers, lotes), frente a la versión tradicional del paso a paso, que queda igual. Lleva los archivos que cambian completos, las fallas de concurrencia que le tocan provocadas con JUnit (`CountDownLatch` o `CyclicBarrier`, N hilos a la vez, timeout para el deadlock) y la comparación entre las dos versiones. Usa solo APIs estables (`ExecutorService` con hilos virtuales, `CompletableFuture`, locks, `Atomic*`, `Semaphore`; nada en preview). La teoría no se repite: se enlaza a la guía AH "Hilos en Java" (race conditions, deadlock y Coffman, Java Memory Model, pools e hilos virtuales).
- **Tu repositorio:** la lista de comprobación, el enlace al repositorio del lector (opcional) y el botón "Marcar como terminado". El proyecto se termina al marcar todas las comprobaciones o con el botón. Si la guía tiene `repo` en `projects.data.js`, es el repositorio oficial: la caja lo muestra y no pide uno propio.
- **A00 sale del repositorio oficial del autor** (`repo` en `projects.data.js`): el código se copia tal cual, con su arquitectura en capas, y la guía lo explica; los comandos los escribe la guía. Las pruebas y el CI se explican desde cero, sin suponer que el lector los sabe escribir, y cada falla provocada dice por qué importa en un sistema real.
- Cada proyecto funciona solo. "Cómo conectar" va al final y solo nombra proyectos anteriores en la lista, nunca posteriores, con enlaces a los módulos y al glosario (`../glosario.html#t-<id>`).

### De los tutoriales de AI Engineering (`proyectos/iaNN-*.html`)
- **Mismas reglas que las guías de Java:** todos los archivos completos, Claude los escribe y no los ejecuta, y nunca se inventan cifras ni salidas. Las dependencias son de `pyproject.toml` en lugar de Maven, y "cómo comprobar" suma evals con pass^k a las pruebas y las fallas provocadas. Estas reglas no cambian nada de las guías de Java.
- **Orden de secciones propio** (ids fijos): la excusa con la figura de arquitectura y la tabla de sus flechas (`#excusa`), Antes de empezar (`#antes`), los endpoints, las dependencias, la infraestructura, el paso a paso, El viaje de un dato (`#viaje`), las decisiones guiadas, cómo comprobar, Limitaciones (`#limitaciones`), tu repositorio y cómo conectar.
- **Nivel Jr, sin suponer nivel.** El lector puede no haber usado Python, Docker ni Ollama. IA00 es la introducción y presenta las herramientas y las piezas de un agente; las demás la enlazan cuando usan algo de ella, pero funcionan solas. Concretamente:
  - **La excusa** cierra con la figura de arquitectura (`figure[data-arch]`, cada caja con `data-part`) y una tabla de flechas: #, De → a, Protocolo y formato, Ejemplo, Con qué permiso. Después, un párrafo con las fronteras (qué sale de tu máquina, con qué rol entra a la base).
  - **Antes de empezar** trae una lámina de términos (`ol.plate-key`), qué hay que tener instalado con cómo comprobarlo, y un `h3` (`ae-*`) por concepto nuevo, con analogía, figura y enlace al módulo que lo explica.
  - **Cada archivo es un recorrido:** una `div.file-card[data-where]` (Qué hace, Quién lo usa, Qué entra, Qué sale; `data-where` nombra los `data-part` que se resaltan en la miniatura), antes del código, un `div.pseudo` con lo que hace el archivo en palabras (pseudocódigo numerado), el código en bloques de hasta 25 líneas (salvo un árbol de carpetas) con marcas `# (N)` o `-- (N)` en línea propia, y debajo de cada bloque un `ol.code-key` que explica cada marca. Las marcas son correlativas en todo el archivo.
  - **Ayudas dentro del recorrido:** `callout--def` "Python de por medio" para la sintaxis que el lector no conoce, `callout--try` "Pruébalo ahora" con el comando y lo que debe aparecer, y `callout--fail` "Errores típicos" con `ul.pj-errs` (el error exacto y su arreglo).
  - **El archivo entero** va al final del recorrido en `details.solution.file-full`, con su `pre[data-file]`, para copiarlo de una vez. Un archivo de pocas líneas puede ir solo, sin bloques.
  - **Hitos.** Los pasos se agrupan en tres hitos (`aside.hito#hito-N`, con título, tiempo, qué se logra y la lista de sus pasos). Cada hito cierra con un `aside.callout.callout--done` "Qué ya funciona": la lista de lo logrado, un comando y lo que tiene que aparecer. El último va antes de `#limitaciones`.
  - **Mapa de cada paso.** Debajo del `h3` de cada paso (y de cada sección de cómo comprobar) va un `div.step-map[data-where]` con Entra, Sale, Cambia, Concepto nuevo (enlace a su `ae-*`) y Tiempo; `data-where` resalta las piezas en una miniatura de la figura de arquitectura. Un paso que no hace falta para terminar lleva `badge--opt` "Opcional" y dice por qué.
  - **Fichas de concepto.** Los conceptos centrales llevan una ficha SVG con las mismas cajas en el mismo orden: Qué entra, Qué hace, Qué sale, un Ejemplo en monoespaciada, Qué falla sin él y Dónde vive (archivos y paso). Se generan con `ficha()`.
  - **Analogías.** Cada `ae-*` lleva un `callout--analogy` debajo del título.
  - **Predice la salida.** Antes del "Pruébalo ahora" de cada paso, un `div[data-exercise="iaNN-p-…"]` con una sola pregunta, definido con `SD.defineExercise` y `kind: 'predict'` en `data/projects/iaNN.data.js`. La respuesta sale del código de la guía (un valor por defecto, un `WHERE`, una regla de redondeo), nunca de una ejecución inventada. Cuenta para `quiz-bias.mjs`.
  - **El viaje por adelantado.** Al final de `#excusa`, un `h3#excusa-viaje` con una versión corta del diagrama de secuencia; la completa sigue en `#viaje`.
  - **Lo que viene de las guías anteriores.** A partir de IA01, un `h3#ae-repaso` al principio de `#antes` con una figura de tarjetas (lo que se vio y cómo vuelve) y una tabla de enlaces a cada sección de origen.
  - **Anexos.** Lo que el lector necesita copiar pero no entender para seguir (la víctima de IA01, la semilla de IA02) va como caja negra en su paso, con una figura de qué entra y qué sale, y su recorrido completo en un `h2#anexo-*` después de "Cómo conectar". Mover a un anexo no quita nada: el paso enlaza al anexo y el anexo vuelve al paso.
  - **El Python que vas a ver.** IA00 tiene una sección con un `h3` por idea de Python (`py-tipos`, `py-decoradores`, `py-with`, `py-yield`, `py-async`, `py-typeddict`, `py-pydantic`), cada uno con figura. Los "Python de por medio" de las demás guías enlazan al suyo.
  - **Glosario.** Los términos propios de la serie van en el bloque `ia-*` de `glossary.data.js` (`ia-estado`, `ia-reducer`, `ia-checkpoint`, `ia-interrupt`, `ia-pass-k`, `ia-spotlighting`).
  - **Una página por guía.** Una guía larga no se parte en varias páginas: el progreso, el enlace al repositorio y las comprobaciones se guardan por página. Se ordena con hitos, mapas y anexos.
  - **El viaje de un dato:** un diagrama de secuencia (`tools/seqdiag.py`) del caso principal y una tabla Paso, De → a, Qué viaja, Dónde queda.
  - **Limitaciones:** lo que no hace, dónde se rompe, riesgos que quedan, costo y latencia con la cuenta a mano (los supuestos se dicen como supuestos), y qué cambia en producción.
- **Las figuras y los recorridos se generan con scripts de Python** en el scratchpad (helpers `walk()`, `figure()`), y la página se edita después con scripts que comprueban `s.count(viejo) == 1`. Una vez publicada, la página en `proyectos/` es la fuente de verdad.
- **Python 3.13 con uv, LangGraph y LangChain 1.x.** Las versiones se verifican antes de escribir y se fijan con `==`; la sección de tutoriales en `proyectos.html` tiene la tabla de versiones con su fecha, y se actualiza cuando cambian.
- **Dos modelos a la par:** Claude por API y uno local en Ollama, con `init_chat_model` y una variable de entorno (`GUARDIA_MODELO` en IA01). Cada paso dice qué comparar entre los dos (aciertos, pasos, tokens, segundos, costo).
- **Cada tutorial levanta su víctima** en Docker Compose (un sistema que se rompe de verdad, con métricas, logs y una base) y trae un script que provoca las fallas. Nada de herramientas con datos de mentira.
- **El grafo se prueba sin modelo:** pytest con un modelo falso que responde con un guion, sin red ni tokens. Lo que hace el modelo se mide aparte, con evals que repiten cada caso.
- **Leer es libre, actuar se aprueba:** las herramientas con efecto pasan por un `interrupt` y llevan una clave de idempotencia; los permisos los impone la base o el servicio, no el prompt.
- **Revisión sin ejecutar:** el código se escribe en el scratchpad y se revisa con `ast.parse` (Python) y `tomllib` (TOML). No se corren pip, uv, pytest, Docker ni servidores.
- **Datos:** la lista está en `SD.data.projects.aiTracks` (misma forma que `tracks`), que `projects.js` dibuja en `[data-ai-tracks]` (las guías de ML System Design van en `mlTracks`, `[data-ml-tracks]` y `series: 'ml'`); `project-state.js` los marca con `series: 'ia'` y `project-guide.js` mantiene el anterior/siguiente dentro de la serie. Las decisiones guiadas van en `data/projects/iaNN.data.js` con `SD.defineExercise('iaNN-…')`.
- "Cómo conectar" nombra primero los tutoriales anteriores de la serie y, de forma opcional, las guías de la serie A que se juntan con este.

### De contenido
- **Diagramas primero.** Quien usa el curso aprende de forma visual. Todo lo que se pueda explicar con un diagrama se explica con uno: cada fase, flujo, estructura de datos, forma de un tensor, línea de tiempo o comparación lleva su figura SVG (o un widget animado), y el texto la acompaña en lugar de reemplazarla. Si algo parece difícil de dibujar, se intenta igual (una rejilla, una pila de capas, dos líneas de tiempo lado a lado) antes de dejarlo solo en prosa. Vale para los módulos, los mapas, las guías de `proyectos/` y las ampliaciones de páginas publicadas.
- Español con tú, sin voseo. Los términos técnicos quedan en inglés y se definen la primera vez que aparecen.
- **Números:** punto decimal (`99.9`), miles con espacio fino (`128 000`; `SD.fmt.num` lo hace solo) y `&#8239;` antes de `%` (`99.9&#8239;%`).
- **Honestidad:** toda afirmación sobre una empresa o un producto real lleva `<span class="badge badge--doc">Documentado</span>` si tiene fuente pública, o `<span class="badge badge--ref">Diseño de referencia</span>` si es una reconstrucción razonada. Las cifras se verifican y los ejemplos resueltos se comprueban con un cálculo.
- El código de ejemplo va en Python en la Parte II; también se usan bloques JSON, HTTP, SSE y SQL.
- **Cada módulo trae:** objetivos, secciones numeradas, quiz (se aprueba con 70 %), ejercicio de diseño con solución plegable (estático o guiado) y checkpoint.

### Conexión entre módulos
Los módulos forman un currículo encadenado, no artículos sueltos. Cada módulo nuevo, y cada ampliación de uno publicado, cumple estas reglas:

- **Recupera el contexto antes de planear.** Lee:
  - la fila del módulo en `PLAN.md`;
  - en `PROGRESO.md`, el pedido vigente y los indicios que se dejaron para ese módulo;
  - los planes anteriores de `~/.claude/plans/` que lo mencionen.

  Después busca las promesas que otros módulos ya hicieron sobre él, con `grep -n "MNN" modules/*.html` (por ejemplo, "el tope de gasto se lleva con el metering (M21)").
- **Planea en detalle antes de escribir.** El plan junta todo eso y trae:
  - las secciones con su id;
  - las figuras, los widgets, el mapa, el quiz, los ejercicios, los términos y las fuentes por verificar;
  - dos listas: las promesas que cumple el módulo y las secciones anteriores que retoma.
- **Conecta en lugar de repetir.** Un concepto ya explicado se retoma con un enlace a la sección exacta, como `<a href="m18-cuotas-tokens.html#una-vez">M18</a>`, y una frase de recordatorio; después se extiende, sin volver a explicarlo. Los ejemplos se encadenan: se reutilizan los números y los casos anteriores cuando sirven (las 125 réplicas de M19, el ledger de M27).
- **Cierra las promesas al publicar.** Las menciones "(MNN)" en texto plano de los módulos anteriores pasan a ser enlaces a la sección exacta. A un módulo no publicado se lo nombra en texto plano, nunca con un enlace.
- **Deja indicios:**
  - dentro del módulo, una mención "(MNN)" donde el tema sigue en un módulo posterior;
  - en `PROGRESO.md`, un bloque "Siguiente" para los dos módulos que vienen, con el esbozo de secciones, los prerrequisitos, los widgets, los términos candidatos (revisados contra los ids que ya existen) y las fuentes por verificar.
- **Revisa el glosario.** Si el módulo explica a fondo un término creado en otro módulo, su `deep` pasa a la sección nueva.

Las guías de `proyectos/` tienen su propia regla de conexión: "Cómo conectar", en "De las guías de proyectos".

### De diseño (Apple HIG)
- Tipografía del sistema. El modo claro u oscuro sigue al sistema, sin interruptor propio.
- El vidrio va solo en la barra superior y en el sidebar; el contenido usa superficies sólidas.
- Objetivos de 44 px en pantallas táctiles. Nada desborda la página a 390 px: las figuras se desplazan dentro de su marco (`min-width: 640px`).
- Sin mayúsculas sostenidas en etiquetas y sin decoración que no informe. La numeración solo se usa en secuencias reales.

### Términos del glosario
- La definición se marca con `<dfn data-term="id">`. `glossary.js` enlaza solo la primera mención de cada término por sección `h2`.
- Cada término nuevo lleva `deep: 'mNN#ancla'`, la sección donde se explica a fondo. Si ese módulo no está publicado, el enlace va al glosario.
- Lo básico (caché, DNS, REST, timeout) lleva `basic: true` y no se enlaza. Las palabras ambiguas llevan `noauto: true` en el glosario, o `class="no-autolink"` en el elemento.
- Revisa con `node tools/test/links.mjs modules/<archivo>.html` que ningún término se enlace con otro sentido.

## Módulos en dos niveles

Un tema muy complejo puede dividirse en una versión esencial y una a fondo. Hoy están divididos M06 (M06 y M06.1) y M12 (M12 y M12.1). No dividas otro módulo sin que el usuario lo pida.

- **A fondo enfocada (M12.1).** M12.1 "Prefill y decode a fondo" es una variante: no repite todo M12, sino que profundiza en sus secciones 12.3 a 12.5 (el forward pass pieza por pieza, la atención, GEMM contra GEMV, el KV cache por dentro, FlashAttention, el costo por pieza, el paso mixto y el muestreo) y enlaza a M12 para lo demás. Su quiz y su ejercicio guiado son propios (`quizzes/m121.data.js`, `exercises/m121.data.js`). M12 conserva su contenido y suma los `level-switch` y los `more-link` a M12.1. Usa este formato cuando la versión esencial ya está publicada y el pedido es más profundidad en una parte.

- **Nombres.** La versión esencial conserva el id, la URL y el lugar en el progreso (`m06`, `m06-teoria-distribuida.html`). La versión a fondo es `mNN1` con número `MNN.1` (`m061`, `m061-teoria-distribuida-a-fondo.html`) y va en `course.data.js` justo después, con `kind: 'deep'`.
- **Qué hace `kind: 'deep'`.** No cuenta para el progreso (`SD.countable`), no entra en el anterior/siguiente de los demás módulos (su propio pager vuelve a la versión esencial y sigue con el módulo siguiente), aparece en la ruta con la etiqueta "opcional", y la portada lo omite del mapa y lo marca "Opcional" en la lista por partes.
- **La esencial:** entre 60 y 80 minutos, lo indispensable para seguir el curso, una analogía por concepto abstracto, figuras simples, quiz de 8 o 9 preguntas, ejercicio estático y checkpoint que cuenta. Cada sección cierra con `<p class="more-link">Para profundizar: …</p>`, que enlaza a la sección equivalente de la a fondo.
- **La a fondo:** todo el contenido, sin recortes, más contexto, analogías (`callout--analogy`), figuras y widgets, con quiz propio (las preguntas anteriores más las nuevas) y los ejercicios guiados. Lleva su propio checkpoint, que no cuenta.
- **Avisos.** Las dos páginas llevan un `level-switch` arriba (después del `header`) y otro abajo (después del checkpoint) que enlaza a la otra versión.
- **Reutilizar, no duplicar.** La esencial puede copiar figuras de la a fondo y reutiliza los widgets. Los datos de los ejercicios guiados se cargan solo en la a fondo.
- **Glosario.** Los términos avanzados llevan `deep` a la a fondo; los básicos que la esencial explica (en M06: CAP, PACELC, consistencia eventual y causal) siguen en la esencial. Los términos de la a fondo suman su id a `mods`. Los enlaces desde otros módulos a temas avanzados van a la a fondo.
- **Palabras con dos sentidos.** Si un término cambia de significado respecto de lo que el lector ya conoce (síncrono y asíncrono en programación contra en teoría distribuida), se presenta el cambio de paradigma antes de usarlo y se fija una convención para el resto de la página ("replicación con espera" y "replicación en segundo plano").
- **Al dividir,** actualiza `course.data.js`, el glosario, los enlaces entrantes, la estructura de este archivo, `PLAN.md` y `PROGRESO.md`, y corre `links.mjs` sobre todo el sitio.

## Cómo se agrega un módulo

1. **Contexto y plan.** Recupera el contexto, busca las promesas de otros módulos y escribe el plan detallado (ver "Conexión entre módulos").
2. **Fragmento.** Escribe el contenido en un archivo aparte (fuera de `modules/`), con esta cabecera:

   ```html
   <!--META {"id":"m17","num":"M17","file":"m17-api-streaming.html","title":"…","desc":"…",
     "part":"II. De un LLM a ChatGPT","mins":80,"prereq":"M02, M12","lead":"…",
     "css":["map.css"], "data":["data/maps/xx.data.js"], "scripts":["widgets/sim-x.js"], "quiz":true} -->
   ```

   `css`, `data`, `scripts` y `quiz` son opcionales; `"exercises": true` carga `data/exercises/<id>.data.js` y `core/exercise.js` para los ejercicios guiados. `<!--INCLUDE figura.svg-->` inserta un archivo relativo al fragmento.

3. **Página.** Genérala con `python tools/mkpage.py fragmento.html`, que escribe `modules/<file>`. Desde ese momento, la página en `modules/` es la fuente de verdad y se edita directamente.
4. **Quiz.** Créalo en `assets/js/data/quizzes/<id>.data.js` y corre `node tools/test/quiz-bias.mjs assets/js/data/quizzes/<id>.data.js` hasta que pase (ver "Quiz y checkpoint").
5. **Glosario.** Agrega los términos nuevos al final de `assets/js/data/glossary.data.js`, en un bloque `/* ---------- MNN: … ---------- */`. Todo `data-term` que uses tiene que existir.
6. **Publicación.** En `assets/js/data/course.data.js`, cambia `status: 'soon'` por `'ready'`. La ruta, el anterior/siguiente y la portada se actualizan solos.
7. **Pruebas.** Corre `test-page.mjs` y `links.mjs` (ver "Pruebas") y mira las capturas en claro, en oscuro y a 390 px.
8. **Traspaso.** Convierte en enlaces las menciones "(MNN)" que otros módulos hacían a este. Actualiza `PROGRESO.md` y deja el bloque "Siguiente" para los dos módulos que vienen.

## Componentes de uso general

Todos están en `assets/css/components.css`; los interactivos, en `assets/js/`. Copia el marcado tal cual.

### Estructura de la página

```html
<section class="objectives" data-toc="skip" aria-labelledby="obj">
  <h2 class="plain" id="obj">Al terminar podrás</h2>
  <ul><li>…</li></ul>
</section>

<h2 id="streaming"><span class="sec-num">17.3</span>Streaming con SSE</h2>
<h3 id="streaming-cancelar">Cancelar cuando el cliente se va</h3>
```

- El índice lateral se arma solo con los `h2` y `h3` del contenido. Si un encabezado no tiene `id`, se genera uno con `SD.slug`; conviene ponerlo a mano para que los enlaces desde otros módulos no se rompan. `data-toc="skip"` excluye un bloque.
- Al final de cada módulo van, en este orden: `<h2 id="comprueba">Comprueba lo aprendido</h2>`, `<div data-quiz="m17"></div>`, el ejercicio y `<div data-checkpoint="m17"></div>`.

### Callouts

```html
<aside class="callout callout--prod">      <!-- también: callout--fail, callout--tradeoff, callout--def -->
  <p class="callout-label">En producción real</p>   <!-- "Qué pasa si falla", "Trade-off", "Definición" -->
  <p>…</p>
</aside>
```

La tarjeta de definición completa (`callout--def`) suma `p.def-term` (con `span.def-en` para el nombre en inglés), `p.def-one` (la definición en una frase) y un `dl.def-rows` con Intuición, Ejemplo y "Por qué importa en producción". Hay un ejemplo en `m00-metodo.html` (percentiles).

### En simple (Parte II, nivel Jr)

```html
<aside class="callout callout--simple">
  <p class="callout-label">En simple</p>
  <p>De qué trata la sección, en dos a cuatro frases sin jerga.</p>
  <p class="jr-like"><b>Es como</b> una analogía cotidiana.</p>
  <dl class="jr-words"><dt>Término</dt><dd>definición en una línea.</dd></dl>
</aside>
```

Va justo después del `h2` y anticipa la sección sin reemplazarla. Lo llevan todas las secciones de la Parte II salvo M12, M14, M17 y 20.4 a 20.8 (registro en `REFACTOR_JR.md`).

### Analogía y cambio de nivel

```html
<aside class="callout callout--analogy">
  <p class="callout-label">Analogía</p>
  <p>Un puente desde algo cotidiano: un tren suizo, un grupo de chat, la tarjeta de un hotel.</p>
</aside>

<aside class="level-switch" data-toc="skip">          <!-- solo en módulos en dos niveles -->
  <p><b>Esta es la versión esencial.</b> …</p>
  <a class="btn" href="m061-teoria-distribuida-a-fondo.html">Ir a la versión a fondo (M06.1)</a>
</aside>
<p class="more-link">Para profundizar: <a href="…#ancla">…</a>, en M06.1.</p>
```

### Badges

```html
<span class="badge badge--doc">Documentado</span>
<span class="badge badge--ref">Diseño de referencia</span>
```

### Tablas

```html
<div class="table-wrap">
  <table class="t">
    <thead><tr><th>…</th></tr></thead>
    <tbody><tr><td>…</td><td class="r">1 024</td></tr></tbody>   <!-- .r: número alineado a la derecha -->
  </table>
</div>
```

### Endpoint

```html
<div class="endpoint">
  <div class="ep-head">
    <span class="ep-method" data-m="POST">POST</span>          <!-- GET, POST, PUT, PATCH, DELETE -->
    <code class="ep-path">/v1/chat/completions</code>
    <span class="badge badge--doc">Documentado</span>
  </div>
  <p class="ep-desc">Qué hace y quién lo llama.</p>
  <div class="ep-body">
    <p class="ep-sec">Request</p>
<pre data-lang="http"><code>…</code></pre>
    <p class="ep-sec">Respuesta 200</p>
<pre data-lang="json"><code>…</code></pre>
    <p class="ep-sec">Códigos de respuesta</p>
    <ul class="ep-responses">
      <li><span class="st st--2xx">200</span><span>…</span></li>   <!-- st--4xx, st--5xx -->
    </ul>
  </div>
</div>
```

### Esquema de una tabla de base de datos

```html
<figure class="schema">
  <figcaption class="schema-head">
    <code class="schema-name">messages</code>
    <span class="schema-chip">PostgreSQL</span>
    <span class="schema-chip">Partición: <b>conversation_id</b></span>
    <span class="badge badge--ref">Diseño de referencia</span>
  </figcaption>
  <div class="table-wrap">
    <table class="t t--schema">
      <thead><tr><th>Campo</th><th>Tipo</th><th>Restricciones</th><th>Para qué</th></tr></thead>
      <tbody><tr><td><code>id</code><span class="key">PK</span></td><td>…</td><td>…</td><td>…</td></tr></tbody>
    </table>                                       <!-- clave foránea: <span class="key key--fk">FK</span> -->
  </div>
</figure>
```

### Código

```html
<pre data-lang="python"><code>…</code></pre>      <!-- json | http | sse | sql | python | shell | js | java | php | html -->
```

`sd.js` resalta el código solo (`php` y `html` se sumaron con la Parte IX). `js` es JavaScript en los módulos (las guías de `proyectos/` usan `javascript`, que resalta `project-guide.js`). `shell` sirve para comandos y archivos de configuración (`sshd_config`, nftables, sysctl): resalta los comentarios con `#`, el prompt `$` y las cadenas. Dentro de `<code>` hay que escapar `&`, `<` y `>`.

### Figuras SVG

```html
<figure class="figure">
  <div class="figure-frame">
<svg viewBox="0 0 770 260" role="img" aria-labelledby="f173t f173d">
<title id="f173t">Título corto</title>
<desc id="f173d">Lo que muestra la figura, en prosa, para lectores de pantalla.</desc>
<defs><marker id="f173a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="dg-arrow"/></marker></defs>
…
</svg>
  </div>
  <figcaption><b>Figura 17.3.</b> Qué hay que ver en ella.</figcaption>
</figure>
```

- Los ids (`f173t`, `f173d`, `f173a`) tienen que ser únicos en la página.
- Clases de las figuras (`components.css`, sección "Figuras y diagramas SVG"):
  - cajas: `dg-box`, `dg-box--em`, `dg-layer` (con `style="--c: var(--l-gpu)"`), `dg-ok`, `dg-bad`, `dg-warnbox`, `hb-a`, `hb-b`, `hb-c`, `hb-lost`;
  - texto: `dg-label`, `dg-small`, `dg-tiny`, `dg-num`, `dg-group`, `dg-big`, `dg-in`, `dg-fail-text`; `dg-mono` se suma a cualquiera para protocolos, métodos y rutas (`POST /v1/messages`);
  - líneas: `dg-edge`, `dg-feedback` (punteada; también sirve de guía entre una etiqueta y su flecha), `dg-frame`, `dg-arrow`;
  - gráficos: `sim-axis`, `sim-grid`, `sim-label`, `sim-val`.
- Los diagramas de secuencia se generan con `tools/seqdiag.py`: `seq(id, titulo, desc, actores, mensajes)`, con mensajes de tipo `req`, `res`, `fail` o `async`, notas y cortes. Con más de cinco actores, las cajas se angostan solas. El parámetro opcional `footer={actor_id: "ejemplo"}` o `{actor_id: ("Nombre", "aclaración")}` dibuja cajas de "quién es quién" al pie de cada lifeline (así está la figura 10.1).
- Estilo de las figuras: cajas planas con relleno tenue del color de su capa (`dg-layer` mezcla 8 % de `--c` con el fondo), bordes de 1.5 a 2 px, aristas en `--label-2` y `rx` entre 6 y 10. Nada de gradientes, sombras ni ilustraciones decorativas.
- Deja al menos 12 px entre cajas y textos. Una etiqueta lejos de su flecha lleva una guía `dg-feedback`.

### Lámina: una figura que presenta todos los términos

Una **lámina** (como las de un atlas de anatomía) es una figura fija con marcas numeradas sobre el dibujo y, debajo, una clave con el término y su definición corta para cada número. Sirve para presentar de una vez el vocabulario de un módulo; la primera es la Lámina 11.A de M11 (`#lamina`). Se genera con un script de Python como cualquier figura.

```html
<figure class="figure plate">
  <div class="figure-frame">
<svg …>
  …
  <g class="pl-pin"><circle cx="330" cy="80" r="11"/><text x="330" y="84" text-anchor="middle">1</text></g>
</svg>
  </div>
  <figcaption><b>Lámina 11.A.</b> Qué muestra.</figcaption>
</figure>
<ol class="plate-key">
  <li><b>Término</b><span>Definición de una o dos líneas. <a href="#seccion">11.5</a></span></li>
</ol>
```

- La clave numera sola (contador CSS) en el mismo orden que las marcas: el `li` número N corresponde a la marca N.
- Cada definición termina con el enlace a la sección que lo explica a fondo. Los términos con glosario llevan `dfn` en esa sección, no en la clave.
- Las marcas no tapan texto: ubícalas en una esquina de la caja que señalan.

### Lámina Tinycharts (en prueba)

Una escena dibujada a mano e interactiva, hecha con la skill `tinycharts` de April Zhu. Hoy solo hay una: `laminas/grpc-cocina.html`, incrustada con un `<iframe>` en `figure.figure.lamina` de M02 (`#grpc-balanceo`). No reemplaces otras figuras sin que el usuario lo pida.

- La fuente va en `borradores/laminas/` (`.js`, `.mmd`, `.check.mjs`) y se construye con `python borradores/laminas/construye.py <clave> "<título>" laminas/<nombre>.html`, que quita Google Fonts. Necesita la skill instalada.
- La skill pide un tema cotidiano, así que la lámina lleva una analogía y al lado va una figura SVG normal con los nombres reales.
- Conserva los créditos. La licencia gratuita es para uso personal: prohíbe el uso comercial y redistribuir la skill o sus láminas.

### Pasos, pestañas, ADR

```html
<ol class="steps"><li><span class="step-title">Reservar</span>Texto del paso.</li></ol>

<div class="tabs" data-tabs="Formatos de streaming">
  <section data-tab="Chat Completions">…</section>
  <section data-tab="Responses">…</section>
</div>

<div class="adr">
  <div class="adr-head"><span class="adr-id">ADR-007. Título</span><span class="adr-state">Aceptado</span></div>
  <div class="adr-body"><h4>Contexto</h4><p>…</p>
    <ul class="pm-list"><li class="plus">A favor</li><li class="minus">En contra</li></ul></div>
</div>
```

### Ejercicio y solución larga

```html
<section class="exercise" aria-labelledby="ej-m17">
  <p class="exercise-title" id="ej-m17">Ejercicio de diseño: …</p>
  <p>Enunciado con números.</p>
  <details><summary>Ver la solución de referencia</summary><ul><li>…</li></ul></details>
</section>

<details class="solution" data-toc="skip">          <!-- soluciones largas, como la del Checkpoint A -->
  <summary>Ver la solución de referencia</summary>
  <div class="solution-body">…</div>
</details>
```

### Ejercicio guiado

Un escenario de diseño que se resuelve decisión por decisión: cada decisión es una pregunta con el formato del quiz, muestra su explicación al responderla y la siguiente aparece cuando el lector quiere seguir. Al final aparecen el puntaje y la solución de referencia, que también se puede abrir en cualquier momento. No cuenta para el checkpoint ni se guarda en el progreso.

```html
<div data-exercise="m06-planificador"></div>   <!-- dentro de una sección, o al final en lugar del ejercicio estático -->
```

```js
// assets/js/data/exercises/m06.data.js
SD.defineExercise('m06-planificador', {
  title: 'un planificador de tareas sin duplicados',    // se muestra como "Ejercicio guiado: …"
  scenario: '<p>Enunciado con números.</p>',            // HTML
  steps: [ /* preguntas como las del quiz: single, multi u order, con explain */ ],
  solution: '<ul><li>…</li></ul>'                        // HTML
});
```

- Los scripts: `data/exercises/<id>.data.js` después de los datos del quiz, y `core/exercise.js` después de `core/quiz.js` (usa `SD.quizKit`). Con `mkpage.py`, alcanza con `"exercises": true` en el META; en una página existente se agregan a mano (así está en M18).
- El glosario no enlaza dentro de `[data-exercise]`: los términos se explican en el texto del módulo.
- Ejercicios publicados: uno en M02, siete en M06.1 (los datos siguen en `exercises/m06.data.js`), uno en M18, uno en M19, uno en M21, cinco en M22 (incidentes), uno en M23, uno en M24, uno en M25, uno en M12.1 (diagnóstico de una réplica lenta), uno en M33, uno en M34 (diagnosticar un servidor lento), uno en M36 (criptografía de una API con datos sensibles), uno en M37 (endurecer la arquitectura de un SaaS en la nube), uno en M38 (auditar un dominio y cerrar sus rutas a tier 0), uno en M39 (`m39-festival`, la venta de entradas de un festival), uno en M31 (`m31-clase`, las clases del clon de Docs) uno en M42 (`m42-metricas`, las métricas de "personas que quizás conozcas") uno en M43 (`m43-eventos`, el registro de "comprados juntos"), uno en M44 (`m44-comprados`, el modelo de "comprados juntos"), uno en M45 (`m45-indice`, el índice de vecinos) uno en M46 (`m46-pesos`, el ranker del feed), uno en M54 (`m54-stride`, el export de pedidos por correo), uno en M55 (`m55-pipeline`), uno en M56 (`m56-cadena`, un token de npm filtrado por un gusano), uno en M57 (`m57-cluster`), uno en M58 (`m58-backlog`, el primer escaneo de la tienda), uno en M59 (`m59-reglas`, las primeras reglas de Tienda Norte), uno en M60 (`m60-incidente`), uno en M61 (`m61-dominio`) uno en M62 (`m62-pila`, la pila de agentes de un equipo), uno en M63 (`m63-local`, llevar un harness de Claude a un modelo local), uno en M64 (`m64-monorepo`, el harness de un monorepo grande), uno en M65 (`m65-elegir`, el harness de una fintech de 12 personas), uno en M66 (`m66-noche`, un agente que trabaja solo de noche), uno en M67 (`m67-extender`, ordenar las extensiones de un equipo), uno en M68 (`m68-contexto`, el contexto de un agente de soporte), uno en M69 (`m69-orq`, un bot que revisa los PR de 40 repositorios), uno en M73 (`m73-frontera`), uno en M74 (`m74-cookie`), uno en M75 (`m75-politica`), uno en M76 (`m76-api`), uno en M77 (`m77-feed`), uno en M78 (`m78-politica`), uno en M79 (`m79-exportar`), uno en M80 (`m80-matriz`, cerrar `solicitudes_publicacion.php`), uno en M81 (`m81-login`, un credential stuffing el día del cierre), uno en M82 (`m82-vista`, la vista previa de una oportunidad) y uno en M83 (`m83-auditoria`, la revisión antes del cierre de postulaciones), uno en M84 (`m84-migrar`, migrar el panel a Next.js) y uno en M85 (`m85-validador`, un validador de CVs en WebAssembly), uno en M70 (`m70-local`, un asistente de código para un estudio que no puede sacar datos), uno en M71 (`m71-defensa`, las defensas del asistente de una farmacia en línea) y uno en M72 (`m72-evals`, los evals del agente que arregla bugs de facturación).

### Quiz y checkpoint

```html
<div data-quiz="m17"></div>
<div data-checkpoint="m17"></div>   <!-- se habilita al aprobar el quiz con 70 % o más -->
```

```js
SD.defineQuiz('m17', {
  title: 'Quiz: …', pass: 0.7,
  questions: [
    { id: 'x', type: 'single', prompt: '…', options: ['…', '…'], answer: 1, explain: '…' },
    { id: 'y', type: 'multi',  prompt: '…', options: [...], answer: [0, 2], explain: '…' },
    { id: 'z', type: 'order',  prompt: 'Ordena…', items: ['primero', 'segundo', '…'], explain: '…' }
  ]
});
```

- Las opciones se barajan; `fixed: true` conserva el orden (por ejemplo, si son números).
- `explain` dice por qué la respuesta es esa y adónde volver a leer. El `prompt` admite HTML.
- **La longitud no da pistas.** Cada distractor es plausible y trae su propia justificación falsa pero creíble (un error de concepto real, nada absurdo), con un largo parecido al de la correcta. La correcta dice la idea y deja el "porque" largo para `explain`. En cada archivo, la correcta no es la opción más larga por sistema, ni la más corta: se reparte. Vale también para los ejercicios guiados y las decisiones de `projects/`. `node tools/test/quiz-bias.mjs` lo revisa.
- Los módulos de las Partes I y II tienen 8 o 9 preguntas (el M06, ampliado, tiene 18); los casos de estudio, entre 16 y 20, y los Checkpoints A y B, 20.

### Término del glosario

```js
{ id: 'tpm', term: 'TPM', en: 'Tokens per minute', cat: 'ia', mods: ['m18'],
  deep: 'm18#cuotas', aliases: ['tokens por minuto'],      // basic: true | noauto: true si corresponde
  short: 'Una o dos frases que se entiendan solas.', related: ['rate-limiting'] }
```

Categorías (`SD.catNames` en `glossary.js`): `metodo`, `redes`, `datos`, `distribuidos`, `resiliencia`, `seguridad`, `ia`, `pagos`, `edge`, `nube`, `mensajeria`, `reco`.

### Mapa explorable

- En la página: `<div data-map="m29-whatsapp"></div>`. En el META: `"css":["map.css"]`, `"data":["data/maps/m29-whatsapp.data.js"]` y `"scripts":["map/map-engine.js","map/flow-sim.js"]`.
- Formato completo en la cabecera de `map/map-engine.js` y `map/flow-sim.js`:
  - `groups`, `nodes` y `edges`, con las coordenadas del centro de cada nodo;
  - capas: `client`, `edge`, `service`, `queue`, `cache`, `db`, `gpu`, `external`;
  - `bus: true` con un `w` grande dibuja una barra, como un log de Kafka: cada arista llega de frente, a la altura o en la columna del otro nodo (así está en M30);
  - cada nodo tiene cinco pestañas: `info.resp`, `info.api`, `info.data`, `info.fail` e `info.nums`, y puede llevar `brief`, una frase de qué hace, que aparece en su detalle y como tooltip en el lienzo (sin `brief`, el tooltip muestra `sub`);
  - `scenarios` con `steps` de la forma `{from, to | at, kind, tag, ms, title, text, code, lang, down, up}`;
  - enlaces directos: `#node=<id>&scenario=<id>&step=<n>`.
  - `stepPanel: true` en la definición hace que el panel lateral explique el escenario y el paso actual (ruta entre nodos, texto, payload y la lista de pasos) en lugar de la ayuda del mapa; abajo queda solo el título del paso. Lo usan M09 (`m09-objetos`), M10 (`m10-identidad`), M19 (`m19-flota`), M21 (`m21-metering`), M24 (`m24-voz`), M27 (`m27-pagos`), M39 (`m39-flujo`), M60 (`m60-incidente`), M69 (`m69-deepsec`) y el mapa de ChatGPT (`chatgpt`). Con `stepPanel`, el detalle de un nodo trae "← Volver al escenario", y en pantalla completa con el panel al costado se oculta también el título del paso de abajo, para que el lienzo gane alto.
  - Con `stepPanel`, el panel muestra arriba el título del mapa y "Escenario N de M". Campos opcionales para nivel Jr: `why` en cada nodo (HTML, "Por qué existe": qué pasaría sin la pieza; va arriba de las pestañas), `goal` en cada escenario ("Qué vas a ver") y `why` en cada paso ("Por qué así"). Lo usa M21 (`m21-metering`).
  - `pieces: true` suma al panel la lista plegable "Qué hace cada pieza": los nodos agrupados según el grupo que contiene su centro, cada uno con su `brief`. Marca las piezas del paso actual, resalta el nodo en el lienzo al pasar el mouse o con el foco, abre su detalle con un clic y recuerda si el lector la abrió o la cerró. Lo usan M19, M21, M24, M27, M39, M60, M69 y el mapa de ChatGPT.
- Deja pasillos de unos 150 px entre columnas de nodos para que las etiquetas de las aristas no se pisen.
- El encuadre (`fit` y `home`) reserva 104 px abajo cuando el lienzo mide más de 640 px de ancho, para que el minimapa y la ayuda no tapen nodos. En pantalla completa con menos de 1000 px de ancho, el panel va debajo: el lienzo mide `max(320px, 64vh)` y el resto se desplaza.
- **Mapa gigante de ChatGPT:** `maps/chatgpt.html` es la primera página de mapa suelta (no embebida en un módulo), en la carpeta `maps/`. Se arma como un módulo pero sin quiz ni checkpoint (`data-module="map-chatgpt"`, `data-root="../"`, scripts `map/map-engine.js` y `map/flow-sim.js`); sus datos están en `assets/js/data/maps/chatgpt.data.js` (24 nodos, 27 aristas y 9 escenarios: cliente y borde a la izquierda, chatapi al centro, inferencia a la derecha, datos y colas abajo, con Kafka sola en su fila, e imágenes en el extremo derecho). Es `kind: 'map'` en `course.data.js`, así que no cuenta para el progreso. Regla de sus escenarios: cada salto usa una arista real y la vuelta reusa la misma arista (`both: true`); no hay saltos sin arista.

### Widgets (calculadoras y simuladores)

| Selector | Archivo | Qué hace |
|---|---|---|
| `data-calc="envelope"`, `"availability"`, `"tail"` | `widgets/calculators.js` | Back-of-envelope, disponibilidad compuesta y latencia de cola con fan-out (M00) |
| `data-sim="lb"` | `widgets/sim-lb.js` | Algoritmos de balanceo con un servidor lento (M03) |
| `data-sim="httpver"` | `widgets/sim-http.js` | HTTP/1.1, HTTP/2 y HTTP/3 lado a lado, con pérdida de paquetes (M01) |
| `data-sim="paginate"`, `"protobuf"` | `widgets/sim-api.js` | Paginación por OFFSET contra cursor mientras la tabla cambia, y un mensaje de Protobuf byte por byte comparado con JSON (M02) |
| `data-sim="slowstart"` | `widgets/sim-slowstart.js` | Una instancia nueva entra a la flota, sin slow start y con ventanas de 30 y 60 s (M03) |
| `data-sim="cachepat"` | `widgets/sim-cachepat.js` | Seis patrones de caché animados con cliente, servidor, caché y base; un botón alterna lento, rápido y pausa (M04) |
| `data-sim="lease"` | `widgets/sim-lease.js` | Leases de caché como diagrama de secuencia animado, en cuatro casos (M04) |
| `data-sim="stampede"` | `widgets/sim-cache.js` | Cache stampede animado: 20 instancias, la clave y la base, con la explicación de cada estrategia en la tarjeta (M04) |
| `data-sim="isolation"`, `"quorum"`, `"ring"` | `widgets/sim-db.js` | Aislamiento, quórum y hashing consistente (M05) |
| `data-sim="txlife"`, `"idxlookup"`, `"mvcc"`, `"replsync"`, `"quorumflow"` | `widgets/sim-dbflow.js` | Ciclo de vida de una transacción, búsqueda en índice clusterizado contra heap, MVCC, replicación síncrona y asíncrona, y quórum paso a paso; define `SD.flowAnim`, el motor genérico de nodos y mensajes con escenas; cada paso acepta `deco` (SVG que se dibuja encima de la escena, como el waterfall de `sim-traceprop.js`) (M05) |
| `data-sim="cqrs"`, `"twopc"`, `"saga"`, `data-calc="igid"` | `widgets/sim-dtx.js` | CQRS, two-phase commit, sagas coreografiadas y orquestadas, e id de 64 bits al estilo de Instagram; necesita `sim-dbflow.js` (M05) |
| `data-sim="raft"` | `widgets/sim-raft.js` | Elecciones, log y particiones de Raft (M06) |
| `data-sim="lin"` | `widgets/sim-lin.js` | ¿Es linealizable? Historias editables y verificador exhaustivo, linealizable y secuencial; lógica en `SD.linCore` (M06) |
| `data-sim="consist"`, `"replat"` | `widgets/sim-consist.js` | Una historia con cinco veredictos (linealizable, secuencial, causal, de sesión y eventual), y la latencia de una escritura según a cuántas de N réplicas espera, con una réplica lenta (M06.1) |
| `data-sim="kafka"` | `widgets/sim-kafka.js` | Particiones, consumer group, lag y rebalanceo (M07) |
| `data-sim="bucket"`, `"retry"` | `widgets/sim-resil.js` | Token bucket y tormenta de reintentos (M08) |
| `data-sim="signurl"`, `data-calc="hashkey"` | `widgets/sim-signurl.js` | URL firmada SigV4 con verificador en tiempo simulado (siete casos: manipulación, vencimiento, reloj atrasado, credencial temporal, Content-Type) y clave calculada con el hash del contenido; expone `SD.crypto` (SHA-256, HMAC y `presign` con headers firmados) (M09) |
| `data-sim="jwt"`, `data-calc="pkce"` | `widgets/sim-jwt.js` | Laboratorio de JWT, y PKCE paso a paso (genera el verifier, calcula el challenge y canjea el código como app o como atacante; vector RFC 7636); necesita `sim-signurl.js` (M10) |
| `data-sim="envelope"` | `widgets/sim-envelope.js` | Envelope encryption en cuatro escenas (cifrar, leer, rotar la KEK y borrado criptográfico) sobre `SD.flowAnim`; necesita `sim-dbflow.js` (M10) |
| `data-sim="rls"` | `widgets/sim-rls.js` | Row-level security de PostgreSQL: una tabla de facturas con dos tenants; chips de rol de la conexión, tenant de la sesión y consulta, y qué filas devuelve la base y por qué (M05) |
| `data-sim="trace"`, `"burnrate"`, `data-calc="cardinality"` | `widgets/sim-obs.js` | Waterfall de traces, alertas por burn rate y cuántas series crea una métrica según sus etiquetas, con memoria, disco y churn por deploys (M11) |
| `data-sim="traceprop"` | `widgets/sim-traceprop.js` | Un trace que se forma (spans que nacen mientras viaja el `traceparent`), un servicio que no propaga y cómo se sigue la request de la alerta al log, sobre `SD.flowAnim` con un waterfall que crece por paso; necesita `sim-dbflow.js` (M11) |
| `data-sim="tokenizer"`, `"kvcache"` | `widgets/sim-llm.js` | Tokenizer y generación con KV cache (M12); usa `data/llm.data.js` |
| `data-calc="gpusizing"`, `data-sim="roofline"` | `widgets/sim-gpu.js` | Sizing de GPUs y roofline (M13) |
| `data-sim="quant"` | `widgets/sim-quant.js` | Cuantización de pesos (M14) |
| `data-sim="batching"`, `data-calc="speculative"` | `widgets/sim-engine.js` | Static y continuous batching, speculative decoding (M15) |
| `data-sim="context"`, `data-calc="convcost"` | `widgets/sim-context.js` | Estrategias de contexto y costo de una conversación (M16) |
| `data-sim="sse"`, `data-calc="streamcap"` | `widgets/sim-sse.js` | Un stream SSE evento por evento en tres formatos, y streams abiertos con la ley de Little (M17) |
| `data-sim="reserve"`, `"tenants"`, `data-calc="escrow"` | `widgets/sim-quota.js` | Reservar y reconciliar tokens, cuatro clientes sobre una flota, y contador central contra escrow; lógica en `SD.quotaCore` (M18) |
| `data-sim="router"`, `data-calc="coldstart"` | `widgets/sim-router.js` | Cinco políticas de routing con prefix caching y carga, y cold start con colchón de réplicas; lógica en `SD.routerCore` (M19) |
| `data-calc="pricing"`, `data-sim="credits"`, `"usagepipe"` | `widgets/sim-meter.js` | Costo de una request por tipo de token con redondeo por línea, saldo de créditos con streams en vuelo y reservas, y el viaje de un evento de uso (normal, duplicado, tardío, perdido); `usagepipe` necesita `sim-dbflow.js`; lógica en `SD.meterCore` (M21) |
| `data-calc="evalsize"`, `data-sim="canarymodel"`, `"shadowflow"`, `"injection"` | `widgets/sim-modelops.js` | Ejemplos que hacen falta en un eval (independiente y pareado), canary con una regresión escondida, shadow traffic con y sin efectos, y prompt injection indirecta con dos defensas; los dos últimos necesitan `sim-dbflow.js`; lógica en `SD.opsCore` (M22) |
| `data-calc="snowflake"`, `data-calc="fanout"` | `widgets/sim-feed.js` | Id Snowflake bit por bit, y escrituras y lecturas del fan-out en escritura, en lectura e híbrido (M30) |
| `data-sim="firewall"` | `widgets/sim-firewall.js` | Un paquete contra la cadena de nftables: cuatro juegos de reglas (con estado, sin conntrack, una regla de más antes, salida sin filtrar) por nueve paquetes, con la primera coincidencia, las reglas que no se leen y la política (M32) |
| `data-sim="hardening"` | `widgets/sim-harden.js` | Checklist de endurecimiento: 16 medidas con pesos didácticos, tres puntos de partida, un índice de 0 a 100 y lo que puede hacer el atacante por cada medida que falta (M33) |
| `data-calc="hash"`, `"hmac"`, `"dh"`, `"kdfcost"`, `data-sim="nonce"`, `"sign"` | `widgets/sim-crypto.js` | Avalancha de SHA-256, HMAC contra la construcción casera, Diffie-Hellman con números elegibles, el coste por intento de cada forma de guardar contraseñas, por qué el nonce no se repite (flujo de juguete) y firmar/verificar con un RSA de juguete; usa `SD.crypto` de `sim-signurl.js` (M36) |
| `data-sim="triage"` | `widgets/sim-triage.js` | Lectura guiada de métricas de un servidor lento: cuatro casos (I/O, CPU, memoria/OOM, red) con salidas reales de `top`, `vmstat`, `iostat` y `ss`; el lector elige el cuello de botella y el widget explica qué número lo delata (M34) |
| `data-sim="rbac"` | `widgets/sim-rbac.js` | Un sujeto, una acción y un recurso evaluados en dos pasos como PostgreSQL: RBAC (el rol) y luego ABAC/RLS (la fila). Solo permite si los dos permiten; el dueño se salta la RLS (M35) |
| `data-sim="iam"` | `widgets/sim-cloud.js` | Evaluador de políticas de IAM: una acción, un recurso y una política (mínimo privilegio, comodín `*` o amplia con deny explícito); resuelve con las reglas de IAM —deny por defecto, un allow debe cubrir acción y recurso, el deny explícito gana— y explica la decisión (M37) |
| `data-sim="adpaths"` | `widgets/sim-ad.js` | Rutas de confianza hasta Domain Admins (tier 0) en Active Directory: el lector activa controles defensivos (MFA, AES/gMSA, Credential Guard, LAPS, tiering, limpiar ACL, mínimo privilegio) y ve qué aristas caen y cuántas rutas quedan; ningún control solo las cierra todas; modelo puramente defensivo (M38) |
| `data-calc="imgtokens"`, `"imgfleet"`, `data-sim="imgjob"` | `widgets/sim-vision.js` | Tokens de una imagen por proveedor y modo con la grilla dibujada, GPUs y espera de un servicio de generación (Erlang C), y el viaje de un job en cuatro escenas; `imgjob` necesita `sim-dbflow.js`; lógica en `SD.visionCore` (M23) |
| `data-calc="voicebudget"`, `data-sim="bargein"`, `"jitterbuf"` | `widgets/sim-voice.js` | Presupuesto de latencia voz a voz en cascada ingenua, en streaming y speech-to-speech; una interrupción con el truncado de lo que no sonó, en cuatro casos; y paquetes con jitter y pérdida contra el jitter buffer, fijo o adaptativo, con FEC; lógica en `SD.voiceCore` (M24) |
| `data-sim="agentloop"`, `"durable"`, `data-calc="agentcost"`, `"trifecta"` | `widgets/sim-agent.js` | El bucle de un agente con presupuesto en cuatro escenarios (normal, bucle, herramienta caída, resultado gigante) y cinco defensas; costo de una tarea y de la flota con caché y la ley de Little; la trifecta con herramientas, defensas y ataques por día; y la ejecución durable en tres escenas; `durable` necesita `sim-dbflow.js`; lógica en `SD.agentCore` (M25) |
| `data-sim="attnrows"`, `data-calc="fwdcost"` | `widgets/sim-fwd.js` | La matriz de atención de una cabeza pasada por pasada, con y sin KV cache (celdas y pares K, V calculados), y el costo de una pasada por pieza (proyecciones, atención, MLP y LM head) con FLOPs, bytes y qué la limita, para prefill, decode o un paso mixto; lógica en `SD.fwdCore`; usa `dModel`, `ffn` y `vocab` de `data/llm.data.js` (M12.1) |
| `data-calc="trainmem"`, `"ckpt"` | `widgets/sim-train.js` | Memoria de un entrenamiento (16 B/param de Adam) y cuántas GPUs con data parallel vs ZeRO-3, e intervalo óptimo de checkpoint (Young/Daly); usa `data/llm.data.js`, que la página carga antes del widget (M26) |
| `data-sim="ot"`, `data-calc="collab"` | `widgets/sim-collab.js` | Dos personas editan el mismo texto y el servidor transforma sus operaciones (OT con TP1, revisiones y el log), y cuántos servidores de sesión, conexiones y operaciones por segundo necesita un clon de Docs; lógica en `SD.otCore` (M31) |
| `data-sim="seatrace"`, `"idemkey"`, `"whinbox"` | `widgets/sim-pay.js` | Simuladores paso a paso con carriles: dos transacciones contra el mismo asiento con seis estrategias (leer y escribir, UPDATE condicional, `NOWAIT`, `FOR UPDATE` con espera, optimista, exclusion constraint), la fila de `idempotency_keys` en cinco situaciones, y el inbox de webhooks ante duplicados, desorden, firma falsa y procesar antes de responder; cada escenario termina con un veredicto (M39) |
| `data-sim="funnel"` | `widgets/sim-recsys.js` | El embudo de un recomendador: tráfico, ítems por etapa y milisegundos por ítem; calcula requests y puntuaciones por segundo, la latencia por etapa contra el presupuesto y cuánto tardaría el ranking pesado sobre todo el catálogo; tres presets (Mercado Barrio, sin ranking liviano, pesado 3 veces más caro); lógica en `SD.recsysCore` (M42) |
| `data-calc="sparsity"` | `widgets/sim-recsys.js` | La matriz usuario-ítem densa contra CSR: celdas, densidad ("una celda de cada …"), bytes densos y en CSR, e interacciones promedio por usuario y por ítem (M43) |
| `data-sim="itemcf"`, `"mf"` | `widgets/sim-recsys.js` | Ítem a ítem: una rejilla de compras de 4 personas por 4 ítems que se edita, con el coseno entre columnas y "quien mira este ítem ve"; y factorización de matrices sobre 6 × 6 calificaciones con k y λ elegibles, pasos de descenso por gradiente, las predicciones en cada celda, celdas de prueba y la curva de error de entrenamiento y de prueba que muestra el sobreajuste; lógica en `SD.recsysCore`; estilos `.rs-grid` (M44) |
| `data-sim="leakage"`, `"posbias"` | `widgets/sim-events.js` | Fuga del futuro: el mismo modelo logístico entrenado con la feature point-in-time y con la del mes entero, con su AUC offline y "en producción" según las impresiones por ítem y día (datos sintéticos con semilla); y el sesgo de posición con el modelo de examen, el CTR observado y el corregido por propensión; lógica en `SD.eventsCore`; estilos `.ev-chart` (M43) |
| `data-sim="hnsw"`, `data-calc="annsize"` | `widgets/sim-ann.js` | Un HNSW de juguete con 60 puntos y tres pisos: la búsqueda golosa piso por piso con efSearch y M elegibles, las distancias calculadas y el vecino exacto; y cuánto ocupa un índice de N vectores de d dimensiones (plano, HNSW, IVF e IVF-PQ) y cuánto lee cada consulta; lógica en `SD.annCore` (M45) |
| `data-sim="ndcg"`, `"calib"`, `data-calc="multiobj"` | `widgets/sim-rank.js` | NDCG, precisión y recall en k sobre una lista que se reordena con flechas y relevancias editables; calibración con 6 000 impresiones sintéticas (tres modelos, cuatro correcciones, ECE, log loss y AUC, con el diagrama de fiabilidad); y cinco probabilidades combinadas en un puntaje con tres juegos de pesos (los de Twitter de 2023); lógica en `SD.rankCore`; estilos `.rk-plot`, `.rk-table` y `.rk-bar` (M46) |
| `data-sim="stack"` | `widgets/sim-harness.js` | Arma una pila con un harness (Claude Code, Codex CLI, OpenCode o uno propio) y un servidor (Anthropic, Moonshot en los dos dialectos, OpenAI, Ollama, OpenRouter): dibuja el camino, dice si la conexión es directa o necesita traductor, a dónde va el código y la configuración; lógica en `SD.harnessCore`; estilos `.hs-*` (M62) |
| `data-sim="stride"`, `"appsecpipe"`, `"supplychain"`, `"podsec"` | `widgets/sim-devsecops.js` | El DFD de Tienda Norte con 11 elementos clicables y las amenazas STRIDE de cada uno con su mitigación (M54); ocho fallas plantadas contra ocho herramientas del pipeline, con la etapa que atrapa cada una y su costo relativo marcado como supuesto (M55); seis eslabones de la cadena de suministro, siete ataques y ocho controles (M56); y un pod contra los Pod Security Standards: nueve campos del securityContext y tres presets, si cumple baseline y restricted, qué falta, hasta dónde llega quien entre y el YAML resultante (M57); lógica en `SD.devsecCore`; estilos `.ds-*` y `.ps-*` |
| `data-sim="vulnprio"`, `"dmarc"` | `widgets/sim-blueteam.js` | Veinte hallazgos sintéticos con CVSS, EPSS, KEV, exposición, alcanzabilidad y criticidad, tres políticas (solo CVSS, KEV primero, riesgo combinado) y la capacidad de arreglo por semana, con el riesgo cerrado y los KEV abiertos (M58); y un mensaje contra SPF, DKIM y DMARC con registros editables, la alineación, la disposición y la línea del reporte `rua`, en seis casos (M61); lógica en `SD.blueCore`; estilos `.vp-*` y `.dm-*` |
| `data-sim="detrule"` | `widgets/sim-detect.js` | Una regla contra 40 inicios de sesión fallidos sintéticos con dos ataques (password spraying y fuerza bruta lenta): agrupar, umbral, ventana, cuentas distintas y exclusiones; muestra la línea de tiempo, las alertas verdaderas y falsas, la precisión y los minutos de triaje; lógica en `SD.detectCore`; estilos `.dr-*` (M59) |
| `data-sim="toolfmt"`, `"constrained"` | `widgets/sim-toolcall.js` | La misma llamada a herramienta en cinco formatos (Anthropic, OpenAI, y el texto del chat template de Qwen, Llama 3.1 y Kimi K2) en tres casos (una llamada, dos en paralelo, resultado con error); y la decodificación restringida token por token sobre el esquema de `leer_archivo`, con la máscara encendida o apagada; estilos `.tc-*` (M63) |
| `data-sim="editexact"`, `data-calc="ctxbudget"` | `widgets/sim-anatomy.js` | Una edición por reemplazo exacto con cinco casos (único, ambiguo, con contexto, espacios distintos, archivo cambiado), `replace_all` y el diff resultante; y el contexto de una sesión turno a turno (prefijo fijo, historial, umbral de compactación, resumen) con el costo con y sin caché del prefijo y cuatro escenarios; lógica en `SD.ctxCore`; estilos `.ae-*` (M64) |
| `data-sim="harnesspick"`, `data-calc="passk"` | `widgets/sim-pick.js` | Matriz ponderada de cinco harnesses en siete criterios con pesos, criterios eliminatorios y cuatro casos (puntajes de diseño de referencia); y pass@k contra pass^k para dos combinaciones con el intervalo del 95&#8239;% de la diferencia según las tareas del set; lógica en `SD.pickCore` y `SD.passCore`; estilos `.pk-*` (M65) |
| `data-sim="permcheck"` | `widgets/sim-perms.js` | Nueve pedidos de un agente (leer `.env`, `curl` con la llave SSH, `git push --force`, `rm -rf` fuera del proyecto…) contra las reglas deny, ask y allow, el modo de permisos, la respuesta de la persona, un hook, el sandbox y un contenedor: qué capa lo frena o si llega al daño; lógica en `SD.permCore`; estilos `.pm-*` (M66) |
| `data-calc="extbudget"` | `widgets/sim-extend.js` | Contexto fijo por turno de las extensiones: servidores MCP, herramientas y tokens por definición (todo por adelantado, `auto` al 10&#8239;% o búsqueda), descripciones de skills y archivo de memoria, con el costo de una sesión de 40 turnos con y sin caché; tres presets; lógica en `SD.extCore`; estilos `.xb-*` (M67) |
| `data-sim="promptorder"` | `widgets/sim-ctxeng.js` | Dónde va un dato que cambia (la hora) en el prompt y cada cuánto cambia, contra el caché del prefijo en una sesión de N turnos: barras por turno leídas y escritas, proporción leída, costo con y sin caché, y un servidor MCP que se conecta a mitad de sesión; lógica en `SD.promptCore`; estilos `.po-*` (M68) |
| `data-calc="orqrun"` | `widgets/sim-orq.js` | Cuánto dura y cuánto cuesta una corrida de un orquestador: archivos, tamaño de lote, lotes a la vez, minutos, USD y llamadas por lote, límite de requests por minuto y tope de gasto; calcula la concurrencia que aguanta el límite, la duración, el gasto con el sobrepaso de los lotes en vuelo y cuántos archivos se revisan; cuatro presets; lógica en `SD.orqCore` (M69) |
| `data-calc="localfit"` | `widgets/sim-local.js` | Un modelo (denso o MoE, con configuraciones publicadas), una cuantización, un contexto y una GPU: memoria de los pesos, del KV cache y del resto, si entra, y la cota de tokens por segundo del decode (M70) |
| `data-sim="asrfr"` | `widgets/sim-redteam.js` | Cinco familias sintéticas de ataque y 2&#8239;000 pedidos legítimos contra un clasificador de entrada y otro de salida con umbral: tasa de éxito de ataque, falsos rechazos y qué pasa con la tasa base; lógica en `SD.redCore`; estilos `.rt-*` (M71) |
| `data-sim="trajcheck"` | `widgets/sim-evals.js` | Un set sintético de tareas de agente juzgado con cuatro graders (lo que dice, tests ocultos, trayectoria, presupuesto), tamaño del set y k: tasa medida contra real, falsos aprobados, pass^k, intervalo y costo a 0.447 USD por tarea; lógica en `SD.evalCore`; estilos `.ev-*` (M72) |
| `data-sim="domparse"`, `"origins"`, `"cors"`, `"csrf"`, `"xssctx"`, `"csp"`, `"acl"`, `"wasmmem"` | `widgets/sim-web.js` | Un string de HTML convertido en árbol del DOM con DOMParser sobre un documento inerte, con seis correcciones del parser (M73); dos URL con su origen, su sitio (recorte de la Public Suffix List) y qué cookies viajan según SameSite en cinco tipos de request (M74); y una request contra seis políticas de CORS, con el preflight, si llega a PHP, si lleva la cookie y si el JavaScript lee la respuesta (M75); cinco formas de CSRF contra las defensas que se prenden y apagan (M76); un valor en cinco contextos de salida con el escape de cada uno (M77); una política de CSP contra cinco inyecciones (M78); y seis personas contra cinco acciones del sistema de prácticas con cuatro comprobaciones (sesión, rol, dueño, id de la sesión) y el botón "lo que hace tu código hoy" (M80); y la memoria lineal de un módulo de Wasm byte a byte, con un `strcpy` que pisa la variable de al lado o se queda en el buffer, dos distribuciones y lo que queda intacto fuera del módulo (M85); lógica en `SD.webCore`; estilos `.wb-*` y `.wm-*` |
| `data-calc="bom" data-preset="m21\|m23\|m24\|m25\|m27\|m28\|m29\|m30\|m31"`, `data-calc="gateways"` | `widgets/sim-infra.js` | Factura mensual en AWS y dimensionamiento de gateways (módulos a fondo y casos de estudio) |

Para escribir un widget nuevo:

- Copia el patrón de `widgets/sim-context.js`: una IIFE que usa `SD.h` para crear nodos y `SD.fmt` para los números, y que se inicializa en `SD.ready` sobre `document.querySelectorAll('[data-sim="…"]')`.
- Usa las clases `sim`, `sim-head`, `sim-title`, `sim-body`, `sim-controls`, `field`, `sim-stats`, `sim-stat`, `sim-note` y `sim-foot`, o sus equivalentes `calc-*` con `out-row`.
- Los botones son `btn`, `btn--primary`, `chip-btn` (con `aria-pressed`) e `icon-btn`.
- Los resultados que cambian van en un contenedor con `aria-live="polite"`.
- Respeta `prefers-reduced-motion` en las animaciones.

### Ayudas de `core/sd.js`

- `SD.h(tag, attrs, hijos)` crea elementos.
- `SD.fmt` formatea números: `num`, `sig`, `words`, `bytes`, `bitrate`, `pct`, `nines` y `duration`.
- También están `SD.escape`, `SD.slug` y `SD.shuffle`.
- `SD.highlight(root)` resalta código y `SD.initTabs(root)` arma las pestañas.
- `SD.ready(fn)` corre `fn` cuando el DOM está listo. `SD.autolink(root)` está en `glossary.js`.

## Pruebas

Se necesitan Node 22 o superior (usa el WebSocket nativo) y Chrome instalado. No hay dependencias.

| Comando | Qué revisa |
|---|---|
| `node tools/test/test-page.mjs <salida> <archivo en modules/> ["sel1\|sel2"]` | Errores de consola, términos faltantes, quiz, cada paso de cada escenario de los mapas, índice, desborde a 390 px y capturas. **La carpeta de salida tiene que existir.** |
| `node tools/test/links.mjs [modules/x.html …]` | Qué enlazó el glosario en cada sección, enlaces anidados, anclas rotas y términos faltantes. Sin argumentos revisa todo el sitio. |
| `node tools/test/shots.mjs <salida> <página> <light\|dark> <ancho> "<pasos>"` | Capturas guiadas: `@sel`, `hover:`, `click:`, `tap:`, `key:`, `eval:`, `shot` y `full`. |
| `node tools/test/quiz-bias.mjs [archivo.data.js …]` | Sesgo de longitud en quizzes, ejercicios guiados y decisiones de proyectos: en cuántas preguntas la correcta es la opción más larga o la más corta (sin HTML; ignora `order`, `fixed` y las de opciones de menos de 30 caracteres). Falla si un archivo pasa del 40&#8239;% en cualquiera de las dos, o si el sitio pasa del 35&#8239;% de "más larga". No abre Chrome. Sin argumentos revisa todo. |
| `node tools/test/map-lint.mjs [assets/js/data/maps/x.data.js …]` | Geometría de los mapas sin abrir Chrome: cajas a menos de 16 px, aristas (rectas o con `bend`) que atraviesan otra caja y etiquetas de aristas que se pisan con cajas o entre sí. Replica `boxPoint` y `edgePath` del motor. Sin argumentos revisa todos los mapas; sale con 1 si hay problemas. |

Una página está lista cuando las pruebas dan cero errores de consola, cero términos faltantes, cero problemas de enlaces y ningún desborde a 390 px, y las capturas en claro y en oscuro se ven bien.

## Trucos aprendidos

- **Ediciones grandes o de varias líneas:** usa un script de Python con `assert s.count(viejo) == 1` antes de reemplazar. Las comillas anidadas en PowerShell suelen fallar.
- **Node en Windows:** los `import` de ESM aceptan rutas relativas o URLs `file://`, no `C:/…`.
- **Figuras en el teléfono:** a 390 px se desplazan dentro de su marco. El texto más chico de una figura de 770 px de ancho queda cerca de 9.6 px, así que no bajes de `dg-tiny` (11.5 px).
- **Etiquetas de aristas en los mapas:** se pisan fácilmente. Mídelo con `map-lint.mjs` y con capturas, y acomoda con `labelAt` o `bend`.
- **Alias del glosario:** los alias ambiguos generan enlaces falsos. Así pasó con "latencia de cola" usado como espera en una cola, y con "estampida" en M03. `links.mjs` los muestra. Por eso "liveness" no es alias de nada (M03 habla de liveness probes) y "máquina de estados" tampoco (M27 la usa para pagos).
- **Barras invertidas:** el heredoc del Bash tool convierte `\\n` en `\n`. Para cualquier texto con barras invertidas (Python que genera SVG, regex, JS), usa Write o Edit en lugar de un heredoc.
- **Gráficos de widgets en el teléfono:** los SVG de `.sim` se achican al ancho disponible. Si las etiquetas importan, dale un `min-width` al SVG dentro de `.sim-scroll`, como `.lin-chart svg { min-width: 560px; }`, y el gráfico se desplaza en su marco.
- **Probar un ejercicio guiado de punta a punta:** `shots.mjs` con un paso `eval:` que, para cada decisión, hace clic en `.opt[data-idx="<respuesta>"]` (y en `.q-check` si es multi) y después en `.gx-next`; al final, `.gx-score` dice cuántas coinciden.

## Estructura

Salida de `tree /f` en la raíz del proyecto. Para actualizarla, vuelve a correr el comando.

<!-- tree:start -->
```text
ia-system-desing
│   CLAUDE.md
│   drive.html
│   glosario.html
│   index.html
│   PLAN.md
│   PLAN_AI_ENGINEERING.md
│   PLAN_ML_GUIAS.md
│   PLAN_ML_SYSTEM_DESIGN.md
│   PROGRESO.md
│   oauth-drive.html
│   proyectos.html
│   Referencias.md
│
├───.github
│   └───workflows
│           static.yml
│
├───assets
│   │   favicon.svg
│   │
│   ├───css
│   │       components.css
│   │       home.css
│   │       layout.css
│   │       map.css
│   │       projects.css
│   │       tokens.css
│   │
│   └───js
│       ├───core
│       │       drive.js
│       │       exercise.js
│       │       glossary.js
│       │       nav.js
│       │       oauth-drive.js
│       │       progress.js
│       │       quiz.js
│       │       sd.js
│       │
│       ├───data
│       │   │   course.data.js
│       │   │   glossary.data.js
│       │   │   llm.data.js
│       │   │   projects.data.js
│       │   │
│       │   ├───exercises
│       │   │       m02.data.js
│       │   │       m06.data.js
│       │   │       m18.data.js
│       │   │       m19.data.js
│       │   │       m21.data.js
│       │   │       m22.data.js
│       │   │       m23.data.js
│       │   │       m24.data.js
│       │   │       m121.data.js
│       │   │       m25.data.js
│       │   │       m33.data.js
│       │   │       m34.data.js
│       │   │       m36.data.js
│       │   │       m37.data.js
│       │   │       m38.data.js
│       │   │       m39.data.js
│       │   │       m31.data.js
│       │   │       m42.data.js
│       │   │       m43.data.js
│       │   │       m44.data.js
│       │   │       m45.data.js
│       │   │       m46.data.js
│       │   │       m54.data.js
│       │   │       m55.data.js
│       │   │       m56.data.js
│       │   │       m57.data.js
│       │   │       m58.data.js
│       │   │       m59.data.js
│       │   │       m60.data.js
│       │   │       m61.data.js
│       │   │       m62.data.js
│       │   │       m63.data.js
│       │   │       m64.data.js
│       │   │       m65.data.js
│       │   │       m66.data.js
│       │   │       m67.data.js
│       │   │       m68.data.js
│       │   │       m69.data.js
│       │   │       m70.data.js
│       │   │       m71.data.js
│       │   │       m72.data.js
│       │   │       m73.data.js
│       │   │       m74.data.js
│       │   │       m75.data.js
│       │   │       m76.data.js
│       │   │       m77.data.js
│       │   │       m78.data.js
│       │   │       m79.data.js
│       │   │       m80.data.js
│       │   │       m81.data.js
│       │   │       m82.data.js
│       │   │       m83.data.js
│       │   │       m84.data.js
│       │   │       m85.data.js
│       │   │
│       │   ├───maps
│       │   │       chatgpt.data.js
│       │   │       m01-request.data.js
│       │   │       m04-cache.data.js
│       │   │       m09-objetos.data.js
│       │   │       m19-flota.data.js
│       │   │       m21-metering.data.js
│       │   │       m24-voz.data.js
│       │   │       m27-pagos.data.js
│       │   │       m28-cloudflare.data.js
│       │   │       m29-whatsapp.data.js
│       │   │       m30-twitter.data.js
│       │   │       m31-docs.data.js
│       │   │       m39-flujo.data.js
│       │   │       m60-incidente.data.js
│       │   │       m69-deepsec.data.js
│       │   │
│       │   ├───projects
│       │   │       a00.data.js
│       │   │       a01.data.js
│       │   │       a02.data.js
│       │   │       a03.data.js
│       │   │       a04.data.js
│       │   │       a05.data.js
│       │   │       a06.data.js
│       │   │       a07.data.js
│       │   │       a08.data.js
│       │   │       a09.data.js
│       │   │       a10.data.js
│       │   │       a11.data.js
│       │   │       a12.data.js
│       │   │       a13.data.js
│       │   │       a14.data.js
│       │   │       a15.data.js
│       │   │       a16.data.js
│       │   │       a17.data.js
│       │   │       a18.data.js
│       │   │       a19.data.js
│       │   │       a20.data.js
│       │   │       a21.data.js
│       │   │       a22.data.js
│       │   │       a23.data.js
│       │   │       a24.data.js
│       │   │       a25.data.js
│       │   │       a26.data.js
│       │   │       a27.data.js
│       │   │       a28.data.js
│       │   │       a29.data.js
│       │   │       c1.data.js
│       │   │       c2.data.js
│       │   │       ia00.data.js
│       │   │       ia01.data.js
│       │   │       ia02.data.js
│       │   │       ia03.data.js
│       │   │       ia04.data.js
│       │   │       ia05.data.js
│       │   │       ml00.data.js
│       │   │       ml01.data.js
│       │   │       ml02.data.js
│       │   │       ml03.data.js
│       │   │       ml04.data.js
│       │   │       ml05.data.js
│       │   │       ml06.data.js
│       │   │       ml07.data.js
│       │   │       ml08.data.js
│       │   │       ml09.data.js
│       │   │       sec00.data.js
│       │   │       sec01.data.js
│       │   │       sec02.data.js
│       │   │       web00.data.js
│       │   │       web01.data.js
│       │   │       web02.data.js
│       │   │       web03.data.js
│       │   │       web04.data.js
│       │   │       web05.data.js
│       │   │       web06.data.js
│       │   │       web07.data.js
│       │   │       web08.data.js
│       │   │       web09.data.js
│       │   │       web10.data.js
│       │   │
│       │   └───quizzes
│       │           cpa.data.js
│       │           cpb.data.js
│       │           cpc.data.js
│       │           cpd.data.js
│       │           cpe.data.js
│           cpg.data.js
│       │           cph.data.js
│       │           cpi.data.js
│       │           m00.data.js
│       │           m01.data.js
│       │           m02.data.js
│       │           m03.data.js
│       │           m04.data.js
│       │           m05.data.js
│       │           m06.data.js
│       │           m061.data.js
│       │           m07.data.js
│       │           m08.data.js
│       │           m09.data.js
│       │           m10.data.js
│       │           m11.data.js
│       │           m12.data.js
│       │           m121.data.js
│       │           m13.data.js
│       │           m14.data.js
│       │           m15.data.js
│       │           m16.data.js
│       │           m17.data.js
│       │           m18.data.js
│       │           m19.data.js
│       │           m20.data.js
│       │           m21.data.js
│       │           m22.data.js
│       │           m23.data.js
│       │           m24.data.js
│       │           m25.data.js
│       │           m26.data.js
│       │           m27.data.js
│       │           m28.data.js
│       │           m29.data.js
│       │           m30.data.js
│       │           m31.data.js
│       │           m32.data.js
│       │           m33.data.js
│       │           m34.data.js
│       │           m35.data.js
│       │           m36.data.js
│       │           m37.data.js
│       │           m38.data.js
│       │           m39.data.js
│       │           m42.data.js
│       │           m43.data.js
│       │           m44.data.js
│       │           m45.data.js
│       │           m46.data.js
│       │           m54.data.js
│       │           m55.data.js
│       │           m56.data.js
│       │           m57.data.js
│       │           m58.data.js
│       │           m59.data.js
│       │           m60.data.js
│       │           m61.data.js
│       │           m62.data.js
│       │           m63.data.js
│       │           m64.data.js
│       │           m65.data.js
│       │           m66.data.js
│       │           m67.data.js
│       │           m68.data.js
│       │           m69.data.js
│       │           m70.data.js
│       │           m71.data.js
│       │           m72.data.js
│       │           m73.data.js
│       │           m74.data.js
│       │           m75.data.js
│       │           m76.data.js
│       │           m77.data.js
│       │           m78.data.js
│       │           m79.data.js
│       │           m80.data.js
│       │           m81.data.js
│       │           m82.data.js
│       │           m83.data.js
│       │           m84.data.js
│       │           m85.data.js
│       │
│       ├───map
│       │       flow-sim.js
│       │       map-engine.js
│       │
│       ├───pages
│       │       home.js
│       │       project-guide.js
│       │       project-state.js
│       │       projects.js
│       │
│       └───widgets
│               calculators.js
│               sim-ad.js
│               sim-agent.js
│               sim-anatomy.js
│               sim-ann.js
│               sim-api.js
│               sim-cache.js
│               sim-cachepat.js
│               sim-blueteam.js
│               sim-cloud.js
│               sim-collab.js
│               sim-consist.js
│               sim-context.js
│               sim-ctxeng.js
│               sim-db.js
│               sim-dbflow.js
│               sim-dtx.js
│               sim-engine.js
│               sim-evals.js
│               sim-extend.js
│               sim-feed.js
│               sim-crypto.js
│               sim-detect.js
│               sim-devsecops.js
│               sim-firewall.js
│               sim-harden.js
│               sim-harness.js
│               sim-gpu.js
│               sim-http.js
│               sim-infra.js
│               sim-jwt.js
│               sim-kafka.js
│               sim-lb.js
│               sim-lease.js
│               sim-lin.js
│               sim-llm.js
│               sim-local.js
│               sim-meter.js
│               sim-modelops.js
│               sim-obs.js
│               sim-orq.js
│               sim-pay.js
│               sim-perms.js
│               sim-pick.js
│               sim-quant.js
│               sim-quota.js
│               sim-rank.js
│               sim-rbac.js
│               sim-redteam.js
│               sim-events.js
│               sim-recsys.js
│               sim-raft.js
│               sim-resil.js
│               sim-router.js
│               sim-signurl.js
│               sim-slowstart.js
│               sim-sse.js
│               sim-toolcall.js
│               sim-traceprop.js
│               sim-fwd.js
│               sim-train.js
│               sim-triage.js
│               sim-vision.js
│               sim-voice.js
│               sim-web.js
│
├───laminas
│       grpc-cocina.html
│
├───maps
│       chatgpt.html
│
├───modules
│       checkpoint-a.html
│       checkpoint-b.html
│       checkpoint-c.html
│       checkpoint-d.html
│       checkpoint-e.html
│       checkpoint-g.html
│       checkpoint-h.html
│       checkpoint-i.html
│       m00-metodo.html
│       m01-viaje-request.html
│       m02-apis.html
│       m03-balanceo-gateways.html
│       m04-cache.html
│       m05-bases-de-datos.html
│       m06-teoria-distribuida.html
│       m061-teoria-distribuida-a-fondo.html
│       m07-mensajeria.html
│       m08-resiliencia.html
│       m09-objetos.html
│       m10-seguridad.html
│       m11-observabilidad.html
│       m121-prefill-decode-a-fondo.html
│       m12-llm-por-dentro.html
│       m13-gpus.html
│       m14-cuantizacion.html
│       m15-motores-inferencia.html
│       m16-context-windows.html
│       m17-api-streaming.html
│       m18-cuotas-tokens.html
│       m19-router-flota.html
│       m20-producto-chatgpt.html
│       m21-metering.html
│       m22-operar-modelos.html
│       m23-multimodal.html
│       m24-voz-tiempo-real.html
│       m25-agentes.html
│       m26-entrenamiento.html
│       m27-pagos-stripe.html
│       m28-cloudflare.html
│       m29-whatsapp.html
│       m30-twitter.html
│       m31-google-docs.html
│       m32-firewalls.html
│       m33-hardening-linux.html
│       m34-sysadmin.html
│       m35-seguridad-bd.html
│       m36-criptografia.html
│       m37-nube.html
│       m38-active-directory.html
│       m39-manejo-pagos.html
│       m42-ml-system-design.html
│       m43-datos-recomendacion.html
│       m44-modelos-clasicos.html
│       m45-recuperacion.html
│       m46-ranking.html
│       m54-threat-modeling.html
│       m55-appsec.html
│       m56-supply-chain.html
│       m57-contenedores-k8s.html
│       m58-vulnerabilidades.html
│       m59-deteccion.html
│       m60-respuesta-forense.html
│       m61-red-correo.html
│       m62-pila-agente.html
│       m63-tool-calling.html
│       m64-anatomia-harness.html
│       m65-elegir-harness.html
│       m66-permisos-sandbox.html
│       m67-extender-harness.html
│       m68-context-engineering.html
│       m69-orquestadores.html
│       m70-open-weights.html
│       m71-jailbreak-red-teaming.html
│       m72-evals-agentes.html
│       m73-navegador.html
│       m74-origen-cookies.html
│       m75-cors.html
│       m76-csrf.html
│       m77-xss-dom.html
│       m78-csp-cabeceras.html
│       m79-inyecciones.html
│       m80-control-acceso.html
│       m81-autenticacion-sesiones.html
│       m82-archivos-ssrf.html
│       m83-otros-ataques.html
│       m84-renderizado-nextjs.html
│       m85-webassembly.html
│
├───proyectos
│       a00-laboratorio.html
│       a01-nginx.html
│       a02-api.html
│       a03-cache.html
│       a04-replicas.html
│       a05-dos-primarios.html
│       a06-sharding.html
│       a07-kubernetes.html
│       a08-lider.html
│       a09-colas.html
│       a10-circuit-breaker.html
│       a11-album.html
│       a12-sesiones.html
│       a13-oauth.html
│       a14-observabilidad.html
│       a15-pagos.html
│       a16-busqueda.html
│       a17-cercania.html
│       a18-kafka.html
│       a19-gitops.html
│       a20-inferencia-cpu.html
│       a21-chat.html
│       a22-cuotas.html
│       a23-whatsapp.html
│       a24-twitter.html
│       a25-docs.html
│       a26-cdn.html
│       a27-cine.html
│       a28-cine.html
│       a29-servidor-seguro.html
│       c1-pagos.html
│       c2-pedidos.html
│       ia00-laboratorio.html
│       ia01-agente-guardia.html
│       ia02-analista.html
│       ia03-soporte.html
│       ia04-revisor.html
│       ia05-docs.html
│       ml00-laboratorio.html
│       ml01-linea-base.html
│       ml02-comprados-juntos.html
│       ml03-para-ti.html
│       ml04-dos-torres.html
│       ml05-ranker.html
│       ml06-neo4j.html
│       ml07-bandits.html
│       ml08-ab.html
│       ml09-feed.html
│       sec00-laboratorio.html
│       sec01-pipeline.html
│       sec02-sbom-firma.html
│       web00-laboratorio.html
│       web01-lo-que-no-debe-verse.html
│       web02-sesion.html
│       web03-csrf.html
│       web04-cors.html
│       web05-xss.html
│       web06-control-acceso.html
│       web07-inyecciones.html
│       web08-subir-cv-ssrf.html
│       web09-cabeceras.html
│       web10-carreras.html
│
└───tools
    │   mkguide.py
    │   mkpage.py
    │   seqdiag.py
    │
    └───test
            cdp.mjs
            links.mjs
            map-lint.mjs
            quiz-bias.mjs
            shots.mjs
            test-page.mjs
```
<!-- tree:end -->

| Ruta | Para qué |
|---|---|
| `index.html` + `assets/css/home.css` + `assets/js/pages/home.js` | Portada: mapa de la ruta del curso, "continuar donde quedaste", plan por partes y respaldo del progreso |
| `glosario.html` | Glosario con buscador y filtro por categoría; lo arma `core/glossary.js` |
| `drive.html`, `oauth-drive.html`, `core/drive.js`, `core/oauth-drive.js` | Copia del progreso en Google Drive sin servidor: la página que explica el flujo y sus debilidades, la página de vuelta de OAuth y la lógica (token en memoria, unión, botón de la barra superior y panel de la portada). En Google Cloud tienen que estar registrados el origen `https://oskarcj4.github.io` y la URI exacta `…/system-complete-design/oauth-drive.html` |
| `proyectos.html` + `assets/css/projects.css` + `assets/js/pages/projects.js` | "Aplicación de conocimiento": índice de mini-proyectos en Java y Spring Boot y de tutoriales de AI Engineering (`#ia-engineering`), con sus datos en `data/projects.data.js` (`tracks`, `capstones` y `aiTracks`; cada proyecto con `tier`, `status`, `mods` y `repo`, obligatorio para publicarlo) |
| `proyectos/` + `assets/js/pages/project-guide.js` + `project-state.js` | Una guía por proyecto, generada con `tools/mkguide.py` y editada después a mano. `project-guide.js` arma la ruta de proyectos (las tres series siempre, cada una con su encabezado `p.route-series` y "N de M publicadas", y las guías propuestas como próximamente) y el anterior/siguiente (dentro de cada serie), resalta java, javascript, yaml, xml, bash, nginx, ini, toml y dockerfile (python, sql y json los resalta `sd.js`), le pone ruta y botón de copiar a cada `<pre data-file>`, dibuja las marcas de los recorridos (`# (N)`, `-- (N)`, `// (N)`, `; (N)` y `<!-- (N) -->`) y le pone a cada `.file-card[data-where]` una miniatura de la figura `[data-arch]` con su pieza resaltada; `project-state.js` guarda el enlace al repositorio y las comprobaciones de cada guía |
| `assets/js/data/projects/` | Las decisiones guiadas de cada guía, con `SD.defineExercise('aNN-…')` o `SD.defineExercise('iaNN-…')` |
| `modules/` | Una página por módulo y por checkpoint, generada con `mkpage.py` y editada después a mano |
| `assets/css/tokens.css` | Colores semánticos en claro y oscuro, paleta de capas `--l-*`, tipografía y espacios |
| `assets/css/layout.css` | Barra superior, sidebar, índice lateral y responsive |
| `assets/css/components.css` | Todos los componentes del contenido y de los widgets |
| `assets/css/map.css` | Motor de mapas |
| `assets/js/core/` | `sd.js` (espacio de nombres y utilidades), `progress.js`, `nav.js`, `glossary.js`, `quiz.js` y `exercise.js` (ejercicios guiados) |
| `assets/js/map/` | `map-engine.js` (pan, zoom, minimapa, panel de 5 pestañas) y `flow-sim.js` (escenarios animados) |
| `assets/js/widgets/` | Calculadoras y simuladores; uno o dos widgets por archivo |
| `assets/js/data/` | `course.data.js` (estructura y estado de cada módulo), `glossary.data.js`, `llm.data.js` (modelos y GPUs), `maps/`, `quizzes/` y `exercises/` |
| `tools/mkpage.py` | Genera la página de un módulo a partir de un fragmento con `<!--META-->` |
| `tools/mkguide.py` | Genera la página de una guía de proyecto a partir de un fragmento con `<!--META-->`; `<!--SRC ruta-->` inserta un archivo de código ya escapado |
| `tools/seqdiag.py` | Genera diagramas de secuencia en SVG con las clases del curso |
| `tools/test/` | Arnés de pruebas con Chrome headless por DevTools Protocol |
| `PLAN.md`, `PROGRESO.md` | Currículo completo y estado de traspaso entre sesiones |
