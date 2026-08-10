package io.reflectoring.buckpal.configuration;

import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;

import java.time.Duration;

/**
 * Spring configuration for infrastructure beans used by outgoing adapters.
 *
 * <p>Provides a {@link RestTemplate} bean configured with appropriate timeouts
 * for communication with the Python domain service.
 */
@Configuration("buckPalInfrastructureConfiguration")
public class BuckPalConfiguration {

    /**
     * Creates a {@link RestTemplate} configured with:
     * <ul>
     *   <li>Connection timeout: 5 seconds</li>
     *   <li>Read timeout: 10 seconds</li>
     * </ul>
     */
    @Bean
    public RestTemplate domainServiceRestTemplate(RestTemplateBuilder builder) {
        return builder
                .setConnectTimeout(Duration.ofSeconds(5))
                .setReadTimeout(Duration.ofSeconds(10))
                .build();
    }
}
