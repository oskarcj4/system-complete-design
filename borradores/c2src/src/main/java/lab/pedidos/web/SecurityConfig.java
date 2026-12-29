package lab.pedidos.web;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.www.BasicAuthenticationFilter;
import org.springframework.web.filter.OncePerRequestFilter;

import lab.pedidos.AppProps;

/**
 * HTTP Basic sin sesión. El navegador reenvía solo las credenciales Basic, así que un sitio ajeno podría
 * disparar un POST con ellas (CSRF, M76): por eso todo lo que cambia algo exige la cabecera X-Requested-With,
 * que otro origen no puede mandar sin un preflight que aquí nadie aprueba.
 */
@Configuration
public class SecurityConfig {

    @Bean
    SecurityFilterChain security(HttpSecurity http) throws Exception {
        http
                .authorizeHttpRequests(a -> a
                        // El WebSocket se autentica con un ticket de un solo uso; las fotos, con la firma de la URL.
                        .requestMatchers("/healthz", "/ws", "/files/**", "/error").permitAll()
                        .requestMatchers("/dishes/admin/**").hasRole("RESTAURANT")
                        .requestMatchers("/couriers/**").hasRole("COURIER")
                        .anyRequest().authenticated())
                .csrf(c -> c.disable())
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .headers(h -> h.contentSecurityPolicy(c -> c.policyDirectives(
                        "default-src 'self'; img-src 'self' http://localhost:9000; object-src 'none'; base-uri 'self'")))
                .addFilterBefore(new RequireCustomHeader(), BasicAuthenticationFilter.class)
                .httpBasic(Customizer.withDefaults());
        return http.build();
    }

    static class RequireCustomHeader extends OncePerRequestFilter {
        private static final Set<String> SAFE = Set.of("GET", "HEAD", "OPTIONS");

        @Override
        protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
                throws ServletException, IOException {
            boolean files = req.getRequestURI().startsWith("/files/");
            if (!SAFE.contains(req.getMethod()) && !files && req.getHeader("X-Requested-With") == null) {
                res.sendError(403, "Falta la cabecera X-Requested-With");
                return;
            }
            chain.doFilter(req, res);
        }
    }

    /** Cinco cuentas de laboratorio con la misma contraseña, la de .env. Un sistema real usa su login (M10). */
    @Bean
    UserDetailsService users(AppProps props) {
        List<UserDetails> users = new ArrayList<>();
        String password = "{noop}" + props.labPassword();
        users.add(User.withUsername("ana").password(password).roles("CUSTOMER").build());
        users.add(User.withUsername("beto").password(password).roles("CUSTOMER").build());
        users.add(User.withUsername("rita").password(password).roles("RESTAURANT").build());
        users.add(User.withUsername("carlos").password(password).roles("COURIER").build());
        users.add(User.withUsername("diana").password(password).roles("COURIER").build());
        return new InMemoryUserDetailsManager(users);
    }
}
