# PLAN_GUIAS_RESTANTES.md: las 18 guías que faltan

> Aprobado el 2026-12-28. Tres agentes por oleada, un PR por guía. El líder define el encargo, revisa, toca los
> archivos compartidos y fusiona. Los agentes `implementer` (Sonnet) escriben; `Explore` (Haiku) busca.
> Fuera de alcance: WEB11 y WEB12 (no aprobadas), M40 y M41 (son módulos).

## 1. Oleadas y estado

El orden de la fila es el orden de merge. Cada oleada parte de `origin/main` con la anterior fusionada.

| Oleada | Guía | Rama | Plantilla | Estado |
|---|---|---|---|---|
| 1 | ML05 | `feat/guia-ml05-ranker` | ML04 | Pendiente (código hecho en `borradores/ml05src/`) |
| 1 | A16 | `feat/guia-a16-busqueda` | A15, A28 | Pendiente |
| 1 | A17 | `feat/guia-a17-cercania` | A09 | Pendiente |
| 2 | A18 | `feat/guia-a18-kafka` | A09 | Pendiente |
| 2 | A19 | `feat/guia-a19-gitops` | A07 | Pendiente |
| 2 | A20 | `feat/guia-a20-inferencia-cpu` | A14 | Pendiente |
| 3 | A21 | `feat/guia-a21-chat` | A14 | Pendiente |
| 3 | ML06 | `feat/guia-ml06-neo4j` | ML04 | Pendiente |
| 3 | ML07 | `feat/guia-ml07-bandits` | ML04 | Pendiente |
| 4 | A22 | `feat/guia-a22-cuotas` | A14 | Pendiente |
| 4 | A23 | `feat/guia-a23-whatsapp` | A09 | Pendiente |
| 4 | ML08 | `feat/guia-ml08-ab` | ML04 | Pendiente |
| 5 | A24 | `feat/guia-a24-twitter` | A09 | Pendiente |
| 5 | A25 | `feat/guia-a25-docs` | A11 | Pendiente |
| 5 | A26 | `feat/guia-a26-cdn` | A11 | Pendiente |
| 6 | C1 | `feat/guia-c1-pagos` | A15, A28 | Pendiente |
| 6 | C2 | `feat/guia-c2-pedidos` | A15, A28 | Pendiente |
| 6 | ML09 | `feat/guia-ml09-feed` | ML04 | Pendiente |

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

## 3. Notas por guía

- **ML05:** usa MovieLens, no RetailRocket. La página se escribe desde `borradores/ml05src/`; el traspaso está en
  `PROGRESO.md` ("ML05 en curso").
- **C1:** retoma V1 de `BLUEPRINT_PAGOS.md` y suma el ledger de doble entrada, la conciliación y las réplicas.
- **C2 y ML09:** integran guías anteriores, pero traen sus archivos completos.

## 4. Revisión y merge, una guía a la vez

1. El líder revisa el diff. Las fallas vuelven al mismo agente; tras dos vueltas las arregla el líder.
2. `git merge origin/main` dentro de la rama, sin rebase.
3. Commit de publicación: `status: 'ready'`, `href`, `repoName`, glosario, `proyectos.html`, promesas, `CLAUDE.md`,
   `PROGRESO.md` y la tabla de arriba.
4. Pruebas otra vez sobre la rama integrada.
5. Push, PR a `main`, merge con el SHA revisado, y se comprueba el deploy antes de seguir con la siguiente.
