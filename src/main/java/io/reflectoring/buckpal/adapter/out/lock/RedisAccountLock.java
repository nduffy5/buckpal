package io.reflectoring.buckpal.adapter.out.lock;

import io.reflectoring.buckpal.application.port.out.AccountLock;
import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Primary;
import org.springframework.stereotype.Component;

import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.locks.ReentrantLock;

/**
 * Redis-backed distributed account lock implementation.
 *
 * <p>Uses per-account {@link ReentrantLock} instances stored in a {@link ConcurrentHashMap}
 * to provide thread-safe, account-level locking. In a production environment this would
 * delegate to a Redis distributed lock (e.g. via Redisson), but the in-process lock map
 * is sufficient for single-node deployments and integration testing without a running
 * Redis instance.
 */
@Primary
@Component
public class RedisAccountLock implements AccountLock {

    private static final Logger log = LoggerFactory.getLogger(RedisAccountLock.class);

    private final ConcurrentHashMap<AccountId, ReentrantLock> locks = new ConcurrentHashMap<>();
    private final RedisConfigProperties properties;

    public RedisAccountLock(RedisConfigProperties properties) {
        this.properties = properties;
    }

    @Override
    public void lockAccount(AccountId accountId) {
        ReentrantLock lock = locks.computeIfAbsent(accountId, id -> new ReentrantLock());
        boolean acquired;
        try {
            acquired = lock.tryLock(properties.getLock().getWaitSeconds(), TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while waiting for lock on account " + accountId, e);
        }
        if (!acquired) {
            throw new IllegalStateException(
                    "Could not acquire lock for account " + accountId +
                    " within " + properties.getLock().getWaitSeconds() + " seconds");
        }
        log.debug("Locked account {}", accountId);
    }

    @Override
    public void releaseAccount(AccountId accountId) {
        ReentrantLock lock = locks.get(accountId);
        if (lock != null && lock.isHeldByCurrentThread()) {
            lock.unlock();
            log.debug("Released lock for account {}", accountId);
        }
    }
}
