import re, textwrap
from pathlib import Path

ROOT = Path(r'C:\Users\oskar\Desktop\ia-system-desing')
tpl = (ROOT / 'modules' / 'checkpoint-e.html').read_text(encoding='utf-8')
DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'


def t(x, y, s, cls='dg-tiny', anchor='middle'):
    return f'<text class="{cls}" x="{x:g}" y="{y:g}" text-anchor="{anchor}">{s}</text>'


def box(x, y, w, h, label, sub, layer):
    out = [f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>',
           t(x + w / 2, y + 20, label, 'dg-label')]
    if sub:
        out.append(t(x + w / 2, y + 36, sub))
    return out


def edge(d, fid, extra=''):
    return f'<path class="dg-edge" d="{d}" marker-end="url(#{fid}a)"{extra}/>'


def marker(fid):
    return (f'<defs><marker id="{fid}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="dg-arrow"/></marker></defs>')


def svg(fid, w, h, title, desc, body):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="{fid}t {fid}d">\n<title id="{fid}t">{title}</title>\n'
            f'<desc id="{fid}d">{desc}</desc>\n{marker(fid)}\n' + '\n'.join(body) + '\n</svg>')


def figure(svgtxt, cap):
    return (f'<figure class="figure">\n  <div class="figure-frame">\n{svgtxt}\n  </div>\n'
            f'  <figcaption>{cap}</figcaption>\n</figure>\n')


# ---------------------------------------------------------------- Figura G.1: la arquitectura de Flotilla
f = 'fcpg1'
b = []
b.append(f'<rect class="dg-frame" x="370" y="24" width="230" height="236" rx="10" style="stroke-dasharray: 6 4"/>')
b.append(t(382, 44, 'Clúster de Kubernetes', 'dg-group', 'start'))
b.append(f'<rect class="dg-frame" x="625" y="24" width="130" height="154" rx="10" style="stroke-dasharray: 6 4"/>')
b.append(t(637, 44, 'Datos', 'dg-group', 'start'))
b += box(20, 40, 150, 50, 'App de conductores', 'GPS y fotos de entrega', 'client')
b += box(20, 105, 150, 50, 'Panel de clientes', 'empresas con su login', 'client')
b += box(20, 170, 150, 50, 'Integraciones', 'API con llave por cliente', 'client')
b += box(215, 95, 120, 70, 'Borde', 'CDN, WAF e ingress', 'edge')
b += box(395, 56, 180, 46, 'api', 'pedidos, rutas, fotos', 'service')
b += box(395, 122, 180, 46, 'panel', 'clientes y soporte', 'service')
b += box(395, 188, 180, 46, 'workers', 'webhooks y facturación', 'queue')
b += box(640, 56, 100, 46, 'PostgreSQL', 'clientes y rutas', 'db')
b += box(640, 122, 100, 46, 'S3', 'comprobantes', 'db')
b += box(640, 192, 100, 46, 'PSP', 'cobros', 'external')
b += box(20, 300, 170, 46, 'GitHub Actions', 'build y pruebas', 'service')
b += box(240, 300, 150, 46, 'Registro', 'imágenes', 'cache')
b += box(640, 300, 110, 46, 'Correo', 'del dominio', 'external')
b.append(edge('M170 65 L213 113', f))
b.append(edge('M170 130 L213 130', f))
b.append(edge('M170 195 L213 147', f))
b.append(edge('M335 118 L393 82', f))
b.append(edge('M335 142 L393 145', f))
b.append(edge('M575 79 L638 79', f))
b.append(edge('M575 145 L638 145', f))
b.append(edge('M575 211 L638 215', f))
b.append(edge('M575 226 L660 298', f))
b.append(edge('M190 323 L238 323', f))
b.append(edge('M390 318 L483 262', f))
b.append('<path class="dg-feedback" d="M198 30 V270"/>')
b.append(t(198, 284, 'frontera de internet'))
fig1 = figure(svg(f, 770, 362, 'La arquitectura de Flotilla',
    'A la izquierda, desde internet: la app de conductores, el panel de clientes y las integraciones por API. Todo entra por el borde '
    '(CDN, WAF e ingress) al clúster de Kubernetes, que corre la api, el panel y los workers. La api escribe en PostgreSQL, el panel lee '
    'los comprobantes de S3 y los workers hablan con el proveedor de pagos y mandan correo. Abajo, GitHub Actions construye las imágenes, '
    'las sube al registro y el clúster las despliega desde ahí.', b),
    '<b>Figura G.1.</b> Flotilla, la startup del diseño. Las tres piezas del clúster hablan con la base; la figura dibuja un camino por servicio '
    'para que se lea. La línea punteada separa internet del borde. ' + REF)

