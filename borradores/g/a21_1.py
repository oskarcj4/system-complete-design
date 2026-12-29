# Helpers y figuras de A21. Lo usan a21_2.py, a21_3.py y a21.py.
import html, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "borradores" / "a21src"
sys.path.insert(0, str(ROOT / "tools"))
from seqdiag import seq  # noqa: E402

E = lambda s: html.escape(s, quote=False)


# ---------- SVG ----------
class Svg:
    def __init__(self, sid, title, desc, w=770, h=240):
        self.sid, self.title, self.desc, self.w, self.h = sid, title, desc, w, h
        self.out = []

    def box(self, x, y, w, h, label, sub=None, cls="dg-box", layer=None, part=None, mono=False):
        if cls == "dg-box--em":
            cls = "dg-box dg-box--em"
        if cls == "dg-box--em":
            cls = "dg-box dg-box--em"
        g = f'<g data-part="{part}">' if part else "<g>"
        style = f' style="--c: var(--l-{layer})"' if layer else ""
        c = "dg-layer" if layer else cls
        cx = x + w / 2
        g += f'<rect class="{c}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"{style}/>'
        ty = y + h / 2 + (5 if not sub else -3)
        g += f'<text class="dg-label{" dg-mono" if mono else ""}" x="{cx}" y="{ty}" text-anchor="middle" style="font-size:13px">{E(label)}</text>'
        if sub:
            g += f'<text class="dg-tiny" x="{cx}" y="{ty + 15}" text-anchor="middle">{E(sub)}</text>'
        self.out.append(g + "</g>")

    def line(self, d, cls="dg-edge", arrow=True):
        m = f' marker-end="url(#{self.sid}a)"' if arrow else ""
        self.out.append(f'<path class="{cls}" d="{d}" fill="none"{m}/>')

    def text(self, x, y, s, cls="dg-tiny", anchor="middle"):
        self.out.append(f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{E(s)}</text>')

    def pin(self, x, y, n):
        self.out.append(f'<g class="pl-pin"><circle cx="{x}" cy="{y}" r="10"/><text x="{x}" y="{y + 4}" text-anchor="middle">{n}</text></g>')

    def rect(self, x, y, w, h, cls="dg-box", layer=None):
        style = f' style="--c: var(--l-{layer})"' if layer else ""
        self.out.append(f'<rect class="{"dg-layer" if layer else cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"{style}/>')

    def render(self):
        s = self.sid
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="{s}t {s}d">\n'
                f'<title id="{s}t">{E(self.title)}</title>\n<desc id="{s}d">{E(self.desc)}</desc>\n'
                f'<defs><marker id="{s}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="dg-arrow"/></marker></defs>\n'
                + "\n".join(self.out) + "\n</svg>")


FIG = [0]


def figure(svg, caption, arch=False):
    FIG[0] += 1
    n = FIG[0]
    return (f'<figure class="figure"{" data-arch" if arch else ""}>\n  <div class="figure-frame">\n{svg}\n  </div>\n'
            f'  <figcaption><b>Figura A21.{n}.</b> {caption}</figcaption>\n</figure>\n')


def seqfig(sid, title, desc, actors, msgs, caption, **kw):
    return figure(seq(sid, title, desc, actors, msgs, **kw), caption)


def chain(sid, title, desc, items, caption, h=110, note=None):
    """Cajas en fila unidas por flechas. items: (rótulo, sublínea, clase)."""
    s = Svg(sid, title, desc, 770, h)
    n = len(items)
    gap = 30
    w = (750 - gap * (n - 1)) / n
    for i, (label, sub, cls) in enumerate(items):
        x = 10 + i * (w + gap)
        s.box(round(x, 1), 24, round(w, 1), 56, label, sub, cls=cls)
        if i < n - 1:
            s.line(f"M{x + w + 2:.1f} 52 H{x + w + gap - 2:.1f}")
    if note:
        s.text(385, h - 8, note, "dg-small")
    return figure(s.render(), caption)


def versus(sid, title, desc, left, right, caption):
    """Dos columnas: la opción elegida (dg-ok) y la descartada (dg-bad). (encabezado, [líneas])."""
    rows = max(len(left[1]), len(right[1]))
    h = 56 + rows * 36 + 8
    s = Svg(sid, title, desc, 770, h)
    for x, (head, lines), cls in ((10, left, "dg-ok"), (395, right, "dg-bad")):
        s.text(x + 182, 22, head, "dg-group")
        for i, t in enumerate(lines):
            y = 36 + i * 36
            s.rect(x, y, 365, 30, cls)
            s.text(x + 182, y + 20, t, "dg-small")
    return figure(s.render(), caption)


