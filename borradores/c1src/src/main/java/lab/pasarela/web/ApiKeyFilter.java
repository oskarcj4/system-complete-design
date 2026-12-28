package lab.pasarela.web;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Optional;

import org.springframework.context.annotation.Profile;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.util.UrlPathHelper;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/** Todo /v1/** exige Authorization: Bearer <clave del comercio>. La base solo guarda el SHA-256 de la clave. */
@Component
@Profile("api")
public class ApiKeyFilter extends OncePerRequestFilter {

    private final JdbcClient jdbc;

    public ApiKeyFilter(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        // La ruta ya decodificada y normalizada, la misma que Spring usa para elegir el controlador.
        return !UrlPathHelper.defaultInstance.getPathWithinApplication(request).startsWith("/v1/");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String header = request.getHeader("Authorization");
        Optional<Merchant> merchant = header == null || !header.startsWith("Bearer ")
                ? Optional.empty()
                : jdbc.sql("SELECT id, name FROM merchants WHERE api_key_hash = :hash")
                        .param("hash", sha256(header.substring(7)))
                        .query((rs, n) -> new Merchant(rs.getLong(1), rs.getString(2)))
                        .optional();
        if (merchant.isEmpty()) {
            response.setStatus(401);
            response.setContentType("application/json");
            response.getWriter().write("{\"error\":{\"code\":\"UNAUTHENTICATED\"}}");
            return;
        }
        request.setAttribute(Merchant.ATTRIBUTE, merchant.get());
        chain.doFilter(request, response);
    }

    private static byte[] sha256(String value) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
