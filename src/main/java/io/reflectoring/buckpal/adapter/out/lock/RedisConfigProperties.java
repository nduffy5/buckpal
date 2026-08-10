package io.reflectoring.buckpal.adapter.out.lock;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * Configuration properties for Redis-based account locking.
 */
@Data
@Component
@ConfigurationProperties(prefix = "redis")
public class RedisConfigProperties {

    /**
     * Redis host. Defaults to localhost. Can be overridden via REDIS_HOST env var.
     */
    private String host = "localhost";

    /**
     * Redis port. Defaults to 6379. Can be overridden via REDIS_PORT env var.
     */
    private int port = 6379;

    /**
     * Lock-specific settings.
     */
    private Lock lock = new Lock();

    @Data
    public static class Lock {
        /**
         * How long (in seconds) a lock is held before it automatically expires.
         */
        private int leaseSeconds = 30;

        /**
         * How long (in seconds) to wait for a lock before giving up.
         */
        private int waitSeconds = 10;
    }
}
