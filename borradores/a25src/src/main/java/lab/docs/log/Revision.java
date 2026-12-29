package lab.docs.log;

import lab.docs.ot.TextOp;

/** Una línea del log: la operación tal como quedó después de transformarla. */
public record Revision(long rev, TextOp op, String clientId, long seq, String user) {
}
