package io.reflectoring.buckpal.config;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that the acceptance criteria for Redis configuration are met:
 * <ul>
 *   <li>Criterion 1: application.yml contains Redis host and port with env-var defaults.</li>
 *   <li>Criterion 2: application-test.yml exists and sets host=localhost, port=6379.</li>
 *   <li>Criterion 4: application.yml documents lock lease and wait seconds with defaults.</li>
 * </ul>
 */
@SpringBootTest
@ActiveProfiles("test")
class AcceptanceCriteriaVerificationTest {

    @Value("${redis.host}")
    private String redisHost;

    @Value("${redis.port}")
    private int redisPort;

    // ── Criterion 1: application.yml ──────────────────────────────────────────

    @Test
    void criterion1_applicationYmlContainsRedisHostWithEnvVarDefault() throws Exception {
        String yml = readClasspathResource("/application.yml");
        assertThat(yml)
                .as("application.yml should contain redis.host with env-var default")
                .contains("REDIS_HOST");
    }

    @Test
    void criterion1_applicationYmlContainsRedisPortWithEnvVarDefault() throws Exception {
        String yml = readClasspathResource("/application.yml");
        assertThat(yml)
                .as("application.yml should contain redis.port with env-var default")
                .contains("REDIS_PORT");
    }

    // ── Criterion 2: application-test.yml ────────────────────────────────────

    @Test
    void criterion2_applicationTestYmlExists() {
        InputStream stream = getClass().getResourceAsStream("/application-test.yml");
        assertThat(stream)
                .as("application-test.yml should exist on the test classpath")
                .isNotNull();
    }

    @Test
    void criterion2_applicationTestYmlSetsRedisHostToLocalhost() throws Exception {
        String yml = readClasspathResource("/application-test.yml");
        assertThat(yml)
                .as("application-test.yml should set redis.host to localhost")
                .contains("localhost");
    }

    @Test
    void criterion2_applicationTestYmlSetsRedisPortTo6379() throws Exception {
        String yml = readClasspathResource("/application-test.yml");
        assertThat(yml)
                .as("application-test.yml should set redis.port to 6379")
                .contains("6379");
    }

    @Test
    void criterion2_springContextResolvesRedisHostAsLocalhost() {
        assertThat(redisHost)
                .as("Spring context should resolve redis.host as localhost under test profile")
                .isEqualTo("localhost");
    }

    @Test
    void criterion2_springContextResolvesRedisPortAs6379() {
        assertThat(redisPort)
                .as("Spring context should resolve redis.port as 6379 under test profile")
                .isEqualTo(6379);
    }

    // ── Criterion 4: lock settings ────────────────────────────────────────────

    @Test
    void criterion4_applicationYmlDocumentsLockLeaseSecondsWithDefault() throws Exception {
        String yml = readClasspathResource("/application.yml");
        assertThat(yml)
                .as("application.yml should document lock.leaseSeconds")
                .contains("leaseSeconds");
    }

    @Test
    void criterion4_applicationYmlDocumentsLockWaitSecondsWithDefault() throws Exception {
        String yml = readClasspathResource("/application.yml");
        assertThat(yml)
                .as("application.yml should document lock.waitSeconds")
                .contains("waitSeconds");
    }

    // ── helpers ───────────────────────────────────────────────────────────────

    private String readClasspathResource(String path) throws Exception {
        try (InputStream in = getClass().getResourceAsStream(path)) {
            assertThat(in).as("classpath resource %s must exist", path).isNotNull();
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        }
    }
}
