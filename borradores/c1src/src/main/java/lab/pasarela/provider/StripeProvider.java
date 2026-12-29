package lab.pasarela.provider;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import com.stripe.StripeClient;
import com.stripe.exception.ApiConnectionException;
import com.stripe.exception.ApiException;
import com.stripe.exception.AuthenticationException;
import com.stripe.exception.CardException;
import com.stripe.exception.IdempotencyException;
import com.stripe.exception.InvalidRequestException;
import com.stripe.exception.RateLimitException;
import com.stripe.exception.StripeException;
import com.stripe.model.Charge;
import com.stripe.model.PaymentIntent;
import com.stripe.net.RequestOptions;
import com.stripe.param.PaymentIntentCreateParams;
import com.stripe.param.PaymentIntentListParams;
import com.stripe.param.PaymentIntentRetrieveParams;
import com.stripe.param.RefundCreateParams;

import lab.pasarela.payment.Payment;
import lab.pasarela.provider.ProviderException.Kind;
import lab.pasarela.provider.ProviderPayment.Outcome;

public class StripeProvider implements Provider {

    private static final Logger log = LoggerFactory.getLogger(StripeProvider.class);

    private final StripeClient stripe;

    public StripeProvider(StripeClient stripe) {
        this.stripe = stripe;
    }

    @Override
    public ProviderPayment charge(Payment p) {
        PaymentIntentCreateParams params = PaymentIntentCreateParams.builder()
                .setAmount(p.amount())
                .setCurrency(p.currency())
                .setPaymentMethod(p.paymentMethod())
                .addPaymentMethodType("card")
                .setConfirm(true)
                .putMetadata("payment_id", p.id().toString())
                .addExpand("latest_charge")
                .build();
        return call("payment_intents.create", () -> {
            try {
                PaymentIntent pi = stripe.v1().paymentIntents().create(params, key("pay-" + p.id()));
                if ("requires_action".equals(pi.getStatus())) {
                    // Pide 3D Secure y aquí no hay nadie para hacerlo: se cancela para que no se cobre más tarde.
                    stripe.v1().paymentIntents().cancel(pi.getId());
                    return view(pi, Outcome.FAILED, "authentication_required");
                }
                return view(pi);
            } catch (CardException e) {
                // Un rechazo de tarjeta es una respuesta, no un error: el cobro no ocurrió.
                PaymentIntent pi = e.getStripeError() == null ? null : e.getStripeError().getPaymentIntent();
                if (pi == null) {
                    throw e;
                }
                return view(pi, Outcome.FAILED, e.getCode());
            }
        });
    }

    @Override
    public ProviderPayment retrieve(String providerId) {
        PaymentIntentRetrieveParams params = PaymentIntentRetrieveParams.builder()
                .addExpand("latest_charge").build();
        return call("payment_intents.retrieve",
                () -> view(stripe.v1().paymentIntents().retrieve(providerId, params)));
    }

    @Override
    public List<ProviderPayment> list(Instant from, Instant to) {
        PaymentIntentListParams params = PaymentIntentListParams.builder()
                .setCreated(PaymentIntentListParams.Created.builder()
                        .setGte(from.getEpochSecond())
                        .setLt(to.getEpochSecond())
                        .build())
                .setLimit(100L)
                .addExpand("data.latest_charge")
                .build();
        return call("payment_intents.list", () -> {
            List<ProviderPayment> all = new ArrayList<>();
            // Pide la página siguiente solo cuando la actual se acaba.
            for (PaymentIntent pi : stripe.v1().paymentIntents().list(params).autoPagingIterable()) {
                all.add(view(pi));
            }
            return all;
        });
    }

    @Override
    public ProviderPayment refund(Payment p) {
        RefundCreateParams params = RefundCreateParams.builder()
                .setPaymentIntent(p.providerId())
                .putMetadata("payment_id", p.id().toString())
                .build();
        call("refunds.create", () -> stripe.v1().refunds().create(params, key("refund-" + p.id())));
        return retrieve(p.providerId());
    }

    private static RequestOptions key(String idempotencyKey) {
        return RequestOptions.builder().setIdempotencyKey(idempotencyKey).build();
    }

    private static ProviderPayment view(PaymentIntent pi) {
        Outcome outcome = switch (pi.getStatus()) {
            case "succeeded" -> Outcome.SUCCEEDED;
            case "canceled", "requires_payment_method" -> Outcome.FAILED;
            default -> Outcome.PENDING;
        };
        String code = pi.getLastPaymentError() == null ? null : pi.getLastPaymentError().getCode();
        return view(pi, outcome, outcome == Outcome.FAILED ? code : null);
    }

    private static ProviderPayment view(PaymentIntent pi, Outcome outcome, String failureCode) {
        String ours = pi.getMetadata() == null ? null : pi.getMetadata().get("payment_id");
        Charge charge = pi.getLatestChargeObject();
        long refunded = charge == null || charge.getAmountRefunded() == null ? 0 : charge.getAmountRefunded();
        return new ProviderPayment(pi.getId(), ours == null ? null : UUID.fromString(ours), pi.getAmount(),
                pi.getCurrency(), outcome, failureCode, refunded);
    }

    @FunctionalInterface
    private interface StripeCall<T> {
        T run() throws StripeException;
    }

    /** Traduce cada excepción por su tipo, nunca por el texto. Ante la duda, UNKNOWN. */
    private static <T> T call(String what, StripeCall<T> body) {
        try {
            return body.run();
        } catch (RateLimitException e) {
            throw fail(what, Kind.BUSY, e);
        } catch (IdempotencyException e) {
            // Misma clave en curso, o con otros parámetros: no podemos afirmar que no se cobró.
            throw fail(what, Kind.UNKNOWN, e);
        } catch (ApiConnectionException e) {
            throw fail(what, Kind.UNKNOWN, e);
        } catch (ApiException e) {
            throw fail(what, Kind.UNKNOWN, e);
        } catch (AuthenticationException e) {
            throw fail(what, Kind.CONFIG, e);
        } catch (InvalidRequestException e) {
            throw fail(what, Kind.REJECTED, e);
        } catch (StripeException e) {
            throw fail(what, Kind.UNKNOWN, e);
        }
    }

    private static ProviderException fail(String what, Kind kind, StripeException e) {
        // El request id (req_…) es lo que pide soporte; el cuerpo de la respuesta no se loguea.
        log.warn("Stripe {}: {} code={} status={} request={}", what, kind, e.getCode(), e.getStatusCode(),
                e.getRequestId());
        return new ProviderException(kind, what + " falló", e);
    }
}