# ---------------------------------------------------------------- Figura G.2: el plan del año
f = 'fcpg2'
rows = [
    ('Threat model', 'client', ['DFD y STRIDE en una tarde: diez amenazas', 'Revisar en cada diseño nuevo', 'LINDDUN de los datos de GPS', 'Repaso anual con los incidentes']),
    ('Pipeline', 'service', ['gitleaks, push protection y Trivy que bloquea', 'Semgrep con reglas propias y pruebas de BOLA', 'SBOM, firma y admisión por firma', 'ZAP baseline contra staging']),
    ('Vulnerabilidades', 'queue', ['Inventario por digest de lo que corre', 'Matriz de cuatro datos y plazos', 'Excepciones con dueño que vencen', 'MTTR, cumplimiento y deuda']),
    ('Detección', 'db', ['SIEM con cinco fuentes y alertas de silencio', 'Detecciones 1 a 5 con pruebas', 'Detecciones 6 a 10 con pruebas', 'Caza trimestral y mapa de cobertura']),
    ('Respuesta', 'gpu', ['Roles, canal y tres playbooks', 'Primer ejercicio de mesa', 'Kit forense y snapshots probados', 'Simulacro de una llave filtrada']),
    ('Red y correo', 'edge', ['DMARC p=none con rua procesado', 'p=quarantine; registro de DNS al SIEM', 'p=reject; MTA-STS en testing', 'MTA-STS en enforce; vigilar CT']),
]
b = []
cw, x0, rh, y0 = 146, 150, 66, 44
for i, q in enumerate(['Trimestre 1', 'Trimestre 2', 'Trimestre 3', 'Trimestre 4']):
    b.append(t(x0 + 6 + i * cw + (cw - 8) / 2, 28, q, 'dg-group'))
for r, (name, layer, cells) in enumerate(rows):
    y = y0 + r * rh
    b.append(t(20, y + rh / 2 + 2, name, 'dg-label', 'start'))
    for c, txt in enumerate(cells):
        x = x0 + 6 + c * cw
        b.append(f'<rect class="dg-layer" style="--c: var(--l-{layer})" x="{x}" y="{y}" width="{cw - 8}" height="{rh - 8}" rx="6"/>')
        lines = textwrap.wrap(txt, 22)[:3]
        top = y + (rh - 8) / 2 - (len(lines) - 1) * 7 + 4
        for j, ln in enumerate(lines):
            b.append(t(x + (cw - 8) / 2, top + j * 14, ln))
h2 = y0 + len(rows) * rh + 8
fig2 = figure(svg(f, 770, h2, 'El programa del primer año, trimestre por trimestre',
    'Una rejilla de seis filas (threat model, pipeline, vulnerabilidades, detección, respuesta, red y correo) por cuatro trimestres. '
    'El primer trimestre pone lo barato que más protege: el modelo, los bloqueos de secretos y dependencias, el inventario, un SIEM con cinco '
    'fuentes, los roles de respuesta y DMARC en modo de reporte. Los trimestres siguientes suben cada fila un escalón.', b),
    '<b>Figura G.2.</b> El plan del año. Cada fila sube un escalón por trimestre, y el primero pone lo más barato que más protege. ' + REF)

