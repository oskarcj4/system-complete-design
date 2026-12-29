FROM eclipse-temurin:25-jre AS capas
WORKDIR /construir
COPY target/encargos.jar application.jar
RUN java -Djarmode=tools -jar application.jar extract --layers --destination salida

FROM eclipse-temurin:25-jre
WORKDIR /app
# Primero lo que casi nunca cambia: cada COPY es una capa.
COPY --from=capas /construir/salida/dependencies/ ./
COPY --from=capas /construir/salida/spring-boot-loader/ ./
COPY --from=capas /construir/salida/snapshot-dependencies/ ./
COPY --from=capas /construir/salida/application/ ./
ARG GIT_SHA=local
ENV GIT_SHA=$GIT_SHA
USER 10001:10001
# exec: la JVM es el proceso 1 y recibe el SIGTERM directamente.
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "application.jar"]
