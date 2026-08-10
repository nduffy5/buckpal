package io.reflectoring.buckpal;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that Spring Boot Actuator liveness and readiness health probes
 * are exposed and return HTTP 200.
 */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class ActuatorHealthProbeTest {

    @Autowired
    private TestRestTemplate restTemplate;

    @Test
    void livenessProbeReturnsOk() {
        ResponseEntity<String> response =
                restTemplate.getForEntity("/actuator/health/liveness", String.class);

        assertThat(response.getStatusCode())
                .as("GET /actuator/health/liveness should return HTTP 200")
                .isEqualTo(HttpStatus.OK);
    }

    @Test
    void readinessProbeReturnsOk() {
        ResponseEntity<String> response =
                restTemplate.getForEntity("/actuator/health/readiness", String.class);

        assertThat(response.getStatusCode())
                .as("GET /actuator/health/readiness should return HTTP 200")
                .isEqualTo(HttpStatus.OK);
    }

    @Test
    void healthEndpointIsExposed() {
        ResponseEntity<String> response =
                restTemplate.getForEntity("/actuator/health", String.class);

        assertThat(response.getStatusCode())
                .as("GET /actuator/health should return HTTP 200")
                .isEqualTo(HttpStatus.OK);
    }
}
