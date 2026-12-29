FROM eclipse-temurin:25-jre
WORKDIR /app
COPY target/pedidos-0.1.0.jar app.jar
# exec: la JVM recibe el SIGTERM de docker compose stop directamente, sin un shell en medio.
ENTRYPOINT ["java", "-jar", "app.jar"]
