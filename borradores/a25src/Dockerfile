FROM eclipse-temurin:25-jre
WORKDIR /app
COPY target/docs-0.1.0.jar app.jar
# exec: la JVM recibe el SIGTERM directamente y suelta sus leases antes de salir.
ENTRYPOINT ["java", "-jar", "app.jar"]
