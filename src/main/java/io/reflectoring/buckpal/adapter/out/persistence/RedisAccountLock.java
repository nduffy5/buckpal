package io.reflectoring.buckpal.adapter.out.persistence;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import io.reflectoring.buckpal.application.port.out.AccountLock;
import io.reflectoring.buckpal.common.PersistenceAdapter;
import org.redisson.api.RLock;
import org.redisson.api.RedissonClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;

import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;

@PersistenceAdapter
@ConditionalOnBean(RedissonClient.class)
class RedisAccountLock implements AccountLock {

    private static final String LOCK_KEY_PREFIX = "buckpal:account-lock:";

    private final RedissonClient redissonClient;

    @Value("${buckpal.lock.wait-seconds:5}")
    private long lockWaitSeconds;

    @Value("${buckpal.lock.lease-seconds:30}")
    private long lockLeaseSeconds;

    private final ConcurrentHashMap<Long, RLock> heldLocks = new ConcurrentHashMap<>();

    /**
     * Primary constructor used by Spring (injects RedissonClient via DI;
     * lockWaitSeconds and lockLeaseSeconds are injected via @Value).
     */
    RedisAccountLock(RedissonClient redissonClient) {
        this.redissonClient = redissonClient;
    }

    /**
     * Constructor for unit testing — allows injecting all values directly
     * without a Spring context.
     */
    RedisAccountLock(RedissonClient redissonClient, long lockWaitSeconds, long lockLeaseSeconds) {
        this.redissonClient = redissonClient;
        this.lockWaitSeconds = lockWaitSeconds;
        this.lockLeaseSeconds = lockLeaseSeconds;
    }

    @Override
    public void lockAccount(AccountId accountId) {
        String lockKey = LOCK_KEY_PREFIX + accountId.getValue();
        RLock rLock = redissonClient.getLock(lockKey);
        try {
            boolean acquired = rLock.tryLock(lockWaitSeconds, lockLeaseSeconds, TimeUnit.SECONDS);
            if (!acquired) {
                throw new AccountLockException(
                        "Could not acquire lock for account " + accountId.getValue()
                                + " within " + lockWaitSeconds + " seconds");
            }
            heldLocks.put(accountId.getValue(), rLock);
        } catch (AccountLockException e) {
            throw e;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new AccountLockException(
                    "Interrupted while trying to acquire lock for account " + accountId.getValue(), e);
        }
    }

    @Override
    public void releaseAccount(AccountId accountId) {
        RLock rLock = heldLocks.remove(accountId.getValue());
        if (rLock == null) {
            return;
        }
        if (rLock.isHeldByCurrentThread()) {
            rLock.unlock();
        }
    }

    static class AccountLockException extends RuntimeException {
        AccountLockException(String message) {
            super(message);
        }

        AccountLockException(String message, Throwable cause) {
            super(message, cause);
        }
    }
}