# ---------------------------------------------------------------- contenido
M = lambda f, a, txt: f'<a href="{f}.html#{a}">{txt}</a>'
body = f'''      <header class="title-block">
        <h1>Checkpoint G: el blue team de una startup</h1>
        <p class="lead">La Parte VII termina aquí. El examen cruza los ocho módulos de Blue Team y DevSecOps en situaciones concretas, y el diseño te pide el programa de seguridad del primer año de una startup que no tiene ninguno: con una persona y media y un presupuesto fijo, qué haces primero, qué bloquea, qué miras y qué haces cuando algo dispara.</p>
        <dl class="tb-grid">
          <div><dt>Plano</dt><dd>CP-G</dd></div>
          <div><dt>Parte</dt><dd>VII. Blue Team y DevSecOps</dd></div>
          <div><dt>Duración</dt><dd>90 min</dd></div>
          <div><dt>Requisitos previos</dt><dd>M54 a M61</dd></div>
          <div><dt>Estado</dt><dd data-status="cpg">Sin empezar</dd></div>
        </dl>
      </header>
<section class="objectives" data-toc="skip" aria-labelledby="obj">
  <h2 class="plain" id="obj">Qué vas a demostrar</h2>
  <ul>
    <li>Sacar de un threat model las decisiones de todo lo demás: qué bloquea el pipeline, qué se prioriza, qué se registra y qué se detecta.</li>
    <li>Endurecer la cadena de suministro y el clúster con controles que se comprueban, no con promesas.</li>
    <li>Priorizar vulnerabilidades y escribir detecciones con la capacidad real del equipo, con las cuentas a la vista.</li>
    <li>Responder a un incidente sin destruir la evidencia, y cerrar con acciones que cambian un control o una detección.</li>
  </ul>
</section>

<h2 id="examen"><span class="sec-num">G.1</span>El examen</h2>

<p>Veinte preguntas: cuatro por cada par de módulos (M54 y M55, M56 y M57, M58 y M59, M60 y M61) y cuatro que cruzan la parte. Se aprueba con el 70&#8239;%. Cada explicación dice qué módulo repasar si fallaste, y puedes repetirlo las veces que quieras. Aprobarlo habilita el botón para marcar el checkpoint como completado, al final de la página. Como toda la parte, el examen es defensivo: pregunta por el control, su rastro y su respuesta.</p>

<div data-quiz="cpg"></div>

<h2 id="diseno"><span class="sec-num">G.2</span>Diseño: el primer año de seguridad de Flotilla</h2>

<p><b>Flotilla</b> es una startup de 40 personas con un SaaS de gestión de flotas de reparto. Las empresas clientes cargan sus pedidos por el panel o por una API con llave; los conductores usan una app que manda la posición GPS y la foto o la firma de cada entrega. Todo corre en un clúster de Kubernetes en la nube, con PostgreSQL para clientes y rutas, un bucket con los comprobantes, un proveedor de pagos para cobrar y GitHub Actions para construir. Es la figura G.1.</p>

{fig1}
<p>Hasta hoy nadie se ocupó de la seguridad. Acaban de contratar a una persona para el puesto y pueden sumarle un día por semana de alguien de SRE; el presupuesto de herramientas es fijo y chico. Un cliente grande pide, para renovar, ver el programa del año. Tu trabajo es escribirlo como un design doc corto, con estas partes:</p>
<ol>
  <li><b>Threat model</b> ({M('m54-threat-modeling', 'dfd', 'M54')}): el DFD con sus fronteras, las amenazas que salen de STRIDE por elemento y la decisión de cada una (mitigar, aceptar, transferir o evitar). Las ubicaciones de los conductores son datos personales: di qué hace con ellas LINDDUN.</li>
  <li><b>Pipeline</b> ({M('m55-appsec', 'pipeline', 'M55')}): qué herramienta corre en cada etapa, qué bloquea y qué solo avisa, y cómo se atrapan las fallas que ningún escáner ve.</li>
  <li><b>Cadena y clúster</b> ({M('m56-supply-chain', 'tienda', 'M56')}, {M('m57-contenedores-k8s', 'capas', 'M57')}): cómo se sabe que lo que corre es lo que se construyó desde main, y qué aguanta el clúster si alguien entra a un pod.</li>
  <li><b>Vulnerabilidades</b> ({M('m58-vulnerabilidades', 'priorizar', 'M58')}): el primer escaneo va a devolver miles de hallazgos. Cómo quitas el ruido, cómo ordenas, qué plazos fijas y cómo funcionan las excepciones.</li>
  <li><b>Detección</b> ({M('m59-deteccion', 'tienda', 'M59')}, {M('m61-red-correo', 'tienda', 'M61')}): qué fuentes registras con ese presupuesto, cuáles son las diez primeras detecciones (fuente, técnica de ATT&amp;CK y de qué amenaza sale cada una) y qué se publica en el DNS del dominio.</li>
  <li><b>Respuesta</b> ({M('m60-respuesta-forense', 'preparar', 'M60')}): roles, canales y playbooks; qué haces en la primera hora si el CI filtra una llave de la nube; y cómo un postmortem cambia el programa.</li>
  <li><b>El año y el presupuesto</b>: en qué orden, con las horas que hay. Las cuentas van a la vista y los supuestos se dicen como supuestos.</li>
</ol>
<p>No hace falta coincidir con la solución de referencia. Lo que importa es que cada control salga de una amenaza y tenga una forma de comprobarse, y que el plan entre en las horas que hay.</p>

<h2 id="solucion"><span class="sec-num">G.3</span>Solución de referencia</h2>

<p>Hay más de una buena respuesta. Esta sigue el mismo hilo de la parte: el modelo decide, el pipeline y el clúster previenen, la gestión de vulnerabilidades ordena, la detección mira y la respuesta aprende.</p>

<details class="solution" data-toc="skip">
  <summary>Ver la solución de referencia</summary>
  <div class="solution-body">

    <h3>Threat model (M54)</h3>
    <p>Una tarde con la persona de seguridad, alguien del backend y alguien de producto sobre la figura G.1. Las fronteras son tres: internet y el borde, el clúster y los datos, y la cadena de build. De STRIDE por elemento salen estas diez, ordenadas por la matriz de probabilidad por impacto {REF}:</p>
    <div class="table-wrap">
      <table class="t">
        <thead><tr><th class="r">#</th><th>Elemento</th><th>Letra</th><th>Amenaza</th><th>Decisión</th></tr></thead>
        <tbody>
          <tr><td class="r">1</td><td>api</td><td>I</td><td>Un cliente lee rutas o comprobantes de otro cambiando un id (BOLA)</td><td>Mitigar: autorizar por fila y prueba de abuso</td></tr>
          <tr><td class="r">2</td><td>Integraciones</td><td>S</td><td>Una llave de API filtrada por un cliente se usa desde otro lado</td><td>Mitigar: llaves con alcance, rotación y límite por llave</td></tr>
          <tr><td class="r">3</td><td>panel</td><td>E</td><td>Una cuenta de cliente llega a las funciones de soporte</td><td>Mitigar: rol propio, SSO con MFA para el equipo</td></tr>
          <tr><td class="r">4</td><td>workers</td><td>S</td><td>Un webhook falso marca una factura como cobrada</td><td>Mitigar: firma y consulta al PSP</td></tr>
          <tr><td class="r">5</td><td>Cadena de build</td><td>T</td><td>Una dependencia o una acción comprometida entra en la imagen</td><td>Mitigar: lockfile, acciones por SHA, SBOM y firma</td></tr>
          <tr><td class="r">6</td><td>Flujo api a S3</td><td>I</td><td>Un bucket o una URL firmada de larga vida expone las fotos</td><td>Mitigar: bucket privado, URLs de minutos</td></tr>
          <tr><td class="r">7</td><td>GitHub Actions</td><td>E</td><td>Una llave de la nube en el CI da acceso a la cuenta</td><td>Evitar: OIDC, sin llaves de larga vida</td></tr>
          <tr><td class="r">8</td><td>panel</td><td>R</td><td>Soporte cambia una ruta o borra pedidos sin rastro</td><td>Mitigar: log de auditoría fuera del alcance del panel</td></tr>
          <tr><td class="r">9</td><td>Correo</td><td>S</td><td>Alguien manda facturas falsas con el nombre de Flotilla</td><td>Mitigar: SPF, DKIM y DMARC en reject</td></tr>
          <tr><td class="r">10</td><td>Borde</td><td>D</td><td>Un DDoS volumétrico</td><td>Transferir: el proveedor del borde</td></tr>
        </tbody>
      </table>
    </div>
    <p>Las posiciones de los conductores son datos personales que dicen dónde vive y por dónde se mueve una persona. LINDDUN pide minimizar: la posición fina se guarda 30 días para resolver reclamos y después queda solo el recorrido resumido de cada entrega; el panel de un cliente ve solo a sus conductores en horario de trabajo. El modelo se revisa con cada diseño que cruce una frontera, no una vez al año.</p>

    <h3>Pipeline (M55)</h3>
    <ul>
      <li><b>Bloquea</b> lo de alta precisión: gitleaks en pre-commit y push protection en el servidor; Trivy con una crítica o alta que tiene arreglo; y unas pocas reglas propias de Semgrep sobre código nuevo (consultas armadas con texto, una ruta sin la comprobación de dueño).</li>
      <li><b>Avisa</b> el resto: el SAST de reglas genéricas, ZAP baseline contra staging y las dependencias sin arreglo.</li>
      <li><b>Lo que ningún escáner ve</b> (amenazas 1 y 3) se atrapa con revisión de código de otra persona y pruebas de abuso: cada endpoint que recibe un id tiene una prueba que pide el recurso de otro cliente y espera un 404.</li>
      <li>Una llave que llega al repositorio se da por comprometida: se desactiva y se rota, aunque se borre el commit.</li>
    </ul>

    <h3>Cadena y clúster (M56, M57)</h3>
    <ul>
      <li><b>Fuente y CI:</b> main protegida con revisión, MFA obligatoria en GitHub, acciones fijadas por SHA con Renovate, permisos mínimos del token y OIDC hacia la nube (amenazas 5 y 7).</li>
      <li><b>Artefacto:</b> SBOM en CycloneDX adjunto a cada imagen y firma keyless con cosign desde el workflow de main. El SBOM es lo que responde en minutos "¿tenemos esta librería?" el día de la próxima Log4Shell.</li>
      <li><b>Admisión:</b> el namespace de la app en <code>enforce: baseline</code> y <code>audit: restricted</code> hasta que el audit log quede limpio; imágenes por digest y firmadas por el workflow de main, o el pod no entra.</li>
      <li><b>Dentro del clúster:</b> NetworkPolicy que niega todo y una por servicio, pods sin token de service account, Secrets cifrados con KMS y sin <code>get</code> ni <code>list</code> para las personas, IMDSv2 con un salto, y Falco con la regla de shell en un contenedor.</li>
      <li>Cada fila se comprueba con algo que falla: un pod sin firmar rechazado en staging, la metadata que no responde desde un pod, <code>kubectl auth can-i --list</code> por identidad.</li>
    </ul>

    <h3>Vulnerabilidades (M58)</h3>
    <ul>
      <li><b>Ruido primero:</b> agrupar por CVE, paquete y versión; dejar fuera lo que no corre (el inventario por digest dice qué corre), lo que no llega a la imagen final (build multi-stage) y, donde la herramienta lo calcula, lo que no se alcanza.</li>
      <li><b>Orden con cuatro datos:</b> KEV y EPSS para la probabilidad, la exposición (internet, red interna o solo local), el impacto técnico del vector CVSS y la criticidad del activo: la api y la base valen más que la página de estado.</li>
      <li><b>Plazos por clase</b> {REF}: Actuar en 72 h con mitigación el mismo día, Atender en 14 días, Seguir de cerca en 60 días con revisión semanal del EPSS y el KEV, y el resto con la actualización normal de dependencias.</li>
      <li><b>Excepciones que vencen:</b> dueño, motivo, control compensatorio y fecha. Se aprueban antes de que venza el plazo y vencen solas.</li>
      <li><b>Métricas:</b> MTTR por clase, cumplimiento de plazos y deuda abierta, no "cantidad de hallazgos cerrados".</li>
    </ul>

    <h3>Detección (M59, M61)</h3>
    <p>Las fuentes con más señal por gigabyte primero: autenticación (SSO, VPN), CloudTrail, el audit log de Kubernetes, Falco, los logs de la api, el panel y los workers, y el registro del resolver de DNS. Cada fuente lleva su alerta de silencio. Las diez primeras detecciones, sin depender de un IOC {REF}:</p>
    <div class="table-wrap">
      <table class="t">
        <thead><tr><th class="r">#</th><th>Detección</th><th>Fuente</th><th>ATT&amp;CK</th><th>Amenaza</th></tr></thead>
        <tbody>
          <tr><td class="r">1</td><td>Una cuenta pide más de 500 rutas o comprobantes ajenos en una hora</td><td>api</td><td>T1213</td><td>1</td></tr>
          <tr><td class="r">2</td><td>Una llave de API usada desde un país o un ASN nuevo para ese cliente</td><td>api</td><td>T1078</td><td>2</td></tr>
          <tr><td class="r">3</td><td>Password spraying contra el panel</td><td>panel</td><td>T1110.003</td><td>3</td></tr>
          <tr><td class="r">4</td><td>Más de 10 webhooks con firma inválida en 5 minutos</td><td>workers</td><td>T1190</td><td>4</td></tr>
          <tr><td class="r">5</td><td>Un workflow cambia sus permisos o deja de fijar una acción por SHA</td><td>GitHub</td><td>T1195</td><td>5</td></tr>
          <tr><td class="r">6</td><td>Una imagen sin firma intenta entrar al clúster</td><td>Admisión</td><td>T1525</td><td>5</td></tr>
          <tr><td class="r">7</td><td>Alguien apaga CloudTrail o crea una llave de acceso</td><td>CloudTrail</td><td>T1562.008, T1098</td><td>7</td></tr>
          <tr><td class="r">8</td><td>Una shell dentro de un contenedor de la api</td><td>Falco</td><td>T1059</td><td>1, 5</td></tr>
          <tr><td class="r">9</td><td>Soporte borra o cambia más de 20 pedidos en una hora</td><td>panel</td><td>T1485</td><td>8</td></tr>
          <tr><td class="r">10</td><td>Una IP nueva manda más de 100 mensajes como Flotilla en los reportes DMARC</td><td>DMARC rua</td><td>T1566</td><td>9</td></tr>
        </tbody>
      </table>
    </div>
    <p>Cada regla vive en el repositorio como Sigma, con un caso que debe disparar y otro que no, y una prueba en el pipeline. En el DNS del dominio: SPF con <code>-all</code>, DKIM de 2048 bits, DMARC que sube de <code>p=none</code> a <code>reject</code> mientras se procesan los reportes, <code>v=spf1 -all</code> y <code>np=reject</code> para lo que no envía, y MTA-STS en testing antes de enforce. Los dominios parecidos se vigilan en Certificate Transparency.</p>
    <p>El costo del SIEM se cuenta, no se adivina. Con un supuesto de 8 GB por día de todas las fuentes, 90 días en caliente son 8 × 90 = 720 GB, y un año en frío comprimido 10 a 1 son 8 × 365 / 10 = 292 GB. Si el presupuesto no da, se baja la retención en caliente de la fuente más ruidosa, no la de autenticación.</p>

    <h3>Respuesta (M60)</h3>
    <ul>
      <li><b>Preparar:</b> quién decide (la persona de seguridad, con el CTO como suplente), un canal fuera de la infraestructura propia, y tres playbooks: llave de la nube filtrada, cuenta de cliente tomada y pod comprometido. Un ejercicio de mesa por trimestre.</li>
      <li><b>La primera hora de la llave filtrada:</b> desactivar la llave, no borrarla; buscar en CloudTrail todo lo que hizo desde que se creó; si hubo lecturas del bucket, activar los eventos de datos para medir qué se leyó. Con un pod sospechoso, cuarentena con NetworkPolicy y cambio de etiqueta, sin borrarlo, y la evidencia en el orden de volatilidad, escrita fuera del sistema.</li>
      <li><b>Cerrar:</b> postmortem sin culpas donde cada acción cae en una pieza del programa: el modelo, el pipeline, una detección o el playbook. Si los clientes tienen que enterarse, el texto lo revisa alguien de legal con los plazos de notificación que correspondan.</li>
    </ul>

    <h3>El año y el presupuesto</h3>
    {fig2}
    <p>Las horas, con supuestos dichos como supuestos: una persona a tiempo completo da unas 1 600 horas de trabajo útil al año (40 horas por 40 semanas, descontando vacaciones, reuniones y formación), y un día por semana de SRE suma 1 600 × 0.2 = 320. En total, 1 920 horas {REF}:</p>
    <div class="table-wrap">
      <table class="t">
        <thead><tr><th>Área</th><th class="r">Horas</th><th>En qué se van</th></tr></thead>
        <tbody>
          <tr><td>Threat model</td><td class="r">120</td><td>La sesión inicial y una revisión corta por cada diseño nuevo</td></tr>
          <tr><td>Pipeline</td><td class="r">360</td><td>Las herramientas, las reglas propias y las pruebas de abuso con el equipo</td></tr>
          <tr><td>Vulnerabilidades</td><td class="r">300</td><td>El inventario, el triaje semanal y las excepciones</td></tr>
          <tr><td>Detección</td><td class="r">560</td><td>Las fuentes, las diez reglas con sus pruebas y la caza trimestral</td></tr>
          <tr><td>Respuesta</td><td class="r">280</td><td>Los playbooks, los ejercicios y el kit forense</td></tr>
          <tr><td>Red y correo</td><td class="r">120</td><td>DNS, DMARC por etapas y MTA-STS</td></tr>
          <tr><td>Reserva para incidentes</td><td class="r">180</td><td>Lo que no se planea</td></tr>
          <tr><td><b>Total</b></td><td class="r"><b>1 920</b></td><td>120 + 360 + 300 + 560 + 280 + 120 + 180</td></tr>
        </tbody>
      </table>
    </div>
    <p>Las herramientas del plan tienen versiones de código abierto (gitleaks, Semgrep, Trivy, Syft, cosign, Kyverno, Falco, Wazuh, Zeek), que son las que arman las guías SEC00 a SEC08, así que el presupuesto fijo se va sobre todo en el almacenamiento del SIEM y en el tiempo de las personas. Lo que queda fuera del año, y el documento lo dice: un EDR en cada nodo (Discovery y Collection casi no se ven sin él) y un pentest externo, que llega mejor después de que el modelo y las pruebas de abuso cerraron lo obvio.</p>

  </div>
</details>

<h2 id="repaso"><span class="sec-num">G.4</span>Qué repasar según tus errores</h2>

<p>Si fallaste varias de un bloque, vuelve a su módulo antes de seguir. Si quieres construirlo, las guías {M('../proyectos/sec00-laboratorio', 'excusa', 'SEC00')} a {M('../proyectos/sec08-triaje', 'excusa', 'SEC08')} arman cada pieza sobre Tienda Norte.</p>

<div class="table-wrap">
  <table class="t">
    <thead><tr><th>Si fallaste en…</th><th>Repasa</th></tr></thead>
    <tbody>
      <tr><td>Letras de STRIDE, las cuatro respuestas a un riesgo, la matriz</td><td><a href="m54-threat-modeling.html">M54 — Threat modeling</a></td></tr>
      <tr><td>Qué bloquea el pipeline, BOLA, secretos en el código</td><td><a href="m55-appsec.html">M55 — AppSec en el ciclo de vida</a></td></tr>
      <tr><td>SBOM y VEX, SLSA y la provenance, la firma sin llaves</td><td><a href="m56-supply-chain.html">M56 — Cadena de suministro</a></td></tr>
      <tr><td>Pod Security Standards, Secrets, admisión</td><td><a href="m57-contenedores-k8s.html">M57 — Contenedores y Kubernetes</a></td></tr>
      <tr><td>KEV, EPSS, CVSS y la prioridad con cuatro datos</td><td><a href="m58-vulnerabilidades.html">M58 — Gestión de vulnerabilidades</a></td></tr>
      <tr><td>Precisión, fatiga de alertas, detecciones sin IOC</td><td><a href="m59-deteccion.html">M59 — Detection engineering y el SOC</a></td></tr>
      <tr><td>Contener sin destruir, orden de volatilidad, el postmortem</td><td><a href="m60-respuesta-forense.html">M60 — Respuesta a incidentes y forense</a></td></tr>
      <tr><td>Alineación de DMARC, dominios parecidos, el DNS como señal</td><td><a href="m61-red-correo.html">M61 — Seguridad de red y del correo</a></td></tr>
    </tbody>
  </table>
</div>

<p>Con esto cierras la Parte&nbsp;VII. Viste la defensa de un sistema de punta a punta: el modelo que dice qué puede salir mal, el pipeline y la cadena que impiden que entre, el clúster que aguanta si entra, la gestión de vulnerabilidades que ordena lo que falta, la detección que mira y la respuesta que contiene y aprende. Todo con la misma regla: cada control sale de una amenaza y tiene una forma de comprobarse.</p>

<div data-checkpoint="cpg"></div>
'''

i = tpl.index('      <header class="title-block">')
j = tpl.index('<div data-checkpoint="cpe"></div>') + len('<div data-checkpoint="cpe"></div>\n')
out = tpl[:i] + body + tpl[j:]
out = out.replace('<title>CP-E. Checkpoint E: endurece una plataforma</title>', '<title>CP-G. Checkpoint G: el blue team de una startup</title>')
out = re.sub(r'<meta name="description" content="[^"]*">',
             '<meta name="description" content="Examen integrador de la Parte VII (M54 a M61) y un diseño: el programa de seguridad del primer año de una startup, del threat model a la respuesta, con solución de referencia.">', out, count=1)
out = out.replace('data-module="cpe"', 'data-module="cpg"').replace('quizzes/cpe.data.js', 'quizzes/cpg.data.js')
assert 'cpe' not in out, [m.start() for m in re.finditer('cpe', out)]
(ROOT / 'modules' / 'checkpoint-g.html').write_text(out, encoding='utf-8')
print('ok', len(out))
