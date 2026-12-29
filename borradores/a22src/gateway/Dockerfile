FROM eclipse-temurin:25-jre
WORKDIR /app
COPY target/cuotas-gateway.jar app.jar
USER 10001
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "app.jar"]
