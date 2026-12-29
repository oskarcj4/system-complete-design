# Primera etapa: compila con Maven. La segunda solo lleva el JRE y el jar.
FROM maven:3.9.16-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src ./src
RUN mvn -q -B package -DskipTests

FROM eclipse-temurin:25-jre-alpine
RUN adduser -D -u 10001 app
USER app
COPY --from=build /src/target/cobros-0.1.0.jar /app/cobros.jar
ENTRYPOINT ["java", "-jar", "/app/cobros.jar"]
