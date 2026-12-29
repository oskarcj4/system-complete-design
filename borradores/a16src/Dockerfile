FROM eclipse-temurin:25.0.5.1_2-jre-noble
WORKDIR /app
COPY target/recetas-0.1.0.jar app.jar
# exec: la JVM recibe el SIGTERM de docker compose stop directamente, sin un shell en medio.
ENTRYPOINT ["java", "-jar", "app.jar"]
