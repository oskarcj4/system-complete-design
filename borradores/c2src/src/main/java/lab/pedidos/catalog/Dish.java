package lab.pedidos.catalog;

/** Un plato tal como está en la base. La caché guarda una lista de estos, sin URLs: las firmas vencen. */
public record Dish(long id, String name, String description, int priceCents, boolean available, String photoKey) {
}
