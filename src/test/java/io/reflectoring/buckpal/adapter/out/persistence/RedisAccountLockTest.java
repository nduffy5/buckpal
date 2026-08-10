package io.reflectoring.buckpal.adapter.out.persistence;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.redisson.api.RLock;
import org.redisson.api.RedissonClient;

import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.then;
import static org.mockito.Mockito.never;

@ExtendWith(MockitoExtension.class)
class RedisAccountLockTest {

    @Mock
    private RedissonClient redissonClient;

    @Mock
    private RLock rLock;

    private RedisAccountLock redisAccountLock;

    private static final long WAIT_SECONDS = 5L;
    private static final long LEASE_SECONDS = 30L;

    @BeforeEach
    void setUp() {
        redisAccountLock = new RedisAccountLock(redissonClient, WAIT_SECONDS, LEASE_SECONDS);
    }

    @Test
    void lockAccount_acquiresLockWithCorrectKeyAndTtl() throws InterruptedException {
        AccountId accountId = new AccountId(42L);
        String expectedKey = "buckpal:account-lock:42";

        given(redissonClient.getLock(expectedKey)).willReturn(rLock);
        given(rLock.tryLock(WAIT_SECONDS, LEASE_SECONDS, TimeUnit.SECONDS)).willReturn(true);

        redisAccountLock.lockAccount(accountId);

        then(redissonClient).should().getLock(expectedKey);
        then(rLock).should().tryLock(WAIT_SECONDS, LEASE_SECONDS, TimeUnit.SECONDS);
    }

    @Test
    void lockAccount_throwsExceptionWhenLockNotAcquired() throws InterruptedException {
        AccountId accountId = new AccountId(99L);
        String expectedKey = "buckpal:account-lock:99";

        given(redissonClient.getLock(expectedKey)).willReturn(rLock);
        given(rLock.tryLock(WAIT_SECONDS, LEASE_SECONDS, TimeUnit.SECONDS)).willReturn(false);

        assertThatThrownBy(() -> redisAccountLock.lockAccount(accountId))
                .isInstanceOf(RuntimeException.class)
                .hasMessageContaining("99");
    }

    @Test
    void releaseAccount_unlocksWhenHeldByCurrentThread() {
        AccountId accountId = new AccountId(42L);
        String expectedKey = "buckpal:account-lock:42";

        given(redissonClient.getLock(expectedKey)).willReturn(rLock);
        given(rLock.isHeldByCurrentThread()).willReturn(true);

        // Manually put the lock into the map by calling lockAccount first (with tryLock returning true)
        try {
            given(rLock.tryLock(WAIT_SECONDS, LEASE_SECONDS, TimeUnit.SECONDS)).willReturn(true);
            redisAccountLock.lockAccount(accountId);
        } catch (Exception e) {
            // should not happen
        }

        redisAccountLock.releaseAccount(accountId);

        then(rLock).should().isHeldByCurrentThread();
        then(rLock).should().unlock();
    }

    @Test
    void releaseAccount_doesNotUnlockWhenNotHeldByCurrentThread() {
        AccountId accountId = new AccountId(42L);
        String expectedKey = "buckpal:account-lock:42";

        given(redissonClient.getLock(expectedKey)).willReturn(rLock);

        // Manually put the lock into the map by calling lockAccount first (with tryLock returning true)
        try {
            given(rLock.tryLock(WAIT_SECONDS, LEASE_SECONDS, TimeUnit.SECONDS)).willReturn(true);
            redisAccountLock.lockAccount(accountId);
        } catch (Exception e) {
            // should not happen
        }

        given(rLock.isHeldByCurrentThread()).willReturn(false);

        redisAccountLock.releaseAccount(accountId);

        then(rLock).should().isHeldByCurrentThread();
        then(rLock).should(never()).unlock();
    }

    @Test
    void releaseAccount_doesNothingWhenNoLockStored() {
        AccountId accountId = new AccountId(77L);

        // No lock was ever acquired for this account ID
        redisAccountLock.releaseAccount(accountId);

        then(redissonClient).should(never()).getLock(org.mockito.ArgumentMatchers.anyString());
        then(rLock).should(never()).unlock();
    }
}
