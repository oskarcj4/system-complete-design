FROM eclipse-temurin:25-jre
WORKDIR /app
COPY target/chat-0.1.0.jar app.jar
EXPOSE 8080
# Forma exec: la JVM es el proceso 1 y recibe el SIGTERM de Kubernetes.
ENTRYPOINT ["java", "-jar", "app.jar"]
