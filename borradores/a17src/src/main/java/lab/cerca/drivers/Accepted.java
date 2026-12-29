package lab.cerca.drivers;

/** live: quedó en Redis. history: entró al buffer que escribe en PostgreSQL. */
public record Accepted(int driverId, boolean live, boolean history) {
}
