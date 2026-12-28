package lab.pasarela.web;

import java.util.regex.Pattern;

import org.springframework.http.HttpStatus;

import lab.pasarela.payment.NewPayment;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/**
 * El body se lee nodo por nodo. Si se convirtiera solo a un record con un long, un "amount": 10.99 podría
 * terminar como 10 sin avisar.
 */
final class NewPaymentParser {

    private static final Pattern ORDER_REF = Pattern.compile("[A-Za-z0-9_.-]{1,64}");
    private static final Pattern PAYMENT_METHOD = Pattern.compile("pm_[A-Za-z0-9_]{1,200}");

    private NewPaymentParser() {
    }

    static NewPayment parse(JsonMapper json, byte[] body) {
        JsonNode node;
        try {
            node = json.readTree(body);
        } catch (JacksonException e) {
            throw invalid("El body no es JSON");
        }
        JsonNode amount = node.path("amount");
        if (!amount.isIntegralNumber() || !amount.canConvertToLong()
                || amount.longValue() < 50 || amount.longValue() > 99_999_999) {
            throw invalid("amount es un entero en centavos, de 50 a 99999999");
        }
        if (!"usd".equals(text(node, "currency"))) {
            throw invalid("currency tiene que ser usd");
        }
        String ref = text(node, "order_ref");
        if (!ORDER_REF.matcher(ref).matches()) {
            throw invalid("order_ref: de 1 a 64 letras, números, punto, guion o guion bajo");
        }
        String method = text(node, "payment_method");
        if (!PAYMENT_METHOD.matcher(method).matches()) {
            throw invalid("payment_method es un token pm_…, nunca un número de tarjeta");
        }
        return new NewPayment(ref, amount.longValue(), "usd", method);
    }

    private static String text(JsonNode node, String field) {
        JsonNode value = node.path(field);
        return value.isString() ? value.stringValue() : "";
    }

    private static ApiError invalid(String message) {
        return new ApiError(HttpStatus.BAD_REQUEST, "VALIDATION_FAILED", message);
    }
}
