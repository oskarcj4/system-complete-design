package lab.pasarela.payment;

public record NewPayment(String orderRef, long amount, String currency, String paymentMethod) {
}
