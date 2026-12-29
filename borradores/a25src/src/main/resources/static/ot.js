// La misma OT que el servidor, para el navegador. Una operación es un arreglo:
// número positivo conserva, texto inserta, número negativo borra. Las posiciones son unidades UTF-16.
const OT = (() => {
  const isInsert = (c) => typeof c === 'string';
  const isDelete = (c) => typeof c === 'number' && c < 0;

  // Agrega un componente en forma canónica: junta iguales y pone el insert antes que el delete.
  function push(op, c) {
    if (c === 0 || c === '') return;
    const n = op.length;
    if (isInsert(c)) {
      const at = n && isDelete(op[n - 1]) ? n - 1 : n;
      if (at && isInsert(op[at - 1])) op[at - 1] += c;
      else op.splice(at, 0, c);
    } else if (n && typeof op[n - 1] === 'number' && (op[n - 1] > 0) === (c > 0)) {
      op[n - 1] += c;
    } else {
      op.push(c);
    }
  }

  // Conservar al final es implícito.
  function trim(op) {
    if (op.length && typeof op[op.length - 1] === 'number' && op[op.length - 1] > 0) op.pop();
    return op;
  }

  function apply(doc, op) {
    let out = '';
    let at = 0;
    for (const c of op) {
      if (isInsert(c)) out += c;
      else if (c > 0) { out += doc.slice(at, at + c); at += c; }
      else at -= c;
    }
    return out + doc.slice(at);
  }

  // Recorre una operación permitiendo consumir un componente de a pedazos.
  function reader(op) {
    let i = 0;
    let used = 0;
    return {
      peek: () => op[i],
      left: () => (i < op.length ? Math.abs(op[i]) - used : Infinity),
      takeInsert: () => op[i++],
      take(n) {
        if (i >= op.length) return;
        if (n === Math.abs(op[i]) - used) { i++; used = 0; } else used += n;
      }
    };
  }

  // transform(a, b) devuelve [a', b']. En un empate de inserts queda antes b, lo que ya está en el log.
  function transform(a, b) {
    const ra = reader(a);
    const rb = reader(b);
    const a2 = [];
    const b2 = [];
    while (ra.peek() !== undefined || rb.peek() !== undefined) {
      if (isInsert(rb.peek())) {
        const text = rb.takeInsert();
        push(b2, text);
        push(a2, text.length);
        continue;
      }
      if (isInsert(ra.peek())) {
        const text = ra.takeInsert();
        push(a2, text);
        push(b2, text.length);
        continue;
      }
      const n = Math.min(ra.left(), rb.left());
      const aDeletes = isDelete(ra.peek());
      const bDeletes = isDelete(rb.peek());
      if (!aDeletes && !bDeletes) { push(a2, n); push(b2, n); }
      else if (aDeletes && !bDeletes) push(a2, -n);
      else if (!aDeletes) push(b2, -n);
      ra.take(n);
      rb.take(n);
    }
    return [trim(a2), trim(b2)];
  }

  // compose(a, b): una sola operación que equivale a aplicar a y después b.
  function compose(a, b) {
    const out = [];
    const x = a.slice();
    let i = 0;
    // Saca de a hasta n caracteres de su resultado (retain o insert); los delete pasan derecho.
    function pull(n) {
      while (isDelete(x[i])) push(out, x[i++]);
      if (i >= x.length) return n;
      const c = x[i];
      const size = isInsert(c) ? c.length : c;
      if (size <= n) { i++; return c; }
      x[i] = isInsert(c) ? c.slice(n) : c - n;
      return isInsert(c) ? c.slice(0, n) : n;
    }
    for (const c of b) {
      if (isInsert(c)) {
        while (isDelete(x[i])) push(out, x[i++]);
        push(out, c);
        continue;
      }
      let n = Math.abs(c);
      while (n > 0) {
        const piece = pull(n);
        const size = isInsert(piece) ? piece.length : piece;
        if (c > 0) push(out, piece);
        else if (!isInsert(piece)) push(out, -size);   // insertar y después borrar se anulan
        n -= size;
      }
    }
    while (i < x.length) push(out, x[i++]);
    return trim(out);
  }

  const high = (s, i) => (s.charCodeAt(i) & 0xfc00) === 0xd800;
  const low = (s, i) => (s.charCodeAt(i) & 0xfc00) === 0xdc00;

  // La operación que convierte before en after: prefijo y sufijo comunes, sin partir un emoji.
  function diff(before, after) {
    const max = Math.min(before.length, after.length);
    let p = 0;
    while (p < max && before[p] === after[p]) p++;
    if (p > 0 && high(before, p - 1)) p--;
    let s = 0;
    while (s < max - p && before[before.length - 1 - s] === after[after.length - 1 - s]) s++;
    if (s > 0 && low(before, before.length - s)) s--;
    const op = [];
    push(op, p);
    push(op, after.slice(p, after.length - s));
    push(op, -(before.length - p - s));
    return trim(op);
  }

  // Dónde queda una posición después de la operación. Un insert justo ahí no la empuja.
  function cursor(pos, op) {
    let at = 0;
    let out = pos;
    for (const c of op) {
      if (isInsert(c)) { if (at < pos) out += c.length; }
      else if (c > 0) at += c;
      else { out -= Math.max(0, Math.min(at - c, pos) - at); at -= c; }
      if (at > pos) break;
    }
    return out;
  }

  return { apply, transform, compose, diff, cursor };
})();
