package lab.cuotas;

import org.springframework.stereotype.Component;

/** Elige el modelo por el largo del prompt y calcula cuánto reservar. */
@Component
public class Router {
  private final Props props;

  public Router(Props props) {
    this.props = props;
  }

  /** Aproximación: unos 4 caracteres por token, más 20 de la plantilla del chat. */
  public static int estimateInputTokens(String prompt) {
    return (prompt.length() + 3) / 4 + 20;
  }

  public Route route(String prompt, int maxTokens) {
    int input = estimateInputTokens(prompt);
    boolean small = input <= props.routeThreshold();
    String model = small ? props.smallModel() : props.mediumModel();
    int weight = small ? props.smallWeight() : props.mediumWeight();
    return new Route(model, weight, input, (input + maxTokens) * weight);
  }

  /** model: cuál genera; weight: cuánto cuesta cada token; cost: lo que se reserva. */
  public record Route(String model, int weight, int inputEstimate, int cost) {
  }
}
