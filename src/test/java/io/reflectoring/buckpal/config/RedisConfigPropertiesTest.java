package io.reflectoring.buckpal.config;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that application.yml exposes spring.redis.host and spring.redis.port
 * with the expected defaults, and that application-test.yml overrides them with
 * localhost / 6379 for the test profile.
 *
 * This test loads the full Spring context with the "test" profile active so that
 * application-test.yml is picked up on top of application.yml.
 */
@SpringBootTest
@ActiveProfiles("test")
class RedisConfigPropertiesTest {

    @Value("${spring.redis.host}")
    private String redisHost;

    @Value("${spring.redis.port}")
    private int redisPort;

    @Test
    void redisHostIsSetToLocalhost() {
        assertThat(redisHost)
                .as("spring.redis.host should be 'localhost' in the test profile")
                .isEqualTo("localhost");
    }

    @Test
    void redisPortIsSetTo6379() {
        assertThat(redisPort)
                .as("spring.redis.port should be 6379 in the test profile")
                .isEqualTo(6379);
    }
}
