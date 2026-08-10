package io.reflectoring.buckpal.config;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Acceptance criteria verification test:
 *
 * 1. application.yml contains spring.redis.host: ${REDIS_HOST:localhost}
 *    and spring.redis.port: ${REDIS_PORT:6379}
 * 2. application-test.yml exists and sets spring.redis.host: localhost
 *    and spring.redis.port: 6379
 * 3. buckpal.lock.wait-seconds and buckpal.lock.lease-seconds are documented
 *    with defaults in application.yml comments
 * 4. Existing unit tests still pass (verified by the build itself)
 */
@SpringBootTest
@ActiveProfiles("test")
class AcceptanceCriteriaVerificationTest {

    @Value("${spring.redis.host}")
    private String redisHost;

    @Value("${spring.redis.port}")
    private int redisPort;

    // -----------------------------------------------------------------------
    // Criterion 1 & 2: spring.redis.host and spring.redis.port are resolvable
    // -----------------------------------------------------------------------

    @Test
    void criterion1_applicationYmlContainsRedisHostWithEnvVarDefault() throws IOException {
        Path appYml = Paths.get("src/main/resources/application.yml");
        assertThat(appYml).exists();
        String content = Files.readString(appYml);
        assertThat(content)
                .as("application.yml must contain 'spring.redis.host: ${REDIS_HOST:localhost}'")
                .contains("host: ${REDIS_HOST:localhost}");
    }

    @Test
    void criterion1_applicationYmlContainsRedisPortWithEnvVarDefault() throws IOException {
        Path appYml = Paths.get("src/main/resources/application.yml");
        assertThat(appYml).exists();
        String content = Files.readString(appYml);
        assertThat(content)
                .as("application.yml must contain 'spring.redis.port: ${REDIS_PORT:6379}'")
                .contains("port: ${REDIS_PORT:6379}");
    }

    @Test
    void criterion2_applicationTestYmlExists() {
        Path testYml = Paths.get("src/test/resources/application-test.yml");
        assertThat(testYml)
                .as("src/test/resources/application-test.yml must exist")
                .exists();
    }

    @Test
    void criterion2_applicationTestYmlSetsRedisHostToLocalhost() throws IOException {
        Path testYml = Paths.get("src/test/resources/application-test.yml");
        assertThat(testYml).exists();
        String content = Files.readString(testYml);
        assertThat(content)
                .as("application-test.yml must set spring.redis.host: localhost")
                .contains("host: localhost");
    }

    @Test
    void criterion2_applicationTestYmlSetsRedisPortTo6379() throws IOException {
        Path testYml = Paths.get("src/test/resources/application-test.yml");
        assertThat(testYml).exists();
        String content = Files.readString(testYml);
        assertThat(content)
                .as("application-test.yml must set spring.redis.port: 6379")
                .contains("port: 6379");
    }

    @Test
    void criterion2_springContextResolvesRedisHostAsLocalhost() {
        assertThat(redisHost)
                .as("spring.redis.host resolved in test profile must be 'localhost'")
                .isEqualTo("localhost");
    }

    @Test
    void criterion2_springContextResolvesRedisPortAs6379() {
        assertThat(redisPort)
                .as("spring.redis.port resolved in test profile must be 6379")
                .isEqualTo(6379);
    }

    // -----------------------------------------------------------------------
    // Criterion 4: buckpal.lock.wait-seconds and buckpal.lock.lease-seconds
    //              are documented with defaults in application.yml comments
    // -----------------------------------------------------------------------

    @Test
    void criterion4_applicationYmlDocumentsLockWaitSecondsWithDefault() throws IOException {
        Path appYml = Paths.get("src/main/resources/application.yml");
        assertThat(appYml).exists();
        String content = Files.readString(appYml);
        assertThat(content)
                .as("application.yml must document buckpal.lock.wait-seconds with a default value in a comment")
                .containsPattern("(?s).*#.*buckpal\\.lock\\.wait-seconds.*default.*\\d+.*");
    }

    @Test
    void criterion4_applicationYmlDocumentsLockLeaseSecondsWithDefault() throws IOException {
        Path appYml = Paths.get("src/main/resources/application.yml");
        assertThat(appYml).exists();
        String content = Files.readString(appYml);
        assertThat(content)
                .as("application.yml must document buckpal.lock.lease-seconds with a default value in a comment")
                .containsPattern("(?s).*#.*buckpal\\.lock\\.lease-seconds.*default.*\\d+.*");
    }
}
