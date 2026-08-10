package io.reflectoring.buckpal.config;

import io.reflectoring.buckpal.adapter.out.lock.RedisConfigProperties;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that {@link RedisConfigProperties} is correctly populated from
 * {@code application-test.yml} when the {@code test} profile is active.
 */
@SpringBootTest
@ActiveProfiles("test")
class RedisConfigPropertiesTest {

    @Autowired
    private RedisConfigProperties redisConfigProperties;

    @Test
    void redisHostIsSetToLocalhost() {
        assertThat(redisConfigProperties.getHost()).isEqualTo("localhost");
    }

    @Test
    void redisPortIsSetTo6379() {
        assertThat(redisConfigProperties.getPort()).isEqualTo(6379);
    }
}