# ---------- Archivos ----------
CMT = {"java": "// ({n})", "yaml": "# ({n})", "bash": "# ({n})", "sql": "-- ({n})", "nginx": "# ({n})",
       "javascript": "// ({n})", "xml": "<!-- ({n}) -->", "dockerfile": "# ({n})", "css": "/* ({n}) */", "html": "<!-- ({n}) -->"}


def read(path, base=None):
    return ((base or SRC) / path).read_text(encoding="utf-8").rstrip("\n")


def card(path, lines, where, what, who, inp, out, ident, blocks=1):
    size = f"{lines} líneas" + (f", {blocks} bloques" if blocks > 1 else "")
    return (f'<div class="file-card" data-where="{where}">\n'
            f'  <h4 class="file-card-path" id="{ident}">{E(path)}<span class="file-card-size">{size}</span></h4>\n'
            '  <dl class="file-card-rows">\n'
            f'    <div><dt>Qué hace</dt><dd>{what}</dd></div>\n    <div><dt>Quién lo usa</dt><dd>{who}</dd></div>\n'
            f'    <div><dt>Qué entra</dt><dd>{inp}</dd></div>\n    <div><dt>Qué sale</dt><dd>{out}</dd></div>\n'
            '  </dl>\n</div>\n')


def code(lang, text, path=None):
    f = f' data-file="{path}"' if path else ""
    return f'<pre data-lang="{lang}"{f}><code>{E(text)}</code></pre>\n'


def walk(path, lang, where, what, who, inp, out, marks=(), shown=None, base=None, prefix="", full=True):
    """Ficha del archivo, el código partido en bloques con marcas y su clave, y el archivo entero.

    marks: [(fragmento que identifica una línea, explicación)], en el orden del archivo.
    """
    text = read(path, base)
    lines = text.split("\n")
    shown = shown or path
    ident = "archivo-" + prefix + re.sub(r"[^a-z0-9]+", "-", shown.lower()).strip("-")
    pos = []
    start = 0
    for anchor, note in marks:
        for i in range(start, len(lines)):
            if anchor in lines[i]:
                pos.append((i, note))
                start = i + 1
                break
        else:
            raise SystemExit(f"{path}: no encuentro la marca «{anchor}»")
    # Cortes: se abre un bloque nuevo en una marca si el anterior ya pasó de 22 líneas.
    cuts = [0]
    for i, _ in pos:
        cut = i
        while cut > 0 and lines[cut - 1].strip().startswith(("@", "/**", "*", "//", "--")):
            cut -= 1
        if cut - cuts[-1] >= 22:
            cuts.append(cut)
    cuts.append(len(lines))
    blocks = []
    for a, b in zip(cuts, cuts[1:]):
        seg, keys, n = [], [], 0
        for i in range(a, b):
            for j, note in pos:
                if j == i:
                    n += 1
                    indent = re.match(r"\s*", lines[i]).group(0)
                    seg.append(indent + CMT[lang].format(n=n))
                    keys.append(note)
            seg.append(lines[i])
        blocks.append(("\n".join(seg).strip("\n"), keys))
    html_ = card(shown, len(lines), where, what, who, inp, out, ident, len(blocks))
    if not marks:
        return html_ + code(lang, text, shown)
    for seg, keys in blocks:
        html_ += code(lang, seg)
        if keys:
            html_ += '<ol class="code-key">\n' + "".join(f"  <li>{k}</li>\n" for k in keys) + "</ol>\n"
    if full:
        html_ += ('<details class="solution file-full" data-toc="skip">\n'
                  f'  <summary>Ver {E(shown.split('/')[-1])} completo, sin marcas, para copiar</summary>\n  <div class="solution-body">\n'
                  + code(lang, text, shown) + '  </div>\n</details>\n')
    return html_


def decide(decision, discard, wrong):
    return (f'<p><b>La decisión.</b> {decision}</p>\n<p><b>Lo que descartas.</b> {discard}</p>\n'
            f'<p><b>Qué puede salir mal.</b> {wrong}</p>\n')


def callout(kind, label, body):
    return f'<aside class="callout callout--{kind}">\n  <p class="callout-label">{label}</p>\n{body}\n</aside>\n'


def table(head, rows):
    return ('<div class="table-wrap">\n  <table class="t">\n    <thead><tr>' + "".join(f"<th>{h}</th>" for h in head)
            + "</tr></thead>\n    <tbody>\n"
            + "".join("      <tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>\n" for r in rows)
            + "    </tbody>\n  </table>\n</div>\n")


DOC = '<span class="badge badge--doc">Documentado</span>'
REF = '<span class="badge badge--ref">Diseño de referencia</span>'
M = "../modules/"
