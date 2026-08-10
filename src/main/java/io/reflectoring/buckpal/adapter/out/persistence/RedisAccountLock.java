package io.reflectoring.buckpal.adapter.out.persistence;

import java.util.concurrent.TimeUnit;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import io.reflectoring.buckpal.application.port.out.AccountLock;
import org.redisson.api.RLock;
import org.redisson.api.RedissonClient;
import org.springframework.stereotype.Component;

@Component
class RedisAccountLock implements AccountLock {

    private static final String LOCK_KEY_PREFIX = "buckpal:account-lock:";
    private static final long WAIT_TIME_SECONDS = 5L;
    private static final long LEASE_TIME_SECONDS = 10L;

    private final RedissonClient redissonClient;

    RedisAccountLock(RedissonClient redissonClient) {
        this.redissonClient = redissonClient;
    }

    @Override
    public void lockAccount(AccountId accountId) {
        RLock lock = redissonClient.getLock(LOCK_KEY_PREFIX + accountId.getValue());
        try {
            lock.tryLock(WAIT_TIME_SECONDS, LEASE_TIME_SECONDS, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while acquiring lock for account " + accountId.getValue(), e);
        }
    }

    @Override
    public void releaseAccount(AccountId accountId) {
        RLock lock = redissonClient.getLock(LOCK_KEY_PREFIX + accountId.getValue());
        if (lock.isHeldByCurrentThread()) {
            lock.unlock();
        }
    }
}
